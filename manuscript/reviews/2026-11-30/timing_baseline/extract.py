"""Build a cohort-local ordering of observed CA and KDC records from verified evidence."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from cryptography import x509
from cryptography.hazmat.primitives import hashes

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from verify_public_certificate_evidence import hexkey, read, verify


def tick(timestamp):
    stamp = re.fullmatch(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?Z', timestamp)
    if not stamp:
        raise ValueError('Unexpected UTC timestamp')
    whole = datetime.fromisoformat(stamp[1]).replace(tzinfo=timezone.utc)
    return int(whole.timestamp()) * 10**9 + int((stamp[2] or '').ljust(9, '0'))


def unique(values):
    values = list(values)
    if len(values) != 1:
        raise ValueError(f'Expected one match, received {len(values)}')
    return values[0]


def project(root, cases):
    issues, uses, authorities = {}, {}, set()
    for case in cases:
        evidence = read(root / case / 'evidence.json')
        authorities.add(evidence['context']['ca_name'].casefold())
        for event in evidence['events']:
            fields = event['fields']
            key = event['computer'], event['record_id']
            if event['event_id'] == 4887:
                pool = issues
            elif (event['event_id'] == 4768 and fields.get('PreAuthType') in ('15', '16', '17')
                  and fields.get('Status') in ('0', '0x0', '0x00000000')):
                pool = uses
            else:
                continue
            if pool.setdefault(key, event) != event:
                raise ValueError('Inconsistent duplicate record')
    if len(authorities) != 1 or issues.keys() & uses.keys():
        raise ValueError('Cohort requires one CA and distinct event keys')
    issue_keys, use_keys = sorted(issues), sorted(uses)
    times = {key: tick(event['recorded_time']) for pool in (issues, uses) for key, event in pool.items()}
    levels = {t: i for i, t in enumerate(sorted(set(times.values())))}
    data = {'same_host': len({k[0] for k in times}) == 1,
            'issuances': [levels[times[k]] for k in issue_keys],
            'uses': [levels[times[k]] for k in use_keys]}
    # Only the scoring pass below reads certificates, bridge rows or outcomes.
    parents = {}
    for case in cases:
        ev = read(root / case / 'evidence.json')
        if ev['reported_outcome'] == 'certificate_authentication_rejected':
            continue
        leaf = x509.load_der_x509_certificate((root / case / 'certificate.der').read_bytes())
        serial, fingerprint = hexkey(format(leaf.serial_number, 'x')), hexkey(leaf.fingerprint(hashes.SHA1()).hex())
        row = unique(r for r in ev['ca_rows'] if hexkey(r['Serial Number']) == serial
                     and hexkey(r['Certificate Hash']) == fingerprint)
        request = row['Issued Request ID']
        aid = unique(k for k, e in uses.items() if hexkey(e['fields'].get('CertThumbprint')) == fingerprint
                     and hexkey(e['fields'].get('CertSerialNumber')) == serial
                     and e['fields'].get('CertIssuerName', '').casefold() == ev['context']['ca_name'].casefold())
        iid = unique(k for k, e in issues.items() if e['fields']['RequestId'] == request)
        if aid in parents:
            raise ValueError('Scoring label repeated')
        parents[aid] = issue_keys.index(iid)
    if parents.keys() != uses.keys():
        raise ValueError('Successful authentication inventory differs from scoring roster')
    return dict(data, parents=[parents[k] for k in use_keys])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    verify(args.evidence)
    groups = defaultdict(list)
    for case in read(args.evidence / 'cases.json'):
        groups[case.split('/')[0]].append(case)
    print(json.dumps({k: project(args.evidence, v) for k, v in sorted(groups.items())}, indent=2))
