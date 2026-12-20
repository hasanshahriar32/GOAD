"""Extract per-window serial comparisons without opening client results or supplementary exports."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from extract import RELEASE, checked, collect, hexvalue, inventory, labels, reader


def summarize(sources):
    # Use the same sorted event positions as the separate receipt reconstruction.
    issues, uses = [], []
    for events, _ in sources.values():
        issues.extend(k for k, r in events.items() if r[0] == 4887)
        uses.extend(k for k, r in events.items() if r[0] == 4768)
    if len(issues) != len(set(issues)) or len(uses) != len(set(uses)):
        raise ValueError("Overlapping windows")
    requests = {k: str(i+1) for i, k in enumerate(sorted(issues))}
    tickets = {k: f"u{i}" for i, k in enumerate(sorted(uses))}
    projected = []
    for events, rows in sources.values():
        ca = {r["request"]: r["serial"] for r in rows}
        if len(ca) != len(rows):
            raise ValueError("Repeated original export entry")
        audit, auth = [], []
        for k, (code, _, fields) in sorted(events.items()):
            if code == 4887:
                serial = fields.get("SerialNumber", "").strip()
                req = str(int(fields["RequestId"]))
                audit.append(dict(request=requests[k], serial=hexvalue(serial, True) if serial else "",
                                  exported=ca.get(req, "")))
            if code == 4768:
                auth.append(dict(uid=tickets[k], serial=hexvalue(fields["CertSerialNumber"], True),
                                 preauth=int(fields["PreAuthType"])))
        if not audit:
            raise ValueError("Missing issuance records")
        # No receipt, client certificate, trial name or answer key is used for the codebook.
        encode = labels([r[x] for r in audit+auth for x in ("serial", "exported") if r.get(x)], "window")
        for r in audit+auth:
            for x in ("serial", "exported"):
                if r.get(x):
                    r[x] = encode[r[x]]
        projected.append(dict(issues=audit, uses=auth, original_rows=len(rows)))
    return sorted(projected, key=lambda g: int(g["issues"][0]["request"]))


def extract(public, raw):
    artifact = reader(public, RELEASE)
    sources, snapshots = defaultdict(dict), {}
    for case in json.loads(artifact("cases.json")):
        name = case.split("/")[0]
        digest = json.loads(artifact(case+"/evidence.json"))["source_provenance"]["trial_manifest_sha256"]
        manifest = json.loads(checked(raw/case/"manifest.json", digest))
        export = "99_ca_bridge.json"
        if (raw/case/export).exists() != (export in manifest):
            raise ValueError("Original export inventory changed")
        key = name, manifest["events.xml"]
        if snapshots.setdefault(key, manifest.get(export)) != manifest.get(export):
            raise ValueError("Transfer window has conflicting snapshots")
        read = reader(raw/case, digest)
        events = collect(read, ["events.xml"])
        rows = inventory(read, export) if export in manifest else []
        sources[name][key] = events, rows
    return {name: summarize(group) for name, group in sources.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.public, args.raw), indent=2, sort_keys=True))
