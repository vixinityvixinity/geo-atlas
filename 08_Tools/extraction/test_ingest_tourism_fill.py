import unittest

import ingest_tourism_fill as t


class TourismFill(unittest.TestCase):
    def setUp(self):
        self.core = {k: t.lf.load(t.lf.DATA / f) for k, f in t.lf.load(t.lf.DATA / "manifest.json")["files"].items()}
        self.by = {c["label"]["en"]: c for c in self.core["concepts"]}

    def test_ingested_once(self):
        new = [c for c in self.core["concepts"] if c.get("record_origin") == t.ORIGIN]
        self.assertEqual(len(new), 19)
        self.assertTrue(all(c["provisional"] and c["findings"] and c["description_findings"] for c in new))
        with self.assertRaises(SystemExit):
            t.build()

    def test_free_fixes(self):
        self.assertFalse(set(t.REMOVE_LINKS) & {r["id"] for r in self.core["relationships"]})
        for name, gone in t.REMOVE_ALIASES.items():
            self.assertFalse(set(gone) & set(self.by[name]["aliases"]), name)
        self.assertNotIn("description", self.by["Voluntourism"])
        self.assertTrue(self.by["Voluntourism"]["description_findings"])


if __name__ == "__main__":
    unittest.main()
