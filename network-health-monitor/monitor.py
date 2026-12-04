"""One-shot operational checks against a configured service."""
import argparse
import csv
import json
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_check(url, timeout):
    try:
        with build_opener(ProxyHandler({}), NoRedirect).open(url, timeout=timeout) as response:
            return f"HTTP {response.status}"
    except HTTPError as exc:
        detail = f"HTTP {exc.code}"
        exc.close()
        raise OSError(detail) from exc


def tcp_check(host, port, timeout):
    with socket.create_connection((host, port), timeout=timeout):
        return f"TCP port {port} accepted connection"


def run_check(name, action):
    start = time.monotonic()
    try:
        detail, state = action(), "OK"
    except OSError as exc:
        detail, state = str(exc), "FAIL"
    return {"check": name, "state": state,
            "elapsed_ms": round((time.monotonic() - start) * 1000, 1),
            "detail": detail}


def probe(host, port, path, timeout, scheme):
    rows = [run_check("DNS", lambda: f"{len({row[4][0] for row in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)})} address(es)")]
    authority = f"[{host}]" if ":" in host else host
    steps = [
        ("TCP", lambda: tcp_check(host, port, timeout)),
        ("HTTP", lambda: http_check(f"{scheme}://{authority}:{port}{path}", timeout)),
    ]
    for name, action in steps:
        if rows[-1]["state"] != "OK":
            rows.append({"check": name, "state": "SKIP", "elapsed_ms": None,
                         "detail": "Upstream check did not pass"})
        else:
            rows.append(run_check(name, action))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--scheme", choices=("http", "https"), default="https")
    parser.add_argument("--path", default="/")
    parser.add_argument("--timeout", type=float, default=3.0)
    parser.add_argument("--csv", type=Path, help="Append check history to this file")
    args = parser.parse_args(argv)
    if not (1 <= args.port <= 65535 and 0 < args.timeout <= 60):
        parser.error("port must be 1–65535 and timeout greater than 0 and at most 60 seconds")
    if any(c in args.host for c in "/\\?#@[]") or not args.host or any(c.isspace() for c in args.host):
        parser.error("host must be a bare hostname or IP address")
    path = urlsplit(args.path)
    if not args.path.startswith("/") or args.path.startswith("//") or path.fragment:
        parser.error("path must be an absolute URL path without a fragment")
    rows = probe(args.host, args.port, args.path, args.timeout, args.scheme)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report = {"timestamp": stamp, "host": args.host, "port": args.port, "checks": rows}
    print(json.dumps(report, indent=2))
    if args.csv:
        fields = ("timestamp", "host", "port", "check", "state", "elapsed_ms", "detail")
        try:
            with args.csv.open("a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                if file.tell() == 0:
                    writer.writeheader()
                for row in rows:
                    writer.writerow({"timestamp": stamp, "host": args.host, "port": args.port, **row})
        except OSError as exc:
            print(f"Could not write CSV: {exc}", file=sys.stderr)
            return 2
    return int(any(row["state"] != "OK" for row in rows))


if __name__ == "__main__":
    sys.exit(main())
