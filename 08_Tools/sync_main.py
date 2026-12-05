"""Compare the workspace with GitHub main by git blob hash (the PC has no git).

A local file (line endings ignored) that equals an older version of the same path on main is "stale": taking
main's copy is a pure fast-forward. A file that matches no version has local changes
and is only reported. --apply backs up stale files under 09_Archives, then writes
stale and missing files. Needs an authenticated gh CLI.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = "vixinityvixinity/geo-atlas"


def api(path):
    return json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/{path}"], capture_output=True, check=True).stdout)


def blob(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree(ref):
    result = api(f"git/trees/{ref}?recursive=1")
    if result["truncated"]:
        raise SystemExit("GitHub truncated the tree listing")
    return {e["path"]: e["sha"] for e in result["tree"] if e["type"] == "blob"}


def classify(local, remote, history):
    """local: bytes or None; remote: blob sha on main; history: all shas the path ever had."""
    if local is None:
        return "missing"
    variants = {blob(local), blob(local.replace(b"\r\n", b"\n"))}
    if remote in variants:
        return "same"
    return "stale" if variants & history else "local_changes"


def compare(ref="main"):
    head = api(f"commits/{ref}")["sha"]
    main = tree(head)
    history, page = {}, 1
    while True:
        commits = api(f"commits?sha={head}&per_page=100&page={page}")
        for commit in commits:
            for path, sha in tree(commit["commit"]["tree"]["sha"]).items():
                history.setdefault(path, set()).add(sha)
        if len(commits) < 100:
            break
        page += 1
    report = {"main": head, "same": [], "missing": [], "stale": [], "local_changes": []}
    for path, sha in sorted(main.items()):
        target = ROOT / path
        data = target.read_bytes() if target.is_file() else None
        report[classify(data, sha, history.get(path, set()))].append(path)
    return report, main


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="fast-forward stale and missing files")
    args = parser.parse_args()
    report, remote = compare()
    if args.apply and (report["stale"] or report["missing"]):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = ROOT / "09_Archives" / f"sync-{stamp}"
        for path in report["stale"]:
            # the .bak suffix keeps a partial copy of Core from being validated as a Core package
            (backup / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, backup / (path + ".bak"))
        for path in [*report["stale"], *report["missing"]]:
            target = (ROOT / path).resolve()
            if not target.is_relative_to(ROOT):
                raise SystemExit(f"Refusing path outside the workspace: {path}")
            data = base64.b64decode(api(f"git/blobs/{remote[path]}")["content"])
            if blob(data) != remote[path]:
                raise SystemExit(f"Download hash mismatch: {path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        report["backup"] = str(backup)
        report["applied"] = len(report["stale"]) + len(report["missing"])
    report["same"] = len(report["same"])
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
