"""Check the defensive lineage engines against a pinned, unlabelled Windows log fixture."""

import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from xml.etree import ElementTree

MANUSCRIPT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(MANUSCRIPT / 'scripts'))
from replay_transfer_evidence import LineageEngine, Observation, TimeRange, predictions

REVISION = '8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb'
FILE = 'datasets/attack_techniques/T1649/certify_abuse/certify_esc1_abuse_winsecurity.log'
URL = f'https://media.githubusercontent.com/media/splunk/attack_data/{REVISION}/{FILE}'
DIGEST = 'eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f'


def inspect_fixture(payload):
    if sha256(payload).hexdigest() != DIGEST:
        raise ValueError('Fixture digest differs from the pinned Git LFS payload')
    events = ElementTree.fromstring(b'<Events>' + payload + b'</Events>')
    counts = Counter(event.findtext('{*}System/{*}EventID') for event in events)
    result = {'fixture_sha256': DIGEST, 'event_counts': dict(sorted(counts.items()))}
    for use_time, condition in [(True, 'reported_utc'), (False, 'identity_only')]:
        records = []
        request_ids = {}
        for event in events:
            kind = event.findtext('{*}System/{*}EventID')
            source = event.findtext('{*}System/{*}Computer')
            number = event.findtext('{*}System/{*}EventRecordID')
            key = source + ':' + number
            data = {d.get('Name'): d.text or '' for d in event.findall('{*}EventData/{*}Data')}
            timestamp = event.find('{*}System/{*}TimeCreated').attrib['SystemTime']
            moment = datetime.fromisoformat(timestamp.replace('Z', '+00:00')).timestamp()
            bounds = TimeRange.around(moment if use_time else 0.0)
            if kind == '4887':
                records.append(Observation(key, 'issuance', bounds, request_id=data['RequestId'],
                                           skid=data['SubjectKeyIdentifier']))
                request_ids[key] = data['RequestId']
            elif kind == '4768' and int(data['Status'], 0) == 0 and data['PreAuthType'] in ('15', '16', '17'):
                records.append(Observation(key, 'authentication', bounds, issuer=data['CertIssuerName'],
                                           serial=data['CertSerialNumber'], thumbprint=data['CertThumbprint'],
                                           preauth_type=int(data['PreAuthType'])))
        outputs = {}
        if use_time:
            engine = LineageEngine()
            for record in records:
                engine.add(record)
            methods = {'reference': {
                key: (d.status, d.issuance_id, d.candidate_ids)
                for key, d in engine.decisions.items()
            }}
        else:
            methods = predictions(records)
        for method, decisions in methods.items():
            if len(decisions) != 1:
                raise ValueError('Expected one successful certificate authentication')
            status, selected, candidates = next(iter(decisions.values()))
            outputs[method] = {
                'status': status,
                'selected_request': request_ids.get(selected),
                'candidate_requests': sorted((request_ids[c] for c in candidates), key=int),
            }
        result[condition] = outputs
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', nargs='?', type=Path, help='Path to an offline copy of the pinned XML payload')
    args = parser.parse_args()
    if args.fixture:
        payload = args.fixture.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            payload = response.read()
    print(json.dumps(inspect_fixture(payload), indent=2))
