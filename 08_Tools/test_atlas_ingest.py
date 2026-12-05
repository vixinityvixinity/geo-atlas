"""Regression tests. All test OCR readings and editorial decisions are synthetic."""
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile
import unittest

import atlas_ingest as atlas
from atlas_workflow import apply_inventory, screening_candidates, select_version


class IngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from validate import __file__ as validator
        directory = Path(validator).parent / "data"
        # Synthetic scenarios start with the pre-integration claim inventory.
        baseline = Path(__file__).parent / "verification/tests/fixtures/pinned_core_before_integration"
        cls.manifest = atlas.read(baseline / "manifest.json")
        cls.core = {key: atlas.read((baseline if key == "claims" else directory) / name)
                    for key, name in cls.manifest["files"].items()}

    def setUp(self):
        self.key = ("PHY-V02", 1)
        self.text = "Synthetic test passage"
        reading = {"text": self.text, "engine": "tesseract"}
        fingerprint = atlas.digest(atlas.encode(reading))
        self.row = (*self.key, fingerprint, atlas.encode(reading))
        self.pages = {self.key: {fingerprint: reading}}
        self.review = {"source_id": self.key[0], "pdf_page": self.key[1], "status": "verified",
                       "reviewer": "Synthetic reviewer", "transcript": self.text,
                       "revision": atlas.digest(atlas.encode([fingerprint]))}
        self.claim = {"id": "SYNTHETIC-CLAIM", "source_id": self.key[0], "pdf_page": self.key[1],
                      "locator": "Synthetic locator", "quote": self.text, "statement": self.text,
                      "subject": {"id": "dunes"}, "related": {"id": "G000001"}}
        self.verdict = {"claim_id": self.claim["id"], "status": "approved", "reviewer": "Synthetic auditor",
                        "rationale": "Synthetic audit", "claim_sha256": atlas.digest(atlas.encode(self.claim)),
                        "relationship": {"id": "SYNTHETIC-EDGE", "type": "associated_with", "strength": .5}}

    def run_review(self):
        return atlas.reconcile(self.core, self.pages, [self.review], [self.claim], [self.verdict])

    def test_duplicate_pages_and_resume_after_interruption(self):
        def interrupted():
            yield [self.row, self.row]
            raise ValueError("Simulated interrupted input")

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "state.sqlite"
            from contextlib import closing
            with closing(sqlite3.connect(path)) as database:
                atlas.initialize(database)
                with self.assertRaisesRegex(ValueError, "interrupted"):
                    atlas.ingest(database, interrupted())
            with closing(sqlite3.connect(path)) as database:
                atlas.ingest(database, [[self.row], [self.row]])
                self.assertEqual(atlas.load_readings(database), self.pages)

    def test_conflicting_ocr_invalidates_review(self):
        self.pages[self.key]["new-digest"] = {"engine": "paddle", "text": "Different synthetic reading"}
        graph, queue = self.run_review()
        self.assertEqual(graph["claims"], [])
        self.assertIn("conflicting_ocr", {item["reason"] for item in queue})

    def test_excerpt_verification_is_claim_specific(self):
        second = {**self.claim, "id": "SYNTHETIC-SECOND-CLAIM"}
        excerpt = {**self.review, "claim_id": self.claim["id"],
                   "claim_sha256": self.verdict["claim_sha256"]}
        second_verdict = {**self.verdict, "claim_id": second["id"],
                          "claim_sha256": atlas.digest(atlas.encode(second))}
        graph, queue = atlas.reconcile(self.core, self.pages, [excerpt], [self.claim, second],
                                       [self.verdict, second_verdict])
        self.assertEqual([claim["id"] for claim in graph["claims"]], [self.claim["id"]])
        self.assertIn("ocr_review_required", {item["reason"] for item in queue})
        self.assertEqual(queue[-1]["reason"], "quote_requires_scan_verification")
        self.assertEqual(queue[-1]["revision"], self.review["revision"])

    def test_excerpt_requires_current_revision_claim_and_exact_quote(self):
        excerpt = {**self.review, "claim_id": self.claim["id"],
                   "claim_sha256": self.verdict["claim_sha256"]}
        for override in ({"revision": "stale"}, {"claim_sha256": "stale"},
                         {"transcript": self.text + " plus additional material"}):
            with self.subTest(override=override):
                graph, queue = atlas.reconcile(self.core, self.pages, [{**excerpt, **override}],
                                               [self.claim], [self.verdict])
                self.assertFalse(graph["claims"])
                self.assertEqual(queue[-1]["reason"], "quote_requires_scan_verification")

    def test_current_excerpt_rejection_takes_precedence_over_page_verification(self):
        excerpt = {**self.review, "claim_id": self.claim["id"], "status": "rejected",
                   "claim_sha256": self.verdict["claim_sha256"]}
        graph, queue = atlas.reconcile(self.core, self.pages, [self.review, excerpt],
                                       [self.claim], [self.verdict])
        self.assertFalse(graph["claims"])
        self.assertEqual(queue[0]["reason"], "quote_requires_scan_verification")

    def test_excerpt_cannot_reference_another_page(self):
        excerpt = {**self.review, "claim_id": self.claim["id"], "pdf_page": 2,
                   "claim_sha256": self.verdict["claim_sha256"]}
        with self.assertRaisesRegex(ValueError, "different or missing claim page"):
            atlas.reconcile(self.core, self.pages, [excerpt], [self.claim], [self.verdict])

    def test_unresolved_alias_has_bilingual_candidates(self):
        for language in ("th", "en"):
            with self.subTest(language=language):
                concept = next(row for row in self.core["concepts"] if row["id"] == "G000001")
                self.claim["subject"] = {"id": "unknown", "label": concept["label"][language]}
                graph, queue = self.run_review()
                self.assertFalse(graph["claims"])
                self.assertEqual(queue[0]["reason"], "unresolved_alias")
                self.assertIn({"concept_id": "G000001", "score": 1.0}, queue[0]["candidates"]["subject"])

    def test_rejected_claim_never_reaches_graph(self):
        self.verdict["status"] = "rejected"
        graph, queue = self.run_review()
        self.assertEqual(graph["claims"], [])
        self.assertFalse(any(row["id"] == "SYNTHETIC-EDGE" for row in graph["relationships"]))
        self.assertFalse(queue)

    def test_audit_stales_when_claim_changes(self):
        self.claim["statement"] = "Edited synthetic statement"
        graph, queue = self.run_review()
        self.assertFalse(graph["claims"])
        self.assertEqual(queue[0]["reason"], "scientific_audit_required")

    def test_broken_references_prevent_export(self):
        with self.assertRaisesRegex(ValueError, "missing record"):
            atlas.reconcile(self.core, self.pages, [], [], [self.verdict])
        core = deepcopy(self.core)
        core["assets"][0]["nodes"] = ["G-MISSING"]
        with self.assertRaisesRegex(ValueError, "invalid asset attachment"):
            atlas.reconcile(core, self.pages, [], [], [])

    def test_approved_claim_and_repeatable_versioned_snapshot(self):
        graph, queue = self.run_review()
        self.assertFalse(queue)
        self.assertEqual(graph["claims"][0]["subject"], "G000015")
        self.assertEqual(graph["relationships"][-1]["visibility"], "verified")
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            first = atlas.snapshot(directory, self.manifest, graph)
            self.assertEqual(first, atlas.snapshot(directory, self.manifest, graph))
            manifest = atlas.read(first / "manifest.json")
            self.assertEqual({key: atlas.read(first / path) for key, path in manifest["files"].items()}, graph)
            changed = {**graph, "claims": [], "relationships": []}
            second = atlas.snapshot(directory, self.manifest, changed)
            self.assertNotEqual(first, second)
            self.assertEqual(set(directory.iterdir()), {first, second})

    def test_corrected_knowledge_stays_separate_and_replays(self):
        self.claim["audit_handoff"] = {"record": {"verdict": "correct"}}
        self.verdict.update(claim_sha256=atlas.digest(atlas.encode(self.claim)))
        with self.assertRaisesRegex(ValueError, "cannot be approved"):
            self.run_review()
        self.verdict.update(status="corrected", finding="A synthetic correction",
                            scientific_sources=[{"url": "https://example.com", "locator": "synthetic source"}])
        graph, _ = self.run_review()
        self.assertFalse(graph["claims"])
        self.assertEqual(graph["scientific_findings"][0]["statement"], "A synthetic correction")
        replay, _ = atlas.reconcile(graph, self.pages, [self.review], [self.claim], [self.verdict])
        self.assertEqual(graph, replay)

    def test_reviewed_ontology_placement_preserves_old_seeds(self):
        graph, _ = self.run_review()
        registry = {"SYNTHETIC": (*self.key, "synthetic.pdf", "hash")}
        item = {**self.claim, "id": "SYNTHETIC-INVENTORY", "kind": "concept",
                "source_text": self.text, "label": "Synthetic concept"}
        decision = {"inventory_id": item["id"], "inventory_sha256": atlas.digest(atlas.encode(item)),
                    "reviewer": "Synthetic auditor", "status": "new_concept", "concept_id": "G123456",
                    "evidence_claim_id": self.claim["id"], "category_id": "cat-physical",
                    "label": {"en": "Synthetic concept", "th": "ตัวอย่างคำสังเคราะห์"},
                    "type": "concept",
                    "relationships": [{"id": "SYNTHETIC-NEW-EDGE", "target": "G000015",
                                       "strength": .8, "type": "associated_with",
                                       "rationale": "Synthetic positioning test"}]}
        pending, queue = apply_inventory(self.core, registry, [item], [decision])
        self.assertEqual(pending, self.core)
        self.assertEqual(queue[0]["reason"], "approved_passage_evidence_required")
        expanded, queue = apply_inventory(graph, registry, [item], [decision])
        self.assertFalse(queue)
        self.assertEqual(expanded["layout"][:len(graph["layout"])], graph["layout"])
        target = next(row["cluster_id"] for row in graph["spatial_memberships"] if row["concept_id"] == "G000015")
        self.assertEqual(expanded["spatial_memberships"][-1]["cluster_id"], target)
        self.assertEqual(expanded["concepts"][-1]["id"], decision["concept_id"])
        self.assertEqual(apply_inventory(expanded, registry, [item], [decision]), (expanded, []))
        decision["label"]["en"] = "Dune"
        same_size, queue = apply_inventory(graph, registry, [item], [decision])
        self.assertEqual(same_size, graph)
        self.assertEqual(queue[0]["reason"], "duplicate_term_review")

    def test_screening_is_deduplicated_and_retains_numeric_fields(self):
        import json
        item = {"quote": "Synthetic 2 m", "engine": "paddle", "numbers_and_units": ["2 m"]}
        response = {"finishReason": "STOP", "content": {"parts": [
            {"text": json.dumps({"claims": [item, item], "review_notes": ["Synthetic"]})},
        ]}}
        registry = {"SYNTHETIC": (*self.key, "synthetic.pdf", "hash")}
        output = screening_candidates({"SYNTHETIC": {"metadata": {"key": "SYNTHETIC"},
                                                      "response": {"candidates": [response]}}}, registry)
        self.assertEqual([row["record"] for row in output["SYNTHETIC"]["candidates"]], [item])

    def test_local_rollback_rejects_tampered_snapshot(self):
        graph, _ = self.run_review()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            first = atlas.snapshot(directory, self.manifest, graph)
            second = atlas.snapshot(directory, self.manifest, {**graph, "relationships": []})
            select_version(directory, first.name)
            select_version(directory, second.name)
            select_version(directory, first.name)
            self.assertEqual(atlas.read(directory / "CURRENT.json")["version"], first.name)
            (second / "relationships.json").write_text("[ ]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not match"):
                select_version(directory, second.name)
            self.assertEqual(atlas.read(directory / "CURRENT.json")["version"], first.name)

if __name__ == "__main__":
    unittest.main()
