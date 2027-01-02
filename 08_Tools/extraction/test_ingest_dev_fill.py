import unittest

import ingest_dev_fill as d


class DevFill(unittest.TestCase):
    def setUp(self):
        self.core = {k: d.lf.load(d.lf.DATA / f) for k, f in d.lf.load(d.lf.DATA / "manifest.json")["files"].items()}
        self.by = {c["label"]["en"]: c for c in self.core["concepts"]}

    def test_ingested_once(self):
        new = [c for c in self.core["concepts"] if c.get("record_origin") == d.ORIGIN]
        self.assertEqual(len(new), 36)
        self.assertTrue(all(c["provisional"] and c["description_findings"] for c in new))
        with self.assertRaises(SystemExit):
            d.build()

    def test_fixes(self):
        label = {c["id"]: c["label"]["en"] for c in self.core["concepts"]}
        links = {(label[r["from"]], r["type"], label[r["to"]]) for r in self.core["relationships"]}
        self.assertIn(("Dual-sector model", "exemplifies", "Development"), links)
        self.assertNotIn(("Development", "exemplifies", "Dual-sector model"), links)
        self.assertIn(("Free trade", "contrasts_with", "Protectionism"), links)
        self.assertNotIn("World index of happiness", self.by["Human Poverty Index"]["aliases"])
        self.assertNotIn("predatory state", self.by["Developmental state"]["aliases"])
        heads = {h["label"]["en"]: h["members"] for h in self.core["headings"]}
        for name, spec in d.MOVES.items():
            heading = d.HEADINGS[spec[2:]][0] if spec.startswith("N:") else spec[2:]
            self.assertIn(self.by[name]["id"], heads[heading], name)


if __name__ == "__main__":
    unittest.main()
