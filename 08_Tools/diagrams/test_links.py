import importlib.util, copy, unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("links", Path(__file__).parent / "links.py")
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

class T(unittest.TestCase):
    def setUp(self):
        self.lists, self.core = L.load_lists(), L.load_core()
    def test_pilots_valid(self):
        errors, _ = L.validate(self.lists, self.core)
        self.assertEqual(errors, [])
    def test_detects_bad_concept_and_missing_text(self):
        bad = copy.deepcopy(self.lists[0])
        bad["parts"][0]["concept"] = "G999999"
        bad["parts"][1]["region"] = {"svg_text": ["nope"]}
        errors, _ = L.validate([bad], self.core)
        self.assertTrue(any("G999999" in e for e in errors))
        self.assertTrue(any("nope" in e for e in errors))
    def test_commons_needs_credit(self):
        bad = copy.deepcopy(self.lists[0]); bad["source"] = {"origin": "commons"}
        errors, _ = L.validate([bad], self.core)
        self.assertEqual(sum("commons source missing" in e for e in errors), 4)
    def test_tagging_idempotent_source_and_counts(self):
        d = self.lists[1]
        svg = (L.ROOT / d["file"]).read_text("utf-8")
        out = L.tag_svg(svg, d["parts"])
        self.assertEqual(out.count('data-part="cut-bank"'), 3)
        self.assertEqual(L.texts_in(out), L.texts_in(svg))
if __name__ == "__main__": unittest.main()
