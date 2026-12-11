import unittest

import table_review as t


def record(n, page="PHYS-01-p0001", gloss="Altitude 705 km"):
    return {"id": f"{page}-x{n:03d}", "page_id": page, "item_type": "fact", "gloss_en": gloss,
            "terms": {"en": "altitude", "th": None}, "staging": {"flags": []}}


class TableReviewTest(unittest.TestCase):
    def test_parse_leaves_out_what_it_cannot_trust(self):
        text = ("OK|1\nF|2|g=New gloss|ev=table says 705\nF|3|bare gloss|ev=x\nF|4|g=no evidence\n"
                "R|5|index entry\nOK|6\nU|6|blurred\nOK|99\nE|records\n")
        found = t.parse(text, 7)
        self.assertEqual(sorted(found), [1, 2, 5])
        self.assertEqual(found[2], {"code": "F", "g": "New gloss", "ev": "table says 705"})

    def test_decide_needs_sonnet_for_a_haiku_doubt(self):
        item = record(1)
        doubt = {item["id"]: {"code": "F", "g": "x", "ev": "y"}}
        self.assertEqual(t.decide(item, {}, doubt, {})["action"], "unresolved")
        fixed = t.decide(item, {}, doubt, {item["id"]: {"code": "F", "g": "z", "ev": "scan"}})
        self.assertEqual((fixed["action"], fixed["by"], fixed["gloss_en"]), ("fix", "sonnet", "z"))
        self.assertEqual(t.decide(item, {item["id"]: "index"}, doubt, {})["by"], "rule")
        self.assertEqual(t.decide(item, {}, {item["id"]: {"code": "OK"}}, {}), {"action": "accept", "by": "haiku"})

    def test_reply_name_follows_the_records(self):
        one = t.batches([record(1), record(2)], 5)[0]
        two = t.batches([record(1), record(2, gloss="Altitude 830 km")], 5)[0]
        self.assertNotEqual(t.reply_path(t.api.HAIKU, one, t.WORK), t.reply_path(t.api.HAIKU, two, t.WORK))
        self.assertTrue(t.reply_path(t.api.SONNET, one, t.WORK).name.startswith("sonnet-"))

    def test_altered_number_differs(self):
        self.assertEqual(t.alter("Altitude 705 km"), "Altitude 708 km")
        self.assertIsNone(t.alter("no number"))


if __name__ == "__main__":
    unittest.main()
