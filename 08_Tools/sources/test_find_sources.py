"""Offline tests (no network, no API): python -B 08_Tools/sources/test_find_sources.py"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_sources as F  # noqa: E402

SENTENCE = "Brackish water is water with a salinity between that of seawater and fresh water."
PAGE = "<html><body><p>%s</p></body></html>" % SENTENCE
ITEM = {"concept": "G1", "label": "Brackish water", "finding": "F1", "statement": "Brackish water is in between."}


def reader(url):
    return PAGE, F.paragraphs(PAGE)


def usage(searches=0):
    return NS(input_tokens=1000, output_tokens=100, server_tool_use=NS(web_search_requests=searches))


class FakeClient:
    def __init__(self, urls, verdict):
        self.urls, self.verdict, self.messages = urls, verdict, self

    def create(self, **kw):
        if kw.get("tools"):
            hits = [NS(url=u) for u in self.urls]
            return NS(usage=usage(1), stop_reason="end_turn",
                      content=[NS(type="web_search_tool_result", content=hits)])
        return NS(usage=usage(), stop_reason="end_turn",
                  content=[NS(type="text", text=json.dumps(self.verdict))])


class Tests(unittest.TestCase):
    def test_licence_and_credibility(self):
        cc = '<a href="https://creativecommons.org/licenses/by/4.0/">x</a>'
        nc = '<a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">x</a>'
        self.assertEqual(F.licence_class("https://bio.libretexts.org/a", cc), "open_licence")
        self.assertEqual(F.licence_class("https://bio.libretexts.org/a", nc), "link_only")
        self.assertEqual(F.licence_class("https://water.usgs.gov/a", ""), "us_government")
        self.assertEqual(F.licence_class("https://www.nzpam.govt.nz/a", ""), "official_check_licence")
        self.assertTrue(F.credible("https://water.usgs.gov/a", ""))
        self.assertFalse(F.credible("https://someblog.com/a", cc))
        self.assertFalse(F.credible("https://en.wikipedia.org/a", ""))
        self.assertFalse(F.credible("https://www.ebsco.com/a", ""))

    def test_text_outside_paragraph_tags_is_read(self):
        page = "<div>%s</div><nav><div>Menu menu menu menu menu menu menu menu menu menu</div></nav>" % SENTENCE
        self.assertEqual(F.paragraphs(page), [SENTENCE])

    def test_selection(self):
        wiki = [{"url": "https://en.wikipedia.org/x"}]
        findings = [{"id": "F1", "subject": "A", "statement": "s", "scientific_sources": wiki},
                    {"id": "F2", "subject": "B", "statement": "s", "scientific_sources": wiki},
                    {"id": "F3", "subject": "B", "statement": "s", "scientific_sources": [{"url": "https://a.gov"}]},
                    {"id": "F4", "subject": "C", "statement": "s", "scientific_sources": wiki}]
        claims = [{"subject": "C", "evidence": [{"source_id": "PHY"}]}]
        concepts = [{"id": k, "label": {"en": k}} for k in "ABC"]
        self.assertEqual([x["concept"] for x in F.wikipedia_only(findings, claims, concepts)], ["A"])

    def test_match_needs_verbatim_quote_and_stores_it_only_when_reusable(self):
        found = [{"url": "https://water.usgs.gov/a", "class": "us_government", "text": SENTENCE}]
        ok = F.result(ITEM, found, {"source": 1, "quote": SENTENCE, "support": "full"})
        self.assertEqual((ok["status"], ok["quote"]), ("full", SENTENCE))
        bad = F.result(ITEM, found, {"source": 1, "quote": "Brackish water is always very salty indeed.",
                                     "support": "full"})
        self.assertEqual(bad["status"], "quote_not_found")
        found[0]["class"] = "link_only"
        self.assertNotIn("quote", F.result(ITEM, found, {"source": 1, "quote": SENTENCE, "support": "full"}))
        self.assertEqual(F.result(ITEM, found, {"source": 7})["status"], "none")

    def test_run_counts_search_fee_and_resumes(self):
        client = FakeClient(["https://water.usgs.gov/a"], {"source": 1, "quote": SENTENCE, "support": "full"})
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            F.run(client, [ITEM], out, cap=1.0, workers=1, reader=reader)
            spent = sum(r["cost"] for r in F.rows(out / "usage.jsonl"))
            self.assertAlmostEqual(spent, 0.01 + 0.00015 + 0.003)
            F.run(client, [ITEM], out, cap=1.0, workers=1, reader=reader)
            self.assertEqual(len(F.rows(out / "results.jsonl")), 1)
            self.assertIn("Checked 1 of 1", (out / "report.md").read_text(encoding="utf-8"))

    def test_cap_stops_before_spending(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            F.run(FakeClient([], {}), [ITEM], out, cap=F.RESERVE / 2, workers=1, reader=reader)
            self.assertEqual(F.rows(out / "usage.jsonl"), [])


if __name__ == "__main__":
    unittest.main()
