
"""Threshold-based system alert engine for SysOps Kit."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class Alert:
    resource: str
    severity: str
    value: float
    message: str
    timestamp: float
    active: bool = True


class AlertEngine:
    """Evaluate resource usage and generate threshold-based alerts."""

    DEFAULT_THRESHOLDS = {
        "cpu": {"warning": 85.0, "critical": 95.0},
        "memory": {"warning": 90.0, "critical": 95.0},
        "disk": {"warning": 90.0, "critical": 95.0},
        "swap": {"warning": 80.0, "critical": 95.0},
    }

    CONFIRMATION_SAMPLES = 5
    COOLDOWN_SECONDS = 60.0
    HYSTERESIS_PERCENT = 5.0

    def __init__(self) -> None:
        self.thresholds = {
            resource: limits.copy()
            for resource, limits in self.DEFAULT_THRESHOLDS.items()
        }

        self.active_alerts: dict[str, Alert] = {}
        self.alert_history: list[Alert] = []

        self._warning_counts: dict[str, int] = {}
        self._critical_counts: dict[str, int] = {}
        self._downgrade_counts: dict[str, int] = {}

        self._last_notification: dict[
            tuple[str, str], float
        ] = {}

    def _limits_for(self, resource: str) -> Optional[dict]:
        """Resolve thresholds for generic and disk-specific resources."""

        if resource in self.thresholds:
            return self.thresholds[resource]

        if resource.startswith("disk:"):
            return self.thresholds["disk"]

        return None

    def _notification_allowed(
        self, resource: str, severity: str, now: float
    ) -> bool:
        last = self._last_notification.get((resource, severity))
        return last is None or now - last >= self.COOLDOWN_SECONDS

    def _emit(
        self,
        resource: str,
        severity: str,
        value: float,
        now: float,
        active: bool = True,
    ) -> Alert:
        if severity == "resolved":
            message = f"{resource.upper()} usage returned to normal"
        else:
            message = (
                f"{resource.upper()} usage is {value:.1f}% "
                f"({severity.upper()})"
            )

        alert = Alert(
            resource=resource,
            severity=severity,
            value=value,
            message=message,
            timestamp=time.time(),
            active=active,
        )
        self.alert_history.append(alert)
        return alert

    def _transition(
        self,
        resource: str,
        severity: str,
        value: float,
        now: float,
    ) -> list[Alert]:
        events: list[Alert] = []

        if severity == "resolved":
            previous = self.active_alerts.pop(resource, None)

            if previous is not None:
                previous.active = False
                events.append(
                    self._emit(
                        resource, "resolved", value, now, active=False
                    )
                )

            return events

        # Update state independently of notification cooldown.
        self.active_alerts[resource] = Alert(
            resource=resource,
            severity=severity,
            value=value,
            message=f"{resource.upper()} usage is {value:.1f}%",
            timestamp=now,
        )

        key = (resource, severity)
        last = self._last_notification.get(key)

        if last is None or now - last >= self.COOLDOWN_SECONDS:
            self._last_notification[key] = now
            events.append(self._emit(resource, severity, value, now))

        return events

    def evaluate(
        self,
        readings: dict[str, float],
        now: Optional[float] = None,
    ) -> list[Alert]:
        """Evaluate resource readings and return generated events."""

        if now is None:
            now = time.monotonic()

        generated: list[Alert] = []

        for resource, raw_value in readings.items():
            limits = self._limits_for(resource)

            if limits is None:
                continue

            try:
                value = float(raw_value)
            except (TypeError, ValueError):
                continue

            if not math.isfinite(value):
                continue

            value = max(0.0, min(100.0, value))

            warning_limit = limits["warning"]
            critical_limit = limits["critical"]
            warning_clear = (
                warning_limit - self.HYSTERESIS_PERCENT
            )
            critical_clear = (
                critical_limit - self.HYSTERESIS_PERCENT
            )

            current = self.active_alerts.get(resource)

            warning_count = self._warning_counts.get(resource, 0)
            critical_count = self._critical_counts.get(resource, 0)
            downgrade_count = self._downgrade_counts.get(resource, 0)

            if current and current.severity == "critical":
                if value <= warning_clear:
                    generated.extend(
                        self._transition(
                            resource, "resolved", value, now
                        )
                    )
                    self._warning_counts[resource] = 0
                    self._critical_counts[resource] = 0
                    self._downgrade_counts[resource] = 0

                elif value <= critical_clear:
                    downgrade_count += 1
                    self._downgrade_counts[resource] = downgrade_count

                    if downgrade_count >= self.CONFIRMATION_SAMPLES:
                        generated.extend(
                            self._transition(
                                resource, "warning", value, now
                            )
                        )
                        self._downgrade_counts[resource] = 0
                else:
                    self._downgrade_counts[resource] = 0

                continue

            if current and current.severity == "warning":
                if value >= critical_limit:
                    critical_count += 1
                    self._critical_counts[resource] = critical_count

                    if critical_count >= self.CONFIRMATION_SAMPLES:
                        generated.extend(
                            self._transition(
                                resource, "critical", value, now
                            )
                        )
                        self._critical_counts[resource] = 0
                else:
                    self._critical_counts[resource] = 0

                if value <= warning_clear:
                    generated.extend(
                        self._transition(
                            resource, "resolved", value, now
                        )
                    )
                    self._warning_counts[resource] = 0
                    self._critical_counts[resource] = 0

                continue

            if value >= critical_limit:
                critical_count += 1
                warning_count = 0
            elif value >= warning_limit:
                warning_count += 1
                critical_count = 0
            else:
                warning_count = 0
                critical_count = 0

            self._warning_counts[resource] = warning_count
            self._critical_counts[resource] = critical_count

            if critical_count >= self.CONFIRMATION_SAMPLES:
                generated.extend(
                    self._transition(
                        resource, "critical", value, now
                    )
                )
                self._critical_counts[resource] = 0

            elif warning_count >= self.CONFIRMATION_SAMPLES:
                generated.extend(
                    self._transition(
                        resource, "warning", value, now
                    )
                )
                self._warning_counts[resource] = 0

        return generated

    def get_active_alerts(self) -> list[Alert]:
        return list(self.active_alerts.values())

    def get_alert_history(self) -> list[Alert]:
        return list(self.alert_history)
