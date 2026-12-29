
"""
High-resolution Unicode Braille graph renderer for SysOps Kit.

Supports:
- One historical sample per terminal cell.
- Mirrored waveforms.
- Always-visible centre baselines.
- Horizontal colour gradients.
- Minimum visibility for non-zero activity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Sequence

from rich.text import Text


_DOT_BITS = {
    (0, 0): 0x01,
    (0, 1): 0x02,
    (0, 2): 0x04,
    (0, 3): 0x40,
    (1, 0): 0x08,
    (1, 1): 0x10,
    (1, 2): 0x20,
    (1, 3): 0x80,
}

_BRAILLE_BASE = 0x2800

SUBCOLS_PER_CELL = 2
SUBROWS_PER_CELL = 4

ColorFn = Callable[[float], str]


def default_gradient(value: float) -> str:
    """Green -> yellow -> red activity gradient."""
    if value >= 0.85:
        return "bold red"
    if value >= 0.60:
        return "bold yellow"
    if value >= 0.35:
        return "bold green"
    return "green"


def fixed_color(color: str) -> ColorFn:
    """Return a constant colour function."""
    return lambda _value: color


@dataclass
class BrailleGraph:
    """
    Braille graph renderer.

    When samples_per_cell=True, one real sample occupies one terminal
    character cell (two Braille sub-columns). This prevents short
    histories from occupying only half the graph width.

    show_baseline=True draws a continuous centre line, even before
    historical samples have accumulated.
    """

    width_cells: int
    height_cells: int
    mirrored: bool = False
    inverted: bool = False
    color_fn: ColorFn = field(default_factory=lambda: default_gradient)

    samples_per_cell: bool = False
    show_baseline: bool = False
    color_by_position: bool = False
    minimum_visible: bool = False

    def resize(self, width_cells: int, height_cells: int) -> None:
        self.width_cells = max(1, width_cells)
        self.height_cells = max(1, height_cells)

    @property
    def max_samples(self) -> int:
        if self.samples_per_cell:
            return max(1, self.width_cells)
        return max(1, self.width_cells * SUBCOLS_PER_CELL)

    def render(self, values: Sequence[float]) -> Text:
        px_w = self.width_cells * SUBCOLS_PER_CELL
        px_h = self.height_cells * SUBROWS_PER_CELL

        samples = list(values)

        columns: List[List[tuple]] = [[] for _ in range(px_w)]

        # Continuous centre baseline, including empty history positions.
        if self.show_baseline and self.mirrored:
            baseline_row = px_h // 2

            for col in range(px_w):
                position = col / max(1, px_w - 1)

                color_value = (
                    position if self.color_by_position else 0.0
                )

                color = self.color_fn(color_value)
                columns[col].append((baseline_row, color))

        if self.samples_per_cell:
            samples = samples[-self.width_cells:]
            pad_cells = self.width_cells - len(samples)

            for index, raw in enumerate(samples):
                value = (
                    0.0 if raw is None
                    else max(0.0, min(1.0, float(raw)))
                )

                cell_index = pad_cells + index

                for sub_column in range(SUBCOLS_PER_CELL):
                    col = cell_index * SUBCOLS_PER_CELL + sub_column

                    position = col / max(1, px_w - 1)

                    color_value = (
                        position if self.color_by_position else value
                    )

                    color = self.color_fn(color_value)

                    self._plot_value(
                        columns[col],
                        value,
                        px_h,
                        color,
                    )

        else:
            samples = samples[-px_w:]
            pad = px_w - len(samples)

            for index, raw in enumerate(samples):
                col = pad + index

                value = (
                    0.0 if raw is None
                    else max(0.0, min(1.0, float(raw)))
                )

                position = col / max(1, px_w - 1)

                color_value = (
                    position if self.color_by_position else value
                )

                color = self.color_fn(color_value)

                self._plot_value(
                    columns[col],
                    value,
                    px_h,
                    color,
                )

        # Convert Braille sub-pixels into terminal characters.
        codes = [
            [0] * self.width_cells
            for _ in range(self.height_cells)
        ]

        styles = [
            [None] * self.width_cells
            for _ in range(self.height_cells)
        ]

        for px_col in range(px_w):
            cell_col = px_col // SUBCOLS_PER_CELL
            sub_col = px_col % SUBCOLS_PER_CELL

            for px_row, color in columns[px_col]:
                cell_row = px_row // SUBROWS_PER_CELL
                sub_row = px_row % SUBROWS_PER_CELL

                codes[cell_row][cell_col] |= _DOT_BITS[
                    (sub_col, sub_row)
                ]

                # The rightmost plotted sample determines the cell colour.
                styles[cell_row][cell_col] = color

        result = Text()

        for row in range(self.height_cells):
            for col in range(self.width_cells):
                code = codes[row][col]

                if code == 0:
                    result.append(" ")
                else:
                    character = chr(_BRAILLE_BASE + code)
                    result.append(
                        character,
                        style=styles[row][col] or "green",
                    )

            if row != self.height_cells - 1:
                result.append("\n")

        return result

    def _plot_value(
        self,
        column: List[tuple],
        value: float,
        pixel_height: int,
        color: str,
    ) -> None:

        if self.mirrored:
            half = max(1, pixel_height // 2)

            count = round(value * half)

            if self.minimum_visible and value > 0:
                count = max(1, count)

            center_top = pixel_height // 2 - 1
            center_bottom = pixel_height // 2

            for offset in range(count):
                upper = center_top - offset
                lower = center_bottom + offset

                if 0 <= upper < pixel_height:
                    column.append((upper, color))

                if 0 <= lower < pixel_height:
                    column.append((lower, color))

        else:
            count = round(value * pixel_height)

            if self.minimum_visible and value > 0:
                count = max(1, count)

            for offset in range(count):
                row = (
                    offset
                    if self.inverted
                    else pixel_height - 1 - offset
                )

                if 0 <= row < pixel_height:
                    column.append((row, color))
