import hashlib, json, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "03_Atlas_Core/data"
class AppliedReview(unittest.TestCase):
    def setUp(self):
        self.review = json.loads((ROOT / "03_Atlas_Core/review/independent-claim-review-codex.json").read_text(encoding="utf-8"))
        self.claims = {c["id"]: c for c in json.loads((D / "claims.json").read_text(encoding="utf-8"))}
        self.findings = {f["id"]: f for f in json.loads((D / "scientific_findings.json").read_text(encoding="utf-8"))}
    def test_every_wrong_or_corrected_claim_is_demoted_and_linked(self):
        n = 0
        for r in self.review["claims"]:
            c = self.claims[r["id"]]
            if r["verdict"] in ("corrected", "wrong"):
                n += 1
                self.assertEqual(c["graph_policy"], "source_record_only")
                self.assertEqual(c["status"], "corrected" if r["verdict"] == "corrected" else "flagged")
                self.assertEqual(hashlib.sha256(c["statement"].encode()).hexdigest(), r["statement_sha256"])  # textbook text untouched
                f = self.findings[c["scientific_review"]["finding"]]
                self.assertEqual(f["corrects_claim"], c["id"]); self.assertEqual(f["evidence"], c["evidence"])
                self.assertTrue(f["scientific_sources"])
            else:  # supported and unsure stay as they were
                self.assertNotIn("scientific_review", c); self.assertEqual(c["graph_policy"], "audited" if c["status"] == "verified" else c["graph_policy"])
        self.assertEqual(n, 171)
    def test_corrected_findings_keep_the_earlier_wording(self):
        for r in self.review["scientific_findings"]:
            if r["verdict"] == "corrected":
                f = self.findings[r["id"]]
                self.assertEqual(hashlib.sha256(f["superseded_statement"].encode()).hexdigest(), r["statement_sha256"])
    def test_idempotent(self):
        import sys; sys.path.insert(0, str(Path(__file__).parent))
        import apply_independent_review as a
        code, stats = a.run(check=True)
        self.assertEqual((code, stats["claims_demoted"], stats["findings_added"], stats["findings_reworded"]), (0, 0, 0, 0))
if __name__ == "__main__": unittest.main()
