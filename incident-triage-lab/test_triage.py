import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from triage import correlate, read_events

HERE = Path(__file__).resolve().parent


class TriageTests(unittest.TestCase):
    def test_demo_is_sorted_and_deduped(self):
        result = correlate(read_events(HERE / "demo/events.csv"), 5)
        self.assertEqual([i["priority"] for i in result], ["P1", "P2", "P3"])
        self.assertEqual([i["event_count"] for i in result], [3, 1, 1])
        self.assertEqual(result[0]["critical_count"], 2)

    def test_inclusive_anchored_window(self):
        events = [(datetime(2026, 1, 1, 0, m, tzinfo=timezone.utc),
                   "site", "service", "high_latency", "warning")
                  for m in [0, 5, 6]]
        self.assertEqual([i["event_count"] for i in correlate(events, 5)], [2, 1])

    def test_three_warnings_escalate(self):
        events = [(datetime(2026, 1, 1, 0, m, tzinfo=timezone.utc),
                   "site", "service", "high_latency", "warning")
                  for m in [0, 1, 2]]
        self.assertEqual(correlate(events, 5)[0]["priority"], "P2")

    def test_invalid_offset_gives_line_number(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "events.csv"
            path.write_text("timestamp,site,service,signal,severity\n"
                            "2026-11-25T04:30:00,site,service,dns_timeout,warning\n")
            with self.assertRaisesRegex(ValueError, "CSV line 2"):
                read_events(path)

    def test_cli_invalid_window_has_nonzero_exit(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "triage.py"), str(HERE / "demo/events.csv"),
             "--window-minutes", "0"], capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("window_minutes must be positive", result.stderr)


if __name__ == "__main__":
    unittest.main()
