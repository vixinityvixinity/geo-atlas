"""Open a PR (never merges), assign vixinityvixinity, optionally comment on an issue — via gh api, no git needed.
Usage: factual-audit-claude-pr.py BRANCH TITLE BODY_FILE [ISSUE COMMENT_FILE]"""
import json, subprocess, sys, tempfile, os
from pathlib import Path

R = "repos/vixinityvixinity/geo-atlas"


def gh(path, payload, method="POST"):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as t:
        json.dump(payload, t)
    try:
        return json.loads(subprocess.check_output(["gh", "api", path, "--method", method, "--input", t.name]))
    finally:
        os.unlink(t.name)


args = sys.argv[1:]
base = "main"
if args[0] == "--base":  # stacked PR on an unmerged earlier batch branch
    base, args = args[1], args[2:]
branch, title, body, *rest = args
pr = gh(f"{R}/pulls", {"title": title, "head": branch, "base": base, "body": Path(body).read_text("utf-8")})
out = {"pr": pr["html_url"], "number": pr["number"]}
try:
    gh(f"{R}/issues/{pr['number']}/assignees", {"assignees": ["vixinityvixinity"]})
    out["assigned"] = True
except subprocess.CalledProcessError:
    out["assigned"] = False
if rest:
    issue, comment = rest
    text = Path(comment).read_text("utf-8").replace("{PR_URL}", pr["html_url"])
    out["comment"] = gh(f"{R}/issues/{issue}/comments", {"body": text})["html_url"]
print(json.dumps(out))
