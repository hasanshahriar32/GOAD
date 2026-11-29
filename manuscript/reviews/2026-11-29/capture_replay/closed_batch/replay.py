"""Replay all CA-row masks and a certificate-reuse control on the six saved batches."""
import argparse
from collections import defaultdict
from dataclasses import replace
from hashlib import sha256
from itertools import combinations, permutations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MANUSCRIPT = next(p for p in HERE.parents if p.name == "manuscript")
sys.path.insert(0, str(MANUSCRIPT / "scripts"))
from replay_transfer_evidence import COHORT, predictions, project, scoring_labels
from verify_public_certificate_evidence import read, verify


def injective(candidates, observed_ids):
    fits = [p for p in permutations(observed_ids) if all(value in row for value, row in zip(p, candidates))]
    possible = [sorted(set(col)) for col in zip(*fits)] if fits else [[], [], [], []]
    forced = [row[0] if len(row) == 1 else None for row in possible]
    return {"assignments": len(fits), "candidates": possible, "chosen": forced}


def infer(issued, uses, bridges, observed_ids=range(4)):
    pred = predictions(issued + uses + list(bridges))
    indices = {r.record_id: number for r, number in zip(issued, observed_ids)}
    if len(indices) != 4 or len(set(indices.values())) != 4:
        raise ValueError("Expected four distinct observed issuance IDs")
    views = {}
    for name, key in (("guarded", "reference"), ("strong", "strong_sql")):
        rows = [pred[key][use.record_id] for use in uses]
        views[name] = {"candidates": [sorted(indices[c] for c in row[2]) for row in rows],
                       "chosen": [indices[row[1]] if row[1] is not None else None for row in rows]}
    views["injective"] = injective(views["guarded"]["candidates"], observed_ids)
    return views


def main(directory):
    batches = defaultdict(list)
    for path in sorted(read(directory / "cases.json")):
        if path.split("/")[0] == COHORT:
            batches[Path(path).name.split("_")[0]].append(path)
    masks, reuse, replacements, projected = [], [], [], {}
    identity_checks = {}
    for batch, paths in batches.items():
        issued, uses, bridges = project([read(directory / path / "evidence.json") for path in paths])
        issued.sort(key=lambda r: r.record_id)
        uses.sort(key=lambda r: r.record_id)
        projected[batch] = issued, uses, bridges
        ids = [r.identity() for r in uses]
        identity_checks[batch] = {
            "issuer_serial": len({(r["issuer"], r["serial"]) for r in ids}),
            "fingerprints": len({r["thumbprint"] for r in ids}),
        }
        if any(not all(r[k] for k in ("issuer", "serial", "thumbprint")) for r in ids):
            raise ValueError("Incomplete authentication identity")
        for size in range(5):
            for omitted in combinations(range(4), size):
                kept = [bridges[r.request_id] for i, r in enumerate(issued) if i not in omitted]
                masks.append(dict(batch=batch, omitted=omitted, **infer(issued, uses, kept)))
        for absent in range(4):
            original = issued[absent]
            decoy = replace(original, record_id="constructed-unrelated-issuance",
                            request_id="constructed-unused-request")
            if any(r.record_id == decoy.record_id or r.request_id == decoy.request_id for r in issued):
                raise ValueError("Constructed record collides with observed evidence")
            visible = issued.copy()
            visible[absent] = decoy
            # ID 4 belongs only to the decoy. The missing historical issuance retains its original ID.
            ids = list(range(4))
            ids[absent] = 4
            kept = [bridge for request, bridge in bridges.items() if request != original.request_id]
            replacements.append(dict(batch=batch, absent=absent, decoy=4,
                                     **infer(visible, uses, kept, ids)))
        for target, donor in permutations(range(4), 2):
            modified = uses.copy()
            other = uses[donor]
            modified[target] = replace(uses[target], issuer=other.issuer, serial=other.serial,
                                       thumbprint=other.thumbprint, skid=other.skid)
            reuse.append(dict(batch=batch, target=target, donor=donor,
                              **infer(issued, modified, bridges.values())))
    verification = verify(directory)
    if verification["transfer_leaf_signatures_verified"] != 24:
        raise ValueError("Unexpected transfer certificate total")
    truth = {}
    for batch, (issued, uses, bridges) in projected.items():
        labels = scoring_labels(issued, uses, bridges, batches[batch], directory)
        issuance_ids = [r.record_id for r in issued]
        truth[batch] = [issuance_ids.index(labels[r.record_id][1]) for r in uses]
    return {"release_manifest_sha256": sha256((directory / "MANIFEST.json").read_bytes()).hexdigest(),
            "distinct_use_identities": identity_checks, "verified_truth": truth,
            "masks": masks, "reuse_controls": reuse, "coverage_controls": replacements}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = main(args.evidence_directory)
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
