"""Freeze four-use decisions before opening physical labels. Keep all screened groups."""
import argparse
from collections import Counter, defaultdict
from itertools import permutations
import json
from pathlib import Path

import adjudicate as a

GROUP = ("site", "block", "batch", "stage")
ROSTER = GROUP + ("disposition", "reason", "case_ids")
PREMISES = ("inventory_coverage", "distinct_certificate_uses", "association_integrity")
BASES = ("coverage_basis", "distinctness_basis", "integrity_basis")
REVIEW = GROUP + tuple(x for pair in zip(PREMISES, BASES) for x in pair)
RULES = a.METHODS + ("reviewed_joint", "assumed_joint")


def groups(path, columns, stage):
    out = {}
    for row in a.csv_read(path, columns):
        key = tuple(row[k] for k in GROUP[:3])
        if not all(k.strip() for k in key) or key in out or row["stage"] != str(stage):
            raise ValueError("Missing or repeated group, or wrong stage")
        out[key] = row
    return out


def assign(methods, issued, judgments):
    guarded = [m["reference"] for m in methods]
    conflict = any(g[0] == "conflicting_evidence" for g in guarded)
    solutions = [] if conflict else [p for p in permutations(sorted(issued))
                                     if all(v in g[2] for v, g in zip(p, guarded, strict=True))]
    reason = ("conflict" if conflict else "infeasible" if not solutions else
              "premise_no" if "no" in judgments else "premise_unknown" if "unknown" in judgments else "eligible")
    rows = []
    for i, method in enumerate(methods):
        domain = sorted({s[i] for s in solutions})
        choice = domain[0] if len(domain) == 1 else None
        tentative = ("forced" if choice else "ambiguous", choice, domain)
        defer = (reason, None, guarded[i][2])
        rows.append(dict(method, reviewed_joint=tentative if reason == "eligible" else defer,
                         assumed_joint=tentative if solutions else defer))
    return reason, len(solutions), rows


def validate_inventory(stages, members, stage):
    pool = None
    for case in members:
        observed = {k: v for k, v in stages[case, stage].items() if v["kind"] != "authentication"}
        if pool is not None and observed != pool:
            raise ValueError("Batch packets must share the same issuance and bridge observations")
        pool = observed
    issued = {k: v for k, v in pool.items() if v["kind"] == "issuance" and v["success"] is True}
    if len(issued) != 4:
        raise ValueError("Expected four successful issuance records")
    issuers = {v.get("issuer", "").strip().casefold() for v in issued.values()}
    if len(issuers) != 1 or "" in issuers:
        raise ValueError("Expected one identified issuing authority")
    requests = [v["request_id"].strip() for v in issued.values() if v.get("request_id", "").strip()]
    if len(requests) != len(set(requests)):
        raise ValueError("Repeated CA request")
    return issued


def repeated_identity(cases, stages, members, stage):
    seen = set()
    for case in members:
        auth = a.observation(stages[case, stage][cases[case]["auth_id"]]).identity()
        keys = set()
        if auth["thumbprint"]:
            keys.add(("thumbprint", auth["thumbprint"]))
        if auth["issuer"] and auth["serial"]:
            keys.add(("serial", auth["issuer"], auth["serial"]))
        if seen & keys:
            return True
        seen.update(keys)
    return False


def build(cases, stages, stage, roster_rows, reviews):
    if not roster_rows:
        raise ValueError("No screened groups. Report zero and omit this analysis")
    if set(reviews) != {k for k, r in roster_rows.items() if r["disposition"] == "assess"}:
        raise ValueError("Reviews must cover precisely the assessed groups")
    predictions = {r["case_id"]: r["methods"] for r in a.predict_rows(
        cases, {k: v for k, v in stages.items() if k[1] == stage})}
    used, results = set(), []
    for key, row in sorted(roster_rows.items()):
        members = row["case_ids"].split("|") if row["case_ids"] else []
        if row["disposition"] == "excluded":
            if not row["reason"].strip() or members:
                raise ValueError("Excluded group needs a reason and no members")
            results.append(dict(group=row, reason="excluded"))
            continue
        if row["disposition"] != "assess" or row["reason"] or len(members) != 4:
            raise ValueError("Assessed group needs four members and no exclusion reason")
        for case in members:
            if (case not in predictions or case in used or
                    (cases[case]["site"], cases[case]["block"]) != key[:2]):
                raise ValueError("Missing, repeated or cross-block use")
            used.add(case)
        review = reviews[key]
        judgments = [review[k] for k in PREMISES]
        if any(j not in {"yes", "no", "unknown"} for j in judgments) or any(not review[k].strip() for k in BASES):
            raise ValueError("Record all judgments and their bases")
        if judgments[1] == "yes" and repeated_identity(cases, stages, members, stage):
            raise ValueError("Distinct-use judgment conflicts with a repeated certificate identifier")
        issued = validate_inventory(stages, members, stage)
        reason, n, decisions = assign([predictions[c] for c in members], issued, judgments)
        results.append(dict(group=row, review=review, reason=reason, assignments=n,
                            uses=dict(zip(members, decisions, strict=True))))
    return dict(a.stage_freeze(cases, stages, stage, results), kind=f"batch-{stage}",
                batch_implementation=a.digest(Path(__file__).read_bytes()))


