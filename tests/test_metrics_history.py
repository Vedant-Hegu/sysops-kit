
import unittest
from unittest.mock import patch, Mock
from collections import deque
from app.core.metrics import MetricsCollector


class TestMetricsHistory(unittest.TestCase):

    def setUp(self):
        self.collector = MetricsCollector(tick_interval=60)

    def tearDown(self):
        self.collector.close()

    def test_memory_history_recording(self):
        self.collector._record_resource_history(45.0, 10.0, [])

        self.assertEqual(len(self.collector.mem_history), 1)
        self.assertEqual(self.collector.mem_history[0], 45.0)

    def test_swap_history_recording(self):
        self.collector._record_resource_history(45.0, 10.0, [])

        self.assertEqual(len(self.collector.swap_history), 1)
        self.assertEqual(self.collector.swap_history[0], 10.0)

    def test_disk_history_recording(self):
        disks = [{
            "mountpoint": "/",
            "device": "/dev/sda1",
            "total": 1000,
            "used": 400,
            "percent": 40.0,
        }]

        self.collector._record_resource_history(45.0, 10.0, disks)

        self.assertIn("/", self.collector.disk_history)
        self.assertEqual(self.collector.disk_history["/"][0], 40.0)

    def test_analytics_calculations(self):
        result = self.collector.summarize_history(
            [20.0, 40.0, 60.0, 80.0]
        )

        self.assertEqual(result["average"], 50.0)
        self.assertEqual(result["minimum"], 20.0)
        self.assertEqual(result["maximum"], 80.0)
        self.assertEqual(result["samples"], 4)


    def test_resource_analytics_includes_cpu(self):
        self.collector.cpu_history = deque(
            [10.0, 30.0, 50.0],
            maxlen=3
        )

        result = self.collector.get_resource_analytics()

        self.assertEqual(result["cpu"]["average"], 30.0)
        self.assertEqual(result["cpu"]["minimum"], 10.0)
        self.assertEqual(result["cpu"]["maximum"], 50.0)
        self.assertEqual(result["cpu"]["samples"], 3)

    def test_resource_analytics_includes_disk_statistics(self):
        disks = [{
            "mountpoint": "/",
            "device": "/dev/sda1",
            "total": 1000,
            "used": 400,
            "percent": 20.0,
        }, {
            "mountpoint": "/",
            "device": "/dev/sda1",
            "total": 1000,
            "used": 500,
            "percent": 40.0,
        }, {
            "mountpoint": "/",
            "device": "/dev/sda1",
            "total": 1000,
            "used": 600,
            "percent": 60.0,
        }]

        self.collector._record_resource_history(
            0.0, 0.0, disks[:1]
        )
        self.collector._record_resource_history(
            0.0, 0.0, disks[1:2]
        )
        self.collector._record_resource_history(
            0.0, 0.0, disks[2:]
        )

        result = self.collector.get_resource_analytics()

        self.assertIn("/", result["disks"])
        self.assertEqual(result["disks"]["/"]["average"], 40.0)
        self.assertEqual(result["disks"]["/"]["minimum"], 20.0)
        self.assertEqual(result["disks"]["/"]["maximum"], 60.0)


    def test_empty_history(self):
        result = self.collector.summarize_history([])

        self.assertEqual(result["average"], 0.0)
        self.assertEqual(result["minimum"], 0.0)
        self.assertEqual(result["maximum"], 0.0)
        self.assertEqual(result["samples"], 0)

    def test_resource_history_retention(self):
        for value in range(65):
            self.collector._record_resource_history(
                float(value), float(value), []
            )

        self.assertEqual(len(self.collector.mem_history), 60)
        self.assertEqual(len(self.collector.swap_history), 60)
        self.assertEqual(len(self.collector.history_timestamps), 60)
        self.assertEqual(self.collector.mem_history[0], 5.0)
        self.assertEqual(self.collector.mem_history[-1], 64.0)

    @patch("app.core.metrics.psutil.disk_usage")
    @patch("app.core.metrics.psutil.disk_partitions")
    def test_read_only_disks_are_excluded(
        self, mock_partitions, mock_disk_usage
    ):
        writable = Mock(
            mountpoint="/",
            device="/dev/sda1",
            opts="rw,relatime",
        )

        readonly = Mock(
            mountpoint="/snap/example/1",
            device="/dev/loop1",
            opts="ro,nodev,relatime",
        )

        mock_partitions.return_value = [writable, readonly]
        mock_disk_usage.return_value = Mock(
            total=1000,
            used=400,
            percent=40.0,
        )

        disks = MetricsCollector._collect_disks()

        self.assertEqual(len(disks), 1)
        self.assertEqual(disks[0]["mountpoint"], "/")
        mock_disk_usage.assert_called_once_with("/")

    @patch("app.core.metrics.psutil.disk_usage")
    @patch("app.core.metrics.psutil.disk_partitions")
    def test_multiple_writable_disks_are_included(
        self, mock_partitions, mock_disk_usage
    ):
        partitions = [
            Mock(
                mountpoint="/",
                device="/dev/sda1",
                opts="rw,relatime",
            ),
            Mock(
                mountpoint="/data",
                device="/dev/sdb1",
                opts="rw,relatime",
            ),
        ]

        mock_partitions.return_value = partitions
        mock_disk_usage.return_value = Mock(
            total=2000,
            used=500,
            percent=25.0,
        )

        disks = MetricsCollector._collect_disks()

        self.assertEqual(len(disks), 2)
        self.assertEqual(
            {disk["mountpoint"] for disk in disks},
            {"/", "/data"},
        )


if __name__ == "__main__":
    unittest.main()
