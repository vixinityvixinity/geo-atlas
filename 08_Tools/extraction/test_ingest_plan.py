"""Regression tests for ingest_plan.py on the committed Development and Settlement pilot."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ingest_plan  # noqa: E402

RUN = ROOT / "03_Atlas_Core/enrichment/pilot-development-settlement"
PLAN = ROOT / "03_Atlas_Core/ingestion/pilot-development-settlement"


class PilotPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        out = cls.tmp / "plan"
        out.mkdir()
        shutil.copy(PLAN / "id-reservations.json", out / "id-reservations.json")  # reservations are append-only
        shutil.copy(PLAN / "claims-manifest.json", out / "claims-manifest.json")
        ingest_plan.main(["plan", "--run", str(RUN), "--out-dir", str(out), "--candidate-core", str(cls.tmp / "core")])
        ingest_plan.main(["preview", "--run", str(RUN), "--out", str(cls.tmp / "staged")])
        ingest_plan.main(["backlog", "--out", str(cls.tmp / "BACKLOG.md")])
        cls.plan = json.loads((out / "ingestion-plan.json").read_text(encoding="utf-8"))
        cls.out = out

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_committed_outputs_are_reproducible(self):
        for f in ("ingestion-plan.json", "INGESTION_PLAN.md", "id-reservations.json"):
            self.assertEqual((self.out / f).read_bytes(), (PLAN / f).read_bytes(), f)
        self.assertEqual((self.tmp / "BACKLOG.md").read_bytes(), (ROOT / "03_Atlas_Core/ingestion/BACKLOG.md").read_bytes())

    def test_self_review_admits_nothing_to_production(self):
        self.assertFalse(self.plan["reviewer"]["independent"])
        self.assertEqual(self.plan["modes"]["independent"]["nodes"], [])  # drafted claims have no independent verdict yet
        self.assertEqual(self.plan["modes"]["independent"]["edges"], [])
        self.assertEqual(self.plan["modes"]["independent"]["core_after"], self.plan["core_before"])

    def test_preview_core_validates_and_grows(self):
        before, after = self.plan["core_before"], self.plan["modes"]["preview"]["core_after"]
        self.assertGreater(after["concepts"], before["concepts"])
        self.assertGreater(after["relationships"], before["relationships"])
        sys.path.insert(0, str(ROOT / "03_Atlas_Core"))
        from validate import validate, load
        self.assertEqual(validate(load(self.tmp / "core")), after)

    def test_reserved_ids_are_unique_and_above_core(self):
        res = json.loads((self.out / "id-reservations.json").read_text(encoding="utf-8"))
        core = json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))
        top = max(int(c["id"][1:]) for c in core)
        ids = list(res["concepts"].values())
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(int(i[1:]) > top for i in ids))
        self.assertEqual(res["status"], "reserved_not_allocated")

    def test_every_new_concept_waits_for_a_claim_verdict(self):
        for n in self.plan["nodes"]:
            if n["kind"] == "staged":
                self.assertTrue({"needs_evidence_claim", "claim_unverified"} & set(n["gates"]), n["id"])
        rows = [r for r in self.plan["inventory_rows"] if r["status"] == "new_concept"]
        self.assertEqual(len(rows), sum(1 for n in self.plan["nodes"] if n["kind"] == "staged"))
        self.assertTrue(all(r["evidence_claim_id"] is None for r in rows))

    def test_excluded_records_stay_out(self):
        gone = {x["ref"] for x in self.plan["excluded"] if x["disposition"] in ("consolidated", "index_only", "not_staged")}
        self.assertTrue(gone)
        self.assertFalse(gone & {n["id"] for n in self.plan["nodes"]})
        staged = json.loads((self.tmp / "staged" / "staged.json").read_text(encoding="utf-8"))
        ids = {c["id"] for c in staged["concepts"]}
        self.assertFalse(gone & ids)
        for r in staged["relationships"]:
            self.assertFalse({r["from"], r["to"]} & gone, r["id"])

    def test_preview_parents_exist(self):
        staged = json.loads((self.tmp / "staged" / "staged.json").read_text(encoding="utf-8"))
        core = {c["id"] for c in json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))}
        ids = {c["id"] for c in staged["concepts"]} | core
        for c in staged["concepts"]:
            if c.get("status") == "enrichment_provisional":
                self.assertIn(c["parent"], ids, c["id"])

    def test_claims_manifest_covers_new_concepts_without_source_text(self):
        m = json.loads((PLAN / "claims-manifest.json").read_text(encoding="utf-8"))
        rows = {r["inventory_id"] for r in self.plan["inventory_rows"] if r["status"] == "new_concept"}
        self.assertEqual({c["inventory_id"] for c in m["claims"]}, rows)
        text = json.dumps(m, ensure_ascii=False)
        self.assertNotIn('"quote"', text)
        self.assertNotIn('"transcript"', text)
        core = {c["id"] for c in json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))}
        self.assertTrue(all(c["subject"] in core for c in m["claims"]))


    def test_review_template_covers_every_decision_and_is_incomplete_until_filled(self):
        t = json.loads((PLAN / "review-decisions-template.json").read_text(encoding="utf-8"))
        self.assertEqual(len(t["claims"]), 54)
        self.assertEqual(len(t["edges"]), len(self.plan["edges"]))
        self.assertEqual(len(t["flagged_cases"]), 8)
        self.assertTrue(all(c["claim_sha256"] for c in t["claims"]))
        self.assertEqual(ingest_plan.main(["check-review", "--template", str(PLAN / "review-decisions-template.json"),
                                           "--decisions", str(PLAN / "review-decisions-template.json")]), 1)

if __name__ == "__main__":
    unittest.main()
