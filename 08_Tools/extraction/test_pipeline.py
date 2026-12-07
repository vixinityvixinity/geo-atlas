"""Regression tests for the optimized pipeline. Everything above LocalOCR* uses synthetic fixtures
and committed files only, so it runs in CI. LocalOCR* tests need the OCR artifacts of the workspace."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import extract
import pipeline
import registry as reg
import transcript as ocr

HERE = Path(__file__).resolve().parent
PILOT2 = HERE / "pilot2"
CORE = {"concepts": [{"id": "G000001", "label": {"en": "Monsoon", "th": "มรสุม"}, "aliases": []},
                     {"id": "G000002", "label": {"en": "Erosion", "th": "การกร่อน"}, "aliases": []}],
        "categories": [{"id": "cat-geo", "label": "Geography"}],
        "vocabulary": {"node_types": ["process", "concept"],
                       "relationship_types": {"drives": "driver to process", "associated_with": "symmetric"}}}
HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"


def tsv(*lines):
    """Each line: (block, line, top, [(text, left, width, conf)])"""
    rows = [HEADER]
    for block, number, top, words in lines:
        rows += [f"5\t1\t{block}\t1\t{number}\t{i}\t{left}\t{top}\t{width}\t30\t{conf}\t{text}"
                 for i, (text, left, width, conf) in enumerate(words, 1)]
    return "\n".join(rows) + "\n"


def paddle(*boxes):
    return {"res": {"rec_texts": [b[0] for b in boxes], "rec_scores": [b[1] for b in boxes],
                    "rec_boxes": [b[2] for b in boxes]}}


def fake_transcript(page_id, texts):
    return {"page_id": page_id, "version": ocr.VERSION, "status": "merged_ocr_unverified",
            "lines": [{"n": n, "box": [0, n * 50, 900, n * 50 + 30], "text": text, "flags": [],
                       "segments": [{"engine": "tesseract", "agreement": 1.0, "flags": [], "paddle": text,
                                     "tesseract": text, "tesseract_conf": 0.9, "paddle_conf": 0.9}]}
                      for n, text in enumerate(texts, 1)]}


class MergedTranscript(unittest.TestCase):
    def test_glyph_order_is_preserved_when_marks_share_a_position(self):
        # the tone mark starts left of the vowel it follows; sorting by x would swap them
        data = tsv((1, 1, 100, [("ม", 100, 20, 90), ("ี", 100, 12, 90), ("่", 98, 8, 90), ("น", 121, 20, 90)]))
        merged = ocr.merge(paddle(), data)
        self.assertEqual(merged["lines"][0]["text"], "มี่น")
        self.assertEqual(merged["status"], "merged_ocr_unverified")

    def test_stronger_reading_both_originals_and_disagreement_are_kept(self):
        data = tsv((1, 1, 100, [("area", 100, 80, 40), ("=", 190, 20, 40), ("l2", 220, 30, 30)]))
        merged = ocr.merge(paddle(("area = 12", 0.99, [98, 98, 252, 132])), data)
        segment = merged["lines"][0]["segments"][0]
        self.assertEqual(segment["engine"], "paddle")
        self.assertEqual(segment["paddle"], "area = 12")
        self.assertEqual(segment["tesseract"], "area = l2")
        self.assertIn("numbers_differ", segment["flags"])
        self.assertIn("math_or_unit_symbols", segment["flags"])

    def test_lines_one_engine_dropped_survive_without_splitting_a_paragraph(self):
        data = tsv((1, 1, 100, [("first", 100, 90, 95)]), (1, 2, 135, [("second", 100, 100, 95)]),
                   (2, 1, 600, [("later", 100, 90, 95)]))
        merged = ocr.merge(paddle(("diagram label", 0.97, [400, 118, 560, 130]),
                                  ("only paddle here", 0.97, [100, 300, 400, 330])), data)
        texts = [line["text"] for line in merged["lines"]]
        self.assertEqual(texts.index("second"), texts.index("first") + 1)
        self.assertIn("diagram label", texts)
        self.assertLess(texts.index("only paddle here"), texts.index("later"))
        self.assertIn("tesseract_omitted", merged["lines"][texts.index("only paddle here")]["flags"])

    def test_respace_changes_whitespace_only(self):
        self.assertEqual(ocr.respace("ตั ว ตน abc de", "ตัวตน abc de"), "ตัวตน abc de")
        self.assertEqual(ocr.respace("ก ข", "ก ข"), "ก ข")

    def test_same_input_same_output(self):
        data = tsv((1, 1, 100, [("stable", 100, 90, 95)]))
        reading = paddle(("stable", 0.9, [100, 100, 200, 130]))
        self.assertEqual(ocr.merge(reading, data), ocr.merge(reading, data))


class ProposalRegistry(unittest.TestCase):
    ROW = {"key": "sea-breeze", "en": "Sea breeze", "th": "ลมทะเล", "type": "process", "category": "cat-geo",
           "synonyms": ["onshore breeze"], "level": 3, "level_basis": "reader"}

    def test_ids_are_stable_and_registration_is_idempotent(self):
        first, second = reg.empty(), reg.empty()
        a = reg.register(first, "b1", [self.ROW])
        reg.register(first, "b1", [self.ROW])
        self.assertEqual(a, reg.register(second, "b9", [self.ROW]))
        self.assertEqual(len(first["entries"]), 1)
        self.assertEqual(len(first["entries"][0]["seen"]), 1)

    def test_later_batches_resolve_aliases_and_either_language_to_the_same_id(self):
        registry = reg.empty()
        pid = reg.register(registry, "b1", [self.ROW])["sea-breeze"]
        later = reg.register(registry, "b2", [{"key": "x", "en": "Onshore breeze", "th": None},
                                              {"key": "y", "en": "Marine breeze", "th": "ลมทะเล"}])
        self.assertEqual(set(later.values()), {pid})
        entry = registry["entries"][0]
        self.assertEqual((entry["en"], entry["pid"]), ("Sea breeze", pid))
        self.assertIn("Marine breeze", [a["label"] for a in entry["aliases"]])

    def test_a_shared_synonym_alone_never_merges(self):
        registry = reg.empty()
        reg.register(registry, "b1", [self.ROW])
        reg.register(registry, "b2", [{"key": "z", "en": "Lake breeze", "th": "ลมทะเลสาบ", "synonyms": ["onshore breeze"]}])
        self.assertEqual(len(registry["entries"]), 2)
        self.assertTrue(registry["entries"][-1]["possible_duplicates"] or registry["entries"][0]["possible_duplicates"])

    def test_committed_registry_preserves_every_pilot1_proposal(self):
        registry = reg.load()
        seen = {s["key"] for e in registry["entries"] for s in e["seen"] if s["batch"] == "pilot1"}
        pilot = extract.load(HERE / "pilot" / "pilot-proposed-concepts.json")
        self.assertEqual(len(pilot), 129)
        self.assertEqual(seen, {p["key"] for p in pilot})
        self.assertFalse([e for e in registry["entries"] if not e["pid"].startswith("TGP-")])


class Fixture(unittest.TestCase):
    """Two consecutive pages in one batch and a third batch that re-reads one of them."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.transcripts = {
            "HUM-01-p0001": fake_transcript("HUM-01-p0001", ["ลมมรสุมทำให้เกิดฝนตกหนัก", "Monsoon rain begins when"]),
            "HUM-01-p0002": fake_transcript("HUM-01-p0002", ["the wind reverses in May", "การกร่อนของดินเพิ่มขึ้น"])}
        for page, value in self.transcripts.items():
            pipeline.write_transcript(pipeline.transcript_path(self.out, page), value)
        self.batch = {"id": "b1", "pages": list(self.transcripts), "context": [],
                      "complexity": {p: "prose" for p in self.transcripts}}
        audit = {"HUM-01-p0002": [{"claim_id": "HUM-01-p0002-c01", "state": "quarantined_unresolved",
                                   "english_gloss": "erosion rate", "finding": None, "original_thai": "การกร่อนของดินเพิ่มขึ้น",
                                   "verdict": "unresolved"}]}
        self.audit = audit
        self.packet, self.linemap, self.offered = pipeline.build_packet(
            self.batch, self.transcripts, CORE, reg.empty(), audit, {})
        extract.write(self.out / "packets" / "b1.txt", self.packet)
        extract.write(self.out / "packets" / "b1.map.json", {"lines": self.linemap})
        self.selection = {"run": "test", "batches": [self.batch], "pages": [
            {"page_id": p, "mode": "new", "stratum": "cross_page", "complexity": "prose", "image_reasons": []}
            for p in self.transcripts]}
        self.L = {tuple(v): int(k) for k, v in self.linemap.items()}

    def reader(self, name, text):
        extract.write(self.out / "reader" / name, text)

    def good(self):
        a, b, c, d = (self.L["HUM-01-p0001", 1], self.L["HUM-01-p0001", 2],
                      self.L["HUM-01-p0002", 1], self.L["HUM-01-p0002", 2])
        return (f"P|HUM-01-p0001|body|1\n"
                f"I|1|mechanism|{a}|G000001|Monsoon rain|ฝนมรสุม|Monsoon brings heavy rain\n"
                f"I|2|mechanism|{b},{c}|new:wind-reversal|Wind reversal|ลมกลับทิศ|Rain starts when wind reverses in May\n"
                f"R|new:wind-reversal|drives|G000001|2|S\n"
                f"N|wind-reversal|3|Wind reversal|ลมกลับทิศ|process|cat-geo|-|drives the monsoon\n"
                f"E|HUM-01-p0001\n"
                f"P|HUM-01-p0002|body|2\n"
                f"I|1|fact|{d}|G000002|Soil erosion rises||Erosion increases\n"
                f"A|1|HUM-01-p0002-c01\n"
                f"R|G000001|drives|G000002|1|I\n"
                f"E|HUM-01-p0002\n")

    def assemble(self, selection=None, registry=None, ledger=None):
        registry = reg.empty() if registry is None else registry
        return pipeline.assemble(self.out, selection or self.selection, CORE, self.audit, registry,
                                 {} if ledger is None else ledger), registry


