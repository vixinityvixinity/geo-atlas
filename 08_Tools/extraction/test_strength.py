"""Tests for the relationship strength rubric: independence of the four dimensions, gating, validation and the committed pilot."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import enrich
import strength

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core" / "data"
PILOT = ROOT / "03_Atlas_Core" / "enrichment" / "pilot-development-settlement"


def edge(**kw):
    base = {"id": "E1", "from": "a", "to": "b", "type": "contributes_to", "origin": "candidate", "tier": "textbook", "items": ["p1-x1", "p1-x2"],
            "citations": [], "review_status": "accepted", "flagged": False, "review": "independent"}
    base.update(kw)
    return base


class Confidence(unittest.TestCase):
    def test_independent_stated_with_two_items_is_high(self):
        self.assertEqual(strength.confidence(edge())[2], "high")

    def test_provisional_review_caps_at_medium(self):
        self.assertEqual(strength.confidence(edge(review="provisional"))[2], "medium")

    def test_flagged_for_independent_review_is_low(self):
        self.assertEqual(strength.confidence(edge(review="provisional", flagged=True))[2], "low")

    def test_single_item_inference_is_weak(self):
        self.assertEqual(strength.confidence(edge(tier="inferred", items=["p1-x1"]))[2], "low")

    def test_encyclopedia_only_is_weak_but_an_academic_citation_is_moderate(self):
        enc = {"source_class": "encyclopedia"}
        self.assertEqual(strength.support(edge(tier="external", items=[], citations=[enc])), "weak")
        self.assertEqual(strength.support(edge(tier="external", items=[], citations=[enc, {"source_class": "academic"}])), "moderate")


class Strengths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PILOT / "scope-input.json").read_text(encoding="utf8"))
        cand = json.loads((PILOT / "candidates.json").read_text(encoding="utf8"))
        cls.ledger = json.loads((PILOT / "review-decisions.json").read_text(encoding="utf8"))
        cls.jd = json.loads((PILOT / "strength-judgments.json").read_text(encoding="utf8"))
        cls.ctx, problems, _, _ = enrich.build(data, cand, CORE, cls.ledger)
        assert not problems
        cls.rows, p = strength.assess(cls.ctx, cls.ledger, cls.jd)
        assert not p

    def by_id(self, rows):
        return {r["id"]: r for r in rows}

    def test_relevance_levels_come_from_the_judgments_and_page_fact_only(self):
        for r in self.rows:
            rel = r["relevance"]
            expect = 4 if rel["definitional"] else 3 if rel["explanatory"] else (2 if rel["same_page"] else 1)
            self.assertEqual(rel["level"], expect, r["id"])

    def test_exam_importance_never_changes_the_number(self):
        exam = {"entries": {r["id"]: {"level": 3, "evidence": [{"kind": "syllabus", "locator": "topic 4"}]} for r in self.rows}}
        rows, problems = strength.assess(self.ctx, self.ledger, self.jd, exam)
        self.assertEqual(problems, [])
        self.assertEqual([r["layout_strength"] for r in rows], [r["layout_strength"] for r in self.rows])
        self.assertTrue(all(r["exam_importance"]["level"] == 3 for r in rows))

    def test_exam_importance_without_evidence_is_refused(self):
        exam = {"entries": {self.rows[0]["id"]: {"level": 2, "evidence": []}}}
        _, problems = strength.assess(self.ctx, self.ledger, self.jd, exam)
        self.assertTrue(any("needs evidence" in p for p in problems))

    def test_relationship_type_does_not_change_the_number(self):
        by = self.by_id(self.rows)
        same = {(r["relevance"]["level"], r["evidence_confidence"]["level"]) for r in by.values()}
        for key in same:
            vals = {r["layout_strength"] for r in by.values() if (r["relevance"]["level"], r["evidence_confidence"]["level"]) == key}
            self.assertEqual(len(vals), 1, key)

    def test_confidence_gates_but_does_not_scale(self):
        for r in self.rows:
            full = strength.LEVELS[r["relevance"]["level"]][1]
            if r["evidence_confidence"]["level"] == "low":
                self.assertEqual(r["layout_strength"], min(full, strength.LOW_CAP))
            else:
                self.assertEqual(r["layout_strength"], full)

    def test_confirming_a_provisional_review_does_not_move_the_layout(self):
        confirmed = copy.deepcopy(self.ledger)
        confirmed["reviewer"]["independent"] = True
        confirmed["confirmations"] = [c for c in confirmed["confirmations"] if c["level"] != "flagged"]
        rows, problems = strength.assess(self.ctx, confirmed, self.jd)
        self.assertEqual(problems, [])
        for a, b in zip(self.rows, rows):
            if a["evidence_confidence"]["level"] != "low":
                self.assertEqual(a["layout_strength"], b["layout_strength"], a["id"])

    def test_missing_stale_and_unexplained_judgments_are_refused(self):
        jd = copy.deepcopy(self.jd)
        gone = next(iter(jd["judgments"]))
        del jd["judgments"][gone]
        jd["judgments"]["ENR-0000000000"] = {"definitional": True, "explanatory": False, "reason": "x" * 30}
        k = sorted(jd["judgments"])[1]
        jd["judgments"][k]["reason"] = "short"
        _, problems = strength.assess(self.ctx, self.ledger, jd)
        self.assertTrue(any(gone in p and "no relevance judgment" in p for p in problems))
        self.assertTrue(any("ENR-0000000000" in p and "stale" in p for p in problems))
        self.assertTrue(any(k in p and "reason" in p for p in problems))

    def test_assessment_is_reproducible(self):
        again, _ = strength.assess(self.ctx, self.ledger, self.jd)
        self.assertEqual(json.dumps(again, sort_keys=True), json.dumps(self.rows, sort_keys=True))

    def test_committed_assessment_matches_a_fresh_run(self):
        saved = json.loads((PILOT / "strength-assessment.json").read_text(encoding="utf8"))
        self.assertEqual(saved["edges"], json.loads(json.dumps(self.rows)))
        self.assertEqual(saved["summary"], strength.summary(self.rows))
        self.assertEqual((PILOT / "STRENGTH_ASSESSMENT.md").read_text(encoding="utf8"), strength.report_md(self.ctx, self.rows, saved["summary"], self.ledger))

    def test_every_live_edge_is_assessed_and_the_self_review_is_marked_provisional(self):
        live = [e["id"] for e in strength.live_edges(self.ctx, self.ledger)]
        self.assertEqual(sorted(live), sorted(r["id"] for r in self.rows))
        self.assertFalse(self.jd["reviewer"]["independent"])
        saved = json.loads((PILOT / "strength-assessment.json").read_text(encoding="utf8"))
        self.assertTrue(saved["provisional"])

    def test_every_judgment_stays_open_for_independent_review(self):
        self.assertTrue(all(r["judgment_review"] == "pending_independent_review" for r in self.rows))
        self.assertEqual(strength.summary(self.rows)["judgments_pending_independent_review"], len(self.rows))

    def test_no_edge_is_graded_by_exam_importance_in_the_pilot(self):
        self.assertTrue(all(r["exam_importance"]["level"] is None for r in self.rows))


class NodeTypeDefinitions(unittest.TestCase):
    def test_every_vocabulary_type_has_a_definition_and_examples_are_real(self):
        vocab = json.loads((CORE / "vocabulary.json").read_text(encoding="utf8"))
        proposal = json.loads((PILOT / "node-type-definitions.json").read_text(encoding="utf8"))
        self.assertEqual(sorted(proposal["types"]), sorted(vocab["node_types"]))
        self.assertEqual(proposal["status"], "adopted")  # adopted on the owner's instruction; Core carries the same text
        self.assertEqual({t: r["definition"] for t, r in proposal["types"].items()}, vocab["node_type_definitions"])
        self.assertEqual(vocab["version"], "0.2.2")
        concepts = {c["label"]["en"]: c["type"] for c in json.loads((CORE / "concepts.json").read_text(encoding="utf8"))}
        for t, row in proposal["types"].items():
            self.assertGreaterEqual(len(row["definition"]), 20, t)
            self.assertEqual(row["unexemplified_in_core"], not row["core_examples"], t)
            for label in row["core_examples"]:
                self.assertEqual(concepts[label], t)


class CommittedLayoutComparison(unittest.TestCase):
    """The committed comparison must show a layout that responds to strength and still keeps spacing, whatever else changes."""

    @classmethod
    def setUpClass(cls):
        cls.cmp = json.loads((PILOT / "layout-comparison.json").read_text(encoding="utf8"))
        cls.v = {x["label"]: x for x in cls.cmp["variants"]}

    def test_stronger_links_sit_closer_by_a_clear_margin(self):
        ratio = self.v["allStrong"]["pilotEdgeDistanceMean"] / self.v["allWeak"]["pilotEdgeDistanceMean"]
        self.assertLess(ratio, 0.8)
        self.assertLess(self.v["weighted"]["strengthDistanceRho"], -0.4)
        self.assertLess(self.v["weighted"]["strengthDistanceRho"], self.v["uniform"]["strengthDistanceRho"])

    def test_spacing_stability_and_cross_branch_links_hold(self):
        for name, v in self.v.items():
            self.assertTrue(v["deterministic"], name)
            self.assertGreaterEqual(v["nearestPairAll"], 20, name)
            self.assertEqual(v["pairsUnder20All"], 0, name)
            self.assertLess(v["coreShift"]["median"], 15, name)
            self.assertGreaterEqual(min(f["foreignClearance"] for f in v["familyClearance"]), 20, name)
        self.assertLessEqual(self.v["weighted"]["crossBranchMeanDistance"], self.v["unweighted"]["crossBranchMeanDistance"] * 1.1)
        self.assertGreaterEqual(self.cmp["shuffleControl"]["nearestPairMin"], 20)


@unittest.skipUnless(shutil.which("node") and (ROOT / "04_Website" / "world" / "src" / "atlas-layout.js").exists(), "needs node and the Atlas World renderer (PR 34)")
class LayoutComparison(unittest.TestCase):
    def test_committed_comparison_matches_a_fresh_run_and_keeps_spacing(self):
        out = subprocess.run(["node", str(ROOT / "08_Tools" / "extraction" / "layout_compare.cjs"), "--world", str(ROOT / "04_Website" / "world"),
                              # the pilot comparison predates later ingestion; layout-check.cjs watches the live Core
                              "--core", str(ROOT / "08_Tools" / "extraction" / "fixtures" / "core-before-night01"), "--dry-run", str(PILOT / "integration-dry-run.json")],
                             capture_output=True, text=True, check=True).stdout
        fresh, saved = json.loads(out), json.loads((PILOT / "layout-comparison.json").read_text(encoding="utf8"))
        saved.pop("world")
        fresh.pop("world")
        for doc in (saved, fresh):  # wall-clock timing is the only field that varies between runs
            for v in doc["variants"]:
                v.pop("layoutMs")
        self.assertEqual(fresh, saved)
        for v in fresh["variants"]:
            self.assertTrue(v["deterministic"], v["label"])
            self.assertEqual(v["pairsUnder12All"], 0, v["label"])
            self.assertGreaterEqual(v["nearestPairAll"], 20, v["label"])
            for fam in v["familyClearance"]:
                self.assertGreaterEqual(fam["foreignClearance"], 20, fam["parent"])


if __name__ == "__main__":
    unittest.main()
