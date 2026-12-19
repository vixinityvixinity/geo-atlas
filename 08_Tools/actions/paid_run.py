"""Run one allowlisted paid script on the Actions runner. Usage: paid_run.py <allowlist.json> <job> <cap_usd> [arg]

Refuses a missing, non-positive or over-limit cap, an unknown job, or an argument that is not a plain repo-relative path.
The script itself enforces the cap (see allowlist.json); the key is only in the environment, never printed.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_CAP = 10.0


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    allow, job, cap = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    arg = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else None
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
    env = dict(os.environ, TGEO_CAP=str(cap_v))
    if spec["arg"]:
        if not arg or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*", arg) or ".." in arg:
            sys.exit("refused: this job needs one plain repo-relative path argument")
        argv.append(arg)
    elif arg:
        sys.exit("refused: this job takes no argument")
    if spec["cap"] == "flag":
        argv += ["--cap", str(cap_v)]
    print("running job", job, "cap $%.2f" % cap_v, flush=True)
    sys.exit(subprocess.call(argv, env=env))


main()
