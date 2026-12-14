"""Ground the score 1-2 concepts of discovery-01 with sourced claims, in batches, with the PR 78/82 pipeline.

  python fullfill.py dedupe|run

Needs 08_Tools/gapfill/gapfill.py (PR 78) and 08_Tools/coreconcepts/fill.py (PR 82). Candidate only: never writes
Core, allocates no permanent IDs. Everything is cached under run/, so a rerun resumes and costs nothing again.
API spend is capped at TOTAL_CAP and BATCH_CAP a batch; a batch that fails a gate stops the run.
"""
import base64
import json
import re
import socket
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "08_Tools" / "coreconcepts"))
import fill as f  # noqa: E402  (also puts gapfill on the path and sets its user agent)

g = f.g
TEST = f.HERE / "run"
RUN = f.RUN = g.RUN = HERE / "run"
PROPOSALS = ROOT / "03_Atlas_Core" / "proposals" / "full-concepts-01"
BASE, BRANCH = "claude/core-concept-claims", "claude/full-concept-claims"
TOTAL_CAP, BATCH_CAP, SIZE = 12.0, 2.0, 500
BOOKS = ROOT / "02_OCR" / "outputs" / "ocr" / "batch" / "300dpi"
THREAD = ("https://claude.ai/code/project/chan_011TN8DjgpmJYzqpnKvfMchr"
          "?thread=cmsg_011TN8DjgpmJYzqpnKvfMchr2qnA4gfsBA2TdqsftuvUt9")
batch_topics, full_names = [], {}
g.gaps = lambda top: batch_topics
g.candidates = lambda name: retrying(lambda: f._candidates(full_names.get(name, name)))


class Gate(Exception):
    pass


def retrying(call, tries=6):
    for i in range(tries):
        try:
            return call()
        except Exception as e:
            if i == tries - 1:
                raise
            print("retry", type(e).__name__, str(e)[:200], flush=True)
            time.sleep(60 * (i + 1))


def topics():
    path = RUN / "topics.json"
    if not path.exists():
        RUN.mkdir(exist_ok=True)
        for name in ("known.json", "domains.json"):
            g.save(RUN / name, g.load(TEST / name))
        have = g.load(RUN / "known.json")
        for t in g.load(TEST / "topics.json")["topics"]:
            for k in f.variants(t["full"]) | ({t["th"]} if t["th"] else set()):
                have.setdefault(k, "PR 82")
        g.save(RUN / "known.json", have)
        labels = {c["id"]: c["label"] for c in g.core()["categories"]}
        listed = g.load(f.DISCOVERY)["candidates"]
        order = sorted((i for i, c in enumerate(listed) if c["score"] < 3), key=lambda i: -listed[i]["score"])
        keep, skipped, seen = [], [], set()
        for i in order:
            c = listed[i]
            full, th = c["label"]["en"], (c["label"].get("th") or "").strip()
            keys = f.variants(full)
            where = next((have[k] for k in keys | {th} if k in have), None) or ("repeat in list" if keys & seen else None)
            if where or not keys:
                skipped.append({"name": full, "why": where or "no usable name"})
                continue
            seen |= keys
            keep.append({"i": i, "name": re.sub(r"\s*\(.*?\)", "", full), "full": full, "th": th, "score": c["score"],
                         "theme": c["parent"], "parent": c["parent"], "branch": c["branch"],
                         "theme_label": labels.get(c["parent"], "-")})
        g.save(path, {"listed": len(order), "topics": keep, "skipped": skipped})
    return g.load(path)


def used_articles():
    """Article title -> the concept it already grounds, so two names for one article are filled once."""
    path = RUN / "articles.json"
    if not path.exists():
        g.save(path, {f.norm(d["article"]): d["topic"] for d in map(g.load, (TEST / "sources").glob("*.json"))
                      if f.norm(d["article"]) == f.norm(d["topic"])})
    return g.load(path)