class CompactPackets(Fixture):
    def test_packet_maps_lines_retrieves_concepts_and_marks_quarantine(self):
        rows = self.packet.split("\n")
        for number, (page, n) in self.linemap.items():
            self.assertEqual(rows[int(number) - 1], self.transcripts[page]["lines"][n - 1]["text"])
        self.assertEqual(self.offered, ["G000001", "G000002"])
        self.assertIn("AUDIT HUM-01-p0002-c01 QUARANTINED", self.packet)

    def test_context_lines_come_from_the_neighbouring_page(self):
        batch = {"id": "c", "pages": ["HUM-01-p0002"], "context": ["HUM-01-p0001"], "complexity": {"HUM-01-p0002": "prose"}}
        text, linemap, _ = pipeline.build_packet(batch, self.transcripts, CORE, reg.empty(), {}, {})
        self.assertIn("--- context: end of HUM-01-p0001", text)
        self.assertIn(["HUM-01-p0001", 2], linemap.values())


class Assembly(Fixture):
    def test_cross_page_item_provenance_and_statuses(self):
        self.reader("b1.txt", self.good())
        result, registry = self.assemble()
        self.assertEqual(result["problems"], [])
        items = {i["id"]: i for i in result["inventory"]}
        crossing = items["HUM-01-p0001-x002"]
        self.assertEqual(crossing["continuation_refs"], [{"page_id": "HUM-01-p0002", "lines": [1]}])
        self.assertEqual(crossing["source_text"], "Monsoon rain begins when\nthe wind reverses in May")
        self.assertEqual(crossing["provenance"]["source_text_status"], "merged_engines_agree")
        self.assertEqual(len(crossing["provenance"]["reconstruction"]["lines"]), 2)
        self.assertTrue(crossing["concept_mapping"]["ref"].startswith("TGP-"))
        fact = items["HUM-01-p0002-x001"]
        self.assertEqual((fact["review_status"], fact["knowledge_level"]), ("quarantined", 4))
        statuses = [r["review_status"] for r in result["relationships"]]
        self.assertEqual(statuses, ["pending_editorial", "quarantined"])
        errors, _ = pipeline.check(self.selection, CORE, registry, result)
        self.assertEqual(errors, [])

    def test_an_item_that_cites_only_another_page_is_rejected_until_repaired(self):
        extra = f"I|2|fact|{self.L['HUM-01-p0001', 1]}|G000001|Heavy rain||Monsoon brings rain\n"
        self.reader("b1.txt", self.good().replace("E|HUM-01-p0002", extra + "E|HUM-01-p0002"))
        result, _ = self.assemble()
        [problem] = result["problems"]
        self.assertEqual((problem["page"], problem["record"]), ("HUM-01-p0002", "I|2"))
        self.assertIn("cites only HUM-01-p0001", problem["errors"][0])
        self.reader("b1.retry.txt", "P|HUM-01-p0002|body|2\nI|2|drop|-|-|-|-|-\nE|HUM-01-p0002\n")
        result, _ = self.assemble()
        self.assertEqual(([], 3), (result["problems"], len(result["inventory"])))

    def test_inferred_relationships_stay_provisional(self):
        self.reader("b1.txt", self.good().replace("|G000002|Soil erosion rises||", "|G000002|Soil change||")
                    .replace("A|1|HUM-01-p0002-c01\n", ""))
        self.audit.clear()
        result, _ = self.assemble()
        self.assertEqual(result["relationships"][-1]["review_status"], "provisional_inferred")

    def test_ids_survive_a_rebuild(self):
        self.reader("b1.txt", self.good())
        registry, ledger = reg.empty(), {}
        first, _ = self.assemble(registry=registry, ledger=ledger)
        snapshot = json.dumps(registry, sort_keys=True)
        second, _ = self.assemble(registry=registry, ledger=ledger)
        self.assertEqual([i["id"] for i in first["inventory"]], [i["id"] for i in second["inventory"]])
        self.assertEqual(snapshot, json.dumps(registry, sort_keys=True))

    def test_duplicate_pages_and_items_are_dropped_and_logged(self):
        again = {**self.batch, "id": "b2"}
        extract.write(self.out / "packets" / "b2.map.json", {"lines": self.linemap})
        self.reader("b1.txt", self.good().replace("A|1|HUM-01-p0002-c01\n", f"A|1|HUM-01-p0002-c01\nI|2|fact|{self.L['HUM-01-p0002', 2]}|G000002|Soil erosion rises||again\n")
                    .replace("I|1|fact|", f"I|3|mechanism|{self.L['HUM-01-p0001', 2]},{self.L['HUM-01-p0002', 1]}|-|Wind reversal|ลมกลับทิศ|seen from the next page\nI|1|fact|"))
        self.reader("b2.txt", self.good())
        result, _ = self.assemble({**self.selection, "batches": [self.batch, again]})
        kinds = [d["kind"] for d in result["duplicates"]]
        self.assertEqual(kinds.count("page_read_twice"), 2)
        self.assertEqual(kinds.count("item_extracted_twice"), 2)
        self.assertEqual(len(result["inventory"]), 3)

    def test_malformed_output_is_reported_per_record_and_repaired_by_retry(self):
        broken = (self.good()
                  .replace("|G000001|Monsoon rain|", "|G999999|Monsoon rain|")
                  .replace("R|new:wind-reversal|drives|G000001|2|S", "R|new:wind-reversal|causes|G000001|2|S\nZZ|nonsense\nI|9|fact|1"))
        self.reader("b1.txt", broken)
        result, _ = self.assemble()
        errors = " / ".join(e for p in result["problems"] for e in p["errors"])
        for expected in ("unknown reference G999999", "unknown relation causes", "unknown record", "I needs 7 fields"):
            self.assertIn(expected, errors)
        self.assertEqual(len(result["inventory"]), 2)
        a = self.L["HUM-01-p0001", 1]
        self.reader("b1.retry.txt", f"P|HUM-01-p0001|body|1\nI|1|mechanism|{a}|G000001|Monsoon rain|ฝนมรสุม|Monsoon brings heavy rain\n"
                    "R|new:wind-reversal|causes|G000001|2|drop\nR|new:wind-reversal|drives|G000001|2|S\nE|HUM-01-p0001\n")
        repaired, _ = self.assemble()
        self.assertEqual(repaired["problems"], [])
        self.assertEqual(len(repaired["inventory"]), 3)

    def test_dropping_a_relation_does_not_renumber_the_next_one(self):
        self.reader("b1.txt", self.good().replace("R|new:wind-reversal|drives|G000001|2|S\n",
                                                  "R|new:wind-reversal|drives|G000001|2|S\n"
                                                  "R|G000002|associated_with|G000001|2|S\n"))
        before = {r["id"]: r for r in self.assemble()[0]["relationships"]}
        self.reader("b1.retry.txt", "P|HUM-01-p0001|body|1\nR|new:wind-reversal|drives|G000001|2|drop\nE|HUM-01-p0001\n")
        result, _ = self.assemble()
        gone = "HUM-01-p0001-xr01"
        self.assertIn(gone, before)
        self.assertEqual({r["id"]: r for r in result["relationships"]}, {k: v for k, v in before.items() if k != gone})
        self.assertIn("HUM-01-p0001-xr02", before)
        self.assertEqual(result["problems"], [])

    def invalid_relation(self, *retries):
        self.reader("b1.txt", self.good().replace("R|new:wind-reversal|drives|G000001|2|S\n",
                                                  "R|new:wind-reversal|contains|G000001|2|S\n"
                                                  "R|G000002|associated_with|G000001|2|S\n"))
        for number, rows in enumerate(retries, 1):
            pipeline.round_path(self.out, "b1", "retry", number).parent.mkdir(exist_ok=True)
            extract.write(pipeline.round_path(self.out, "b1", "retry", number),
                          f"P|HUM-01-p0001|body|1\n{rows}\nE|HUM-01-p0001\n")
        result = self.assemble()[0]
        return result, [d for d in result["duplicates"] if d["kind"] == "relation_superseded_by_retry"]

    def test_a_retry_that_corrects_a_relation_type_supersedes_the_invalid_record(self):
        before, _ = self.invalid_relation()
        self.assertEqual(before["problems"][0]["errors"], ["unknown relation contains"])
        fix = "R|new:wind-reversal|drives|G000001|2|S"
        once, history = self.invalid_relation(fix)
        twice, again = self.invalid_relation(fix, fix)
        self.assertEqual(once["problems"], [])
        self.assertEqual(once["relationships"], twice["relationships"])
        self.assertEqual(history, again)
        self.assertEqual([(h["original"], h["replacement"], h["retry"]) for h in history],
                         [("R|new:wind-reversal|contains|G000001|2|S", fix, "b1.retry.txt")])
        self.assertEqual([r["type"] for r in once["relationships"]], ["drives", "associated_with", "drives"])
        self.assertIn("|contains|", (self.out / "reader" / "b1.txt").read_text(encoding="utf-8"))

    def test_a_retry_never_supersedes_on_partial_or_ambiguous_identity(self):
        for rows in ("R|new:wind-reversal|drives|G000001|1|S",      # other evidence
                     "R|G000001|drives|new:wind-reversal|2|S",      # reversed
                     "R|new:wind-reversal|causes|G000001|2|S",      # replacement is invalid too
                     "R|new:wind-reversal|drives|G000001|2|S\nR|new:wind-reversal|associated_with|G000001|2|S"):
            with self.subTest(rows):
                result, history = self.invalid_relation(rows)
                self.assertEqual(history, [])
                self.assertIn("unknown relation contains", [e for p in result["problems"] for e in p["errors"]])

    def test_a_retry_never_supersedes_a_valid_relation(self):
        result, history = self.invalid_relation("R|new:wind-reversal|drives|G000001|2|S\n"
                                                "R|G000002|drives|G000001|2|S")
        self.assertEqual(len(history), 1)
        self.assertIn("associated_with", [r["type"] for r in result["relationships"]])
        self.assertEqual(len(result["relationships"]), 4)

    def test_a_retry_keeps_every_audit_claim_of_an_untouched_item(self):
        pages = {"p": {"records": [["A", "2", "c01"], ["A", "2", "c02"]]}}
        pipeline.apply_retry(pages, {"p": {"records": []}})
        self.assertEqual(pages["p"]["records"], [["A", "2", "c01"], ["A", "2", "c02"]])

    def test_an_audited_passage_without_an_item_is_reported_and_repaired_in_a_later_retry_round(self):
        d = self.L["HUM-01-p0002", 2]
        good = self.good()
        silent = good[:good.index("I|1|fact|")] + "E|HUM-01-p0002\n"
        self.reader("b1.txt", silent)
        result, _ = self.assemble()
        self.assertEqual([p["record"] for p in result["problems"]], ["A|HUM-01-p0002-c01"])
        self.reader("b1.retry.txt", "P|HUM-01-p0002|body|2\nE|HUM-01-p0002\n")
        self.reader("b1.retry2.txt", f"P|HUM-01-p0002|body|2\nI|1|fact|{d}|G000002|Soil erosion claim||Source claims it\n"
                    "A|1|HUM-01-p0002-c01\nE|HUM-01-p0002\n")
        repaired, _ = self.assemble()
        self.assertEqual(repaired["problems"], [])
        self.assertEqual(repaired["inventory"][-1]["review_status"], "quarantined")

    def test_retyping_on_retry_and_echoed_complexity_labels_stay_visible(self):
        self.reader("b1.txt", self.good().replace("P|HUM-01-p0001|body|1", "P|HUM-01-p0001|dense|1")
                    .replace("I|1|mechanism|", "I|1|process|"))
        a = self.L["HUM-01-p0001", 1]
        self.reader("b1.retry.txt", f"P|HUM-01-p0001|body|1\nI|1|fact|{a}|G000001|Monsoon rain||rain\nE|HUM-01-p0001\n")
        result, _ = self.assemble()
        self.assertEqual(result["inventory"][0]["provenance"]["retyped_on_retry_from"], "process")
        self.reader("b1.retry.txt", "")
        result, _ = self.assemble()
        self.assertIn("page_kind_echoed_complexity_label", [d["kind"] for d in result["duplicates"]])
        self.assertEqual(result["coverage"][0]["page_kind"], "body")

    def test_formula_without_its_record_is_rejected(self):
        d = self.L["HUM-01-p0002", 2]
        self.reader("b1.txt", f"P|HUM-01-p0002|body|2\nI|1|formula|{d}|-|Rate||a rate\nE|HUM-01-p0002\n")
        result, _ = self.assemble()
        self.assertIn("formula needs an F record", result["problems"][0]["errors"])
        self.reader("b1.txt", f"P|HUM-01-p0002|body|2\nI|1|formula|{d}|-|Rate||a rate\n"
                    "F|1|R = A/B|R=rate[-]; A=area[km2]; B=time[yr]|-|annual rates\nE|HUM-01-p0002\n")
        result, _ = self.assemble()
        self.assertEqual(result["inventory"][0]["formula"]["variables"][1]["unit"], "km2")

    def test_interrupted_batch_resumes_only_the_missing_page(self):
        text = self.good()
        cut = text.index("E|HUM-01-p0002")
        self.reader("b1.txt", text[:cut])
        self.assertEqual(pipeline.pending(self.out, self.selection), ["HUM-01-p0002"])
        plan = pipeline.resume_plan(self.out, self.selection)["b1"]
        self.assertEqual(plan["pages"], ["HUM-01-p0002"])
        first, last = plan["read_lines"][-1]
        self.assertTrue(first <= self.L["HUM-01-p0002", 1] <= last)
        ledger, registry = {}, reg.empty()
        partial, _ = self.assemble(ledger=ledger, registry=registry)
        self.reader("b1.resume.txt", text[text.index("P|HUM-01-p0002"):])
        self.assertEqual(pipeline.pending(self.out, self.selection), [])
        full, _ = self.assemble(ledger=ledger, registry=registry)
        self.assertEqual(full["problems"], [])
        self.assertLessEqual({i["id"] for i in partial["inventory"]}, {i["id"] for i in full["inventory"]})