def freeze(roster, evidence, stage, screening, reviews, path):
    cases, stages = a.load_inputs(roster, evidence, first_only=stage == 1)
    a.output(path, build(cases, stages, stage, groups(screening, ROSTER, stage), groups(reviews, REVIEW, stage)))


def read_frozen(cases, stages, stage, path):
    expected = json.loads(path.read_bytes())
    items = expected["rows"]
    rosters, reviews = {}, {}
    for item in items:
        row = item["group"]
        key = tuple(row[k] for k in GROUP[:3])
        if row["stage"] != str(stage) or key in rosters:
            raise ValueError("Incorrect batch stage or repeated group")
        rosters[key] = row
        if "review" in item:
            reviews[key] = item["review"]
    actual = build(cases, stages, stage, rosters, reviews)
    if a.encode(actual) != a.encode(expected):
        raise ValueError("Batch freeze disagrees with current evidence, implementation or decisions")
    return {k: item for k, item in zip(sorted(rosters), items, strict=True)}


def physical_counts(decision, key):
    _, chosen, candidates = decision
    if key["verdict"] not in {"known", "unknown"} or (key["verdict"] == "known") != bool(key["physical_issuance"].strip()):
        raise ValueError("Unusable physical key")
    parent = key["physical_issuance"] if key["verdict"] == "known" else None
    return dict(uses=1, known=int(parent is not None), deferred=int(chosen is None),
                correct=int(parent is not None and parent == chosen),
                wrong=int(parent is not None and chosen is not None and parent != chosen),
                unknown_definite=int(parent is None and chosen is not None),
                retained=int(parent in candidates if parent is not None else False), pairs=len(candidates))


def score(roster, evidence, first, second, labels, path):
    cases, stages = a.load_inputs(roster, evidence)
    early, late = (read_frozen(cases, stages, stage, file) for stage, file in ((1, first), (2, second)))
    if early.keys() != late.keys():
        raise ValueError("Keep all groups through follow-up, including exclusions")
    blob = json.loads(labels.read_bytes())
    if blob != a.frozen("labels", roster, evidence, blob["rows"]):
        raise ValueError("Labels and evidence differ")
    truth = {(row["case_id"], row["stage"]): row["physical"] for row in blob["rows"]}
    if truth.keys() != stages.keys() or len(truth) != len(blob["rows"]):
        raise ValueError("Physical key coverage differs from the per-use study")
    if any(truth[c, 1] != v for (c, stage), v in truth.items() if stage == 2):
        raise ValueError("An authentication cannot change physical labels")
    estimates, changes, detail = [], [], []
    for k in early:
        before, after = early[k].get("uses", {}), late[k].get("uses", {})
        if after and before.keys() != after.keys():
            raise ValueError("Changed membership or new group at follow-up")
        for c in after:
            for rule in RULES:
                a1, a2 = before[c][rule], after[c][rule]
                changes.append(dict(site=k[0], block=k[1], batch=k[2], case_id=c, method=rule,
                                    before=a1[1], after=a2[1], gained=sorted(set(a2[2])-set(a1[2])),
                                    lost=sorted(set(a1[2])-set(a2[2]))))
    for stage, items in ((1, early), (2, late)):
        by_site = defaultdict(list)
        for key, item in items.items():
            counts = {rule: Counter() for rule in RULES}
            for c, methods in item.get("uses", {}).items():
                for rule, decision in methods.items():
                    counts[rule].update(physical_counts(decision, truth[c, stage]))
            row = dict(site=key[0], block=key[1], batch=key[2], stage=stage, reason=item["reason"],
                       exclusion=item["group"]["reason"], methods=counts)
            detail.append(row)
            by_site[key[0]].append(row)
            by_site[""].append(row)
        for site, rows in sorted(by_site.items()):
            stats = {rule: Counter() for rule in RULES}
            for row in rows:
                for rule, tally in row["methods"].items():
                    stats[rule].update(tally)
            estimates.append(dict(stage=stage, site=site or None, screened=len(rows),
                                  reasons=Counter(r["reason"] for r in rows), methods=stats))
    a.output(path, dict(estimates=estimates, batches=detail, followup_changes=changes,
                        sha256=[a.digest(p.read_bytes()) for p in (first, second, labels)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    for fn, args in ((freeze, ("stage", "screening", "reviews")), (score, ("first", "second", "labels"))):
        sub = actions.add_parser(fn.__name__)
        sub.add_argument("roster", type=Path)
        sub.add_argument("evidence", type=Path)
        for name in args:
            if name == "stage":
                sub.add_argument(name, type=int, choices=(1, 2))
            else:
                sub.add_argument(name, type=Path)
        sub.add_argument("path", type=Path)
        sub.set_defaults(action=fn)
    options = vars(parser.parse_args())
    options.pop("command")
    action = options.pop("action")
    action(**options)
