"""Tests for the post-editorial enrichment stage: synthetic rule cases plus the committed pilot on real Core data."""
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


def concept(ref, en, category="cat-urban", parent="G000042", items=1, scopes=("t",), type_="concept", question=None):
    return {"ref": ref, "scopes": list(scopes), "context": False, "kind": "staged", "id": None, "result": "gap_proposed",
            "label": {"en": en, "th": "ไทย"}, "type": type_, "category": category, "level": None, "parent_core_concept": parent,
            "aliases": [], "possible_duplicates": [], "question": question, "decided_by": None,
            "items": [{"id": f"{ref}-x{i}", "kind": "concept", "label": en, "source_id": "S", "pdf_page": 1, "printed_page": "1",
                       "review_status": "pending_editorial"} for i in range(items)]}


def dataset(concepts, rels=(), scope=None):
    return {"schema": 1, "stage": enrich.STAGE, "concepts": concepts, "relationships": list(rels),
            "scopes": {"t": scope or {"label": "Test", "categories": ["cat-urban"], "keyword_categories": [], "keywords": []}}}


class Helpers(unittest.TestCase):
    def test_head_and_normalisation(self):
        self.assertEqual(enrich.head_noun("Theory of imperialism"), "theory")
        self.assertEqual(enrich.head_noun("Urbanization in LEDC"), "urbanization")
        self.assertEqual(enrich.head_noun("grid village (checkerboard)"), "village")
        self.assertEqual(enrich.norm("Re-urbanization"), "re urbanization")

    def test_variant_key_folds_economic_groups(self):
        a = enrich.variant_key("residential pattern in MEDCs")
        self.assertEqual(a, enrich.variant_key("residential pattern in LEDCs"))
        self.assertIsNone(enrich.variant_key("residential pattern"))


class Rules(unittest.TestCase):
    def run_rules(self, data):
        return enrich.enrich(data, CORE)

    def test_village_group_and_head_exclusion(self):
        data = dataset([concept("TGP-a", "round village"), concept("TGP-b", "walled village"), concept("TGP-c", "grid village"),
                        concept("TGP-d", "Urbanization"), concept("TGP-e", "Re-urbanization"), concept("TGP-f", "Urbanization in LEDC")])
        proposal, cases = self.run_rules(data)
        groups = proposal["proposals"]["concepts"]
        self.assertEqual([g["head"] for g in groups], ["village"])
        self.assertEqual(len(groups[0]["members"]), 3)
        heads = [(r["from"], r["to"]) for r in proposal["proposals"]["relationships"] if r["rule"] == "head-concept-link"]
        self.assertEqual(sorted(heads), [("TGP-e", "TGP-d"), ("TGP-f", "TGP-d")])
        self.assertTrue(all(c["id"].startswith("CASE-") for c in cases))

    def test_group_skipped_when_members_already_share_a_parent(self):
        data = dataset([concept("TGP-a", "North-South model"), concept("TGP-b", "Core-periphery model"), concept("TGP-c", "Dependency theory")],
                       [{"id": "R1", "from": "TGP-a", "to": "TGP-c", "type": "part_of", "basis": "source", "evidence_item_ids": []},
                        {"id": "R2", "from": "TGP-b", "to": "TGP-c", "type": "part_of", "basis": "source", "evidence_item_ids": []}])
        proposal, _ = self.run_rules(data)
        self.assertEqual(proposal["proposals"]["concepts"], [])

    def test_theory_group_needs_only_two(self):
        data = dataset([concept("TGP-a", "Dependency theory"), concept("TGP-b", "Modernization theory")])
        proposal, _ = self.run_rules(data)
        self.assertEqual(len(proposal["proposals"]["concepts"]), 1)

    def test_variant_pair_flagged_when_editorially_open(self):
        data = dataset([concept("TGP-a", "residential pattern in MEDCs", question="one concept?"),
                        concept("TGP-b", "residential pattern in LEDCs", question="one concept?")])
        proposal, _ = self.run_rules(data)
        (pair,) = [r for r in proposal["proposals"]["relationships"] if r["rule"] == "variant-pair"]
        self.assertTrue(pair["already_in_review"])

    def test_relationship_integrity_findings(self):
        data = dataset([concept("TGP-a", "alpha one"), concept("TGP-b", "beta two"), concept("TGP-c", "gamma three", type_="nonsense")],
                       [{"id": "R1", "from": "TGP-a", "to": "TGP-b", "type": "is_type_of", "basis": "source", "evidence_item_ids": []},
                        {"id": "R2", "from": "TGP-b", "to": "TGP-a", "type": "is_type_of", "basis": "source", "evidence_item_ids": []},
                        {"id": "R3", "from": "TGP-a", "to": "TGP-b", "type": "bogus", "basis": "source", "evidence_item_ids": []}])
        proposal, _ = self.run_rules(data)
        rules = {f["rule"] for f in proposal["findings"]}
        self.assertLessEqual({"rel-cycle", "rel-type", "node-type"}, rules)

    def test_core_duplicate_is_an_error(self):
        data = dataset([concept("TGP-a", "Sahara")])
        proposal, _ = self.run_rules(data)
        self.assertIn("core-duplicate", {f["rule"] for f in proposal["findings"]})

    def test_hierarchical_cross_category_membership_is_medium(self):
        data = dataset([concept("TGP-a", "alpha town", category="cat-urban"), concept("TGP-b", "beta rent", category="cat-economic", scopes=())],
                       [{"id": "R1", "from": "TGP-a", "to": "TGP-b", "type": "is_type_of", "basis": "source", "evidence_item_ids": []}])
        proposal, _ = self.run_rules(data)
        (m,) = proposal["proposals"]["memberships"]
        self.assertEqual((m["category"], m["role"], m["confidence"]), ("cat-economic", "secondary", "medium"))

    def test_inferred_relationship_gives_no_membership(self):
        data = dataset([concept("TGP-a", "alpha town", category="cat-urban"), concept("TGP-b", "beta rent", category="cat-economic", scopes=())],
                       [{"id": "R1", "from": "TGP-a", "to": "TGP-b", "type": "is_type_of", "basis": "inferred", "evidence_item_ids": []}])
        proposal, _ = self.run_rules(data)
        self.assertEqual(proposal["proposals"]["memberships"], [])

    def test_output_is_deterministic_and_valid(self):
        data = dataset([concept("TGP-a", "round village"), concept("TGP-b", "walled village"), concept("TGP-c", "grid village")])
        one, _ = self.run_rules(copy.deepcopy(data))
        two, _ = self.run_rules(copy.deepcopy(data))
        self.assertEqual(json.dumps(one, sort_keys=True), json.dumps(two, sort_keys=True))
        self.assertEqual(enrich.validate(one, data, CORE), [])

    def test_validate_rejects_permanent_style_ids_and_unknown_refs(self):
        data = dataset([concept("TGP-a", "round village"), concept("TGP-b", "walled village"), concept("TGP-c", "grid village")])
        proposal, _ = self.run_rules(data)
        bad = copy.deepcopy(proposal)
        bad["proposals"]["concepts"][0]["id"] = "G000099"
        bad["proposals"]["concepts"][0]["members"].append("TGP-missing")
        problems = enrich.validate(bad, data, CORE)
        self.assertTrue(any("provisional ENR-" in p for p in problems))
        self.assertTrue(any("unknown member" in p for p in problems))