def fetch(ts):
    """Pick an article per topic and read its references, serially for Wikipedia. Returns the names that failed."""
    have, used = g.load(RUN / "known.json"), used_articles()
    arts = g.pick([dict(t) for t in ts], {t["parent"]: t["theme_label"] for t in ts})
    todo = []
    for t in ts:
        art = arts.get(t["i"])
        if not art:
            print("no article", t["name"], flush=True)
            continue
        key = f.norm(art["title"])
        if not art["section"]:
            why = None
            if key in have and key not in f.variants(t["full"]):
                why = "same article as %s (%s)" % (art["title"], have[key])
            elif used.get(key, t["name"]) != t["name"]:
                why = "same article as %s" % used[key]
            if why:
                g.save(RUN / "dupes" / ("%d.json" % t["i"]), {"name": t["full"], "why": why})
                continue
            used[key] = t["name"]
        todo.append((t, art))
    g.save(RUN / "articles.json", used)
    for attempt in range(3):
        failed = []
        for t, art in todo:
            try:
                g.fetch_topic(t, art, BOOKS)
            except Exception as e:
                print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
                failed.append((t, art))
        todo = failed
        if not todo:
            break
        time.sleep(120)
    return [t["name"] for t, _ in todo]


def check(data):
    """Deterministic integrity of one batch candidate."""
    core = {c["id"] for c in g.core()["concepts"]}
    new = {c["provisional_id"] for c in data["concepts"]}
    bad = [c["provisional_id"] for c in data["claims"] if c["subject"] not in new]
    for r in data["relationships"]:  # a link may name a concept whose claims were all rejected; it says so
        missing = {r["from"], r["to"]} - core - new
        if missing and not (r["needs_new_concept"] and len(missing) == 1 and min(missing).startswith("TGN-")):
            bad.append(r["provisional_id"])
    for x in data["claims"] + data["relationships"]:
        if not all(e["quote"] and e["source_id"] in data["sources"] for e in x["evidence"]):
            bad.append(x["provisional_id"])
    for key in ("claims", "relationships", "concepts"):
        ids = [x["provisional_id"] for x in data[key]]
        bad += ["duplicate %s" % i for i in set(ids) if ids.count(i) > 1]
    if bad:
        raise Gate("integrity: %d bad records, e.g. %s" % (len(bad), bad[:3]))


def report(n, ts, skipped, failed):
    out = g.OUT
    g.report(0)
    by_id = {g.sid("TGN-", t["name"]): t for t in batch_topics}
    data = g.load(out / "candidate.json")
    for c in data["concepts"]:
        t = by_id[c["provisional_id"]]
        c["label"] = {"en": t["full"], "th": t["th"] or c["label"]["th"]}
    data["memberships"] = [{"concept": c["provisional_id"], "category_id": by_id[c["provisional_id"]]["parent"],
                            "role": "primary"} for c in data["concepts"]]
    data["claims"] = list({c["provisional_id"]: c for c in data["claims"]}.values())
    old = data["counts"]
    cost = g.spent() - g.load(RUN / "state.json")[str(n)]["start"]
    counts = {"listed": len(ts), "skipped_as_duplicates": len(skipped), "searched": len(batch_topics),
              "with_article": old["with_article"], "with_cited_reference_text": old["with_cited_reference_text"],
              "concepts_with_claims": old["new_concepts"], "claims": len(data["claims"]), "links": old["links"],
              "claim_sources": old["claim_sources"], "rejected_by_check": old["rejected_by_check"],
              "rejected_by_rules": old["rejected_by_rules"], "held_weak_website": old["held_weak_website"],
              "fetch_failed": len(failed), "cost_usd": round(cost, 3)}
    for k in ("textbook_claims",):
        data.pop(k, None)
    data.update(run="full-concepts-01", batch=n, counts=counts, skipped=skipped)
    g.save(out / "candidate.json", data)
    md = (out / "REPORT.md").read_text(encoding="utf-8")
    table = md[md.index("## Per topic"):].replace("## Gaps still without a claim", "## Concepts still without a claim")
    head = ["# Full concepts 01, batch %02d" % n, "",
            "Candidate only. Core is unchanged and no permanent ID is allocated. Every kept claim and link quotes a "
            "reference cited by Wikipedia, or a Wikipedia revision (CC BY-SA 4.0); a script found the quote verbatim "
            "and a Claude model judged that it supports the statement. This is not independent scientific review.", "",
            "## Counts", ""] + ["- %s: %s" % (k.replace("_", " "), v) for k, v in counts.items()] + [
            "", "## Skipped as duplicates", ""] + ["- %s: %s" % (x["name"], x["why"]) for x in skipped] + [""]
    (out / "REPORT.md").write_text("\n".join(head) + "\n" + table, encoding="utf-8")
    print("BATCH", n, json.dumps(counts), "total $%.3f" % g.spent(), flush=True)
    check(data)
    drafts = [g.load(p) for p in (RUN / "answers" / ("draft-%d.json" % t["i"]) for t in batch_topics) if p.exists()]
    if len(failed) > 0.1 * len(batch_topics):
        raise Gate("%d of %d fetches failed" % (len(failed), len(batch_topics)))
    if sum(not d for d in drafts) > 0.05 * len(drafts):
        raise Gate("too many unreadable model answers")
    if old["new_concepts"] < 0.5 * old["with_article"]:
        raise Gate("only %d of %d concepts with an article got a claim" % (old["new_concepts"], old["with_article"]))


