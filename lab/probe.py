"""Run inside the test cluster. Only probe demo services."""
from http.client import HTTPConnection
import json
import sys
import time

ROUTES = (("GET", "/catalog"), ("POST", "/checkout"))


def probe(host, method, path):
    conn = HTTPConnection(host, 8080, timeout=3)
    try:
        start = time.monotonic_ns()
        conn.request(method, path)
        response = conn.getresponse()
        version = response.read().decode()
        elapsed = (time.monotonic_ns() - start) / 1e6
        return dict(route=f"{method} {path}", status=response.status,
                    latency_ms=round(elapsed, 3), version=version)
    finally:
        conn.close()


if __name__ == "__main__":
    host, expected, count = sys.argv[1:]
    if host not in {"live", "blue", "green"}:
        raise SystemExit("unknown service")
    for _ in range(int(count)):
        for method, path in ROUTES:
            row = probe(host, method, path)
            if row["version"] != expected:
                raise SystemExit(f"expected {expected}, got {row['version']}")
            print(json.dumps(row))
