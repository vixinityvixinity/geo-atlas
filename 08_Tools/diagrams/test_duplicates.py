import copy
import unittest

import duplicates as D


class Duplicates(unittest.TestCase):
    def setUp(self):
        self.lists, self.titles = D.load()

    def get(self, lists, vid):
        return next(d for d in lists if d["diagram"] == vid)

    def test_committed_diagrams_have_no_unresolved_pair(self):
        self.assertEqual(D.check(self.lists, self.titles)[0], [])

    def test_colour_and_grayscale_copy_is_caught_by_pixels_alone(self):
        a, b = (D.features(self.get(self.lists, v), "") for v in ("VIS-A042", "VIS-A043"))
        a["names"], b["names"] = set(), set()
        self.assertIn("near-identical image", D.why_same(a, b))

    def test_unmarked_copy_fails(self):
        lists = copy.deepcopy(self.lists)
        del self.get(lists, "VIS-A043")["retired"]
        self.assertTrue(any("VIS-A042 and VIS-A043" in e for e in D.check(lists, self.titles)[0]))

    def test_retiring_may_not_drop_a_concept(self):
        lists = copy.deepcopy(self.lists)
        parts = self.get(lists, "VIS-A042")["parts"]
        parts[:] = [p for p in parts if p["concept"] != "G000563"]  # Groundwater, which the retired copy also lists
        kept = D.subjects(self.get(lists, "VIS-A042"))
        self.assertLess(len(kept), len(D.subjects(self.get(self.lists, "VIS-A042"))))
        self.assertTrue(any("carry them over" in e for e in D.check(lists, self.titles)[0]))

    def test_suffixes(self):
        self.assertEqual(D.name_key("Soil_Salinization_Color"), D.name_key("Soil Salinization Grayscale"))
        self.assertEqual(D.name_key("Wind_turbine_diagram-gu"), D.name_key("Wind turbine diagram"))
        self.assertNotEqual(D.name_key("Shield volcano 2"), D.name_key("Shield volcano"))



class EnglishLabels(unittest.TestCase):
    def test_foreign_scripts_only(self):
        import links
        self.assertTrue(links.foreign("પવન"))
        self.assertFalse(links.foreign("δ18O in µm, Zürich"))

    def test_turbine_overlay_carries_english_over_the_untouched_file(self):
        import json
        import links
        d = json.loads((links.LINKS / "VIS-A048.json").read_text("utf-8"))
        svg = links.overlay_svg(d, 320, 339, "x.svg", "alt")
        self.assertIn(">Gearbox</text>", svg)
        self.assertEqual(links.validate([d], links.load_core())[0], [])


if __name__ == "__main__":
    unittest.main()
