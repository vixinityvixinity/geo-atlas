"""Commit named workspace files to an existing pull-request branch through the GitHub API (this PC has no git).

  python publish.py --branch B --parent SHA --message "..." PATH [PATH ...] [--remove REPO_PATH ...] [--push]

Without --push it only lists what would change. It refuses to run if the branch head is not SHA, replaces
machine paths with OUT, keeps each file's line endings and rejects newly introduced personal paths.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
REPO = "repos/vixinityvixinity/geo-atlas"
PERSONAL = re.compile(rb"[A-Za-z]:\\+Users\\|/Users/|AppData|@gmail\.com")


def api(path, body=None, method=None):
    command = ["gh", "api", f"{REPO}/{path}"] + (["--input", "-"] if body is not None else []) + (["-X", method] if method else [])
    done = subprocess.run(command, input=None if body is None else json.dumps(body).encode(), capture_output=True)
    if done.returncode:
        sys.exit(f"{path}: {done.stderr.decode(errors='replace')} {done.stdout.decode(errors='replace')}")
    return json.loads(done.stdout)


def expand(names):
    for name in names:
        path = (ROOT / name).resolve()
        found = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        for file in found:
            if not {"work", "__pycache__"} & set(file.relative_to(ROOT).parts):
                yield file


def portable(file, data):
    data = data.replace(b"\r\n", b"\n")
    for folder in file.parents:
        if folder.parent.name == "extraction" and folder.name.startswith(("pilot", "rollout")):
            for text in (str(folder), str(folder).replace("\\", "\\\\")):
                data = data.replace(text.encode(), b"OUT")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--remove", nargs="*", default=[], help="repository paths to delete from the branch")
    parser.add_argument("--branch", required=True)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--message", required=True)
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    head = api("git/ref/heads/" + args.branch)["object"]["sha"]
    if head != args.parent:
        sys.exit(f"branch head is {head}, expected {args.parent}: someone else committed; inspect before publishing")
    commit = api("git/commits/" + head)
    old = {t["path"]: t["sha"] for t in api(f"git/trees/{commit['tree']['sha']}?recursive=1")["tree"] if t["type"] == "blob"}
    changed = []
    for file in expand(args.paths):
        path = file.relative_to(ROOT).as_posix()
        data = portable(file, file.read_bytes())
        prior = base64.b64decode(api("git/blobs/" + old[path])["content"]) if path in old else b""
        if len(PERSONAL.findall(data)) > len(PERSONAL.findall(prior)) and file.name != Path(__file__).name:
            sys.exit("personal path or address in " + path)
        if b"\r\n" in prior:
            data = data.replace(b"\n", b"\r\n")
        sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if old.get(path) != sha:
            changed.append((path, data, sha))
    removed = [r for r in args.remove if r in old]
    for path, data, _ in changed:
        print("modified" if path in old else "new     ", len(data), path)
    for path in removed:
        print("removed ", path)
    print(len(changed) + len(removed), "files")
    if not args.push or not (changed or removed):
        return
    entries = [{"path": path, "mode": "100644", "type": "blob", "sha": None} for path in removed]
    for path, data, sha in changed:
        assert api("git/blobs", {"content": base64.b64encode(data).decode(), "encoding": "base64"})["sha"] == sha
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": sha})
    tree = api("git/trees", {"base_tree": commit["tree"]["sha"], "tree": entries})["sha"]
    made = api("git/commits", {"message": args.message, "tree": tree, "parents": [head]})["sha"]
    api("git/refs/heads/" + args.branch, {"sha": made}, "PATCH")  # not forced: fails if the branch moved
    print("commit", made)


if __name__ == "__main__":
    main()
