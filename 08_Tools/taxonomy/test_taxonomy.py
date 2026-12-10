import copy
import unittest

import taxonomy as T


class TaxonomyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, cls.delta, cls.p2g = T.dataset()
        cls.overlay = T.load(T.TAX / "overlay.json")

    def apply(self, overlay):
        return T.apply_overlay(self.core, self.delta, self.p2g, overlay)

    def test_every_concept_kept_and_reaches_a_branch_root(self):
        nodes, primary, _ = self.apply(self.overlay)
        for c in self.core["concepts"] + self.delta["concepts"]:
            self.assertIn(c["id"], nodes)
            self.assertIn(T.path_up(primary, c["id"])[-1], T.BRANCH_ROOTS)

    def test_inputs_are_not_modified(self):
        before = copy.deepcopy((self.core, self.delta))
        self.apply(self.overlay)
        self.assertEqual(before, (self.core, self.delta))

    def test_stale_type_override_is_rejected(self):
        bad = copy.deepcopy(self.overlay)
        bad["type_overrides"][0]["from"] = "process"
        with self.assertRaisesRegex(ValueError, "type override"):
            self.apply(bad)

    def test_cycle_is_rejected(self):
        bad = copy.deepcopy(self.overlay)
        bad["moves"].append({"ref": "G000046", "label": "Tourism geography", "parent": "NAV-tou-types"})
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.apply(bad)

    def test_single_child_category_is_rejected(self):
        bad = copy.deepcopy(self.overlay)
        bad["categories"].append({"id": "NAV-x", "label": {"en": "X family", "th": "ก"}, "parent": "G000046"})
        with self.assertRaisesRegex(ValueError, "fewer than two"):
            self.apply(bad)

    def test_committed_outputs_are_current(self):
        for name, text in T.audit_outputs().items():
            self.assertEqual((T.TAX / name).read_text(encoding="utf-8"), text, name)


if __name__ == "__main__":
    unittest.main()
