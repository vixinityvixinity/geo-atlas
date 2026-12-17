import json, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import apply_descriptions as a
import compose

class T(unittest.TestCase):
    def test_core_matches_proposals(self):
        out, _ = a.build()
        core = {c["id"]: c for c in json.loads(a.CONC.read_text(encoding="utf-8"))}
        self.assertEqual({k for k, c in core.items() if "description" in c and not c["description"]["status"].endswith("_provisional")}, set(out))
        for k, d in out.items():
            self.assertEqual(core[k]["description"], d)
            used = {s for x in d["sentences"] for s in x["sources"]}
            self.assertTrue(used and used <= set(d["sources"]))
            self.assertNotIn("th", d)
    def test_composed_match_selections(self):
        _, fill, _ = compose.targets()
        stored = {c["id"]: c["description_findings"] for c in fill if "description_findings" in c}
        self.assertEqual(stored, compose.build(fill))
if __name__ == "__main__":
    unittest.main()
