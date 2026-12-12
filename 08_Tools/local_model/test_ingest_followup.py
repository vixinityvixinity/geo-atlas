import json
import sys
import tempfile
import unittest
from pathlib import Path

import build_candidate as bc
import followup_paid as fp
import ingest_followup as f

sys.path.insert(0, str(bc.CORE))
from validate import validate  # noqa: E402


def core():
    return f.core_files()[2]


def claim(cid, target, record="R-p0001-x001"):
    return {"id": cid, "source_id": "HUM-V01", "pdf_page": 59, "locator": "merged OCR lines HUM-01-p0059 1",
            "printed_page": None, "quote": "ข้อความ", "statement": "s", "subject": {"id": target}, "related": None}


def entry(cid, kind, target):
    return {"claim_id": cid, "kind": kind, "target": target, "record": "R", "flags": [], "quote_sha256": "q",
            "claim_sha256": "h"}


class CutTest(unittest.TestCase):
    def test_cut_keeps_the_exact_span_and_refuses_missing_anchors(self):
        self.assertEqual(f.cut("ab cd\nef gh", ["cd", "ef"]), "cd\nef")
        self.assertEqual(f.cut("abc", None), "abc")
        with self.assertRaises(SystemExit):
            f.cut("abc", ["x", "c"])


class ExternalTest(unittest.TestCase):
    def test_quote_must_occur_verbatim_after_normalising_marks_and_spaces(self):
        page = "<html><script>x</script><p>From the earth’s surface to the  tropopause; the lowest 10–20 km</p></html>"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fp.dump(folder / "review-input.json", [
                {"ref": "A", "sources": [{"url": "u1", "locator": "l", "quote": "from the earth's surface to the tropopause; the lowest 10-20 km"}]},
                {"ref": "B", "sources": [{"url": "u1", "locator": "l", "quote": "the lowest 10-30 km"}]},
                {"ref": "C", "sources": [{"url": "u2", "locator": "l", "quote": "x"}]}])

            def opener(url):
                if url == "u2":
                    raise OSError("blocked")
                return page
            rows = fp.external(folder, opener)
        self.assertEqual([r["status"] for r in rows], ["verified", "quote_not_found", "fetch_error"])


