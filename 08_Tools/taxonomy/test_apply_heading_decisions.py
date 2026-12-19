"""Checks the live Core after apply_heading_decisions.py: structure, limits, and that the decisions were applied."""
from collections import Counter
import unittest

import apply_heading_decisions as A


class AppliedHeadingsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dec = A.load(A.DECISIONS)
        cls.heads = {h["id"]: h for h in A.load(A.DATA / "headings.json")}
        cls.concepts = {c["id"] for c in A.load(A.DATA / "concepts.json")}

    def test_removed_headings_are_gone_and_renames_applied(self):
        for hid, r in self.dec["decisions"].items():
            if r["verdict"] == "remove":
                self.assertNotIn(hid, self.heads)
            if r["verdict"] == "rename" and hid in self.heads:
                self.assertEqual(self.heads[hid]["label"]["en"], r["value"])

    def test_every_heading_has_valid_parent_and_no_cycle(self):
        for h in self.heads.values():
            self.assertTrue(h["parent"] in self.heads or h["parent"] in self.concepts, h["id"])
            seen, x = set(), h["id"]
            while x in self.heads:
                self.assertNotIn(x, seen)
                seen.add(x)
                x = self.heads[x]["parent"]

    def test_no_parent_over_ten_and_no_thin_heading(self):
        kids = Counter(h["parent"] for h in self.heads.values())
        for h in self.heads.values():
            kids.update(h["members"])
            kids.update([h["id"]] * 0)
        count = Counter(h["parent"] for h in self.heads.values())
        for h in self.heads.values():
            for _ in h["members"]:
                count[h["id"]] += 1
        for pid, n in count.items():
            if pid in self.heads:
                self.assertGreaterEqual(n, 2, pid)
            self.assertLessEqual(n, 10, pid)

    def test_navigation_parent_is_nearest_concept(self):
        nav = {n["child"]: n["parent"] for n in A.load(A.DATA / "navigation.json")}
        for h in self.heads.values():
            x = h["parent"]
            while x in self.heads:
                x = self.heads[x]["parent"]
            for m in h["members"]:
                self.assertEqual(nav[m], x, m)

    def test_changed_headings_are_provisional(self):
        self.assertTrue(all(h["status"] == "provisional" for h in self.heads.values() if h["origin"] == "heading_review"))


if __name__ == "__main__":
    unittest.main()
