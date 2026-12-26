"""Read a bounded JSONL tail and compare file freshness with completed task events."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

EVENTS = {"task_started", "task_complete"}
TAIL = 192 * 1024

def parse_time(value):
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(value)
        return t.astimezone(timezone.utc) if t.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None

def compare(path, now, stale_seconds=600):
    with path.open("rb") as stream:
        stamp = path.stat()
        start = max(0, stamp.st_size - TAIL)
        stream.seek(max(0, start - 1))
        raw = stream.read(stamp.st_size - max(0, start - 1))
        end = path.stat()
        if (stamp.st_size, stamp.st_mtime_ns, stamp.st_ino) != (end.st_size, end.st_mtime_ns, end.st_ino):
            return {"status": "changed-during-read"}
    if start:
        raw = raw[1:] if raw[:1] == b"\n" else raw.partition(b"\n")[2]
    latest = None
    for line in raw.split(b"\n")[:-1]:
        try:
            record = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(record, dict) or record.get("type") != "event_msg":
            continue
        payload = record.get("payload")
        if not isinstance(payload, dict):
            continue
        event = payload.get("type")
        if not isinstance(event, str) or event not in EVENTS:
            continue
        at = parse_time(record.get("timestamp"))
        if at is not None and at <= now + timedelta(seconds=5) and (latest is None or at >= latest[0]):
            latest = (at, event)
    threshold = now - timedelta(seconds=stale_seconds)
    modified = datetime.fromtimestamp(stamp.st_mtime, timezone.utc)
    return {
        "status": "ok",
        "file_recent": modified > threshold,
        "recent_task_event": latest[1] if latest and latest[0] > threshold else None,
        "mtime_would_hide_recent_task_event": bool(latest and latest[0] > threshold and modified <= threshold)
    }

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("log", type=Path)
    cli.add_argument("--stale-seconds", type=int, default=600, metavar="1..86400")
    args = cli.parse_args()
    if not 1 <= args.stale_seconds <= 86400:
        cli.error("--stale-seconds must be between 1 and 86400")
    try:
        report = compare(args.log, datetime.now(timezone.utc), args.stale_seconds)
    except (OSError, ValueError, OverflowError):
        cli.exit(2, "Could not read the supplied log.\n")
    print(json.dumps(report))
    return 2 if report["status"] != "ok" else int(report["mtime_would_hide_recent_task_event"])

if __name__ == "__main__":
    raise SystemExit(main())
