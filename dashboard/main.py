
from datetime import datetime
import time

import psutil

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Footer, Static, DataTable


def bar(percent, width=24):
    percent = max(0, min(100, percent))
    filled = round(percent / 100 * width)
    return "█" * filled + "░" * (width - filled)

def sparkline(values, maximum=100):
    blocks = "▁▂▃▄▅▆▇█"

    if not values:
        return "Waiting for samples..."

    result = ""

    for value in values:
        level = int((value / maximum) * 7)
        level = max(0, min(7, level))
        result += blocks[level]

    return result


def size(value):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


class SysOpsDashboard(App):
    TITLE = "SYSOPS KIT"
    SUB_TITLE = "SYSTEM OPERATIONS CONSOLE"

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh", "Refresh"),
    ]

    CSS = """
    Screen {
        background: #090d18;
        color: #d6deeb;
    }

    Header {
        background: #111a2b;
        color: #00e5ff;
    }

    Footer {
        background: #111a2b;
    }

    #identity {
        height: 3;
        padding: 0 1;
        background: #111a2b;
        color: #9aaac0;
        content-align: left middle;
    }

    #metrics {
        height: 15;
        layout: horizontal;
    }

    .metric {
        width: 1fr;
        height: 1fr;
        margin: 1 1 0 1;
        padding: 1;
        border: round #24516a;
        background: #0e1726;
    }

    .metric-title {
        color: #00e5ff;
        text-style: bold;
    }

    .metric-value {
        color: #ffffff;
        text-style: bold;
    }

    #lower {
        height: 1fr;
        layout: horizontal;
    }

    #process-panel {
        width: 2fr;
        margin: 1;
        padding: 1;
        border: round #24516a;
        background: #0e1726;
    }

    #admin-panel {
        width: 1fr;
        margin: 1;
        padding: 1;
        border: round #7045a0;
        background: #0e1726;
    }

    .section-title {
        color: #c792ea;
        text-style: bold;
        padding-bottom: 1;
    }

    DataTable {
        height: 1fr;
        background: #0e1726;
    }

    #admin-content {
        color: #d6deeb;
        padding: 1 0;
    }

    #health {
        height: 3;
        padding: 1;
        color: #00ff9c;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()

        yield Static("INITIALIZING SYSTEM...", id="identity")

        with Horizontal(id="metrics"):
            with Vertical(classes="metric"):
                yield Static("CPU", classes="metric-title")
                yield Static("Loading...", id="cpu")
                yield Static("Waiting for CPU samples...", id="cpu-history")

            with Vertical(classes="metric"):
                yield Static("MEMORY", classes="metric-title")
                yield Static("Loading...", id="memory")

            with Vertical(classes="metric"):
                yield Static("STORAGE", classes="metric-title")
                yield Static("Loading...", id="disk")

            with Vertical(classes="metric"):
                yield Static("NETWORK", classes="metric-title")
                yield Static("Loading...", id="network")

        with Horizontal(id="lower"):
            with Vertical(id="process-panel"):
                yield Static("TOP PROCESSES", classes="section-title")
                yield DataTable(id="process-table")

            with Vertical(id="admin-panel"):
                yield Static("SYSTEM OPERATIONS", classes="section-title")
                yield Static(
                    "[1] System Information\n"
                    "[2] Process Monitor\n"
                    "[3] Health Check\n"
                    "[4] System Logs\n"
                    "[5] Alert History\n"
                    "[6] Run All Modules\n\n"
                    "──────────────────\n"
                    "R  Refresh metrics\n"
                    "Q  Quit dashboard",
                    id="admin-content",
                )
                yield Static("HEALTH: CHECKING", id="health")

        yield Footer()

    def on_mount(self):
        self.cpu_history = []
        table = self.query_one("#process-table", DataTable)
        table.add_columns("PID", "PROCESS", "CPU %", "MEM %")
        table.cursor_type = "row"

        self.previous_net = psutil.net_io_counters()
        self.previous_time = time.monotonic()

        psutil.cpu_percent(interval=None)
        psutil.cpu_percent(interval=None, percpu=True)

        self.refresh_metrics()
        self.set_interval(1.0, self.refresh_metrics)

    def action_refresh(self):
        self.refresh_metrics()

    def refresh_metrics(self):
        cpu = psutil.cpu_percent(interval=None)
        self.cpu_history.append(cpu)
        self.cpu_history = self.cpu_history[-40:]
        cores = psutil.cpu_percent(interval=None, percpu=True)

        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk = psutil.disk_usage("/")

        current_net = psutil.net_io_counters()
        current_time = time.monotonic()
        elapsed = max(current_time - self.previous_time, 0.001)

        download = (
            current_net.bytes_recv - self.previous_net.bytes_recv
        ) / elapsed

        upload = (
            current_net.bytes_sent - self.previous_net.bytes_sent
        ) / elapsed

        self.previous_net = current_net
        self.previous_time = current_time

        uptime = time.time() - psutil.boot_time()
        hours, remainder = divmod(int(uptime), 3600)
        days, hours = divmod(hours, 24)
        minutes = remainder // 60

        load = psutil.getloadavg()
        hostname = __import__("socket").gethostname()

        self.query_one("#identity", Static).update(
            f"HOST: {hostname}   |   "
            f"UPTIME: {days}d {hours}h {minutes}m   |   "
            f"TIME: {datetime.now().strftime('%H:%M:%S')}   |   "
            f"LOAD: {load[0]:.2f} {load[1]:.2f} {load[2]:.2f}"
        )

        self.query_one("#cpu", Static).update(
            f"[bold white]{cpu:.1f}%[/]\n"
            f"[#00e5ff]{bar(cpu)}[/]\n\n"
            + "\n".join(
                f"Core {i}: {value:5.1f}%"
                for i, value in enumerate(cores)
            )
        )

        self.query_one("#cpu-history", Static).update(
            "[bold #00e5ff]CPU HISTORY (40s)[/]\n"
            f"[#00e5ff]{sparkline(self.cpu_history)}[/]"
        )

        self.query_one("#memory", Static).update(
            f"[bold white]{memory.percent:.1f}%[/]\n"
            f"[#c792ea]{bar(memory.percent)}[/]\n\n"
            f"Used: {size(memory.used)}\n"
            f"Total: {size(memory.total)}\n"
            f"Swap: {swap.percent:.1f}%"
        )

        self.query_one("#disk", Static).update(
            f"[bold white]{disk.percent:.1f}%[/]\n"
            f"[#00ff9c]{bar(disk.percent)}[/]\n\n"
            f"Used: {size(disk.used)}\n"
            f"Free: {size(disk.free)}\n"
            f"Total: {size(disk.total)}"
        )

        self.query_one("#network", Static).update(
            "[bold white]LIVE TRAFFIC[/]\n\n"
            f"[#00ff9c]↓ {size(download)}/s[/]\n"
            f"[#c792ea]↑ {size(upload)}/s[/]\n\n"
            f"Received: {size(current_net.bytes_recv)}\n"
            f"Sent: {size(current_net.bytes_sent)}"
        )

        table = self.query_one("#process-table", DataTable)
        table.clear(columns=False)

        processes = []
        for proc in psutil.process_iter(
            ["pid", "name", "memory_percent"]
        ):
            try:
                processes.append((
                    proc.info["pid"],
                    proc.info["name"] or "Unknown",
                    proc.cpu_percent(None),
                    proc.info["memory_percent"] or 0,
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        processes.sort(key=lambda p: p[2], reverse=True)

        for pid, name, cpu_usage, mem_usage in processes[:12]:
            table.add_row(
                str(pid),
                name[:22],
                f"{cpu_usage:.1f}",
                f"{mem_usage:.1f}",
            )

        if disk.percent >= 90 or memory.percent >= 90:
            status = "[bold red]● CRITICAL[/]"
        elif disk.percent >= 75 or memory.percent >= 75:
            status = "[bold yellow]● WARNING[/]"
        else:
            status = "[bold green]● HEALTHY[/]"

        self.query_one("#health", Static).update(
            f"HEALTH: {status}"
        )


if __name__ == "__main__":
    SysOpsDashboard().run()
