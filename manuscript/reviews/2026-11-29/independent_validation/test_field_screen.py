"""Non-participant inputs for the offline screening tool."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import field_screen as fs


def event(slot, **updates):
    row = dict(Computer="private.example", Channel="Security", EventRecordID=str(slot),
               SystemTime="2026-05-01T12:11:10Z", EventID="4768", PreAuthType="0x10",
               Status="0x0", CertIssuerName="Private CA", CertSerialNumber="0x00:ab",
               CertThumbprint="ab"*20)
    return dict(row, **updates)


class ScreenTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def data(self, *rows):
        path = self.root / "private.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fs.COLUMNS)
            w.writeheader()
            w.writerows(rows)
        return fs.read_files([path])

    def test_status_and_reuse(self):
        result = fs.summarize(*self.data(event(1), event(1), event(2, PreAuthType="15"),
                  event(3, Status="-"), event(4, Status="1"), event(5, PreAuthType="2"),
                  event(6, CertIssuerName="-", CertThumbprint="X"), event(7, CertSerialNumber=""),
                  event(8, CertThumbprint="-", PreAuthType="17"), event(9, EventID="4886")))
        self.assertEqual(result["events_4768"], 8)
        self.assertEqual(result["screen_successes"], 5)
        self.assertEqual(result["complete_triple"], 2)
        self.assertEqual(result["uses_after_first_by_thumbprint"], 2)
        for field in ("duplicate_projections", "issuer_serial_only", "thumbprint_only", "neither_direct_key",
                      "other_success_with_cert_fields", "unknown_status_4768", "failed_4768", "repeated_thumbprints"):
            self.assertEqual(result[field], 1)
        for secret in ("private", "2026-05", "ab"*20):
            self.assertNotIn(secret, json.dumps(result).lower())

    def test_xml_multiple_containers_utf16(self):
        rec = ('<Event xmlns="urn:example"><System><Computer>A</Computer><EventRecordID>4</EventRecordID>'
               '<Channel>Security</Channel><TimeCreated SystemTime="T"/><EventID>4887</EventID></System>'
               '<EventData><Data Name="RequestId">7</Data></EventData></Event>')
        for content in (rec+rec, '<?xml version="1.0"?>'+"<Events>"+rec+rec+"</Events>"):
            path = self.root / "ev.xml"
            path.write_text(content, encoding="utf-16")
            out = fs.summarize(*fs.read_files([path]))
            self.assertEqual(out["issuances_with_request_id"], 1)
            self.assertEqual(out["duplicate_projections"], 1)

    def test_different_epochs_and_missing_data(self):
        for args in ([], [event(1, Computer="")], [event(1), event(1, Status="1")], [event(1, Channel="Other")]):
            with self.assertRaises(ValueError):
                self.data(*args)
        with self.assertRaises(ValueError):
            fs.compare(self.data(event(1))[0], self.data(event(1, SystemTime="different"))[0])
        p = self.root / "bad.xml"
        p.write_text('<!DOCTYPE Events><Events/>')
        with self.assertRaises(ValueError):
            fs.read_files([p])

    def test_pairing_and_loss(self):
        original, _ = self.data(event(1), event(2), event(3), event(4, EventID="4887", RequestId="5"))
        copy, _ = self.data(event(1, CertIssuerName="", CertThumbprint="", PreAuthType="-"),
                            event(3, CertSerialNumber="AC"), event(4, EventID="4887"), event(5))
        counts = fs.compare(original, copy)
        self.assertEqual(counts["source_screen_successes"], 3)
        self.assertEqual(counts["in_both"], 2)
        for field in ("absent_in_forwarded", "lost_all_direct_keys_in_matched", "lost_some_identifier_in_matched",
                      "changed_nonempty_identifier", "forwarded_only_screen_successes", "status_or_preauth_changed",
                      "issuances_lost_request_id"):
            self.assertEqual(counts[field], 1)

    def test_native_issuance_serial(self):
        def issue(i, serial):
            return event(i, EventID="4887", SerialNumber=serial, RequestId=str(i))
        raw = self.data(*(issue(i, "0x00:ab") for i in range(4)))
        view = self.data(issue(0, "ab"), issue(1, ""), issue(2, "cd"))
        self.assertEqual(fs.summarize(*raw)["issuances_with_request_and_serial"], 4)
        counts = fs.compare(raw[0], view[0])
        self.assertEqual(counts["issuances_comparable_with_source_serial"], 3)
        for key in ("issuances_lost_serial", "issuances_changed_serial", "issuances_absent_in_forwarded"):
            self.assertEqual(counts[key], 1)

    def test_legacy_header_is_unknown(self):
        raw = self.data(event(1, EventID="4887", SerialNumber="ab"))
        path = self.root/"legacy.csv"
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fs.COLUMNS[:-1])
            writer.writeheader()
            writer.writerow(event(1, EventID="4887"))
        other = fs.read_files([path])
        self.assertEqual(fs.summarize(*other)["issuances_serial_unobserved"], 1)
        counts = fs.compare(raw[0], other[0])
        self.assertEqual(counts["issuances_lost_serial"], 0)
        self.assertEqual(counts["issuances_serial_unobserved_in_pair"], 1)
