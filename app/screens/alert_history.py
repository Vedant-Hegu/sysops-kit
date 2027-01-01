
"""Alert history screen for SysOps Kit."""

from datetime import datetime

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Static

from app.core.monitoring import MonitoringService


class AlertHistoryScreen(Screen):

    CSS = """
    Screen {
        background: #050505;
        color: #c9c9c9;
    }

    #history-header {
        height: 2;
        padding: 0 1;
        color: #e3d4a5;
        text-style: bold;
    }

    #history-summary {
        height: 2;
        padding: 0 1;
        color: #bdbdbd;
    }

    #history-table {
        height: 1fr;
        margin: 0 1;
        border: solid #505050;
    }

    #history-footer {
        height: 1;
        padding: 0 1;
        color: #999999;
    }
    """

    def __init__(self, monitoring: MonitoringService):
        super().__init__()
        self.monitoring = monitoring

    def compose(self) -> ComposeResult:
        yield Static(
            "SYSOPS KIT  /  ALERT HISTORY",
            id="history-header",
        )

        yield Static(
            "Loading alert statistics...",
            id="history-summary",
        )

        yield DataTable(id="history-table")

        yield Static(
            "ESC  BACK TO DASHBOARD    Q  QUIT",
            id="history-footer",
        )

    def on_mount(self) -> None:
        table = self.query_one("#history-table", DataTable)

        table.add_columns(
            "TIME",
            "RESOURCE",
            "SEVERITY",
            "VALUE",
            "STATUS",
        )

        table.cursor_type = "row"

        self.populate_history()

    def populate_history(self) -> None:
        table = self.query_one("#history-table", DataTable)
        table.clear()

        history = self.monitoring.get_alert_history()
        active_alerts = {
            alert.resource: alert
            for alert in self.monitoring.alert_engine.get_active_alerts()
        }

        critical_count = sum(
            alert.severity == "critical"
            for alert in history
        )

        warning_count = sum(
            alert.severity == "warning"
            for alert in history
        )

        resolved_count = sum(
            alert.severity == "resolved"
            for alert in history
        )

        self.query_one("#history-summary", Static).update(
            f"TOTAL EVENTS: {len(history)}  |  "
            f"CRITICAL: {critical_count}  |  "
            f"WARNINGS: {warning_count}  |  "
            f"RECOVERIES: {resolved_count}"
        )

        for alert in reversed(history):
            timestamp = datetime.fromtimestamp(
                alert.timestamp
            ).strftime("%Y-%m-%d %H:%M:%S")

            if alert.severity == "resolved":
                status = "RESOLVED"
            elif (
                alert.resource in active_alerts
                and active_alerts[alert.resource].severity
                == alert.severity
            ):
                status = "ACTIVE"
            else:
                status = "CLEARED"

            table.add_row(
                timestamp,
                alert.resource.upper(),
                alert.severity.upper(),
                f"{alert.value:.1f}%",
                status,
            )

        if not history:
            table.add_row(
                "--",
                "NO ALERTS",
                "--",
                "--",
                "NORMAL",
            )

    def on_key(self, event) -> None:
        if event.key == "escape":
            self.app.pop_screen()
            event.stop()

        elif event.key == "q":
            self.app.exit()
            event.stop()
