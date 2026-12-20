"""Compare the captured 4887 serial with the reduced replay on identical certificate uses."""
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import combinations
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "2026-12-19"))
import delivery_order as delivery
from thesis_research.src.lineage_constraints.engine import LineageEngine, Observation, TimeRange
from thesis_research.src.lineage_constraints.sql_lineage import SQLiteLineage


def predict(records):
    """Return per-use decisions without receiving the answer key."""
    engine = LineageEngine()
    engine.records = {r.record_id: r for r in records}
    if len(engine.records) != len(records):
        raise ValueError("Repeated record binding")
    engine.recompute()
    decisions = {"reference": {k: (d.status, d.issuance_id, sorted(d.candidate_ids))
                               for k, d in engine.decisions.items()}}
    for name, strategy in (("guarded_sql", "guarded"), ("strong_sql", "strong_join")):
        db = SQLiteLineage(strategy)
        try:
            for r in records:
                db.add(r)
            decisions[name] = {k: (v.status, v.issuance_id, sorted(v.candidates))
                               for k, v in db.decisions().items()}
        finally:
            db.close()
    if decisions["reference"] != decisions["guarded_sql"]:
        raise ValueError("Guard implementations disagree")
    return decisions


def score(records, gold):
    """Evaluate independently, then compare against the held-out observed parent."""
    for name, choices in predict(records).items():
        if choices.keys() != gold.keys():
            raise ValueError("Target roster changed")
        counts = Counter()
        for k, (status, chosen, candidates) in choices.items():
            counts.update(uses=1, correct=int(chosen == gold[k]),
                          wrong=int(chosen is not None and chosen != gold[k]),
                          deferred=int(chosen is None), retained=int(gold[k] in candidates),
                          pairs=len(candidates), conflict=int(status == "conflicting_evidence"))
        yield name, counts


def observations(group, batch, native):
    t = TimeRange(0, 0)
    issues, bridges, uses, gold = [], [], [], {}
    for entry in group["issues"]:
        if entry["batch"] != batch:
            continue
        request = entry["request"]
        issues.append(Observation("i"+request, "issuance", t, "ca", request,
                                  serial=entry["native"] if native else ""))
        bridges.append(Observation("b"+request, "bridge", t, "ca", request, *entry["bridge"]))
    for i, (item, label) in enumerate(zip(group["uses"], group["labels"], strict=True)):
        if item["batch"] != batch:
            continue
        key = "u"+str(i)
        uses.append(Observation(key, "authentication", t, "ca", serial=item["identity"][0],
                                thumbprint=item["identity"][1], preauth_type=item["preauth"]))
        gold[key] = "i"+label
    if not set(gold.values()) <= {i.record_id for i in issues}:
        raise ValueError("Label outside capture pool")
    return issues, bridges, uses, gold


def run(data):
    counts = defaultdict(Counter)
    results = defaultdict(lambda: defaultdict(Counter))
    def record(condition, records, gold):
        for name, stats in score(records, gold):
            results[condition][name].update(stats)
    orders = defaultdict(list)
    for key, group in sorted(data["cohorts"].items()):
        version, = {i["version"] for i in group["issues"]}
        row = counts["v"+version]
        for i in group["issues"]:
            row.update(issuances=1, serial=int(bool(i["native"])), serial_agrees=int(i["native"] == i["bridge"][0]),
                       selected_serial=int(i["projected_serial"]), separate_san=int(i["separate_san"]),
                       attributes_contain_upn=int(i["upn_in_attributes"]))
        row["successful_uses"] += len(group["uses"])
        for batch in sorted({i["batch"] for i in group["issues"]}):
            issue, bridge, uses, gold = observations(group, batch, True)
            record(f"v{version}/native_no_export", issue+uses, gold)
            record(f"v{version}/native_full_export", issue+bridge+uses, gold)
            if batch is None:
                continue
            if len(issue) != 4 or len(uses) != 4:
                raise ValueError("Expected four-use transfer group")
            for arm, native in (("serial_retained", True), ("serial_omitted", False)):
                issue, bridge, uses, gold = observations(group, batch, native)
                parents = [i.record_id for i in issue]
                orders[arm].append((issue, bridge, uses, [parents.index(gold[u.record_id]) for u in uses]))
                record(arm+"/no_export", issue+uses, gold)
                record(arm+"/full_export", issue+bridge+uses, gold)
                for withheld in range(4):
                    visible = [b for j,b in enumerate(bridge) if j != withheld]
                    record(arm+"/one_export_omission", issue+visible+uses, gold)
                # Cross each wrong request-to-leaf association with every single hidden use.
                for a,b in combinations(range(4), 2):
                    wrong = bridge.copy()
                    for i,j in ((a,b),(b,a)):
                        wrong[i] = replace(bridge[i], serial=bridge[j].serial, thumbprint=bridge[j].thumbprint)
                    for n, use in enumerate(uses):
                        masked = uses.copy()
                        masked[n] = replace(use, serial="", thumbprint="")
                        affected = parents.index(gold[use.record_id]) in (a,b)
                        record(arm+("/swap_affected" if affected else "/swap_unaffected"),
                               issue+wrong+masked, gold)
    timing = {arm: delivery.evaluate(batches) for arm, batches in orders.items()}
    if timing["serial_omitted"] != json.loads((HERE.parents[1]/"2026-12-19/delivery_order.json").read_bytes()):
        raise ValueError("Reduced delivery comparison differs from original")
    return dict(schema=counts, outcomes=results, delivery=timing)


if __name__ == "__main__":
    print(json.dumps(run(json.loads((HERE/"native_equality.json").read_bytes())), indent=2, sort_keys=True))
