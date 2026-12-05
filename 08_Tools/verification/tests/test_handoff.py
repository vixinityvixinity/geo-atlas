import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import fixture, write_json

from tgeo_tools import handoff
from tgeo_tools.loader import DEFAULT_WORKSPACE
from tgeo_tools.report import ERROR, INFO

REVISION = "r" * 64


def claim(cid, page, subject):
    return {"id": cid, "source_id": "SRC-A", "pdf_page": page, "printed_page": page + 7, "locator": "paragraph 1",
            "quote": f"Quote for {cid}.", "statement": f"Statement for {cid}.", "subject": subject,
            "audit_handoff": {"verdict": "supported"}}


def verification(c):
    return {"claim_id": c["id"], "source_id": c["source_id"], "pdf_page": c["pdf_page"], "revision": REVISION,
            "claim_sha256": handoff.claim_hash(c), "reviewer": "tester", "status": "verified", "transcript": c["quote"]}


def verdict(c, status="approved"):
    return {"claim_id": c["id"], "claim_sha256": handoff.claim_hash(c), "reviewer": "tester", "rationale": "ok",
            "status": status}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        _, self.core = fixture()
        self.c1 = claim("T-p0003-c01", 3, {"id": "G000002", "label": "Aeolian process"})
        self.c2 = claim("T-p0004-c01", 4, {"id": "dunes", "namespace": "viewer-v01", "label": "Sand dune"})
        self.c3 = claim("T-p0004-c02", 4, {"id": "T-p0004-c02", "label": "Gap", "namespace": handoff.UNMAPPED_NAMESPACE})
        self.claims = [self.c1, self.c2, self.c3]
        self.paths = {"claims": self.base / "claims.json", "verifications": self.base / "verifications.json",
                      "verdicts": self.base / "verdicts.json"}
        write_json(self.paths["claims"], self.claims)
        write_json(self.paths["verifications"], [verification(c) for c in self.claims])
        write_json(self.paths["verdicts"], [verdict(self.c1), verdict(self.c2)])

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, stage="adjudicated", batch="b1", **extra):
        files = {k: v for k, v in self.paths.items() if k in handoff.REQUIRED[stage]}
        files.update(extra)
        m = handoff.generate(batch, stage, self.base, files, self.core, "tester", "2026-12-04T00:00:00Z")
        path = self.base / f"{batch}.manifest.json"
        write_json(path, m)
        return m, path

    def run_preflight(self, path, **kw):
        return handoff.preflight(path, self.base, self.core, **kw)

    def codes(self, path, **kw):
        return self.run_preflight(path, **kw).codes(ERROR)

    def rewrite(self, role, rows):
        write_json(self.paths[role], rows)

    def digest_tree(self):
        import hashlib
        h = hashlib.sha256()
        for p in sorted(self.base.rglob("*")):
            if p.is_file():
                h.update(p.name.encode() + p.read_bytes())
        return h.hexdigest()


class StageTests(Base):
    def test_adjudicated_batch_passes_and_counts_mapping(self):
        m, path = self.make()
        r = self.run_preflight(path)
        self.assertTrue(r.ok(), r.to_text())
        self.assertEqual(m["counts"], {"claims": 3, "mapped": 2, "unresolved": 1, "verifications": 3, "verdicts": 2})
        self.assertEqual(m["unresolved"], ["T-p0004-c02"])
        self.assertEqual(r.stats["handoff"]["mapped"], 2)

    def test_screening_needs_only_claims(self):
        m, path = self.make("screening")
        self.assertEqual([i["role"] for i in m["inputs"]], ["claims"])
        self.assertTrue(self.run_preflight(path).ok())

    def test_scan_checked_stage(self):
        _, path = self.make("scan-checked")
        self.assertTrue(self.run_preflight(path).ok())

    def test_screening_manifest_must_not_carry_future_artifacts(self):
        m, path = self.make("screening")
        m["inputs"].append({"role": "verdicts", "path": "verdicts.json", "sha256": handoff.file_sha256(self.paths["verdicts"]), "records": 2})
        m["manifest_sha256"] = handoff.manifest_digest(m)
        write_json(path, m)
        self.assertIn("stage-input-unexpected", self.codes(path))

    def test_stage_missing_input(self):
        m, path = self.make()
        m["inputs"] = [i for i in m["inputs"] if i["role"] != "verdicts"]
        m["manifest_sha256"] = handoff.manifest_digest(m)
        write_json(path, m)
        self.assertIn("stage-input-missing", self.codes(path))

    def test_generate_refuses_missing_stage_input(self):
        with self.assertRaises(ValueError):
            handoff.generate("x", "adjudicated", self.base, {"claims": self.paths["claims"]}, self.core, "t")


