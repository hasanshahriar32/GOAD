"""Tests for ticket linkage, ties, within-stream labels and partial receipt coverage."""
from dataclasses import replace
import json
import unittest

import example_controls as sample
import lanl_day
from ticket_replay import Fields, extract, score
from fetch_sources import HERE


class PublicFollowUp(unittest.TestCase):
    def setUp(self):
        self.a = Fields("d", "u", "2026-12-01T00:00:00.111Z", "ip", "10")
        self.b = replace(self.a, stamp="2026-12-01T00:00:00.888Z", port="11")

    def test_account_second_ties_and_resolution(self):
        source = {1: self.a, 2: self.b}
        copy = {2: self.b, 1: self.a}
        for mode in ("second", "second_ip"):
            result = score(source, copy, mode)
            self.assertEqual((result["ambiguous"], result["candidate_pairs"], result["retained"]), (2, 4, 2))
        for mode in ("millisecond", "millisecond_ip", "second_ip_port", "millisecond_ip_port"):
            self.assertEqual(score(source, copy, mode)["correct"], 2)

    def test_label_never_used_as_predictor(self):
        result = score({1: self.a, 2: self.b}, {1: self.b, 2: self.a}, "millisecond")
        self.assertEqual((result["wrong"], result["correct"], result["retained"]), (2, 0, 0))

    def test_missing_field_and_missing_counterpart(self):
        source = {1: self.a, 2: replace(self.b, address="-")}
        result = score(source, {2: replace(self.b, address=None)}, "second_ip")
        self.assertEqual(result["missing_query_fields"], 1)
        self.assertEqual(result["missing_copy_fields"], 1)
        self.assertEqual(result["no_match"], 1)
        self.assertEqual(result["candidate_pairs"], 0)

    def test_duplicate_identity_rejected(self):
        row = json.dumps({"@timestamp": self.a.stamp, "event": {"code": "4768"}, "winlog": {"channel": "Security",
                         "event_id": 4768, "computer_name": "dc", "record_id": 1,
                         "event_data": {"Status": "0x0", "PreAuthType": "2"}}}).encode()
        with self.assertRaises(ValueError):
            extract([row, row])
        tickets, _, _, _, quality = extract([row, row], labelled=True)
        self.assertFalse(tickets)
        self.assertEqual(quality["duplicate_rows"], 2)

    def test_collapsing_identical_projections(self):
        row = dict(EventID=4768, DomainName="d", UserName="u", Time=0, LogHost="x", Status="0x0")
        records = [row, row, dict(row, Time=1), dict(row, Time=1, Source="y")]
        result = lanl_day.summarize(json.dumps(r).encode() for r in records)["projection_sensitivity"]
        self.assertEqual(result["repeated_groups_with_one_vector"], 1)
        self.assertEqual(result["distinct_released_vectors"], 3)
        self.assertEqual(result["vectors_in_multiple_vector_groups"], 2)

    def test_time_precision_and_strict_boundary(self):
        stamp = "2026-12-01T00:00:00."
        self.assertEqual(sample.utc_ns(stamp+"123456789Z") - sample.utc_ns(stamp+"1234567Z"), 89)
        r = sample.clock_test([dict(time_ns=-60*sample.SECOND, matches_target=True),
                               dict(time_ns=60*sample.SECOND, matches_target=True)])
        self.assertEqual(r["60"]["matching_account"], dict(definitely_prior=0, possibly_prior=1))

    def test_missing_receipt_is_not_dropped(self):
        rows = json.loads((HERE/"exercise.json").read_bytes())
        r = sample.receipt_control(rows)
        self.assertEqual((r["shared_keys"], r["issues_without_receipt"], r["receipts_without_issue"]), (5, 1, 1))
        self.assertEqual((r["latest_nonfuture"]["queries"], r["latest_nonfuture"]["wrong"]), (6, 1))
        self.assertEqual(r["latest_nonfuture_wrong_lags_ns"], [91237800])
        rows["receipts"].reverse()
        self.assertEqual(sample.receipt_control(rows), r)

    def test_latest_tie_defers(self):
        row = dict(time_ns=0, requester=3, answer=3)
        result = sample.receipt_control(dict(issues=[row], receipts=[row, dict(row, answer=5)]))
        self.assertEqual(result["latest_nonfuture"]["ambiguous"], 1)

    def test_held_out_serial_independent_of_decision(self):
        case = json.loads((sample.CASE/"records.json").read_bytes())
        before = sample.reverse_case(case)
        case["database_row"]["serial"] = "ff"
        after = sample.reverse_case(case)
        self.assertEqual(before["21"]["fingerprint_decisions"], after["21"]["fingerprint_decisions"])
        self.assertNotEqual(before["21"]["serial_check"], after["21"]["serial_check"])

    def test_unreadable_row_stays_outside_candidates(self):
        raw = (b'{"winlog":{"event_id":4768}\n', b'{"winlog":{"event_id":1}}\n')
        with self.assertRaises(json.JSONDecodeError):
            extract(raw)
        tickets, positions, invalid, total, _ = extract(raw, labelled=True)
        self.assertEqual((tickets, positions, invalid, total), ({}, {}, {1}, 2))

    def test_loss_can_turn_a_tie_into_a_wrong_singleton(self):
        source = {1: self.a, 2: self.b}
        reduced = {2: self.b}
        coarse = score(source, reduced, "second")
        exact = score(source, reduced, "millisecond")
        self.assertEqual((coarse["correct"], coarse["wrong_without_counterpart"]), (1, 1))
        self.assertEqual((exact["correct"], exact["no_match"], exact["wrong"]), (1, 1, 0))
