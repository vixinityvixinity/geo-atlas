"""Sourced claims for the new-concept candidates found from unlinked diagram labels (label_gaps.py), one batch.

  python label_fill.py dedupe|run

Reuses the PR 78/82/83 pipeline (08_Tools/gapfill, coreconcepts, fullfill): Wikipedia is fetched serially, Wikipedia
alone is accepted, weak websites are held, Haiku/Sonnet by API with the owner's key. Candidate only: never writes
Core, allocates no permanent IDs. Cached under run/, so a rerun resumes. API spend stops at CAP; a failed gate stops.
Needs the gh CLI signed in and ANTHROPIC_API_KEY (Windows user variable).
"""
import json
import re
import socket
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "08_Tools" / "fullfill"))
import fullfill as ff  # noqa: E402

f, g = ff.f, ff.g
RUN = ff.RUN = f.RUN = g.RUN = HERE / "run-label-fill"
PROPOSALS = ff.PROPOSALS = ROOT / "03_Atlas_Core" / "proposals" / "label-concepts-01"
GAPS = ROOT / "03_Atlas_Core" / "visuals" / "annotate" / "gaps" / "candidates.json"
BASE = ff.BASE = "claude/project-thread-uzqjk5"
BRANCH = ff.BRANCH = "claude/diagram-label-fill"
ff.TOTAL_CAP = ff.BATCH_CAP = CAP = 2.5
ff.__file__ = __file__  # ff.push sends this script, not fullfill.py
THREAD = ("https://claude.ai/code/project/chan_011TN8DjgpmJYzqpnKvfMchr"
          "?thread=cmsg_011TN8DjgpmJYzqpnKvfMchr9wLPyEWJ9zUt5ECrMz7TCA")


def clean(s):
    """Undo UTF-8 text that was decoded as a Windows code page (en-dash -> 'ΓÇô'); leaves good text alone."""
    if not isinstance(s, str) or s.isascii():
        return s
    for cp in ("cp437", "cp1252"):
        try:
            fixed = s.encode(cp).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if fixed != s:
            return fixed
    return s


def known():
    """Normalised name -> where it already exists (Core, and every earlier candidate file)."""
    path = RUN / "known.json"
    if not path.exists():
        have = {}

        def add(where, *names):
            for n in names:
                if not n:
                    continue
                for k in ({n.strip()} if re.search("[\u0e00-\u0e7f]", n) else f.variants(n)):
                    have.setdefault(k, where)

        for c in g.core()["concepts"]:
            add("Core " + c["id"], c["label"].get("en"), c["label"].get("th"), *(c.get("aliases") or []))
        for p in sorted((ROOT / "03_Atlas_Core" / "proposals").glob("**/candidate*.json")):
            d = g.load(p)
            for c in (d.get("concepts") or []) if isinstance(d, dict) else []:
                add(p.parent.name, c["label"].get("en"), c["label"].get("th"))
        for c in g.load(f.DISCOVERY)["candidates"]:
            add("discovery-01", c["label"]["en"], c["label"].get("th"))
        g.save(path, have)
    return g.load(path)


def topics():
    path = RUN / "topics.json"
    if path.exists():  # a cache from before the repair: fix its names in place, keep every index
        cached = g.load(path)
        names = [t[k] for t in cached["topics"] for k in ("name", "full")]
        for t in cached["topics"]:
            for k in ("name", "full"):
                t[k] = clean(t[k])
        for x in cached["skipped"]:
            x["name"] = clean(x["name"])
        if names != [t[k] for t in cached["topics"] for k in ("name", "full")]:
            g.save(path, cached)
    else:
        RUN.mkdir(exist_ok=True)
        have = known()
        labels = {c["id"]: c["label"] for c in g.core()["categories"]}
        keep, skipped, seen = [], [], set()
        rows = g.load(GAPS)["candidates"]
        for c in rows:
            c["name"] = clean(c["name"])
        for i, c in enumerate(sorted(rows, key=lambda c: -c["count"])):
            parent = c["parent"] or "cat-geo"
            keys = f.variants(c["name"])
            where = next((have[k] for k in keys if k in have and not have[k].startswith("discovery")), None) \
                or ("repeat in list" if keys & seen else None)
            if where or not keys:
                skipped.append({"name": c["name"], "why": where or "no usable name"})
                continue
            seen |= keys
            keep.append({"i": i, "name": re.sub(r"\s*\(.*?\)", "", c["name"]), "full": c["name"], "th": "",
                         "score": c["count"], "theme": parent, "parent": parent, "branch": parent,
                         "theme_label": labels.get(parent, "-"), "diagrams": c["diagrams"]})
        g.save(path, {"listed": len(rows), "topics": keep, "skipped": skipped})
    return g.load(path)


ff.topics = topics


