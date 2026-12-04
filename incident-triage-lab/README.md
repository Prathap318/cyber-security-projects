# NOC Incident Triage Lab

Practice turning alert noise into a prioritized shift handoff. This offline Python lab reads a synthetic event feed, removes exact duplicates, and groups related signals by site and service. Nothing connects to a network or changes infrastructure.

## Run the demo

Requires Python 3.11+; no packages to install. From this folder:

```sh
python triage.py demo/events.csv
python -m unittest -v
```

Expected: a **P1** for BLR ticketing (DNS timeout, failed TCP check and HTTP 5xx; three unique events), a **P2** for a separate HYD TCP failure, then a **P3** for a later BLR latency alert. The demo intentionally mixes event order and repeats one alert. Full output is in [demo/expected.json](demo/expected.json).

## Correlation and priority

The CSV columns are `timestamp,site,service,signal,severity`. Use an ISO 8601 timestamp with an explicit offset, such as `2026-11-25T04:30:00Z`; timestamps are normalized to UTC. Signals: `dns_timeout`, `tcp_failure`, `http_5xx`, and `high_latency`. Severities: `warning` and `critical`. Input errors include the relevant CSV line.

Grouping uses an inclusive five-minute window anchored to the first event in each group, not a rolling window. Use `--window-minutes` to compare sensitivity. Results are ordered by priority, then earliest event.

| Priority | Lab rule |
| --- | --- |
| P1 | At least one critical event and at least two distinct signals |
| P2 | At least one critical event or three qualifying observations, unless P1 |
| P3 | Everything else |

These rules suggest triage order, not confirmed impact or root cause. The lab does not correlate across sites or distinguish identical simultaneous events from duplicate feed records.

See the [L1 runbook](RUNBOOK.md) for a worked handoff.
