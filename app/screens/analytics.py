
"""Resource analytics screen for SysOps Kit."""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Static

from app.core.metrics import MetricsCollector


class AnalyticsScreen(Screen):

    CSS = """
    Screen {
        background: #050505;
        color: #c9c9c9;
    }

    #analytics-header {
        height: 2;
        padding: 0 1;
        color: #e3d4a5;
        text-style: bold;
    }

    #analytics-summary {
        height: 2;
        padding: 0 1;
        color: #bdbdbd;
    }

    #analytics-table {
        height: 1fr;
        margin: 0 1;
        border: solid #505050;
    }

    #analytics-footer {
        height: 1;
        padding: 0 1;
        color: #999999;
    }
    """

    def __init__(self, collector: MetricsCollector):
        super().__init__()
        self.collector = collector

    def compose(self) -> ComposeResult:
        yield Static(
            "SYSOPS KIT  /  RESOURCE ANALYTICS",
            id="analytics-header",
        )

        yield Static(
            "Historical resource utilization statistics",
            id="analytics-summary",
        )

        yield DataTable(id="analytics-table")

        yield Static(
            "ESC  BACK TO DASHBOARD    Q  QUIT",
            id="analytics-footer",
        )

    def on_mount(self) -> None:
        table = self.query_one("#analytics-table", DataTable)

        table.add_columns(
            "RESOURCE",
            "AVERAGE",
            "MINIMUM",
            "MAXIMUM",
            "SAMPLES",
        )

        table.cursor_type = "row"
        self.refresh_analytics()

    def refresh_analytics(self) -> None:
        table = self.query_one("#analytics-table", DataTable)
        table.clear()

        analytics = self.collector.get_resource_analytics()

        resources = [
            ("CPU", analytics["cpu"]),
            ("RAM", analytics["memory"]),
            ("SWAP", analytics["swap"]),
        ]

        for mountpoint, stats in analytics["disks"].items():
            resources.append((f"DISK {mountpoint}", stats))

        total_samples = 0

        for name, stats in resources:
            total_samples += stats["samples"]

            table.add_row(
                name,
                f'{stats["average"]:.1f}%',
                f'{stats["minimum"]:.1f}%',
                f'{stats["maximum"]:.1f}%',
                str(stats["samples"]),
            )

        self.query_one("#analytics-summary", Static).update(
            f"RESOURCES: {len(resources)}  |  "
            f"TOTAL SAMPLES: {total_samples}"
        )

        if total_samples == 0:
            table.clear()
            table.add_row(
                "NO DATA",
                "--",
                "--",
                "--",
                "0",
            )
    def on_key(self, event) -> None:
        if event.key == "escape":
            self.app.pop_screen()
            event.stop()

        elif event.key == "q":
            self.app.exit()
            event.stop()