def open_pr(total):
    repo, owner = "repos/%s" % g.REPO, g.REPO.split("/")[0]
    if ff.api(repo + "/pulls?state=open&head=%s:%s" % (owner, BRANCH)):
        print("PR already open")
        return
    body = "\n".join([
        '<!-- claude-projects-attribution: {"github_login":"vixinityvixinity"} -->',
        "_Requested by **vixinity** · [project thread](%s)_" % THREAD, "",
        "Candidate claims, typed links and proposed parents for the new concepts found from unlinked diagram labels "
        "(`label_gaps.py`, PR 95). Core is unchanged and no permanent ID is allocated. Stacked on PR 95.", "",
        *["- %s: %s" % (k.replace("_", " "), v) for k, v in total.items()], "",
        "Checks are by script (verbatim quote) and model, not independent scientific review.", "",
        "🤖 Generated with [Claude Code](https://claude.com/claude-code)"])
    pr = ff.api(repo + "/pulls", body={"title": "Label concepts 01: sourced claims for diagram-label concepts",
                                       "head": BRANCH, "base": BASE, "body": body})
    for extra in (("/issues/%d/assignees" % pr["number"], {"assignees": [owner]}),
                  ("/pulls/%d/requested_reviewers" % pr["number"], {"reviewers": [owner]})):
        try:
            ff.api(repo + extra[0], body=extra[1])
        except RuntimeError as e:
            print("skipped:", str(e)[:120])
    print("PR", pr["html_url"])


def relabel():
    """The shared code names its output full-concepts-01; say what this run is."""
    for p in [PROPOSALS / "REPORT.md", PROPOSALS / "batch-01" / "REPORT.md", PROPOSALS / "batch-01" / "candidate.json"]:
        if p.exists():
            p.write_text(p.read_text(encoding="utf-8").replace("full-concepts-01", "label-concepts-01")
                         .replace("Full concepts 01", "Label concepts 01")
                         .replace("the score 1-2 concepts of discovery-01", "concepts found from unlinked diagram labels"),
                         encoding="utf-8")


def retry_misses():
    """Topics that found no article before (no source file, not a duplicate) get a fresh look: an empty cached
    candidate list is searched again (redirects + search, serial), and the pick is asked again with a fixed note
    that a redirect or alias of the article, or the standard broader article, counts. Topics that already have
    sources are left exactly as they are."""
    ts = topics()["topics"]
    miss = [t for t in ts if not (RUN / "sources" / ("%d.json" % t["i"])).exists()
            and not (RUN / "dupes" / ("%d.json" % t["i"])).exists()]
    if not miss:
        return []
    for t in miss:
        cand = RUN / "cand" / ("%d.json" % t["i"])
        if cand.exists() and not g.load(cand):
            cand.unlink()
    print("retrying %d topics with no article yet" % len(miss), flush=True)
    original, note = g.pick, (" A redirect or alias of the article (the topic is another name for it), or the standard "
                              "broader article that has a section on the topic, is acceptable.")
    def pick(topics_, themes):
        old = g.PICK
        g.PICK = old + note
        try:
            ids = [t["i"] for t in miss]
            got = original([t for t in topics_ if t["i"] in ids], themes) if any(t["i"] in ids for t in topics_) else {}
        finally:
            g.PICK = old
        return got
    ff.g.pick = pick
    return miss


def run():
    ts = topics()["topics"]
    note = "complete: 1 batch done"
    miss = retry_misses()
    try:
        ff.batch(1, ts)
    except (ff.Gate, Exception, SystemExit) as e:
        traceback.print_exc()
        note = "stopped: %s: %s" % (type(e).__name__, str(e)[:300])
    left = {t["full"]: [x["title"] for x in g.load(RUN / "cand" / ("%d.json" % t["i"]), [])] for t in miss
            if not (RUN / "sources" / ("%d.json" % t["i"])).exists()}
    g.save(RUN / "misses.json", left)  # still no article: what the search offered
    print("still no article: %d (see run-label-fill/misses.json)" % len(left), flush=True)
    state = g.load(RUN / "state.json", {})
    state.get("1", {})["done"] = note.startswith("complete")
    g.save(RUN / "state.json", state)
    total = ff.summary(note)
    relabel()
    print("END", note, flush=True)
    if total:
        ff.retrying(lambda: ff.push([PROPOSALS / "batch-01"], "Label concepts 01: " + note[:60]), 3)
        ff.retrying(lambda: open_pr(total), 3)
    print("FINISHED", note, json.dumps(total), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "dedupe":
        d = topics()
        print(d["listed"], "listed;", len(d["topics"]), "to search;", len(d["skipped"]), "skipped:",
              json.dumps(d["skipped"], ensure_ascii=False))
    elif mode == "run":
        run()
    else:
        raise SystemExit(__doc__)
