import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from gate import evaluate, metrics, read_samples


class GateTests(unittest.TestCase):
    def setUp(self):
        self.traffic = [(200, 100)] * 100
        self.stable = {"GET /items": self.traffic}

    def test_boundary(self):
        next_version = {"GET /items": [(500, 120)] + [(200, 120)] * 99}
        self.assertEqual(evaluate(self.stable, next_version, 100, 1, 20)["verdict"], "PASS")

    def test_nearest_rank(self):
        self.assertEqual(metrics([(200, n) for n in range(1, 101)])["p95_ms"], 95)

    def test_missing_route_or_insufficient_traffic(self):
        for canary in [{"other": self.traffic}, {"GET /items": self.traffic[:-1]}]:
            self.assertEqual(evaluate(self.stable, canary, 100, 1, 20)["verdict"], "HOLD")

    def test_stop_takes_precedence_over_hold(self):
        canary = {"GET /items": [(503, 180)] * 100, "new": self.traffic}
        result = evaluate(self.stable, canary, 100, 1, 20)
        self.assertEqual(result["verdict"], "STOP")
        self.assertEqual(result["routes"][0]["reasons"], ["5xx regression", "p95 regression"])

    def test_reject_invalid_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid"
            for raw in ("", "{}", '{"route":"x","status":200,"latency_ms":NaN}', "null"):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    read_samples(path)

    def test_cli(self):
        for filename, code in [("stable", 0), ("regression", 1)]:
            result = subprocess.run([sys.executable, "gate.py", "examples/stable.jsonl",
                                     f"examples/{filename}.jsonl", "--min-requests", "3"], capture_output=True)
            self.assertEqual(result.returncode, code)
            self.assertEqual(json.loads(result.stdout)["verdict"], "STOP" if code else "PASS")

    def test_absolute_floor_for_low_latency_routes(self):
        stable = {"GET /fast": [(200, 1)]}
        candidate = {"GET /fast": [(200, 3)]}
        self.assertEqual(evaluate(stable, candidate, 1, 1, 20, 2)["verdict"], "PASS")
        self.assertEqual(evaluate(stable, candidate, 1, 1, 20, 1)["verdict"], "STOP")
