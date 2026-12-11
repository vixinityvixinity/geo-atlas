"""Checks the staging split on the real night-01 run. Skipped where the run is not present."""
import unittest

import recheck_tables as r
import stage_candidates as s


@unittest.skipUnless((s.ex.RUNS / s.sc.RUN / "inventory.json").exists(), "night-01 run not present")
class StageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prose, cls.recheck, cls.dropped, cls.transcripts = s.split()

    def test_every_record_lands_in_one_place(self):
        total = sum(len(s.extract.load(s.ex.RUNS / run / "inventory.json")) for run in (s.sc.RUN, s.sc.RETRY))
        self.assertEqual(total, len(self.prose) + len(self.recheck) + len(self.dropped))
        keys = [(i["staging"]["run"], i["id"]) for i in self.prose + self.recheck]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(self.prose), len({i["id"] for i in self.prose}))

    def test_no_visual_record_among_prose(self):
        for item in self.prose:
            self.assertEqual("prose", s.sc.stratum(item))
            self.assertNotIn(item["item_type"], s.extract.VISUALS)

    def test_packet_marks_every_record(self):
        parts = s.chunks(self.prose)
        self.assertEqual(len(self.prose), sum(map(len, parts)))
        _, numbers = s.packet(parts[0], self.transcripts)
        self.assertEqual([i["id"] for i in parts[0]], list(numbers.values()))

    def test_number_judgement(self):
        self.assertEqual("numbers_missing", r.judge("42 km", "41 km")["status"])
        self.assertEqual("numbers_reread", r.judge("in 1972", "2515")["status"])


if __name__ == "__main__":
    unittest.main()
