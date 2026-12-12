"""Compare stable and canary requests by route. Read one JSON object per line."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys


def read_samples(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                row = json.loads(line)
                route, status, latency = row["route"], row["status"], row["latency_ms"]
                if not isinstance(route, str) or not route.strip():
                    raise ValueError("route must be a nonempty label")
                if type(status) is not int or not 100 <= status <= 599:
                    raise ValueError("invalid HTTP status")
                if type(latency) not in (int, float) or not math.isfinite(latency) or latency < 0:
                    raise ValueError("invalid latency_ms")
            except (KeyError, TypeError, ValueError, OverflowError) as error:
                raise ValueError(f"{path}:{line_number}: {error}") from error
            groups[route].append((status, latency))
    if not groups:
        raise ValueError(f"{path}: empty observation window")
    return groups


def metrics(samples):
    if not samples:
        return {"requests": 0, "error_pct": None, "p95_ms": None}
    n = len(samples)
    latency = sorted(ms for _, ms in samples)
    failures = sum(status >= 500 for status, _ in samples)
    return {"requests": n, "error_pct": 100 * failures / n, "p95_ms": latency[math.ceil(n * 0.95) - 1]}


def evaluate(stable, canary, minimum, error_pp, latency_pct, latency_floor_ms=0):
    routes = []
    for route in sorted(stable.keys() | canary.keys()):
        base = metrics(stable.get(route, []))
        test = metrics(canary.get(route, []))
        failures = []
        if min(base["requests"], test["requests"]) < minimum:
            verdict = "HOLD"
            failures.append("insufficient traffic")
        else:
            if test["error_pct"] > base["error_pct"] + error_pp:
                failures.append("5xx regression")
            delta = max(latency_floor_ms, base["p95_ms"] * latency_pct / 100)
            if test["p95_ms"] > base["p95_ms"] + delta:
                failures.append("p95 regression")
            verdict = "STOP" if failures else "PASS"
        routes.append(dict(route=route, stable=base, canary=test, verdict=verdict, reasons=failures))
    decisions = {row["verdict"] for row in routes}
    final = "STOP" if "STOP" in decisions else "HOLD" if "HOLD" in decisions else "PASS"
    return dict(verdict=final, routes=routes, policy=dict(min_requests=minimum, error_pp=error_pp,
                                                        latency_pct=latency_pct, latency_floor_ms=latency_floor_ms))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stable", type=Path)
    parser.add_argument("canary", type=Path)
    parser.add_argument("--min-requests", type=int, default=100)
    parser.add_argument("--error-pp", type=float, default=1.0)
    parser.add_argument("--latency-pct", type=float, default=20.0)
    parser.add_argument("--latency-floor-ms", type=float, default=0)
    args = parser.parse_args()
    if args.min_requests < 1 or any(not math.isfinite(x) or x < 0 for x in (args.error_pp, args.latency_pct, args.latency_floor_ms)):
        parser.error("minimum must be positive and thresholds must be finite and nonnegative")
    try:
        report = evaluate(read_samples(args.stable), read_samples(args.canary), args.min_requests,
                          args.error_pp, args.latency_pct, args.latency_floor_ms)
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return {"PASS": 0, "STOP": 1, "HOLD": 2}[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
