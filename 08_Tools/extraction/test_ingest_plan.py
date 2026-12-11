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
CORE = HERE / "fixtures/core-before-night01"  # the committed plan predates later ingestion
PIN = ["--core", str(CORE), "--website-data", str(CORE)]


class PilotPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        out = cls.tmp / "plan"
        out.mkdir()
        shutil.copy(PLAN / "id-reservations.json", out / "id-reservations.json")  # reservations are append-only
        shutil.copy(PLAN / "claims-manifest.json", out / "claims-manifest.json")
        shutil.copy(PLAN / "secondary-review.json", out / "secondary-review.json")
        ingest_plan.main(["plan", "--run", str(RUN), "--out-dir", str(out), "--candidate-core", str(cls.tmp / "core"),
                          "--candidate-core-secondary", str(cls.tmp / "core-secondary")] + PIN)
        ingest_plan.main(["preview", "--run", str(RUN), "--out", str(cls.tmp / "staged")] + PIN)
        ingest_plan.main(["backlog", "--out", str(cls.tmp / "BACKLOG.md"), "--core", str(CORE)])
        cls.plan = json.loads((out / "ingestion-plan.json").read_text(encoding="utf-8"))
        cls.out = out

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_committed_outputs_are_reproducible(self):
        for f in ("ingestion-plan.json", "INGESTION_PLAN.md", "id-reservations.json", "id-mapping-secondary.json", "candidate-delta-secondary.json",
                  "verdicts-secondary.json", "quarantine-secondary.json"):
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
        core = json.loads((CORE / "concepts.json").read_text(encoding="utf-8"))
        top = max(int(c["id"][1:]) for c in core)
        ids = list(res["concepts"].values())
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(int(i[1:]) > top for i in ids))
        self.assertEqual(res["status"], "reserved_not_allocated")
        live = json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))
        self.assertFalse(set(ids) & {c["id"] for c in live} - {c["id"] for c in json.loads((CORE / "concepts.json").read_text(encoding="utf-8"))})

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
        core = {c["id"] for c in json.loads((CORE / "concepts.json").read_text(encoding="utf-8"))}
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
        core = {c["id"] for c in json.loads((CORE / "concepts.json").read_text(encoding="utf-8"))}
        self.assertTrue(all(c["subject"] in core for c in m["claims"]))


    def test_review_template_covers_every_decision_and_is_incomplete_until_filled(self):
        t = json.loads((PLAN / "review-decisions-template.json").read_text(encoding="utf-8"))
        self.assertEqual(len(t["claims"]), 54)
        self.assertEqual(len(t["edges"]), len(self.plan["edges"]))
        self.assertEqual(len(t["flagged_cases"]), 8)
        self.assertTrue(all(c["claim_sha256"] for c in t["claims"]))
        self.assertEqual(ingest_plan.main(["check-review", "--template", str(PLAN / "review-decisions-template.json"),
                                           "--decisions", str(PLAN / "review-decisions-template.json")]), 1)

    # ---- Claude secondary review (not independent): admitted set, candidate, quarantine, mapping
    def test_secondary_candidate_validates_and_is_a_subset_of_preview(self):
        sec, pre = self.plan["modes"]["secondary"], self.plan["modes"]["preview"]
        self.assertTrue(set(sec["nodes"]) < set(pre["nodes"]))
        self.assertTrue(set(sec["edges"]) <= set(pre["edges"]))
        sys.path.insert(0, str(ROOT / "03_Atlas_Core"))
        from validate import validate, load
        self.assertEqual(validate(load(self.tmp / "core-secondary")), sec["core_after"])
        self.assertEqual(self.plan["modes"]["independent"]["nodes"], [])  # a secondary review never opens production

    def test_secondary_quarantine_is_complete_and_disjoint(self):
        q = json.loads((self.out / "quarantine-secondary.json").read_text(encoding="utf-8"))["records"]
        qids = {r["id"] for r in q}
        adm = set(self.plan["modes"]["secondary"]["nodes"]) | set(self.plan["modes"]["secondary"]["edges"])
        self.assertFalse(qids & adm)
        self.assertTrue(all(r["reasons"] for r in q))
        sec = json.loads((self.out / "secondary-review.json").read_text(encoding="utf-8"))
        for c in sec["claims"]:  # nothing uncertain, mismatched or rejected is admitted
            if c.get("uncertain") or c["quote_matches_scan"] is not True or c["verdict"] not in ("approved", "corrected"):
                ref = next(m["provisional_ref"] for m in json.loads((self.out / "claims-manifest.json").read_text(encoding="utf-8"))["claims"] if m["claim_id"] == c["claim_id"])
                self.assertNotIn(ref, adm, c["claim_id"])
        for key in ("nodes", "flagged_cases"):
            for x in sec[key]:
                if x.get("uncertain"):
                    self.assertNotIn(x["ref"], adm)

    def test_secondary_id_mapping_is_reversible_and_verdicts_match_admitted_claims(self):
        m = json.loads((self.out / "id-mapping-secondary.json").read_text(encoding="utf-8"))
        res = json.loads((self.out / "id-reservations.json").read_text(encoding="utf-8"))
        self.assertEqual({x["provisional"]: x["permanent"] for x in m["concepts"]}, {k: res["concepts"][k] for k in self.plan["modes"]["secondary"]["nodes"]})
        self.assertEqual(len({x["permanent"] for x in m["concepts"]}), len(m["concepts"]))
        self.assertEqual(m["status"], "reserved_not_allocated")
        v = json.loads((self.out / "verdicts-secondary.json").read_text(encoding="utf-8"))["verdicts"]
        mani = json.loads((self.out / "claims-manifest.json").read_text(encoding="utf-8"))["claims"]
        adm = set(self.plan["modes"]["secondary"]["nodes"])
        self.assertEqual({x["claim_id"] for x in v}, {c["claim_id"] for c in mani if c["provisional_ref"] in adm})
        for x in v:
            self.assertFalse("independent" in x["reviewer"] and "not independent" not in x["reviewer"])
            if x["status"] == "corrected":
                self.assertTrue(x["finding"] and all(s.get("url") and s.get("locator") for s in x["scientific_sources"]))

    def test_secondary_mode_overlay_labels_review_as_not_independent(self):
        out = self.tmp / "staged-secondary"
        ingest_plan.main(["preview", "--run", str(RUN), "--out", str(out), "--mode", "secondary"] + PIN)
        s = json.loads((out / "staged.json").read_text(encoding="utf-8"))
        enr = [c for c in s["concepts"] if c.get("status") == "enrichment_provisional"]
        self.assertEqual(len(enr), len(self.plan["modes"]["secondary"]["nodes"]))
        self.assertTrue(all(c["enrichment"]["review"] == "claude_secondary" for c in enr))



class ScopeReservations(unittest.TestCase):
    def test_scopes_never_share_a_reserved_id(self):
        base = ROOT / "03_Atlas_Core/ingestion"
        a = json.loads((base / "pilot-development-settlement/id-reservations.json").read_text(encoding="utf-8"))
        b = json.loads((base / "backlog-political/id-reservations.json").read_text(encoding="utf-8"))
        self.assertFalse(set(a["concepts"].values()) & set(b["concepts"].values()))
        self.assertFalse(set(a["relationships"].values()) & set(b["relationships"].values()))


if __name__ == "__main__":
    unittest.main()