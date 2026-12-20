"""Rebuild labels from receipts, test observed reuse and compare indistinguishable histories."""
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / "public_sources"
sys.path.insert(0, str(PUBLIC))
sys.path.insert(0, str(HERE.parents[1]/"2026-11-29/independent_validation"))
from native_replay import Observation, TimeRange, predict
from batch_score import assign


def observed(issues, uses, inventory=()):
    """No receipts, leaf fingerprints or ticket fingerprints enter this projection."""
    t = TimeRange(0, 0)
    audit = [Observation("i"+i["request"], "issuance", t, "ca", i["request"], serial=i["serial"]) for i in issues]
    auth = [Observation(f"u{j}", "authentication", t, "ca", serial=u["serial"],
                        preauth_type=u["preauth"]) for j, u in enumerate(uses)]
    rows = [Observation("b"+b["request"], "bridge", t, "ca", b["request"],
                        b["serial"], b["fingerprint"]) for b in inventory]
    return audit + rows, auth


def receipt_labels(receipts, uses):
    """No issuance serial, KDC serial, CA database row, trial ID or clock enters the join."""
    lookup = {c["fingerprint"]: "i"+c["request"] for c in receipts}
    if (len(lookup) != len(receipts) or len(set(lookup.values())) != len(receipts)
            or not all(lookup) or any(not c["request"] for c in receipts)):
        raise ValueError("Missing or repeated client binding")
    if any(u["fingerprint"] not in lookup for u in uses):
        raise ValueError("Ticket lacks a unique client witness")
    return {f"u{i}": lookup[u["fingerprint"]] for i, u in enumerate(uses)}


def check_roster(g):
    req = [i["request"] for i in g["issues"]]
    if (len(req) != len(set(req)) or len(req) != g["request_audits"]
            or sorted(req) != sorted(c["request"] for c in g["receipts"])):
        raise ValueError("Receipt and audit rosters differ")


def tally(out, decisions, gold):
    for method, choices in decisions.items():
        if choices.keys() != gold.keys():
            raise ValueError("Changed use roster")
        for uid, (_, picked, _) in choices.items():
            out[method].update(correct=int(picked == gold[uid]), deferred=int(picked is None),
                               wrong=int(picked is not None and picked != gold[uid]))


def primary(cohorts):
    counts, keys = Counter(), {}
    decisions = defaultdict(lambda: defaultdict(Counter))
    answers = {}
    for name, g in sorted(cohorts.items()):
        check_roster(g)
        version, = {i["version"] for i in g["issues"]}
        audit, auth = observed(g["issues"], g["uses"])
        frozen = predict(audit+auth)
        truth = receipt_labels(g["receipts"], g["uses"])
        if len(set(truth.values())) != len(truth):
            raise ValueError("Repeated primary parent")
        tally(decisions["version_"+version], frozen, truth)
        answers[name] = [v[1:] for v in truth.values()]
        keys[name] = {}
        for field in ("csr", "key"):
            multiplicity = Counter(c[field] for c in g["receipts"])
            shared = sum(n for n in multiplicity.values() if n > 1)
            keys[name][field] = dict(distinct=len(multiplicity), shared=shared,
                                     largest_group=max(multiplicity.values()))
            counts.update({field+"_shared": shared, field+"_groups": len(multiplicity)})
        counts.update(receipts=len(g["receipts"]), successful_uses=len(truth),
                      request_audits=g["request_audits"], issuances=len(g["issues"]),
                      without_success=len(g["receipts"])-len(truth))
        counts.update("csr_"+c["algorithm"] for c in g["receipts"])
    return dict(counts=counts, keys=keys, serial_only=decisions), answers


def compare(answers, original):
    if answers.keys() != original.keys():
        raise ValueError("Different cohorts")
    counts = Counter()
    for name, sequence in answers.items():
        for a, b in zip(sequence, original[name]["labels"], strict=True):
            counts.update(compared=1, agree=int(a == b), disagree=int(a != b))
    return counts


