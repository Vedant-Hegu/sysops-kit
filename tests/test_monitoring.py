
"""Tests for the monitoring service."""

import unittest

from app.core.metrics import Snapshot
from app.core.monitoring import MonitoringService


def make_snapshot(
    cpu=20.0,
    memory=30.0,
    swap=10.0,
    disks=None,
):
    return Snapshot(
        cpu_total=cpu,
        cpu_per_core=[],
        cpu_history=[],
        core_history=[],
        mem_total=16000,
        mem_used=4800,
        mem_available=11200,
        mem_percent=memory,
        swap_total=4000,
        swap_used=400,
        swap_percent=swap,
        disks=disks or [],
        net_down_bps=0.0,
        net_up_bps=0.0,
        net_down_history=[],
        net_up_history=[],
        net_total_rx=0,
        net_total_tx=0,
        processes=[],
        history_timestamps=[],
        mem_history=[],
        swap_history=[],
        disk_history={},
        errors=[],
    )


class TestMonitoringService(unittest.TestCase):

    def setUp(self):
        self.service = MonitoringService()

    def test_extracts_system_readings(self):
        snapshot = make_snapshot(
            cpu=45.0,
            memory=65.0,
            swap=20.0,
            disks=[
                {"mountpoint": "/", "percent": 50.0},
                {"mountpoint": "/home", "percent": 70.0},
            ],
        )

        readings = self.service.extract_readings(snapshot)

        self.assertEqual(readings["cpu"], 45.0)
        self.assertEqual(readings["memory"], 65.0)
        self.assertEqual(readings["swap"], 20.0)
        self.assertEqual(readings["disk:/"], 50.0)
        self.assertEqual(readings["disk:/home"], 70.0)

    def test_empty_disk_mountpoint_is_ignored(self):
        snapshot = make_snapshot(
            disks=[
                {"mountpoint": "", "percent": 90.0},
                {"mountpoint": "/", "percent": 40.0},
            ],
        )

        readings = self.service.extract_readings(snapshot)

        self.assertNotIn("disk:", readings)
        self.assertEqual(readings["disk:/"], 40.0)

    def test_process_snapshot_returns_readings(self):
        snapshot = make_snapshot(cpu=55.0, memory=60.0)

        result = self.service.process_snapshot(snapshot, now=100.0)

        self.assertEqual(result.readings["cpu"], 55.0)
        self.assertEqual(result.readings["memory"], 60.0)
        self.assertIsInstance(result.new_events, list)
        self.assertIsInstance(result.active_alerts, list)

    def test_disks_have_independent_alert_states(self):
        service = MonitoringService()

        for index in range(5):
            result = service.process_snapshot(
                make_snapshot(
                    disks=[
                        {"mountpoint": "/", "percent": 95.0},
                        {"mountpoint": "/home", "percent": 30.0},
                    ],
                ),
                now=100.0 + index,
            )

        active_resources = {
            alert.resource for alert in result.active_alerts
        }

        self.assertIn("disk:/", active_resources)
        self.assertNotIn("disk:/home", active_resources)

        for index in range(5):
            result = service.process_snapshot(
                make_snapshot(
                    disks=[
                        {"mountpoint": "/", "percent": 95.0},
                        {"mountpoint": "/home", "percent": 95.0},
                    ],
                ),
                now=110.0 + index,
            )

        active_resources = {
            alert.resource for alert in result.active_alerts
        }

        self.assertIn("disk:/", active_resources)
        self.assertIn("disk:/home", active_resources)

    def test_alert_history_is_available(self):
        self.service.process_snapshot(
            make_snapshot(cpu=96.0),
            now=100.0,
        )

        self.assertIsInstance(
            self.service.get_alert_history(),
            list,
        )


if __name__ == "__main__":
    unittest.main()
