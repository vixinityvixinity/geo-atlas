import unittest

import ingest_hazard_fill as h


class HazardFill(unittest.TestCase):
    def setUp(self):
        self.core = {k: h.lf.load(h.lf.DATA / f) for k, f in h.lf.load(h.lf.DATA / "manifest.json")["files"].items()}
        self.by = {c["label"]["en"]: c for c in self.core["concepts"]}

    def test_ingested_once(self):
        new = [c for c in self.core["concepts"] if c.get("record_origin") == h.ORIGIN]
        self.assertEqual(len(new), 28)
        self.assertTrue(all(c["provisional"] and c["description_findings"] for c in new))
        with self.assertRaises(SystemExit):
            h.build()

    def test_tree_and_search_names(self):
        up = {n["child"]: n["parent"] for n in self.core["navigation"]}
        for parent, children in h.TREE.items():
            for child in children:
                self.assertEqual(up[self.by[child]["id"]], self.by[parent]["id"], child)
        self.assertIn("extratropical storm", self.by["Extratropical cyclone"]["aliases"])
        self.assertNotIn("rockfalls", self.by["Landslide"]["aliases"])
        self.assertNotIn("description", self.by["Biological hazard"])


if __name__ == "__main__":
    unittest.main()
