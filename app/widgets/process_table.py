"""Incrementally updated process manager widget."""
from __future__ import annotations

from typing import Dict, List, Set

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import DataTable, Input

from app.core.metrics import ProcessInfo
from app.widgets.meters import human_bytes

SORT_KEYS = {
    "cpu": lambda process: process.cpu_percent,
    "mem": lambda process: process.memory_percent,
}


class ProcessTable(Widget):
    """PID-keyed process table with live search and numeric sorting."""

    DEFAULT_CSS = """
    ProcessTable {
        height: 1fr;
        min-height: 8;
        width: 1fr;
        background: #050505;
        border: solid #454545;
        padding: 0 1;
    }
    ProcessTable Input {
        height: 1;
        min-height: 1;
        border: none;
        background: #101010;
        color: #d0d0d0;
    }
    ProcessTable DataTable {
        height: 1fr;
        background: #050505;
    }
    """

    MAX_ROWS = 300

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.border_title = "PROCESSES  /  C CPU  M MEMORY  / SEARCH"
        self.sort_by = "cpu"
        self.filter_text = ""
        self.table = DataTable(zebra_stripes=False, cursor_type="row")
        self.search = Input(placeholder="Filter by process, PID or username…")
        self._known_pids: Set[int] = set()
        self._col_keys: Dict[str, object] = {}
        self._last_processes: List[ProcessInfo] = []

    def compose(self) -> ComposeResult:
        with Vertical():
            yield self.search
            yield self.table

    def on_mount(self) -> None:
        self._col_keys["pid"] = self.table.add_column("PID", width=8)
        self._col_keys["name"] = self.table.add_column("PROCESS", width=24)
        self._col_keys["user"] = self.table.add_column("USER", width=14)
        self._col_keys["mem"] = self.table.add_column("MEM", width=10)
        self._col_keys["mem_pct"] = self.table.add_column("MEM%", width=7)
        self._col_keys["cpu_pct"] = self.table.add_column("CPU%", width=7)
        self._col_keys["status"] = self.table.add_column("STATUS", width=10)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input is self.search:
            self.filter_text = event.value.strip().casefold()
            self.update_data(self._last_processes)

    def set_sort(self, key: str) -> None:
        if key in SORT_KEYS:
            self.sort_by = key
            self.update_data(self._last_processes)

    def _matches_filter(self, process: ProcessInfo) -> bool:
        if not self.filter_text:
            return True
        query = self.filter_text
        return (
            query in process.name.casefold()
            or query in str(process.pid)
            or query in process.user.casefold()
        )

    def update_data(self, processes: List[ProcessInfo]) -> None:
        self._last_processes = list(processes)
        visible = [p for p in self._last_processes if self._matches_filter(p)]
        visible.sort(key=SORT_KEYS[self.sort_by], reverse=True)
        visible = visible[: self.MAX_ROWS]
        new_pids = {p.pid for p in visible}

        # Remove only processes no longer visible; retained rows are updated
        # in place so the table does not flash on every refresh.
        for pid in self._known_pids - new_pids:
            try:
                self.table.remove_row(str(pid))
            except Exception:
                pass
        self._known_pids.intersection_update(new_pids)

        for process in visible:
            row_key = str(process.pid)
            values = {
                "name": process.name[:24],
                "user": process.user[:14],
                "mem": human_bytes(process.memory_rss),
                "mem_pct": round(process.memory_percent, 1),
                "cpu_pct": round(process.cpu_percent, 1),
                "status": process.status[:10],
            }
            if process.pid in self._known_pids:
                for column, value in values.items():
                    self.table.update_cell(row_key, self._col_keys[column], value)
            else:
                self.table.add_row(
                    process.pid,
                    values["name"],
                    values["user"],
                    values["mem"],
                    values["mem_pct"],
                    values["cpu_pct"],
                    values["status"],
                    key=row_key,
                )
                self._known_pids.add(process.pid)

        sort_column = self._col_keys["cpu_pct" if self.sort_by == "cpu" else "mem_pct"]
        self.table.sort(sort_column, reverse=True)
        self.border_title = (
            f"PROCESSES  /  {self.sort_by.upper()}  /  {len(visible)} SHOWN"
            f"  (MAX {self.MAX_ROWS})"
        )
