# Kubernetes rollback drill

Run `bash lab/run.sh` from the repository root with Python 3.10+, Docker, kind and kubectl. The script creates a disposable cluster with a temporary kubeconfig.

| Phase | Requests per route | Expected | Live service |
| --- | ---: | --- | --- |
| Warmup | 5 | HOLD | Blue |
| Candidate | 100 | PASS | Blue → Green |
| Inject checkout 503s | 100 | STOP | Green → Blue |
| Recovery | 100 | PASS | Blue |

The [probe](probe.py) verifies the responding version. The [experiment](experiment.py) uses synthetic requests, a 50 ms latency floor and a Kubernetes Service selector to switch versions.

After teardown, inspect `evidence/` or download `rollout-evidence` from [Actions](https://github.com/dimzfresh/canary-gate/actions/workflows/ci.yml).
