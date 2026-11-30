"""Fictional fixtures for the independent case evaluation. No participant or site data."""
import csv
from contextlib import redirect_stdout
import io
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

import adjudicate as a


def read_json(path):
    return json.loads(path.read_bytes())


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.base = Path(sandbox.name)
        self.roster, self.evidence = self.base / "roster", self.base / "evidence"
        self.packet = self.base / "packets"
        rows = [
            ("C1", "s", "b", "included", "", "K1", "available"),
            ("C2", "s", "b", "included", "no follow-up", "K2", "unavailable"),
            ("C3", "s", "b", "included", "no follow-up", "K3", "unavailable"),
            ("C4", "s", "b", "excluded", "uncertain order", "", ""),
        ]
        a.write_sheet(self.roster, a.ROSTER, (dict(zip(a.ROSTER, row)) for row in rows))
        event = dict(kind="authentication", time=[3, 5], success=True,
                     preauth_type=16, issuer="LAB", serial="ab")
        issue = dict(kind="issuance", time=[0, 1], success=True, issuer="LAB")
        first = [dict(event, record_id="K1"), dict(issue, record_id="I1", serial="ab"),
                 dict(issue, record_id="I2", request_id="20")]
        self.stages = [
            ("C1", 1, first),
            ("C1", 2, first + [dict(record_id="B", kind="bridge", issuer="LAB",
                                    time=[0, 1], request_id="20", serial="dd")]),
            ("C2", 1, [dict(event, record_id="K2")]),
            ("C3", 1, [dict(event, record_id="K3"), dict(issue, record_id="I3", serial="ab")]),
        ]
        self.write_stages()
        logging = redirect_stdout(io.StringIO())
        logging.__enter__()
        self.addCleanup(logging.__exit__, None, None, None)

    def write_stages(self):
        self.evidence.write_text("".join(json.dumps(dict(case_id=c, stage=n, records=r)) + "\n"
                                         for c, n, r in self.stages))

    def fill(self, folder, header, values):
        rows = a.csv_read(folder, header)
        for row in rows:
            row.update(values[row["case_id"]], rationale="fictional rationale",
                       source_locator="fixture record")
        with folder.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)

    def test_freeze_blind_score(self):
        args = (self.roster, self.evidence)
        a.prepare(*args, self.packet)
        self.assertEqual({p.name for p in (self.packet / "stage1").iterdir()},
                         {"support.csv", "evidence.jsonl"})
        first_packet = (self.packet / "stage1/evidence.jsonl").read_text()
        self.assertNotIn('"B"', first_packet)
        for line in first_packet.splitlines():
            self.assertEqual(set(json.loads(line)), {"case_id", "stage", "auth_id", "records"})
        predictions = self.base / "predictions"
        a.predict(*args, predictions)
        with self.assertRaises(FileExistsError):
            a.predict(*args, predictions)
        first, second = self.base / "first", self.base / "second"
        sheet1 = self.packet / "stage1/support.csv"
        sheet2 = self.packet / "stage2/support.csv"
        self.fill(sheet1, a.SUPPORT, {
            "C1": dict(verdict="defer"), "C2": dict(verdict="indeterminate"),
            "C3": dict(verdict="unique", supported_issuance="I3")})
        self.fill(sheet2, a.SUPPORT, {"C1": dict(verdict="unique", supported_issuance="I1")})
        a.support(*args, 1, sheet1, first)
        a.support(*args, 2, sheet2, second)
        self.fill(self.packet / "physical.csv", a.PHYSICAL, {
            "C1": dict(verdict="known", physical_issuance="I1"),
            "C2": dict(verdict="unknown"),
            "C3": dict(verdict="known", physical_issuance="OUTSIDE")})
        labels, score = self.base / "labels", self.base / "score"
        with self.assertRaises(ValueError):
            a.labels(*args, self.packet, second, first, labels)
        a.labels(*args, self.packet, first, second, labels)
        a.score(*args, predictions, labels, score)
        result = read_json(score)
        total = next(x for x in result["estimates"] if x["scope"] == "overall" and x["stage"] == 1)
        ref = total["methods"]["reference"]
        self.assertEqual([ref[k] for k in ("stages", "support_assessed", "support_unique",
            "physical_known", "true_candidate_retained", "wrong_physical_definite",
            "correct_supported_definite", "unsupported_definite")], [3, 2, 1, 2, 1, 1, 1, 0])
        strong = total["methods"]["strong_sql"]
        self.assertEqual(strong["correct_physical_definite"], 1)
        self.assertEqual(strong["unsupported_definite"], 1)
        self.assertEqual(total["unsupported_definite_pairs"]["strong_only"], 1)
        self.assertEqual(total["unsupported_definite_pairs"]["neither"], 1)
        self.assertEqual(total["reference_guarded_disagreements"], 0)
        self.assertEqual(len(result["followup_changes"]), 4)
        self.assertEqual(result["followup_changes"][0]["lost_candidates"], ["I2"])
        self.assertEqual(result["followup_changes"][0]["after"], "I1")
        self.roster.write_text(self.roster.read_text().replace("uncertain order", "out of order"))
        with self.assertRaisesRegex(ValueError, "different roster"):
            a.score(*args, predictions, labels, self.base / "stale")

    def test_uncertain_order(self):
        self.stages[0][2][1]["time"] = [0, 4]
        self.write_stages()
        with self.assertRaisesRegex(ValueError, "Unestablished"):
            a.prepare(self.roster, self.evidence, self.packet)
        self.assertFalse(self.packet.exists())

    def test_answer_key_field_rejected(self):
        self.stages[0][2][1]["truth"] = "I1"
        self.write_stages()
        with self.assertRaisesRegex(ValueError, "evidence-only schema"):
            a.prepare(self.roster, self.evidence, self.packet)

    def test_local_elimination(self):
        self.assertEqual(a.local_decision([], ["I2"]), ("singleton_by_exclusion", "I2", ["I2"]))
        self.assertEqual(a.local_decision(["I1"], ["I1", "I2"]), ("strong_match", "I1", ["I1"]))
        self.assertEqual(a.local_decision([], ["I2"], conflict=True), ("conflicting_evidence", None, ["I2"]))
        self.assertIsNone(a.local_decision([], ["I1", "I2"])[1])
        self.assertIsNone(a.local_decision([], [])[1])

    def test_first_freeze_is_independent_of_followup(self):
        self.stages.pop(1)
        self.write_stages()
        self.roster.write_text(self.roster.read_text().replace("K1,available", "K1,"))
        a.prepare(self.roster, self.evidence, self.packet, first_only=True)
        self.assertEqual([p.name for p in self.packet.iterdir()], ["stage1"])
        sheet = self.packet / "stage1/support.csv"
        self.fill(sheet, a.SUPPORT, {c: dict(verdict="defer") for c in ("C1", "C2", "C3")})
        frozen = self.base / "first"
        a.support(self.roster, self.evidence, 1, sheet, frozen)
        self.stages.append(("C1", 2, [dict(record_id="invalid", kind="unknown")]))
        self.write_stages()
        self.roster.write_text(self.roster.read_text().replace("K1,\n", "K1,available\n"))
        later = self.base / "later"
        a.support(self.roster, self.evidence, 1, sheet, later)
        self.assertEqual(frozen.read_bytes(), later.read_bytes())
        with self.assertRaises(ValueError):
            a.load_inputs(self.roster, self.evidence)
        self.stages[0][2][1]["serial"] = "cd"
        self.write_stages()
        changed = self.base / "changed"
        a.support(self.roster, self.evidence, 1, sheet, changed)
        self.assertNotEqual(frozen.read_bytes(), changed.read_bytes())

    def test_duplicate_target_within_site(self):
        self.roster.write_text(self.roster.read_text().replace("K2,", "K1,"))
        with self.assertRaisesRegex(ValueError, "Repeated authentication"):
            a.load_inputs(self.roster, self.evidence)
        self.roster.write_text(self.roster.read_text().replace("C2,s,", "C2,t,"))
        self.stages[2][2][0]["record_id"] = "K1"
        self.write_stages()
        cases, _ = a.load_inputs(self.roster, self.evidence)
        self.assertEqual(len(cases), 4)

    def test_all_excluded_site_and_empty_followup(self):
        self.roster.write_text(",".join(a.ROSTER) + "\nC1,s,b,excluded,order,,\n")
        self.evidence.write_text("")
        args = self.roster, self.evidence
        a.prepare(*args, self.packet)
        first, second = self.base / "first", self.base / "second"
        pred, gold, scores = self.base / "pred", self.base / "gold", self.base / "score"
        a.predict(*args, pred)
        for stage, output in ((1, first), (2, second)):
            a.support(*args, stage, self.packet / f"stage{stage}/support.csv", output)
        a.labels(*args, self.packet, first, second, gold)
        a.score(*args, pred, gold, scores)
        result = read_json(scores)
        self.assertEqual(result["screening"][0]["cases"], 1)
        self.assertEqual({(x["scope"], x["stage"]) for x in result["estimates"]},
                         {(s, n) for s in ("overall", "site", "block") for n in (1, 2)})
        for item in result["estimates"]:
            self.assertEqual((item["screened"], item["included"], item["observed"]), (1, 0, 0))
            self.assertIsNone(item["unsupported_definite_difference"])
            self.assertEqual(item["methods"]["local_exclusion"]["physical_known"], 0)

    def test_receipt_verification(self):
        artifact = self.base / "artifact"
        artifact.write_text("original")
        receipt = a.digest(artifact.read_bytes())
        cmd = [sys.executable, str(a.HERE / "adjudicate.py"), "check-receipt", str(artifact), receipt]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        artifact.write_text("changed")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_empty_roster(self):
        with self.assertRaisesRegex(ValueError, "empty roster"):
            a.load_inputs(a.HERE / "roster.csv", a.HERE / "evidence.jsonl")


if __name__ == "__main__":
    unittest.main()
