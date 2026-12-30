"""
app/widgets/meters.py

Compact horizontal segmented meters (block characters, multi-colour
thresholds) used for memory, swap and disk usage -- the btop-style
alternative to a plain Rich ProgressBar.
"""
from __future__ import annotations

from typing import List

from rich.console import RenderableType
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Static

FULL_BLOCK = "\u2588"
LEVEL_COLORS = (
    (0.85, "bold red"),
    (0.60, "bold yellow"),
    (0.0, "bold green"),
)


def _color_for(fraction: float) -> str:
    for threshold, color in LEVEL_COLORS:
        if fraction >= threshold:
            return color
    return "green"


def human_bytes(n: int) -> str:
    units = ["B", "K", "M", "G", "T"]
    val = float(n)
    for u in units:
        if val < 1024 or u == units[-1]:
            return f"{val:.1f}{u}"
        val /= 1024
    return f"{val:.1f}T"


class SegmentedMeter(Static):
    """
    A single-line meter: [label]  [████████░░░░░░░░]  used/total (pct%)
    Segments fill left-to-right; colour reflects the overall percent used,
    matching btop's threshold-coloured block meters.
    """

    DEFAULT_CSS = """
    SegmentedMeter {
        height: 1;
        width: 100%;
        background: #0a0a0a;
    }
    """

    def __init__(self, label: str, width_chars: int = 24, **kwargs):
        super().__init__(**kwargs)
        self.label = label
        self.width_chars = width_chars
        self._percent = 0.0
        self._detail = ""

    def update_data(self, percent: float, detail: str = "") -> None:
        self._percent = max(0.0, min(100.0, percent))
        self._detail = detail
        self.refresh()

    def render(self) -> RenderableType:
        filled = round((self._percent / 100.0) * self.width_chars)
        filled = max(0, min(self.width_chars, filled))
        color = _color_for(self._percent / 100.0)

        text = Text()
        text.append(f"{self.label:<10}", style="bold #9fd3ff")
        text.append(FULL_BLOCK * filled, style=color)
        text.append("\u2591" * (self.width_chars - filled), style="#303030")
        text.append(f" {self._percent:5.1f}% ", style=color)
        if self._detail:
            text.append(f" {self._detail}", style="dim")
        return text


class MemoryPanel(Widget):
    """Memory, swap and per-disk meters grouped into one panel."""

    DEFAULT_CSS = """
    MemoryPanel {
        height: 100%;
        width: 100%;
        background: #0a0a0a;
        border: solid #303030;
        border-title-color: #9fd3ff;
        border-title-style: bold;
        padding: 0 1;
        overflow-y: auto;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.border_title = "MEM / SWAP / DISK"
        self.mem_meter = SegmentedMeter("MEM", width_chars=28)
        self.swap_meter = SegmentedMeter("SWAP", width_chars=28)
        self._disk_meters: List[SegmentedMeter] = []
        self._disk_container: Vertical | None = None

    def compose(self) -> ComposeResult:
        yield self.mem_meter
        yield self.swap_meter
        self._disk_container = Vertical(id="disk-meters")
        yield self._disk_container

    def update_data(
        self,
        mem_used: int,
        mem_total: int,
        mem_percent: float,
        swap_used: int,
        swap_total: int,
        swap_percent: float,
        disks: List[dict],
    ) -> None:
        self.mem_meter.update_data(
            mem_percent, f"{human_bytes(mem_used)}/{human_bytes(mem_total)}"
        )
        self.swap_meter.update_data(
            swap_percent,
            f"{human_bytes(swap_used)}/{human_bytes(swap_total)}" if swap_total else "none",
        )

        if self._disk_container is None:
            return

        # Grow the pool of disk meters lazily; avoid tearing down/rebuilding
        # widgets every tick (that would cause flicker).
        while len(self._disk_meters) < len(disks):
            m = SegmentedMeter("DISK", width_chars=28)
            self._disk_meters.append(m)
            self._disk_container.mount(m)

        for i, d in enumerate(disks):
            m = self._disk_meters[i]
            mount = d["mountpoint"]
            short = mount if len(mount) <= 10 else "…" + mount[-9:]
            m.label = short
            m.update_data(d["percent"], f"{human_bytes(d['used'])}/{human_bytes(d['total'])}")

        # Hide any surplus meters left over from a disk that disappeared
        # (e.g. an unmounted removable drive) without destroying them.
        for i in range(len(disks), len(self._disk_meters)):
            self._disk_meters[i].display = False
        for i in range(len(disks)):
            self._disk_meters[i].display = True
