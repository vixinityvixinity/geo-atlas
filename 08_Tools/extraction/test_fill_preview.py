import csv
from collections import Counter
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fill_preview as preview

preview.tax.CORE_DIR = preview.ROOT / "08_Tools/fixtures/core-pre-fill"  # Core before the PR 88 fill ingestion


class PreviewTests(unittest.TestCase):
    def test_transitive_alias_and_title(self):
        core = dict(concepts=[dict(id="G1", label={"en": "Land"}, aliases=["Terra"])],
                    id_aliases=[dict(legacy_id="old-name", concept_id="G1")])
        rows = {"a": dict(label={"en": "A"}, aliases=["urban form"]),
                "b": dict(label={"en": "Form"}, wikipedia_title="Urban_form"),
                "c": dict(label={"en": "FORM"}, aliases=["old name"]),
                "d": dict(label={"en": "ＴＥＲＲＡ"}),
                "e": dict(label={"en": "Road"}), "f": dict(label={"en": "road"})}
        self.assertEqual(preview.resolve(core, rows)[0],
                         dict(a="G1", b="G1", c="G1", d="G1", e="e", f="e"))
        self.assertNotEqual(preview.norm("ป่า"), preview.norm("ปา"))

    def test_conflict(self):
        core = dict(concepts=[dict(id=i, label={"en": i}) for i in ("one", "two")], id_aliases=[])
        targets, _ = preview.resolve(core, {"x": dict(label={"en": "one"}, aliases=["two"])})
        self.assertIsNone(targets["x"])

    def test_source(self):
        url = "https://en.wikipedia.org/wiki/River"
        evidence = dict(url=url, quote="a river", source_id="s")
        sources = {"s": dict(url=url, kind="wikipedia", text="It is a river.")}
        item = dict(evidence=[evidence], verification=dict(ok=True))
        self.assertIsNone(preview.gate(item, sources))
        for change, reason in [({"url": ""}, "missing_or_invalid_url"), ({"quote": " "}, "missing_quote"),
                               ({"quote": "a lake"}, "quote_mismatch"), ({"verbatim": False}, "quote_mismatch")]:
            self.assertEqual(preview.gate(dict(item, evidence=[dict(evidence, **change)]), sources), reason)
        sources["s"]["kind"] = "weak_source"
        self.assertEqual(preview.gate(item, sources), "weak_source")

    def test_broken_tree(self):
        for parents in ({"a": "b", "b": "a"}, {"a": "unknown"}):
            with self.assertRaises(ValueError):
                preview.check_tree(parents, {"root"})

    def test_full_reviewed_tree(self):
        # Replay every assignment even on the branch that lacks the PR 83 evidence files.
        rows = preview.placements()
        core, delta, mapping = preview.tax.dataset()
        nodes, baseline = preview.tree(core, delta, mapping, {})
        new = {}
        for i, row in rows.items():
            if i.startswith("TGN-"):
                new[i] = dict(fallback=i in preview.FALLBACKS)
                nodes[i] = dict(id=i, label={"en": row["label"]})
                baseline[i] = row["parent"]
        parents = preview.reviewed_tree(nodes, baseline, new, True)
        self.assertEqual(set(parents.values()) - parents.keys(), set(preview.tax.BRANCH_ROOTS))
        self.assertEqual(len(new), 3352)
        self.assertTrue(new.keys() <= parents.keys())
        counts = Counter(parents.values())
        self.assertLessEqual(max(counts.values()), 10)
        self.assertTrue(all(counts[i] >= 2 for i in parents if i.startswith("NAV-")))
        for i, row in rows.items():
            self.assertEqual(parents[i], row["parent"])
        labels = {nodes[i]["label"]["en"]: nodes[parent]["label"]["en"]
                  for i, parent in parents.items() if i in new}
        for child, parent in {"Pluvial flood": "Flood", "Neap tide": "Tide", "Spring tide": "Tide",
                              "Chemical weathering": "Weathering", "Mechanical weathering": "Weathering",
                              "Biological weathering": "Weathering", "Culture": "Cultural geography",
                              "Electric vehicle": "Transport", "Malaria": "Health geography",
                              "Non-communicable disease": "Health geography",
                              "Paralympic Games": "Cultural geography",
                              "Reforestation": "Sustainable forest management"}.items():
            self.assertEqual(labels[child], parent)

    def test_review_inventory(self):
        with (preview.ATLAS / "ingestion/fill-review.tsv").open(encoding="utf8") as source:
            rows = list(csv.DictReader(source, delimiter="\t"))
        self.assertEqual(len({r["proposal"] for r in rows}), 104)
        self.assertEqual(Counter(r["decision"] for r in rows),
                         {"merge": 15, "keep separate": 80, "needs review": 9})
        self.assertTrue(all(r["reason"].strip() for r in rows))
        self.assertEqual(len(preview.FALLBACKS), 5)

    def test_pair_specific_review(self):
        core, _, _ = preview.tax.dataset()
        _, candidates = preview.inputs(None)
        proposed, _ = preview.resolve(core, candidates)
        targets, rows = preview.review(core, candidates, proposed)
        ids = {c["label"]["en"]: i for i, c in candidates.items()}
        self.assertEqual(targets[ids["Climate"]], ids["Climate"])
        self.assertEqual(targets[ids["Climograph"]], ids["Climatograph"])
        self.assertIsNone(targets[ids["tourism and tourism management"]])
        proposed[ids["Climate"]] = "G000001"
        with self.assertRaisesRegex(ValueError, "stale"):
            preview.review(core, candidates, proposed)

    def test_base_projection(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest() for p in (preview.ATLAS / "data").glob("*.json")}
        before = snapshot()
        with patch.object(preview, "layout", return_value=(900, 0.75, 0, [])) as gate:
            report, code = preview.simulate(None)
            self.assertEqual(code, 0)
            self.assertEqual(report, preview.simulate(None)[0])
            _, nodes, parents, links = gate.call_args.args
            new = {i for i in parents if i.startswith("TGN-")}
            self.assertTrue(all(a != b for a, b, _ in links.values()))
            original = preview.inputs(None)[1]
            ids = {c["label"]["en"]: i for i, c in original.items()}
            disputed = ids["tourism and tourism management"]
            self.assertNotIn(disputed, new)
            self.assertFalse(any(disputed in edge[:2] for edge in links.values()))
            self.assertEqual(parents[ids["Reforestation"]], "G000343")
            self.assertEqual(parents[ids["Malaria"]], "G000039")
            self.assertEqual(parents[ids["Paralympic Games"]], "G000040")
            self.assertIn("weak_source (157)", report)
            self.assertIn("needs_scan_check", report)
            self.assertIn("0 parents exceed ten", report)
        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main()
