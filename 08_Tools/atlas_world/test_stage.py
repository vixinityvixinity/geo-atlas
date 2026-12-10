#!/usr/bin/env python3
"""Invariants for the staged layer. Run: python -m unittest 08_Tools/atlas_world/test_stage.py

Checks the committed staged output (04_Website/world/data/staged). If the private
controller-run inputs are present, also checks that staging is idempotent.
"""
import json, re, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGED = ROOT / "04_Website/world/data/staged"
CORE = ROOT / "03_Atlas_Core/data"
RACIAL = re.compile(r"negroid|mongoloid|caucasoid|australoid|capoid|\brace(s)?\b", re.I)
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


class StagedInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.staged = J(STAGED / "staged.json")
        cls.queue = J(STAGED / "editorial_queue.json")
        cls.core = {c["id"]: c for c in J(CORE / "concepts.json")}

    def test_ids_are_provisional_and_disjoint_from_core(self):
        ids = [c["id"] for c in self.staged["concepts"]]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertTrue(i.startswith("TGP-"), i)
            self.assertNotIn(i, self.core)

    def test_every_parent_is_a_core_concept(self):
        for c in self.staged["concepts"]:
            self.assertIn(c["parent"], self.core, c["id"])

    def test_no_racial_concepts(self):
        for c in self.staged["concepts"]:
            self.assertFalse(RACIAL.search(c["label"]["en"]), c["label"]["en"])

    def test_knowledge_attaches_to_existing_concepts_only(self):
        known = set(self.core) | {c["id"] for c in self.staged["concepts"]}
        for k in self.staged["knowledge"]:
            self.assertIn(k["concept"], known, k["id"])

    def test_nothing_unreviewed_becomes_a_relationship(self):
        known = set(self.core) | {c["id"] for c in self.staged["concepts"]}
        for r in self.staged["relationships"]:
            self.assertEqual(r["visibility"], "provisional", r["id"])
            self.assertIn(r["from"], known)
            self.assertIn(r["to"], known)

    def test_held_items_are_not_in_the_graph(self):
        held = {h["id"] for h in self.queue["held_items"]}
        attached = {k["id"] for k in self.staged["knowledge"]}
        self.assertFalse(held & attached)
        held_rels = {h["id"] for h in self.queue["held_relationships"]}
        self.assertFalse(held_rels & {r["id"] for r in self.staged["relationships"]})

    def test_every_proposed_concept_has_source_knowledge(self):
        with_items = {k["concept"] for k in self.staged["knowledge"]}
        for c in self.staged["concepts"]:
            self.assertIn(c["id"], with_items, c["id"])

    def test_core_ids_are_never_reissued_and_vonthunen_is_not_duplicated(self):
        self.assertFalse([i for i in self.core if i.startswith("TGP-")])
        labels = [c["label"]["en"].lower() for c in self.staged["concepts"]]
        self.assertFalse([l for l in labels if "von th" in l], "Von Thünen is a Core concept (G000073)")


class Idempotent(unittest.TestCase):
    def test_restaging_is_identical(self):
        sys.path.insert(0, str(Path(__file__).parent))
        import stage_dataset as sd
        if not (sd.EDITORIAL / "approved-inventory.json").exists():
            self.skipTest("private controller-run inputs not present")
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as f:
            sd.main(["--core", str(CORE), "--out", a, "--fixture-out", f]); sd.main(["--core", str(CORE), "--out", b, "--fixture-out", f])
            for name in ("staged.json", "editorial_queue.json"):
                self.assertEqual((Path(a) / name).read_bytes(), (Path(b) / name).read_bytes(), name)
            self.assertEqual(J(Path(a) / "staged.json"), J(STAGED / "staged.json"))


if __name__ == "__main__":
    unittest.main()
