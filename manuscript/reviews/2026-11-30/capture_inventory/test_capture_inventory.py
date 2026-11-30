"""Synthetic regression cases; no original logs or case data needed."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from audit_capture_inventory import audit, cert_identity, classify, parse_capture


THUMB = '01' * 20
CERT = dict(Status='0x0', PreAuthType='16', CertIssuerName='Test CA',
            CertSerialNumber='0001', CertThumbprint=THUMB,
            TargetUserName='subject', TargetSid='self', TargetDomainName='test.invalid')


def item(record_id, fields=None, host='host-a', stamp='time-a', eid=4768):
    event = ET.Element('Event')
    sy = ET.SubElement(event, 'System')
    for name, value in [('Computer', host), ('Channel', 'Security'), ('EventID', str(eid)),
                        ('EventRecordID', str(record_id))]:
        ET.SubElement(sy, name).text = value
    ET.SubElement(sy, 'TimeCreated', SystemTime=stamp)
    data = ET.SubElement(event, 'EventData')
    for name, value in (fields or {}).items():
        ET.SubElement(data, 'Data', Name=name).text = value
    return event


def xml(events):
    root = ET.Element('Events')
    root.extend(events)
    return ET.tostring(root)


def public_row(i, fields):
    return dict(event_id=4768, record_id=str(i), computer='host-a', recorded_time='time-a', fields=fields)


def write_json(path, obj):
    path.write_text(json.dumps(obj))
    return hashlib.sha256(path.read_bytes()).hexdigest()


class InventoryTest(unittest.TestCase):
    def test_log_record_scope_and_duplicate_rows(self):
        rows = [item(1), item(1), item(1, host='host-b')]
        self.assertEqual(len(parse_capture(xml(rows))), 2)

    def test_disagreeing_slots_raise(self):
        for other in (item(1, stamp='time-b'), item(1, {'OtherField': 'different'}), item(1, eid=4771)):
            with self.subTest(other=other), self.assertRaisesRegex(ValueError, 'Conflicting'):
                parse_capture(xml([item(1), other]))

    def test_classification_separates_failures_and_ambiguous_signals(self):
        fixtures = [
            (CERT, 'success_pkinit_complete'),
            ({**CERT, 'PreAuthType': '0x10'}, 'success_pkinit_complete'),
            ({**CERT, 'CertThumbprint': '-'}, 'success_pkinit_incomplete'),
            ({**CERT, 'PreAuthType': '2'}, 'success_certificate_fields_other_preauth'),
            ({'Status': '0x0', 'PreAuthType': '2'}, 'success_type2_without_certificate_fields'),
            ({'Status': '0x42'}, 'failed_without_certificate_signal'),
            ({**CERT, 'Status': '0x42'}, 'failed_with_certificate_signal'),
            ({'PreAuthType': '16'}, 'unknown_status'),
            ({'Status': '0'}, 'success_unclassified'),
        ]
        for fields, expected in fixtures:
            with self.subTest(expected=expected):
                self.assertEqual(classify(fields), expected)

    def test_normalization_preserves_fingerprint_and_missing_values(self):
        self.assertEqual(cert_identity(' Test CA ', '0x0001', '01:' * 19 + '01'), ('test ca', 1, THUMB))
        for serial, thumb in (('', THUMB), ('1', '01'), ('-', THUMB), ('ZZ', THUMB)):
            self.assertIsNone(cert_identity('Test CA', serial, thumb))

    def fixture(self, mode='valid'):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        public, raw = (Path(directory.name) / name for name in ('public', 'raw'))
        public.mkdir()
        cases = ['study/t1', 'study/t2']
        manifest = {'cases.json': write_json(public / 'cases.json', cases)}
        other = {**CERT, 'CertSerialNumber': 'ff'}
        bg = {'Status': '0', 'PreAuthType': '2'}
        events = [item(1, CERT), item(2, bg), item(3, {'Status': '0x42'}),
                  item(4, other), item(5, eid=4771)]
        for i, case in enumerate(cases):
            p, r = public / case, raw / case
            p.mkdir(parents=True)
            r.mkdir(parents=True)
            case_events = list(events)
            if i and mode == 'overlap':
                case_events.append(item(6, eid=4624))
            blob = xml(case_events)
            digest = hashlib.sha256(blob).hexdigest()
            (r / 'events.xml').write_bytes(blob)
            raw_manifest = write_json(r / 'manifest.json', {'events.xml': digest})
            rows = [public_row(1, CERT), public_row(2, bg), public_row(3, {'Status': '0x42'}),
                    public_row(4, other)]
            if not i and mode == 'wrong_release':
                rows[0] = public_row(1, {**CERT, 'Status': '0x42'})
            ctx = dict(ca_name='Test CA', dns_root='test.invalid', admin_sid='administrator',
                       enroller_sid=('different' if mode == 'wrong_target' else 'self'), enroller_name='subject')
            evidence = dict(cohort='study', trial=case.split('/')[1], context=ctx,
                            ca_rows=[{'Serial Number': str(i + 1), 'Certificate Hash': THUMB}],
                            events=rows, reported_outcome=('certificate_authentication_rejected'
                                                          if i else 'self_certificate_use'),
                            source_provenance=dict(trial_manifest_sha256=raw_manifest,
                                                   selected_source_sha256={'events.xml': digest}))
            manifest[case + '/evidence.json'] = write_json(p / 'evidence.json', evidence)
        write_json(public / 'MANIFEST.json', manifest)
        return public, raw

    def test_batch_copies_and_unmatched_certificate(self):
        for mode, docs, records in [('valid', 1, 5), ('overlap', 2, 6)]:
            with self.subTest(mode=mode):
                summary = audit(*self.fixture(mode))['total']
                self.assertEqual((summary['case_paths'], summary['distinct_source_xml'],
                                  summary['distinct_security_records']), (2, docs, records))
                self.assertEqual((summary['event_4768'], summary['event_4771']), (4, 1))
                self.assertEqual((summary['represented_successes'], summary['unrepresented_successes']), (1, 1))
                self.assertEqual(summary['failed_without_certificate_signal'], 1)

    def test_matching_fields_in_another_window_cannot_hide_a_release_mismatch(self):
        summary = audit(*self.fixture('wrong_release'))['total']
        self.assertEqual(summary['public_4768_absent_or_different_in_source'], 1)
        self.assertEqual(summary['raw_4768_missing_from_public_projection'], 1)
        self.assertEqual(summary['published_success_cases_without_match'], 1)
        self.assertEqual(summary['unrepresented_successes'], 2)

    def test_owner_match_requires_target_confirmation(self):
        summary = audit(*self.fixture('wrong_target'))['total']
        self.assertEqual(summary['represented_successes'], 0)
        self.assertEqual(summary['unrepresented_successes'], 2)

    def test_detects_altered_source(self):
        public, raw = self.fixture()
        (raw / 'study/t2/events.xml').write_bytes(b'<Events/>')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            audit(public, raw)


if __name__ == '__main__':
    unittest.main()
