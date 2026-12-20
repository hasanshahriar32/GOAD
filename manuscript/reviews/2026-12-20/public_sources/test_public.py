"""Small offline checks. No external files, network or site information required."""
from dataclasses import replace
import json
import unittest

import audit_public
import lanl_day
import native_replay
import sl300_screen


class PublicTests(unittest.TestCase):
    def test_unobservable_versus_zero(self):
        event = dict(EventID=4768, Status="0x0", DomainName="d", UserName="u", Time=1)
        example = [event, dict(event, Source="a"), dict(event, Source="b"),
                   dict(event, DomainName="different"), dict(event, Status="1"), dict(event, EventID=4887)]
        result = lanl_day.summarize(json.dumps(row).encode() for row in example)
        self.assertNotIn("PreAuthType", result["fields_4768"])
        self.assertEqual(result["counts"]["records_in_multiple_record_groups"], 3)
        self.assertEqual(result["counts"]["multiple_source_groups"], 1)
        self.assertEqual(result["counts"]["4887"], 1)

    def test_log_scope_and_failure(self):
        def ticket(i, status="0", kind="2", channel="Security"):
            data = dict(Status=status, PreAuthType=kind, TargetUserName="u", TargetDomainName="d",
                        CertSerialNumber="aa" if kind == "0x10" else "-")
            return json.dumps({"@timestamp": f"2025-01-01T00:00:01.{i}Z",
                       "winlog": dict(event_id=4768, channel=channel, computer_name="dc",
                                      record_id=i, event_data=data)})
        out = sl300_screen.summarize([ticket(1), ticket(2, kind="0x10"), ticket(3, "2", "15"),
                                      ticket(4, channel="System"), ticket(5, "-")])["counts"]
        self.assertEqual(out["events_4768"], 4)
        self.assertEqual(out["successful_type15_16_17"], 1)
        self.assertEqual(out["success_with_certificate_value"], 1)
        self.assertEqual(out["records_in_multiple_record_groups"], 2)
        self.assertEqual(out["unknown_status"], 1)

    def test_bad_aggregate_rejected(self):
        result = audit_public.read("sl300_result.json")
        result["by_period"]["benign_days"]["counts"]["lines"] += 1
        with self.assertRaises(ValueError):
            audit_public.check_sl300(result)

    def test_native_serial_changes_decision_without_export(self):
        group = audit_public.read("native_equality.json")["cohorts"]["transfer_workload_01"]
        batch = group["issues"][0]["batch"]
        for retain, expected in ((True, 4), (False, 0)):
            issues, _, uses, key = native_replay.observations(group, batch, retain)
            for _, score in native_replay.score(issues+uses, key):
                self.assertEqual(score["correct"], expected)
                self.assertEqual(score["wrong"], 0)

    def test_conflicting_serial(self):
        group = audit_public.read("native_equality.json")["cohorts"]["transfer_workload_01"]
        batch = group["issues"][0]["batch"]
        issues, rows, uses, key = native_replay.observations(group, batch, True)
        rows[0] = replace(rows[0], serial=rows[1].serial)
        scores = dict(native_replay.score(issues+rows+uses, key))
        self.assertGreater(scores["reference"]["conflict"], 0)
        self.assertEqual(scores["reference"]["wrong"], 0)
