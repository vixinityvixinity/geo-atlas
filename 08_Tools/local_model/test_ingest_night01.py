import unittest

import ingest_night01 as g


class Fake:
    concepts = {"T1": {"label": {"en": "Alpha", "th": None}, "type": "concept"},
                "T2": {"label": {"en": "Beta", "th": "เบตา"}, "type": "concept"}}
    categories = {}

    def ancestors(self, ref):
        return {"T1": ["G000001"], "T2": ["T1", "G000001"]}[ref]


def core():
    return {"concepts": [{"id": "G000001", "label": {"en": "Root", "th": "ราก"}}], "claims": [], "categories": [{"id": "c"}],
            "memberships": [{"concept_id": "G000001", "category_id": "c", "role": "primary"}], "navigation": [],
            "spatial_memberships": [{"concept_id": "G000001", "cluster_id": "k"}], "clusters": []}


def entry(ref):
    return {"provisional_ref": ref, "claim_id": "C-" + ref, "inventory_id": ref, "claim_sha256": "a",
            "quote_sha256": "b"}


CLAIMS = {"C-" + r: {"id": "C-" + r, "source_id": "s", "pdf_page": 1, "locator": "l", "printed_page": 1,
                     "statement": "x", "quote": "secret", "subject": {"id": "G000001"}} for r in ("T1", "T2")}


class IngestTests(unittest.TestCase):
    def run_build(self, results, d=None):
        return g.build(d or core(), Fake(), [entry("T1"), entry("T2")], CLAIMS, results, 10)

    def test_held_parent_is_skipped_and_no_quote_enters_core(self):
        new, mapping, held = self.run_build({"C-T1": {"result": "hold", "check": "science"}, "C-T2": {"result": "ok"}})
        self.assertEqual(new["navigation"], [{"parent": "G000001", "child": "G000010", "origin": "ingestion"}])
        self.assertNotIn("quote", new["claims"][0])
        self.assertEqual(new["claims"][0]["id"], "C000001")
        self.assertEqual(list(held), ["T1"])

    def test_parent_first_ids_proposed_thai_and_rerun_adds_nothing(self):
        results = {"C-T1": {"result": "ok", "th": "แอลฟา"}, "C-T2": {"result": "ok"}}
        new, mapping, _ = self.run_build(results)
        self.assertEqual([m["permanent"] for m in mapping], ["G000010", "G000011"])
        self.assertEqual(new["navigation"][1]["parent"], "G000010")
        self.assertEqual(new["concepts"][1]["label_th_status"], "claude_proposed_unverified")
        self.assertEqual(self.run_build(results, new)[1], [])

    def test_missing_thai_is_held(self):
        _, _, held = self.run_build({"C-T1": {"result": "ok", "th": ""}, "C-T2": {"result": "ok"}})
        self.assertEqual(held["T1"]["check"], "name")

    def test_parse(self):
        found = g.parse("1|OK\n2|OK|เมฆ\n3|HOLD|science|wrong\n4|MAYBE\nE|4", {1, 2, 3, 4})
        self.assertEqual([found[n]["result"] for n in sorted(found)], ["ok", "ok", "hold"])


if __name__ == "__main__":
    unittest.main()
