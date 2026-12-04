"""Offline NOC incident triage for synthetic events."""
import argparse
import csv
import json
import sys
from datetime import datetime, timedelta, timezone

SIGNALS = {"dns_timeout", "tcp_failure", "http_5xx", "high_latency"}
SEVERITIES = {"warning", "critical"}


def read_events(path):
    """Read and validate CSV events, reporting malformed rows by line."""
    required = {"timestamp", "site", "service", "signal", "severity"}
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires timestamp, site, service, signal, severity")
        events = []
        for row in reader:
            try:
                when = datetime.fromisoformat(row["timestamp"])
                if when.utcoffset() is None:
                    raise ValueError("timestamp must include a UTC offset")
                site, service, signal, severity = (
                    row[k].strip() for k in ("site", "service", "signal", "severity")
                )
                if not site or not service or signal not in SIGNALS or severity not in SEVERITIES:
                    raise ValueError("invalid site, service, signal, or severity")
                events.append((when.astimezone(timezone.utc), site, service, signal, severity))
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
        return sorted(set(events))


def correlate(events, window_minutes):
    """Group same-site/service observations in anchored, inclusive windows."""
    if window_minutes <= 0:
        raise ValueError("window_minutes must be positive")
    window = timedelta(minutes=window_minutes)
    groups = {}
    for event in sorted(set(events)):
        when, site, service, _, _ = event
        batches = groups.setdefault((site, service), [])
        if not batches or when - batches[-1][0][0] > window:
            batches.append([])
        batches[-1].append(event)
    incidents = []
    for (site, service), batches in groups.items():
        for batch in batches:
            signals = sorted({event[3] for event in batch})
            critical = sum(event[4] == "critical" for event in batch)
            priority = "P1" if critical and len(signals) >= 2 else (
                "P2" if critical or len(batch) >= 3 else "P3"
            )
            incidents.append(dict(priority=priority, site=site, service=service,
                                  started=batch[0][0].isoformat(), last_seen=batch[-1][0].isoformat(),
                                  event_count=len(batch), critical_count=critical, signals=signals))
    return sorted(incidents, key=lambda i: (i["priority"], i["started"], i["site"], i["service"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    parser.add_argument("--window-minutes", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        incidents = correlate(read_events(args.csv_file), args.window_minutes)
    except (OSError, OverflowError, ValueError, csv.Error) as exc:
        print(f"triage: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(incidents, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
