"""Trusted wrapper for the paid-run workflow (runs from main, holds the API key).
Usage: paid_run.py <allowlist.json> <job> <cap_usd> <data_dir> <out_dir> [arg]

Cwd is a checkout of main, so every script that runs is reviewed code. <data_dir> is the target branch checked out
as DATA: its non-code files are copied over the main tree, its code files are never copied or run. After the job,
files that changed or appeared since the overlay (non-code only) are copied to <out_dir>; a separate job without the key commits them.

The cap is enforced here, outside the job script: this wrapper watches every usage.jsonl for new spend (fields
"cost" or "usd") and kills the job when the total reaches the cap. Scripts keep their own cap as a second guard.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

MAX_CAP = 10.0
MAX_OUT_BYTES = 60_000_000
CODE_EXT = {".py", ".pyc", ".pyo", ".pth", ".js", ".cjs", ".mjs", ".ts", ".sh", ".bash", ".zsh", ".ps1", ".bat",
            ".cmd", ".yml", ".yaml", ".so", ".dll", ".exe", ".dylib", ".cfg", ".ini", ".toml"}
CODE_DIRS = {".git", ".github", "node_modules", "__pycache__"}
CODE_PREFIXES = ("08_Tools/actions/",)


def is_code(rel):
    p = Path(rel)
    return (p.suffix.lower() in CODE_EXT or any(part in CODE_DIRS for part in p.parts)
            or rel.startswith(CODE_PREFIXES) or p.name in {"Makefile", "sitecustomize", "usercustomize", "conftest"})


def files(root):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in {".git", "__pycache__"}]
        for n in fn:
            full = Path(dp) / n
            yield full.relative_to(root).as_posix(), full


def digest(p):
    return hashlib.sha1(p.read_bytes()).hexdigest()


def spend_of(line):
    try:
        j = json.loads(line)
        return float(j.get("cost") or j.get("usd") or 0)
    except Exception:
        return 0.0


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    allow, job, cap = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    data, out = Path(sys.argv[4]).resolve(), Path(sys.argv[5]).resolve()
    arg = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] else None
    try:
        cap_v = float(cap)
    except ValueError:
        sys.exit("refused: cap must be a number")
    if not 0 < cap_v <= MAX_CAP:
        sys.exit(f"refused: cap must be > 0 and <= {MAX_CAP}")
    spec = json.loads(allow.read_text(encoding="utf-8"))["jobs"].get(job)
    if not spec:
        sys.exit(f"refused: job {job!r} is not allowlisted")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("refused: ANTHROPIC_API_KEY secret is not set")
    argv = [sys.executable, "-I", "-B", "-X", "utf8", spec["script"], *spec["fixed"]]
    if spec["arg"]:
        if not arg or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", arg) or ".." in arg:
            sys.exit("refused: this job needs one plain repo-relative path argument")
        argv.append(arg)
    elif arg:
        sys.exit("refused: this job takes no argument")
    if spec["cap"] == "flag":
        argv += ["--cap", str(cap_v)]

    root = Path.cwd()
    # 1. Overlay the branch's data (never code, never symlinks) onto the main tree.
    n_data = 0
    for rel, src in files(data):
        if is_code(rel) or src.is_symlink() or not src.is_file():
            continue
        dst = root / rel
        if dst.is_symlink():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        n_data += 1
    print(f"data files taken from the branch: {n_data}", flush=True)

    snap = {rel: digest(full) for rel, full in files(root) if not is_code(rel) and not full.is_symlink()}

    # 2. Run the trusted script under the workflow-level spend watcher.
    offsets = {rel: full.stat().st_size for rel, full in files(root) if Path(rel).name == "usage.jsonl"}
    state = {"spent": 0.0, "killed": False}
    env = dict(os.environ, TGEO_CAP=str(cap_v))
    proc = subprocess.Popen(argv, env=env, start_new_session=True)
    done = threading.Event()

    def scan():
        total = 0.0
        for rel, full in files(root):
            if Path(rel).name != "usage.jsonl":
                continue
            start = offsets.get(rel, 0)
            with open(full, "rb") as f:
                f.seek(start)
                total += sum(spend_of(l) for l in f.read().decode("utf-8", "replace").splitlines())
        state["spent"] = total
        return total

    def watch():
        while not done.wait(0.25):
            if scan() >= cap_v:
                state["killed"] = True
                os.killpg(proc.pid, 9)
                return

    t = threading.Thread(target=watch, daemon=True)
    t.start()
    rc = proc.wait()
    done.set()
    t.join()
    scan()
    print("watcher: spend recorded in usage.jsonl this run $%.4f of cap $%.2f" % (state["spent"], cap_v), flush=True)
    if state["killed"]:
        print("cap reached: job killed by the workflow", flush=True)
        rc = rc or 3
    elif state["spent"] > cap_v:
        print("recorded spend exceeded the cap; results will not be committed", flush=True)
        rc = rc or 3

    # 3. Collect changed or new non-code files for the key-less commit job.
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for rel, full in files(root):
        if is_code(rel) or full.is_symlink() or not full.is_file():
            continue
        if snap.get(rel) == digest(full):
            continue
        total += full.stat().st_size
        if total > MAX_OUT_BYTES:
            sys.exit("refused: result files exceed %d bytes" % MAX_OUT_BYTES)
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(full, out / rel)
    print(f"result files: {sum(1 for _ in files(out))}", flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
