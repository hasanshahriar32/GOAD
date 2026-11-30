"""Replay identifier availability for the one issued-certificate row published in Figure 10."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
from local_certificate_decision import local_decision
from replay_transfer_evidence import Observation, TimeRange, predictions


def run(case):
    when = TimeRange(0, 0)
    row = case['database_row']
    rid = row['request_id']
    if case['issued_certificates_entry']['request_id'] != rid:
        raise ValueError('Published CA views refer to different requests')
    if rid in case['illustrated_4887_request_ids'].values():
        raise ValueError('Re-evaluate strict audit-event eligibility')
    # Using the CA issued list as issuance provenance is an alternate projection.
    issue = Observation('ca-list-' + rid, 'issuance', when, issuer=case['issuing_ca'], request_id=rid)
    bridge = Observation('ca-db-' + rid, 'bridge', when, issuer=case['issuing_ca'],
                         request_id=rid, serial=row['serial'])
    out = []
    for use in case['authentications']:
        if int(use['status'], 0) != 0 or use['preauth'] != 16:
            raise ValueError('Expected successful certificate authentication')
        auth = Observation('kdc-' + str(use['figure']), 'authentication', when,
                           issuer=use['issuer'], serial=use['serial'], preauth_type=use['preauth'])
        for projection, evidence in [('ca_list_and_serial', [issue, bridge]),
                                     ('request_and_issuer_only', [issue]),
                                     ('bridge_without_issuance_anchor', [bridge])]:
            methods = {k: v[auth.record_id] for k, v in predictions([auth, *evidence]).items()}
            status, _, candidates = methods['reference']
            methods['local_exclusion'] = local_decision(methods['strong_sql'][2], candidates,
                                                       conflict=status == 'conflicting_evidence')
            out.append(dict(figure=use['figure'], projection=projection, methods={
                k: dict(status=status, selected=chosen, candidates=list(ids))
                for k, (status, chosen, ids) in methods.items()}))
    # Neither fingerprint nor the figure's pairing verdict is supplied to a method.
    ca_hash = bytes.fromhex(row['held_out_fingerprint'])
    checks = {}
    for use in case['authentications']:
        kdc_hash = bytes.fromhex(use['held_out_fingerprint'])
        if len(ca_hash) != 20 or len(kdc_hash) != 20:
            raise ValueError('Invalid fingerprint transcription')
        checks[str(use['figure'])] = ca_hash == kdc_hash
    return {'matches_request_10_by_withheld_fingerprint': checks, 'decisions': out}


if __name__ == '__main__':
    print(json.dumps(run(json.loads((HERE / 'records.json').read_bytes())), sort_keys=True, indent=2))
