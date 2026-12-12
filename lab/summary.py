import json
from pathlib import Path

print("## Release drill · Kubernetes")
print("| Phase | Route | Samples | 5xx | p95 | Decision |")
print("|---|---|---:|---:|---:|---|")
for phase in ("warmup", "candidate", "incident", "recovery"):
    path = Path("evidence") / f"{phase}.json"
    if not path.exists():
        print(f"| {phase} | incomplete | | | | |")
        continue
    for row in json.loads(path.read_text())["routes"]:
        m = row["canary"]
        print(f"| {phase} | {row['route']} | {m['requests']} | {m['error_pct']:.1f}% "
              f"| {m['p95_ms']:.2f} ms | {row['verdict']} |")
