
"""Monitoring service connecting system snapshots to the alert engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from app.core.alerts import Alert, AlertEngine
from app.core.metrics import Snapshot


@dataclass
class MonitoringResult:
    """Alert information generated from one system snapshot."""

    readings: dict[str, float]
    new_events: list[Alert] = field(default_factory=list)
    active_alerts: list[Alert] = field(default_factory=list)


class MonitoringService:
    """Coordinate snapshot evaluation and alert state."""

    def __init__(
        self,
        alert_engine: Optional[AlertEngine] = None,
    ) -> None:
        self.alert_engine = alert_engine or AlertEngine()

    @staticmethod
    def extract_readings(snapshot: Snapshot) -> dict[str, float]:
        readings = {
            "cpu": float(snapshot.cpu_total),
            "memory": float(snapshot.mem_percent),
            "swap": float(snapshot.swap_percent),
        }

        for disk in snapshot.disks:
            mountpoint = str(
                disk.get("mountpoint", "")
            ).strip()

            if not mountpoint:
                continue

            readings[f"disk:{mountpoint}"] = float(
                disk.get("percent", 0.0)
            )

        return readings

    def process_snapshot(
        self,
        snapshot: Snapshot,
        now: Optional[float] = None,
    ) -> MonitoringResult:
        readings = self.extract_readings(snapshot)

        events = self.alert_engine.evaluate(
            readings,
            now=now,
        )

        return MonitoringResult(
            readings=readings,
            new_events=events,
            active_alerts=self.alert_engine.get_active_alerts(),
        )

    def get_alert_history(self) -> list[Alert]:
        return self.alert_engine.get_alert_history()
