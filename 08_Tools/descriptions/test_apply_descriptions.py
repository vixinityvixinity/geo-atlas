import json, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import apply_descriptions as a
import compose

class T(unittest.TestCase):
    def test_core_matches_proposals(self):
        out, _ = a.build()
        core = {c["id"]: c for c in json.loads(a.CONC.read_text(encoding="utf-8"))}
        self.assertEqual({k for k, c in core.items() if c.get("description", {}).get("status") == "model_drafted_source_checked"}, set(out))
        for k, d in out.items():
            self.assertEqual(core[k]["description"], d)
            used = {s for x in d["sentences"] for s in x["sources"]}
            self.assertTrue(used and used <= set(d["sources"]))
            self.assertNotIn("th", d)
    def test_composed_match_selections(self):
        concepts, fill, findings = compose.targets()
        out = compose.build(fill, findings)
        self.assertEqual({c["id"]: c["description"] for c in fill if "description" in c}, out)
if __name__ == "__main__":
    unittest.main()
