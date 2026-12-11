"""Pure parts of settle_held: no model calls, no files."""
import unittest

import settle_held as s


class SettleTest(unittest.TestCase):
    def test_group_uses_check_or_mechanical_reason(self):
        self.assertEqual(s.group({"check": "science", "reason": "x"}), "science")
        self.assertEqual(s.group({"reason": "corrected quote too far from the OCR quote"}), "quote_far")
        self.assertEqual(s.group({"reason": "no valid place"}), "place_invalid")

    def test_holds_are_the_93_of_the_record(self):
        held = s.holds()
        self.assertEqual(len(held), 93)
        self.assertEqual(sum(1 for r in held.values() if r.get("check") == "duplicate"), 2)


if __name__ == "__main__":
    unittest.main()
