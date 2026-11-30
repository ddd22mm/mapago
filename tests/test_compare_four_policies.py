"""Check four-policy experiment scheduling and its public result boundary."""

import importlib.util
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from mapago_tools.mjsoul_model import FEATURES, POLICY_VERSION, TENHOU_POLICY_VERSION


class FourPolicyComparisonTests(unittest.TestCase):
    def runner(self):
        spec = importlib.util.find_spec("mapago_tools.compare_four_policies")
        self.assertIsNotNone(spec, "Four-policy comparison runner must exist")
        from mapago_tools import compare_four_policies
        return compare_four_policies

    def test_rotations_balance_each_policy_seat_and_initial_dealer(self):
        runner = self.runner()
        configs = list(runner.match_configs(25, 2026120200))
        self.assertEqual(len(configs), 100)
        self.assertEqual(Counter(config["seed"] for config in configs),
                         {seed: 4 for seed in range(2026120200, 2026120225)})
        self.assertEqual(Counter((bot["name"], bot["seat"])
                                 for config in configs for bot in config["bots"]),
                         {(name, seat): 25 for name in runner.POLICIES for seat in range(4)})
        self.assertTrue(all(config["dealer"] == 0 and config["mode"] == "hanchan"
                            and config["rule"] == "mjsoul" for config in configs))

    def test_invalid_seed_ranges_and_counts_fail_before_play(self):
        runner = self.runner()
        for count, seed in ((0, 1), (-1, 1), (True, 1), (1, -1), (2, 2**64 - 1),
                            (1, 2**64), (1, True)):
            with self.subTest(count=count, seed=seed), self.assertRaises(ValueError):
                list(runner.match_configs(count, seed))

    def test_existing_output_fails_before_evaluation(self):
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            output.write_text("keep me", encoding="utf-8")
            with patch.object(runner, "evaluate", side_effect=AssertionError("must not run")):
                with self.assertRaises(FileExistsError):
                    runner.run(output, 1, 40)
            self.assertEqual(output.read_text(encoding="utf-8"), "keep me")

    def test_real_four_match_block_exports_only_public_measurements(self):
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for policy in (POLICY_VERSION, TENHOU_POLICY_VERSION):
                path = Path(directory) / f"{policy}.json"
                path.write_text(json.dumps({"policy": policy, "features": list(FEATURES),
                                            "weights": [[0.0] * len(FEATURES) for _ in range(34)]}),
                                encoding="utf-8")
                paths.append(path)
            with patch.object(runner, "MODEL_PATH", paths[0]), \
                    patch.object(runner, "TENHOU_MODEL_PATH", paths[1]):
                report = runner.run(Path(directory) / "report.json", 1, 44)
            self.assertEqual(report["protocol"]["matches"], 4)
            self.assertTrue(report["protocol"]["replay_verified"])
            self.assertEqual(report["protocol"]["model_sha256_before"],
                             report["protocol"]["model_sha256_after"])
            self.assertEqual(len(report["matches"]), 4)
            for match in report["matches"]:
                self.assertEqual(sum(row["rank"] for row in match["seats"]), 10)
                self.assertEqual({row["policy"] for row in match["seats"]},
                                 set(report["policies"]))
                self.assertEqual(set(match), {"seed", "rotation", "dealer", "rounds", "seats"})
                for row in match["seats"]:
                    self.assertEqual(set(row), {"seat", "policy", "score", "engine_rank",
                                               "rank", "score_delta", "wins", "deal_ins", "rounds"})
            self.assertTrue(all(row["seat_samples"] == 4 for row in report["policies"].values()))

    def test_model_change_during_evaluation_rejects_report(self):
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            with patch.object(runner, "model_hashes", side_effect=[{"x": "before"}, {"x": "after"}]), \
                    patch.object(runner, "match_configs", return_value=iter(())):
                with self.assertRaisesRegex(ValueError, "changed"):
                    runner.run(output, 1, 40)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