def file_swaps(cohorts):
    """Break co-storage but preserve the CSR and public-key checks. No archive file is edited."""
    result = defaultdict(Counter)
    for g in cohorts.values():
        native = {i["request"]: i["serial"] for i in g["issues"]}
        version, = {i["version"] for i in g["issues"]}
        original = receipt_labels(g["receipts"], g["uses"])
        if any(native[c["request"]] not in ("", c["serial"]) for c in g["receipts"]):
            raise ValueError("Unaltered serial mismatch")
        for a, b in combinations(g["receipts"], 2):
            if a["csr"] != b["csr"]:
                continue
            if a["key"] != b["key"] or a["serial"] == b["serial"]:
                raise ValueError("Invalid reuse control")
            changes = {a["request"]: b, b["request"]: a}
            records = [dict(r, serial=changes[r["request"]]["serial"],
                            fingerprint=changes[r["request"]]["fingerprint"])
                       if r["request"] in changes else r for r in g["receipts"]]
            altered = receipt_labels(records, g["uses"])
            different = sum(v != altered[k] for k, v in original.items())
            visible = any(native[k] and native[k] != v["serial"] for k, v in changes.items())
            row = result["version_"+version]
            row.update(pairs=1, detected_by_serial=int(visible))
            row[f"changed_{different}_labels"] += 1
    return result


def collection(g):
    check_roster(g)
    if len(g["issues"]) != 1 or not g["issues"][0]["serial"]:
        raise ValueError("Expected one native seed issuance")
    rows = g["inventory"]
    if len({r["request"] for r in rows}) != len(rows):
        raise ValueError("Duplicate CA row")
    receipt, = g["receipts"]
    if [r["request"] for r in rows if (r["serial"], r["fingerprint"]) ==
            (receipt["serial"], receipt["fingerprint"])] != [receipt["request"]]:
        raise ValueError("Pilot inventory mismatch")
    result = defaultdict(lambda: defaultdict(Counter))
    by_arm = defaultdict(Counter)
    for arm in sorted({u["arm"] for u in g["uses"]}):
        uses = [u for u in g["uses"] if u["arm"] == arm]
        for u in uses:
            by_arm[arm].update(uses=1, seen_in_polls=int(u["in_poll"]),
                               seen_in_verification=int(u["in_verification"]))
        for condition, issues, exports in (
            ("native_seed", g["issues"], []), ("export_without_issuance", [], rows),
            ("seed_and_export", g["issues"], rows),
        ):
            audit, auth = observed(issues, uses, exports)
            frozen = predict(audit+auth)
            tally(result[condition], frozen, receipt_labels(g["receipts"], uses))
    identities = {(u["serial"], u["fingerprint"]) for u in g["uses"]}
    if identities != {(receipt["serial"], receipt["fingerprint"])}:
        raise ValueError("Pilot certificate changed")
    return dict(by_arm=by_arm, conditions=result, seed_uses_excluded=g["excluded_seed_uses"],
                distinct_certificates=len(identities), inventory_rows=len(rows), poll_exports=g["poll_exports"])


def hide(uses, index):
    return [replace(row, serial="", thumbprint="") if i == index else row for i, row in enumerate(uses)]


