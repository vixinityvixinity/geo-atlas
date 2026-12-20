#!/usr/bin/env python3
"""Owner article workflow. Deterministic, stdlib only, no model calls.

  articles.py glossary                 build 03_Atlas_Core/glossary/ (JSON, CSV, one Markdown file per branch)
  articles.py validate                 check every 03_Atlas_Core/articles/<ID>.md
  articles.py scope-check [--base REF] an articles PR may only touch articles/ and changes/
  articles.py progress [--md]          written vs not, per branch
  articles.py next [N] [--branch B]    next N concepts to write (default 10)
  articles.py new ID                   create articles/<ID>.md from the template
  articles.py index                    print the JSON the site embeds (id -> article)
  articles.py diagrams                 list needs_diagram articles; --find adds Commons candidates (serial, slow)

Owner articles are a separate layer: they never change Core data, claims or findings.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core/data"
ART = ROOT / "03_Atlas_Core/articles"
GLOSS = ROOT / "03_Atlas_Core/glossary"
AUTHORS = {"owner", "grok-assisted"}
STATUSES = {"draft", "reviewed"}
KEYS = {"id", "title", "author", "status", "sources", "needs_diagram", "diagram_note", "updated"}
ALLOWED_PR_PREFIXES = ("03_Atlas_Core/articles/", "changes/")
ID_RE = re.compile(r"^(G\d{6}|NAV-[0-9a-f]{10})$")
TEMPLATE = """---
id: {id}
title: {title}
author: owner
status: draft
needs_diagram: false
sources:
  - Source title | https://example.org/page | optional locator
