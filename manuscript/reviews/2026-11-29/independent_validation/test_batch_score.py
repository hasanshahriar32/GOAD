"""Fictional exercise. No independent cases, credentials or Windows exports."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import adjudicate as a
import batch_score as b


class BatchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.roster = self.base / "roster"
        self.evidence = self.base / "observations"
        self.args = self.roster, self.evidence
        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        self.members = ["C1", "C2", "C3", "C4"]
        a.write_sheet(self.roster, a.ROSTER, [dict(case_id=c, site="A", block="B", disposition="included",
                         auth_id="K"+c, followup="available") for c in self.members])
        self.issued = [dict(record_id="I"+c, kind="issuance", time=[0, 1], issuer="CA", success=True,
                            request_id=c, serial=c if c != "C4" else "") for c in self.members]
        records = []
        for c in self.members:
            auth = dict(record_id="K"+c, kind="authentication", time=[4, 5], issuer="CA",
                        serial=c, success=True, preauth_type=16)
            bridge = dict(record_id="bridge", kind="bridge", time=[1, 2], issuer="CA",
                          request_id="C4", serial="C4")
            for step in (1, 2):
                records.append(dict(case_id=c, stage=step, records=self.issued+[auth]+([bridge] if step == 2 else [])))
        self.evidence.write_text("".join(json.dumps(r)+"\n" for r in records))

    def forms(self, stage, distinct="yes"):
        group = dict(site="A", block="B", batch="D", stage=str(stage))
        review = dict(group, inventory_coverage="yes", coverage_basis="fixture",
                      distinct_certificate_uses=distinct, distinctness_basis="fixture",
                      association_integrity="yes", integrity_basis="fixture")
        return [dict(group, disposition="assess", reason="", case_ids="|".join(self.members)),
                dict(group, batch="E", disposition="excluded", reason="wrong size")], [review]

    def freeze(self, stage, distinct="yes"):
        folder = self.base / str(stage)
        folder.mkdir()
        screening, review = self.forms(stage, distinct)
        a.write_sheet(folder / "groups", b.ROSTER, screening)
        a.write_sheet(folder / "review", b.REVIEW, review)
        path = folder / "frozen"
        b.freeze(*self.args, stage, folder / "groups", folder / "review", path)
        return path

    def test_blind_followup_and_physical_error(self):
        first = self.freeze(1, "unknown")
        second = self.freeze(2)
        labels, out = self.base / "labels", self.base / "results"
        # Exercise the real per-use support and physical-key freeze, including a parent outside the observed pool.
        packet = self.base / "packet"
        a.prepare(*self.args, packet)
        locked = []
        for stage in (1, 2):
            sheet = self.base / f"support{stage}.csv"
            a.write_sheet(sheet, a.SUPPORT, [dict(case_id=c, stage=stage, verdict="indeterminate",
                          rationale="fictional", source_locator="fixture") for c in self.members])
            locked.append(self.base / f"locked{stage}")
            a.support(*self.args, stage, sheet, locked[-1])
        (packet / "physical.csv").unlink()
        a.write_sheet(packet / "physical.csv", a.PHYSICAL, [
            dict(case_id=c, verdict="known" if c != "C1" else "unknown", rationale="fictional",
                 source_locator="fixture", physical_issuance={"C1":"", "C4":"outside"}.get(c, "I"+c))
            for c in self.members])
        a.labels(*self.args, packet, *locked, labels)
        b.score(*self.args, first, second, labels, out)
        data = json.loads(out.read_bytes())
        early, late = [r for r in data["estimates"] if r["site"] is None]
        self.assertEqual(early["screened"], 2)
        self.assertEqual(early["reasons"], dict(premise_unknown=1, excluded=1))
        self.assertEqual(early["methods"]["reviewed_joint"]["deferred"], 4)
        self.assertEqual(early["methods"]["assumed_joint"]["wrong"], 1)
        self.assertEqual(early["methods"]["direct_match"]["deferred"], 1)
        self.assertEqual(early["methods"]["local_exclusion"]["deferred"], 0)
        self.assertEqual(late["methods"]["reviewed_joint"]["unknown_definite"], 1)
        self.assertEqual(late["methods"]["reviewed_joint"]["correct"], 2)
        self.assertEqual(late["methods"]["reviewed_joint"]["wrong"], 1)
        self.assertEqual(len(data["followup_changes"]), 4*len(b.RULES))
        tampered = json.loads(first.read_bytes())
        tampered["rows"][0]["assignments"] += 1
        first.write_bytes(a.encode(tampered))
        with self.assertRaisesRegex(ValueError, "freeze disagrees"):
            b.score(*self.args, first, second, labels, self.base / "other")

    def test_reuse_conflicts_and_unknown(self):
        good = [dict(reference=("resolved", k, [k])) for k in self.members]
        yes = ["yes"]*3
        self.assertEqual(b.assign(good, self.members, yes)[:2], ("eligible", 1))
        self.assertEqual(b.assign(good, self.members, ["no"]*3)[0], "premise_no")
        good[0] = good[1]
        self.assertEqual(b.assign(good, self.members, yes)[0], "infeasible")
        good[0] = dict(reference=("conflicting_evidence", None, self.members))
        self.assertEqual(b.assign(good, self.members, yes)[0], "conflict")
        ambiguous = [dict(reference=("ambiguous", None, self.members))]*4
        reason, n, rows = b.assign(ambiguous, self.members, yes)
        self.assertEqual((reason, n), ("eligible", 24))
        self.assertTrue(all(r["reviewed_joint"][1] is None for r in rows))

    def test_cross_case_and_inventory_checks(self):
        cases, stages = a.load_inputs(*self.args)
        screen, review = self.forms(1)
        key = ("A", "B", "D")
        with self.assertRaises(ValueError):
            b.build(cases, stages, 1, {}, {})
        with self.assertRaisesRegex(ValueError, "repeated"):
            b.build(cases, stages, 1, {key:dict(screen[0], case_ids="C1|C1|C3|C4")}, {key:review[0]})
        with self.assertRaisesRegex(ValueError, "judgments"):
            b.build(cases, stages, 1, {key:screen[0]}, {key:dict(review[0], coverage_basis="")})
        stages["C2", 1]["KC2"]["serial"] = "00:C1"
        with self.assertRaisesRegex(ValueError, "repeated certificate"):
            b.build(cases, stages, 1, {key:screen[0]}, {key:review[0]})
        stages["C2", 1]["KC2"]["serial"] = "C2"
        stages["C2", 1].pop("IC2")
        with self.assertRaisesRegex(ValueError, "share"):
            b.build(cases, stages, 1, {key:screen[0]}, {key:review[0]})