@unittest.skipUnless((PILOT2 / "inventory.json").exists(), "Pilot 2 outputs not built yet")
class CommittedPilot2(unittest.TestCase):
    """The committed run is internally consistent without any local OCR."""

    def test_committed_outputs_validate(self):
        selection = extract.load(PILOT2 / "selection.json")
        result = {key: extract.load(PILOT2 / f"{name}.json") for name, key in
                  (("inventory", "inventory"), ("relationships", "relationships"),
                   ("page-coverage", "coverage"), ("build-problems", "problems"))}
        errors, _ = pipeline.check(selection, extract.core(), reg.load(), result)
        self.assertEqual(errors, [])

    def test_source_wording_comes_from_the_committed_transcripts(self):
        pages = {p.stem: extract.load(p) for p in (PILOT2 / "transcripts").glob("*.json")}
        for item in extract.load(PILOT2 / "inventory.json"):
            lines = item["provenance"]["reconstruction"]["lines"]
            expected = "\n".join(pages[x["page_id"]]["lines"][x["n"] - 1]["text"] for x in lines)
            actual = item["provenance"]["ocr_text"] or item["source_text"]
            self.assertEqual(actual, expected, item["id"])


SAVED = HERE / "controller-runs" / "batch-0005"


class LocalOCRSavedBatch(unittest.TestCase):
    """The batch that stopped because each repair of one relation was added beside the bad record."""

    def test_saved_repairs_resolve_the_failed_batch(self):
        if not (SAVED / "attempts" / "03" / "receipt.json").exists():
            self.skipTest("saved controller batch is local only")
        with tempfile.TemporaryDirectory() as path:
            out = Path(path) / "batch"
            shutil.copytree(SAVED, out, ignore=shutil.ignore_patterns("recovery", "offline-reconciliation", "*.jsonl"))
            old = extract.load(out / "relationships.json")
            inventory = (out / "inventory.json").read_bytes()
            first = pipeline.build(out, out / "registry.json")
            built = {n: (out / n).read_bytes() for n in ("inventory.json", "relationships.json", "duplicates.json")}
            self.assertEqual((first["items"], first["relationships"], first["problems"]), (36, 7, 2))
            # two saved items cite only a neighbouring page, which the build has rejected since batch-0009
            wrong_page = {"HUM-02-p0023-x001", "HUM-02-p0028-x006"}
            # the old merge also lost one of two reader-declared audit links on an untouched item
            changed = [(new["id"], [(x["claim_id"], x["linked_by"], y["linked_by"]) for x, y in zip(was["audit"], new["audit"]) if x != y])
                       for was, new in zip([i for i in json.loads(inventory) if i["id"] not in wrong_page],
                                            json.loads(built["inventory.json"]), strict=True) if was != new]
            self.assertEqual(changed, [("HUM-02-p0025-x002", [("HUM-02-p0025-c01", "text_overlap", "reader")])])
            # the same correction is already accepted beside the bad record, so no relationship is lost or added
            self.assertEqual(sorted((r["from"], r["type"], r["to"]) for r in old),
                             sorted((r["from"], r["type"], r["to"]) for r in extract.load(out / "relationships.json")))
            [entry] = [d for d in extract.load(out / "duplicates.json") if d["kind"] == "relation_superseded_by_retry"]
            self.assertEqual(entry["original"], "R|new:african-culture-area|contains|TGP-51ca3b0fe8|8|S")
            # repeat the repair as a further round, and rebuild
            shutil.copy2(out / "reader" / "cli-six.retry2.txt", out / "reader" / "cli-six.retry3.txt")
            self.assertEqual(pipeline.build(out, out / "registry.json"), first)
            self.assertEqual({n: (out / n).read_bytes() for n in built}, built)
            result = {k: extract.load(out / (n + ".json")) for k, n in (
                ("inventory", "inventory"), ("relationships", "relationships"),
                ("coverage", "page-coverage"), ("problems", "build-problems"))}
            errors, _ = pipeline.check(extract.load(out / "selection.json"), extract.core(),
                                       reg.load(out / "registry.json"), result)
            self.assertEqual(len(errors), 2)
            self.assertTrue(all("cites only" in e for e in errors), errors)


@unittest.skipUnless(extract.BATCH.exists() and (PILOT2 / "selection.json").exists(), "requires local OCR artifacts")
class LocalOCRTranscripts(unittest.TestCase):
    def test_committed_transcripts_reproduce_from_local_ocr(self):
        for path in sorted((PILOT2 / "transcripts").glob("*.json")):
            stored = extract.load(path)
            rebuilt = ocr.merge_page(extract.BATCH / path.stem)
            self.assertEqual(stored["lines"], json.loads(json.dumps(rebuilt["lines"])), path.stem)


if __name__ == "__main__":
    unittest.main()
