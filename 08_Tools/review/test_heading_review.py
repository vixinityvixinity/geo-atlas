"""Offline checks for the Sonnet review and the full projected tree."""
from collections import Counter
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import heading_review as h


class HeadingReview(unittest.TestCase):
    def test_invalid_rows(self):
        for response in ("", "1|K||ok\n1|K||again", "1|R||missing", "1|J||wrong type"):
            with self.assertRaises(ValueError):
                h.parse(response, ["NAV-a"], {})

    def test_budget_includes_interrupted_requests(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(h, "WORK", h.Path(tmp)), \
                patch.object(h, "inventory", return_value=[(["NAV-a"], {}, "a")]), \
                patch.object(h, "request", side_effect=TimeoutError) as send, \
                patch.dict(os.environ, ANTHROPIC_API_KEY="test"), patch.object(h, "CAP", 80000):
            with self.assertRaises(TimeoutError):
                h.run(True)
            with self.assertRaisesRegex(SystemExit, "Budget exhausted"):
                h.run(True)
            send.assert_called_once()

    def test_regroup_rejects_bad_placements(self):
        nodes = {i: {"label": {"en": i}} for i in ("a", "b")}
        parents = {"a": next(iter(h.preview.tax.BRANCH_ROOTS)), "b": "a"}
        editorial = {"headings": {}, "placements": {"b": {"label": "b", "children": {"a": "a"}}}}
        with self.assertRaisesRegex(ValueError, "cycle"):
            h.preview.regroup(nodes, parents.copy(), editorial)
        editorial["placements"]["b"]["children"]["a"] = "stale"
        with self.assertRaisesRegex(ValueError, "placement"):
            h.preview.regroup(nodes, parents.copy(), editorial)

    def test_projection(self):
        path = h.HERE / "heading-decisions.json"
        full = h.preview.PROPOSALS / "full-concepts-01"
        nodes, parents, pairs = h.preview.simulate(full, snapshot=True, review_path=path)
        counts = Counter(parents.values())
        data = json.loads(path.read_text(encoding="utf8"))
        editorial = data.pop("editorial")
        with tempfile.TemporaryDirectory() as tmp:
            raw = h.Path(tmp) / "model.json"
            h.save(raw, data)
            _, before, _ = h.preview.simulate(full, snapshot=True, review_path=raw)
        old_counts = Counter(before.values())
        oversized = {i for i, size in old_counts.items() if size > 10}
        self.assertEqual(len(oversized), 20)
        self.assertLessEqual(max(counts.values()), 10)
        for i in oversized | editorial["headings"].keys():
            self.assertIn(counts[i], range(4, 9), i)
        self.assertEqual(set(parents), set(before) | editorial["headings"].keys() | {"TGN-f85cae2975"})
        self.assertEqual(parents["TGN-f85cae2975"], "TGN-717a2be479")
        self.assertEqual(pairs["TGN-f85cae2975"]["decision"], "keep separate")
        self.assertEqual(data["decisions"]["TGN-f85cae2975"]["verdict"], "merge")
        for parent, group in editorial["placements"].items():
            for i in group["children"]:
                self.assertEqual(parents[i], parent)
        self.assertEqual(sum(i.startswith("NAV-") for i in parents), 725)
        self.assertEqual(parents["TGN-804f6f8c72"], "G000386")
        self.assertEqual(pairs["TGN-ca6d0e3aaa"]["decision"], "merge")
        self.assertNotIn("TGN-66a67957ed", parents)
        for i, r in data["decisions"].items():
            if r["verdict"] == "rename":
                self.assertEqual(nodes[i]["label"]["en"], r["value"])
            if r["verdict"] in ("move", "keep separate"):
                expected = r["value"]
                if i == "TGN-80b1651475":
                    self.assertEqual(data["decisions"][expected]["verdict"], "remove")
                    expected = "NAV-fill-food-and-distribution"
                self.assertEqual(before[i], expected)
            if r["verdict"] in ("remove", "merge", "drop"):
                self.assertNotIn(i, before)
        with tempfile.TemporaryDirectory() as tmp:
            bad = h.Path(tmp) / "bad.json"
            key, row = data["decisions"].popitem()
            h.save(bad, data)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                h.preview.load_review(full, bad)
            data["decisions"][key] = row
            data["source"] = "wrong"
            h.save(bad, data)
            with self.assertRaisesRegex(ValueError, "stale"):
                h.preview.load_review(full, bad)


if __name__ == "__main__":
    unittest.main()
