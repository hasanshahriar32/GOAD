"""Recount candidate and definite links from the anonymized replay using only stdlib."""
from collections import Counter
from itertools import combinations, permutations, product
from math import factorial
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
IDS = set(range(4))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def assignment_check(row):
    local = row["guarded"]["candidates"]
    fits = [way for way in product(*local) if len(set(way)) == 4]
    pairs = [sorted({way[i] for way in fits}) for i in range(4)]
    forced = [p[0] if len(p) == 1 else None for p in pairs]
    require(row["injective"] == dict(candidates=pairs, chosen=forced, assignments=len(fits)),
            "Assignment enumeration disagrees")


def count(row, method, truth, observed=IDS, expected_wrong=0):
    pred = row[method]
    candidates, chosen = pred["candidates"], pred["chosen"]
    require(len(candidates) == len(chosen) == 4, "Unexpected number of uses")
    for opts, val in zip(candidates, chosen):
        require(len(set(opts)) == len(opts) and set(opts) <= observed, "Repeated or undefined candidate")
        require(val is None or opts == [val], "Inconsistent definite result")
    require(sum(v is not None and v != t for v, t in zip(chosen, truth)) == expected_wrong,
            "Unexpected incorrect chosen link count")
    return (sum(map(len, candidates)), sum(v is not None for v in chosen),
            sum(t in opts for t, opts in zip(truth, candidates)))


def check(data):
    truth = data["verified_truth"]
    require(set(truth) == {f"r{i:02d}" for i in range(1, 7)}, "Unexpected batches")
    for batch, labels in truth.items():
        require(len(labels) == 4 and set(labels) == IDS, "Certificate labels differ")
        require(data["distinct_use_identities"][batch] == dict(issuer_serial=4, fingerprints=4),
                "Distinct certificate-use identifiers required")
    masks = Counter((r["batch"], tuple(r["omitted"])) for r in data["masks"])
    require(masks == Counter((b, ids) for b in truth for m in range(5)
                             for ids in combinations(sorted(IDS), m)), "Masks incomplete or repeated")
    print("Omitted  Masks  Guarded P/D/T  Strong P/D/T  Injective P/F/T  Assignments")
    for m in range(5):
        rows = [r for r in data["masks"] if len(r["omitted"]) == m]
        # Removed rows are compatible with each use. Intact rows each have a single matching use.
        # The batch constraint permits arbitrary permutations only among missing issuances.
        expected = ((4 - m + 4*m, 4 if m == 0 else 0, 4), (4-m, 4-m, 4-m),
                    (4-m+m*m, 4 if m <= 1 else 4-m, 4))
        for row in rows:
            assignment_check(row)
            counts = tuple(count(row, method, truth[row["batch"]]) for method in ("guarded", "strong", "injective"))
            require(counts == expected and row["injective"]["assignments"] == factorial(m),
                    "Unexpected mask result")
        print(f"{m:7}  {len(rows):5}  " + "  ".join("/".join(map(str,t)) for t in expected)
              + f"  {factorial(m)}")
    controls = data["reuse_controls"]
    configs = Counter((r["batch"], r["target"], r["donor"]) for r in controls)
    require(configs == Counter((b, i, j) for b in truth for i, j in permutations(IDS, 2)),
            "Reuse controls incomplete or repeated")
    for row in controls:
        labels = truth[row["batch"]].copy()
        labels[row["target"]] = labels[row["donor"]]
        assignment_check(row)
        for method in ("guarded", "strong"):
            require(count(row, method, labels) == (4, 4, 4), "Reuse local scoring differs")
        require(count(row, "injective", labels) == (0, 0, 0), "Infeasible batch expected")
    print(f"{len(controls)} reuse controls, {len(controls)} infeasible assignments, "
          f"{4*len(controls)} correct decisions each for the guard and strong SQL join.")


    coverage = data["coverage_controls"]
    require(Counter((r["batch"], r["absent"]) for r in coverage) ==
            Counter((b, absent) for b in truth for absent in IDS), "Missing or repeated coverage control")
    for row in coverage:
        labels = truth[row["batch"]]
        absent, decoy = row["absent"], row["decoy"]
        require(decoy == 4 and decoy not in labels, "Unexpected decoy")
        visible = IDS - {absent} | {decoy}
        assignment_check(row)
        require(count(row, "guarded", labels, visible) == (7, 0, 3), "Coverage guarded scoring")
        require(count(row, "strong", labels, visible) == (3, 3, 3), "Coverage strong scoring")
        require(count(row, "injective", labels, visible, expected_wrong=1) == (4, 4, 3)
                and row["injective"]["assignments"] == 1, "Coverage injective scoring")
        require(row["injective"]["chosen"][labels.index(absent)] == decoy,
                "Expected the false assignment to use the constructed issuance")
    print(f"{len(coverage)} coverage controls, {len(coverage)} wrong forced and {3*len(coverage)} "
          "correct forced links, zero wrong definite links from the guard or strong SQL join.")


if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "decisions.json").read_text()))
