import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401

from tgeo_tools import ingest_idempotence
from tgeo_tools.report import ERROR, INFO

# A stand-in for atlas_ingest.py with the same command line and storage shape.
GOOD = r'''
import argparse, hashlib, json, sqlite3
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument("--batch", action="append", default=[])
p.add_argument("--state"); p.add_argument("--snapshot-dir")
a = p.parse_args()
db = sqlite3.connect(a.state)
db.execute("CREATE TABLE IF NOT EXISTS readings (source TEXT, page INTEGER, digest TEXT, PRIMARY KEY (source, page, digest))")
for b in a.batch:
    db.execute("INSERT OR IGNORE INTO readings VALUES (?, ?, ?)", ("SRC", 1, hashlib.sha256(b.encode()).hexdigest()))
db.commit()
rows = db.execute("SELECT count(*) FROM readings").fetchone()[0]
report = {"pages": rows}
if a.snapshot_dir:
    version = hashlib.sha256(str(rows).encode()).hexdigest()[:12]
    target = Path(a.snapshot_dir) / version
    target.mkdir(parents=True, exist_ok=True)
    (target / "manifest.json").write_text(json.dumps({"rows": rows}))
    report["snapshot"] = str(target)
print(json.dumps(report, sort_keys=True))
'''

BAD = GOOD.replace("INSERT OR IGNORE INTO readings VALUES (?, ?, ?)\", (\"SRC\", 1,",
                   "INSERT OR IGNORE INTO readings VALUES (?, ?, ?)\", (\"SRC\", __import__('time').time_ns(),")


class IdempotenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        (self.ws / "08_Tools").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, source, args=("--batch", "b1"), **kw):
        (self.ws / "08_Tools" / "atlas_ingest.py").write_text(source, encoding="utf-8")
        return ingest_idempotence.check(self.ws, list(args), **kw)

    def test_idempotent_tool_passes(self):
        r = self.run_check(GOOD)
        self.assertTrue(r.ok(), r.to_text())
        self.assertIn("idempotent", r.codes(INFO))
        self.assertEqual(r.stats["ingest_idempotence"]["database"]["readings"]["rows"], 1)

    def test_non_idempotent_tool_fails(self):
        r = self.run_check(BAD)
        self.assertIn("ingest-state-changed", r.codes(ERROR))
        self.assertIn("ingest-report-changed", r.codes(ERROR))
        self.assertIn("ingest-snapshot-changed", r.codes(ERROR))

    def test_existing_state_is_copied_not_modified(self):
        import sqlite3
        state = self.ws / "real.sqlite"
        con = sqlite3.connect(state)
        con.execute("CREATE TABLE readings (source TEXT, page INTEGER, digest TEXT, PRIMARY KEY (source, page, digest))")
        con.execute("INSERT INTO readings VALUES ('SRC', 9, 'old')")
        con.commit()
        con.close()
        before = state.read_bytes()
        r = self.run_check(GOOD, from_state=state)
        self.assertTrue(r.ok(), r.to_text())
        self.assertEqual(r.stats["ingest_idempotence"]["database"]["readings"]["rows"], 2)
        self.assertEqual(state.read_bytes(), before)

    def test_managed_arguments_refused(self):
        self.assertIn("managed-argument", self.run_check(GOOD, args=("--state", "x")).codes(ERROR))

    def test_failure_reported(self):
        self.assertIn("ingest-failed", self.run_check("raise SystemExit('boom')").codes(ERROR))

    def test_missing_tool_is_skipped(self):
        r = ingest_idempotence.check(self.ws, [])
        self.assertIn("ingest-tool-missing", r.codes(INFO))


if __name__ == "__main__":
    unittest.main()
