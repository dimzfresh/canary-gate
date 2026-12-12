# Canary Gate

[![checks](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml)

Compare two windows of HTTP traffic before promoting a canary. Each route gets its own error and latency budget, so fast catalog requests cannot hide a checkout regression. Python 3.10+, standard library only.

## Run the example

```sh
python3 gate.py examples/stable.jsonl examples/regression.jsonl --min-requests 3
```

| Route | Stable p95 | Canary p95 | Decision |
| --- | ---: | ---: | --- |
| GET /catalog | 95 ms | 78 ms | PASS |
| POST /checkout | 200 ms | 510 ms | STOP |

The example returns exit code 1. Its three requests per route are intended for a smoke test. For real runs, supply two comparable time windows and tune thresholds to the service.

## CI contract

Each JSONL line holds a route template, an HTTP status and a duration in milliseconds.

```json
{"route":"GET /orders/:id","status":200,"latency_ms":37.5}
```

```sh
python3 gate.py stable.jsonl canary.jsonl --min-requests 100 --error-pp 1 --latency-pct 20 > report.json
```

| Exit | Meaning | Deployment step |
| --- | --- | --- |
| 0 | PASS | All routes meet the policy |
| 1 | STOP | Investigate an observed regression |
| 2 | HOLD or invalid input | Collect more samples or correct the input |

Defaults allow an increase of one percentage point in HTTP 5xx rate and a 20% rise in nearest-rank p95. A missing route or insufficient observations holds promotion. A measured regression on another route takes precedence. Invalid input writes a diagnostic to stderr. The CLI makes no deployment changes.

## Container

```sh
docker build -t canary-gate .
docker run --rm --network none -v "$PWD/examples:/data:ro" canary-gate /data/stable.jsonl /data/stable.jsonl --min-requests 3
python3 -m unittest -v
```
