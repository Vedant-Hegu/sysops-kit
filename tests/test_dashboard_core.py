"""Fast smoke tests for the metrics collector and Braille renderer."""
import asyncio
import unittest

from rich.text import Text

from app.core.braille import BrailleGraph
from app.core.metrics import MetricsCollector


class BrailleGraphTests(unittest.TestCase):
    def test_graph_renders_requested_height(self):
        graph = BrailleGraph(width_cells=24, height_cells=3, mirrored=True)
        rendered = graph.render([0.0, 0.25, 0.5, 0.75, 1.0])
        self.assertIsInstance(rendered, Text)
        self.assertEqual(len(rendered.plain.splitlines()), 3)

    def test_empty_history_renders_blank_canvas(self):
        graph = BrailleGraph(width_cells=8, height_cells=2)
        rendered = graph.render([])
        self.assertEqual(len(rendered.plain.splitlines()), 2)


class MetricsCollectorTests(unittest.IsolatedAsyncioTestCase):
    async def test_sample_contains_live_system_data(self):
        collector = MetricsCollector(tick_interval=1.0)
        try:
            first = await collector.sample()
            second = await collector.sample()
            self.assertGreater(second.mem_total, 0)
            self.assertGreaterEqual(len(second.cpu_per_core), 1)
            self.assertEqual(len(second.core_history), len(second.cpu_per_core))
            self.assertEqual(len(second.cpu_history), 2)
            self.assertGreaterEqual(len(second.processes), 1)
            self.assertEqual(len(first.net_down_history), 1)
            self.assertEqual(len(second.net_down_history), 2)
        finally:
            collector.close()


if __name__ == "__main__":
    unittest.main()
