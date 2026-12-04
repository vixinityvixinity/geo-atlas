"""Audit handoff manifest and fail-closed preflight.

A handoff manifest names the exact input files of one audit batch, their byte
digests, and the per-claim hashes that `08_Tools/atlas_ingest.py` computes. The
preflight recomputes everything from the files on disk and refuses a batch
whose artifacts do not belong together. It never writes and never calls the
ingestion tool; `ingest_dry_run` does that only after preflight passes.

Two kinds of digest are kept apart:
  file digests   sha256 of a file's raw bytes (`inputs[].sha256`)
  claim hashes   sha256 of one claim object, exactly as atlas_ingest.py does:
                 json.dumps(claim, ensure_ascii=False, sort_keys=True,
                 allow_nan=False).encode("utf-8")   (default separators)

Stages say which artifacts must exist:
  screening     claims
  scan-checked  claims + verifications
  adjudicated   claims + verifications + verdicts
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .report import Report

SCHEMA = "tgeo-audit-handoff"
SCHEMA_VERSION = 1
CLAIM_HASH = {"algorithm": "sha256", "version": 1,
              "encoding": "json.dumps(claim, ensure_ascii=False, sort_keys=True, allow_nan=False).encode('utf-8')",
              "scope": "entire claim object"}
STAGES = ("screening", "scan-checked", "adjudicated")
REQUIRED = {"screening": {"claims"},
            "scan-checked": {"claims", "verifications"},
            "adjudicated": {"claims", "verifications", "verdicts"}}
OPTIONAL_ROLES = {"parent-claims", "checkpoint", "queue"}
UNMAPPED_NAMESPACE = "factual-audit-unmapped"
VERDICT_STATUS = {"approved", "rejected", "corrected"}
VERIFICATION_STATUS = {"verified", "rejected"}
CHECK = "handoff"


# ------------------------------------------------------------------ digests
def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def claim_hash(claim):
    data = json.dumps(claim, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def manifest_digest(manifest):
    """Digest of the manifest content without its own digest field."""
    body = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


# --------------------------------------------------------------- core lookup
class CoreIndex:
    def __init__(self, data):
        self.concepts = {c["id"] for c in data.get("concepts", [])}
        self.aliases = {(a["namespace"], a["legacy_id"]): a["concept_id"] for a in data.get("id_aliases", [])}
        self.sources = {s["id"]: s.get("pdf_page_count") for s in data.get("sources", [])}

    def resolve(self, ref):
        """Permanent concept ID for a subject/related reference, or None. Same rule as lookup.resolve."""
        if not isinstance(ref, dict):
            return None
        ident, ns = ref.get("id"), ref.get("namespace", "viewer-v01")
        if ns == UNMAPPED_NAMESPACE:
            return None
        if ident in self.concepts:
            return ident
        return self.aliases.get((ns, ident))


def _rel(path, base):
    try:
        return Path(path).resolve().relative_to(Path(base).resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


# ----------------------------------------------------------------- generate
def generate(batch_id, stage, base, files, core, producer, created=None, ledger_note=None):
    """Build a manifest from files on disk.

    files maps role -> path; roles are claims, verifications, verdicts, parent-claims,
    checkpoint, queue. Paths are stored relative to `base` (the workspace root).
    Raises ValueError for anything that cannot produce a consistent manifest.
    """
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {', '.join(STAGES)}")
    missing = REQUIRED[stage] - set(files)
    if missing:
        raise ValueError(f"stage {stage} needs: {', '.join(sorted(missing))}")
    unknown = set(files) - REQUIRED["adjudicated"] - OPTIONAL_ROLES
    if unknown:
        raise ValueError(f"unknown roles: {', '.join(sorted(unknown))}")
    index = CoreIndex(core)
    inputs = []
    for role in sorted(files):
        path = Path(files[role])
        if not path.is_file():
            raise ValueError(f"{role}: {path} does not exist")
        entry = {"role": role, "path": _rel(path, base), "sha256": file_sha256(path)}
        if role in {"claims", "verifications", "verdicts", "parent-claims"}:
            rows = read_json(path)
            if not isinstance(rows, list):
                raise ValueError(f"{role}: expected a JSON array")
            entry["records"] = len(rows)
        inputs.append(entry)
    claims = read_json(files["claims"])
    parent = {}
    if "parent-claims" in files:
        parent = {row["id"]: claim_hash(row) for row in read_json(files["parent-claims"])}
    verifs = {}
    if "verifications" in files:
        for row in read_json(files["verifications"]):
            if "claim_id" in row:
                verifs[row["claim_id"]] = row
    verdicts = {row["claim_id"]: row for row in read_json(files["verdicts"])} if "verdicts" in files else {}
    entries, mapped, unresolved = [], 0, []
    for c in claims:
        subject = index.resolve(c.get("subject"))
        related = index.resolve(c.get("related")) if c.get("related") else None
        ok = subject is not None and (not c.get("related") or related is not None)
        mapped += ok
        if not ok:
            unresolved.append(c["id"])
        row = {"id": c["id"], "claim_sha256": claim_hash(c), "source_id": c["source_id"], "pdf_page": c["pdf_page"],
               "mapped": ok}
        if c["id"] in parent:
            row["parent_claim_sha256"] = parent[c["id"]]
        if c["id"] in verifs:
            row["verification"] = {"status": verifs[c["id"]].get("status"), "revision": verifs[c["id"]].get("revision")}
        if c["id"] in verdicts:
            row["verdict"] = verdicts[c["id"]].get("status")
        entries.append(row)
    manifest = {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "batch_id": batch_id,
        "stage": stage,
        "producer": producer,
        "created": created or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim_hash": CLAIM_HASH,
        "inputs": inputs,
        "claims": entries,
        "counts": {"claims": len(claims), "mapped": mapped, "unresolved": len(unresolved),
                   "verifications": len(verifs), "verdicts": len(verdicts)},
        "unresolved": sorted(unresolved),
    }
    manifest["manifest_sha256"] = manifest_digest(manifest)
    return manifest


# ---------------------------------------------------------------- preflight
def _fail(r, code, message, location):
    r.error(CHECK, code, message, location)


def preflight(manifest_path, base, core, ledger=None):
    """Validate a manifest against the files on disk. Reads only. Returns a Report."""
    r = Report()
    manifest_path, base = Path(manifest_path), Path(base)
    try:
        m = read_json(manifest_path)
    except (OSError, ValueError) as exc:
        _fail(r, "manifest-unreadable", f"{manifest_path}: {exc}", str(manifest_path))
        return r
    where = manifest_path.name
    if not isinstance(m, dict) or m.get("schema") != SCHEMA:
        _fail(r, "manifest-schema", f"expected schema {SCHEMA!r}", where)
        return r
    if m.get("schema_version") != SCHEMA_VERSION:
        _fail(r, "manifest-version", f"schema_version {m.get('schema_version')!r} is not supported (this tool reads {SCHEMA_VERSION})", where)
        return r
    for key in ("batch_id", "stage", "producer", "created", "claim_hash", "inputs", "claims", "counts", "manifest_sha256"):
        if key not in m:
            _fail(r, "manifest-field-missing", f"missing {key}", where)
    if r.count("error"):
        return r
    if m["stage"] not in STAGES:
        _fail(r, "manifest-stage", f"unknown stage {m['stage']!r}", where)
        return r
    if manifest_digest(m) != m["manifest_sha256"]:
        _fail(r, "manifest-altered", "manifest content does not match its manifest_sha256", where)
    if m["claim_hash"] != CLAIM_HASH:
        _fail(r, "claim-hash-algorithm", "claim hash algorithm or version differs from the one atlas_ingest.py uses; regenerate the manifest with this tool", where)
        return r

    roles = {}
    for entry in m["inputs"]:
        role = entry.get("role")
        if role in roles:
            _fail(r, "input-duplicate-role", f"role {role} listed twice", where)
        roles[role] = entry
    missing = REQUIRED[m["stage"]] - set(roles)
    if missing:
        _fail(r, "stage-input-missing", f"stage {m['stage']} requires {', '.join(sorted(missing))}", where)
    for role in set(roles) - REQUIRED["adjudicated"] - OPTIONAL_ROLES:
        _fail(r, "input-unknown-role", f"unknown role {role}", where)
    extra_future = set(roles) & ({"verifications", "verdicts"} - REQUIRED[m["stage"]])
    for role in sorted(extra_future):
        _fail(r, "stage-input-unexpected", f"stage {m['stage']} must not carry {role} yet", where)

    data = {}
    for role, entry in sorted(roles.items(), key=lambda kv: str(kv[0])):
        path = base / entry.get("path", "")
        label = f"{role}: {entry.get('path')}"
        if not path.is_file():
            _fail(r, "input-missing", f"{entry.get('path')} does not exist", label)
            continue
        actual = file_sha256(path)
        if actual != entry.get("sha256"):
            _fail(r, "input-digest-mismatch", f"file bytes differ: expected sha256 {entry.get('sha256')}, found {actual}", label)
            continue
        if role in {"claims", "verifications", "verdicts", "parent-claims"}:
            try:
                rows = read_json(path)
            except ValueError as exc:
                _fail(r, "input-unreadable", str(exc), label)
                continue
            if not isinstance(rows, list):
                _fail(r, "input-shape", "expected a JSON array", label)
                continue
            if entry.get("records") != len(rows):
                _fail(r, "input-record-count", f"manifest says {entry.get('records')} records, file has {len(rows)}", label)
            data[role] = rows
    if "claims" not in data:
        return r

    index = CoreIndex(core)
    claim_rows = {}
    for c in data["claims"]:
        if c.get("id") in claim_rows:
            _fail(r, "claim-duplicate", f"claim {c.get('id')} appears twice", "claims")
        claim_rows[c.get("id")] = c
    current = {cid: claim_hash(c) for cid, c in claim_rows.items()}

    listed = {}
    for e in m["claims"]:
        if e.get("id") in listed:
            _fail(r, "manifest-claim-duplicate", f"{e.get('id')} listed twice", where)
        listed[e.get("id")] = e
    for cid in sorted(set(current) - set(listed), key=str):
        _fail(r, "claim-not-in-manifest", f"claim {cid} is in the claims file but not the manifest", "claims")
    for cid in sorted(set(listed) - set(current), key=str):
        _fail(r, "manifest-claim-not-in-file", f"claim {cid} is in the manifest but not the claims file", "claims")
    for cid in sorted(set(listed) & set(current), key=str):
        if listed[cid].get("claim_sha256") != current[cid]:
            _fail(r, "claim-hash-mismatch", f"expected {listed[cid].get('claim_sha256')}, current claim hashes to {current[cid]}; "
                  "the claims file is a different revision than the one this batch was built from", f"claims: {cid}")

    mapped, unresolved = 0, []
    for cid, c in claim_rows.items():
        src, page = c.get("source_id"), c.get("pdf_page")
        count = index.sources.get(src)
        if src not in index.sources:
            _fail(r, "claim-unknown-source", f"source {src} is not in Core", f"claims: {cid}")
        elif type(page) is not int or not 1 <= page <= (count or 0):
            _fail(r, "claim-page-out-of-range", f"pdf_page {page!r} outside 1..{count}", f"claims: {cid}")
        ok = index.resolve(c.get("subject")) is not None and (not c.get("related") or index.resolve(c.get("related")) is not None)
        mapped += ok
        if not ok:
            unresolved.append(cid)
    counts = m["counts"]
    for key, actual in (("claims", len(claim_rows)), ("mapped", mapped), ("unresolved", len(unresolved))):
        if counts.get(key) != actual:
            _fail(r, "count-mismatch", f"manifest counts.{key} is {counts.get(key)}, files give {actual}", where)
    if sorted(m.get("unresolved", [])) != sorted(unresolved):
        _fail(r, "unresolved-list-mismatch", "manifest unresolved list differs from the subjects that do not resolve in Core", where)

    if "parent-claims" in data:
        parent = {row.get("id"): claim_hash(row) for row in data["parent-claims"]}
        for cid, e in listed.items():
            if "parent_claim_sha256" in e and parent.get(cid) != e["parent_claim_sha256"]:
                _fail(r, "parent-hash-mismatch", f"parent claim hash is {parent.get(cid)}, manifest recorded {e['parent_claim_sha256']}", f"parent-claims: {cid}")
            if cid not in parent:
                _fail(r, "parent-claim-missing", "claim has no counterpart in the parent claims file", f"parent-claims: {cid}")

    revisions = {}
    verified_ids = set()
    if "verifications" in data:
        seen = set()
        for v in data["verifications"]:
            cid = v.get("claim_id")
            if cid is None:
                continue  # page-level verification: its revision is checked by atlas_ingest.py against OCR
            label = f"verifications: {cid}"
            if cid in seen:
                _fail(r, "verification-replay", "more than one excerpt verification for this claim", label)
            seen.add(cid)
            if cid not in claim_rows:
                _fail(r, "verification-orphan", "references a claim that is not in the claims file", label)
                continue
            if v.get("claim_sha256") != current[cid]:
                _fail(r, "verification-hash-mismatch", f"verification is bound to {v.get('claim_sha256')}, current claim is {current[cid]}", label)
            if (v.get("source_id"), v.get("pdf_page")) != (claim_rows[cid].get("source_id"), claim_rows[cid].get("pdf_page")):
                _fail(r, "verification-page-mismatch", "verification page differs from the claim's page", label)
            if v.get("status") not in VERIFICATION_STATUS:
                _fail(r, "verification-status", f"status {v.get('status')!r} is not verified or rejected", label)
            if v.get("status") == "verified":
                verified_ids.add(cid)
                if not isinstance(v.get("transcript"), str) or not v["transcript"].strip():
                    _fail(r, "verification-transcript", "verified excerpt has no transcript", label)
            revisions.setdefault((v.get("source_id"), v.get("pdf_page")), set()).add(v.get("revision"))
        for page, revs in sorted(revisions.items(), key=str):
            if len(revs) > 1:
                _fail(r, "verification-revision-conflict", f"{page[0]} p.{page[1]} has verifications for different OCR revisions: {', '.join(sorted(map(str, revs)))}", "verifications")
        for cid, e in listed.items():
            if "verification" in e and cid not in seen:
                _fail(r, "verification-missing", "manifest records a verification that is not in the file", f"verifications: {cid}")

    if "verdicts" in data:
        seen = set()
        for d in data["verdicts"]:
            cid = d.get("claim_id")
            label = f"verdicts: {cid}"
            if cid in seen:
                _fail(r, "verdict-replay", "more than one verdict for this claim", label)
            seen.add(cid)
            if cid not in claim_rows:
                _fail(r, "verdict-orphan", "references a claim that is not in the claims file", label)
                continue
            if d.get("claim_sha256") != current[cid]:
                _fail(r, "verdict-stale", f"verdict is bound to {d.get('claim_sha256')}, current claim is {current[cid]}", label)
            if d.get("status") not in VERDICT_STATUS:
                _fail(r, "verdict-status", f"status {d.get('status')!r} is not one of {', '.join(sorted(VERDICT_STATUS))}", label)
            if cid in unresolved:
                _fail(r, "verdict-for-unresolved-claim", "claim has no permanent concept mapping yet; it must stay out of publishable verdicts", label)
            if d.get("status") in ("approved", "corrected") and cid not in verified_ids:
                _fail(r, "verdict-without-verification", "approved or corrected verdict has no verified scan excerpt for the current claim", label)
        for cid, e in listed.items():
            if "verdict" in e and cid not in seen:
                _fail(r, "verdict-missing", "manifest records a verdict that is not in the file", f"verdicts: {cid}")

    if ledger is not None:
        applied = read_json(ledger) if Path(ledger).is_file() else {"batches": {}}
        prior = applied.get("batches", {}).get(m["batch_id"])
        if prior is None:
            pass
        elif prior == m["manifest_sha256"]:
            r.info(CHECK, "already-applied", f"batch {m['batch_id']} was already applied with this exact manifest; applying it again changes nothing", where)
        else:
            _fail(r, "batch-id-replay", f"batch {m['batch_id']} was applied with manifest {prior}; this manifest differs. Use a new batch_id for changed content", where)
    r.stats["handoff"] = {"batch_id": m.get("batch_id"), "stage": m.get("stage"),
                          "claims": len(claim_rows), "mapped": mapped, "unresolved": len(unresolved),
                          "verifications": len([v for v in data.get("verifications", []) if "claim_id" in v]),
                          "verdicts": len(data.get("verdicts", []))}
    return r


# ------------------------------------------------------------------ ingest
def ingest_command(manifest, base, script, extra=()):
    """The atlas_ingest.py command line that matches the manifest's inputs."""
    paths = {e["role"]: str(Path(base) / e["path"]) for e in manifest["inputs"]}
    cmd = [sys.executable, "-B", "-X", "utf8", str(script), "--claims", paths["claims"]]
    if "verifications" in paths:
        cmd += ["--verifications", paths["verifications"]]
    if "verdicts" in paths:
        cmd += ["--verdicts", paths["verdicts"]]
    return cmd + list(extra)


