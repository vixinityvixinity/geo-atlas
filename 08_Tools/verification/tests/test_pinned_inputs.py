import hashlib
import json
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
        self.assertEqual(cpi.main(["--root", str(REPO)]), 0)


if __name__ == "__main__":
    unittest.main()
