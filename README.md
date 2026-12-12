# Canary Gate

[![checks](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml)

Compare two windows of HTTP traffic before promoting a canary. Each route gets its own error and latency budget, so fast catalog requests cannot hide a checkout regression. Python 3.10+, standard library only.

## AI streaming checks

**HTTP 200, missing completion.** Replay three real OpenAI Node SDK regressions offline. The [streaming contract](checks/openai/) checks an installed application dependency, including duplicate tool argument events and errors delivered inside a successful HTTP response.

| Check | Input | Blocks on |
| --- | --- | --- |
| [HTTP gate](action.yml) | Two traffic windows | 5xx, p95, insufficient data |
| [SDK gate](checks/openai/action.yml) | Installed Node project | Missing or duplicate events, swallowed provider errors |

## Kubernetes release drill

[Workflow runs](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml) · [Experiment](lab/experiment.py) · [Probe](lab/probe.py)

```mermaid
flowchart LR
  B[Blue · live] --> H{Sample size}
  H -->|HOLD| B
  H -->|Enough| G{Green probes}
  G -->|PASS| L[Green · live]
  G -->|STOP| B
  L -->|Checkout returns 503| R[Restore blue]
  R --> V[Verify live responses]
```

| Phase | Traffic per route | Expected | Live service |
| --- | ---: | --- | --- |
| Warmup | 5 | HOLD | Blue |
| Candidate | 100 | PASS | Blue → Green |
| Inject checkout outage | 100 | STOP | Green → Blue |
| Recovery | 100 | PASS | Blue |

Two deployments run behind Kubernetes Services. The probe checks the responding version on every request. A controlled failure affects only `POST /checkout`. The drill switches the live Service selector back to blue and measures recovery through that Service.

```sh
# Docker, kind, kubectl, Python 3.10+
bash lab/run.sh
```

Each run uses a temporary kubeconfig and a fresh kind cluster. Measurements stay in `evidence/` after cluster teardown. CI publishes the table in its job summary and uploads the JSONL samples and decisions as `rollout-evidence`.

The drill uses synthetic traffic and blue/green switching. Only the lab changes Kubernetes resources. The gate works on recorded windows from any deployment strategy.

## GitHub Actions

After collecting both windows, add the following step on a Linux runner with Python 3.10+. Pin the action to a reviewed commit for deployments.

```yaml
- id: gate
  uses: dimzfresh/canary-gate@main
  with:
    stable: samples/stable.jsonl
    canary: samples/canary.jsonl
    min-requests: 100
    error-pp: 1
    latency-pct: 20
    latency-floor-ms: 5
```

Only `PASS` succeeds. Inspect `steps.gate.outputs.verdict` and `steps.gate.outputs.report` with `if: always()`. Invalid input fails closed. The action has no cluster credentials or deployment commands.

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

Defaults allow an increase of one percentage point in HTTP 5xx rate and a 20% rise in nearest-rank p95. The allowed p95 increase is the larger of the relative allowance and the absolute floor (default 0 ms, lab 50 ms). A missing route or insufficient observations holds promotion. A measured regression on another route takes precedence. Invalid input writes a diagnostic to stderr. The CLI makes no deployment changes.

## Container

```sh
docker build -t canary-gate .
docker run --rm --network none -v "$PWD/examples:/data:ro" canary-gate /data/stable.jsonl /data/stable.jsonl --min-requests 3
python3 -m unittest -v
```