def batch(n, ts):
    state = g.load(RUN / "state.json", {})
    state.setdefault(str(n), {"start": g.spent()})
    g.save(RUN / "state.json", state)
    g.CAP = min(TOTAL_CAP, state[str(n)]["start"] + BATCH_CAP)
    g.OUT = PROPOSALS / ("batch-%02d" % n)
    batch_topics[:] = ts
    full_names.clear()
    full_names.update({t["name"]: t["full"] for t in ts})
    failed = fetch(ts)
    dupes = {p.stem: p for p in (RUN / "dupes").glob("*.json")}
    skipped = [g.load(dupes[str(t["i"])]) for t in ts if str(t["i"]) in dupes]
    batch_topics[:] = [t for t in ts if str(t["i"]) not in dupes]
    g.draft(0)
    g.verify(0)
    report(n, ts, skipped, failed)


def summary(note):
    rows = [g.load(p)["counts"] for p in sorted(PROPOSALS.glob("batch-*/candidate.json"))]
    total = {k: sum(r[k] for r in rows) for k in rows[0] if k != "claim_sources"} if rows else {}
    if total:
        total["cost_usd"] = round(g.spent(), 3)
    listed = g.load(RUN / "topics.json")
    lines = ["# Full concepts 01: sourced claims for the score 1-2 concepts of discovery-01", "",
             "Candidate only. Core is unchanged and no permanent ID is allocated.", "",
             "Status: " + note, "",
             "- concepts on the list: %d" % listed["listed"],
             "- skipped before search as duplicates: %d" % len(listed["skipped"]),
             "- batches in this candidate: %d" % len(rows)]
    lines += ["- %s: %s" % (k.replace("_", " "), v) for k, v in total.items()]
    PROPOSALS.mkdir(parents=True, exist_ok=True)
    (PROPOSALS / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    g.save(PROPOSALS / "skipped.json", listed["skipped"])
    return total


def api(*args, body=None):
    return json.loads(g.gh(*args, body=body))


def push(dirs, message):
    repo = "repos/%s" % g.REPO
    try:
        head, exists = api(repo + "/git/ref/heads/" + BRANCH)["object"]["sha"], True
    except RuntimeError:
        head, exists = api(repo + "/git/ref/heads/" + BASE)["object"]["sha"], False
    files = [Path(__file__).resolve(), PROPOSALS / "REPORT.md", PROPOSALS / "skipped.json"]
    files += [p for d in dirs for p in (d / "candidate.json", d / "REPORT.md") if p.exists()]
    tree = []
    for path in files:
        blob = api(repo + "/git/blobs", body={"content": base64.b64encode(path.read_bytes()).decode(),
                                              "encoding": "base64"})["sha"]
        tree.append({"path": path.relative_to(ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    change = g.gh("-H", "Accept: application/vnd.github.raw", repo + "/contents/CHANGELOG.md?ref=" + head)
    if "full concepts 01" not in change:
        note = ("## Unreleased: full concepts 01 (candidate)\n\n- `08_Tools/fullfill/fullfill.py` grounds the score 1-2 "
                "concepts of discovery-01 with sourced claims and typed links; output in "
                "`03_Atlas_Core/proposals/full-concepts-01/`. Core unchanged.\n\n")
        at = change.find("\n## ")
        change = change[:at + 1] + note + change[at + 1:] if at >= 0 else change + "\n" + note
        tree.append({"path": "CHANGELOG.md", "mode": "100644", "type": "blob", "content": change})
    base = api(repo + "/git/commits/" + head)["tree"]["sha"]
    new_tree = api(repo + "/git/trees", body={"base_tree": base, "tree": tree})["sha"]
    commit = api(repo + "/git/commits", body={
        "message": message + "\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>",
        "tree": new_tree, "parents": [head]})["sha"]
    if exists:
        api(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    else:
        api(repo + "/git/refs", body={"ref": "refs/heads/" + BRANCH, "sha": commit})
    print("pushed", commit, flush=True)


def open_pr(note, total):
    repo, owner = "repos/%s" % g.REPO, g.REPO.split("/")[0]
    found = api(repo + "/pulls?state=open&head=%s:%s" % (owner, BRANCH))
    body = "\n".join([
        '<!-- claude-projects-attribution: {"github_login":"vixinityvixinity"} -->',
        "_Requested by **vixinity** · [project thread](%s)_" % THREAD, "",
        "Candidate claims, typed links and proposed parents for the score 1-2 concepts of discovery-01. Core is "
        "unchanged and no permanent ID is allocated.", "",
        "Stacked on #82 (and #81). The script also imports `08_Tools/gapfill/gapfill.py` from #78, which was merged "
        "into the #77 branch and is not on main yet.", "",
        "Status: " + note, "",
        *["- %s: %s" % (k.replace("_", " "), v) for k, v in total.items()], "",
        "Checks are by script (verbatim quote) and model, not independent scientific review.", "",
        "🤖 Generated with [Claude Code](https://claude.com/claude-code)"])
    if found:
        api(repo + "/pulls/%d" % found[0]["number"], "-X", "PATCH", body={"body": body})
        print("PR", found[0]["html_url"])
        return
    pr = api(repo + "/pulls", body={"title": "Full concepts 01: sourced claims for the remaining discovery-01 concepts",
                                    "head": BRANCH, "base": BASE, "body": body})
    for extra in (("/issues/%d/assignees" % pr["number"], {"assignees": [owner]}),
                  ("/pulls/%d/requested_reviewers" % pr["number"], {"reviewers": [owner]})):
        try:
            api(repo + extra[0], body=extra[1])
        except RuntimeError as e:
            print("skipped:", str(e)[:120])
    print("PR", pr["html_url"])


def run():
    ts = topics()["topics"]
    parts = [ts[i:i + SIZE] for i in range(0, len(ts), SIZE)]
    note = "complete: all %d batches done" % len(parts)
    for n, part in enumerate(parts, 1):
        done = g.load(RUN / "state.json", {}).get(str(n), {}).get("done")
        if done:
            continue
        try:
            for attempt in range(4):
                try:
                    batch(n, part)
                    break
                except Gate:
                    raise
                except Exception:
                    traceback.print_exc()
                    if attempt == 3:
                        raise
                    time.sleep(600)
        except (Gate, Exception, SystemExit) as e:
            note = "stopped at batch %d of %d: %s: %s" % (n, len(parts), type(e).__name__, str(e)[:300])
            break
        state = g.load(RUN / "state.json")
        state[str(n)]["done"] = True
        g.save(RUN / "state.json", state)
        summary("running: %d of %d batches done" % (n, len(parts)))
        try:
            retrying(lambda: push([PROPOSALS / ("batch-%02d" % n)], "Full concepts 01: batch %02d" % n), 3)
        except Exception as e:  # everything is on disk; the final push sends all batches again
            print("push failed", str(e)[:200], flush=True)
    print("END", note, flush=True)
    total = summary(note)
    if total:
        retrying(lambda: push(sorted(PROPOSALS.glob("batch-*")), "Full concepts 01: " + note[:60]), 3)
        retrying(lambda: open_pr(note, total), 3)
    print("FINISHED", note, json.dumps(total), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "dedupe":
        d = topics()
        print(d["listed"], "listed;", len(d["topics"]), "to search;", len(d["skipped"]), "skipped;",
              sum(t["score"] == 2 for t in d["topics"]), "of score 2")
    elif mode == "run":
        run()
    else:
        raise SystemExit(__doc__)
