"""Paired public controls. Receipt identity, issue timing and certificate identity are distinct."""
import argparse
import calendar
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

from fetch_sources import FILES, HERE

sys.path.insert(0, str(HERE.parents[3]))
from thesis_research.src.lineage_constraints.engine import LineageEngine, Observation, TimeRange
from thesis_research.src.lineage_constraints.sql_lineage import SQLiteLineage

SECOND = 1_000_000_000
CASE = HERE.parents[1] / "2026-11-30/external_case"


def utc_ns(stamp):
    """Preserve all printed fractional digits. Accept the XML's seven or nine digits."""
    whole, fraction = stamp.removesuffix("Z").split(".")
    if not stamp.endswith("Z") or not re.fullmatch("[0-9]{1,9}", fraction):
        raise ValueError("Expected UTC with at most nine fractional digits")
    return calendar.timegm(datetime.fromisoformat(whole).timetuple()) * SECOND + int(fraction.ljust(9, "0"))


def extract(payload):
    digest = sha256(payload).hexdigest()
    if digest != FILES["splunk.xml"][2]:
        raise ValueError("Expected pinned exercise")
    identities, people, events, uses = {}, {}, [], []
    for e in ET.fromstring(b"<Events>"+payload+b"</Events>"):
        code = int(e.findtext("{*}System/{*}EventID"))
        stamp = utc_ns(e.find("{*}System/{*}TimeCreated").get("SystemTime"))
        f = {item.get("Name"): item.text or "" for item in e.findall("{*}EventData/{*}Data")}
        if code == 4768 and int(f["Status"], 0) == 0 and int(f["PreAuthType"]) in (15, 16, 17):
            uses.append((stamp, f["TargetUserName"].strip().casefold()))
        elif code in (4886, 4887):
            host = e.findtext("{*}System/{*}Computer")
            req = f["RequestId"].strip()
            who = f["Requester"].strip().casefold()
            if not all((host, req, who)):
                raise ValueError("Incomplete CA control key")
            names = {x.strip().casefold() for x in re.findall(r"(?i)upn=([^\r\n&]+)", f["Attributes"])}
            events.append((code, stamp, (host, req), who, names))
    (use, target), = uses
    if not target or len({identity[0] for _, _, identity, _, _ in events}) != 1:
        raise ValueError("Expected one CA host and a named authentication")
    rows = {"receipts": [], "issues": [], "fixture_sha256": digest}
    for code, stamp, identity, who, names in events:
        entry = {"time_ns": stamp - use, "requester": people.setdefault(who, len(people)),
                 "answer": identities.setdefault(identity, len(identities))}
        if code == 4887:
            entry["matches_target"] = target in names
        rows["receipts" if code == 4886 else "issues"].append(entry)
    return rows


def receipt_control(rows):
    receipts = rows["receipts"]
    received = {r["answer"] for r in receipts}
    issued = {item["answer"] for item in rows["issues"]}
    if len(received) != len(receipts) or len(issued) != len(rows["issues"]):
        raise ValueError("Duplicate CA request key within an event type")
    # Keep unpaired cases in the denominator, including any accidentally forced choice.
    out = dict(shared_keys=len(issued & received), issues_without_receipt=len(issued - received),
               receipts_without_issue=len(received - issued))
    mismatch_ns = []
    for method in ("requester", "requester_nonfuture", "latest_nonfuture"):
        c = Counter(dict.fromkeys(("queries", "correct", "wrong", "ambiguous", "unmatched",
                                   "candidate_pairs", "retained"), 0))
        for issue in rows["issues"]:
            c["queries"] += 1
            candidates = [r for r in receipts if r["requester"] == issue["requester"]]
            if method != "requester":
                candidates = [r for r in candidates if r["time_ns"] <= issue["time_ns"]]
            if method == "latest_nonfuture" and candidates:
                latest = max(r["time_ns"] for r in candidates)
                candidates = [r for r in candidates if r["time_ns"] == latest]
            # The request key is hidden until the candidate set is complete.
            hit = any(r["answer"] == issue["answer"] for r in candidates)
            c["candidate_pairs"] += len(candidates)
            c["retained"] += hit
            if len(candidates) == 1:
                c["correct" if hit else "wrong"] += 1
                if not hit and method == "latest_nonfuture":
                    mismatch_ns.append(issue["time_ns"] - candidates[0]["time_ns"])
            else:
                c["ambiguous" if candidates else "unmatched"] += 1
        out[method] = c
    out["latest_nonfuture_wrong_lags_ns"] = sorted(mismatch_ns)
    return out


def clock_test(issues):
    result = {}
    for offset in (0, 60, 300, 600):
        radius = offset * SECOND
        # One bound on relative error. A strict tie is not earlier.
        result[str(offset)] = {}
        for scope in ("all", "matching_account"):
            times = [r["time_ns"] for r in issues if scope == "all" or r["matches_target"]]
            result[str(offset)][scope] = dict(definitely_prior=sum(t + radius < 0 for t in times),
                                              possibly_prior=sum(t - radius < 0 for t in times))
    return result


def reverse_case(case):
    """Use only the fingerprint for prediction. Use issuer and serial solely to check it."""
    row = case["database_row"]
    request = row["request_id"]
    if request != case["issued_certificates_entry"]["request_id"]:
        raise ValueError("Mismatched CA context")
    stamp = TimeRange(0, 0)
    issuer = case["issuing_ca"]
    ca_print = bytes.fromhex(row["held_out_fingerprint"])
    results = {}
    for use in case["authentications"]:
        kdc_print = bytes.fromhex(use["held_out_fingerprint"])
        if (len(ca_print) != 20 or len(kdc_print) != 20 or use["issuer"] != issuer or
                int(use["status"], 0) or use["preauth"] != 16):
            raise ValueError("Unexpected authentication or fingerprint")
        records = [Observation("issue", "issuance", stamp, issuer, request),
                   Observation("row", "bridge", stamp, issuer, request, thumbprint=ca_print.hex()),
                   Observation("use", "authentication", stamp, issuer, thumbprint=kdc_print.hex())]
        engine = LineageEngine()
        for r in records:
            engine.add(r)
        decision = engine.decisions["use"]
        choices = {"reference": (decision.issuance_id, decision.candidate_ids)}
        for name, mode in (("guarded_sql", "guarded"), ("strong_sql", "strong_join")):
            db = SQLiteLineage(mode)
            try:
                for r in records:
                    db.add(r)
                choice = db.decisions()["use"]
                choices[name] = (choice.issuance_id, choice.candidates)
            finally:
                db.close()
        # Deferral with a candidate is distinct from excluding that candidate.
        outcomes = {k: ("match" if chosen == "issue" else "defer" if candidates else "exclude")
                    for k, (chosen, candidates) in choices.items()}
        truth = "match" if int(row["serial"], 16) == int(use["serial"], 16) else "exclude"
        results[str(use["figure"])] = dict(serial_check=truth, fingerprint_decisions=outcomes)
    return results


def run(rows):
    case = json.loads((CASE/"records.json").read_bytes())
    return dict(receipt_to_issuance=receipt_control(rows), relative_clock_seconds=clock_test(rows["issues"]),
                fingerprint_only=reverse_case(case))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Re-extract the anonymous fields from the pinned XML")
    args = parser.parse_args()
    data = extract(args.extract.read_bytes()) if args.extract else run(json.loads((HERE/"exercise.json").read_bytes()))
    print(json.dumps(data, sort_keys=True, indent=2))
