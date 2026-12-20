"""Prepare blinded evidence, freeze labels and predictions separately, and score paired cases."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "manuscript/scripts"))
from local_certificate_decision import local_decision
from thesis_research.src.lineage_constraints.engine import LineageEngine, Observation, TimeRange
from thesis_research.src.lineage_constraints.sql_lineage import SQLiteLineage

METHODS = ("reference", "guarded_sql", "strong_sql", "local_exclusion", "direct_match")
ROSTER = ("case_id", "site", "block", "disposition", "reason", "auth_id", "followup")
SUPPORT = ("case_id", "stage", "verdict", "supported_issuance", "rationale", "source_locator")
PHYSICAL = ("case_id", "verdict", "physical_issuance", "rationale", "source_locator")
IDENTIFIERS = {"issuer", "request_id", "serial", "thumbprint", "skid"}
SOURCE_FILES = (
    HERE / "adjudicate.py",
    ROOT / "manuscript/scripts/local_certificate_decision.py",
    HERE / "PROTOCOL.md",
    ROOT / "thesis_research/src/lineage_constraints/engine.py",
    ROOT / "thesis_research/src/lineage_constraints/sql_lineage.py",
)


def digest(data):
    return sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def output(path, data):
    """Publish once, after serialization succeeds. Concurrent writers cannot replace it."""
    value = encode(data)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / "frozen.json"
        staged.write_bytes(value)
        os.link(staged, path)
    print(f"{digest(value)}  {path}")


def csv_read(path, header):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        records = csv.DictReader(stream)
        if records.fieldnames != list(header):
            raise ValueError(f"Unexpected header in {path.name}")
        rows = list(records)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"Incorrect column count in {path.name}")
    return rows


def write_sheet(path, header, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def index(rows, field):
    indexed = {}
    for row in rows:
        key = row[field]
        if not key.strip() or key in indexed:
            raise ValueError(f"Blank or duplicate {field}: {key!r}")
        indexed[key] = row
    return indexed


def observation(row):
    always = {"record_id", "kind", "time"}
    kind = row.get("kind")
    required = always | ({"success", "preauth_type"} if kind == "authentication" else {"success"} if kind == "issuance" else set())
    allowed = required | IDENTIFIERS
    if not required <= row.keys() <= allowed:
        raise ValueError("Observation fields differ from the evidence-only schema")
    if any(not isinstance(v, str) for k, v in row.items() if k not in {"success", "preauth_type", "time"}):
        raise ValueError("Identity and record fields must be strings")
    if row.get("success") is not None and type(row["success"]) is not bool:
        raise ValueError("success must be true, false or null")
    if row.get("preauth_type") is not None and type(row["preauth_type"]) is not int:
        raise ValueError("preauth_type must be an integer or null")
    bounds = row["time"]
    if (not isinstance(bounds, list) or len(bounds) != 2
            or any(type(t) not in (float, int) or not math.isfinite(t) for t in bounds)):
        raise ValueError("time must contain the lower and upper observed bounds")
    return Observation(**{**row, "time": TimeRange(*bounds)})


def load_inputs(roster, evidence, first_only=False):
    cases = index(csv_read(roster, ROSTER), "case_id")
    if not cases:
        raise ValueError("An empty roster contains no study cases")
    expected = set()
    targets = set()
    for key, row in cases.items():
        if not row["site"].strip() or not row["block"].strip():
            raise ValueError(f"Missing site or block for {key}")
        if row["disposition"] == "included":
            if not row["auth_id"].strip() or (not first_only and row["followup"] not in {"available", "unavailable"}):
                raise ValueError(f"Missing target or invalid followup for {key}")
            target = row["site"], row["auth_id"]
            if target in targets:
                raise ValueError(f"Repeated authentication target at site {row['site']}")
            targets.add(target)
            if not first_only and row["followup"] == "unavailable" and not row["reason"].strip():
                raise ValueError(f"Missing follow-up reason for {key}")
            expected.add((key, 1))
            if not first_only and row["followup"] == "available":
                expected.add((key, 2))
        elif row["disposition"] != "excluded" or not row["reason"].strip() or row["followup"] or row["auth_id"]:
            raise ValueError(f"Invalid exclusion for {key}")
    stages = {}
    for line in evidence.read_text().splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        if first_only and type(data.get("stage")) is int and data["stage"] == 2:
            continue
        if set(data) != {"case_id", "stage", "records"} or type(data["stage"]) is not int:
            raise ValueError("Unexpected snapshot schema")
        key = data["case_id"], data["stage"]
        if key not in expected or key in stages:
            raise ValueError(f"Unexpected or duplicate snapshot {key}")
        records = index(data["records"], "record_id")
        parsed = {k: observation(r) for k, r in records.items()}
        auth = parsed.get(cases[key[0]]["auth_id"])
        if auth is None or auth.kind != "authentication" or auth.success is not True or auth.preauth_type not in (15, 16, 17):
            raise ValueError(f"No eligible successful certificate authentication in {key}")
        if any(r.kind == "issuance" and r.success is True and r.time.upper > auth.time.lower
               for r in parsed.values()):
            raise ValueError(f"Unestablished issue-before-use order in {key}. Record the screening exclusion.")
        stages[key] = records
    if stages.keys() != expected:
        raise ValueError("Roster and snapshot stages disagree")
    # Both snapshots can gain or lose records. A retained ID refers to one immutable observation.
    for (key, stage), records in stages.items():
        if stage == 2:
            earlier = stages[key, 1]
            if any(records[k] != earlier[k] for k in records.keys() & earlier.keys()):
                raise ValueError(f"Reused ID with changed payload in {key}")
    return cases, stages


def prepare(roster, evidence, directory, first_only=False):
    cases, stages = load_inputs(roster, evidence, first_only=first_only)
    if directory.exists():
        raise FileExistsError(directory)
    with TemporaryDirectory(dir=directory.parent) as temporary:
        base = Path(temporary) / "packets"
        base.mkdir()
        for stage in ((1,) if first_only else (1, 2)):
            folder = base / f"stage{stage}"
            folder.mkdir()
            forms = []
            with (folder / "evidence.jsonl").open("w") as stream:
                for (case, number), records in sorted(stages.items()):
                    if number != stage:
                        continue
                    dossier = dict(case_id=case, stage=number, auth_id=cases[case]["auth_id"],
                                   records=list(records.values()))
                    print(json.dumps(dossier), file=stream)
                    forms.append(dict(case_id=case, stage=stage))
            write_sheet(folder / "support.csv", SUPPORT, forms)
        if not first_only:
            write_sheet(base / "physical.csv", PHYSICAL,
                        (dict(case_id=key) for key in sorted(cases) if cases[key]["disposition"] == "included"))
        base.rename(directory)


def frozen(kind, roster, evidence, rows):
    return dict(kind=kind, roster_sha256=digest(roster.read_bytes()),
                evidence_sha256=digest(evidence.read_bytes()),
                implementation={p.name: digest(p.read_bytes()) for p in SOURCE_FILES}, rows=rows)


def predict_rows(cases, stages):
    decisions = []
    for (case, stage), records in sorted(stages.items()):
        observations = [observation(r) for r in records.values()]
        aid = cases[case]["auth_id"]
        reference = LineageEngine()
        reference.records = {r.record_id: r for r in observations}
        reference.recompute()
        d = reference.decisions[aid]
        methods = {"reference": (d.status, d.issuance_id, sorted(d.candidate_ids))}
        for name, mode in (("guarded_sql", "guarded"), ("strong_sql", "strong_join")):
            db = SQLiteLineage(mode)
            try:
                for record in observations:
                    db.add(record)
                d = db.decisions()[aid]
                methods[name] = (d.status, d.issuance_id, sorted(d.candidates))
            finally:
                db.close()
        status, _, candidates = methods["reference"]
        methods["local_exclusion"] = local_decision(
            methods["strong_sql"][2], candidates, conflict=status == "conflicting_evidence")
        local = methods["local_exclusion"]
        methods["direct_match"] = (local if local[0] == "strong_match" else
                                   (status if status == "conflicting_evidence" else "defer", None, candidates))
        decisions.append(dict(case_id=case, stage=stage, methods=methods))
    return decisions


def predict(roster, evidence, path):
    decisions = predict_rows(*load_inputs(roster, evidence))
    output(path, frozen("predictions", roster, evidence, decisions))


def stage_freeze(cases, stages, stage, rows):
    # Canonical dossier and target namespaces at this cutoff. Follow-up availability
    # and future rows play no role in the identity of an earlier packet.
    dossiers = [dict(case_id=case, site=cases[case]["site"], block=cases[case]["block"],
                     auth_id=cases[case]["auth_id"], records=records)
                for (case, number), records in sorted(stages.items()) if number == stage]
    return dict(kind=f"support-{stage}", stage_evidence_sha256=digest(encode(dossiers)),
                implementation={p.name: digest(p.read_bytes()) for p in SOURCE_FILES}, rows=rows)


def support(roster, evidence, stage, sheet, path):
    cases, stages = load_inputs(roster, evidence, first_only=stage == 1)
    rows = index(csv_read(sheet, SUPPORT), "case_id")
    if rows.keys() != {case for case, number in stages if number == stage}:
        raise ValueError("Missing or additional stage label")
    for case, row in rows.items():
        verdict, issue = row["verdict"], row["supported_issuance"]
        if row["stage"] != str(stage):
            raise ValueError("Incorrect stage")
        if verdict not in {"unique", "defer", "indeterminate"} or bool(issue.strip()) != (verdict == "unique"):
            raise ValueError("Stage labels must identify a unique issuance, defer, or mark indeterminate")
        if verdict == "unique" and stages[case, stage].get(issue, {}).get("kind") != "issuance":
            raise ValueError("Unique judgment references an unobserved issuance")
        if not row["rationale"].strip() or not row["source_locator"].strip():
            raise ValueError("Stage judgment lacks a rationale or evidence locator")
    output(path, stage_freeze(cases, stages, stage, list(rows.values())))


def labels(roster, evidence, directory, first, second, path):
    cases, stages = load_inputs(roster, evidence)
    actual = index(csv_read(directory / "physical.csv", PHYSICAL), "case_id")
    if set(actual) != {key for key in cases if cases[key]["disposition"] == "included"}:
        raise ValueError("Physical labels must include every eligible case")
    for row in actual.values():
        if row["verdict"] not in {"known", "unknown"} or bool(row["physical_issuance"].strip()) != (row["verdict"] == "known"):
            raise ValueError("Physical labels must specify known with an ID, or unknown")
        if not row["rationale"].strip() or not row["source_locator"].strip():
            raise ValueError("Document the independent evidence or reason it was unavailable")
    locked = []
    for stage, source in ((1, first), (2, second)):
        blob = json.loads(source.read_bytes())
        expected = stage_freeze(cases, stages, stage, blob["rows"])
        if blob != expected:
            raise ValueError("Stage freeze has the wrong input or implementation hash")
        rows = index(blob["rows"], "case_id")
        if rows.keys() != {case for case, number in stages if number == stage}:
            raise ValueError("Stage freeze has the wrong cases")
        for case, row in rows.items():
            locked.append(dict(case_id=case, stage=stage, support=row, physical=actual[case]))
    output(path, frozen("labels", roster, evidence, locked))


def metrics(decision, label):
    _, chosen, candidates = decision
    if len(set(candidates)) != len(candidates) or chosen is not None and chosen not in candidates:
        raise ValueError("Malformed saved candidate set")
    support, truth = label["support"], label["physical"]
    eligible = support["verdict"] != "indeterminate"
    unique = support["verdict"] == "unique"
    known = truth["verdict"] == "known"
    correct = chosen == truth["physical_issuance"]
    justified = unique and chosen == support["supported_issuance"]
    return dict(stages=1, support_assessed=int(eligible), support_indeterminate=int(not eligible),
                support_unique=int(unique), definite=int(chosen is not None),
                unsupported_definite=int(eligible and chosen is not None and not justified),
                correct_supported_definite=int(justified), physical_known=int(known),
                correct_physical_definite=int(known and correct), wrong_physical_definite=int(
                    known and chosen is not None and not correct),
                true_candidate_retained=int(known and truth["physical_issuance"] in candidates),
                candidate_pairs=len(candidates), incorrect_candidate_pairs_known=sum(
                    c != truth["physical_issuance"] for c in candidates) if known else 0)


COUNT_FIELDS = ("stages", "support_assessed", "support_indeterminate", "support_unique", "definite",
                "unsupported_definite", "correct_supported_definite", "physical_known",
                "correct_physical_definite", "wrong_physical_definite", "true_candidate_retained",
                "candidate_pairs", "incorrect_candidate_pairs_known")


def scopes(case):
    return (("overall", "", ""), ("site", case["site"], ""), ("block", case["site"], case["block"]))


def score(roster, evidence, predictions_path, labels_path, path):
    cases, stages = load_inputs(roster, evidence)
    loaded = []
    for kind, source in (("predictions", predictions_path), ("labels", labels_path)):
        blob = json.loads(source.read_bytes())
        if {k: v for k, v in blob.items() if k != "rows"} != {
                k: v for k, v in frozen(kind, roster, evidence, []).items() if k != "rows"}:
            raise ValueError(f"{kind} are from a different roster, evidence set or implementation")
        rows = {(r["case_id"], r["stage"]): r for r in blob["rows"]}
        if rows.keys() != stages.keys() or len(rows) != len(blob["rows"]):
            raise ValueError(f"{kind} keys differ from expected case stages")
        loaded.append(rows)
    pred, gold = loaded
    # Include enrolled sites/blocks even if no cases or follow-ups can be scored.
    screening_flow = defaultdict(Counter)
    for case in cases.values():
        for scope in scopes(case):
            screening_flow[scope]["screened"] += 1
            screening_flow[scope]["included"] += case["disposition"] == "included"
    grouped = {(*scope, stage): {method: Counter(dict.fromkeys(COUNT_FIELDS, 0)) for method in METHODS}
               for scope in screening_flow for stage in (1, 2)}
    paired = defaultdict(Counter)
    for (case, stage), row in pred.items():
        label = gold[case, stage]
        stats = {method: metrics(row["methods"][method], label) for method in METHODS}
        disagreement = int(row["methods"]["reference"] != row["methods"]["guarded_sql"])
        for scope in scopes(cases[case]):
            key = (*scope, stage)
            for method, counts in stats.items():
                grouped[key][method].update(counts)
            paired[key]["reference_guarded_disagreements"] += disagreement
            if label["support"]["verdict"] != "indeterminate":
                left = stats["reference"]["unsupported_definite"]
                right = stats["strong_sql"]["unsupported_definite"]
                paired[key][("both" if left and right else "reference_only" if left else "strong_only" if right else "neither")] += 1
    changes = []
    for case in sorted(cases):
        if (case, 2) not in pred:
            continue
        for method in METHODS:
            _, before, early = pred[case, 1]["methods"][method]
            _, after, late = pred[case, 2]["methods"][method]
            truth = gold[case, 2]["physical"]
            physical = truth["physical_issuance"] if truth["verdict"] == "known" else None
            changes.append(dict(case_id=case, site=cases[case]["site"], block=cases[case]["block"],
                                method=method, before=before, after=after,
                                gained_candidates=sorted(set(late) - set(early)),
                                lost_candidates=sorted(set(early) - set(late)),
                                retained_before=physical in early if physical else None,
                                retained_after=physical in late if physical else None))
    screening = Counter((r["site"], r["block"], r["disposition"], r["reason"], r["followup"])
                        for r in cases.values())
    def estimate(key, counts):
        pairs = {arm: paired[key][arm] for arm in ("both", "reference_only", "strong_only", "neither")}
        denominator = sum(pairs.values())
        return dict(scope=key[0], site=key[1], block=key[2], stage=key[3], methods=counts,
                    screened=screening_flow[key[:3]]["screened"], included=screening_flow[key[:3]]["included"],
                    observed=counts["reference"]["stages"], support_assessed_pairs=denominator,
                    unsupported_definite_difference=(pairs["reference_only"] - pairs["strong_only"]) / denominator
                    if denominator else None,
                    reference_guarded_disagreements=paired[key]["reference_guarded_disagreements"],
                    unsupported_definite_pairs=pairs)

    result = dict(followup_changes=changes, predictions_sha256=digest(predictions_path.read_bytes()),
                  labels_sha256=digest(labels_path.read_bytes()),
                  screening=[dict(site=s, block=b, disposition=d, reason=r, followup=f, cases=n)
                             for (s, b, d, r, f), n in sorted(screening.items())],
                  estimates=[estimate(k, v) for k, v in sorted(grouped.items())])
    output(path, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    receipt = commands.add_parser("check-receipt", help="Compare an artifact with its independently retained digest")
    receipt.add_argument("artifact", type=Path)
    receipt.add_argument("expected_sha256")
    for func, names in [(prepare, ["directory"]), (predict, ["output"]),
                        (support, ["stage", "sheet", "output"]), (labels, ["directory", "first", "second", "output"]), (score, ["predictions", "labels", "output"])]:
        sub = commands.add_parser(func.__name__)
        for name in ["roster", "evidence", *names]:
            if name == "stage":
                sub.add_argument(name, type=int, choices=(1, 2))
            else:
                sub.add_argument(name, type=Path)
        if func is prepare:
            sub.add_argument("--first-only", action="store_true", help="Prepare stage 1 before collecting follow-up")
            names = [*names, "first_only"]
        sub.set_defaults(func=func, names=["roster", "evidence", *names])
    args = parser.parse_args()
    if args.command == "check-receipt":
        if digest(args.artifact.read_bytes()) != args.expected_sha256.strip().lower():
            parser.exit(1, "Digest differs from the supplied receipt.\n")
        print("Receipt matches.")
    else:
        args.func(*(getattr(args, name) for name in args.names))


if __name__ == "__main__":
    main()
