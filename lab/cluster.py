"""Operations are restricted to a disposable kind cluster."""
import json
import subprocess
import time


def kubectl(*args):
    return subprocess.check_output(
        ["kubectl", "-n", "gate-lab", *args], text=True, timeout=30
    )


def verify_context():
    name = kubectl("config", "current-context").strip()
    if not name.startswith("kind-gate-"):
        raise SystemExit("run this experiment via lab/run.sh")


def collect(target, version, count, path):
    raw = kubectl("exec", "deployment/blue", "--", "python", "probe.py",
                  target, version, str(count))
    rows = [json.loads(line) for line in raw.splitlines()]
    if len(rows) != 2 * count:
        raise RuntimeError("incomplete probe")
    path.write_text(raw, encoding="utf-8")
    return rows


def wait_live(version, directory):
    for _ in range(30):
        try:
            rows = collect("live", version, 1, directory / f"ready-{version}.jsonl")
            if all(row["status"] == 200 for row in rows):
                return
        except subprocess.CalledProcessError:
            pass
        time.sleep(1)
    raise RuntimeError(f"live service did not converge on {version}")


def switch(version, directory):
    patch = {"spec": {"selector": {"app": version}}}
    kubectl("patch", "service/live", "--type=merge", "-p", json.dumps(patch))
    wait_live(version, directory)


def inject_failure():
    kubectl("exec", "deployment/green", "--", "touch", "/tmp/unavailable")
