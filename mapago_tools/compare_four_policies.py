"""Run four frozen policies together in seat-balanced Mahjong Soul hanchan."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from statistics import mean

from mapago_tools.evaluate import aggregate, metrics
from mapago_tools.match import make_config, play, replay
from mapago_tools.mjsoul_model import MODEL_PATH, TENHOU_MODEL_PATH, MixedImitationBot

POLICIES = ("rule-based", "mjsoul-imitation", "tenhou-imitation", "mixed-imitation")
CALL_POLICIES = tuple(name + '-calls' for name in POLICIES)
CALL_NAMES = {1: 'chi', 2: 'pon', 3: 'daiminkan', 8: 'ankan', 9: 'kakan'}
ROOT = Path(__file__).resolve().parents[1]


def executed_calls(archive, seat):
    counts = Counter(item['event']['type'] for step in archive['steps']
                     for item in step['events'] if item['event'].get('actor') == seat)
    return {name: counts[name] for name in CALL_NAMES.values()}


def match_configs(seed_count=25, first_seed=2026120200, calls=False):
    if type(calls) is not bool:
        raise ValueError('calls must be ON/OFF')
    if type(seed_count) is not int or not 1 <= seed_count <= 10000:
        raise ValueError("seed-count must be an integer in 1..10000")
    if (type(first_seed) is not int or first_seed < 0
            or first_seed + seed_count - 1 >= 2**64):
        raise ValueError("The entire seed range must fit unsigned 64-bit integers")
    for seed in range(first_seed, first_seed + seed_count):
        for rotation in range(4):
            policies = CALL_POLICIES if calls else POLICIES
            names = policies[rotation:] + policies[:rotation]
            config = make_config(seed=seed, mode="hanchan", rule="mjsoul", names=names, dealer=0)
            for bot in config["bots"]:
                name = bot['name'].removesuffix('-calls')
                if name == "mjsoul-imitation":
                    bot["settings"]["model_path"] = str(MODEL_PATH)
                elif name == "tenhou-imitation":
                    bot["settings"]["model_path"] = str(TENHOU_MODEL_PATH)
                elif name == "mixed-imitation":
                    bot["settings"].update(tenhou_model_path=str(TENHOU_MODEL_PATH),
                                           mjsoul_model_path=str(MODEL_PATH))
            yield config


def model_hashes():
    return {
        "mjsoul-imitation-v1": hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest(),
        "tenhou-imitation-v1": hashlib.sha256(TENHOU_MODEL_PATH.read_bytes()).hexdigest(),
        "tenhou-mjsoul-mix-80-20-v1": MixedImitationBot(
            TENHOU_MODEL_PATH, MODEL_PATH, 0.8).model_sha256,
    }


def source_hashes():
    names = ("compare_four_policies", "evaluate", "match", "bots", "mjsoul_model",
             "strategy", "engine_probe", "call_policy", "rules")
    return {f"mapago_tools/{name}.py": hashlib.sha256(
        (ROOT / "mapago_tools" / f"{name}.py").read_bytes()).hexdigest() for name in names}


def evaluate(seed_count=25, first_seed=2026120200, calls=False):
    configs = list(match_configs(seed_count, first_seed, calls=calls))
    before = model_hashes()
    sources = source_hashes()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout.strip()
    results, rows, engine_ranks = [], {}, {}
    for index, config in enumerate(configs):
        archive = play(config)
        verified, _ = replay(archive)
        seats = []
        for bot in config["bots"]:
            seat, policy = bot["seat"], bot["version"]
            measurement = metrics(archive, seat)
            if calls:
                measurement['call_counts'] = executed_calls(archive, seat)
            rows.setdefault(policy, []).append(measurement)
            engine_rank = verified["ranks"][seat]
            engine_ranks.setdefault(policy, []).append(engine_rank)
            seats.append({"seat": seat, "policy": policy, "score": verified["scores"][seat],
                          "engine_rank": engine_rank, **measurement})
        results.append({"seed": config["seed"], "rotation": index % 4, "dealer": 0,
                        "rounds": verified["rounds"], "seats": seats})
        if (index + 1) % 4 == 0:
            print(f"four-policy: seed block {(index + 1) // 4}/{seed_count} complete", flush=True)
    after = model_hashes()
    if before != after:
        raise ValueError("Model checkpoints changed during evaluation; report rejected")
    if sources != source_hashes():
        raise ValueError("Benchmark sources changed during evaluation; report rejected")
    summaries = {}
    for policy, policy_rows in rows.items():
        summaries[policy] = {
            **aggregate(policy_rows),
            "mean_engine_rank": mean(engine_ranks[policy]),
            "engine_rank_counts": dict(sorted(Counter(engine_ranks[policy]).items())),
        }
        if calls:
            summaries[policy]['call_counts'] = {
                name: sum(row['call_counts'][name] for row in policy_rows) for name in CALL_NAMES.values()}
    return {
        "schema": "mapago.four-policy-comparison.v1",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine_version": version("riichienv"),
        "code": {"git_head": head, "source_sha256": sources,
                 "scope": "HEAD identifies the base commit; source hashes identify the executed files"},
        "protocol": {
            "mode": "hanchan", "rule": "mjsoul", "rule_factory": "GameRule.default_mjsoul",
            "matches": len(results), "seed_blocks": seed_count,
            "first_seed": first_seed, "last_seed": first_seed + seed_count - 1,
            "initial_dealer": 0, "base_seat_order": list(CALL_POLICIES if calls else POLICIES),
            'call_policy': 'shared shanten/yaku calls v1; unchanged pretrained discard weights' if calls else 'legacy conservative pass',
            'call_count_scope': 'executed public chi/pon/daiminkan/ankan/kakan events, not selected requests',
            "seat_rotation": "left cyclic rotation by 0,1,2,3 for every seed; each policy plays every seat",
            "primary_rank": "score midrank: tied scores share the average of their occupied ranks",
            "engine_rank": "RiichiEnv ranks retained separately, including engine tie breaking",
            "replay_verified": True,
            "model_sha256_before": before, "model_sha256_after": after,
            "mixture": {"tenhou_weight": 0.8, "mjsoul_weight": 0.2,
                        "method": "linear blend of existing source ranker weights; no retraining",
                        "hash_scope": "canonical JSON of mixed policy id, features, and blended weights"},
            "training": "existing frozen checkpoints only; no fit or tuning on these benchmark seeds",
        },
        "policies": summaries, "matches": results,
        "data_rights": "Source dataset cards label rights as other; source game-log rights remain unresolved. Checkpoints and source logs are not included in this public report.",
        "limitations": [
            "Finite-sample performance at this four-policy table; not a rating or general strength ranking",
            "100 matches at default settings comprise 25 seed blocks; four rotations within each block are correlated",
            "Cyclic rotations balance seats and initial dealer but retain each policy's relative opponent order",
            "Policies alter subsequent trajectories despite identical seed and initial conditions",
            "Mean midrank is primary; mean engine rank uses the engine's distinct tie-breaking semantics",
            "Deal-ins count ron claims per round; multiple ron can count several claims on one discard",
            "Imitation agreement and playing strength measure different outcomes",
            "No confidence intervals or statistical significance claims are made",
            "The fixed 80/20 weight blend is an experimental choice, not an optimized mixing ratio",
            "The report excludes concealed hands, actions, full event logs, private source logs, and identifiers",
        ],
    }


def run(output, seed_count=25, first_seed=2026120200, calls=False):
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    report = evaluate(seed_count, first_seed, calls=calls)
    serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(serialized)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-count", type=int, default=25)
    parser.add_argument("--first-seed", type=int, default=2026120200)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument('--calls', action='store_true', help='Use the new call-aware variants for all four policies')
    args = parser.parse_args()
    try:
        report = run(args.output, args.seed_count, args.first_seed, calls=args.calls)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Benchmark failed: {exc}\n")
    print(json.dumps(report["policies"], ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
