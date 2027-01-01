
import unittest

from app.core.alerts import AlertEngine


class TestAlertEngine(unittest.TestCase):

    def setUp(self):
        self.engine = AlertEngine()
        self.now = 1000.0

    def evaluate_repeatedly(self, resource, value, count=5):
        events = []

        for _ in range(count):
            self.now += 1
            events.extend(
                self.engine.evaluate(
                    {resource: value},
                    now=self.now,
                )
            )

        return events

    def test_warning_requires_five_samples(self):
        events = self.evaluate_repeatedly("cpu", 90.0, 4)
        self.assertEqual(events, [])

        events = self.evaluate_repeatedly("cpu", 90.0, 1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "warning")

    def test_critical_requires_five_samples(self):
        events = self.evaluate_repeatedly("cpu", 97.0)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "critical")

    def test_warning_escalates_to_critical(self):
        self.evaluate_repeatedly("memory", 92.0)

        events = self.evaluate_repeatedly("memory", 97.0)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "critical")
        self.assertEqual(
            self.engine.active_alerts["memory"].severity,
            "critical",
        )

    def test_warning_resolves_below_hysteresis(self):
        self.evaluate_repeatedly("cpu", 90.0)

        events = self.evaluate_repeatedly("cpu", 79.0, 1)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "resolved")
        self.assertEqual(self.engine.get_active_alerts(), [])

    def test_critical_downgrade_requires_five_samples(self):
        self.evaluate_repeatedly("cpu", 97.0)

        events = self.evaluate_repeatedly("cpu", 89.0, 4)

        self.assertEqual(events, [])
        self.assertEqual(
            self.engine.active_alerts["cpu"].severity,
            "critical",
        )

        events = self.evaluate_repeatedly("cpu", 89.0, 1)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "warning")
        self.assertEqual(
            self.engine.active_alerts["cpu"].severity,
            "warning",
        )

    def test_cooldown_does_not_break_state_transition(self):
        self.evaluate_repeatedly("cpu", 90.0)

        events = self.evaluate_repeatedly("cpu", 97.0)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].severity, "critical")

        self.assertEqual(
            self.engine.active_alerts["cpu"].severity,
            "critical",
        )

    def test_cooldown_suppresses_duplicate_notification(self):
        self.evaluate_repeatedly("cpu", 90.0)

        self.engine.active_alerts.clear()
        self.engine._warning_counts["cpu"] = 0

        events = self.evaluate_repeatedly("cpu", 90.0)

        self.assertEqual(events, [])
        self.assertEqual(
            self.engine.active_alerts["cpu"].severity,
            "warning",
        )

    def test_unknown_resources_are_ignored(self):
        events = self.engine.evaluate(
            {"temperature": 100.0},
            now=self.now,
        )

        self.assertEqual(events, [])
        self.assertEqual(self.engine.get_active_alerts(), [])

    def test_values_are_clamped(self):
        self.engine.evaluate({"cpu": 150.0}, now=self.now)

        self.assertEqual(self.engine._critical_counts["cpu"], 1)

    def test_invalid_values_are_ignored(self):
        events = self.engine.evaluate(
            {"cpu": "invalid", "memory": float("nan")},
            now=self.now,
        )

        self.assertEqual(events, [])
        self.assertEqual(self.engine.get_active_alerts(), [])


if __name__ == "__main__":
    unittest.main()
