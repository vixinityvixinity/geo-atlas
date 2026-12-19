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
        self.assertEqual(sum("commons source missing" in e for e in errors), 5)  # someone else's SVG is overlaid too, so it needs file_sha1
    def test_third_party_svg_and_gif_are_overlaid(self):
        own = self.lists[0]
        self.assertFalse(L.overlaid(own, L.ROOT / own["file"]))
        self.assertTrue(L.overlaid(dict(own, source={"origin": "textbook"}), L.ROOT / own["file"]))
        self.assertTrue(L.raster(L.Path("x.gif")))
        w, h = L.image_size(L.ROOT / own["file"])
        self.assertTrue(w > 0 and h > 0)
    def test_tagging_idempotent_source_and_counts(self):
        d = self.lists[1]
        svg = (L.ROOT / d["file"]).read_text("utf-8")
        out = L.tag_svg(svg, d["parts"])
        self.assertEqual(out.count('data-part="cut-bank"'), 3)
        self.assertEqual(L.texts_in(out), L.texts_in(svg))
    def overlay(self):
        return next(d for d in self.lists if d["diagram"] == "VIS-P008")
    def test_third_party_image_must_stay_unmodified(self):
        bad = copy.deepcopy(self.overlay()); bad["source"]["file_sha1"] = "0" * 40
        errors, _ = L.validate([bad], self.core)
        self.assertTrue(any("unmodified" in e for e in errors))
        bad = copy.deepcopy(self.overlay()); bad["parts"][0]["region"] = {"svg_text": ["Precipitation"]}
        self.assertTrue(any("use norm_polygon" in e for e in L.validate([bad], self.core)[0]))
    def test_overlay_has_one_region_per_live_part(self):
        d = self.overlay(); w, h = L.image_size(L.ROOT / d["file"])
        self.assertEqual((w, h), (860, 589))
        svg = L.overlay_svg(d, w, h, "x.png", "alt")
        self.assertEqual(svg.count('class="part'), sum(L.live(p) for p in d["parts"]))
        self.assertEqual(svg.count("<image "), 1)
        self.assertIn('data-part="condensation" data-concept="G000756"', svg)
if __name__ == "__main__": unittest.main()