class ReferenceTest(unittest.TestCase):
    def test_browser_check_replaces_only_a_failed_fetch_of_the_same_quote(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fp.dump(folder / "external-browser.json", {"rows": [
                {"url": "u", "quote_sha256": "a", "found": True, "page_sha256": "p", "checked": "d"},
                {"url": "u", "quote_sha256": "b", "found": False, "page_sha256": "p", "checked": "d"}]})
            fp.dump(folder / "external-check.json", [
                {"ref": "A", "url": "u", "quote_sha256": "a", "status": "fetch_error"},
                {"ref": "B", "url": "u", "quote_sha256": "b", "status": "fetch_error"},
                {"ref": "C", "url": "v", "quote_sha256": "c", "status": "verified"}])
            with mock.patch.object(f, "OUT", folder):
                checks = f.reference_checks(folder)
        self.assertEqual({r: rows[0]["status"] for r, rows in checks.items()},
                         {"A": "verified_in_browser", "B": "fetch_error", "C": "verified"})


class ParseTest(unittest.TestCase):
    def test_scan_and_review_replies(self):
        self.assertEqual(fp.parse_scan("1|exact|yes\n2|HUM-01-p0001|minor|partly|slip\nE|2", {1, 2}),
                         {1: {"match": "exact", "support": "yes", "note": ""},
                          2: {"match": "minor", "support": "partly", "note": "slip"}})
        self.assertEqual(fp.parse_review("1|OK|ชีวนิเวศ\n2|HOLD|about|other subject\n3|maybe", {1, 2, 3}),
                         {1: {"result": "ok", "th": "ชีวนิเวศ"},
                          2: {"result": "hold", "check": "about", "reason": "other subject"}})


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.core = core()
        self.dec = {
            "P": {"ref": "P", "action": "textbook", "record": "R-p0001-x001", "label": {"en": "Zz parent concept", "th": "กกก"},
                  "type": "concept", "parent": "G000047", "statement": "s", "reparent": ["G000787"]},
            "K": {"ref": "K", "action": "external", "record": "R-p0001-x002", "label": {"en": "Zz child concept", "th": None},
                  "type": "concept", "parent": "P", "fallback_parent": "G000047", "statement": "s", "finding": "def",
                  "sources": [{"url": "https://example.org/a", "title": "t", "locator": "l", "quote": "q"}]},
            "X": {"ref": "X", "action": "hold", "reason": "no passage"}}
        self.manifest = [entry("ENRH-1", "concept", "P"), entry("ENRH-2", "concept", "K"),
                         entry("ENRE-3", "evidence", "G000047"), entry("ENRE-4", "evidence", "K"),
                         entry("ENRE-5", "evidence", "G000047")]
        self.claims = {"ENRH-1": claim("ENRH-1", "P"), "ENRH-2": claim("ENRH-2", "K"), "ENRE-3": claim("ENRE-3", "G000047"),
                       "ENRE-4": claim("ENRE-4", "K"), "ENRE-5": claim("ENRE-5", "G000047")}
        self.ext = {"K": [{"url": "https://example.org/a", "quote_sha256": "x", "checked": "2026-12-12", "status": "verified"}]}

    def run_build(self, verdicts):
        return f.build(self.core, self.dec, self.manifest, self.claims, verdicts, self.ext)

    def test_admits_reparents_attaches_and_validates(self):
        ok = {"result": "ok", "th": ""}
        verdicts = {"ENRH-1": ok, "ENRH-2": {"result": "ok", "th": "ขขข"}, "ENRE-3": ok, "ENRE-4": ok,
                    "ENRE-5": {"result": "hold", "check": "about", "reason": "r"}}
        d, mapping, moved, added, held, waiting = self.run_build(verdicts)
        validate(d)
        ids = {m["provisional"]: m["permanent"] for m in mapping}
        self.assertEqual(int(ids["K"][1:]), int(ids["P"][1:]) + 1)
        nav = {(n["parent"], n["child"]) for n in d["navigation"]}
        self.assertIn(("G000047", ids["P"]), nav)
        self.assertIn((ids["P"], ids["K"]), nav)
        self.assertIn((ids["P"], "G000787"), nav)
        self.assertEqual(moved, [{"concept": "G000787", "from": "G000047", "to": ids["P"]}])
        child = next(c for c in d["concepts"] if c["id"] == ids["K"])
        self.assertEqual(child["label"]["th"], "ขขข")
        self.assertEqual(child["label_th_status"], "claude_proposed_unverified")
        self.assertEqual(child["summary"], "def")
        self.assertEqual(d["scientific_findings"][-1]["subject"], ids["K"])
        self.assertEqual({a["concept"] for a in added}, {"G000047", ids["K"]})
        before = next(c for c in self.core["concepts"] if c["id"] == "G000047")
        migration = next(c for c in d["concepts"] if c["id"] == "G000047")
        self.assertEqual(len(migration["claims"]), len(before.get("claims", [])) + 1)
        self.assertEqual(held["ENRE-5"]["check"], "about")
        self.assertEqual(held["X"]["result"], "hold")
        again = f.build(d, self.dec, self.manifest, self.claims, verdicts, self.ext)
        self.assertEqual((again[1], again[3]), ([], []))  # idempotent: nothing twice
        self.assertEqual(len(again[0]["claims"]), len(d["claims"]))

    def test_child_falls_back_and_its_evidence_waits_when_parent_fails(self):
        verdicts = {"ENRH-1": {"result": "hold", "check": "science", "reason": "r"}, "ENRH-2": {"result": "ok", "th": "ขขข"},
                    "ENRE-3": {"result": "ok"}, "ENRE-4": {"result": "ok"}, "ENRE-5": {"result": "ok"}}
        d, mapping, moved, added, held, waiting = self.run_build(verdicts)
        k = mapping[0]["permanent"]
        self.assertIn(("G000047", k), {(n["parent"], n["child"]) for n in d["navigation"]})
        self.assertEqual(moved, [])
        self.dec["K"]["sources"] = []
        verdicts["ENRH-2"] = {"result": "hold", "check": "scan", "reason": "r"}
        d, mapping, moved, added, held, waiting = self.run_build(verdicts)
        self.assertEqual(mapping, [])
        self.assertEqual(waiting, {"K": 1})


class DecisionsTest(unittest.TestCase):
    def test_every_held_ref_has_one_decision_with_what_it_needs(self):
        dec = f.decisions()
        held = json.loads((f.OUT / "ingestion-record.json").read_text(encoding="utf-8"))["held"]
        self.assertLessEqual(set(held), set(dec))
        types = set(core()["vocabulary"]["node_types"])
        for ref, d in dec.items():
            if d["action"] in ("textbook", "external"):
                self.assertIn(d["type"], types, ref)
                self.assertTrue(d["statement"] and d["record"] and d["parent"], ref)
            if d["action"] == "external":
                self.assertTrue(d["finding"] and all(s["url"].startswith("https://") and s["quote"] for s in d["sources"]), ref)
            if d["action"] in ("hold", "reject", "fold"):
                self.assertTrue(d["reason"], ref)


class QuoteFixTest(unittest.TestCase):
    def test_fix_folder_verdicts_replace_the_earlier_ones_for_the_same_claim_only(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            man = folder / "manifest.json"
            c1, c2 = claim("ENRH-A", "T1"), claim("ENRH-B", "T2")
            fp.dump(man, {"claims": [entry("ENRH-A", "concept", "T1"), entry("ENRH-B", "concept", "T2")]})
            fp.dump(folder / "verdicts.json", {"schema": 1, "claims": 2, "usd": 0, "review": {
                "ENRH-A": {"result": "ok"}, "ENRH-B": {"result": "ok"}},
                "scan": {"ENRH-A": {"match": "differs", "support": "yes"}, "ENRH-B": {"match": "exact", "support": "yes"}}})
            fp.dump(folder / "claims.json", [c1, c2])
            self.assertEqual(set(f.overlay_claims(folder, {c["id"]: c for c in [c1, c2]})), {"ENRH-A", "ENRH-B"})
            fixed = dict(c1, quote="ข้อความแก้")
            fp.dump(folder / "fix" / "claims.json", [fixed])
            fp.dump(folder / "fix" / "verdicts.json", {"schema": 1, "claims": 1, "usd": 0.01, "review": {"ENRH-A": {"result": "ok", "th": "ก"}},
                    "scan": {"ENRH-A": {"match": "exact", "support": "yes"}}})
            self.assertEqual(f.overlay_claims(folder, {"ENRH-A": c1, "ENRH-B": c2})["ENRH-A"]["quote"], "ข้อความแก้")
            with mock.patch.object(f, "MANIFEST", man), mock.patch.object(f, "reference_checks", lambda _: {}):
                verdicts, _ = f.results(folder)
        self.assertEqual(verdicts["ENRH-A"]["result"], "ok")
        self.assertEqual(verdicts["ENRH-B"]["result"], "ok")


if __name__ == "__main__":
    unittest.main()
