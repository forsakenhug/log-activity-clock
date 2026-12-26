from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from log_activity_clock import compare, TAIL

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
def event(kind, seconds=-4):
    return json.dumps({"type":"event_msg", "timestamp":(NOW + timedelta(seconds=seconds)).isoformat(), "payload":{"type":kind,"message":"do not output"}}).encode() + b"\n"

class ClockTests(unittest.TestCase):
    def probe(self, content, age=900):
        with TemporaryDirectory() as workspace:
            log = Path(workspace) / "synthetic.jsonl"
            log.write_bytes(content)
            t = NOW.timestamp() - age
            os.utime(log, (t, t))
            return compare(log, NOW)

    def test_old_mtime_can_hide_fresh_task_start(self):
        self.assertTrue(self.probe(event("task_started"))["mtime_would_hide_recent_task_event"])

    def test_completion_in_window_even_if_start_was_truncated(self):
        data = event("task_started", -120) + b"x" * (TAIL + 5) + b"\n" + event("task_complete")
        self.assertEqual(self.probe(data)["recent_task_event"], "task_complete")

    def test_old_noise_never_resurrects_session(self):
        self.assertIsNone(self.probe(event("task_started", -901) + event("agent_message"))["recent_task_event"])

    def test_recent_file_is_not_mtime_mismatch(self):
        self.assertFalse(self.probe(event("task_started"), 1)["mtime_would_hide_recent_task_event"])

    def test_unfinished_line_has_no_effect(self):
        self.assertEqual(self.probe(event("task_started",-8)+event("task_complete").rstrip(b"\n"))["recent_task_event"],"task_started")

    def test_future_record_does_not_hide_current_event(self):
        self.assertEqual(self.probe(event("task_started") + event("task_complete",3600))["recent_task_event"],"task_started")

    def test_exact_expiry_matches_strict_recent_cutoff(self):
        self.assertIsNone(self.probe(event("task_started",-600))["recent_task_event"])