class IncidentTests(Base):
    """Reproduces issue #5: verifications built for one claims file, supplied with another."""

    def test_wrong_claims_file_gives_one_mismatch_per_claim(self):
        _, path = self.make("scan-checked")
        revised = copy.deepcopy(self.claims)
        for c in revised:
            c["quote"] += " (older wording)"
        self.rewrite("claims", revised)
        found = self.codes(path)
        self.assertEqual(found.count("input-digest-mismatch"), 1)
        # swap the file back to a consistent but different revision: manifest rebuilt from the old verifications
        m = handoff.generate("b2", "scan-checked", self.base,
                             {"claims": self.paths["claims"], "verifications": self.paths["verifications"]}, self.core, "t", "2026-12-04T00:00:00Z")
        path2 = self.base / "b2.json"
        write_json(path2, m)
        r = self.run_preflight(path2)
        self.assertEqual(r.codes(ERROR).count("verification-hash-mismatch"), 3, r.to_text())
        self.assertTrue(all("current claim is" in f["message"] for f in r.findings))

    def test_diagnostics_name_artifact_and_expected_revision(self):
        _, path = self.make("scan-checked")
        self.paths["claims"].write_text(self.paths["claims"].read_text(encoding="utf-8") + " ", encoding="utf-8")
        f = self.run_preflight(path).findings[0]
        self.assertEqual(f["code"], "input-digest-mismatch")
        self.assertIn("claims: claims.json", f["location"])
        self.assertIn(handoff.file_sha256(self.paths["claims"]), f["message"])


class IntegrityTests(Base):
    def test_altered_bytes(self):
        _, path = self.make()
        text = self.paths["verifications"].read_text(encoding="utf-8")
        self.paths["verifications"].write_text(text.replace("tester", "someone"), encoding="utf-8")
        self.assertIn("input-digest-mismatch", self.codes(path))

    def test_missing_file(self):
        _, path = self.make()
        self.paths["verdicts"].unlink()
        self.assertIn("input-missing", self.codes(path))

    def test_altered_manifest(self):
        m, path = self.make()
        m["counts"]["mapped"] = 3
        write_json(path, m)
        self.assertIn("manifest-altered", self.codes(path))

    def test_count_and_unresolved_declarations_checked(self):
        m, path = self.make()
        m["counts"]["mapped"] = 3
        m["unresolved"] = []
        m["manifest_sha256"] = handoff.manifest_digest(m)
        write_json(path, m)
        found = self.codes(path)
        self.assertIn("count-mismatch", found)
        self.assertIn("unresolved-list-mismatch", found)

    def test_incompatible_schema_and_algorithm(self):
        m, path = self.make()
        bad = dict(m, schema_version=2)
        write_json(path, bad)
        self.assertEqual(self.codes(path), ["manifest-version"])
        bad = dict(m, claim_hash=dict(m["claim_hash"], version=2))
        bad["manifest_sha256"] = handoff.manifest_digest(bad)
        write_json(path, bad)
        self.assertIn("claim-hash-algorithm", self.codes(path))
        write_json(path, {"schema": "other"})
        self.assertEqual(self.codes(path), ["manifest-schema"])

    def test_unreadable_manifest(self):
        path = self.base / "bad.json"
        path.write_text("{", encoding="utf-8")
        self.assertEqual(self.codes(path), ["manifest-unreadable"])

    def test_claim_added_or_removed_since_manifest(self):
        m, path = self.make()
        extra = claim("T-p0005-c01", 5, {"id": "G000002"})
        m["inputs"][0]["sha256"] = "0" * 64
        # rebuild a manifest, then change the claims file consistently with a new digest but not the manifest's claim list
        write_json(self.paths["claims"], self.claims + [extra])
        m2 = dict(m)
        for i in m2["inputs"]:
            if i["role"] == "claims":
                i["sha256"] = handoff.file_sha256(self.paths["claims"])
                i["records"] = 4
        m2["manifest_sha256"] = handoff.manifest_digest(m2)
        write_json(path, m2)
        self.assertIn("claim-not-in-manifest", self.codes(path))

    def test_source_page_range(self):
        bad = claim("T-p0099-c01", 99, {"id": "G000002"})
        write_json(self.paths["claims"], [bad])
        write_json(self.paths["verifications"], [verification(bad)])
        write_json(self.paths["verdicts"], [verdict(bad)])
        _, path = self.make()
        self.assertIn("claim-page-out-of-range", self.codes(path))

    def test_parent_baseline_checked(self):
        parent = self.base / "parent.json"
        write_json(parent, self.claims)
        m, path = self.make(**{"parent-claims": parent})
        self.assertIn("parent_claim_sha256", m["claims"][0])
        self.assertTrue(self.run_preflight(path).ok())
        changed = copy.deepcopy(self.claims)
        changed[0]["statement"] = "A different baseline."
        write_json(parent, changed)
        self.assertIn("input-digest-mismatch", self.codes(path))


