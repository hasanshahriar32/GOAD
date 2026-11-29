"""Reproduce the offline transfer-capture evidence availability analysis."""

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import hashlib
from pathlib import Path
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes

from verify_public_certificate_evidence import read, verify

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from thesis_research.src.lineage_constraints.engine import (  # noqa: E402
    LineageEngine, Observation, TimeRange, hex_key, text,
)
from thesis_research.src.lineage_constraints.sql_lineage import SQLiteLineage  # noqa: E402

PROTOCOL = ROOT / 'manuscript/reviews/2026-11-29/capture_replay/PROTOCOL.md'
COHORT = 'transfer_workload_01'
TIME = TimeRange(0, 0)
CONDITIONS = (
    'full', 'one_ca_row_missing', 'no_ca_rows',
    'one_issuance_event_missing', 'kdc_issuer_serial',
    'kdc_issuer_fingerprint', 'kdc_issuer_only',
)


def unique(items, description):
    items = list(items)
    if len(items) != 1:
        raise ValueError(f'Expected one {description}, found {len(items)}')
    return items[0]


def project(cases):
    """Pool released audit records within a batch and project identity fields."""
    issuer = unique({e['context']['ca_name'] for e in cases}, 'issuer scope')
    events = {}
    bridges = {}
    for evidence in cases:
        for event in evidence['events']:
            if event['event_id'] in (4887, 4768):
                key = f"{event['computer']}:{event['record_id']}"
                if events.setdefault(key, event) != event:
                    raise ValueError(f'Conflicting release events for {key}')
        for row in evidence['ca_rows']:
            request = row['Issued Request ID']
            bridge = Observation(
                f'ca:{request}', 'bridge', TIME, issuer, request,
                row['Serial Number'], row['Certificate Hash'],
            )
            if bridges.setdefault(request, bridge) != bridge:
                raise ValueError(f'Conflicting export rows for request {request}')

    issued, uses = [], []
    for key, event in sorted(events.items()):
        fields = event['fields']
        if event['event_id'] == 4887:
            issued.append(Observation(key, 'issuance', TIME, issuer, fields['RequestId']))
        elif (fields.get('Status') in ('0', '0x0', '0x00000000')
              and fields.get('PreAuthType') in ('15', '16', '17')):
            uses.append(Observation(
                key, 'authentication', TIME, fields['CertIssuerName'],
                serial=fields['CertSerialNumber'], thumbprint=fields['CertThumbprint'],
                preauth_type=int(fields['PreAuthType']),
            ))
    if (len(issued), len(uses), len(bridges)) != (4, 4, 4):
        raise ValueError('Batch needs four issuance records, uses and CA rows')
    if {r.request_id for r in issued} != set(bridges):
        raise ValueError('Issuance requests and CA rows differ')
    return issued, uses, bridges


def snapshots(issued, uses, bridges):
    first = min(bridges, key=int)
    all_bridges = list(bridges.values())
    yield 'full', issued + uses + all_bridges
    yield 'one_ca_row_missing', issued + uses + [v for k, v in bridges.items() if k != first]
    yield 'no_ca_rows', issued + uses
    yield 'one_issuance_event_missing', [r for r in issued if r.request_id != first] + uses + all_bridges
    yield 'kdc_issuer_serial', issued + [replace(r, thumbprint='') for r in uses] + all_bridges
    yield 'kdc_issuer_fingerprint', issued + [replace(r, serial='') for r in uses] + all_bridges
    yield 'kdc_issuer_only', issued + [replace(r, serial='', thumbprint='') for r in uses] + all_bridges


def predictions(records):
    ref = LineageEngine()
    ref.records = {r.record_id: r for r in records}
    ref.recompute()
    results = {'reference': {
        aid: (d.status, d.issuance_id, d.candidate_ids)
        for aid, d in ref.decisions.items()
    }}
    for label, mode in [('guarded_sql', 'guarded'), ('strong_sql', 'strong_join')]:
        db = SQLiteLineage(mode)
        try:
            for r in records:
                db.add(r)
            results[label] = {
                aid: (d.status, d.issuance_id, tuple(sorted(d.candidates)))
                for aid, d in db.decisions().items()
            }
        finally:
            db.close()
    if results['reference'] != results['guarded_sql']:
        raise ValueError('Reference and guarded SQL differ')
    return results


