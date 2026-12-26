# Log Activity Clock

An offline diagnostic for applications that infer session activity from JSONL. Compare a recent completed task record with file modification time, which can describe a different moment on Windows.

    python log_activity_clock.py path-to-test.jsonl
    python -m unittest -v

Python 3.11+, standard library only. It reads at most 192 KiB plus one boundary byte from one file you choose. It examines newline-terminated event_msg records for task_started and task_complete. The report only prints freshness flags and the event type, not paths, IDs, timestamps, prompts, or replies. Exit 1 means the configured mtime cutoff would hide a recent task event; exit 0 means no discrepancy found in the inspected tail; exit 2 means unreadable input or a file that changed during inspection. A missing event is not proof that the application is idle.

Tests use fictional logs and Windows filesystem timestamps set deliberately. They check both matching and conflicting clocks, completed events beyond a truncated start, and rejection of a partial last line. The test does not trigger natural Windows timestamp lag, run Skylight, or infer whether a real session is active. A recent completion isn't a reason to keep a session displayed as working. See Skylight issue #76 for the motivating symptom.
