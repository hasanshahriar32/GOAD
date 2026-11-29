"""Summarize paired candidate sets for the six transfer batches in results.json."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import product
import json
from pathlib import Path
import sys

METHODS = ("reference", "guarded_sql", "strong_sql")
CONDITIONS = (
    "full", "one_ca_row_missing", "no_ca_rows", "one_issuance_event_missing",
    "kdc_issuer_serial", "kdc_issuer_fingerprint", "kdc_issuer_only",
)
BATCHES = tuple(f"r{index:02d}" for index in range(1, 7))
METRICS = (
    "cases", "correct", "wrong", "unresolved", "truth_retained",
    "candidate_pairs", "incorrect_candidate_pairs",
)
DELTAS = ("correct", "truth_retained", "candidate_pairs", "incorrect_candidate_pairs")


def summarize(replay):
    """Recompute each batch/method count and check the reported whole-cohort totals."""
    by_case = defaultdict(dict)
    by_group = defaultdict(Counter)
    batch_labels = defaultdict(dict)
    for row in replay["decisions"]:
        batch, case, method, condition = (row[k] for k in ("batch", "case", "method", "condition"))
        labels = (row["auth_id"], row["truth"])
        if batch_labels[batch].setdefault(case, labels) != labels:
            raise ValueError(f"Scoring label changed for {case}")
        conditions = by_case[batch, case]
        key = (condition, method)
        if key in conditions:
            raise ValueError(f"Duplicate decision in {case}: {key}")
        chosen, truth = row["chosen"], row["truth"]
        candidates = frozenset(row["candidates"])
        if len(candidates) != len(row["candidates"]):
            raise ValueError(f"Repeated candidate in {case}")
        if chosen is not None and chosen not in candidates:
            raise ValueError(f"Chosen issuance missing from candidates in {case}")
        conditions[key] = (row["status"], chosen, candidates)
        n = by_group[batch, condition, method]
        n["cases"] += 1
        n["correct"] += chosen == truth
        n["wrong"] += chosen is not None and chosen != truth
        n["unresolved"] += chosen is None
        n["truth_retained"] += truth in candidates
        n["candidate_pairs"] += len(candidates)
        n["incorrect_candidate_pairs"] += len(candidates - {truth})

    if set(batch_labels) != set(BATCHES):
        raise ValueError("Expected six published batches")
    for batch, cases in batch_labels.items():
        if len(cases) != 4 or any(len(set(column)) != 4 for column in zip(*cases.values())):
            raise ValueError(f"Expected four distinct certificate uses and issuances in {batch}")
    for batch_case, conditions in by_case.items():
        if set(conditions) != set(product(CONDITIONS, METHODS)):
            raise ValueError(f"Incomplete or unexpected conditions in {batch_case}")
        for condition in CONDITIONS:
            if conditions[condition, "reference"] != conditions[condition, "guarded_sql"]:
                raise ValueError(f"Guarded implementations disagree for {batch_case} in {condition}")
    for condition, method in product(CONDITIONS, METHODS):
        total = sum((by_group[batch, condition, method] for batch in BATCHES), Counter())
        for metric in ("correct", "wrong", "unresolved", "truth_retained"):
            if total[metric] != replay["summary"][condition][method][metric]:
                raise ValueError(f"Discrepancy in {condition}, {method}, {metric}")
    return by_group


def write_tsv(groups, stream):
    fields = ["batch", "condition", "method", *METRICS]
    fields.extend(f"{metric}_minus_strong_sql" for metric in DELTAS)
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for batch, condition, method in product(BATCHES, CONDITIONS, METHODS):
        counts = groups[batch, condition, method]
        comparator = groups[batch, condition, "strong_sql"]
        row = dict(batch=batch, condition=condition, method=method, **counts)
        for metric in DELTAS:
            row[f"{metric}_minus_strong_sql"] = counts[metric] - comparator[metric]
        writer.writerow(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="Saved decision-level replay JSON")
    args = parser.parse_args()
    write_tsv(summarize(json.loads(args.results.read_text())), sys.stdout)
