
import time
import socket
from datetime import datetime

import psutil


class MetricsCollector:
    """Collects live system metrics for the SysOps Kit dashboard."""

    def __init__(self, disk_path="/"):
        self.disk_path = disk_path

        self.previous_network = psutil.net_io_counters()
        self.previous_time = time.monotonic()

        # Prime CPU measurements
        psutil.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None, percpu=True)

    @staticmethod
    def format_bytes(value):
        """Convert bytes into a readable unit."""

        for unit in ("B", "KB", "MB", "GB", "TB"):
            if value < 1024:
                return f"{value:.1f} {unit}"
            value /= 1024

        return f"{value:.1f} PB"

    def get_cpu_metrics(self):
        return {
            "usage": psutil.cpu_percent(interval=None),
            "per_core": psutil.cpu_percent(
                interval=None,
                percpu=True
            ),
            "load_average": psutil.getloadavg(),
            "core_count": psutil.cpu_count(logical=True),
        }

    def get_memory_metrics(self):
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()

        return {
            "total": memory.total,
            "used": memory.used,
            "available": memory.available,
            "percent": memory.percent,
            "swap_total": swap.total,
            "swap_used": swap.used,
            "swap_percent": swap.percent,
        }

    def get_disk_metrics(self):
        disk = psutil.disk_usage(self.disk_path)

        return {
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "percent": disk.percent,
        }

    def get_network_metrics(self):
        current = psutil.net_io_counters()
        current_time = time.monotonic()

        elapsed = max(current_time - self.previous_time, 0.001)

        download_speed = (
            current.bytes_recv - self.previous_network.bytes_recv
        ) / elapsed

        upload_speed = (
            current.bytes_sent - self.previous_network.bytes_sent
        ) / elapsed

        self.previous_network = current
        self.previous_time = current_time

        return {
            "download_speed": max(0, download_speed),
            "upload_speed": max(0, upload_speed),
            "total_received": current.bytes_recv,
            "total_sent": current.bytes_sent,
        }

    def get_system_metrics(self):
        uptime = time.time() - psutil.boot_time()

        return {
            "hostname": socket.gethostname(),
            "uptime": uptime,
            "load_average": psutil.getloadavg(),
            "timestamp": datetime.now(),
        }

    def get_processes(self):
        """Collect process information without applying a sort limit."""

        processes = []

        for process in psutil.process_iter(
            [
                "pid",
                "name",
                "username",
                "memory_percent",
                "status",
            ]
        ):
            try:
                info = process.info

                processes.append({
                    "pid": info["pid"],
                    "name": info["name"] or "Unknown",
                    "username": info["username"] or "Unknown",
                    "cpu_percent": process.cpu_percent(None),
                    "memory_percent": info["memory_percent"] or 0,
                    "status": info["status"] or "Unknown",
                })

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess,
            ):
                continue

        return processes

    def collect_all(self):
        """Collect one complete dashboard snapshot."""

        return {
            "cpu": self.get_cpu_metrics(),
            "memory": self.get_memory_metrics(),
            "disk": self.get_disk_metrics(),
            "network": self.get_network_metrics(),
            "system": self.get_system_metrics(),
            "processes": self.get_processes(),
        }
