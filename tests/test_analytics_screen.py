import unittest
from unittest.mock import Mock

from textual.app import App

from app.screens.analytics import AnalyticsScreen


class AnalyticsTestApp(App):

    def __init__(self, collector):
        super().__init__()
        self.collector = collector

    def compose(self):
        yield AnalyticsScreen(self.collector)


class TestAnalyticsScreen(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.collector = Mock()
        self.collector.get_resource_analytics.return_value = {
            "cpu": {
                "average": 30.0,
                "minimum": 10.0,
                "maximum": 50.0,
                "samples": 3,
            },
            "memory": {
                "average": 40.0,
                "minimum": 20.0,
                "maximum": 60.0,
                "samples": 3,
            },
            "swap": {
                "average": 5.0,
                "minimum": 0.0,
                "maximum": 10.0,
                "samples": 3,
            },
            "disks": {},
        }

    async def test_screen_receives_collector(self):
        screen = AnalyticsScreen(self.collector)
        self.assertIs(screen.collector, self.collector)

    async def test_analytics_table_displays_resource_data(self):
        app = AnalyticsTestApp(self.collector)

        async with app.run_test():
            table = app.screen.query_one("#analytics-table")
            self.assertEqual(table.row_count, 3)
            self.collector.get_resource_analytics.assert_called_once()

    async def test_empty_analytics_displays_no_data(self):
        self.collector.get_resource_analytics.return_value = {
            "cpu": {
                "average": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
                "samples": 0,
            },
            "memory": {
                "average": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
                "samples": 0,
            },
            "swap": {
                "average": 0.0,
                "minimum": 0.0,
                "maximum": 0.0,
                "samples": 0,
            },
            "disks": {},
        }

        app = AnalyticsTestApp(self.collector)

        async with app.run_test():
            table = app.screen.query_one("#analytics-table")
            self.assertEqual(table.row_count, 1)
            self.assertEqual(
                str(table.get_row_at(0)[0]),
                "NO DATA",
            )


if __name__ == "__main__":
    unittest.main()
