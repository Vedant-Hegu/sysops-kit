
import socket
import time
from typing import Any

import psutil

from rich.text import Text as RichText
from app.screens.alert_history import AlertHistoryScreen
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import DataTable, Input, Static
from app.screens.analytics import AnalyticsScreen
from app.core.metrics import MetricsCollector
from app.core.monitoring import MonitoringService
from app.widgets.graphs import CpuGraph, NetGraph


class DashboardScreen(Screen):

    CSS = """
    Screen {
        background: #050505;
        color: #c9c9c9;
    }

    #header {
        height: 2;
        color: #dedede;
        padding: 0 1;
        text-style: bold;
    }

    #system-info {
        height: 1;
        padding: 0 1;
        color: #a9a9a9;
    }

    #cpu-panel {
        height: 12;
        margin: 0 1;
        padding: 0 1;
        border: solid #505050;
    }

    #cpu-heading {
        height: 1;
        color: #e3d4a5;
        text-style: bold;
    }

    #cpu-graph {
        height: 6;
        width: 100%;
    }

    #cpu-stats {
        height: 1;
        color: #bdbdbd;
    }

    #core-stats {
        height: 2;
        color: #c5c5c5;
    }

    #lower {
        height: 1fr;
    }

    #left-column {
        width: 46%;
        height: 1fr;
    }

    #right-column {
        width: 54%;
        height: 1fr;
    }

    #resource-row {
        height: 1fr;
    }

    .panel {
        border: solid #505050;
        background: #050505;
        padding: 0 1;
        margin: 0 1;
    }

    .panel-title {
        height: 1;
        color: #e3d4a5;
        text-style: bold;
    }

    .panel-value {
        height: 1;
        color: #dedede;
    }

    .panel-detail {
        height: 1;
        color: #b8b8b8;
    }

    .meter {
        height: 1;
    }

    #memory-panel {
        width: 1fr;
        height: 1fr;
    }

    #storage-panel {
        width: 1fr;
        height: 1fr;
    }

    #network-panel {
        height: 1fr;
    }

    .network-graph {
        height: 4;
        width: 100%;
    }

    #process-panel {
        height: 1fr;
        margin: 0 1;
        padding: 0 1;
        border: solid #505050;
        background: #050505;
    }

    #process-title {
        height: 1;
        color: #e3d4a5;
        text-style: bold;
    }

    #process-search {
        height: 3;
        border: none;
        background: #101010;
        margin: 0;
    }

    #process-table {
        height: 1fr;
        background: #050505;
    }

    DataTable > .datatable--header {
        background: #151515;
        color: #d8d2ad;
        text-style: bold;
    }

    DataTable > .datatable--cursor {
        background: #354b50;
        color: white;
    }

    #footer {
        height: 1;
        padding: 0 1;
        color: #999999;
    }
    """

    def __init__(self):
        super().__init__()

        self.collector = MetricsCollector(tick_interval=1.0)
        self.monitoring = MonitoringService()

        self.process_data: list[dict[str, Any]] = []
        self.sort_mode = "cpu"
        self._refreshing = False
        self._recovery_message = ""
        self._recovery_until = 0.0

    def _get_alert_status(self, active_alerts: list, recovered: list[str] | None = None) -> str:
        if recovered:
            self._recovery_message = (
                "RECOVERED: " + ", ".join(recovered)
            )
            self._recovery_until = time.monotonic() + 5.0

        if any(alert.severity == "critical" for alert in active_alerts):
            return f"CRITICAL: {len(active_alerts)} active"

        if any(alert.severity == "warning" for alert in active_alerts):
            return f"WARNING: {len(active_alerts)} active"

        if time.monotonic() < self._recovery_until:
            return self._recovery_message

        return "NORMAL"

    @staticmethod
    def format_bytes(value: int) -> str:
        amount = float(value)

        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024 or unit == "TB":
                return f"{amount:.1f} {unit}"

            amount /= 1024

        return f"{amount:.1f} TB"

    @staticmethod
    def make_meter(percent: float, width: int = 16) -> str:
        percent = max(0, min(100, percent))
        filled = round(width * percent / 100)

        def gradient(position):
            green = (101, 199, 139)
            yellow = (229, 199, 107)
            red = (255, 102, 102)

            if position < 0.5:
                t = position * 2
                start, end = green, yellow
            else:
                t = (position - 0.5) * 2
                start, end = yellow, red

            rgb = tuple(
                round(a + (b - a) * t)
                for a, b in zip(start, end)
            )

            return "#{:02x}{:02x}{:02x}".format(*rgb)

        bar = ""

        for i in range(width):
            if i < filled:
                position = i / max(1, width - 1)
                bar += f"[{gradient(position)}]█"
            else:
                bar += "[#383838]░"

        return f"{bar} [white]{percent:.1f}%"

    def compose(self) -> ComposeResult:

        yield Static(
            "SYSOPS KIT  /  SYSTEM MONITORING",
            id="header",
        )

        yield Static(
            "INITIALIZING...",
            id="system-info",
        )

        with Vertical(id="cpu-panel"):
            yield Static("CPU  /  PERFORMANCE", id="cpu-heading")
            yield CpuGraph(id="cpu-graph")
            yield Static("--", id="cpu-stats")
            yield Static("--", id="core-stats")

        with Horizontal(id="lower"):

            with Vertical(id="left-column"):

                with Horizontal(id="resource-row"):

                    with Vertical(id="memory-panel", classes="panel"):
                        yield Static("MEMORY", classes="panel-title")
                        yield Static("--", id="memory-total", classes="panel-value")
                        yield Static("--", id="memory-used", classes="panel-detail")
                        yield Static("", id="memory-meter", classes="meter")
                        yield Static("--", id="memory-available", classes="panel-detail")
                        yield Static("--", id="swap-info", classes="panel-detail")
                        yield Static("", id="swap-meter", classes="meter")

                    with Vertical(id="storage-panel", classes="panel"):
                        yield Static("DISKS", classes="panel-title")
                        yield Static("--", id="disk-name", classes="panel-value")
                        yield Static("--", id="disk-meter", classes="meter")
                        yield Static("--", id="disk-used", classes="panel-detail")
                        yield Static("--", id="disk-free", classes="panel-detail")

                with Vertical(id="network-panel", classes="panel"):
                    yield Static("NETWORK", classes="panel-title")
                    yield Static("--", id="network-download", classes="panel-value")

                    yield NetGraph(
                        label="DOWNLOAD",
                        color="#65c78b",
                        id="network-down-graph",
                        classes="network-graph",
                    )

                    yield Static("--", id="network-upload", classes="panel-value")

                    yield NetGraph(
                        label="UPLOAD",
                        color="#9fd3ff",
                        id="network-up-graph",
                        classes="network-graph",
                    )

                    yield Static("--", id="network-total", classes="panel-detail")

            with Vertical(id="right-column"):

                with Vertical(id="process-panel"):
                    yield Static(
                        "PROCESS MANAGER  /  CPU",
                        id="process-title",
                    )

                    yield Input(
                        placeholder="Filter: process / PID / user",
                        id="process-search",
                    )

                    yield DataTable(id="process-table")

        yield Static(
            "/ SEARCH   C CPU SORT   M MEM SORT   H HISTORY   A ANALYTICS   R REFRESH   Q QUIT",
            id="footer",
        )

    def on_mount(self) -> None:

        table = self.query_one("#process-table", DataTable)

        table.add_columns(
            "PID",
            "PROCESS",
            "USER",
            "MEM",
            "CPU",
            "STATUS",
        )

        table.cursor_type = "row"

        self.set_focus(table)

        self._schedule_refresh()
        self.set_interval(1.0, self._schedule_refresh)

    def _schedule_refresh(self) -> None:

        if not self._refreshing:
            self.run_worker(
                self.refresh_dashboard(),
                group="metrics",
                exclusive=True,
            )

    async def refresh_dashboard(self) -> None:

        if self._refreshing:
            return

        self._refreshing = True

        try:
            data = await self.collector.sample()
            monitoring_result = self.monitoring.process_snapshot(data)

            hostname = socket.gethostname()
            uptime = max(0, time.time() - psutil.boot_time())

            active_alerts = monitoring_result.active_alerts

            recovered = [
                event.resource.upper()
                for event in monitoring_result.new_events
                if event.severity == "resolved"
            ]

            alert_status = self._get_alert_status(active_alerts, recovered)

            # SYSTEM INFORMATION
            self.query_one("#system-info", Static).update(
                f"{hostname}  |  "
                f"{len(data.cpu_per_core)} CORES  |  "
                f"UPTIME {uptime / 3600:.1f} H  |  "
                f"ALERTS: {alert_status}"
            )

            # CPU GRAPH
            self.query_one("#cpu-graph", CpuGraph).update_data(
                data.cpu_total,
                data.cpu_history,
            )

            self.query_one("#cpu-stats", Static).update(
                f"CPU {data.cpu_total:.1f}%  |  "
                f"CORES {len(data.cpu_per_core)}"
            )

            core_parts = []

            for index, value in enumerate(data.cpu_per_core):
                core_parts.append(
                    f"C{index} {self.make_meter(value, width=10)}"
                )

            self.query_one("#core-stats", Static).update(
                RichText.from_markup("   ".join(core_parts))
            )

            # MEMORY
            self.query_one("#memory-total", Static).update(
                f"Total: {self.format_bytes(data.mem_total)}"
            )

            self.query_one("#memory-used", Static).update(
                f"Used: {self.format_bytes(data.mem_used)}"
            )

            self.query_one("#memory-meter", Static).update(
                RichText.from_markup(
                    self.make_meter(data.mem_percent)
                )
            )

            self.query_one("#memory-available", Static).update(
                f"Available: {self.format_bytes(data.mem_available)}"
            )

            self.query_one("#swap-info", Static).update(
                f"Swap: {self.format_bytes(data.swap_used)} / "
                f"{self.format_bytes(data.swap_total)}"
            )

            self.query_one("#swap-meter", Static).update(
                RichText.from_markup(
                    self.make_meter(data.swap_percent)
                )
            )

            # STORAGE
            root_disk = next(
                (
                    disk for disk in data.disks
                    if disk["mountpoint"] == "/"
                ),
                data.disks[0] if data.disks else None,
            )

            if root_disk:
                disk_free = root_disk["total"] - root_disk["used"]

                self.query_one("#disk-name", Static).update(
                    f"{root_disk['mountpoint']}  /  filesystem"
                )

                self.query_one("#disk-meter", Static).update(
                    RichText.from_markup(
                        self.make_meter(root_disk["percent"])
                    )
                )

                self.query_one("#disk-used", Static).update(
                    f"Used: {self.format_bytes(root_disk['used'])}"
                )

                self.query_one("#disk-free", Static).update(
                    f"Free: {self.format_bytes(disk_free)}"
                )

            else:
                self.query_one("#disk-name", Static).update("No disk data")
                self.query_one("#disk-meter", Static).update("")
                self.query_one("#disk-used", Static).update("--")
                self.query_one("#disk-free", Static).update("--")

            # NETWORK
            self.query_one("#network-download", Static).update(
                f"▼ Download: {data.net_down_bps / 1024:.1f} KB/s"
            )

            self.query_one("#network-down-graph", NetGraph).update_data(
                data.net_down_bps,
                data.net_down_history,
            )

            self.query_one("#network-upload", Static).update(
                f"▲ Upload: {data.net_up_bps / 1024:.1f} KB/s"
            )

            self.query_one("#network-up-graph", NetGraph).update_data(
                data.net_up_bps,
                data.net_up_history,
            )

            self.query_one("#network-total", Static).update(
                f"RX {self.format_bytes(data.net_total_rx)}  "
                f"TX {self.format_bytes(data.net_total_tx)}"
            )

            # PROCESS MANAGER
            self.process_data = [
                {
                    "pid": process.pid,
                    "name": process.name,
                    "username": process.user,
                    "memory_percent": process.memory_percent,
                    "cpu_percent": process.cpu_percent,
                    "status": process.status,
                }
                for process in data.processes
            ]

            self.update_process_table()

        except Exception as exc:
            self.query_one("#system-info", Static).update(
                f"METRICS ERROR: {exc}"
            )

        finally:
            self._refreshing = False

    def update_process_table(self) -> None:

        table = self.query_one("#process-table", DataTable)
        search = self.query_one("#process-search", Input)

        query = search.value.strip().lower()

        filtered = [
            process
            for process in self.process_data
            if (
                query in process["name"].lower()
                or query in str(process["pid"])
                or query in process["username"].lower()
            )
        ]

        sort_key = (
            "memory_percent"
            if self.sort_mode == "memory"
            else "cpu_percent"
        )

        filtered.sort(
            key=lambda process: process[sort_key],
            reverse=True,
        )

        table.clear(columns=False)

        for process in filtered:
            table.add_row(
                str(process["pid"]),
                process["name"][:16],
                process["username"][:10],
                f"{process['memory_percent']:.1f}",
                f"{process['cpu_percent']:.1f}",
                process["status"][:9],
            )

        self.query_one("#process-title", Static).update(
            f"PROCESS MANAGER  /  {self.sort_mode.upper()}  /  "
            f"{len(filtered)} PROCESSES"
        )

    def on_input_changed(self, event: Input.Changed) -> None:

        if event.input.id == "process-search":
            self.update_process_table()

    def on_key(self, event) -> None:

        search = self.query_one("#process-search", Input)

        if event.key == "escape":
            self.set_focus(
                self.query_one("#process-table", DataTable)
            )
            event.stop()
            return

        if self.focused is search:
            return

        if event.key == "q":
            self.app.exit()

        elif event.key == "r":
            self._schedule_refresh()

        elif event.key == "c":
            self.sort_mode = "cpu"
            self.update_process_table()

        elif event.key == "m":
            self.sort_mode = "memory"
            self.update_process_table()

        elif event.key == "h":
            self.app.push_screen(
                AlertHistoryScreen(self.monitoring)
            )

        elif event.key == "a":
            self.app.push_screen(
                AnalyticsScreen(self.collector)
            )

        elif event.key == "slash":
            search.focus()

    def on_unmount(self) -> None:
        self.collector.close()

