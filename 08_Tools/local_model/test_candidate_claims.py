import unittest

import candidate_claims as k

RECORD = {"id": "X-p0001-x001", "source_id": "X-V01", "volume_id": "X-01", "pdf_page": 1, "printed_page": "3",
          "locator": "merged OCR lines X-01-p0001 1", "source_text": "ข้อความ", "gloss_en": "A cloud is vapour.",
          "kind": "concept", "label": "cloud", "terms": {"en": "cloud", "th": "เมฆ"}, "audit": [],
          "staging": {"flags": []}}


class ClaimTests(unittest.TestCase):
    def test_prefers_the_record_that_names_the_concept(self):
        other = dict(RECORD, id="X-p0001-x000", label="rain", terms={"en": "rain"})
        self.assertEqual(k.pick([other, RECORD], "Cloud", "เมฆ")["id"], RECORD["id"])

    def test_claim_shape_and_flags(self):
        claim, entry = k.draft("TGN-1", ("Cloud", "เมฆ"), RECORD, "G000029")
        self.assertEqual(claim["subject"], {"id": "G000029", "namespace": "core"})
        self.assertEqual(claim["printed_page"], 3)
        self.assertEqual(entry["flags"], ["quote_needs_scan_transcript"])
        self.assertNotIn("quote", entry)

    def test_flags_unnamed_record_and_missing_subject(self):
        _, entry = k.draft("TGN-1", ("Fog", None), RECORD, None)
        self.assertIn("record_does_not_name_concept", entry["flags"])
        self.assertIn("no_core_subject", entry["flags"])


if __name__ == "__main__":
    unittest.main()
