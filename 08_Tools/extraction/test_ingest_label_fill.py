"""Invariants of the provisional diagram-label ingestion, checked on the committed Core data."""
import json
from collections import Counter
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core/data"
OUT = ROOT / "03_Atlas_Core/ingestion/label-fill-ingest"
ORIGIN = "label_fill_provisional_01"
load = lambda p: json.loads(Path(p).read_text(encoding="utf8"))  # noqa: E731


class LabelFillIngest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.concepts = load(DATA / "concepts.json")
        cls.findings = load(DATA / "scientific_findings.json")
        cls.rels = load(DATA / "relationships.json")
        cls.heads = load(DATA / "headings.json")
        cls.nav = load(DATA / "navigation.json")
        cls.mapping = load(OUT / "id-mapping.json")
        cls.new = [c for c in cls.concepts if c.get("record_origin") == ORIGIN]

    def test_ids_are_sequential_and_unique(self):
        numbers = [int(c["id"][1:]) for c in self.new]
        self.assertEqual(numbers, list(range(numbers[0], numbers[0] + len(numbers))))
        self.assertEqual(len({c["id"] for c in self.concepts}), len(self.concepts))
        self.assertEqual(self.mapping["concepts"], {c["provisional_id"]: c["id"] for c in self.new})

    def test_everything_new_is_flagged_single_model(self):
        for rec in [*self.new, *[f for f in self.findings if f.get("record_origin") == ORIGIN],
                    *[r for r in self.rels if r.get("record_origin") == ORIGIN]]:
            self.assertEqual((rec.get("review_level"), rec.get("provisional")), ("single-model", True), rec["id"])

    def test_every_new_concept_has_a_sourced_finding_and_a_place(self):
        subjects = Counter(f["subject"] for f in self.findings if f.get("record_origin") == ORIGIN)
        parents = {n["child"] for n in self.nav}
        for c in self.new:
            self.assertTrue(subjects[c["id"]], c["id"])
            self.assertIn(c["id"], parents, c["id"])
            self.assertTrue(set(c.get("description_findings", [])) <= set(c["findings"]), c["id"])
        for f in self.findings:
            if f.get("record_origin") == ORIGIN:
                self.assertTrue(all(s["url"].startswith("http") and len(s["quote_sha256"]) == 64
                                    for s in f["scientific_sources"]), f["id"])

    def test_dropped_and_merged_labels_stay_out(self):
        labels = {c["label"]["en"] for c in self.concepts}
        for name in self.mapping["dropped"]:
            self.assertNotIn(name, labels)
        for name, target in self.mapping["merged_into"].items():
            self.assertNotIn(name, labels)
            self.assertIn(name, next(c for c in self.concepts if c["id"] == target)["aliases"])

    def test_no_heading_or_parent_has_more_than_ten_children(self):
        inside = {m for h in self.heads for m in h["members"]}
        sub = Counter(h["parent"] for h in self.heads)
        direct = Counter(n["parent"] for n in self.nav if n["child"] not in inside)
        for h in self.heads:
            self.assertLessEqual(len(h["members"]) + sub[h["id"]], 10, h["label"]["en"])
        self.assertLessEqual(max((direct[p] + sub[p] for p in sub), default=0), 10)

    def test_held_links_are_not_in_core(self):
        held = {x["ref"] for x in self.mapping["held_links"]}
        self.assertFalse(held & {r.get("provisional_id") for r in self.rels})


if __name__ == "__main__":
    unittest.main()
