"""Converter tests: no GPU, no model. python -m unittest test_extract_local"""
import unittest

import extract_local as e

CORE = {"concepts": [{"id": "G000001", "label": {"en": "Tourism", "th": "การท่องเที่ยว"}, "aliases": []}]}
PAGE = {"lines": [{"n": 1, "text": "การท่องเที่ยว มีหลายแบบ ใน ค.ศ. 2018"}]}
LINEMAP = {"7": ["HUM-01-p0001", 1]}


def records(answer):
    return e.to_records("HUM-01-p0001", answer, PAGE, LINEMAP, CORE, {"entries": []}, [])


class Convert(unittest.TestCase):
    def test_figure_description_is_not_source_text(self):
        self.assertEqual(e.lines_of("ก ข\n<figure>\nmade up\n</figure>\nค"), ["ก ข", "ค"])

    def test_cites_packet_lines_and_resolves_names_to_ids(self):
        text, dropped = records({"items": [{"type": "fact", "lines": [1], "english": "Tourism", "thai": "",
                                            "gloss": "Has | types", "about": "tourism"}]})
        self.assertIn("I|1|fact|7|G000001|Tourism||Has ¦ types", text)
        self.assertEqual(dropped, [])

    def test_invented_lines_concepts_and_relations_are_dropped(self):
        text, dropped = records({
            "items": [{"type": "fact", "lines": [9], "english": "x", "gloss": "y"}],
            "concepts": [{"english": "Ghost", "thai": "ผีสาง"}],
            "relations": [{"from": "Tourism", "type": "includes", "to": "Ghost", "evidence": [1]}]})
        self.assertNotIn("I|", text)
        self.assertNotIn("R|", text)
        self.assertEqual(len(dropped), 3)


class NonContent(unittest.TestCase):
    def test_contents_and_reference_pages_are_recognised(self):
        from triage_flags import page_kind
        lines = lambda *t: [{"text": x} for x in t]
        self.assertEqual(page_kind(lines("สารบัญ (ต่อ)", "1.1 บทนำ 3")), "contents")
        self.assertEqual(page_kind(lines("เอกสารและสิ่งอ้างอิง", "A. 2013. B.")), "references")
        self.assertIsNone(page_kind(lines("เอกสารและสิ่งอ้างอิง 178", "ที่มา: [Online] x")))


if __name__ == "__main__":
    unittest.main()