def scoring_labels(issued, uses, bridges, case_paths, evidence_dir):
    """Recover the expected audit link from each verified public leaf."""
    labels = {}
    for case in case_paths:
        cert = x509.load_der_x509_certificate((evidence_dir / case / 'certificate.der').read_bytes())
        serial = hex_key(format(cert.serial_number, 'x'), serial=True)
        fingerprint = cert.fingerprint(hashes.SHA1()).hex()
        row = unique((r for r in bridges.values()
                      if r.identity()['serial'] == serial
                      and r.identity()['thumbprint'] == fingerprint), 'leaf-matched CA row')
        issue = unique((r for r in issued if r.request_id == row.request_id), 'CA issuance')
        use = unique((r for r in uses if r.identity() == {
            'issuer': text(row.issuer), 'serial': serial,
            'thumbprint': fingerprint, 'skid': '',
        }), 'leaf-matched KDC event')
        labels[use.record_id] = (case, issue.record_id)
    if len(labels) != 4 or len({issue for _, issue in labels.values()}) != 4:
        raise ValueError('Expected four one-to-one issuance-to-use labels per batch')
    return labels


def run(evidence_dir):
    batches = defaultdict(list)
    for case in sorted(read(evidence_dir / 'cases.json')):
        if case.split('/')[0] == COHORT:
            batches[Path(case).name.split('_')[0]].append(case)
    if len(batches) != 6 or any(len(paths) != 4 for paths in batches.values()):
        raise ValueError('Expected six batches of four published cases')

    projected, predicted = {}, {}
    for batch, case_paths in batches.items():
        projected[batch] = project([read(evidence_dir / case / 'evidence.json') for case in case_paths])
        predicted[batch] = {
            condition: predictions(records)
            for condition, records in snapshots(*projected[batch])
        }

    verified = verify(evidence_dir)
    if verified['transfer_leaf_signatures_verified'] != 24:
        raise ValueError('Expected 24 verified transfer leaf signatures')

    totals = defaultdict(Counter)
    backfill = defaultdict(Counter)
    rows = []
    for batch, case_paths in batches.items():
        for aid, (case, truth) in scoring_labels(*projected[batch], case_paths, evidence_dir).items():
            for condition, methods in predicted[batch].items():
                for method, decisions in methods.items():
                    status, chosen, candidates = decisions[aid]
                    row = totals[condition, method]
                    row['correct'] += chosen == truth
                    row['wrong'] += chosen is not None and chosen != truth
                    row['unresolved'] += chosen is None
                    row['truth_retained'] += truth in candidates
                    rows.append(dict(batch=batch, case=case, condition=condition, method=method,
                                     auth_id=aid, truth=truth, status=status, chosen=chosen,
                                     candidates=candidates))
                    if condition == 'one_ca_row_missing':
                        full = predicted[batch]['full'][method][aid][1]
                        backfill[method]['new_correct_links'] += chosen != truth and full == truth
                        backfill[method]['definite_links_withdrawn'] += chosen is not None and full != chosen
    if len(rows) != 24 * len(CONDITIONS) * 3:
        raise ValueError('Unexpected number of replay decisions')
    return {
        'protocol_sha256': hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        'public_manifest_sha256': hashlib.sha256((evidence_dir / 'MANIFEST.json').read_bytes()).hexdigest(),
        'batches': len(batches), 'certificate_uses': len(batches) * 4,
        'summary': {condition: {method: dict(totals[condition, method])
                                for method in ('reference', 'guarded_sql', 'strong_sql')}
                    for condition in CONDITIONS},
        'backfill': {method: dict(metrics) for method, metrics in backfill.items()},
        'decisions': rows,
    }


if __name__ == '__main__':
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence_directory', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = run(args.evidence_directory)
    with args.output.open('x') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'decisions'}, indent=2))
