"""Tests for enrichment V2: the deterministic validator on synthetic candidates, and the committed pilot on real Core data."""
import copy
import json
from pathlib import Path
import re
import unittest

import enrich

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core" / "data"
PILOT = ROOT / "03_Atlas_Core" / "enrichment" / "pilot-development-settlement"
PERSONAL = re.compile("|".join(["[A-Za-z]:\\\\+Us" + "ers\\\\", "/Us" + "ers/", "App" + "Data", "@gm" + "ail\\."]))
CITE = {"url": "https://example.org/a", "title": "Ref", "source_class": "academic", "locator": "p. 1", "quote": "A contrasts with B.",
        "accessed": "2026-12-09"}


def concept(ref, en, items=("x",), scopes=("t",), type_="concept"):
    return {"ref": ref, "kind": "staged", "label": {"en": en, "th": "ไทย"}, "type": type_, "category": "cat-urban",
            "parent_core_concept": "G000042", "scopes": list(scopes), "items": [f"{ref}-{i}" for i in items]}


def item(iid, ref):
    return {"id": iid, "ref": ref, "kind": "concept", "item_type": "concept", "label": iid, "gloss_en": "", "source_id": "S",
            "page_id": "S-p1", "pdf_page": 1, "printed_page": "1", "locator": "l", "review_status": "pending_editorial"}


def dataset():
    cs = [concept("TGP-a", "Alpha theory"), concept("TGP-b", "Beta theory"), concept("TGP-c", "Gamma town")]
    return {"schema": 2, "scopes": {"t": {"label": "Test"}}, "concepts": cs,
            "items": [item(i, c["ref"]) for c in cs for i in c["items"]] + [item("free", None)],
            "not_staged": [{"ref": "TGP-z", "label": {"en": "Zeta", "th": None}}], "relationships": []}


def rel(frm, rtype, to, tier="textbook", items=None, cites=(), status="pending", rationale="x" * 50, unreviewed=()):
    return {"id": enrich.relationship_id(frm, to, rtype), "from": frm, "to": to, "type": rtype, "tier": tier, "rationale": rationale,
            "review_status": status, "evidence": {"items": items if items is not None else [f"{frm}-x", f"{to}-x"],
                                                  "citations": list(cites), "unreviewed_locators": list(unreviewed)}}


def candidates(**kw):
    base = {"classes": [], "placements": [], "relationships": [], "rejected": [], "unresolved": [],
            "type_audit": [{"ref": r, "proposed_type": "concept", "rationale": "r"} for r in ("TGP-a", "TGP-b", "TGP-c")]}
    base.update(kw)
    return base


def problems(cand, data=None):
    ctx = enrich.Ctx(data or dataset(), cand, CORE)
    return enrich.validate(ctx)


