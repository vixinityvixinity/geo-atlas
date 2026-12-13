"""Ground the score-3 ("core") concepts of discovery-01 with sourced claims, reusing the PR 78 gap-fill pipeline.

  python fill.py dedupe|all|publish

Needs 08_Tools/gapfill/gapfill.py (PR 78). Candidate only: never writes Core, allocates no permanent IDs.
Everything is cached under run/, so a rerun costs nothing. API spend is capped at CAP (Haiku, Sonnet for disputes).
"""
import base64
import json
import re
import socket
import sys
import time
import unicodedata
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "08_Tools" / "gapfill"))
import gapfill as g  # noqa: E402

g.RUN = RUN = HERE / "run"
g.OUT = OUT = ROOT / "03_Atlas_Core" / "proposals" / "core-concepts-01"
g.PRIOR, g.CAP = 0.0, 5.0
g.AGENT = "TGeoAtlas-research/1.0 (educational geography atlas; grounding candidate claims from cited sources)"
BASE, BRANCH = "claude/concept-discovery", "claude/core-concept-claims"
DISCOVERY = ROOT / "03_Atlas_Core" / "proposals" / "discovery-01" / "candidates.json"
GAPFILL = ROOT / "03_Atlas_Core" / "proposals" / "gapfill-01" / "candidate.json"


