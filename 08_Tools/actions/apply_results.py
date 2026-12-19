"""Copy paid-run results into the branch checkout, refusing anything that is not plain non-code data.
Usage: apply_results.py <results_dir> <branch_checkout_dir>   (runs in the job that has no API key)
"""
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paid_run import MAX_OUT_BYTES, files, is_code  # noqa: E402


def main():
    src, dst = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    total = 0
    items = []
    for dp, dn, fn in __import__("os").walk(src):
        for n in dn + fn:
            if (Path(dp) / n).is_symlink():
                sys.exit(f"refused: symlink in results: {n}")
    for rel, full in files(src):
        target = (dst / rel).resolve()
        if rel.startswith("/") or ".." in Path(rel).parts or dst not in target.parents:
            sys.exit(f"refused: path escapes the repo: {rel}")
        if is_code(rel):
            sys.exit(f"refused: code or workflow file in results: {rel}")
        total += full.stat().st_size
        items.append((full, target))
    if total > MAX_OUT_BYTES:
        sys.exit("refused: results too large")
    for full, target in items:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(full, target)
    print(f"applied {len(items)} files")


main()