class Validator(unittest.TestCase):
    def test_clean_textbook_relationship_passes(self):
        p, w = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b")]))
        self.assertEqual(p, [])

    def test_textbook_needs_an_item_for_each_endpoint(self):
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b", items=["TGP-a-x"])]))
        self.assertTrue(any("mapped to endpoint TGP-b" in x for x in p))

    def test_unknown_evidence_item_rejected(self):
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b", items=["TGP-a-x", "TGP-b-x", "nope"])]))
        self.assertTrue(any("nope" in x for x in p))

    def test_external_tier_requires_complete_citation(self):
        bad = dict(CITE, quote="")
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b", tier="external", items=[], cites=[bad])]))
        self.assertTrue(any("citation lacks quote" in x for x in p))
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b", tier="external", items=[])]))
        self.assertTrue(any("needs at least one citation" in x for x in p))
        p, w = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-b", tier="external", items=[],
                                                       cites=[dict(CITE, source_class="encyclopedia")])]))
        self.assertEqual(p, [])
        self.assertTrue(any("encyclopedia" in x for x in w))

    def test_associated_with_needs_textbook_statement(self):
        p, _ = problems(candidates(relationships=[rel("TGP-a", "associated_with", "TGP-b", tier="external", items=[], cites=[CITE])]))
        self.assertTrue(any("associated_with" in x for x in p))

    def test_inferred_needs_two_items(self):
        p, _ = problems(candidates(relationships=[rel("TGP-a", "is_type_of", "TGP-b", tier="inferred", items=["TGP-a-x"])]))
        self.assertTrue(any("two or more" in x for x in p))

    def test_unreviewed_or_unstaged_must_stay_blocked(self):
        loc = {"source_id": "S", "pdf_page": 2, "locator": "ocr"}
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-z", tier="textbook_unreviewed", items=[], unreviewed=[loc])]))
        self.assertTrue(any("blocked_on_editorial" in x for x in p))
        p, _ = problems(candidates(relationships=[rel("TGP-a", "contrasts_with", "TGP-z", tier="textbook_unreviewed", items=[],
                                                       unreviewed=[loc], status="blocked_on_editorial")]))
        self.assertEqual(p, [])

    def test_wrong_id_and_vocabulary_and_short_rationale(self):
        r = rel("TGP-a", "explains", "TGP-b", rationale="short")
        r["id"] = "ENR-0000000000"
        p, _ = problems(candidates(relationships=[r]))
        joined = " ".join(p)
        self.assertIn("id should be", joined)
        self.assertIn("not in Core vocabulary", joined)
        self.assertIn("rationale too short", joined)

    def test_hierarchy_cycle_detected(self):
        p, _ = problems(candidates(relationships=[rel("TGP-a", "is_type_of", "TGP-b"), rel("TGP-b", "part_of", "TGP-a")]))
        self.assertTrue(any("cycle" in x for x in p))

    def test_every_staged_concept_must_be_type_audited(self):
        c = candidates()
        c["type_audit"] = c["type_audit"][:2]
        p, _ = problems(c)
        self.assertTrue(any("TGP-c" in x and "not audited" in x for x in p))

    def test_class_rules(self):
        good = {"id": enrich.class_id("Test theories"), "label": {"en": "Test theories", "th": "ทดสอบ"}, "node_type": "classification",
                "parent": "G000042", "member_type": "is_type_of", "tier": "textbook", "rationale": "y" * 50, "review_status": "pending",
                "question": "q", "scope": "t", "evidence": {"items": ["free"]},
                "members": [{"ref": "TGP-a", "tier": "textbook", "evidence": {"items": ["TGP-a-x"]}},
                            {"ref": "TGP-b", "tier": "textbook", "evidence": {"items": ["TGP-b-x"]}}]}
        self.assertEqual(problems(candidates(classes=[good]))[0], [])
        one = copy.deepcopy(good)
        one["members"] = one["members"][:1]
        self.assertTrue(any("unnecessary node" in x for x in problems(candidates(classes=[one]))[0]))
        dup = copy.deepcopy(good)
        dup["label"]["en"] = "Urban geography"
        dup["id"] = enrich.class_id("Urban geography")
        self.assertTrue(any("duplicates G000042" in x for x in problems(candidates(classes=[dup]))[0]))

    def test_shared_head_noun_is_only_a_hint(self):
        h = enrich.hints(dataset())
        self.assertIn("theory", h["shared_head_noun"])
        self.assertIn("not grounds", h["warning"])


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((PILOT / "scope-input.json").read_text(encoding="utf8"))
        cls.cand = json.loads((PILOT / "candidates.json").read_text(encoding="utf8"))
        cls.ctx, cls.problems, cls.warnings, cls.metrics = enrich.build(cls.data, cls.cand, CORE)

    def test_candidates_validate_against_real_core(self):
        self.assertEqual(self.problems, [])

    def test_committed_outputs_match_a_fresh_build(self):
        saved = json.loads((PILOT / "validation.json").read_text(encoding="utf8"))
        self.assertEqual(saved["metrics"], self.metrics)
        self.assertEqual((PILOT / "REPORT.md").read_text(encoding="utf8"), enrich.report_md(self.ctx, self.metrics, self.problems, self.warnings))
        batch = json.loads((PILOT / "review-batch.json").read_text(encoding="utf8"))
        self.assertEqual(batch["cases"], enrich.review_cases(self.ctx))

    def test_permanent_ids_preserved(self):
        self.assertEqual(self.data["provenance"]["admitted_to_core"], {"TGP-77ccafc421": "G000073"})
        ids = {c["id"] for c in self.cand["classes"]} | {r["id"] for r in self.cand["relationships"]}
        self.assertTrue(all(i.startswith("ENR-") for i in ids))

    def test_requested_investigations_are_present(self):
        labels = {c["label"]["en"] for c in self.cand["classes"]}
        self.assertLessEqual({"Development theories", "Settlement patterns", "Village morphology"}, labels)
        pair = enrich.relationship_id("TGP-641966a7c8", "TGP-cebfb80f23", "contrasts_with")
        self.assertIn(pair, {r["id"] for r in self.cand["relationships"]})

    def test_coverage_improves_without_counting_navigation(self):
        sc = self.metrics["semantic_coverage"]
        self.assertGreater(sc["after_pending_semantic"]["concepts"], sc["before"]["concepts"])
        depth = self.metrics["classification_depth"]
        self.assertLess(depth["after_pending"]["attached_directly_to_discipline"], depth["before"]["attached_directly_to_discipline"])

    def test_preview_is_self_contained(self):
        html = (PILOT / "preview.html").read_text(encoding="utf8")
        self.assertEqual(html, enrich.preview_html(enrich.view_model(self.ctx)))
        self.assertNotRegex(html, r"https?://(?!www\.w3\.org)")

    def test_committed_files_hold_no_personal_paths(self):
        for f in PILOT.iterdir():
            if f.suffix in {".json", ".md", ".html"}:
                self.assertIsNone(PERSONAL.search(f.read_text(encoding="utf8")), f.name)


if __name__ == "__main__":
    unittest.main()