class VerificationAndVerdictTests(Base):
    def test_stale_verdict(self):
        stale = verdict(self.c1)
        stale["claim_sha256"] = "f" * 64
        self.rewrite("verdicts", [stale, verdict(self.c2)])
        _, path = self.make()
        self.assertIn("verdict-stale", self.codes(path))

    def test_duplicate_verdict_and_verification_replays(self):
        self.rewrite("verdicts", [verdict(self.c1), verdict(self.c1), verdict(self.c2)])
        self.rewrite("verifications", [verification(c) for c in self.claims] + [verification(self.c1)])
        _, path = self.make()
        found = self.codes(path)
        self.assertIn("verdict-replay", found)
        self.assertIn("verification-replay", found)

    def test_verdict_for_unresolved_claim_is_refused(self):
        self.rewrite("verdicts", [verdict(self.c1), verdict(self.c2), verdict(self.c3)])
        _, path = self.make()
        self.assertIn("verdict-for-unresolved-claim", self.codes(path))

    def test_rejected_verdict_for_unresolved_claim_also_refused(self):
        self.rewrite("verdicts", [verdict(self.c3, "rejected")])
        _, path = self.make()
        self.assertIn("verdict-for-unresolved-claim", self.codes(path))

    def test_approval_needs_verified_excerpt(self):
        bad = verification(self.c1)
        bad["status"] = "rejected"
        self.rewrite("verifications", [bad, verification(self.c2), verification(self.c3)])
        _, path = self.make()
        self.assertIn("verdict-without-verification", self.codes(path))

    def test_orphans_and_page_mismatch(self):
        ghost = dict(self.c1, id="T-ghost")
        v = verification(self.c2)
        v["pdf_page"] = 9
        self.rewrite("verifications", [verification(ghost), v, verification(self.c1), verification(self.c3)])
        self.rewrite("verdicts", [verdict(ghost)])
        _, path = self.make()
        found = self.codes(path)
        for code in ("verification-orphan", "verification-page-mismatch", "verdict-orphan"):
            self.assertIn(code, found)

    def test_revision_conflict_on_one_page(self):
        other = verification(self.c3)
        other["revision"] = "s" * 64
        self.rewrite("verifications", [verification(self.c1), verification(self.c2), other])
        _, path = self.make("scan-checked")
        self.assertIn("verification-revision-conflict", self.codes(path))

    def test_transcript_and_status_required(self):
        v = verification(self.c1)
        v["transcript"] = " "
        w = verification(self.c2)
        w["status"] = "maybe"
        self.rewrite("verifications", [v, w, verification(self.c3)])
        _, path = self.make("scan-checked")
        found = self.codes(path)
        self.assertIn("verification-transcript", found)
        self.assertIn("verification-status", found)


class ReplayLedgerTests(Base):
    def test_ledger_replay_rules(self):
        m, path = self.make()
        ledger = self.base / "ledger.json"
        self.assertTrue(self.run_preflight(path, ledger=ledger).ok())
        handoff.record_applied(ledger, m)
        r = self.run_preflight(path, ledger=ledger)
        self.assertTrue(r.ok())
        self.assertIn("already-applied", r.codes(INFO))
        # same batch id, different content
        self.rewrite("verdicts", [verdict(self.c1, "rejected"), verdict(self.c2)])
        m2, path2 = self.make(batch="b1")
        self.assertIn("batch-id-replay", self.codes(path2, ledger=ledger))
        with self.assertRaises(ValueError):
            handoff.record_applied(ledger, m2)

    def test_preflight_never_writes_the_ledger(self):
        _, path = self.make()
        ledger = self.base / "ledger.json"
        self.run_preflight(path, ledger=ledger)
        self.assertFalse(ledger.exists())


