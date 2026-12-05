"""Publish workspace artifacts to a new branch of vixinityvixinity/geo-atlas through the GitHub API (gh CLI).

No local git is needed. The branch starts at the current origin/main.
Usage: factual-audit-claude-publish.py BRANCH MESSAGE_FILE PATH [PATH ...]   (workspace-relative paths)
Rules: a path absent from main is added; identical -> skipped; different -> skipped and reported, except
  - 08_Tools/factual-audit-claude-progress.json (the batch checkpoint, replaced),
  - CHANGELOG.md (workspace bullet lines missing on main are inserted above main's first bullet),
  - MANIFEST.json (workspace 'entries' keys missing on main are appended).
Refuses files over 1 MB, .gitignore'd areas (atlas-snapshots, sqlite, images, pdf) and token-like content.
"""
import base64, hashlib, json, re, subprocess, sys, tempfile, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = "repos/vixinityvixinity/geo-atlas"
REPLACE = {"08_Tools/factual-audit-claude-progress.json"}
BLOCK = re.compile(r"(^|/)atlas-snapshots/|\.(sqlite3?|png|jpe?g|pdf|zip|exe|dll)$|(^|/)\.env|^02_OCR/|^01_Textbooks/", re.I)
SECRET = re.compile(rb"ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bsk-[A-Za-z0-9_-]{16,}|pass" rb"word\s*[:=]\s*\S", re.I)


def gh(path, payload=None, method="POST"):
    args = ["gh", "api", path]
    tmp = None
    if payload is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(payload, tmp); tmp.close()
        args += ["--method", method, "--input", tmp.name]
    try:
        return json.loads(subprocess.check_output(args))
    finally:
        if tmp:
            os.unlink(tmp.name)


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main_text(path, sha):
    return base64.b64decode(gh(f"{R}/git/blobs/{sha}")["content"])


def merge_changelog(main, local):
    m, l = main.decode("utf-8"), local.decode("utf-8")
    nl = "\r\n" if "\r\n" in m else "\n"
    have = {x.rstrip("\r") for x in m.replace("\r\n", "\n").split("\n")}
    # only this workflow's own entries; other agents' workspace entries travel with their own PRs
    new = [x.rstrip("\r") for x in l.replace("\r\n", "\n").split("\n")
           if x.startswith("- Fact Audit phase") and x.rstrip("\r") not in have]
    if not new:
        return main, 0
    i = m.index("\n- ") + 1
    return (m[:i] + "".join(x + nl for x in new) + m[i:]).encode("utf-8"), len(new)


def merge_manifest(main, local):
    m = main.decode("utf-8")
    mj, lj = json.loads(m), json.loads(local.decode("utf-8"))
    new = [k for k in lj["entries"] if k not in mj["entries"] and k.startswith("audit")]
    if not new:
        return main, 0
    last = list(mj["entries"])[-1]
    mt = re.search(r'(\n    %s: [^\r\n]*?)(\r?\n  \})' % re.escape(json.dumps(last)), m)
    nl = "\r\n" if "\r\n" in m else "\n"
    ins = "".join(f",{nl}    {json.dumps(k)}: {json.dumps(lj['entries'][k], ensure_ascii=False)}" for k in new)
    out = m[:mt.end(1)] + ins + m[mt.end(1):]
    assert json.loads(out)["entries"] == {**mj["entries"], **{k: lj["entries"][k] for k in new}}
    return out.encode("utf-8"), len(new)


def main():
    args = sys.argv[1:]
    base = "main"
    if args[0] == "--base":  # stack on an unmerged earlier batch branch
        base, args = args[1], args[2:]
    branch, msgfile, *paths = args
    head = gh(f"{R}/git/ref/heads/{base}")["object"]["sha"]
    tree = gh(f"{R}/git/commits/{head}")["tree"]["sha"]
    remote = {e["path"]: e["sha"] for e in gh(f"{R}/git/trees/{tree}?recursive=1")["tree"] if e["type"] == "blob"}
    if base != "main":  # files of this workflow that exist only on the unmerged stack may be updated
        mtree = gh(f"{R}/git/commits/{gh(f'{R}/git/ref/heads/main')['object']['sha']}")["tree"]["sha"]
        on_main = {e["path"] for e in gh(f"{R}/git/trees/{mtree}?recursive=1")["tree"]}
        REPLACE.update(p for p in remote if p.startswith("08_Tools/factual-audit-claude-") and p not in on_main)
    entries, report = [], {"added": [], "updated": [], "identical": [], "skipped_differs": [], "blocked": []}
    total = 0
    for rel in paths:
        rel = rel.replace("\\", "/")
        data = (ROOT / rel).read_bytes()
        if BLOCK.search(rel) or len(data) > 1_000_000:
            report["blocked"].append(rel); continue
        if SECRET.search(data):
            sys.exit(f"ABORT: token-like content in {rel}")
        if rel in remote:
            if remote[rel] == blob_sha(data):
                report["identical"].append(rel); continue
            if rel == "CHANGELOG.md":
                data, n = merge_changelog(main_text(rel, remote[rel]), data)
                if not n:
                    report["identical"].append(rel); continue
            elif rel == "MANIFEST.json":
                data, n = merge_manifest(main_text(rel, remote[rel]), data)
                if not n:
                    report["identical"].append(rel); continue
            elif rel not in REPLACE:
                report["skipped_differs"].append(rel); continue
            report["updated"].append(rel)
        else:
            report["added"].append(rel)
        b = gh(f"{R}/git/blobs", {"content": base64.b64encode(data).decode(), "encoding": "base64"})
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": b["sha"]})
        total += len(data)
    report["bytes"] = total
    if not entries:
        print(json.dumps(report, indent=1)); sys.exit("Nothing to publish")
    nt = gh(f"{R}/git/trees", {"base_tree": tree, "tree": entries})
    c = gh(f"{R}/git/commits", {"message": Path(msgfile).read_text("utf-8"), "tree": nt["sha"], "parents": [head]})
    gh(f"{R}/git/refs", {"ref": f"refs/heads/{branch}", "sha": c["sha"]})
    report.update({"branch": branch, "commit": c["sha"], "base": head})
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
