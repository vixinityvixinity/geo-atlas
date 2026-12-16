import json
import unittest

import combine

combine.CORE = combine.ip.ROOT / "08_Tools/fixtures/core-pre-fill"  # Core before the PR 88 fill ingestion


class Combined(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, cls.out, cls.delta, cls.mapping, cls.report = combine.combine()

    def test_ids_are_unique_and_core_is_untouched(self):
        for t in ("concepts", "relationships"):
            ids = [r["id"] for r in self.out[t]]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(self.out[t][:len(self.core[t])], self.core[t])

    def test_fishing_is_admitted_once_under_the_earlier_reservation(self):
        rows = [c for c in self.delta["concepts"] if c["provisional_id"] == "TGP-c15fe3fbda"]
        self.assertEqual([c["id"] for c in rows], ["G000167"])

    def test_doubted_links_stay_out_and_no_flagged_passage_is_evidence(self):
        links = {r["provisional_id"] for r in self.delta["relationships"]}
        self.assertFalse(links & {h["id"] for h in self.report["held"]})
        self.assertNotIn("ENR-a73a465617", links)

    def test_saved_files_are_current(self):
        saved = json.loads((combine.ING / "combined/candidate-delta.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, json.loads(json.dumps(self.delta)))


if __name__ == "__main__":
    unittest.main()
