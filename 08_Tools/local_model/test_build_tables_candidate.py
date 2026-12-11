import unittest

import build_tables_candidate as t


def concept(parent=None, keys=()):
    return {"en": "x", "th": None, "keys": set(keys), "parent": parent, "family": False, "source": "core"}


class Known(unittest.TestCase):
    def test_candidate_entry_that_core_now_holds_is_dropped_and_its_label_kept(self):
        out = {"G1": concept(keys={"en:delta"}), "TGN-a": concept(keys={"en:river delta"}),
               "G2": concept(parent="TGN-a")}
        core = [{"id": "G1", "provisional_id": "TGN-a"}, {"id": "G2"}]
        alias = t.merge_known(out, {}, core)
        self.assertEqual(alias, {"TGN-a": "G1"})
        self.assertNotIn("TGN-a", out)
        self.assertEqual(out["G1"]["keys"], {"en:delta", "en:river delta"})
        self.assertEqual(out["G2"]["parent"], "G1")

    def test_reserved_id_in_core_maps_the_pr37_ref(self):
        out = {"G1": concept(), "TGN-b": concept(keys={"en:dune"})}
        self.assertEqual(t.merge_known(out, {"G1": "TGN-b"}, [{"id": "G1"}]), {"TGN-b": "G1"})

    def test_pending_candidate_stays(self):
        out = {"G1": concept(), "TGN-c": concept()}
        self.assertEqual(t.merge_known(out, {"G9": "TGN-c"}, [{"id": "G1"}]), {})
        self.assertIn("TGN-c", out)


class Records(unittest.TestCase):
    item = {"id": "A-x001", "label": "old", "terms": {"en": "old", "th": "เก่า"}, "gloss_en": "Old gloss 5"}

    def test_fix_replaces_gloss_and_terms_accept_keeps_them(self):
        fixed = t.final_record(self.item, {"action": "fix", "by": "sonnet", "gloss_en": "New gloss 7",
                                           "term_en": "new"})
        self.assertEqual((fixed["gloss_en"], fixed["terms"], fixed["label"]),
                         ("New gloss 7", {"en": "new", "th": "เก่า"}, "new"))
        kept = t.final_record(self.item, {"action": "accept", "by": "haiku"})
        self.assertEqual((kept["gloss_en"], kept["terms"]["en"]), ("Old gloss 5", "old"))
        self.assertEqual(self.item["terms"]["en"], "old")  # the staged record is never changed

    def test_numbered_uses_the_final_gloss(self):
        rows = [{"gloss_en": "Rivers carry sediment"}, {"gloss_en": "Delta covers 3,000 km2"}]
        self.assertEqual(len(t.numbered(rows)), 1)


class NumberReplies(unittest.TestCase):
    def test_only_a_clear_ok_passes(self):
        text = "OK|1\nX|2|scan shows 12\nU|3|blurred\nE|numbers\n"
        found = t.parse_numbers(text, {1, 2, 3, 4})
        self.assertEqual([found[n]["result"] for n in (1, 2, 3, 4)], ["match", "mismatch", "unreadable", "unchecked"])
        self.assertEqual(found[2]["detail"], "scan shows 12")

    def test_repeats_and_out_of_range_lines(self):
        found = t.parse_numbers("OK|1\nOK|1\nOK|9\nOK|2\nX|2|no\nE|numbers\n", {1, 2})
        self.assertEqual((found[1]["result"], found[2]["result"]), ("match", "unchecked"))

    def test_cut_off_reply_is_refused(self):
        with self.assertRaises(ValueError):
            t.parse_numbers("OK|1\n", {1})


class Corrections(unittest.TestCase):
    def test_self_parent_takes_the_manual_parent(self):
        decisions = {"a": {"action": "new", "ref": "TGN-1", "parent": "TGN-1", "en": "Troposphere"},
                     "b": {"action": "new", "ref": "TGN-2", "parent": "G5", "en": "Fog bank"},
                     "c": {"action": "attach", "ref": "G1"}}
        manual = {"self_parent": {"Troposphere": "G334", "Fog bank": "G9"}, "override": {"Migrant": "G47"}}
        decisions["d"] = {"action": "new", "ref": "TGN-4", "parent": "G39", "en": "Migrant"}
        self.assertEqual(t.correct(decisions, manual), ["Troposphere", "Migrant"])
        self.assertEqual(decisions["d"]["parent"], "G47")
        self.assertEqual((decisions["a"]["parent"], decisions["b"]["parent"]), ("G334", "G5"))


if __name__ == "__main__":
    unittest.main()
