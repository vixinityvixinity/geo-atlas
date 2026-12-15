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

    def test_projection(self):
        path = h.HERE / "heading-decisions.json"
        full = h.preview.PROPOSALS / "full-concepts-01"
        nodes, parents, pairs = h.preview.simulate(full, snapshot=True, review_path=path)
        counts = Counter(parents.values())
        self.assertEqual(sum(n > 10 for n in counts.values()), 20)
        self.assertEqual(sum(i.startswith("NAV-") for i in parents), 704)
        self.assertEqual(parents["TGN-804f6f8c72"], "G000386")
        self.assertEqual(pairs["TGN-ca6d0e3aaa"]["decision"], "merge")
        self.assertNotIn("TGN-66a67957ed", parents)
        data = json.loads(path.read_text(encoding="utf8"))
        for i, r in data["decisions"].items():
            if r["verdict"] == "rename":
                self.assertEqual(nodes[i]["label"]["en"], r["value"])
            if r["verdict"] in ("move", "keep separate"):
                expected = r["value"]
                if i == "TGN-80b1651475":
                    self.assertEqual(data["decisions"][expected]["verdict"], "remove")
                    expected = "NAV-fill-food-and-distribution"
                self.assertEqual(parents[i], expected)
            if r["verdict"] in ("remove", "merge", "drop"):
                self.assertNotIn(i, parents)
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
