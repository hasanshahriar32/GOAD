"""Score complete investigator-pilot forms against the locked case key."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import argparse
import csv
import io
import json
import math
import zipfile


ROOT = Path(__file__).resolve().parent
OPTIONS = {
    "resolved:I1", "resolved:I2", "ambiguous", "uncertain_order",
    "conflicting", "unverified", "rejected",
}


def assignment(row):
    return tuple(row[k] for k in ("case_id", "stage", "block", "position", "arm"))


def score(response_path, packet_number):
    with (ROOT / "facilitator_key.csv").open(newline="") as file:
        key = {(r["case_id"], r["stage"]): r["expected"] for r in csv.DictReader(file)}
    with zipfile.ZipFile(ROOT / f"packet_{packet_number}.zip") as packet:
        expected = list(csv.DictReader(io.StringIO(packet.read("responses.csv").decode())))
    with response_path.open(newline="") as file:
        responses = list(csv.DictReader(file))
    if list(map(assignment, responses)) != list(map(assignment, expected)):
        raise ValueError("Response rows must match the assigned packet and preserve stage order.")
    codes = {r["participant_code"].strip() for r in responses}
    if len(codes) != 1 or "" in codes:
        raise ValueError("Use one nonempty participant code for the form.")
    results = defaultdict(list)
    previous = {}
    for r in responses:
        expected_answer = key[r["case_id"], r["stage"]]
        conclusion = r["conclusion"].strip()
        if conclusion not in OPTIONS:
            raise ValueError(f"Invalid conclusion for {r['case_id']} stage {r['stage']}: {conclusion!r}")
        confidence = int(r["confidence"])
        duration = float(r["elapsed_seconds"])
        if not 0 <= confidence <= 100 or not math.isfinite(duration) or duration <= 0:
            raise ValueError("Confidence must be 0–100 and elapsed seconds must be positive and finite.")
        correct = conclusion == expected_answer
        old = previous.get(r["case_id"])
        revision_needed = bool(old and old[0] != expected_answer)
        results[r["arm"]].append({
            "correct": correct,
            "unsupported_definite_link": conclusion.startswith("resolved:") and not correct,
            "definite_opportunity": expected_answer.startswith("resolved:"),
            "correct_definite_link": expected_answer.startswith("resolved:") and correct,
            "revision_needed": revision_needed,
            "correct_revision": revision_needed and old[0] == old[1] and correct,
            "initially_correct_revision_opportunity": revision_needed and old[0] == old[1],
            "seconds": duration,
        })
        previous[r["case_id"]] = expected_answer, conclusion
    return {
        arm: {
            "stages": len(rows),
            **{k: sum(row[k] for row in rows) for k in rows[0] if k != "seconds"},
            "median_stage_seconds": median(row["seconds"] for row in rows),
        }
        for arm, rows in results.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response_csv", type=Path)
    parser.add_argument("--packet", type=int, choices=range(1, 5), required=True)
    args = parser.parse_args()
    print(json.dumps(score(args.response_csv, args.packet), indent=2))
