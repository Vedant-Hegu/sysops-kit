from collections import deque
from statistics import mean

from rich.text import Text as RichText

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import DataTable, Input, Static

from app.core.metrics import MetricsCollector


class DashboardScreen(Screen):

    # btop's Braille symbol maps: one glyph encodes two adjacent samples.
    BRAILLE_UP = (
        " ", "⢀", "⢠", "⢰", "⢸",
        "⡀", "⣀", "⣠", "⣰", "⣸",
        "⡄", "⣄", "⣤", "⣴", "⣼",
        "⡆", "⣆", "⣦", "⣶", "⣾",
        "⡇", "⣇", "⣧", "⣷", "⣿",
    )

    BRAILLE_DOWN = (
        " ", "⠈", "⠘", "⠸", "⢸",
        "⠁", "⠉", "⠙", "⠹", "⢹",
        "⠃", "⠋", "⠛", "⠻", "⢻",
        "⠇", "⠏", "⠟", "⠿", "⢿",
        "⡇", "⡏", "⡟", "⡿", "⣿",
    )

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
        height: 15;
        margin: 0 1;
        padding: 0 1;
        border: solid #505050;
    }

    #cpu-heading {
        height: 1;
        color: #e3d4a5;
        text-style: bold;
    }

    #cpu-content {
        height: 10;
    }

    #cpu-graph-area {
        width: 68%;
        height: 1fr;
        padding-right: 1;
    }

    #cpu-graph {
        height: 1fr;
        color: #65c78b;
    }

    #cpu-side {
        width: 32%;
        height: 1fr;
        border-left: solid #303030;
        padding-left: 1;
    }

    #cpu-overview {
        height: 3;
        color: #c9c9c9;
    }

    #core-stats {
        height: 1fr;
        color: #bdbdbd;
    }

    #cpu-stats {
        height: 1;
        color: #bdbdbd;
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
        height: 43%;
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

    #network-content {
        height: 1fr;
    }

    #network-graphs {
        width: 1fr;
        height: 1fr;
    }

    #network-stats {
        width: 23;
        height: 1fr;
        border-left: solid #303030;
        padding-left: 1;
    }

    .network-label {
        height: 1;
        color: #bdbdbd;
    }

    .network-graph {
        height: 3;
        color: #70bde0;
    }

    .network-stat-title {
        height: 1;
        color: #e3d4a5;
        text-style: bold;
    }

    .network-stat {
        height: 1;
        color: #d0d0d0;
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

        self.collector = MetricsCollector()

        self.cpu_history = deque(maxlen=120)
        self.memory_history = deque(maxlen=120)
        self.download_history = deque(maxlen=120)
        self.upload_history = deque(maxlen=120)

        self.core_history = {}
        self.cpu_graph_scale = 20.0
        self.cpu_peak_hold = 0.0
        self.process_data = []
        self.sort_mode = "cpu"

    @staticmethod
    def clamp(value, low, high):
        return max(low, min(high, value))

    @staticmethod
    def graph_color(value, palette="cpu"):
        if palette == "cpu":
            if value >= 90:
                return "#ff6262"
            if value >= 75:
                return "#ed9658"
            if value >= 50:
                return "#e4d36b"
            if value >= 25:
                return "#a9d477"
            return "#69d69a"

        if palette == "download":
            return "#65c9e8"

        if palette == "upload":
            return "#b58be8"

        return "#d0d0d0"

    @staticmethod
    def resample(values, target_count):
        """Interpolate samples so the history fills the available plot width."""
        values = list(values)

        if not values:
            return [0.0] * target_count

        if len(values) == 1:
            return [float(values[0])] * target_count

        if target_count <= 1:
            return [float(values[-1])]

        output = []
        last_index = len(values) - 1

        for position in range(target_count):
            source_position = position * last_index / (target_count - 1)
            left = int(source_position)
            right = min(left + 1, last_index)
            fraction = source_position - left
            output.append(
                float(values[left]) * (1 - fraction)
                + float(values[right]) * fraction
            )

        return output

    @staticmethod
    def _sample_level(value, low, high, baseline=False):
        """Map a value into btop's five vertical Braille levels."""
        if value >= high:
            return 4

        if value <= low:
            return 1 if baseline else 0

        span = max(high - low, 1e-9)
        level = round((value - low) * 4 / span + 0.1)
        return max(0, min(4, level))

    @classmethod
    def _render_cpu_half(cls, pairs, height, inverted=False, palette="cpu"):
        """Render one half of the mirrored graph using btop's Braille map."""
        symbols = cls.BRAILLE_DOWN if inverted else cls.BRAILLE_UP
        rows = [RichText(no_wrap=True, overflow="crop") for _ in range(height)]

        for previous, current in pairs:
            for horizon in range(height):
                high = round(100 * (height - horizon) / height)
                low = round(100 * (height - horizon - 1) / height)
                baseline = horizon == height - 1

                left_level = cls._sample_level(
                    previous, low, high, baseline
                )
                right_level = cls._sample_level(
                    current, low, high, baseline
                )

                character = symbols[left_level * 5 + right_level]
                activity = max(previous, current)
                rows[horizon].append(
                    character,
                    style=cls.graph_color(activity, palette)
                )

        if inverted:
            rows.reverse()

        return rows

    @classmethod
    def make_cpu_scope(cls, values, width=70, height=3, scale=20.0):
        """Create a mirrored, filled oscilloscope-style CPU waveform."""
        width = max(12, width)
        height = max(2, height)
        scale = max(1.0, min(100.0, float(scale)))

        samples = [
            cls.clamp(float(value), 0.0, 100.0)
            for value in values
        ]

        if not samples:
            samples = [0.0]

        # Each Braille glyph stores two adjacent samples.
        interpolated = cls.resample(samples, width * 2)
        normalized = [
            cls.clamp(value / scale * 100.0, 0.0, 100.0)
            for value in interpolated
        ]

        pairs = [
            (normalized[index], normalized[index + 1])
            for index in range(0, len(normalized), 2)
        ]

        upper = cls._render_cpu_half(
            pairs, height, inverted=False, palette="cpu"
        )
        lower = cls._render_cpu_half(
            pairs, height, inverted=True, palette="cpu"
        )

        result = RichText(no_wrap=True, overflow="crop")

        # Upper trace.
        for row_index, row in enumerate(upper):
            result.append_text(row)
            result.append("\n")

        # A restrained centre axis gives the waveform an oscilloscope identity.
        for index in range(width):
            if index % 10 == 0:
                result.append("┼", style="#46514d")
            else:
                result.append("─", style="#303a35")

        # Lower mirrored trace.
        for row in lower:
            result.append("\n")
            result.append_text(row)

        return result

    @classmethod
    def make_btop_graph(
        cls,
        values,
        width=70,
        height=3,
        maximum=100,
        palette="cpu",
        mirrored=False,
        no_zero=True
    ):
        """Compact btop-style graph used by the existing mini history meters."""
        width = max(1, width)
        height = max(1, height)
        maximum = max(float(maximum), 0.001)

        samples = [
            cls.clamp(float(value), 0.0, maximum)
            for value in values
        ]
        interpolated = cls.resample(samples, width * 2)
        normalized = [
            cls.clamp(value / maximum * 100.0, 0.0, 100.0)
            for value in interpolated
        ]

        pairs = [
            (normalized[index], normalized[index + 1])
            for index in range(0, len(normalized), 2)
        ]

        upper = cls._render_cpu_half(
            pairs, height, inverted=False, palette=palette
        )
        if not mirrored:
            output = RichText(no_wrap=True, overflow="crop")
            for index, row in enumerate(upper):
                if index:
                    output.append("\n")
                output.append_text(row)
            return output

        lower = cls._render_cpu_half(
            pairs, height, inverted=True, palette=palette
        )
        output = RichText(no_wrap=True, overflow="crop")
        all_rows = upper + lower
        for index, row in enumerate(all_rows):
            if index:
                output.append("\n")
            output.append_text(row)
        return output

    @staticmethod
    def make_meter(percent, width=16):
        """Render btop-inspired segmented square meters."""
        percent = max(0.0, min(100.0, float(percent)))
        filled = round(width * percent / 100)
        bar = RichText(no_wrap=True)

        for index in range(width):
            if index < filled:
                position = (index + 1) / width
                if position < 0.65:
                    color = "#63d48b"
                elif position < 0.85:
                    color = "#d8d36a"
                else:
                    color = "#ed8757"
                bar.append("■", style=color)
            else:
                bar.append("■", style="#292d32")

        bar.append(f" {percent:.1f}%", style="#bcbcbc")
        return bar

    @staticmethod
    def graph_width(widget, fallback=40):
        try:
            return max(12, widget.size.width - 2)
        except Exception:
            return fallback

    def update_cpu_scale(self):
        """Adaptive range with a slow peak release to prevent scale flicker."""
        if not self.cpu_history:
            return self.cpu_graph_scale

        ordered = sorted(self.cpu_history)
        p95_index = min(
            len(ordered) - 1,
            int((len(ordered) - 1) * 0.95)
        )
        p95 = ordered[p95_index]
        latest = float(self.cpu_history[-1])

        # Peak hold decays slowly, so one old spike does not flatten
        # the waveform for the full two-minute history window.
        self.cpu_peak_hold = max(latest, self.cpu_peak_hold * 0.975)

        target = max(
            10.0,
            p95 * 1.35,
            self.cpu_peak_hold * 0.85
        )
        target = min(100.0, target)

        if target >= self.cpu_graph_scale:
            self.cpu_graph_scale = target
        else:
            self.cpu_graph_scale = max(
                target,
                self.cpu_graph_scale * 0.985
            )

        # Round the displayed scale to a clean value without exceeding 100%.
        steps = (10, 15, 20, 25, 30, 40, 50, 60, 75, 100)
        for step in steps:
            if self.cpu_graph_scale <= step:
                return float(step)

        return 100.0

    def compose(self) -> ComposeResult:
        yield Static(
            "SYSOPS KIT  /  SYSTEM MONITORING",
            id="header"
        )

        yield Static(
            "INITIALIZING...",
            id="system-info"
        )

        with Vertical(id="cpu-panel"):
            yield Static(
                "CPU  /  PERFORMANCE  /  HISTORY 120s",
                id="cpu-heading"
            )

            with Horizontal(id="cpu-content"):
                with Vertical(id="cpu-graph-area"):
                    yield Static("", id="cpu-graph")

                with Vertical(id="cpu-side"):
                    yield Static("--", id="cpu-overview")
                    yield Static("--", id="core-stats")

            yield Static("--", id="cpu-stats")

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
                        yield Static("--", id="disk-used", classes="panel-detail")
                        yield Static("", id="disk-meter", classes="meter")
                        yield Static("--", id="disk-free", classes="panel-detail")

                with Vertical(id="network-panel", classes="panel"):
                    yield Static(
                        "NETWORK  /  LIVE TRAFFIC",
                        classes="panel-title"
                    )

                    with Horizontal(id="network-content"):
                        with Vertical(id="network-graphs"):
                            yield Static("▼ DOWNLOAD", classes="network-label")
                            yield Static("", id="network-down-graph", classes="network-graph")
                            yield Static("▲ UPLOAD", classes="network-label")
                            yield Static("", id="network-up-graph", classes="network-graph")

                        with Vertical(id="network-stats"):
                            yield Static("CURRENT", classes="network-stat-title")
                            yield Static("--", id="download-current", classes="network-stat")
                            yield Static("--", id="upload-current", classes="network-stat")
                            yield Static("TOTAL", classes="network-stat-title")
                            yield Static("--", id="network-rx", classes="network-stat")
                            yield Static("--", id="network-tx", classes="network-stat")

            with Vertical(id="right-column"):
                with Vertical(id="process-panel"):
                    yield Static(
                        "PROCESS MANAGER  /  CPU",
                        id="process-title"
                    )
                    yield Input(
                        placeholder="Filter: process / PID / user",
                        id="process-search"
                    )
                    yield DataTable(id="process-table")

        yield Static(
            "/ SEARCH   C CPU SORT   M MEM SORT   R REFRESH   Q QUIT",
            id="footer"
        )

    def on_mount(self):
        table = self.query_one("#process-table", DataTable)
        table.add_columns(
            "PID",
            "PROCESS",
            "USER",
            "MEM",
            "CPU",
            "STATUS"
        )
        table.cursor_type = "row"

        self.refresh_dashboard()
        self.set_interval(1, self.refresh_dashboard)

    def update_cpu_graphs(self, cpu):
        graph_widget = self.query_one("#cpu-graph", Static)
        width = self.graph_width(graph_widget, fallback=60)
        scale = self.update_cpu_scale()

        graph_widget.update(
            self.make_cpu_scope(
                self.cpu_history,
                width=width,
                height=3,
                scale=scale
            )
        )

        self.query_one("#cpu-heading", Static).update(
            f"CPU  /  OSCILLOSCOPE  /  "
            f"HISTORY {len(self.cpu_history)}/{self.cpu_history.maxlen}s  /  "
            f"AUTO SCALE 0–{scale:g}%"
        )

        usage = cpu["usage"]
        overview = RichText(no_wrap=True)
        overview.append(f"CPU {usage:.1f}%\n", style="#e0e0e0")
        overview.append_text(self.make_meter(usage, width=15))
        overview.append(
            f"\nLOAD {cpu['load_average'][0]:.2f}",
            style="#bdbdbd"
        )

        self.query_one("#cpu-overview", Static).update(overview)

        core_text = RichText(no_wrap=True)
        for index, value in enumerate(cpu["per_core"]):
            if index not in self.core_history:
                self.core_history[index] = deque(maxlen=60)

            history = self.core_history[index]
            history.append(value)

            core_text.append(f"C{index} ", style="#c9c9c9")
            core_text.append_text(
                self.make_btop_graph(
                    history,
                    width=12,
                    height=1,
                    maximum=100,
                    palette="cpu"
                )
            )
            core_text.append(f" {value:4.1f}%\n", style="#a9a9a9")

        self.query_one("#core-stats", Static).update(core_text)

        self.query_one("#cpu-stats", Static).update(
            f"NOW {usage:.1f}%  |  "
            f"AVG {mean(self.cpu_history):.1f}%  |  "
            f"PEAK {max(self.cpu_history):.1f}%  |  "
            f"CORES {cpu['core_count']}"
        )

    def update_network_graphs(self, network):
        download = network["download_speed"] / 1024
        upload = network["upload_speed"] / 1024

        self.download_history.append(download)
        self.upload_history.append(upload)

        down_scale = max(
            0.5,
            max(self.download_history, default=0) * 1.15
        )
        up_scale = max(
            0.5,
            max(self.upload_history, default=0) * 1.15
        )

        down_width = self.graph_width(
            self.query_one("#network-down-graph", Static),
            fallback=30
        )
        up_width = self.graph_width(
            self.query_one("#network-up-graph", Static),
            fallback=30
        )

        self.query_one("#network-down-graph", Static).update(
            self.make_btop_graph(
                self.download_history,
                width=down_width,
                height=1,
                maximum=down_scale,
                palette="download"
            )
        )

        self.query_one("#network-up-graph", Static).update(
            self.make_btop_graph(
                self.upload_history,
                width=up_width,
                height=1,
                maximum=up_scale,
                palette="upload"
            )
        )

        self.query_one("#download-current", Static).update(
            f"↓ {download:.1f} KB/s"
        )
        self.query_one("#upload-current", Static).update(
            f"↑ {upload:.1f} KB/s"
        )
        self.query_one("#network-rx", Static).update(
            f"RX {self.collector.format_bytes(network['total_received'])}"
        )
        self.query_one("#network-tx", Static).update(
            f"TX {self.collector.format_bytes(network['total_sent'])}"
        )

    def refresh_dashboard(self):
        data = self.collector.collect_all()

        cpu = data["cpu"]
        memory = data["memory"]
        disk = data["disk"]
        network = data["network"]
        system = data["system"]

        self.cpu_history.append(cpu["usage"])
        self.memory_history.append(memory["percent"])

        self.query_one("#system-info", Static).update(
            f"{system['hostname']}  |  "
            f"{cpu['core_count']} CORES  |  "
            f"LOAD {cpu['load_average'][0]:.2f}  |  "
            f"UPTIME {system['uptime'] / 3600:.1f} H"
        )

        self.update_cpu_graphs(cpu)

        # MEMORY
        self.query_one("#memory-total", Static).update(
            f"Total: {self.collector.format_bytes(memory['total'])}"
        )
        self.query_one("#memory-used", Static).update(
            f"Used: {self.collector.format_bytes(memory['used'])}"
        )
        self.query_one("#memory-meter", Static).update(
            self.make_meter(memory["percent"], width=16)
        )
        self.query_one("#memory-available", Static).update(
            f"Available: {self.collector.format_bytes(memory['available'])}"
        )
        self.query_one("#swap-info", Static).update(
            f"Swap: {self.collector.format_bytes(memory['swap_used'])} / "
            f"{self.collector.format_bytes(memory['swap_total'])}"
        )
        self.query_one("#swap-meter", Static).update(
            self.make_meter(memory["swap_percent"], width=16)
        )

        # DISK
        self.query_one("#disk-name", Static).update(
            "/  (root filesystem)"
        )
        self.query_one("#disk-used", Static).update(
            f"Used: {self.collector.format_bytes(disk['used'])}"
        )
        self.query_one("#disk-meter", Static).update(
            self.make_meter(disk["percent"], width=16)
        )
        self.query_one("#disk-free", Static).update(
            f"Free: {self.collector.format_bytes(disk['free'])}"
        )

        # NETWORK
        self.update_network_graphs(network)

        # PROCESS MANAGER
        self.process_data = data["processes"]
        self.update_process_table()

    def update_process_table(self):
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

        if self.sort_mode == "memory":
            filtered.sort(
                key=lambda process: process["memory_percent"],
                reverse=True
            )
        else:
            filtered.sort(
                key=lambda process: process["cpu_percent"],
                reverse=True
            )

        table.clear(columns=False)

        for process in filtered:
            table.add_row(
                str(process["pid"]),
                process["name"][:16],
                process["username"][:10],
                f"{process['memory_percent']:.1f}",
                f"{process['cpu_percent']:.1f}",
                process["status"][:9]
            )

        self.query_one("#process-title", Static).update(
            f"PROCESS MANAGER  /  {self.sort_mode.upper()}  /  "
            f"{len(filtered)} PROCESSES"
        )

    def on_input_changed(self, event: Input.Changed):
        if event.input.id == "process-search":
            self.update_process_table()

    def on_key(self, event):
        search = self.query_one("#process-search", Input)

        if self.focused is search:
            return

        if event.key == "q":
            self.app.exit()
        elif event.key == "r":
            self.refresh_dashboard()
        elif event.key == "c":
            self.sort_mode = "cpu"
            self.update_process_table()
        elif event.key == "m":
            self.sort_mode = "memory"
            self.update_process_table()
        elif event.key == "slash":
            search.focus()