def ingest_dry_run(manifest_path, base, core, script, extra=(), timeout=1800):
    """Run preflight; only if it passes, run atlas_ingest.py --dry-run with the manifest's inputs."""
    r = preflight(manifest_path, base, core)
    if not r.ok():
        r.stats["ingest_dry_run"] = "not started: preflight failed"
        return r
    m = read_json(manifest_path)
    cmd = ingest_command(m, base, script, ["--dry-run", *extra])
    proc = subprocess.run(cmd, cwd=base, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if proc.returncode:
        r.error(CHECK, "ingest-dry-run-failed", f"exit {proc.returncode}: {(proc.stderr or proc.stdout).strip()[-800:]}", "atlas_ingest.py")
        return r
    try:
        report = json.loads(proc.stdout)
        queue = report.get("review_queue", [])
        reasons = {}
        for q in queue:
            reasons[q.get("reason")] = reasons.get(q.get("reason"), 0) + 1
        r.stats["ingest_dry_run"] = {"exit": 0, "graph": report.get("graph"), "queue_reasons": reasons}
    except ValueError:
        r.stats["ingest_dry_run"] = {"exit": 0, "note": "report was not JSON"}
    return r


def record_applied(ledger, manifest):
    """Record a batch in the ledger. Called by whoever applies the batch for real, never by preflight."""
    ledger = Path(ledger)
    data = read_json(ledger) if ledger.is_file() else {"batches": {}}
    existing = data["batches"].get(manifest["batch_id"])
    if existing not in (None, manifest["manifest_sha256"]):
        raise ValueError(f"batch {manifest['batch_id']} is already recorded with a different manifest")
    data["batches"][manifest["batch_id"]] = manifest["manifest_sha256"]
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=ledger.parent, delete=False, suffix=".tmp") as f:
        f.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
    Path(f.name).replace(ledger)
