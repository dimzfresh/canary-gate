# Canary Gate

[![checks](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml)

Compare 5xx rates and p95 latency per HTTP route before promoting a release. A faster catalog cannot hide a slower checkout.

[GitHub Action](action.yml) · [OpenAI SDK checks](checks/openai/) · [Kubernetes rollback drill](lab/) · [CI runs](https://github.com/dimzfresh/canary-gate/actions)

## Try it with Python 3.10+

```sh
python3 gate.py examples/stable.jsonl examples/regression.jsonl --min-requests 3
```

The demo exits with **1**. Catalog p95 falls from 95 to 78 ms, while checkout rises from 200 to 510 ms and returns a 5xx. Three requests per route are enough for this example only.

## Check a release

Collect comparable windows. Each JSONL row describes one request using a route template.

```json
{"route":"GET /orders/:id","status":200,"latency_ms":37.5}
```

```yaml
- id: gate
  uses: dimzfresh/canary-gate@a71b10bbcae91a23c24d35c3daa7654a6ad642dc
  with:
    stable: samples/stable.jsonl
    canary: samples/canary.jsonl
    min-requests: 100
    error-pp: 1
    latency-pct: 20
    latency-floor-ms: 0
```

| CLI exit | Verdict | Condition |
| --- | --- | --- |
| 0 | PASS | All routes meet the thresholds |
| 1 | STOP | Any measured route exceeds a threshold |
| 2 | HOLD or INVALID | Missing traffic, insufficient samples or invalid input |

The example shows the defaults. Allowed p95 growth is the larger of the relative allowance and the floor in milliseconds. The 5xx allowance uses percentage points. STOP takes precedence over HOLD.

Only PASS lets the next step run by default. Read `steps.gate.outputs.verdict` and, for valid input, `steps.gate.outputs.report` from a step with `if: always()`. The action never changes traffic.

## Local checks

```sh
python3 -m unittest -v
docker build -t canary-gate .
docker run --rm --network none -v "$PWD/examples:/data:ro" canary-gate /data/stable.jsonl /data/stable.jsonl --min-requests 3
```
