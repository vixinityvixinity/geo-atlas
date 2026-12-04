"""Prove that 08_Tools/atlas_ingest.py is idempotent for a given set of inputs.

The ingestion tool is run twice against a throwaway SQLite state (optionally a
copy of an existing one) and a throwaway snapshot folder. The second run must
leave everything the same: the JSON report, the logical database content and
the snapshot folder. The real state, snapshots and CURRENT.json pointer are
never touched.
"""
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from .report import Report

MANAGED = {"--state", "--snapshot-dir", "--dry-run", "--activate", "--select-version"}


def db_digest(path):
    """table -> sha256 of its rows, sorted, so row order and page layout do not matter."""
    out = {}
    if not Path(path).exists():
        return out
    con = sqlite3.connect(f"file:{Path(path).resolve().as_posix()}?mode=ro", uri=True)
    try:
        tables = [t for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for t in tables:
            rows = sorted(repr(row) for row in con.execute(f'SELECT * FROM "{t}"'))
            out[t] = {"rows": len(rows), "sha256": hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()}
    finally:
        con.close()
    return out


def tree_digest(root):
    h = hashlib.sha256()
    root = Path(root)
    files = sorted(p for p in root.rglob("*") if p.is_file()) if root.exists() else []
    for p in files:
        h.update(p.relative_to(root).as_posix().encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return {"files": len(files), "sha256": h.hexdigest()}


def _normalize(text, tmp):
    for form in {str(tmp), Path(tmp).as_posix(), str(tmp).replace("\\", "\\\\")}:
        text = text.replace(form, "<tmp>")
    return text


def check(workspace, ingest_args, script=None, from_state=None, snapshots=True, timeout=1800):
    r = Report()
    workspace = Path(workspace)
    script = Path(script) if script else workspace / "08_Tools" / "atlas_ingest.py"
    bad = [a for a in ingest_args if a.split("=")[0] in MANAGED]
    if bad:
        r.error("ingest", "managed-argument", f"{', '.join(bad)} are set by this check; leave them out")
        return r
    if not script.is_file():
        r.info("ingest", "ingest-tool-missing", f"{script} not found; idempotence not checked")
        return r
    with tempfile.TemporaryDirectory(prefix="tgeo-idem-") as tmp:
        state = Path(tmp) / "state.sqlite"
        snaps = Path(tmp) / "snapshots"
        if from_state:
            shutil.copy2(from_state, state)
        cmd = [sys.executable, "-B", "-X", "utf8", str(script), *ingest_args, "--state", str(state)]
        if snapshots:
            cmd += ["--snapshot-dir", str(snaps)]
        runs = []
        for attempt in (1, 2):
            proc = subprocess.run(cmd, cwd=workspace, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
            if proc.returncode:
                r.error("ingest", "ingest-failed", f"run {attempt} exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[-800:]}")
                return r
            runs.append({"report": _normalize(proc.stdout.strip(), tmp), "db": db_digest(state), "snapshots": tree_digest(snaps)})
        first, second = runs
        try:
            same_report = json.loads(first["report"]) == json.loads(second["report"])
        except ValueError:
            same_report = first["report"] == second["report"]
        if not same_report:
            r.error("ingest", "ingest-report-changed", "the second run printed a different report")
        if first["db"] != second["db"]:
            changed = sorted(t for t in set(first["db"]) | set(second["db"]) if first["db"].get(t) != second["db"].get(t))
            r.error("ingest", "ingest-state-changed", f"the second run changed tables: {', '.join(changed)}")
        if first["snapshots"] != second["snapshots"]:
            r.error("ingest", "ingest-snapshot-changed", "the second run changed the snapshot folder")
        if r.ok():
            r.info("ingest", "idempotent", "two runs gave the same report, database content and snapshots")
        r.stats["ingest_idempotence"] = {"command": [Path(c).name if i < 4 else c for i, c in enumerate(cmd)],
                                         "database": second["db"], "snapshots": second["snapshots"]}
    return r