FAKE_INGEST = """import json, sys
from pathlib import Path
marker = Path(__file__).with_name("ingest-ran.txt")
marker.write_text(" ".join(sys.argv[1:]), encoding="utf-8")
print(json.dumps({"graph": {"claims": 2}, "review_queue": [{"reason": "unresolved_alias"}]}))
"""


class NoWriteOnFailureTests(Base):
    def setUp(self):
        super().setUp()
        self.script = self.base / "fake_ingest.py"
        self.script.write_text(FAKE_INGEST, encoding="utf-8")
        self.marker = self.base / "ingest-ran.txt"

    def test_failed_preflight_starts_nothing_and_changes_nothing(self):
        _, path = self.make()
        self.paths["verdicts"].write_text("[]", encoding="utf-8")  # altered bytes
        before = self.digest_tree()
        r = handoff.ingest_dry_run(path, self.base, self.core, self.script)
        self.assertFalse(r.ok())
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.digest_tree(), before)
        self.assertIn("not started", r.stats["ingest_dry_run"])

    def test_passing_preflight_runs_dry_run_with_manifest_files(self):
        _, path = self.make()
        r = handoff.ingest_dry_run(path, self.base, self.core, self.script)
        self.assertTrue(r.ok(), r.to_text())
        args = self.marker.read_text(encoding="utf-8")
        self.assertIn("--dry-run", args)
        self.assertIn(str(self.paths["verdicts"]), args)
        self.assertEqual(r.stats["ingest_dry_run"]["queue_reasons"], {"unresolved_alias": 1})

    def test_generate_cli_style_failure_is_detected_by_preflight(self):
        # a manifest built from a wrong file is never accepted by preflight
        wrong = copy.deepcopy(self.claims)
        wrong[0]["statement"] = "older"
        wrong_path = self.base / "wrong-claims.json"
        write_json(wrong_path, wrong)
        m = handoff.generate("w", "scan-checked", self.base,
                             {"claims": wrong_path, "verifications": self.paths["verifications"]}, self.core, "t")
        path = self.base / "w.json"
        write_json(path, m)
        self.assertIn("verification-hash-mismatch", self.codes(path))


class IngestCompatibilityTests(unittest.TestCase):
    def test_claim_hash_equals_atlas_ingest(self):
        script = DEFAULT_WORKSPACE / "08_Tools" / "atlas_ingest.py"
        if not script.is_file():
            self.skipTest("atlas_ingest.py not in this workspace")
        import importlib.util
        import sys
        old = list(sys.path)
        try:
            spec = importlib.util.spec_from_file_location("atlas_ingest_under_test", script)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        finally:
            sys.path[:] = old
        sample = {"id": "X", "quote": "ภาษาไทย ÷ 2", "n": 1.5, "nested": {"b": [1, None], "a": True}}
        self.assertEqual(handoff.claim_hash(sample), module.digest(module.encode(sample)))


class RealSupportedBatchTests(unittest.TestCase):
    """The 25-claim supported batch from issue #5, when its files are present."""

    SUPPORTED = "08_Tools/factual-audit-supported-2026-12-02.{}.json"

    @classmethod
    def setUpClass(cls):
        cls.ws = DEFAULT_WORKSPACE
        cls.files = {k: cls.ws / cls.SUPPORTED.format(k) for k in ("review", "scan-checked", "verifications")}
        if not all(p.is_file() for p in cls.files.values()):
            raise unittest.SkipTest("supported batch files not in this workspace")
        from tgeo_tools.loader import discover_core
        found = discover_core(cls.ws)
        if not found:
            raise unittest.SkipTest("no Core data")
        cls.core = found[0].load()[1]

    def build(self, claims_key):
        m = handoff.generate("supported-test", "scan-checked", self.ws,
                             {"claims": self.files[claims_key], "verifications": self.files["verifications"]},
                             self.core, "test", "2026-12-04T00:00:00Z")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            write_json(path, m)
            return m, handoff.preflight(path, self.ws, self.core)

    def test_review_file_reproduces_25_mismatches(self):
        _, r = self.build("review")
        self.assertEqual(r.codes(ERROR).count("verification-hash-mismatch"), 25)

    def test_scan_checked_passes_with_23_mapped_and_2_unresolved(self):
        m, r = self.build("scan-checked")
        self.assertTrue(r.ok(), r.to_text())
        self.assertEqual((m["counts"]["claims"], m["counts"]["mapped"], m["counts"]["unresolved"]), (25, 23, 2))
        self.assertEqual(m["unresolved"], ["HUM-04-p0041-c01", "PHYS-03-p0013-c01"])


if __name__ == "__main__":
    unittest.main()
