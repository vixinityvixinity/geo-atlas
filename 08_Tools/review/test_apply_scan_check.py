import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "03_Atlas_Core/data"
sys.path.insert(0, str(Path(__file__).parent))
class ScanCheck(unittest.TestCase):
    def setUp(self):
        self.scan = json.loads((ROOT / "03_Atlas_Core/review/unsure-scan-check-claude.json").read_text(encoding="utf-8"))
        self.claims = {c["id"]: c for c in json.loads((D / "claims.json").read_text(encoding="utf-8"))}
        self.findings = {f["id"]: f for f in json.loads((D / "scientific_findings.json").read_text(encoding="utf-8"))}
    def test_verdicts_applied(self):
        for r in self.scan["claims"]:
            c = self.claims[r["id"]]
            if r["verdict"] == "unsure": self.assertNotIn("scan_check", c)
            else: self.assertEqual(c["scan_check"]["verdict"], r["verdict"])
            if r["verdict"] == "corrected":
                self.assertEqual(c["graph_policy"], "source_record_only")
                f = self.findings["FND-" + r["id"]]
                self.assertEqual((f["corrects_claim"], f["statement"]), (r["id"], r["corrected_statement"]))
    def test_idempotent(self):
        import apply_scan_check as a
        st = a.run(check=True)
        self.assertEqual((st["demoted"], st["findings_added"], st["supported_marked"]), (0, 0, 0))
if __name__ == "__main__": unittest.main()
