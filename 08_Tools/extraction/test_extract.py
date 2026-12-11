"""Unit tests, plus checks on the real pilot when the local OCR batch and audit files exist."""
import copy
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import extract

PILOT = Path(__file__).resolve().parent / "pilot"
LOCAL = (extract.BATCH.is_dir() and (extract.TOOLS / "atlas-snapshots" / extract.AUDIT_SNAPSHOT).is_dir()
         and (PILOT / "pilot-inventory.json").is_file())


class Pure(unittest.TestCase):
    def test_line_ranges(self):
        self.assertEqual(extract.line_numbers("2-4,7", 9), [2, 3, 4, 7])
        for bad in ("0", "5-4x", "8-10", "4-3"):
            with self.assertRaises(ValueError):
                extract.line_numbers(bad, 9)

    def test_containment_ignores_spacing_and_sara_am(self):
        self.assertEqual(extract.contained("น้ำ ท่วม", "ภาวะน้ําท่วมขัง"), 1.0)
        self.assertEqual(extract.contained("abcdefgh", "zzzz"), 0.0)

    def test_proposals_merge_by_key_or_label(self):
        rows = [{"key": "new:a", "en": "Rift valley", "th": "หุบเขาทรุด", "reader_file": "1"},
                {"key": "new:b", "en": "rift-valley", "th": "x", "synonyms": ["graben"], "reader_file": "2"}]
        merged, alias, log = extract.merge_proposals(rows)
        self.assertEqual(list(merged), ["a"])
        self.assertEqual(alias["b"], "a")
        self.assertEqual(len(log), 1)

    def test_quarantined_claim_is_never_promoted(self):
        text = "ข้อความอ้างสิทธิ์ที่ยังไม่ได้รับการยืนยันทางวิทยาศาสตร์"
        item = {"source_text": text, "audit": [], "review_status": "pending_editorial"}
        claim = {"claim_id": "X-c01", "verdict": "unresolved", "state": "quarantined_unresolved",
                 "original_thai": text, "finding": "speculation"}
        extract._link_audit([item], [claim])
        self.assertEqual(item["review_status"], "quarantined")
        self.assertIsNone(item["audit"][0]["reviewed_correction"])
        self.assertIsNone(item["audit"][0]["unadmitted_finding"])


@unittest.skipUnless(LOCAL, "needs the local OCR batch, audit snapshot and built pilot")
class RealPilot(unittest.TestCase):
    def setUp(self):  # the committed pilot predates later ingestion
        folder = Path(__file__).resolve().parent / "fixtures" / "core-before-night01"
        files = extract.load(folder / "manifest.json")["files"]
        pinned = {k: extract.load(folder / v) for k, v in files.items()}
        patcher = patch.object(extract, "core", lambda: copy.deepcopy(pinned))
        patcher.start()
        self.addCleanup(patcher.stop)

    def copy(self, folder):
        out = Path(folder) / "pilot"
        shutil.copytree(PILOT, out, ignore=shutil.ignore_patterns("work"))
        return out

    def test_rebuild_is_byte_identical_and_valid(self):
        with tempfile.TemporaryDirectory() as folder:
            out = self.copy(folder)
            extract.build(out)
            for path in out.glob("*.json"):
                self.assertEqual(path.read_bytes(), (PILOT / path.name).read_bytes(), path.name)
            self.assertEqual(extract.validate(out)[0], [])

    def test_ids_survive_a_reordered_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            out = self.copy(folder)
            before = {i["id"]: i["source_text"] for i in extract.load(out / "pilot-inventory.json")}
            path = sorted((out / "reader").glob("*.json"))[0]
            data = extract.load(path)
            for page in data["pages"]:
                page["items"].reverse()
            extract.write(path, data)
            extract.build(out)
            after = {i["id"]: i["source_text"] for i in extract.load(out / "pilot-inventory.json")}
            self.assertEqual(before, after)

    def test_validator_catches_damage(self):
        with tempfile.TemporaryDirectory() as folder:
            out = self.copy(folder)
            items = extract.load(out / "pilot-inventory.json")
            bad = copy.deepcopy(next(i for i in items if "reused_from" not in i["provenance"]))
            bad["concept_mapping"]["ref"] = "G999999"
            extract.write(out / "pilot-inventory.json", items + [bad])
            errors = "\n".join(extract.validate(out)[0])
            self.assertIn("duplicate inventory id", errors)
            self.assertIn("unknown concept reference G999999", errors)

    def test_selection_is_repeatable(self):
        self.assertEqual(extract.select(extract.ledger()), extract.load(PILOT / "selection.json"))


if __name__ == "__main__":
    unittest.main()
