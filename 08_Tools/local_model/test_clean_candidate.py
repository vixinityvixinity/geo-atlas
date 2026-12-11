import unittest

import clean_candidate as cc


class CleanTest(unittest.TestCase):
    def tree(self):
        t = cc.Tree.__new__(cc.Tree)
        t.label, t.th, t.parent, t.family, t.known = {}, {}, {}, set(), {}
        t.added, t.extra, t.records = {}, {}, {}
        t.new_families, t.merged, t.demoted, t.moved, t.flags = {}, [], [], {}, []
        for ref, up in (("root", None), ("a", "root"), ("b", "root"), ("c", "b")):
            t.put(ref, ref.upper(), None, up, False)
        t.added = {r: {"evidence": [{"record": r}]} for r in "abc"}
        return t

    def test_move_never_makes_a_cycle(self):
        t = self.tree()
        self.assertFalse(t.move("b", "c"))
        self.assertEqual(t.parent["b"], "root")

    def test_merge_keeps_evidence_and_children(self):
        t = self.tree()
        t.apply("x", "D|2|1\nE", {"1": "a", "2": "b"})
        self.assertEqual(t.parent["c"], "a")
        self.assertEqual([r["record"] for r in t.added["a"]["evidence"]], ["a", "b"])

    def test_family_with_thai_written_first(self):
        t = self.tree()
        t.apply("x", "F|A1|0|ชื่อ|Group|1,2\nE", {"0": "root", "1": "a", "2": "b"})
        node = t.parent["a"]
        self.assertEqual((t.label[node], t.th[node]), ("Group", "ชื่อ"))

    def test_incomplete_reply_is_refused(self):
        with self.assertRaises(ValueError):
            self.tree().apply("x", "M|1|2", {})


if __name__ == "__main__":
    unittest.main()
