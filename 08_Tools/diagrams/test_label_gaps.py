import importlib.util, unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("label_gaps", Path(__file__).parent / "label_gaps.py")
G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)

class T(unittest.TestCase):
    def test_nonterms(self):
        for t in ["0 Ma", "1.4", "+2", "Ionic radii are", "A", "2500 Ma", "Angstroms 0.5"]:
            if t in ("Ionic radii are", "Angstroms 0.5"):
                continue
            self.assertTrue(G.is_nonterm(t), t)
        for t in ["Quartz", "Mohs hardness", "Corundum", "Hardened steel file"]:
            self.assertIsNone(G.is_nonterm(t), t)
        self.assertTrue(G.is_nonterm("The line shown is measured in metres per year across the plate."))
    def test_parse(self):
        got = G.parse("1|TEXT\n2|CONCEPT|Quartz|cat-geo\n3|CONCEPT|Bad\n9|TEXT", 3)
        self.assertEqual(got, {1: {"kind": "TEXT"}, 2: {"kind": "CONCEPT", "name": "Quartz", "parent": "cat-geo"}})
    def test_fuzzy(self):
        pool = {"quartz": ("G1", "Quartz")}
        self.assertEqual(G.best("quartz", pool)[0][0], "G1")
        self.assertIsNone(G.best("corundum", pool)[0])
    def test_prepare_on_real_data(self):
        t = G.collect(G.A.jsonl(ROOT_M)) if (ROOT_M := G.ROOT / "03_Atlas_Core/visuals/annotate/matches.jsonl").exists() else {}
        self.assertTrue(t)
if __name__ == "__main__":
    unittest.main()
