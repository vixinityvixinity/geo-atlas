import json
import unittest

import ingest_resource_fill as r


class ResourceFill(unittest.TestCase):
    def setUp(self):
        self.core = {k: r.lf.load(r.lf.DATA / f) for k, f in r.lf.load(r.lf.DATA / "manifest.json")["files"].items()}

    def test_ingested_once(self):
        new = [c for c in self.core["concepts"] if c.get("record_origin") == r.ORIGIN]
        self.assertEqual(len(new), 51)
        self.assertIn("Coal", {c["label"]["en"] for c in new})
        self.assertTrue(all(c["provisional"] and c["findings"] for c in new))
        with self.assertRaises(SystemExit):
            r.build()

    def test_free_fixes(self):
        rels = {x["id"]: x for x in self.core["relationships"]}
        self.assertFalse(set(r.REMOVE) & set(rels))
        label = {c["id"]: c["label"]["en"] for c in self.core["concepts"]}
        self.assertEqual(label[rels["R000824"]["from"]], "Crude oil")
        aliases = {c["label"]["en"]: c["aliases"] for c in self.core["concepts"]}
        for name, alias in r.ALIASES.items():
            self.assertIn(alias, aliases[name])


if __name__ == "__main__":
    unittest.main()