---
Write the article here in Markdown. Use `##` headings, lists, **bold**, *italic* and [links](https://example.org).
"""


def read(name):
    return json.loads((CORE / name).read_text("utf-8"))


def label(x):
    l = x.get("label")
    return l.get("en") if isinstance(l, dict) else l


# ---------------------------------------------------------------- articles

def parse_article(text):
    """Front matter (flat keys, `sources:` list of `Title | URL | locator`) and body. Raises ValueError."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise ValueError("missing front matter")
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("front matter not closed")
    meta, cur = {}, None
    for n, line in enumerate(text[4:end].split("\n"), 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^- (.*)$|^\s+- (.*)$", line)
        if m and cur == "sources":
            parts = [p.strip() for p in (m.group(1) or m.group(2)).split("|")]
            meta["sources"].append({"title": parts[0], "url": parts[1] if len(parts) > 1 else "",
                                    "locator": parts[2] if len(parts) > 2 else ""})
            continue
        m = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if not m:
            raise ValueError(f"front matter line {n}: cannot parse {line!r}")
        cur, v = m.group(1), m.group(2).strip()
        if cur not in KEYS:
            raise ValueError(f"front matter line {n}: unknown key {cur!r}")
        if cur == "sources":
            meta["sources"] = []
        elif cur == "needs_diagram":
            if v.lower() not in ("true", "false"):
                raise ValueError("needs_diagram must be true or false")
            meta[cur] = v.lower() == "true"
        else:
            meta[cur] = v.strip("\"'")
    return meta, text[end + 5:].strip()


def known_ids():
    ids = {c["id"]: label(c) for c in read("concepts.json")}
    heads = read("headings.json")
    for h in heads if isinstance(heads, list) else heads.get("headings", []):
        ids.setdefault(h["id"], label(h))
    return ids


def load_articles():
    out = {}
    for p in sorted(ART.glob("*.md")):
        if p.stem.upper() in ("README", "TEMPLATE", "GROK"):
            continue
        out[p.stem] = p
    return out


def check_article(path, ids):
    errs = []
    try:
        meta, body = parse_article(path.read_text("utf-8"))
    except ValueError as e:
        return [str(e)], None, None
    if meta.get("id") != path.stem:
        errs.append(f"id {meta.get('id')!r} does not match file name {path.stem}")
    if not ID_RE.match(path.stem) or path.stem not in ids:
        errs.append(f"{path.stem} is not a concept or heading ID in Core")
    if not meta.get("title"):
        errs.append("title missing")
    if meta.get("author") not in AUTHORS:
        errs.append(f"author must be one of {sorted(AUTHORS)}")
    if meta.get("status") not in STATUSES:
        errs.append(f"status must be one of {sorted(STATUSES)}")
    src = meta.get("sources") or []
    if not src:
        errs.append("at least one source is required")
    for s in src:
        if not s["title"] or s["title"].startswith("Source title"):
            errs.append("source with no real title (template placeholder?)")
        if s["url"] and not re.match(r"^https://\S+$", s["url"]):
            errs.append(f"source URL must be https: {s['url']!r}")
        if "example.org" in s["url"]:
            errs.append("source still has the template URL")
    if len(body) < 80:
        errs.append("body is too short (under 80 characters)")
    if re.search(r"<\s*(script|iframe|object|embed|style)\b", body, re.I):
        errs.append("raw HTML is not allowed in the body")
    return errs, meta, body


def cmd_validate(_):
    ids, bad, n = known_ids(), 0, 0
    for stem, p in load_articles().items():
        n += 1
        errs, _, _ = check_article(p, ids)
        for e in errs:
            bad += 1
            print(f"ERROR {p.relative_to(ROOT)}: {e}")
    print(f"{n} articles, {bad} errors")
    return 1 if bad else 0


def git_changed(base):
    r = subprocess.run(["git", "diff", "--name-only", base], cwd=ROOT, capture_output=True, text=True, check=True)
    return [x for x in r.stdout.split("\n") if x]


def cmd_scope(a):
    base = a[a.index("--base") + 1] if "--base" in a else "HEAD^1"
    try:
        files = git_changed(base)
    except subprocess.CalledProcessError:
        print("scope-check: base not available, skipped")
        return 0
    if not any(f.startswith("03_Atlas_Core/articles/") and ID_RE.match(Path(f).stem) for f in files):  # tooling PRs add README/GROK/code, not <ID>.md
        print("scope-check: no article changes")
        return 0
    stray = [f for f in files if not f.startswith(ALLOWED_PR_PREFIXES)]
    for f in stray:
        print(f"ERROR article PR also changes {f}; owner articles never edit other files")
    print(f"scope-check: {len(files)} changed files, {len(stray)} outside articles/ and changes/")
    return 1 if stray else 0


def article_index():
    ids, out = known_ids(), {}
    for stem, p in load_articles().items():
        errs, meta, body = check_article(p, ids)
        if errs:
            continue  # the validator fails CI; the site never embeds an invalid article
        out[stem] = {"title": meta["title"], "author": meta["author"], "status": meta["status"],
                     "sources": meta["sources"], "body": body, "updated": meta.get("updated", "")}
    return out


# ---------------------------------------------------------------- glossary

def build_rows():
    concepts, heads = read("concepts.json"), read("headings.json")
    heads = heads if isinstance(heads, list) else heads.get("headings", [])
    nodes = {c["id"]: c for c in concepts}
    for h in heads:
        nodes.setdefault(h["id"], h)
    findings = {f["id"]: f for f in read("scientific_findings.json")}
    parent = {n["child"]: n["parent"] for n in read("navigation.json")}
    for h in heads:
        if h.get("parent"):
            parent.setdefault(h["id"], h["parent"])
    cats = {c["id"]: c for c in read("categories.json")}
    anchor_cat = {c["anchor"]: c["id"] for c in cats.values() if c.get("anchor")}
    primary = {}
    for m in read("memberships.json"):
        if m.get("role") == "primary":
            primary.setdefault(m["concept_id"], m["category_id"])

    def top(cid):
        while cats.get(cid, {}).get("parents"):
            cid = cats[cid]["parents"][0]
        return cats.get(cid, {}).get("label")

    def chain(i):
        out, seen = [], set()
        while i in parent and i not in seen:
            seen.add(i)
            i = parent[i]
            out.append(i)
        return out[::-1]

    rel = {}
    for r in read("relationships.json"):
        rel.setdefault(r["from"], []).append((r.get("strength") or 0, r["type"], r["to"], "out"))
        rel.setdefault(r["to"], []).append((r.get("strength") or 0, r["type"], r["from"], "in"))
    articles = article_index()
    rows = []
    for i, n in nodes.items():
        path = chain(i)
        branch = None
        for anc in path:
            if anc in anchor_cat:
                branch = top(anchor_cat[anc])
                break
        branch = branch or top(primary.get(i)) or (top(anchor_cat[i]) if i in anchor_cat else None) or "Unplaced"
        d = (n.get("description") or {}).get("en")
        src = "description"
        if not d:
            d = " ".join(findings[f]["statement"] for f in n.get("description_findings", []) if f in findings)
            src = "findings"
        if not d:
            d, src = n.get("summary") or n.get("scope_note") or "", "summary"
        links = [f"{t} {nodes[o]['label']['en'] if isinstance(nodes[o].get('label'), dict) else label(nodes[o])} ({o})"
                 for s, t, o, dr in sorted(rel.get(i, []), key=lambda x: -x[0])[:5] if o in nodes]
        rows.append({
            "id": i, "name": label(n), "name_th": (n.get("label") or {}).get("th") if isinstance(n.get("label"), dict) else None,
            "kind": "heading" if i.startswith("NAV-") else "concept", "type": n.get("type", "heading" if i.startswith("NAV-") else ""),
            "branch": branch, "path": " › ".join(label(nodes[p]) for p in path if p in nodes),
            "description": d, "description_source": src,
            "provisional": n.get("review_level") == "single-model" or n.get("status") == "provisional",
            "key_links": links, "article": i in articles,
            "article_status": articles[i]["status"] if i in articles else None})
    rows.sort(key=lambda r: (r["branch"], r["path"], r["name"] or ""))
    return rows


def cmd_glossary(_):
    rows = build_rows()
    GLOSS.mkdir(parents=True, exist_ok=True)
    static = [{k: v for k, v in r.items() if k not in ("article", "article_status")} for r in rows]
    (GLOSS / "glossary.json").write_text(json.dumps(static, ensure_ascii=False, indent=1) + "\n", "utf-8")
    with open(GLOSS / "glossary.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "kind", "type", "branch", "path", "provisional", "description", "key_links"])
        for r in static:
            w.writerow([r["id"], r["name"], r["kind"], r["type"], r["branch"], r["path"], "yes" if r["provisional"] else "",
                        r["description"], "; ".join(r["key_links"])])
    by = {}
    for r in static:
        by.setdefault(r["branch"], []).append(r)
    for old in GLOSS.glob("branch-*.md"):
        old.unlink()
    index = ["# Atlas glossary", "", f"{len(static)} items (concepts and navigation headings). Generated by "
             "`08_Tools/articles/articles.py glossary`; do not edit. Write an article for an item with "
             "`articles.py new <ID>`.", ""]
    for b, items in sorted(by.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", b.lower()).strip("-")
        index.append(f"- [{b}](branch-{slug}.md): {len(items)} items")
        lines = [f"# {b}", "", f"{len(items)} items. `P` = provisional (single-model checked).", ""]
        for r in items:
            d = r["description"].replace("\n", " ")
            lines += [f"## {r['name']} · `{r['id']}`" + (" · P" if r["provisional"] else ""),
                      f"*{r['kind']}{' · ' + r['type'] if r['type'] and r['kind'] == 'concept' else ''}* · {r['path'] or 'top level'}", "",
                      d or "_No description yet._"]
            if r["key_links"]:
                lines += ["", "Links: " + "; ".join(r["key_links"])]
            lines.append("")
        (GLOSS / f"branch-{slug}.md").write_text("\n".join(lines), "utf-8")
    (GLOSS / "README.md").write_text("\n".join(index) + "\n", "utf-8")
    print(f"glossary: {len(static)} items, {len(by)} branches -> {GLOSS.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------- daily workflow

def cmd_progress(a):
    rows = build_rows()
    by = {}
    for r in rows:
        s = by.setdefault(r["branch"], [0, 0, 0])
        s[0] += 1
        s[1] += r["article"] and r["article_status"] == "draft"
        s[2] += r["article"] and r["article_status"] == "reviewed"
    md = "--md" in a
    tot = [sum(v[i] for v in by.values()) for i in range(3)]
    if md:
        print("| Branch | Items | Drafts | Reviewed | Not written |\n|---|---:|---:|---:|---:|")
    for b, (n, d, r) in sorted(by.items()):
        print(f"| {b} | {n} | {d} | {r} | {n - d - r} |" if md else f"{b:34} {n:5} items  {d:4} draft  {r:4} reviewed  {n - d - r:5} to write")
    t = f"Total {tot[0]} items, {tot[1]} drafts, {tot[2]} reviewed, {tot[0] - tot[1] - tot[2]} to write ({100 * (tot[1] + tot[2]) / tot[0]:.1f}% started)"
    print(("\n" if md else "") + t)
    return 0


def cmd_next(a):
    n = int(next((x for x in a if x.isdigit()), 10))
    branch = a[a.index("--branch") + 1] if "--branch" in a else None
    rows = [r for r in build_rows() if not r["article"] and (not branch or branch.lower() in r["branch"].lower())]
    # concepts before headings; provisional first (least trustworthy text), then well-connected ones, then glossary order
    rows.sort(key=lambda r: (r["kind"] == "heading", not r["provisional"], -len(r["key_links"])))
    for r in rows[:n]:
        print(f"{r['id']}  {r['name']}  [{r['branch']}]{'  (provisional)' if r['provisional'] else ''}\n    {r['path'] or 'top level'}\n    {r['description'][:160]}")
    print(f"\n{min(n, len(rows))} of {len(rows)} unwritten. Start one: articles.py new <ID>")
    return 0


def cmd_new(a):
    if not a:
        print("usage: articles.py new <ID>")
        return 2
    ids, i = known_ids(), a[0]
    if i not in ids:
        print(f"{i} is not a concept or heading ID in Core")
        return 1
    p = ART / f"{i}.md"
    if p.exists():
        print(f"{p.relative_to(ROOT)} exists")
        return 1
    ART.mkdir(parents=True, exist_ok=True)
    p.write_text(TEMPLATE.format(id=i, title=ids[i]), "utf-8")
    print(f"created {p.relative_to(ROOT)}")
    return 0


def cmd_index(_):
    print(json.dumps(article_index(), ensure_ascii=False, indent=1))
    return 0


def cmd_diagrams(a):
    ids, req = known_ids(), []
    for stem, p in load_articles().items():
        errs, meta, _ = check_article(p, ids)
        if meta and meta.get("needs_diagram"):
            req.append({"id": stem, "label": ids.get(stem, meta["title"]), "note": meta.get("diagram_note", "")})
    out = {"schema": "tgeo-diagram-requests-0.1", "note": "Candidates are NOT approved. Pick one, then add VIS-*.json via 08_Tools/diagrams (status proposed until reviewed).", "items": req}
    if "--find" in a:
        sys.path.insert(0, str(ROOT / "08_Tools/diagrams"))
        import commons_find as cf
        for it in out["items"]:
            try:
                it["candidates"] = cf.find(it["label"])
            except RuntimeError as e:
                print("skip", it["id"], e)
                it["candidates"] = []
            for c in it["candidates"]:  # thumbnails at standard Commons widths
                t = c.get("thumb_url") or ""
                c["thumbs"] = {w: re.sub(r"/\d+px-", f"/{w}px-", t) for w in (320, 640, 960)} if t else {}
    dest = ROOT / "03_Atlas_Core/visuals/audit/article-diagram-requests.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(req)} articles flagged needs_diagram -> {dest.relative_to(ROOT)}" + ("" if "--find" in a else " (add --find to search Commons)"))
    for it in req:
        print(f"  {it['id']} {it['label']}: {it['note'] or '-'}" + (f" [{len(it.get('candidates', []))} candidates]" if "--find" in a else ""))
    return 0


COMMANDS = {"glossary": cmd_glossary, "validate": cmd_validate, "scope-check": cmd_scope, "progress": cmd_progress,
            "next": cmd_next, "new": cmd_new, "index": cmd_index, "diagrams": cmd_diagrams}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    sys.exit(COMMANDS[sys.argv[1]](sys.argv[2:]))
