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
    def _lists(self):
        import json
        return [json.loads(p.read_text("utf-8")) for p in sorted((Path(__file__).parents[2] / "03_Atlas_Core/visuals/links").glob("VIS-*.json"))]
    def test_every_accepted_part_has_a_role(self):  # a new label cannot attach a diagram to a concept without a deliberate role
        for d in self._lists():
            for p in d["parts"]:
                if p["status"] == "accepted" and p.get("concept"):
                    self.assertIn(p.get("role"), ("subject", "mention"), f'{d["diagram"]}/{p["part"]}')
    def test_validator_rejects_missing_role_and_unconnected_subject(self):
        import copy
        L = importlib.util.module_from_spec(importlib.util.spec_from_file_location("links", Path(__file__).parent / "links.py")); 
        spec2 = importlib.util.spec_from_file_location("links", Path(__file__).parent / "links.py"); L = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(L)
        lists, core = L.load_lists(), L.load_core()
        base = next(d for d in lists if d["diagram"] == "VIS-A018")  # Equator was once a stray label on the plate map
        d = copy.deepcopy(base); next(p for p in d["parts"] if p["concept"] == "G000771")["role"] = "subject"
        errs, _ = L.validate([d], core)
        self.assertTrue(any("unconnected" in e for e in errs), errs)
        d = copy.deepcopy(base); next(p for p in d["parts"] if p["concept"] == "G000771").pop("role")
        errs, _ = L.validate([d], core)
        self.assertTrue(any("needs role" in e for e in errs), errs)
    def test_mention_part_does_not_list_diagram(self):
        import json
        rev = json.loads((Path(__file__).parents[2] / "03_Atlas_Core/visuals/links/reverse_index.json").read_text("utf-8"))
        self.assertNotIn("VIS-A022", [r["diagram"] for r in rev.get("G001023", [])])  # Elevation is only an axis label there
    def test_reviewed_outlier_still_listed(self):  # Volcano is legitimately on the atoll figure but outside its cluster
        v = next(d for d in self._lists() if d["diagram"] == "VIS-A031")
        self.assertTrue(any(p.get("reviewed") and p["role"] == "subject" and p["concept"] == "G001008" for p in v["parts"]))

if __name__ == "__main__": unittest.main()
