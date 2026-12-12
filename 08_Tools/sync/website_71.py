"""Owner-only, one-time selective PC reconciliation after release review."""
import argparse
import json
from pathlib import Path

import sync


def select(rows, expected):
    changes = {r["path"]: r for r in rows}
    work = []
    for name, before in expected.items():
        if not name.startswith("04_Website/") or sync.protected(name) or name == "04_Website/RENDERER.md":
            raise ValueError(f"Outside reviewed scope: {name}")
        r = changes.get(name)
        if not r or r["repo"] is None or r["pc"] != before:
            raise ValueError(f"Re-review changed or already synced path: {name}")
        work.append(r)
    return work


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pc", type=Path, required=True)
    parser.add_argument("--apply", metavar="APPROVED_MAIN_SHA")
    args = parser.parse_args()
    pc = args.pc.resolve(strict=True)
    if (not pc.is_dir() or pc.is_relative_to(sync.REPO) or (pc / ".git").exists()
            or not sync.checked(pc, "MANIFEST.json").is_file()):
        parser.error("Expected a separate PC mirror")
    if args.apply:
        sync.git("fetch", "origin", "refs/heads/main:refs/remotes/origin/main")
    report, disk, blobs = sync.compare(pc, "origin/main")
    plan = json.loads(Path(__file__).with_name("website-71.json").read_text("utf8"))
    work = select(report["changes"], plan)
    selected = dict(commit=report["commit"], changes=work)
    sync.report(selected, None)
    if args.apply:
        if args.apply != report["commit"] or sync.git("rev-parse", "HEAD").decode().strip() != args.apply:
            parser.error("Approved SHA, clean checkout HEAD and current main must match")
        if sync.git("status", "--porcelain", "--untracked-files=no"):
            parser.error("Use a clean checkout")
        sync.install_with_backup(pc, selected, disk, blobs, work)
        for r in work:
            if sync.digest(sync.checked(pc, r["path"]).read_bytes()) != r["repo"]:
                raise ValueError(f"Post-sync mismatch: {r['path']}")


if __name__ == "__main__":
    main()
