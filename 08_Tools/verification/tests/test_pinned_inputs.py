import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import check_pinned_inputs as cpi

REPO = Path(__file__).resolve().parents[3]


def _h(b):
    return hashlib.sha256(b).hexdigest()


class PinnedInputsTest(unittest.TestCase):
    def _make(self, root):
        snap = "08_Tools/atlas-snapshots/v1-x"
        files = {f"{snap}/manifest.json": b"{}", f"{snap}/claims.json": b"[1]",
                 "08_Tools/atlas-snapshots/CURRENT.json": b'{"version": "v1-x"}',
                 "core/a.json": b"a"}
        for rel, data in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        return {"active_content_integration": {
            "snapshot_version": "v1-x", "snapshot_directory": snap,
            "pointer": {"path": "08_Tools/atlas-snapshots/CURRENT.json", "file_sha256": _h(files["08_Tools/atlas-snapshots/CURRENT.json"])},
            "manifest": {"path": f"{snap}/manifest.json", "file_sha256": _h(b"{}")},
            "snapshot_file_sha256": {"manifest.json": _h(b"{}"), "claims.json": _h(b"[1]")},
            "core_baseline": [{"path": "core/a.json", "file_sha256": _h(b"a")}]}}

    def test_clean_passes(self):
        with tempfile.TemporaryDirectory() as d:
            res, probs = cpi.check(d, self._make(Path(d)))
            self.assertEqual({r["status"] for r in res}, {"ok"})
            self.assertEqual(len(res), 4)
            self.assertEqual(probs, [])

    def test_detects_mismatch_missing_extra_and_pointer(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            h = self._make(root)
            (root / "08_Tools/atlas-snapshots/v1-x/claims.json").write_bytes(b"[2]")
            (root / "core/a.json").unlink()
            (root / "08_Tools/atlas-snapshots/v1-x/stray.json").write_bytes(b"x")
            (root / "08_Tools/atlas-snapshots/CURRENT.json").write_text('{"version": "v1-y"}')
            res, probs = cpi.check(d, h)
            status = {r["path"]: r["status"] for r in res}
            self.assertEqual(status["08_Tools/atlas-snapshots/v1-x/claims.json"], "mismatch")
            self.assertEqual(status["core/a.json"], "missing")
            self.assertEqual(status["08_Tools/atlas-snapshots/CURRENT.json"], "mismatch")
            self.assertEqual(len(probs), 2)

    def test_repository_pinned_inputs(self):
        handoff = REPO / cpi.DEFAULT_HANDOFF
        if not handoff.is_file():
            self.skipTest("handoff not present in this checkout")
        if not (REPO / "08_Tools/content-integration-result-2026-12-05.json").is_file():
            self.assertEqual(cpi.main(["--root", str(REPO)]), 0)
            return

        # Reconstruct the pre-integration inputs from the recorded byte-for-byte backup.
        # The original checker must still pass against that baseline.
        sys.path.insert(0, str(REPO / "08_Tools"))
        from stage_content_integration import VERSION, audited_records, graph, preflight, stage
        fixtures = Path(__file__).parent / "fixtures/pinned_core_before_integration"
        contract = json.loads(handoff.read_text(encoding="utf-8"))
        paths = [(rel, REPO / rel) for _, rel, _ in cpi.expected_files(contract)]
        paths += [(cpi.DEFAULT_HANDOFF, handoff)]
        quarantine = contract["quarantine"]["list"]["path"]
        paths += [(quarantine, REPO / quarantine)]
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory)
            for rel, source in paths:
                target = baseline / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                backup = fixtures / source.name
                if rel in {"03_Atlas_Core/data/claims.json", "03_Atlas_Core/data/concepts.json", "03_Atlas_Core/data/manifest.json",
                          "03_Atlas_Core/data/vocabulary.json", "03_Atlas_Core/data/relationships.json"}:
                    source = backup
                shutil.copyfile(source, target)
            self.assertEqual(cpi.main(["--root", str(baseline)]), 0)
            pointer = baseline / contract["active_content_integration"]["pointer"]["path"]
            pointer.unlink()
            snapshot, excluded = preflight(baseline, VERSION)
            _, integrated = graph(REPO / "03_Atlas_Core/data")
            supported, findings, originals = audited_records(baseline, snapshot, integrated, excluded)
            legacy = json.loads((fixtures / "claims.json").read_text(encoding="utf-8"))
            historical_claims = legacy + supported
            # This historical import stays intact when later approved content is appended.
            # A later scan check (apply_scan_check.py) may add a `scan_check` note to a pinned claim; nothing else changes.
            self.assertEqual([{k: v for k, v in c.items() if k != "scan_check"} for c in integrated["claims"][:len(historical_claims)]],
                             historical_claims)
            # Findings that later approved ingestion appends (with their own sources) follow the pinned ones.
            # A later independent review (apply_independent_review.py) may reword a pinned finding in place; it then
            # keeps the pinned wording as superseded_statement. Everything else in the pinned record must be unchanged.
            reviewed = []
            for row in integrated["scientific_findings"][:len(findings)]:
                if "scientific_review" in row:
                    row = {k: v for k, v in row.items() if k not in ("scientific_review",)}
                    row["statement"] = row.pop("superseded_statement")
                    row["scientific_sources"] = row["scientific_sources"][:-1]
                reviewed.append(row)
            self.assertEqual(reviewed, findings)
            self.assertEqual(integrated["finding_sources"][:len(originals)], originals)
            for name in ("claims", "coverage", "scientific_findings", "finding_sources", "manifest"):
                self.assertEqual((REPO / f"03_Atlas_Core/data/{name}.json").read_bytes(),
                                 (REPO / f"04_Website/src/data/{name}.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "outside the approved"):
                preflight(baseline, "v1-wrong")
            finding_path = baseline / contract["active_content_integration"]["snapshot_directory"] / "scientific_findings.json"
            finding_path.write_bytes(b"[]")
            output = baseline / "must-not-exist"
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                stage(REPO, baseline, output, VERSION, False)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
