import importlib.util, unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("subjects", Path(__file__).parent / "subjects.py")
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)

class T(unittest.TestCase):
    def test_equator_not_subject_of_plate_map(self):
        g = S.Graph()
        keep, main = S.subject_cluster(g, "G000771", {"G000771", "G000596", "G000555"})  # VIS-A018: Equator, Pacific plate, Plate
        self.assertNotIn("G000771", keep)
        self.assertIn(main, ("G000596", "G000555"))
    def test_deterministic(self):
        g = S.Graph()
        self.assertEqual(S.subject_cluster(g, "G000771", {"G000596", "G000771", "G000555"}), S.subject_cluster(g, "G000771", {"G000555", "G000771", "G000596"}))
    def test_vote_needs_enough_labels(self):  # failure case: 1-2 label diagrams give meaningless scores
        g = S.Graph()
        self.assertTrue(all(v is None for v in S.vote_scores(g, {"G000771", "G000596", "G000555"}).values()))
    def test_vote_flags_wrong_section_link(self):  # Big push model (development economics) among plate-motion labels
        g = S.Graph()
        sc = S.vote_scores(g, {"G001984", "G001558", "G000395", "G000796", "G000596", "G000555"})
        self.assertLess(sc["G001984"], S.WARN_BELOW)
        self.assertGreater(sc["G001558"], 0.5)
    def test_listed_override_survives_subject_rule(self):  # Volcano is legitimately on the atoll figure but outside its cluster
        import json
        v = json.loads((Path(__file__).parents[2] / "03_Atlas_Core/visuals/links/VIS-A031.json").read_text("utf-8"))
        self.assertTrue(any(p.get("listed") and p["concept"] == "G001008" for p in v["parts"]))

if __name__ == "__main__": unittest.main()
