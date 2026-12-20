"""Compare partner-kit decisions to previously frozen lab projections without importing labels."""
from collections import Counter
import json
from pathlib import Path
import sys

REVIEWS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REVIEWS / "2026-11-29/independent_validation"))
from batch_score import assign

SOURCE = REVIEWS / "2026-11-29/capture_replay/closed_batch/decisions.json"


def run():
    data = json.loads(SOURCE.read_bytes())
    result = {}
    for category in ("masks", "coverage_controls", "reuse_controls"):
        counts = Counter(dict.fromkeys(("groups", "feasible", "uses", "choices_agree", "feasible_sets_agree",
                                       "unknown_premise_deferrals", "no_premise_deferrals"), 0))
        for row in data[category]:
            methods = [dict(reference=("projected", None, candidates))
                       for candidates in row["guarded"]["candidates"]]
            inventory = set(range(4))
            if category == "coverage_controls":
                inventory.remove(row["absent"])
                inventory.add(row["decoy"])
            expected = row["injective"]
            _, n, decisions = assign(methods, inventory, ["yes"]*3)
            if n != expected["assignments"]:
                raise ValueError("Assignment count mismatch")
            counts["groups"] += 1
            counts["feasible"] += n > 0
            for i, decision in enumerate(decisions):
                _, chosen, candidates = decision["reviewed_joint"]
                counts["uses"] += 1
                if chosen != expected["chosen"][i] or n and candidates != expected["candidates"][i]:
                    raise ValueError("Decision mismatch")
                counts["choices_agree"] += 1
                counts["feasible_sets_agree"] += n > 0
            for condition in ("unknown", "no"):
                _, _, decisions = assign(methods, inventory, ["yes", "yes", condition])
                for decision in decisions:
                    if decision["reviewed_joint"][1] is not None:
                        raise ValueError("Unsupported joint choice")
                    counts[condition+"_premise_deferrals"] += 1
        result[category] = counts
    return result


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
