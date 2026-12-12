"""Exercise the CLI as a black box and verify live traffic after each decision."""
import json
from pathlib import Path
import subprocess
import sys

from cluster import collect, inject_failure, switch, verify_context, wait_live

OUT = Path("evidence")
SAMPLES = 100
EXIT_CODES = {"PASS": 0, "STOP": 1, "HOLD": 2}


def measure(phase, target, version, count):
    sample = OUT / f"{phase}.jsonl"
    collect(target, version, count, sample)
    result = subprocess.run(
        [sys.executable, "gate.py", str(OUT / "baseline.jsonl"), str(sample),
         "--latency-floor-ms", "50"], stdout=subprocess.PIPE, text=True, check=False
    )
    report = json.loads(result.stdout)
    decision = report["verdict"]
    if result.returncode != EXIT_CODES[decision]:
        raise RuntimeError("inconsistent CLI result")
    (OUT / f"{phase}.json").write_text(result.stdout, encoding="utf-8")
    print(phase, decision, flush=True)
    return decision


def require(actual, expected):
    if actual != expected:
        raise RuntimeError(f"expected {expected}, got {actual}")


def main():
    verify_context()
    OUT.mkdir(exist_ok=True)
    wait_live("blue", OUT)
    collect("live", "blue", SAMPLES, OUT / "baseline.jsonl")

    require(measure("warmup", "green", "green", 5), "HOLD")
    wait_live("blue", OUT)
    require(measure("candidate", "green", "green", SAMPLES), "PASS")
    switch("green", OUT)
    inject_failure()
    decision = measure("incident", "live", "green", SAMPLES)
    if decision == "STOP":
        switch("blue", OUT)
    require(decision, "STOP")
    require(measure("recovery", "live", "blue", SAMPLES), "PASS")


if __name__ == "__main__":
    main()
