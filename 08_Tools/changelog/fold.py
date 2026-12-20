#!/usr/bin/env python3
"""Changelog and manifest fragments (no network, no model calls, idempotent).

PRs must not edit CHANGELOG.md or MANIFEST.json (every PR touches the same
lines, so every merge conflicts). Each PR adds fragments under changes/:

  changes/<slug>.md             a CHANGELOG section ("## Title" + body)
  changes/<slug>.manifest.json  a JSON object of new top-level MANIFEST keys

  fold.py check [--base REF]   validate fragments; with --base, fail if the diff
                               against REF edits CHANGELOG.md/MANIFEST.json
                               (unless it also deletes fragments = a fold PR)
  fold.py fold [--dry-run]     fold fragments into CHANGELOG.md (newest slug
                               first, under the title) and MANIFEST.json (keys
                               appended before the closing brace), delete them
  fold.py test                 offline self-test
"""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
PROTECTED = ("CHANGELOG.md", "MANIFEST.json")


def fragments(root):
    d = root / "changes"
    md, mf = [], []
    for p in sorted(d.glob("*")) if d.is_dir() else []:
        if p.name == "README.md" or p.is_dir():
            continue
        (mf if p.name.endswith(".manifest.json") else md).append(p)
    return md, mf


def validate(root):
    errs = []
    md, mf = fragments(root)
    for p in sorted(root.joinpath("changes").glob("*")) if root.joinpath("changes").is_dir() else []:
        if p.name == "README.md" or p.is_dir():
            continue
        stem = p.name[:-len(".manifest.json")] if p.name.endswith(".manifest.json") else p.stem
        if not (p.suffix == ".md" or p.name.endswith(".manifest.json")):
            errs.append(f"{p.name}: only .md and .manifest.json fragments are allowed")
        elif not SLUG.match(stem):
            errs.append(f"{p.name}: slug must be lowercase letters, digits, . _ -")
    for p in md:
        t = p.read_text(encoding="utf-8")
        if not t.strip():
            errs.append(f"{p.name}: empty")
        elif not t.lstrip().startswith("## "):
            errs.append(f"{p.name}: must start with a '## ' section heading")
    existing = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    seen = {}
    for p in mf:
        try:
            o = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as e:
            errs.append(f"{p.name}: invalid JSON ({e})"); continue
        if not isinstance(o, dict) or not o:
            errs.append(f"{p.name}: must be a non-empty JSON object"); continue
        for k in o:
            if k in existing:
                errs.append(f"{p.name}: key '{k}' already in MANIFEST.json (edit it in a fold PR, not a fragment)")
            if k in seen:
                errs.append(f"{p.name}: key '{k}' also in {seen[k]}")
            seen[k] = p.name
    return errs


def diff_names(root, base):
    out = subprocess.run(["git", "diff", "--name-status", base, "HEAD"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    rows = [l.split("\t") for l in out.splitlines() if l]
    return [(r[0][0], r[-1]) for r in rows]


def check_diff(root, base):
    rows = diff_names(root, base)
    touched = [n for s, n in rows if n in PROTECTED]
    folds = [n for s, n in rows if s == "D" and n.startswith("changes/") and n != "changes/README.md"]
    if touched and not folds:
        return [f"{', '.join(touched)} edited directly: add changes/<slug>.md (and changes/<slug>.manifest.json for "
                "MANIFEST keys) instead; see changes/README.md"]
    return []


def fold(root, dry=False):
    errs = validate(root)
    if errs:
        raise SystemExit("\n".join(errs))
    md, mf = fragments(root)
    if not md and not mf:
        print("nothing to fold"); return 0
    if md:
        cl = root / "CHANGELOG.md"
        text = cl.read_text(encoding="utf-8")
        head, sep, rest = text.partition("\n")
        assert head.startswith("# "), "CHANGELOG.md must start with a '# ' title"
        # newest first: reverse slug order (slugs may start with a date)
        block = "\n\n".join(p.read_text(encoding="utf-8").strip() for p in reversed(md))
        new = head + "\n\n" + block + "\n\n" + rest.lstrip("\n")
        if not dry:
            cl.write_text(new, encoding="utf-8", newline="")
    if mf:
        mp = root / "MANIFEST.json"
        text = mp.read_text(encoding="utf-8")
        body = text.rstrip()
        assert body.endswith("}")
        lines = []
        for p in mf:
            for k, v in json.loads(p.read_text(encoding="utf-8")).items():
                lines.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}")
        inner = body[:-1].rstrip()
        new = inner + ",\n" + ",\n".join(lines) + "\n}\n"
        json.loads(new)
        if not dry:
            mp.write_text(new, encoding="utf-8", newline="")
    if not dry:
        for p in md + mf:
            p.unlink()
    print(f"folded {len(md)} changelog and {len(mf)} manifest fragment(s)" + (" (dry run)" if dry else ""))
    return 0


def selftest():
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "changes").mkdir()
        (r / "CHANGELOG.md").write_text("# Changelog\n\n\n## Old\n- x\n", encoding="utf-8")
        (r / "MANIFEST.json").write_text('{\n  "a": 1,\n  "b": {"c": 2}\n}\n', encoding="utf-8")
        (r / "changes" / "2026-01-02-b.md").write_text("## B\n- b\n", encoding="utf-8")
        (r / "changes" / "2026-01-01-a.md").write_text("## A\n- a\n", encoding="utf-8")
        (r / "changes" / "a.manifest.json").write_text('{"newKey": {"n": 1}}', encoding="utf-8")
        assert not validate(r), validate(r)
        fold(r)
        c = (r / "CHANGELOG.md").read_text(encoding="utf-8")
        assert c.index("## B") < c.index("## A") < c.index("## Old"), c
        m = json.loads((r / "MANIFEST.json").read_text(encoding="utf-8"))
        assert m["newKey"] == {"n": 1} and m["a"] == 1
        assert not list((r / "changes").glob("*"))
        fold(r)  # idempotent
        assert (r / "CHANGELOG.md").read_text(encoding="utf-8") == c
        (r / "changes" / "x.manifest.json").write_text('{"a": 2}', encoding="utf-8")
        (r / "changes" / "Bad Name.md").write_text("no heading", encoding="utf-8")
        assert len(validate(r)) == 3, validate(r)
    print("ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "fold", "test"])
    ap.add_argument("--base")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "test":
        return selftest()
    if a.cmd == "fold":
        return fold(ROOT, a.dry_run)
    errs = validate(ROOT) + (check_diff(ROOT, a.base) if a.base else [])
    for e in errs:
        print("FAIL", e)
    if not errs:
        print("ok")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
