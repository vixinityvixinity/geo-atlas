"""Rollout controller tests. Synthetic fixtures and committed files only, except LocalOCRPlan."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import extract
import pipeline
import registry as reg
import rollout
from test_pipeline import CORE, Fixture

HERE = Path(__file__).resolve().parent


class Planning(unittest.TestCase):
    @staticmethod
    def rows(volume, start, count):
        return [{"page_id": f"{volume}-p{n:04d}", "disposition": "pending_extraction",
                 "signals": {"thai": 900, "reference_cues": 0}} for n in range(start, start + count)]

    def test_windows_are_consecutive_unused_pages(self):
        rows = self.rows("PHYS-01", 1, 8)
        found = rollout.windows(rows, {"PHYS-01-p0008"})
        self.assertEqual([g[0] for g in found], ["PHYS-01-p0001", "PHYS-01-p0002"])
        self.assertEqual(found[0][-1], "PHYS-01-p0006")

    def test_smoke_window_has_formulas_and_visuals_and_quota_holds(self):
        volumes = ["PHYS-01", "PHYS-02", "PHYS-03", "HUM-01", "HUM-02", "TECH-01", "TECH-02"]
        candidates = [g for v in volumes for g in rollout.windows(self.rows(v, 1, 7), set())]
        score = lambda p: ({}, "quantitative" if p == "TECH-02-p0003" else "visual" if p == "TECH-02-p0004" else "prose")
        chosen = rollout.choose(candidates, score)
        self.assertEqual(chosen[0][0].rsplit("-p", 1)[0], "TECH-02")
        self.assertEqual(len(chosen), 5)
        self.assertEqual(len({g[0].rsplit("-p", 1)[0] for g in chosen}), 5)
        self.assertEqual(sorted(extract.discipline(g[0]) for g in chosen), ["HUM", "HUM", "PHYS", "PHYS", "TECH"])
        self.assertEqual(chosen, rollout.choose(candidates, score))


class ReviewAndQuarantine(unittest.TestCase):
    @staticmethod
    def item(number, kind="fact", status="merged_engines_agree", concern=None, lines=()):
        return {"id": f"HUM-01-p0001-x{number:03d}", "page_id": "HUM-01-p0001", "item_type": kind, "reader_concern": concern,
                "provenance": {"source_text_status": status, "reconstruction": {"lines": list(lines)}}}

    def test_formulas_visuals_and_unclear_text_are_mandatory_and_the_rest_sampled(self):
        items = [self.item(1, "formula"), self.item(2, "map"),
                 self.item(3, lines=[{"agreement": 0.2, "flags": ["numbers_differ"]}]),
                 self.item(4, status="scan_correction_single_reader"), self.item(5, concern="odd"),
                 *(self.item(n) for n in range(6, 26))]
        marked = rollout.review_selection(items)
        self.assertEqual([marked[items[i]["id"]] for i in range(5)],
                         [["formula"], ["visual"], ["ambiguous_text"], ["ambiguous_text"], ["reader_concern"]])
        self.assertEqual(sum(v == ["sample"] for v in marked.values()), 2)

    def test_review_output_parsing(self):
        found = rollout.parse_review("OK|1\nERR|2|high|unit is km, item says m\nMISS|HUM-01-p0001|low|a note\nnoise\nE|review\n")
        self.assertEqual(found["verdicts"][2]["severity"], "high")
        self.assertIsNone(found["verdicts"][1])
        self.assertEqual((found["complete"], len(found["misses"]), found["malformed"]), (True, 1, ["noise"]))

    def test_committed_overlay_covers_every_queued_concern_and_withholds_the_orbit_edge(self):
        queue = extract.load(HERE / "pilot2" / "verification-queue.json")
        stored = extract.load(HERE / "quarantine" / "quarantine.json")
        self.assertLessEqual({q["item"] for q in queue}, {i["item"] for i in stored["items"]})
        self.assertEqual(stored["relationships"]["TECH-01-p0093-r01"]["state"], "withheld")
        self.assertEqual(len(stored["reconciliation_editorial_candidates"]), 13)

    def test_an_unranked_concern_fails_loudly(self):
        with self.assertRaises(ValueError):
            rollout.overlay([{"queue_id": "V-x", "item": "x", "concern": "c"}], {}, [], [])


class Gate(Fixture):
    def setUp(self):
        super().setUp()
        self.registry = self.out / "registry.json"
        reg.save(reg.empty(), self.registry)
        extract.write(self.out / "selection.json", {**self.selection, "smoke_batch": "b1"})
        patched = {"core": lambda: CORE, "audit_index": lambda: (self.audit, None)}
        for name, value in patched.items():
            self.addCleanup(setattr, extract, name, getattr(extract, name))
            setattr(extract, name, value)

    def interrupt_then_resume(self):
        text = self.good()
        self.reader("b1.txt", text[:text.index("P|HUM-01-p0002")])
        plan = pipeline.resume_plan(self.out, self.selection)["b1"]
        self.assertEqual(plan["write_to"], "reader/b1.resume.txt")
        self.assertEqual((self.out / plan["write_to"]).read_text("utf-8").strip(), pipeline.STUB)
        self.assertEqual(pipeline.pending(self.out, self.selection), ["HUM-01-p0002"])
        self.reader("b1.resume.txt", text[text.index("P|HUM-01-p0002"):])
        self.assertEqual(pipeline.resume_plan(self.out, self.selection), {})

    def review(self, verdict):
        made = rollout.review(self.out, "b1", images=False, registry_path=self.registry)
        lines = [verdict.format(n=n) for n in range(1, made["marked"] + 1)]
        self.reader("unused.txt", "")
        extract.write(self.out / "review" / "b1.out.txt", "\n".join(lines + ["E|review"]) + "\n")

    def test_smoke_gate_needs_resume_evidence_idempotence_and_review(self):
        self.reader("b1.txt", self.good())
        report = rollout.gate(self.out, "b1", self.registry)
        self.assertFalse(report["pass"])
        self.assertTrue(report["checks"]["idempotent_rebuild"]["pass"])
        self.assertTrue(report["checks"]["validator"]["pass"], report["checks"]["validator"])
        self.assertFalse(report["checks"]["interrupt_resume"]["pass"])
        self.interrupt_then_resume()
        rollout.gate(self.out, "b1", self.registry)
        self.review("OK|{n}")
        report = rollout.gate(self.out, "b1", self.registry)
        self.assertTrue(report["pass"], json.dumps(report, ensure_ascii=False))

    def test_serious_review_errors_fail_the_gate_and_reach_the_overlay(self):
        self.reader("b1.txt", self.good())
        rollout.gate(self.out, "b1", self.registry)
        self.review("ERR|{n}|high|wrong")
        self.assertFalse(rollout.gate(self.out, "b1", self.registry)["checks"]["quality_review"]["pass"])
        findings = rollout.review_findings(self.out / "review")
        self.assertTrue(findings)
        inventory = extract.load(self.out / "inventory.json")
        result = rollout.overlay([], {}, [("r", inventory, extract.load(self.out / "relationships.json"), findings)], [])
        self.assertEqual(set(findings), {i["item"] for i in result["items"]} | set(result["relationships"]))
        self.assertIn("quarantined_pending_check", {r["state"] for r in result["relationships"].values()})


    def judge_relations(self, bad, keep=None):
        self.reader("b1.txt", self.good())
        rollout.gate(self.out, "b1", self.registry)
        self.review("OK|{n}")
        mapping = extract.load(self.out / "review" / "b1.map.json")
        rows = [f"OK|{n}" for n in map(int, mapping["items"]) if n not in mapping["relations"]]
        rows += [f"ERR|{n}|high|evidence is about something else" if i < bad else f"OK|{n}"
                 for i, n in enumerate(mapping["relations"][:keep])]
        extract.write(self.out / "review" / "b1.out.txt", "\n".join(rows + ["E|review"]) + "\n")
        return rollout.gate(self.out, "b1", self.registry)["checks"], mapping

    def test_every_relationship_is_reviewed_with_its_evidence(self):
        checks, mapping = self.judge_relations(0)
        edges = extract.load(self.out / "relationships.json")
        self.assertEqual({mapping["items"][str(n)] for n in mapping["relations"]}, {r["id"] for r in edges})
        text = (self.out / "review" / "b1.txt").read_text(encoding="utf-8")
        self.assertIn("relation: Wind reversal --drives--> Monsoon || evidence: HUM-01-p0001-x002 Wind reversal", text)
        self.assertTrue(checks["relationship_review"]["pass"])

    def test_an_unsupported_relationship_is_quarantined_and_a_second_fails_the_gate(self):
        checks, _ = self.judge_relations(1)
        self.assertTrue(checks["relationship_review"]["pass"])
        # a bad relationship never changes the item error share
        self.assertEqual((checks["quality_review"]["high_errors"], checks["quality_review"]["errors"]), (0, 0))
        [bad] = checks["relationship_review"]["quarantined"]
        overlay = rollout.overlay([], {}, [("r", extract.load(self.out / "inventory.json"), extract.load(
            self.out / "relationships.json"), rollout.review_findings(self.out / "review"))], [])
        self.assertEqual(overlay["relationships"][bad]["state"], "quarantined_pending_check")
        self.assertNotIn(bad, {i["item"] for i in overlay["items"]})
        self.assertFalse(self.judge_relations(2)[0]["relationship_review"]["pass"])

    def test_an_unjudged_relationship_fails_the_gate(self):
        self.assertFalse(self.judge_relations(0, keep=1)[0]["relationship_review"]["pass"])


@unittest.skipUnless(extract.BATCH.exists(), "needs workspace OCR artifacts")
class LocalOCRPlan(unittest.TestCase):
    def test_committed_plan_is_thirty_new_pages_in_groups_of_six(self):
        selection = extract.load(HERE / "rollout1" / "selection.json")
        pages = [e["page_id"] for e in selection["pages"]]
        earlier = {p["page_id"] for run in ("pilot", "pilot2")
                   for p in extract.load(HERE / run / "selection.json")["pages"]}
        self.assertEqual((len(pages), [len(b["pages"]) for b in selection["batches"]]), (30, [6] * 5))
        self.assertFalse(set(pages) & earlier)


if __name__ == "__main__":
    unittest.main()
