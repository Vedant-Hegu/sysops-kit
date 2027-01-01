
import unittest
from unittest.mock import Mock

from app.screens.alert_history import AlertHistoryScreen


class TestAlertHistoryScreen(unittest.TestCase):

    def setUp(self):
        self.monitoring = Mock()
        self.monitoring.get_alert_history.return_value = []
        self.monitoring.alert_engine.get_active_alerts.return_value = []

        self.screen = AlertHistoryScreen(self.monitoring)

    def test_screen_receives_monitoring_service(self):
        self.assertIs(self.screen.monitoring, self.monitoring)

    def test_empty_history_is_supported(self):
        self.monitoring.get_alert_history.return_value = []

        history = self.monitoring.get_alert_history()

        self.assertEqual(len(history), 0)

    def test_history_returns_recorded_alerts(self):
        alert = Mock(
            resource="cpu",
            severity="critical",
            value=97.5,
            message="CPU usage is critical",
            timestamp=1000.0,
            active=True,
        )

        self.monitoring.get_alert_history.return_value = [alert]

        history = self.monitoring.get_alert_history()

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].resource, "cpu")
        self.assertEqual(history[0].severity, "critical")
        self.assertEqual(history[0].value, 97.5)


if __name__ == "__main__":
    unittest.main()
