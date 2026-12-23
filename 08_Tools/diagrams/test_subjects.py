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
if __name__ == "__main__": unittest.main()
