"""Pure parts of resolve_held: no model calls, no files."""
import unittest

import resolve_held as r


class ResolveTest(unittest.TestCase):
    def test_parse_keeps_valid_rows_only(self):
        text = '{"n":1,"v":"admit"}\nnoise\n{"n":2,"v":"maybe"}\n{"n":9,"v":"reject"}\n{"n":1,"v":"reject"}'
        self.assertEqual(r.parse(text, {1, 2}), {1: {"n": 1, "v": "admit"}})

    def test_trimmed_quote_passes_and_other_passage_does_not(self):
        old = "alpha beta gamma delta epsilon"
        self.assertEqual(r.kept("beta gamma", old), 1.0)
        self.assertLess(max(r.kept(old, "zzzz qqqq"), r.kept("zzzz qqqq", old)), 0.6)

    def test_numbers_read_thai_digits(self):
        self.assertEqual(r.numbers("๖,๐๐๐ and 18"), {"6000", "18"})

    def test_reparent_skips_heading_members(self):
        class Cand:
            def ancestors(self, ref):
                return ["TG-p"]
        core = {"concepts": [{"id": "G1"}, {"id": "G2", "provisional_id": "TG-p"},
                             {"id": "G3", "provisional_id": "TG-a"}, {"id": "G4", "provisional_id": "TG-b"}],
                "headings": [{"members": ["G4"]}],
                "navigation": [{"parent": "G1", "child": c, "origin": "ingestion"} for c in ("G3", "G4")]}
        self.assertEqual(r.reparent(core, Cand()), [{"child": "G3", "from": "G1", "to": "G2"}])


if __name__ == "__main__":
    unittest.main()
