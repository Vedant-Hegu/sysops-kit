
"""Non-UI system metrics collection for SysOps Kit."""
from __future__ import annotations

import asyncio
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Deque, List, Optional

import psutil


HISTORY_SECONDS = 120
RESOURCE_HISTORY_SECONDS = 3600


@dataclass
class ProcessInfo:
    pid: int
    name: str
    user: str
    cpu_percent: float
    memory_percent: float
    memory_rss: int
    status: str


@dataclass
class Snapshot:
    cpu_total: float
    cpu_per_core: List[float]
    cpu_history: List[float]
    core_history: List[Deque[float]]

    mem_total: int
    mem_used: int
    mem_available: int
    mem_percent: float

    swap_total: int
    swap_used: int
    swap_percent: float

    disks: List[dict]

    net_down_bps: float
    net_up_bps: float
    net_down_history: List[float]
    net_up_history: List[float]
    net_total_rx: int
    net_total_tx: int

    processes: List[ProcessInfo]

    # Historical resource measurements
    history_timestamps: List[float]
    mem_history: List[float]
    swap_history: List[float]
    disk_history: dict[str, List[float]]

    errors: List[str] = field(default_factory=list)


class MetricsCollector:
    """Collect system snapshots without blocking Textual's event loop."""

    def __init__(self, tick_interval: float = 1.0) -> None:
        self.tick_interval = max(0.1, float(tick_interval))

        history_len = max(
            1, int(HISTORY_SECONDS / self.tick_interval)
        )
        resource_history_len = max(
            1, int(RESOURCE_HISTORY_SECONDS / self.tick_interval)
        )

        # CPU and network histories
        self.cpu_history: Deque[float] = deque(maxlen=history_len)

        self._core_count = psutil.cpu_count(logical=True) or 1
        self.core_history: List[Deque[float]] = [
            deque(maxlen=history_len)
            for _ in range(self._core_count)
        ]

        self.net_down_history: Deque[float] = deque(maxlen=history_len)
        self.net_up_history: Deque[float] = deque(maxlen=history_len)

        # Resource histories: 60 minutes
        self.history_timestamps: Deque[float] = deque(
            maxlen=resource_history_len
        )
        self.mem_history: Deque[float] = deque(
            maxlen=resource_history_len
        )
        self.swap_history: Deque[float] = deque(
            maxlen=resource_history_len
        )

        self.disk_history: dict[str, Deque[float]] = {}

        self._last_net = None
        self._last_net_time: Optional[float] = None

        self._cpu_executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="sysops-cpu",
        )

        self._closed = False

        # Prime CPU counters on the dedicated worker.
        self._cpu_executor.submit(self._prime_cpu).result()

    @staticmethod
    def _prime_cpu() -> None:
        psutil.cpu_percent(interval=None, percpu=False)
        psutil.cpu_percent(interval=None, percpu=True)

    @staticmethod
    def _collect_cpu():
        total = psutil.cpu_percent(interval=None, percpu=False)
        per_core = psutil.cpu_percent(
            interval=None,
            percpu=True,
        )
        return total, per_core

    @staticmethod
    def _collect_mem():
        return psutil.virtual_memory(), psutil.swap_memory()


    @staticmethod
    def _collect_disks() -> List[dict]:
        """Collect usage for writable mounted filesystems only."""
        disks = []

        try:
            partitions = psutil.disk_partitions(all=False)
        except (OSError, psutil.Error):
            partitions = []

        seen = set()

        for partition in partitions:
            mountpoint = partition.mountpoint

            # Ignore read-only filesystems such as Snap images.
            options = set(partition.opts.split(","))
            if "ro" in options:
                continue

            if mountpoint in seen:
                continue

            seen.add(mountpoint)

            try:
                usage = psutil.disk_usage(mountpoint)
            except (PermissionError, OSError, psutil.Error):
                continue

            disks.append({
                "mountpoint": mountpoint,
                "device": partition.device,
                "total": usage.total,
                "used": usage.used,
                "percent": usage.percent,
            })

        return disks

    @staticmethod
    def _collect_net():
        return psutil.net_io_counters()

    @staticmethod
    def _collect_processes() -> List[ProcessInfo]:
        processes: List[ProcessInfo] = []

        attributes = [
            "pid",
            "name",
            "username",
            "cpu_percent",
            "memory_percent",
            "memory_info",
            "status",
        ]

        for process in psutil.process_iter(attributes):
            try:
                info = process.info
                memory_info = info.get("memory_info")

                processes.append(ProcessInfo(
                    pid=int(info.get("pid") or -1),
                    name=info.get("name") or "?",
                    user=info.get("username") or "?",
                    cpu_percent=float(
                        info.get("cpu_percent") or 0.0
                    ),
                    memory_percent=float(
                        info.get("memory_percent") or 0.0
                    ),
                    memory_rss=(
                        int(memory_info.rss)
                        if memory_info else 0
                    ),
                    status=info.get("status") or "?",
                ))

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):
                continue

        return processes

    def _record_resource_history(
        self,
        mem_percent: float,
        swap_percent: float,
        disks: List[dict],
    ) -> None:
        """Record timestamped RAM, swap and disk usage samples."""

        timestamp = time.time()

        self.history_timestamps.append(timestamp)
        self.mem_history.append(float(mem_percent))
        self.swap_history.append(float(swap_percent))

        active_mountpoints = set()

        for disk in disks:
            mountpoint = disk["mountpoint"]
            active_mountpoints.add(mountpoint)

            if mountpoint not in self.disk_history:
                self.disk_history[mountpoint] = deque(
                    maxlen=self.history_timestamps.maxlen
                )

            self.disk_history[mountpoint].append(
                float(disk["percent"])
            )

        # Keep each disk history aligned with the global timestamps.
        for mountpoint, history in self.disk_history.items():
            if mountpoint not in active_mountpoints:
                history.append(0.0)

    @staticmethod
    def summarize_history(values) -> dict:
        """Calculate basic statistics from historical numeric samples."""

        samples = list(values)

        if not samples:
            return {
                "average": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
                "samples": 0,
            }

        return {
            "average": sum(samples) / len(samples),
            "minimum": min(samples),
            "maximum": max(samples),
            "samples": len(samples),
        }

    def get_resource_analytics(self) -> dict:
        """Return statistics for CPU, RAM, swap and each disk."""

        return {
            "cpu": self.summarize_history(self.cpu_history),
            "memory": self.summarize_history(self.mem_history),
            "swap": self.summarize_history(self.swap_history),
            "disks": {
                mountpoint: self.summarize_history(history)
                for mountpoint, history in self.disk_history.items()
            },
        }

    async def sample(self) -> Snapshot:
        """Collect one complete system snapshot."""

        if self._closed:
            raise RuntimeError("MetricsCollector is closed")

        loop = asyncio.get_running_loop()
        errors: List[str] = []

        try:
            cpu_total, cpu_per_core = await loop.run_in_executor(
                self._cpu_executor,
                self._collect_cpu,
            )
        except Exception as exc:
            errors.append(f"CPU: {exc}")
            cpu_total = 0.0
            cpu_per_core = [0.0] * self._core_count

        try:
            vm, swap = await asyncio.to_thread(self._collect_mem)
        except Exception as exc:
            errors.append(f"Memory: {exc}")
            vm = swap = None

        try:
            disks = await asyncio.to_thread(self._collect_disks)
        except Exception as exc:
            errors.append(f"Disks: {exc}")
            disks = []

        try:
            net = await asyncio.to_thread(self._collect_net)
        except Exception as exc:
            errors.append(f"Network: {exc}")
            net = None

        try:
            processes = await asyncio.to_thread(
                self._collect_processes
            )
        except Exception as exc:
            errors.append(f"Processes: {exc}")
            processes = []

        # CPU history
        self.cpu_history.append(float(cpu_total))

        if len(cpu_per_core) != len(self.core_history):
            self._core_count = len(cpu_per_core)
            self.core_history = [
                deque(maxlen=self.cpu_history.maxlen)
                for _ in cpu_per_core
            ]

        for history, value in zip(
            self.core_history,
            cpu_per_core,
        ):
            history.append(float(value))

        # Network history
        now = time.monotonic()

        down_bps = 0.0
        up_bps = 0.0
        total_rx = 0
        total_tx = 0

        if net is not None:
            total_rx = net.bytes_recv
            total_tx = net.bytes_sent

            if (
                self._last_net is not None
                and self._last_net_time is not None
            ):
                elapsed = max(
                    1e-6,
                    now - self._last_net_time,
                )

                down_bps = max(
                    0.0,
                    (net.bytes_recv - self._last_net.bytes_recv)
                    / elapsed,
                )

                up_bps = max(
                    0.0,
                    (net.bytes_sent - self._last_net.bytes_sent)
                    / elapsed,
                )

            self._last_net = net
            self._last_net_time = now

        self.net_down_history.append(down_bps)
        self.net_up_history.append(up_bps)

        # Current resource readings
        mem_total = vm.total if vm else 0
        mem_used = vm.used if vm else 0
        mem_available = vm.available if vm else 0
        mem_percent = vm.percent if vm else 0.0

        swap_total = swap.total if swap else 0
        swap_used = swap.used if swap else 0
        swap_percent = swap.percent if swap else 0.0

        self._record_resource_history(
            mem_percent,
            swap_percent,
            disks,
        )

        return Snapshot(
            cpu_total=float(cpu_total),
            cpu_per_core=list(cpu_per_core),
            cpu_history=list(self.cpu_history),
            core_history=self.core_history,

            mem_total=mem_total,
            mem_used=mem_used,
            mem_available=mem_available,
            mem_percent=mem_percent,

            swap_total=swap_total,
            swap_used=swap_used,
            swap_percent=swap_percent,

            disks=disks,

            net_down_bps=down_bps,
            net_up_bps=up_bps,
            net_down_history=list(self.net_down_history),
            net_up_history=list(self.net_up_history),
            net_total_rx=total_rx,
            net_total_tx=total_tx,

            processes=processes,

            history_timestamps=list(self.history_timestamps),
            mem_history=list(self.mem_history),
            swap_history=list(self.swap_history),
            disk_history={
                mountpoint: list(history)
                for mountpoint, history in self.disk_history.items()
            },

            errors=errors,
        )

    def close(self) -> None:
        """Release the dedicated CPU sampling worker."""

        if not self._closed:
            self._closed = True
            self._cpu_executor.shutdown(
                wait=False,
                cancel_futures=True,
            )