def norm(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace("isation", "ization")
    words = re.sub(r"[^a-z0-9]+", " ", s).split()
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")) else w for w in words)


def variants(name):
    """The name, the name without its parenthesis, and a multi-word parenthesis (an alias, not a sense tag)."""
    out = {norm(name), norm(re.sub(r"\s*\(.*?\)", "", name))}
    out |= {norm(x) for x in re.findall(r"\((.*?)\)", name) if " " in x}
    return out - {""}


def remote(path, ref):
    return json.loads(g.gh("-H", "Accept: application/vnd.github.raw",
                           "repos/%s/contents/%s?ref=%s" % (g.REPO, path, ref)))


def strings(obj, keys):
    """Every string found under one of the keys, at any depth."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys:
                yield from [x for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)]
            yield from strings(v, keys)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v, keys)


def known():
    """Normalised name -> where it already exists."""
    path = RUN / "known.json"
    if not path.exists():
        core = g.core()
        rows = []

        def add(where, names):
            rows.extend((n, where) for n in names if n)

        for c in core["concepts"]:
            add("Core " + c["id"], [c["label"].get("en"), c["label"].get("th")] + (c.get("aliases") or []))
        # id_aliases.json is not used: its legacy_id values are viewer keys ("climate" means Climatology), not names.
        for x in g.load(GAPFILL)["concepts"]:
            add("PR 78", [x["label"].get("en"), x["label"].get("th")])
        add("PR 79", strings(remote("03_Atlas_Core/proposals/naming-audit-01/proposals.json", "claude/naming-audit-01"),
                             ("en", "th", "new_en", "new_th", "keep_as_aliases", "aliases")))
        for c in remote("03_Atlas_Core/data/concepts.json", "codex/core-naming-koppen"):
            add("PR 80", [c["label"].get("en"), c["label"].get("th")] + (c.get("aliases") or []))
        out = {}
        for name, where in rows:
            thai = re.search("[฀-๿]", name)
            out.setdefault(name.strip() if thai else norm(name), where)
        out.pop("", None)
        g.save(path, out)
    return g.load(path)


def topics(top=0):
    path = RUN / "topics.json"
    if not path.exists():
        have, labels = known(), {c["id"]: c["label"] for c in g.core()["categories"]}
        keep, skipped, seen = [], [], set()
        core3 = [c for c in g.load(DISCOVERY)["candidates"] if c["score"] == 3]
        for i, c in enumerate(core3):
            full, th = c["label"]["en"], (c["label"].get("th") or "").strip()
            keys = variants(full)
            where = next((have[k] for k in keys | {th} if k in have), None) or ("repeat in list" if keys & seen else None)
            if where:
                skipped.append({"name": full, "why": where})
                continue
            seen |= keys
            keep.append({"i": i, "name": re.sub(r"\s*\(.*?\)", "", full), "full": full, "th": th, "theme": c["parent"],
                         "parent": c["parent"], "branch": c["branch"], "theme_label": labels.get(c["parent"], "-")})
        g.save(path, {"listed": len(core3), "topics": keep, "skipped": skipped})
    return g.load(path)["topics"]


g.gaps = topics
_candidates = g.candidates


def candidates(name):
    full = next((t["full"] for t in topics() if t["name"] == name), name)
    for i in range(5):
        try:
            return _candidates(full)
        except (urllib.error.URLError, TimeoutError, OSError):
            if i == 4:
                raise
            time.sleep(60 * (i + 1))


g.candidates = candidates


def fetch():
    ts, have = topics(), known()
    arts = g.pick(ts, {t["parent"]: t["theme_label"] for t in ts})
    failed = []
    for t in ts:
        art = arts.get(t["i"])
        if not art:
            print("no article", t["name"], flush=True)
        elif not art["section"] and norm(art["title"]) not in variants(t["full"]) and norm(art["title"]) in have:
            g.save(RUN / "dupes" / ("%d.json" % t["i"]), {"name": t["full"], "why": "same article as %s (%s)"
                                                         % (art["title"], have[norm(art["title"])])})
        else:
            failed.append((t, art))
    for _ in range(3):
        todo, failed = failed, []
        for t, art in todo:
            try:
                g.fetch_topic(t, art, ROOT / "02_OCR" / "outputs" / "ocr" / "batch" / "300dpi")
            except Exception as e:
                print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
                failed.append((t, art))
        if not failed:
            break
        time.sleep(120)


def report():
    """gapfill's report, then the proposed parents and Thai names of discovery-01 and this run's own heading."""
    g.report(0)
    ts = topics()
    data = g.load(OUT / "candidate.json")
    by_id = {g.sid("TGN-", t["name"]): t for t in ts}
    for c in data["concepts"]:
        t = by_id[c["provisional_id"]]
        c["label"]["th"] = t["th"] or c["label"]["th"]
        c["label"]["en"] = t["full"]
    data["memberships"] = [{"concept": c["provisional_id"], "category_id": by_id[c["provisional_id"]]["parent"],
                            "role": "primary"} for c in data["concepts"]]
    skipped = g.load(RUN / "topics.json")["skipped"] + [g.load(p) for p in sorted((RUN / "dupes").glob("*.json"))]
    listed = g.load(RUN / "topics.json")["listed"]
    counts = data["counts"]
    for k in ("thin_concepts_gaining_claims", "topics_with_textbook_passage", "textbook_claims_needing_scan_check"):
        counts.pop(k, None)
    counts = {"core_concepts_listed": listed, "skipped_as_duplicates": len(skipped),
              "searched": counts.pop("gaps") - (len(skipped) - len(g.load(RUN / "topics.json")["skipped"])), **counts}
    data.update(run="core-concepts-01", counts=counts, skipped=skipped)
    data.pop("textbook_claims", None)
    g.save(OUT / "candidate.json", data)
    md = (OUT / "REPORT.md").read_text(encoding="utf-8")
    table = md[md.index("## Per topic"):].replace("## Gaps still without a claim", "## Concepts still without a claim")
    cost = [x for x in md.splitlines() if x.startswith("- API cost")][0]
    head = ["# Core concepts 01: sourced claims for the core concepts of discovery-01", "",
            "Candidate only. Core is unchanged and no permanent ID is allocated. Every kept claim and link quotes "
            "a reference cited by Wikipedia, or a Wikipedia revision (CC BY-SA 4.0); a script found the quote verbatim "
            "and a Claude model judged that it supports the statement. This is not independent scientific review, and "
            "many references were read as abstracts or single passages. Parents are the discovery-01 proposals.", "",
            "## Counts", ""] + ["- %s: %s" % (k.replace("_", " "), v) for k, v in counts.items()] + [cost, "",
            "## Skipped as duplicates", ""] + ["- %s: %s" % (x["name"], x["why"]) for x in skipped] + [""]
    (OUT / "REPORT.md").write_text("\n".join(head) + "\n" + table, encoding="utf-8")
    print("COUNTS", json.dumps(counts), cost)


def publish():
    """Commit script and candidate to BRANCH, stacked on the discovery branch, and open the PR."""
    repo = "repos/%s" % g.REPO

    def api(*args, body=None):
        return json.loads(g.gh(*args, body=body))

    try:
        head, exists = api(repo + "/git/ref/heads/" + BRANCH)["object"]["sha"], True
    except RuntimeError:
        head, exists = api(repo + "/git/ref/heads/" + BASE)["object"]["sha"], False
    tree = []
    for path in (Path(__file__).resolve(), OUT / "candidate.json", OUT / "REPORT.md"):
        blob = api(repo + "/git/blobs", body={"content": base64.b64encode(path.read_bytes()).decode(),
                                              "encoding": "base64"})["sha"]
        tree.append({"path": path.relative_to(ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    change = g.gh("-H", "Accept: application/vnd.github.raw", repo + "/contents/CHANGELOG.md?ref=" + head)
    if "core concepts 01" not in change:
        note = ("## Unreleased: core concepts 01 (candidate)\n\n- `08_Tools/coreconcepts/fill.py` grounds the core "
                "concepts of discovery-01 with sourced claims and typed links; output in "
                "`03_Atlas_Core/proposals/core-concepts-01/`. Core unchanged.\n\n")
        at = change.find("\n## ")
        change = change[:at + 1] + note + change[at + 1:] if at >= 0 else change + "\n" + note
        tree.append({"path": "CHANGELOG.md", "mode": "100644", "type": "blob", "content": change})
    base = api(repo + "/git/commits/" + head)["tree"]["sha"]
    new_tree = api(repo + "/git/trees", body={"base_tree": base, "tree": tree})["sha"]
    commit = api(repo + "/git/commits", body={
        "message": "Core concepts 01: sourced candidate claims and links\n\n"
                   "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>",
        "tree": new_tree, "parents": [head]})["sha"]
    if exists:
        api(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    else:
        api(repo + "/git/refs", body={"ref": "refs/heads/" + BRANCH, "sha": commit})
    owner = g.REPO.split("/")[0]
    found = api(repo + "/pulls?state=open&head=%s:%s" % (owner, BRANCH))
    if found:
        print("PR", found[0]["html_url"])
        return
    counts = g.load(OUT / "candidate.json")["counts"]
    body = "\n".join([
        '<!-- claude-projects-attribution: {"github_login":"vixinityvixinity"} -->',
        "_Requested by **vixinity** · [project thread](https://claude.ai/code/project/chan_011TN8DjgpmJYzqpnKvfMchr"
        "?thread=cmsg_011TN8DjgpmJYzqpnKvfMchr4Q1KPrpaNpwtkArH2nLziN)_", "",
        "Candidate claims, typed links and proposed parents for the core concepts listed in discovery-01. Core is "
        "unchanged and no permanent ID is allocated.", "",
        "Stacked on #81. The script imports `08_Tools/gapfill/gapfill.py` from #78, so it needs that PR to run.", "",
        *["- %s: %s" % (k.replace("_", " "), v) for k, v in counts.items()],
        "- API cost: $%.3f of the $5 cap" % g.spent(), "",
        "Checks are by script (verbatim quote) and model, not independent scientific review.", "",
        "🤖 Generated with [Claude Code](https://claude.com/claude-code)"])
    pr = api(repo + "/pulls", body={"title": "Core concepts 01: sourced claims for discovery-01 core concepts",
                                    "head": BRANCH, "base": BASE, "body": body})
    for extra in (("/issues/%d/assignees" % pr["number"], {"assignees": [owner]}),
                  ("/pulls/%d/requested_reviewers" % pr["number"], {"reviewers": [owner]})):
        try:
            api(repo + extra[0], body=extra[1])
        except RuntimeError as e:
            print("skipped:", str(e)[:120])
    print("PR", pr["html_url"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "dedupe":
        ts = topics()
        print(len(ts), "to search; skipped:", json.dumps(g.load(RUN / "topics.json")["skipped"], ensure_ascii=False))
    elif mode == "all":
        fetch()
        g.draft(0)
        g.verify(0)
        report()
        publish()
    elif mode == "publish":
        publish()
    else:
        raise SystemExit(__doc__)
