import copy
import unittest

import taxonomy as T

T.CORE_DIR = T.ROOT / "08_Tools/fixtures/core-pre-fill"  # Core before the PR 88 fill ingestion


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

    def test_contested_concept_keeps_every_membership_and_a_note(self):
        nodes, primary, extra = self.apply(self.overlay)
        noted = [i for i in nodes if "classification_note" in nodes[i]]
        self.assertEqual(len(noted), len(self.overlay["classification_notes"]))
        for i in noted:
            parents = {v["parent"] for v in nodes[i]["classification_note"]["views"]}
            self.assertGreaterEqual(len(parents), 2)
            self.assertIn(primary[i], parents)
            self.assertLessEqual(parents - {primary[i]}, extra[i])

    def test_incomplete_note_is_rejected(self):
        for message, break_note in [
                ("two or more", lambda n: n["views"].pop()),
                ("invalid source", lambda n: n["views"][0].update(source={"title": "x", "url": "ftp://x"})),
                ("English and Thai", lambda n: n["summary"].update(th=""))]:
            bad = copy.deepcopy(self.overlay)
            break_note(bad["classification_notes"][0])
            with self.assertRaisesRegex(ValueError, message):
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

    def test_split_headings_stay_within_limit(self):
        import collections
        _, primary, _ = self.apply(self.overlay)
        kids = collections.Counter(primary.values())
        for name in ("Endogenic hazards and processes", "Development", "Agricultural geography", "Integrated geography"):
            node = next(i for i, c in self.apply(self.overlay)[0].items() if c["label"]["en"] == name)
            self.assertLessEqual(kids[node], 10, name)

    def test_split_spec_is_applied(self):
        self.assertEqual(__import__("split_headings").apply()[1], self.overlay)

    def test_folds_are_applied_and_keep_their_ids_as_aliases(self):
        import fold_concepts as F
        spec = F.rd(F.SPEC)
        ids = {c["id"] for c in self.core["concepts"]}
        aliases = {(a["namespace"], a["legacy_id"]): a["concept_id"] for a in self.core["id_aliases"]}
        self.assertEqual(spec["folds"], [])  # nothing in Core meets the strict rule (owner review 2026-12-11)
        for g in spec["folds"]:
            self.assertIn(g["parent"], ids)
            for cid in g["children"]:
                self.assertNotIn(cid, ids)
                self.assertEqual(aliases[(F.NS, cid)], g["parent"])
        files = {n: self.core[n] for n in ("concepts", "id_aliases", "navigation", "memberships", "spatial_memberships", "relationships")}
        self.assertEqual(F.fold(files, spec), files)  # idempotent

    def test_no_parent_over_ten_children(self):
        import collections
        _, primary, _ = self.apply(self.overlay)
        self.assertLessEqual(max(collections.Counter(primary.values()).values()), 10)

    def test_committed_outputs_are_current(self):
        for name, text in T.audit_outputs().items():
            self.assertEqual((T.TAX / name).read_text(encoding="utf-8"), text, name)


if __name__ == "__main__":
    unittest.main()
