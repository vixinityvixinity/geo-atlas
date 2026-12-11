import unittest

import scan_check as s


def claim(n, locator):
    return {"id": f"ENRC-HUM-01-p0001-x{n:03d}", "locator": locator}


class ScanCheckTests(unittest.TestCase):
    def test_cross_page_locator_shows_both_pages(self):
        c = claim(1, "HUM-02-p0063 92; HUM-02-p0064 2,3")
        self.assertEqual(s.pages_of(c), ["HUM-02-p0063", "HUM-02-p0064"])

    def test_batches_keep_every_claim_within_the_page_limit(self):
        claims = [claim(n, f"merged OCR lines HUM-01-p{n // 2:04d} 1") for n in range(1, 40)]
        plan = s.batches(claims, size=4)
        self.assertTrue(all(len(pages) <= 4 for pages, _ in plan))
        self.assertEqual(sorted(n for _, rows in plan for n, _ in rows), list(range(1, 40)))

    def test_parse_ignores_unknown_and_repeated_lines(self):
        found = s.parse("1|exact|yes\n2|differs|partly|a|b\n2|exact|yes\n9|exact|yes\n3|good|yes\nE|3", {1, 2, 3})
        self.assertEqual(sorted(found), [1, 2])
        self.assertEqual(found[2], {"match": "differs", "support": "partly", "note": "a|b"})

    def test_parse_accepts_a_repeated_pages_column(self):
        found = s.parse("7|HUM-02-p0070|exact|yes\n8|HUM-02-p0070|differs|missing support", {7, 8})
        self.assertEqual(found, {7: {"match": "exact", "support": "yes", "note": ""}})


if __name__ == "__main__":
    unittest.main()
