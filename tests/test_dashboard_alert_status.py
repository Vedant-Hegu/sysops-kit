import unittest
from unittest.mock import Mock, patch

from app.screens.dashboard import DashboardScreen


class TestDashboardAlertStatus(unittest.TestCase):

    def setUp(self):
        self.dashboard = DashboardScreen()

    @patch("app.screens.dashboard.time.monotonic", return_value=100.0)
    def test_normal_status(self, mock_time):
        status = self.dashboard._get_alert_status([])

        self.assertEqual(status, "NORMAL")

    @patch("app.screens.dashboard.time.monotonic", return_value=100.0)
    def test_critical_status_has_priority(self, mock_time):
        alert = Mock(severity="critical")

        status = self.dashboard._get_alert_status([alert])

        self.assertEqual(status, "CRITICAL: 1 active")

    @patch("app.screens.dashboard.time.monotonic", return_value=100.0)
    def test_warning_status(self, mock_time):
        alert = Mock(severity="warning")

        status = self.dashboard._get_alert_status([alert])

        self.assertEqual(status, "WARNING: 1 active")

    @patch("app.screens.dashboard.time.monotonic", return_value=100.0)
    def test_recovery_message_appears(self, mock_time):
        status = self.dashboard._get_alert_status(
            [],
            ["CPU"],
        )

        self.assertEqual(status, "RECOVERED: CPU")

    @patch("app.screens.dashboard.time.monotonic", return_value=106.0)
    def test_recovery_message_expires(self, mock_time):
        self.dashboard._recovery_message = "RECOVERED: CPU"
        self.dashboard._recovery_until = 105.0

        status = self.dashboard._get_alert_status([])

        self.assertEqual(status, "NORMAL")


if __name__ == "__main__":
    unittest.main()
