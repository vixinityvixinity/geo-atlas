import unittest
import backlog_audit as B


def item(lines, flags=(), agree=0.99, text="ข้อความ"):
    return {"locator": "merged OCR lines P1 " + ",".join(map(str, lines)), "source_text": text, "audit": [],
            "provenance": {"reconstruction": {"lines": [{"n": n, "page_id": "P1", "agreement": agree, "flags": list(flags)} for n in lines]}}}


class AuditItem(unittest.TestCase):
    def test_clean_when_scan_matches(self):
        self.assertEqual(B.audit_item(item([1, 2]), {"reason": "Matches the scan."}), [])

    def test_gloss_only_check_needs_transcript(self):
        self.assertEqual(B.audit_item(item([1]), {"reason": "Gloss and citation match the scan."}), ["quote_needs_scan_transcript"])

    def test_line_flag_low_agreement_and_mismatch(self):
        f = B.audit_item(item([1], flags=["numbers_differ"]), {"reason": "Matches the scan."})
        self.assertEqual(f, ["line_flag:numbers_differ"])
        self.assertIn("low_agreement", B.audit_item(item([1], agree=0.9), {"reason": "Matches the scan."}))
        it = item([1, 2]); it["locator"] = "merged OCR lines P1 1,2,3"
        self.assertIn("locator_lines_mismatch", B.audit_item(it, {"reason": "Matches the scan."}))

    def test_correction_needs_verdict(self):
        self.assertIn("needs_correction_verdict", B.audit_item(item([1]), {"reason": "Matches the scan.", "decision": "approve_source_record"}))


if __name__ == "__main__":
    unittest.main()