class Pilot(unittest.TestCase):
    """The committed pilot on real Core and real approved Human Geography items."""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((PILOT / "scope-input.json").read_text(encoding="utf8"))
        cls.proposal = json.loads((PILOT / "proposal.json").read_text(encoding="utf8"))

    def test_proposal_matches_a_fresh_run(self):
        fresh, cases = enrich.enrich(self.data, CORE)
        self.assertEqual(json.dumps(fresh, sort_keys=True), json.dumps(self.proposal, sort_keys=True))
        batch = json.loads((PILOT / "review-batch.json").read_text(encoding="utf8"))
        self.assertEqual(cases, batch["cases"])

    def test_proposal_is_consistent_with_core(self):
        self.assertEqual(enrich.validate(self.proposal, self.data, CORE), [])
        self.assertEqual(self.proposal["counts"]["findings"]["error"], 0)

    def test_scope_covers_both_areas(self):
        self.assertGreater(self.proposal["counts"]["concepts_in_scope"]["development"], 0)
        self.assertGreater(self.proposal["counts"]["concepts_in_scope"]["settlement"], 0)

    def test_every_staged_concept_has_an_item_and_no_permanent_id(self):
        for c in self.data["concepts"]:
            if c["kind"] == "staged" and c["scopes"]:
                self.assertTrue(c["items"], c["ref"])
                self.assertTrue(c["ref"].startswith("TGP-"))

    def test_preview_embeds_valid_data_and_is_portable(self):
        html = enrich.preview_html(enrich.view_model(self.data, self.proposal, CORE))
        self.assertNotIn("/*DATA*/null", html)
        self.assertNotRegex(html, r"https?://(?!www\.w3\.org)")  # no network dependency
        payload = re.search(r"const DATA=(\{.*?\});\nconst \$", html, re.S).group(1)
        view = json.loads(payload.replace("<\\/", "</"))
        ids = {n["id"] for n in view["nodes"]}
        self.assertTrue(all(e["from"] in ids and e["to"] in ids for e in view["edges"]))

    def test_committed_files_hold_no_personal_paths(self):
        for name in ("scope-input.json", "proposal.json", "review-batch.json", "review-batch.md"):
            self.assertIsNone(PERSONAL.search((PILOT / name).read_text(encoding="utf8")), name)


if __name__ == "__main__":
    unittest.main()
