"""Retrospective coverage of successful certificate-bearing 4768s in retained Security exports."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET


PKINIT = {15, 16, 17}
CERT_FIELDS = ('CertIssuerName', 'CertSerialNumber', 'CertThumbprint')
PUBLIC_FIELDS = set(CERT_FIELDS) | {'Status', 'PreAuthType', 'TargetDomainName', 'TargetSid', 'TargetUserName'}
SUCCESS_OUTCOMES = {'privileged_certificate_use', 'self_certificate_use'}
REJECTION = 'certificate_authentication_rejected'


def checked_bytes(path, *expected):
    blob = path.read_bytes()
    digest = sha256(blob).hexdigest()
    if not all(value == digest for value in expected):
        raise ValueError('Evidence digest mismatch for ' + path.name)
    return blob, digest


def number(value):
    text = str(value if value is not None else '').strip().lower()
    if re.fullmatch(r'0x[0-9a-f]+', text):
        return int(text, 16)
    if re.fullmatch(r'[0-9]+', text):
        return int(text, 10)
    return None


def present(value):
    return bool(value and value.strip() not in ('', '-'))


def cert_identity(issuer, serial, thumb):
    if not all(present(x) for x in (issuer, serial, thumb)):
        return None
    serial = re.sub(r'[\s:]', '', serial.lower()).removeprefix('0x')
    thumb = re.sub(r'[\s:]', '', thumb.lower())
    if not re.fullmatch(r'[0-9a-f]+', serial) or not re.fullmatch(r'[0-9a-f]{40}', thumb):
        return None
    return (issuer.strip().casefold(), int(serial, 16), thumb)


def classify(fields):
    status = number(fields.get('Status'))
    auth = number(fields.get('PreAuthType'))
    identity = cert_identity(*(fields.get(k) for k in CERT_FIELDS))
    metadata = any(present(fields.get(k)) for k in CERT_FIELDS)
    if status is None:
        return 'unknown_status'
    if status:
        return 'failed_with_certificate_signal' if auth in PKINIT or metadata else 'failed_without_certificate_signal'
    if auth in PKINIT:
        return 'success_pkinit_complete' if identity else 'success_pkinit_incomplete'
    if metadata:
        return 'success_certificate_fields_other_preauth'
    if auth == 2:
        return 'success_type2_without_certificate_fields'
    return 'success_unclassified'


@dataclass(frozen=True)
class Record:
    event_id: int
    stamp: str
    fields: tuple
    full_digest: str


def key(host, channel, record_id):
    if not host or not host.strip() or not channel or not channel.strip() or not str(record_id).isdecimal():
        raise ValueError('Missing log-record identity')
    return (host.strip().casefold(), channel.strip().casefold(), int(record_id))


def add_unique(store, rec_key, record):
    if rec_key in store and store[rec_key] != record:
        raise ValueError('Conflicting event in a reused log-record slot; a log reset or divergent export requires review')
    store[rec_key] = record


def parse_capture(blob):
    records = {}
    root = ET.fromstring(blob)
    if root.tag.rsplit('}', 1)[-1] != 'Events':
        raise ValueError('Unexpected export root')
    for ev in root:
        if ev.tag.rsplit('}', 1)[-1] != 'Event':
            raise ValueError('Unexpected export child')
        sy = ev.find('{*}System')
        k = key(sy.findtext('{*}Computer'), sy.findtext('{*}Channel'), sy.findtext('{*}EventRecordID'))
        if k[1] != 'security':
            raise ValueError('Unexpected channel in Security export')
        eid = int(sy.findtext('{*}EventID'))
        stamp = sy.find('{*}TimeCreated').attrib['SystemTime']
        projected = {}
        if eid == 4768:
            for elem in ev.findall('{*}EventData/{*}Data'):
                field = elem.get('Name')
                if field in PUBLIC_FIELDS:
                    if field in projected:
                        raise ValueError('Duplicate 4768 field name')
                    projected[field] = elem.text or ''
        # Compare the whole XML event on log-key collisions; ignore outer element tail whitespace.
        ev.tail = None
        digest = sha256(ET.tostring(ev, encoding='utf-8')).hexdigest()
        add_unique(records, k, Record(eid, stamp, tuple(sorted(projected.items())), digest))
    return records


def public_rows(evidence):
    rows = {}
    for entry in evidence['events']:
        if entry['event_id'] != 4768:
            continue
        k = key(entry['computer'], 'Security', entry['record_id'])
        projection = (entry['recorded_time'], tuple(sorted(entry['fields'].items())))
        add_unique(rows, k, projection)
    return rows


def target_outcome(fields, ctx):
    if fields.get('TargetDomainName', '').casefold() != ctx['dns_root'].casefold():
        return None
    observed = (fields.get('TargetSid'), fields.get('TargetUserName', '').casefold())
    if observed == (ctx['admin_sid'], 'administrator'):
        return 'privileged_certificate_use'
    if observed == (ctx['enroller_sid'], ctx['enroller_name'].casefold()):
        return 'self_certificate_use'
    return None


def audit(public, raw):
    manifest = json.loads((public / 'MANIFEST.json').read_bytes())
    roster = json.loads(checked_bytes(public / 'cases.json', manifest['cases.json'])[0])
    if len(set(roster)) != len(roster) or not roster:
        raise ValueError('Empty roster or repeated case')
    groups = defaultdict(list)
    for case in roster:
        parts = case.split('/')
        if len(parts) != 2 or any(p in ('', '.', '..') for p in parts):
            raise ValueError('Unexpected case path')
        groups[parts[0]].append(case)
    total = Counter()
    result = {}
    all_ids, all_4768 = Counter(), Counter()
    for cohort, cases in sorted(groups.items()):
        counted = Counter(dict.fromkeys((
            'case_paths', 'distinct_source_xml', 'distinct_security_records', 'event_4768',
            'event_4771', 'success_pkinit_complete', 'success_pkinit_incomplete',
            'success_certificate_fields_other_preauth', 'success_type2_without_certificate_fields',
            'success_unclassified', 'unknown_status', 'failed_with_certificate_signal',
            'failed_without_certificate_signal', 'represented_successes', 'unrepresented_successes',
            'published_success_cases', 'published_success_cases_without_match',
            'published_rejected_cases', 'distinct_cases_with_success_match',
            'self_use_matches', 'administrative_use_matches', 'public_4768_matches_source',
            'raw_4768_missing_from_public_projection', 'public_4768_absent_or_different_in_source',
        ), 0))
        by_digest, raw_union, owners, case_rows = {}, {}, {}, {}
        raw_missing, public_extras = set(), set()
        for case in cases:
            name = case + '/evidence.json'
            ev = json.loads(checked_bytes(public / name, manifest[name])[0])
            if (ev['cohort'], ev['trial']) != tuple(case.split('/')):
                raise ValueError('Case metadata disagrees with roster')
            provenance = ev['source_provenance']
            original = json.loads(checked_bytes(raw / case / 'manifest.json', provenance['trial_manifest_sha256'])[0])
            blob, digest = checked_bytes(raw / case / 'events.xml', original['events.xml'],
                                         provenance['selected_source_sha256']['events.xml'])
            if digest not in by_digest:
                by_digest[digest] = parse_capture(blob)
                for k, record in by_digest[digest].items():
                    add_unique(raw_union, k, record)
            raw_window = {k: (rec.stamp, rec.fields) for k, rec in by_digest[digest].items() if rec.event_id == 4768}
            released = public_rows(ev)
            # Per-case comparison prevents a row retained only in another trial's window counting as covered here.
            raw_missing.update(k for k, v in raw_window.items() if released.get(k) != v)
            public_extras.update(k for k, v in released.items() if raw_window.get(k) != v)
            ctx = ev['context']
            rows = ev['ca_rows']
            if len(rows) != 1:
                raise ValueError('Expected one release CA row for each case')
            identity = cert_identity(ctx['ca_name'], rows[0]['Serial Number'], rows[0]['Certificate Hash'])
            if identity is None or identity in owners:
                raise ValueError('Unusable or repeated case CA identity')
            label = ev['reported_outcome']
            if label not in SUCCESS_OUTCOMES | {REJECTION}:
                raise ValueError('Unexpected case outcome')
            owners[identity] = case
            case_rows[case] = (label, ctx, released, raw_window)
            counted['published_success_cases' if label in SUCCESS_OUTCOMES else 'published_rejected_cases'] += 1
        counted.update(case_paths=len(cases), distinct_source_xml=len(by_digest), distinct_security_records=len(raw_union))
        counted['raw_4768_missing_from_public_projection'] = len(raw_missing)
        counted['public_4768_absent_or_different_in_source'] = len(public_extras)
        matched_cases = set()
        event_ids, status_preauth = Counter(), Counter()
        for k, rec in raw_union.items():
            event_ids[str(rec.event_id)] += 1
            if rec.event_id == 4771:
                counted['event_4771'] += 1
            if rec.event_id != 4768:
                continue
            counted['event_4768'] += 1
            counted['public_4768_matches_source'] += k not in raw_missing
            fields = dict(rec.fields)
            status, preauth = (number(fields.get(f)) for f in ('Status', 'PreAuthType'))
            status_key = hex(status) if status is not None else 'missing_or_unreadable'
            preauth_key = str(preauth) if preauth is not None else 'missing_or_unreadable'
            status_preauth[f'{status_key}/{preauth_key}'] += 1
            category = classify(fields)
            counted[category] += 1
            if category not in {'success_pkinit_complete', 'success_pkinit_incomplete', 'success_certificate_fields_other_preauth'}:
                continue
            owner = owners.get(cert_identity(*(fields.get(field) for field in CERT_FIELDS)))
            if owner:
                label, ctx, released, window = case_rows[owner]
                projection = (rec.stamp, rec.fields)
                if (category == 'success_pkinit_complete' and label in SUCCESS_OUTCOMES
                        and target_outcome(fields, ctx) == label and projection == released.get(k) == window.get(k)):
                    counted['represented_successes'] += 1
                    counted['administrative_use_matches' if label == 'privileged_certificate_use' else 'self_use_matches'] += 1
                    matched_cases.add(owner)
                    continue
            counted['unrepresented_successes'] += 1
        counted['distinct_cases_with_success_match'] = len(matched_cases)
        counted['published_success_cases_without_match'] = counted['published_success_cases'] - len(matched_cases)
        result[cohort] = dict(counted, event_ids=dict(event_ids), status_preauth_4768=dict(status_preauth))
        total.update(counted)
        all_ids.update(event_ids)
        all_4768.update(status_preauth)
    totals = dict(total, event_ids=dict(all_ids), status_preauth_4768=dict(all_4768))
    return {'schema': 1, 'cohorts': result, 'total': totals}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('public_root', type=Path)
    parser.add_argument('raw_root', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.public_root, args.raw_root), indent=2, sort_keys=True))
