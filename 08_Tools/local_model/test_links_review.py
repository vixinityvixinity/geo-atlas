import unittest
import links_review as L


class T(unittest.TestCase):
    def test_parse(self):
        r = L.parse("1|V|D|m\n2|T|drives|E|l\n3|S|N|m\n4|H|vague\n5|X|wrong\nbad\n6|V|Q|m\nE|links\n")
        self.assertEqual(r[1], {"verdict": "V", "rel": "D", "conf": "m"})
        self.assertEqual(r[2]["newtype"], "drives")
        self.assertEqual(r[3]["verdict"], "S")
        self.assertEqual(r[4]["note"], "vague")
        self.assertNotIn(6, r)

    def test_level(self):
        p = {"source": "G1", "target": "G2"}
        pages = {"G1": {("A", 1)}, "G2": {("A", 1)}}
        self.assertEqual(L.level(0, p, pages, "D"), 4)
        self.assertEqual(L.level(0, p, pages, "E"), 3)
        self.assertEqual(L.level(0, p, pages, "N"), 2)
        self.assertEqual(L.level(0, p, {}, "N"), 1)

    def test_deterministic_check_all_proposals(self):
        out = L.check()
        self.assertEqual(len(out), 857)


if __name__ == "__main__":
    unittest.main()
