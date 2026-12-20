"""Checks of the two evidence paths, the source parser and the limits of assignment."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import extract
import replay
import windows

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE/"equality.json").read_bytes())
ORIGINAL = HERE.parent/"public_sources/native_equality.json"
GROUP = DATA["cohorts"]["transfer_workload_01"]


class ReceiptTests(unittest.TestCase):
    def test_inconsistent_or_failed_receipts(self):
        msg = 'RequestId: 81\r\nRequestId: "81"\r\nCertificate retrieved(Issued)\r\nSUBMIT_EXIT:0'
        self.assertEqual(extract.request_number(dict(returncode=0, stdout=msg)), "81")
        for code, text in [(1, msg), (0, msg.replace('"81"', '"80"')), (0, msg.split("\n", 1)[1]),
                           (0, msg.replace("EXIT:0", "EXIT:1")), (0, msg.replace("Issued", "Pending"))]:
            with self.assertRaises(ValueError):
                extract.request_number(dict(returncode=code, stdout=text))

    def test_bad_digest(self):
        with self.assertRaises(ValueError):
            extract.checked(HERE/"equality.json", "0"*64)

    def test_normalization(self):
        self.assertEqual(extract.hexvalue("00:00:02:ac", True), "2ac")
        self.assertEqual(extract.hexvalue("00"*19+"FF"), "00"*19+"ff")
        for raw in ("", "not-hex", "3a"):
            with self.assertRaises(ValueError):
                extract.hexvalue(raw)

    def test_conflicting_duplicates(self):
        xml = b"""<Events><Event><System><Computer>c</Computer><EventRecordID>1</EventRecordID>
        <Channel>Security</Channel><EventID>4887</EventID><Version>1</Version></System>
        <EventData><Data Name="RequestId">1</Data></EventData></Event></Events>"""
        self.assertEqual(len(extract.collect(lambda _: xml, ["a", "b"])), 1)
        with self.assertRaises(ValueError):
            extract.collect({"a":xml, "b":xml.replace(b">1</Data>", b">2</Data>")}.__getitem__, ["a","b"])

    def test_duplicate_receipt_and_duplicate_fingerprint(self):
        for field in ("request", "fingerprint"):
            rows = deepcopy(GROUP["receipts"])
            rows[0][field] = rows[1][field]
            with self.assertRaises(ValueError):
                replay.receipt_labels(rows, GROUP["uses"])

    def test_missing_leaf_never_drops_ticket(self):
        with self.assertRaises(ValueError):
            replay.receipt_labels(GROUP["receipts"][1:], GROUP["uses"])

    def test_label_only_uses_client_and_ticket_fingerprint(self):
        reduced = [{"request": r["request"], "fingerprint": r["fingerprint"]} for r in GROUP["receipts"]]
        minimal = [{"fingerprint": u["fingerprint"]} for u in GROUP["uses"]]
        self.assertEqual(replay.receipt_labels(reduced[::-1], minimal),
                         replay.receipt_labels(GROUP["receipts"], GROUP["uses"]))

    def test_predictions_unchanged_by_label_corruption(self):
        altered = deepcopy(GROUP["uses"])
        altered[0]["fingerprint"], altered[1]["fingerprint"] = altered[1]["fingerprint"], altered[0]["fingerprint"]
        self.assertNotEqual(replay.receipt_labels(GROUP["receipts"], altered),
                            replay.receipt_labels(GROUP["receipts"], GROUP["uses"]))
        self.assertEqual(replay.observed(GROUP["issues"], altered), replay.observed(GROUP["issues"], GROUP["uses"]))

    def test_missing_issuance(self):
        g = deepcopy(GROUP)
        g["issues"].pop()
        with self.assertRaises(ValueError):
            replay.check_roster(g)

    def test_prior_labels_are_only_comparison(self):
        _, truth = replay.primary(DATA["cohorts"])
        older = json.loads(ORIGINAL.read_bytes())["cohorts"]
        older["transfer_workload_01"]["labels"][0] = "changed"
        self.assertEqual(replay.compare(truth, older), {"compared":66, "disagree":1, "agree":65})

    def test_full_transfer_pool_invariant_to_issuance_order(self):
        a, u = replay.observed(GROUP["issues"], GROUP["uses"])
        self.assertEqual(len(a), 24)
        self.assertEqual(replay.predict(a+u), replay.predict(u[::-1]+a[::-1]))

    def test_hidden_reuse_changes_only_the_last_answer(self):
        x = replay.repeated(GROUP)
        self.assertEqual(x["counts"], dict(visible_inputs=24, unique_assignments=24, repeat_histories=72, same_inputs=72))
        for name in ("reference","guarded_sql","strong_sql"):
            self.assertEqual(x["scores"]["repeat"][name], dict(correct=216, wrong=0, deferred=72))
        self.assertEqual(x["scores"]["repeat"]["assumed_joint"], dict(correct=216, wrong=72, deferred=0))
        self.assertEqual(x["scores"]["repeat"]["reviewed_joint"]["deferred"], 288)
        self.assertEqual(x["scores"]["clean"]["assumed_joint"]["correct"], 96)

    def test_pilot_coverage_and_retention(self):
        x = replay.collection(DATA["pilot"])
        self.assertEqual(x["distinct_certificates"], 1)
        self.assertEqual(sum(a["seen_in_verification"] for a in x["by_arm"].values()), 48)
        self.assertEqual(sum(a["seen_in_polls"] for a in x["by_arm"].values()), 21)
        for m in x["conditions"]["native_seed"].values():
            self.assertEqual(m["correct"], 48)
        for m in x["conditions"]["export_without_issuance"].values():
            self.assertEqual(m["deferred"], 48)

    def test_pilot_false_inventory(self):
        g = deepcopy(DATA["pilot"])
        g["inventory"] = g["inventory"] + g["inventory"][:1]
        with self.assertRaises(ValueError):
            replay.collection(g)

    def test_same_request_control(self):
        x = replay.file_swaps(DATA["cohorts"])
        self.assertEqual(x["version_0"], dict(pairs=18, changed_2_labels=18, detected_by_serial=0))
        self.assertEqual(x["version_1"], dict(pairs=78, changed_1_labels=6, changed_2_labels=72, detected_by_serial=78))

    def test_original_window_contrasts(self):
        _, truth = replay.primary(DATA["cohorts"])
        x = replay.window_scores(json.loads((HERE/"windows.json").read_bytes()), truth)
        self.assertEqual(x["counts"], dict(issuances=72, windows=54, windows_without_success=6,
                         uses=66, no_export_windows=18, uses_without_export=18))
        for overlap in x["overlap"].values():
            self.assertEqual(overlap, dict(event_only=18, export_only=24, both=24, neither=0))
        for variant, correct in {"native_only":42,"export_only":48,"both_available":66,"neither":0}.items():
            for result in x["conditions"][variant].values():
                self.assertEqual(result, dict(correct=correct, wrong=0, deferred=66-correct))

    def test_dropped_window_is_not_silently_excluded(self):
        _, truth = replay.primary(DATA["cohorts"])
        source = json.loads((HERE/"windows.json").read_bytes())
        source["transfer_workload_01"].pop()
        with self.assertRaises(ValueError):
            replay.window_scores(source, truth)

    def test_window_overlap_is_rejected(self):
        event = {("host", 1): (4887, "1", {"RequestId":"10", "SerialNumber":"01"})}
        with self.assertRaises(ValueError):
            windows.summarize({"a": (event, []), "b": (event, [])})

    def test_window_never_exports_a_fingerprint(self):
        records = (HERE/"windows.json").read_text()
        self.assertNotIn("fingerprint", records)
        self.assertNotIn("receipt", records)
        self.assertNotIn("labels", records)

    def test_frozen_totals(self):
        self.assertEqual(replay.run(DATA, ORIGINAL), json.loads((HERE/"results.json").read_bytes()))


if __name__ == "__main__":
    unittest.main()