def repeated(cohort):
    """Each visible input is scored against its clean parent and three repeat possibilities."""
    stats = Counter()
    scores = defaultdict(lambda: defaultdict(Counter))
    for batch in sorted({i["batch"] for i in cohort["issues"]}):
        issues = [i for i in cohort["issues"] if i["batch"] == batch]
        uses = [u for u in cohort["uses"] if u["batch"] == batch]
        if not batch or len(issues) != 4 or len(uses) != 4 or not all(i["serial"] for i in issues):
            raise ValueError("Expected intact transfer batch")
        audit, auth = observed(issues, uses)
        inventory = {row.record_id for row in audit}
        for index, item in enumerate(auth):
            masked = hide(auth, index)
            decisions = predict(audit+masked)
            domains = [dict(reference=decisions["reference"][u.record_id]) for u in masked]
            _, n, policies = assign(domains, inventory, ["yes", "unknown", "yes"])
            for rule in ("assumed_joint", "reviewed_joint"):
                decisions[rule] = {r.record_id: p[rule] for r, p in zip(masked, policies, strict=True)}
            gold = receipt_labels(cohort["receipts"], uses)
            if set(gold.values()) != inventory:
                raise ValueError("Clean history fails distinctness or coverage")
            stats.update(visible_inputs=1, unique_assignments=int(n == 1))
            tally(scores["clean"], decisions, gold)
            for j, other in enumerate(auth):
                if j == index:
                    continue
                alternative = list(auth)
                alternative[index] = replace(item, serial=other.serial)
                if alternative == auth or hide(alternative, index) != masked:
                    raise ValueError("Not an indistinguishable substitution")
                truth = dict(gold)
                truth[item.record_id] = gold[other.record_id]
                stats.update(repeat_histories=1, same_inputs=1)
                tally(scores["repeat"], decisions, truth)
    return dict(counts=stats, scores=scores)


def window_scores(windows, answers):
    if windows.keys() != answers.keys():
        raise ValueError("Different window cohorts")
    totals = Counter()
    results = defaultdict(lambda: defaultdict(Counter))
    overlaps = defaultdict(Counter)
    for name, groups in windows.items():
        seen = set()
        for group in groups:
            rows = group["issues"]
            uses = group["uses"]
            ids = [u["uid"] for u in uses]
            if len(set(ids)) != len(ids) or seen.intersection(ids):
                raise ValueError("Repeated window use")
            seen.update(ids)
            totals.update(windows=1, windows_without_success=int(not uses), uses=len(ids), issuances=len(rows),
                          no_export_windows=int(not group["original_rows"]),
                          uses_without_export=len(ids) if not group["original_rows"] else 0)
            correct = {}
            for condition, native, export in (("neither", False, False), ("native_only", True, False),
                                               ("export_only", False, True), ("both_available", True, True)):
                issues = [dict(request=r["request"], serial=r["serial"] if native else "") for r in rows]
                inv = [dict(request=r["request"], serial=r["exported"], fingerprint="")
                       for r in rows if export and r["exported"]]
                audit, auth = observed(issues, uses, inv)
                frozen = predict(audit+auth)
                gold = {f"u{j}": "i"+answers[name][int(uid[1:])] for j, uid in enumerate(ids)}
                if not set(gold.values()) <= {"i"+r["request"] for r in rows}:
                    raise ValueError("Parent outside original window")
                tally(results[condition], frozen, gold)
                correct[condition] = {method: {k for k, v in choices.items() if v[1] == gold[k]}
                                      for method, choices in frozen.items()}
            for method in correct["both_available"]:
                native = correct["native_only"][method]
                exports = correct["export_only"][method]
                overlaps[method].update(event_only=len(native - exports), export_only=len(exports - native),
                                        both=len(native & exports), neither=len(uses)-len(native | exports))
        if seen != {f"u{i}" for i in range(len(answers[name]))}:
            raise ValueError("Incomplete ticket coverage")
    return dict(counts=totals, conditions=results, overlap=overlaps)


def run(data, original_path):
    report, answers = primary(data["cohorts"])
    out = dict(primary=report, same_request_swaps=file_swaps(data["cohorts"]), collection=collection(data["pilot"]),
               hidden_reuse=repeated(data["cohorts"]["transfer_workload_01"]))
    out["windows"] = window_scores(json.loads((HERE/"windows.json").read_bytes()), answers)
    # Only now read the earlier scoring key. Agreement is a result, never an inclusion criterion.
    report["previous_labels"] = compare(answers, json.loads(original_path.read_bytes())["cohorts"])
    return out


if __name__ == "__main__":
    data = json.loads((HERE/"equality.json").read_bytes())
    print(json.dumps(run(data, PUBLIC/"native_equality.json"), sort_keys=True, indent=2))
