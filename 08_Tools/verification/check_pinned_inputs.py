#!/usr/bin/env python3
"""Verify the pinned Content Integration inputs against their handoff file.

Standard library only. Hashes every file the handoff pins (pointer, snapshot
manifest, every snapshot data file, Core baseline, provenance inputs), checks
that the pointer selects the pinned snapshot and that the snapshot directory
holds no unlisted files.

    python -B -X utf8 08_Tools/verification/check_pinned_inputs.py
    python -B -X utf8 08_Tools/verification/check_pinned_inputs.py --handoff <file> --root <repo>

Exit code 0 = every check passed, 1 = a mismatch or missing file, 2 = bad input.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

DEFAULT_HANDOFF = "08_Tools/content-integration-audit-handoff-2026-12-05.json"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expected_files(handoff):
    """Return [(group, relative_path, sha256)] for every pinned file."""
    a = handoff["active_content_integration"]
    snap = a["snapshot_directory"].rstrip("/")
    rows = [("pointer", a["pointer"]["path"], a["pointer"]["file_sha256"]),
            ("snapshot_manifest", a["manifest"]["path"], a["manifest"]["file_sha256"])]
    for name, digest in sorted(a["snapshot_file_sha256"].items()):
        p = f"{snap}/{name}"
        if p != a["manifest"]["path"]:
            rows.append(("snapshot_file", p, digest))
    for group in ("core_baseline", "provenance_inputs"):
        for e in a.get(group, []):
            rows.append((group, e["path"], e["file_sha256"]))
    return rows


def check(root, handoff):
    root = Path(root)
    a = handoff["active_content_integration"]
    results = []
    for group, rel, digest in expected_files(handoff):
        f = root / rel
        if not f.is_file():
            results.append({"group": group, "path": rel, "status": "missing"})
            continue
        actual = sha256(f)
        results.append({"group": group, "path": rel, "status": "ok" if actual == digest else "mismatch",
                        "expected": digest, "actual": actual})
    problems = []
    pointer = root / a["pointer"]["path"]
    if pointer.is_file():
        selected = json.loads(pointer.read_text(encoding="utf-8"))
        version = selected.get("version") or selected.get("snapshot_version") or selected.get("active")
        if version != a["snapshot_version"]:
            problems.append(f"pointer selects {version!r}, handoff pins {a['snapshot_version']!r}")
    snap = root / a["snapshot_directory"]
    if snap.is_dir():
        listed = set(a["snapshot_file_sha256"]) | {Path(a["manifest"]["path"]).name}
        extra = sorted(p.name for p in snap.iterdir() if p.name not in listed)
        if extra:
            problems.append(f"unlisted files in snapshot directory: {extra}")
    return results, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="repository or workspace root")
    ap.add_argument("--handoff", default=None, help=f"handoff JSON (default {DEFAULT_HANDOFF})")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    args = ap.parse_args(argv)
    hp = Path(args.handoff) if args.handoff else Path(args.root) / DEFAULT_HANDOFF
    try:
        handoff = json.loads(hp.read_text(encoding="utf-8"))
        results, problems = check(args.root, handoff)
    except (OSError, ValueError, KeyError) as exc:
        print(f"cannot read handoff {hp}: {exc!r}", file=sys.stderr)
        return 2
    bad = [r for r in results if r["status"] != "ok"]
    if args.json:
        print(json.dumps({"handoff": str(hp), "handoff_sha256": sha256(hp), "files": results,
                          "problems": problems, "ok": not bad and not problems}, indent=2))
    else:
        for r in results:
            print(f"{r['status']:8} {r['group']:18} {r['path']}")
        for p in problems:
            print(f"PROBLEM  {p}")
        print(f"{len(results) - len(bad)}/{len(results)} pinned files match; "
              f"{len(problems)} other problems; handoff sha256 {sha256(hp)}")
    return 0 if not bad and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
