# Network Health Monitor

A Python standard-library tool for an L1 NOC technician who needs to tell whether a single known service is failing at name resolution, TCP connectivity, or HTTP. It prints a JSON snapshot and optionally appends one CSV row per check for an incident ticket or trend review. Use only for services you own or are authorized to monitor.

## Run the local demo

Requires Python 3.8+; no dependencies. Open two terminals in this project directory:

```sh
# Terminal 1: serve the project on loopback only; Ctrl+C when done.
python -m http.server 8765 --bind 127.0.0.1
```

```sh
# Terminal 2: passing request, then intentional HTTP 404.
python monitor.py --host localhost --port 8765 --scheme http --path / --csv health.csv
python monitor.py --host localhost --port 8765 --scheme http --path /missing --csv health.csv
python -m unittest -v
```

A healthy check produces three `OK` rows. The missing page produces DNS `OK`, TCP `OK`, and HTTP `FAIL` with `HTTP 404`. An IP-literal target bypasses actual DNS name lookup.

## Triage guide

| First failure | What it tells you | Next check |
| --- | --- | --- |
| DNS | The OS could not resolve the configured hostname. | Check spelling and DNS configuration; try `nslookup <hostname>`. |
| TCP | Name resolution passed, but the configured port did not accept a connection. | Check the service listener, routing, or authorized firewall rules. |
| HTTP | DNS and TCP passed, but the service did not return a 2xx response. | Check the health path, certificate if using HTTPS, and application logs. |

Exit codes: `0` all checks passed; `1` one failed (downstream checks may be skipped); `2` arguments or CSV output error. HTTP proxies and redirects are not used; point the monitor at the final health endpoint. HTTPS uses normal certificate verification. Socket timeouts apply to TCP and HTTP operations, not the operating system's DNS resolver. Timings are wall-clock durations for each check, not ICMP round-trip times. This is a single observation from the machine running it, not proof of a broader outage. No continuous scheduler or background service is included.
