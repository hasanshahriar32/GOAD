"""Audit original GOAD XML and export only equality codes for certificate identities."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "manuscript/scripts"))
from verify_public_certificate_evidence import verify, hexkey

MANIFEST = "b3ab9c2b6e47bddc6f62e0cd439661877d4cfceeefb96a750ed7fa7e6c009cce"


def audit(public, raw):
    if sha256((public / "MANIFEST.json").read_bytes()).hexdigest() != MANIFEST:
        raise ValueError("Wrong release")
    if verify(public)["transfer_leaf_signatures_verified"] != 24:
        raise ValueError("Public leaf verification failed")
    files = defaultdict(list)
    for case in json.loads((public/"cases.json").read_bytes()):
        item = json.loads((public/case/"evidence.json").read_bytes())
        blob = (raw/case/"events.xml").read_bytes()
        if sha256(blob).hexdigest() != item["source_provenance"]["selected_source_sha256"]["events.xml"]:
            raise ValueError("Capture changed")
        files[item["cohort"]].append((item, blob))
    return dict(manifest_sha256=MANIFEST, cohorts={k: project(v) for k, v in sorted(files.items())})


def project(cases):
    scope, = {e["context"]["ca_name"].strip().casefold() for e, _ in cases}
    records, selected, exported, targets, batches = {}, {}, {}, {}, {}
    for e, blob in cases:
        for event in ET.fromstring(blob):
            sy = event.find("{*}System")
            code = int(sy.findtext("{*}EventID"))
            if code not in (4768, 4887):
                continue
            ident = sy.findtext("{*}Computer"), int(sy.findtext("{*}EventRecordID"))
            fields = {f.get("Name"): f.text or "" for f in event.findall("{*}EventData/{*}Data")}
            row = code, sy.findtext("{*}Version"), fields
            if records.setdefault(ident, row) != row:
                raise ValueError("Conflicting raw event")
        for event in e["events"]:
            if event["event_id"] == 4887:
                key = event["computer"], int(event["record_id"])
                if selected.setdefault(key, event["fields"]) != event["fields"]:
                    raise ValueError("Conflicting release event")
        row, = e["ca_rows"]
        req = row["Issued Request ID"]
        if req in exported:
            raise ValueError("Repeated request in a cohort")
        exported[req] = (hexkey(row["Serial Number"]), hexkey(row["Certificate Hash"]))
        batches[req] = e["trial"].split("_")[0] if e["cohort"] == "transfer_workload_01" else None
        if e["reported_outcome"] != "certificate_authentication_rejected":
            if exported[req] in targets:
                raise ValueError("Duplicate certificate in scoring inventory")
            targets[exported[req]] = req
    issues, uses, labels = [], [], []
    # Preserve equality within the issuer. Never infer a native field from a CA export.
    serials, prints = {}, {}
    def token(values, value):
        return values.setdefault(value, format(len(values)+1, "x")) if value else ""
    def pair(s, t):
        return [token(serials, s), token(prints, t)]
    for key, (code, version, fields) in sorted(records.items()):
        if code != 4887:
            continue
        copy = selected.pop(key)
        if any(fields.get(k) != v for k, v in copy.items()):
            raise ValueError("Release projection differs from source")
        req = fields["RequestId"]
        native = fields.get("SerialNumber", "").strip()
        if native and not re.fullmatch("[0-9a-fA-F]+", native):
            raise ValueError("Review serial encoding")
        native = hexkey(native) if native else ""
        issues.append(dict(batch=batches[req], version=version, request=str(int(req)),
                           native=token(serials, native), projected_serial=bool(copy.get("SerialNumber")),
                           upn_in_attributes=bool(re.search(r"(?i)upn=([^\r\n&]+)", fields.get("Attributes", ""))),
                           separate_san=bool(fields.get("SubjectAlternativeName")),
                           bridge=pair(*exported[req])))
    if selected or len(issues) != len(exported) or len({r["request"] for r in issues}) != len(issues):
        raise ValueError("Issuance roster mismatch")
    # Pairing is for scoring only. Every eligible use is taken from the original capture.
    for key, (code, version, fields) in sorted(records.items()):
        if code != 4768 or int(fields["Status"], 0) or fields.get("PreAuthType") not in ("15","16","17"):
            continue
        if fields["CertIssuerName"].strip().casefold() != scope:
            raise ValueError("Unknown issuer")
        cert = (hexkey(fields["CertSerialNumber"]), hexkey(fields["CertThumbprint"]))
        uses.append(dict(identity=pair(*cert), preauth=int(fields["PreAuthType"])))
        labels.append(targets[cert])
    if sorted(labels) != sorted(targets.values()):
        raise ValueError("Successful use roster mismatch")
    # Determine the transfer groups independently of the answer key from the capture windows.
    membership = {}
    for e, _ in cases:
        if e["cohort"] == "transfer_workload_01":
            for event in e["events"]:
                if event["event_id"] != 4768:
                    continue
                f = event["fields"]
                if f.get("PreAuthType") not in ("15","16","17") or int(f["Status"], 0):
                    continue
                identity = tuple(pair(hexkey(f["CertSerialNumber"]), hexkey(f["CertThumbprint"])))
                batch = e["trial"].split("_")[0]
                if membership.setdefault(identity, batch) != batch:
                    raise ValueError("Multiple capture windows for a transfer use")
    for u in uses:
        u["batch"] = membership.get(tuple(u["identity"]))
    # Replace the original request numbers in the observations and scoring key together.
    index = {issue["request"]: str(i+1) for i, issue in enumerate(issues)}
    for issue in issues:
        issue["request"] = index[issue["request"]]
    return dict(issues=issues, uses=uses, labels=[index[r] for r in labels])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.public, args.raw), indent=2, sort_keys=True))
