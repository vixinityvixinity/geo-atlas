import unittest

import build_candidate as bc


class Matching(unittest.TestCase):
    def test_labels_normalize(self):
        self.assertEqual(bc.norm_en("River Deltas (landform)"), "river delta")
        self.assertEqual(bc.norm_en("economics"), "economics")
        self.assertEqual(bc.norm_th("ดิน ดอน (delta)"), "ดินดอน")

    def test_one_two_or_no_targets(self):
        index = {"en:delta": {"G1"}, "th:ดินดอน": {"G2"}}
        record = {"label": "deltas", "terms": {"en": "delta", "th": None}}
        self.assertEqual(bc.match_one(record, index), ["G1"])
        record["terms"]["th"] = "ดินดอน"
        self.assertEqual(bc.match_one(record, index), ["G1", "G2"])
        self.assertEqual(bc.match_one({"label": "dune", "terms": {}}, index), [])


class Replies(unittest.TestCase):
    def test_parse(self):
        ids = ["a", "b", "c", "d", "e"]
        text = "1|A|7\n2|N|7|process|Longshore drift|\n3|A|m2\n4|S\n5|A|9\nE\n"
        out, problems = bc.parse(text, ids, {7: "G7", 9: "NAV-x"})
        self.assertEqual(out["a"], {"action": "attach", "ref": "G7"})
        self.assertEqual(out["c"]["ref"], out["b"]["ref"])
        self.assertEqual(out["d"]["action"], "source_only")
        self.assertNotIn("e", out)  # a record is never about a navigation family
        self.assertEqual(len(problems), 1)

    def test_attach_without_the_letter(self):
        out, problems = bc.parse("1|N|7|concept|Coal|\n2|m1\nE\n", ["a", "b"], {7: "G7"})
        self.assertEqual((out["b"]["action"], out["b"]["ref"]), ("attach", out["a"]["ref"]))
        self.assertEqual(problems, [])

    def test_parent_written_last_and_family_attach(self):
        out, problems = bc.parse("1|N|entity|Thematic map||7\n2|A|9\nE\n", ["a", "b"], {7: "G7", 9: "NAV-x"},
                                 {"NAV-x": "G1"})
        self.assertEqual((out["a"]["parent"], out["a"]["en"], out["b"]["ref"]), ("G7", "Thematic map", "G1"))
        self.assertEqual(problems, [])

    def test_cut_off_reply_is_refused(self):
        with self.assertRaises(ValueError):
            bc.parse("1|S\n", ["a"], {})


if __name__ == "__main__":
    unittest.main()
