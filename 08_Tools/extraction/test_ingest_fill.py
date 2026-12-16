"""Invariants of the provisional fill ingestion, checked on the committed Core data."""
import json
from collections import Counter
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core/data"
OUT = ROOT / "03_Atlas_Core/ingestion/fill-ingest"
ORIGIN = "fill_provisional_01"
load = lambda p: json.loads(Path(p).read_text(encoding="utf8"))  # noqa: E731


class FillIngest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.concepts = load(DATA / "concepts.json")
        cls.findings = load(DATA / "scientific_findings.json")
        cls.rels = load(DATA / "relationships.json")
        cls.mapping = load(OUT / "id-mapping.json")
        cls.fill = [c for c in cls.concepts if c.get("record_origin") == ORIGIN]

    def test_ids_are_sequential_after_the_previous_maximum(self):
        numbers = [int(c["id"][1:]) for c in self.fill]
        self.assertEqual(numbers, list(range(806, 806 + len(numbers))))
        self.assertEqual(len({c["id"] for c in self.concepts}), len(self.concepts))
        self.assertEqual(self.mapping["concepts"], {c["provisional_id"]: c["id"] for c in self.fill})

    def test_everything_new_is_flagged_single_model(self):
        for rec in [*self.fill, *[f for f in self.findings if f.get("record_origin") == ORIGIN],
                    *[r for r in self.rels if r.get("record_origin") == ORIGIN]]:
            self.assertEqual((rec.get("review_level"), rec.get("provisional")), ("single-model", True), rec["id"])
        self.assertEqual(sum(f.get("record_origin") == ORIGIN for f in self.findings), len(self.mapping["findings"]))

    def test_every_new_concept_has_a_finding_with_a_url(self):
        subjects = Counter(f["subject"] for f in self.findings if f.get("record_origin") == ORIGIN)
        for c in self.fill:
            self.assertTrue(subjects[c["id"]], c["id"])
        for f in self.findings:
            if f.get("record_origin") == ORIGIN:
                self.assertTrue(all(s["url"].startswith("http") and len(s["quote_sha256"]) == 64
                                    for s in f["scientific_sources"]), f["id"])

    def test_known_sample_errors_are_fixed(self):
        fixes = load(ROOT / "03_Atlas_Core/ingestion/fill-claim-fixes.json")["claims"]
        by = {f["provisional_id"]: f for f in self.findings if f.get("provisional_id")}
        for ref, fix in fixes.items():
            if fix["action"] == "drop":
                self.assertNotIn(ref, by)
            else:
                self.assertEqual(by[ref]["statement"], fix["statement"])
                self.assertIn("original_statement", by[ref])

    def test_no_parent_has_more_than_ten_children(self):
        nav = load(DATA / "navigation.json")
        heads = load(DATA / "headings.json")
        children = Counter(n["parent"] for n in nav if n["child"] not in {m for h in heads for m in h["members"]})
        children.update(h["parent"] for h in heads)
        self.assertLessEqual(max(children.values()), 10)

    def test_held_links_are_not_in_core(self):
        held = {x["ref"] for x in self.mapping["held_links"]}
        self.assertFalse(held & {r.get("provisional_id") for r in self.rels})


if __name__ == "__main__":
    unittest.main()
