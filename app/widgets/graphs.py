
"""
SysOps Kit graph widgets.

- CPU: rainbow mirrored historical waveform.
- Network: purple/pink mirrored historical waveform.
- Per-core: compact historical activity graphs.
"""

from __future__ import annotations

from typing import List

from rich.console import RenderableType
from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import Static

from app.core.braille import BrailleGraph, default_gradient


def interpolate_gradient(position: float, stops: List[str]) -> str:
    """Interpolate between hexadecimal colour stops."""

    position = max(0.0, min(1.0, position))

    scaled = position * (len(stops) - 1)
    index = min(int(scaled), len(stops) - 2)
    fraction = scaled - index

    first = stops[index].lstrip("#")
    second = stops[index + 1].lstrip("#")

    rgb1 = tuple(
        int(first[i:i + 2], 16)
        for i in (0, 2, 4)
    )

    rgb2 = tuple(
        int(second[i:i + 2], 16)
        for i in (0, 2, 4)
    )

    rgb = tuple(
        round(a + (b - a) * fraction)
        for a, b in zip(rgb1, rgb2)
    )

    return "#{:02x}{:02x}{:02x}".format(*rgb)


RAINBOW = [
    "#ff4d6d",
    "#ff9f43",
    "#ffe66d",
    "#54e38e",
    "#36d1dc",
    "#4d96ff",
    "#b56bff",
    "#ff5ec4",
]

NETWORK_COLORS = [
    "#6d28d9",
    "#8b5cf6",
    "#a78bfa",
    "#d8a4ff",
    "#f0abfc",
    "#fb7185",
]


def rainbow_gradient(position: float) -> str:
    """Red -> orange -> yellow -> green -> cyan -> blue -> purple."""
    return interpolate_gradient(position, RAINBOW)


def network_gradient(position: float) -> str:
    """Purple -> violet -> lavender -> pink."""
    return interpolate_gradient(position, NETWORK_COLORS)


class CpuGraph(Static):
    """Full-width rainbow CPU waveform with a mirrored centre line."""

    DEFAULT_CSS = """
    CpuGraph {
        height: 100%;
        width: 100%;
        background: #0a0a0a;
        color: #d0d0d0;
        border: solid #303030;
        border-title-color: #9fd3ff;
        border-title-style: bold;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.border_title = "CPU"

        self._graph = BrailleGraph(
            width_cells=10,
            height_cells=3,
            mirrored=True,
            color_fn=rainbow_gradient,
            samples_per_cell=True,
            show_baseline=True,
            color_by_position=True,
            minimum_visible=True,
        )

        self._values: List[float] = []
        self._current = 0.0

    def update_data(
        self,
        cpu_total: float,
        history: List[float],
    ) -> None:

        self._current = cpu_total

        # Auto-scale recent CPU history while retaining a 15% floor.
        # This makes low CPU activity visible without inventing samples.
        peak = max(history, default=0.0)
        scale = max(15.0, peak)

        self._values = [
            max(0.0, min(1.0, value / scale))
            for value in history
        ]

        self.border_title = f"CPU  {cpu_total:5.1f}%"
        self.refresh()

    def on_mount(self) -> None:
        self._resize_graph()

    def on_resize(self) -> None:
        self._resize_graph()
        self.refresh()

    def _resize_graph(self) -> None:
        self._graph.resize(
            max(1, self.size.width - 2),
            max(1, self.size.height - 2),
        )

    def render(self) -> RenderableType:
        self._resize_graph()

        # Render the coloured baseline even before samples arrive.
        return self._graph.render(self._values)


class NetGraph(Static):
    """Full-width mirrored purple/pink network waveform."""

    DEFAULT_CSS = """
    NetGraph {
        height: 1fr;
        width: 100%;
        background: #0a0a0a;
        border: solid #303030;
        border-title-style: bold;
    }
    """

    def __init__(
        self,
        label: str,
        color: str = "#a78bfa",
        **kwargs,
    ):
        super().__init__(**kwargs)

        self._label_base = label
        self._requested_color = color
        self.border_title = label

        self._graph = BrailleGraph(
            width_cells=10,
            height_cells=3,
            mirrored=True,
            color_fn=network_gradient,
            samples_per_cell=True,
            show_baseline=True,
            color_by_position=True,
            minimum_visible=True,
        )

        self._values: List[float] = []

    @staticmethod
    def _human_rate(bps: float) -> str:
        units = ["B/s", "KB/s", "MB/s", "GB/s"]
        value = max(0.0, bps)

        for unit in units:
            if value < 1024 or unit == units[-1]:
                return f"{value:6.1f} {unit}"

            value /= 1024

        return f"{value:.1f} GB/s"

    def update_data(
        self,
        rate_bps: float,
        history: List[float],
    ) -> None:

        peak = max(history, default=0.0)

        self._values = [
            min(1.0, max(0.0, value / peak))
            if peak > 0
            else 0.0
            for value in history
        ]

        self.border_title = (
            f"{self._label_base}  {self._human_rate(rate_bps)}"
        )

        self.refresh()

    def on_mount(self) -> None:
        self._resize_graph()

    def on_resize(self) -> None:
        self._resize_graph()
        self.refresh()

    def _resize_graph(self) -> None:
        self._graph.resize(
            max(1, self.size.width - 2),
            max(1, self.size.height - 2),
        )

    def render(self) -> RenderableType:
        self._resize_graph()
        return self._graph.render(self._values)


class CoreRow(Static):
    """One logical core with a compact activity history."""

    DEFAULT_CSS = """
    CoreRow {
        height: 1;
        width: 100%;
        background: #0a0a0a;
    }
    """

    def __init__(self, core_index: int, **kwargs):
        super().__init__(**kwargs)

        self.core_index = core_index

        self._graph = BrailleGraph(
            width_cells=8,
            height_cells=1,
            mirrored=False,
            color_fn=default_gradient,
        )

        self._pct = 0.0
        self._values: List[float] = []

    def update_data(
        self,
        pct: float,
        history: List[float],
    ) -> None:

        self._pct = pct

        self._values = [
            max(0.0, min(1.0, value / 100.0))
            for value in history
        ]

        self.refresh()

    def render(self) -> RenderableType:
        self._graph.resize(
            max(1, self.size.width - 7),
            1,
        )

        label = Text(f"C{self.core_index} ")

        label.append(
            f"{self._pct:5.1f}% ",
            style=default_gradient(self._pct / 100.0),
        )

        if self._values:
            label.append(self._graph.render(self._values))

        return label


class CoreGrid(Widget):
    """Scrollable grid of per-core historical activity graphs."""

    DEFAULT_CSS = """
    CoreGrid {
        height: 100%;
        width: 2fr;
        background: #0a0a0a;
        border: solid #303030;
        border-title-color: #9fd3ff;
        border-title-style: bold;
        overflow-y: auto;
    }
    """

    def __init__(self, core_count: int, **kwargs):
        super().__init__(**kwargs)

        self.border_title = "CORES"
        self._core_count = core_count
        self._rows: List[CoreRow] = []

    def compose(self) -> ComposeResult:
        with Vertical():
            for index in range(self._core_count):
                row = CoreRow(index)
                self._rows.append(row)
                yield row

    def update_data(
        self,
        per_core: List[float],
        history: List,
    ) -> None:

        for index, row in enumerate(self._rows):
            if index < len(per_core) and index < len(history):
                row.update_data(
                    per_core[index],
                    list(history[index]),
                )
