"""Second pass over the night1 descriptions: source-fit check, better sources, Thai wording flags.

  py -3 second_pass.py check     # source-fit + Thai check of pass-1 drafts
  py -3 second_pass.py fill      # new sources, draft and check for mismatched and skipped concepts
  py -3 second_pass.py publish   # merge and push to the PR 72 branch
  py -3 second_pass.py all

Proposals only; never writes Core. Resumable. API spend is capped at CAP dollars across restarts.
"""
import base64
import collections
import json
import os
import re
import sys
import time
import traceback
import urllib.parse
from pathlib import Path

import describe as D

NIGHT = D.ROOT / "08_Tools" / "descriptions" / "runs" / "night1"
D.RUN = NIGHT.parent / "pass2"
D.CAP = 2.0
MODEL = "gemma4:12b"
PROPOSALS = "03_Atlas_Core/proposals/descriptions-night1/"

FIT = """You audit proposed descriptions for a geography atlas (Thai Geography Olympiad).
For each concept you get its place in the atlas (field path, type, Core definition, links to other concepts, textbook
claims), the source articles used, and the drafted sentences.
SOURCE FIT: do the sources describe the SAME thing as this concept, in the sense its field and links imply?
Mismatch examples: another sense of the word; a narrower special case (illegal dumping for the waste-management method
"open dump"); a different or much broader subject presented as if it were the concept's definition.
THAI: does the Thai term and Thai text read as natural academic Thai? Flag only clear problems (awkward or literal
wording, garbled text, wrong or unusual technical term).
Output exactly two lines per concept, nothing else:
ID|FIT   or   ID|MISMATCH|reason in at most 15 words
ID|TH_OK   or   ID|TH_POOR|problem in at most 15 words|suggested Thai wording"""

SUGGEST = """For each geography concept, name the Wikipedia articles most likely to define it in this exact sense.
Use the field path and links to choose the sense. A broader article is fine if it has a section defining the concept.
Output exactly one line per concept, nothing else:
ID|english title 1;english title 2;english search query|thai title or thai search query"""

PICK = """For each geography concept choose the candidate article that defines it in the sense its field and links imply.
An article about a broader subject is acceptable only if it names and explains this concept. Another sense, a different
subject or a narrower special case is not acceptable. When none fits, answer 0; a wrong source is worse than none.
Output exactly one line per concept, nothing else (numbers are candidate numbers, 0 for none):
ID|EN=number|TH=number"""


def call(model, system, content, max_out=8000):
    pin, pout = D.PRICES[model]
    if D.spent() + (len(content) + len(system)) / 1.4 * pin / 1e6 + max_out * pout / 1e6 > D.CAP:
        raise D.Capped()
    j = D.http("https://api.anthropic.com/v1/messages",
               {"model": model, "max_tokens": max_out, "system": system,
                "messages": [{"role": "user", "content": content}]},
               {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    u = j.get("usage", {})
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    D.append("usage.jsonl", {"model": model, "in": tin, "out": u.get("output_tokens", 0),
                             "cost": (tin * pin + u.get("output_tokens", 0) * pout) / 1e6})
    text = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    D.append("replies.jsonl", {"model": model, "stop": j.get("stop_reason"), "text": text})
    return text


# ---------- context ----------
def context():
    d = {}
    for n in ("concepts", "claims", "relationships", "memberships", "categories"):
        j = json.loads((NIGHT / (n + ".json")).read_text(encoding="utf-8-sig"))
        d[n] = j if isinstance(j, list) else j[n]
    cons = {c["id"]: c for c in d["concepts"]}
    links = collections.defaultdict(list)
    for r in d["relationships"]:
        a, b = cons.get(r["from"]), cons.get(r["to"])
        if a and b:
            links[a["id"]].append("%s %s" % (r["type"], b["label"].get("en")))
            links[b["id"]].append("%s %s this" % (a["label"].get("en"), r["type"]))
    claims = collections.defaultdict(list)
    for x in d["claims"]:
        if x.get("status") in ("verified", "corrected"):
            claims[x.get("subject")].append(x["statement"][:200])
    chains = D.ancestry(d)
    out = {}
    for i, c in cons.items():
        out[i] = "Concept %s: %s / %s (type: %s)\nPath: %s\nCore definition: %s\nLinks: %s\nClaims: %s" % (
            i, c["label"].get("en"), c["label"].get("th") or "-", c.get("type"), " > ".join(chains[i]),
            c.get("summary") or "-", "; ".join(links[i][:8]) or "-", " / ".join(claims[i][:3]) or "-")
    return d, out


def nightly_packs():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (NIGHT / "packs").glob("*.json")}


def night_results():
    return [json.loads(l) for l in (NIGHT / "results.jsonl").read_text(encoding="utf-8").splitlines()]


# ---------- source fit ----------
def block(i, ctx, p, r):
    used = {s for l in ("en", "th") for x in r["final"][l] for s in x["src"]}
    src = "\n".join("[%s] %s%s" % (k, (v.get("title", "textbook claim") + ": "), v["text"][:600])
                    for k, v in p["sources"].items() if k in used)
    return "%s\nSources:\n%s\nDraft EN: %s\nDraft TH: %s" % (
        ctx[i], src, " ".join(x["s"] for x in r["final"]["en"]), " ".join(x["s"] for x in r["final"]["th"]))


def parse_fit(text):
    fit, thai = {}, {}
    for l in text.splitlines():
        a = [x.strip(" *`") for x in l.split("|")]
        if len(a) < 2 or not re.match(r"G\d+$", a[0]):
            continue
        if a[1] in ("FIT", "MISMATCH"):
            fit[a[0]] = (a[1] == "FIT", a[2] if len(a) > 2 else "")
        elif a[1].startswith("TH_"):
            thai[a[0]] = (a[1] == "TH_OK", a[2] if len(a) > 2 else "", a[3] if len(a) > 3 else "")
    return fit, thai


def fit_check(items, ctx, name="fit.jsonl"):
    """items: (id, pack, result). Appends one fit.jsonl row per id; Sonnet decides every Haiku mismatch."""
    done = {x["id"] for x in D.lines(name)}
    todo = [t for t in items if t[0] not in done]
    for attempt in (1, 2):
        left = []
        for n in range(0, len(todo), 12):
            batch = todo[n:n + 12]
            fit, thai = parse_fit(call(D.HAIKU, FIT, "\n\n".join(block(i, ctx, p, r) for i, p, r in batch)))
            bad = [t for t in batch if t[0] in fit and not fit[t[0]][0]]
            second = {}
            if bad:
                second, _ = parse_fit(call(D.SONNET, FIT, "\n\n".join(block(i, ctx, p, r) for i, p, r in bad)))
            for t in batch:
                i = t[0]
                h, s = fit.get(i), second.get(i)
                if not h or (not h[0] and not s):
                    left.append(t)
                    continue
                final = s or h
                D.append(name, {"id": i, "fit": final[0], "reason": "" if final[0] else final[1],
                                       "haiku": h, "sonnet": s, "thai": thai.get(i)})
            D.log("fit %d/%d spent $%.3f" % (min(n + 12, len(todo)), len(todo), D.spent()))
        todo = left
        if not todo:
            break
    if todo:
        D.log("no fit verdict for", [t[0] for t in todo])


def check():
    d, ctx = context()
    packs = nightly_packs()
    fit_check([(r["id"], packs[r["id"]], r) for r in night_results() if r["verdict"] != "rejected"], ctx)


# ---------- new sources ----------
def api(lang, **q):
    q.update(action="query", format="json", formatversion=2)
    j = D.http("https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(q)), timeout=60)
    time.sleep(0.5)
    return j.get("query", {})


def search(lang, text, n=3):
    return [x["title"] for x in api(lang, list="search", srsearch=text, srlimit=n).get("search", [])]


def intros(lang, titles):
    out = []
    if titles:
        q = api(lang, titles="|".join(titles[:6]), prop="extracts|pageprops", exintro=1, explaintext=1,
                exlimit=20, redirects=1)
        for p in q.get("pages", []):
            text = (p.get("extract") or "").strip()
            if not p.get("missing") and "disambiguation" not in p.get("pageprops", {}) and len(text) >= 80:
                out.append((p["title"], text[:350]))
    return out


def full_source(lang, title, names):
    q = api(lang, titles=title, prop="extracts|revisions", explaintext=1, rvprop="ids", redirects=1)
    p = (q.get("pages") or [{}])[0]
    if p.get("missing") or not p.get("extract"):
        return None
    paras = [x.strip() for x in p["extract"].split("\n") if len(x.strip()) > 80 and not x.startswith("=")]
    if not paras:
        return None
    keys = [k.lower() for k in names if k]
    hits = [x for x in paras[1:] if any(k in x.lower() for k in keys)]
    text = paras[0][:1200]
    for x in hits[:3]:
        text += "\n" + x[:600]
    rev = p["revisions"][0]["revid"]
    return {"title": p["title"], "text": text[:2600], "revision": rev, "license": "CC BY-SA 4.0",
            "url": "https://%s.wikipedia.org/w/index.php?oldid=%s" % (lang, rev)}


def pool():
    """Concepts needing new sources: mismatched in pass 1, or skipped for lack of any source."""
    bad = {x["id"] for x in D.lines("fit.jsonl") if not x["fit"]}
    return {i: p for i, p in nightly_packs().items() if i in bad or not p["sources"]}


def find_sources(ctx):
    have = {x["id"] for x in D.lines("sources.jsonl")}
    todo = sorted(i for i in pool() if i not in have)
    packs = nightly_packs()
    rejected = {x["id"]: x["reason"] for x in D.lines("fit.jsonl") if not x["fit"]}
    cands = {x["id"]: x for x in D.lines("candidates.jsonl")}
    need = [i for i in todo if i not in cands]
    for n in range(0, len(need), 20):
        batch = need[n:n + 20]
        text = call(D.HAIKU, SUGGEST, "\n\n".join(
            ctx[i] + ("\nAlready rejected source: " + rejected[i] if i in rejected else "") for i in batch))
        ideas = {}
        for l in text.splitlines():
            a = [x.strip(" *`") for x in l.split("|")]
            if len(a) >= 2 and a[0] in batch:
                ideas[a[0]] = ([x.strip() for x in a[1].split(";") if x.strip()],
                               [x.strip() for x in (a[2] if len(a) > 2 else "").split(";") if x.strip()])
        for i in batch:
            try:
                p = packs[i]
                en, th = ideas.get(i, ([], []))
                wrong = {v.get("title") for k, v in p["sources"].items() if k in ("WEN", "WTH")} if i in rejected else set()
                et = [D.bare(p["en"])] + en[:2]
                for x in en + [p["en"]]:
                    et += search("en", x, 2)
                tt = [D.bare(p["th"])] + th if p["th"] else list(th)
                for x in ([D.bare(p["th"])] if p["th"] else []) + th[:1]:
                    tt += search("th", x, 2)
                row = {"id": i, "en": intros("en", [t for t in dict.fromkeys(et) if t and t not in wrong][:6]),
                       "th": intros("th", [t for t in dict.fromkeys(tt) if t and t not in wrong][:6])}
                cands[i] = row
                D.append("candidates.jsonl", row)
            except Exception:
                D.append("errors.jsonl", {"id": i, "error": traceback.format_exc()[-800:]})
        D.log("candidates %d/%d spent $%.3f" % (min(n + 20, len(need)), len(need), D.spent()))
    todo = [i for i in todo if i in cands]
    for n in range(0, len(todo), 6):
        batch = todo[n:n + 6]
        content = []
        for i in batch:
            rows = ["%s:" % ctx[i]]
            for lang, tag in (("en", "EN"), ("th", "TH")):
                rows += ["%s %d. %s: %s" % (tag, k + 1, t, x.replace("\n", " ")) for k, (t, x) in enumerate(cands[i][lang])]
            content.append("\n".join(rows))
        text = call(D.HAIKU, PICK, "\n\n".join(content))
        picks = {m.group(1): (int(m.group(2)), int(m.group(3)))
                 for m in re.finditer(r"(G\d+)\W*\|\s*EN=(\d+)\s*\|\s*TH=(\d+)", text)}
        for i in batch:
            try:
                p, sources = packs[i], {}
                # textbook claims survive; the rejected articles do not
                sources.update({k: v for k, v in p["sources"].items() if v.get("kind") == "core_claim"})
                for lang, key, k in zip(("en", "th"), ("WEN", "WTH"), picks.get(i, (0, 0))):
                    if 0 < k <= len(cands[i][lang]):
                        label = D.bare(p["en"] if lang == "en" else p["th"])
                        s = full_source(lang, cands[i][lang][k - 1][0], [label])
                        if s:
                            sources[key] = s
                D.append("sources.jsonl", {"id": i, "pack": dict(p, sources=sources),
                                           "new": any(k in sources for k in ("WEN", "WTH"))})
            except Exception:
                D.append("errors.jsonl", {"id": i, "error": traceback.format_exc()[-800:]})
        D.log("picked %d/%d spent $%.3f" % (min(n + 6, len(todo)), len(todo), D.spent()))


def fill():
    d, ctx = context()
    find_sources(ctx)
    packs = {x["id"]: x["pack"] for x in D.lines("sources.jsonl") if x["new"]}
    D.log("new sources for", len(packs), "of", len(pool()))
    D.run(MODEL, list(packs.values()))
    fit_check([(r["id"], packs[r["id"]], r) for r in D.lines("results.jsonl") if r["verdict"] != "rejected"],
              ctx, "fit2.jsonl")


# ---------- merge and publish ----------
TAGS = re.compile(r"\s*\[(?:WEN|WTH|C\d+)(?:\s*,\s*(?:WEN|WTH|C\d+))*\]")


def publish():
    d, ctx = context()
    packs = nightly_packs()
    new_packs = {x["id"]: x["pack"] for x in D.lines("sources.jsonl")}
    fit1 = {x["id"]: x for x in D.lines("fit.jsonl")}
    fit2 = {x["id"]: x for x in D.lines("fit2.jsonl")}
    res2 = {r["id"]: r for r in D.lines("results.jsonl")}
    old = json.loads((NIGHT / "proposals.json").read_text(encoding="utf-8"))
    state = D.audit(d)
    out = {x["concept_id"]: x for x in old["proposals"]}
    stats = collections.Counter()
    flags = []

    def thai_flag(i, v, p, r):
        t = v.get("thai")
        if t and not t[0]:
            flags.append((i, p["en"], p["th"], t[1], t[2], " ".join(x["s"] for x in r["final"]["th"])))
            return {"problem": t[1], "suggestion": t[2]}

    pass1 = {r["id"]: r for r in night_results()}
    for i, v in fit1.items():
        x = out[i]
        if v["fit"]:
            x["source_fit"] = "fit"
            stats["p1_fit"] += 1
            f = thai_flag(i, v, packs[i], pass1[i])
            if f:
                x["thai_flag"] = f
        else:
            stats["p1_mismatch"] += 1
            x.update(verdict="rejected", description={"en": [], "th": []}, sources={},
                     source_fit="mismatch: " + v["reason"])
    for i in pass1:
        if pass1[i]["verdict"] != "rejected" and i not in fit1:
            out[i]["source_fit"] = "unchecked"
            stats["p1_unchecked"] += 1
    for i, p in new_packs.items():
        r, v = res2.get(i), fit2.get(i)
        was = "redraft" if i in fit1 else "skipped"
        if not r or r["verdict"] == "rejected" or not v or not v["fit"]:
            stats[was + "_no_description"] += 1
            if was == "skipped" and r and v and not v["fit"]:
                stats["skipped_mismatch_after_draft"] += 1
            continue
        stats[was + "_ok"] += 1
        used = {s for l in ("en", "th") for y in r["final"][l] for s in y["src"]}
        x = {"concept_id": i, "verdict": r["verdict"], "model": r["model"], "pass": 2,
             "previous_summary_state": state.get(i), "description": r["final"],
             "sources": {k: {a: b for a, b in p["sources"][k].items() if a != "text"} for k in sorted(used)},
             "verification": r["checks"], "rule_faults": r["faults"], "source_fit": "fit"}
        f = thai_flag(i, v, p, r)
        if f:
            x["thai_flag"] = f
        out[i] = x
    for x in out.values():  # the local model sometimes writes its source ids into the sentence
        for l in ("en", "th"):
            for y in x["description"][l]:
                y["s"] = TAGS.sub("", y["s"]).strip()
    flags = [f[:5] + (TAGS.sub("", f[5]),) for f in flags]
    old["proposals"] = list(out.values())
    D.save("proposals.json", old)
    usable = sum(x["verdict"] != "rejected" for x in out.values())
    n_pool, n_skip = len(pool()), sum(1 for p in packs.values() if not p["sources"])
    cost = collections.Counter()
    for u in D.lines("usage.jsonl"):
        cost[u["model"]] += u["cost"]
    md = ["# Concept descriptions, second pass", "",
          "Proposals only. Core is unchanged. Source-fit and Thai checks are Claude model checks, not independent review.", "",
          "- Source-fit on pass-1 drafts: %d checked, %d fit, %d mismatch (rejected), %d without a verdict" % (
              len(fit1), stats["p1_fit"], stats["p1_mismatch"], stats["p1_unchecked"]),
          "- New sources searched for %d concepts (%d previously skipped, %d mismatched); a source was found for %d" % (
              n_pool, n_skip, stats["p1_mismatch"], sum(1 for x in D.lines("sources.jsonl") if x["new"])),
          "- New descriptions that passed: %d for skipped concepts, %d redrafts of mismatches" % (
              stats["skipped_ok"], stats["redraft_ok"]),
          "- Usable descriptions now: %d of %d concepts" % (usable, len(d["concepts"])),
          "- Thai wording flagged for review: %d (see THAI_REVIEW.md)" % len(flags),
          "- API cost: $%.3f of $%.2f cap (%s)" % (D.spent(), D.CAP, ", ".join("%s $%.3f" % kv for kv in cost.items())),
          "- Errors: %d; GPU max before a local call: %s C" % (len(D.lines("errors.jsonl")), max(D.lines("temps.jsonl") or [0])),
          "", "## Mismatches found", ""]
    md += ["- %s %s: %s" % (i, packs[i]["en"], v["reason"]) for i, v in sorted(fit1.items()) if not v["fit"]]
    (D.RUN / "REPORT_PASS2.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    th = ["# Thai wording to review", "", "Flags are model suggestions; nothing has been changed.", ""]
    for i, en, term, problem, sug, text in sorted(flags):
        th += ["## %s %s / %s" % (i, en, term), "", "- Problem: %s" % problem, "- Suggestion: %s" % (sug or "-"),
               "- Draft: %s" % text, ""]
    (D.RUN / "THAI_REVIEW.md").write_text("\n".join(th), encoding="utf-8")
    if "--no-push" in sys.argv:
        return
    files = {"08_Tools/descriptions/second_pass.py": Path(__file__),
             PROPOSALS + "proposals.json": D.RUN / "proposals.json",
             PROPOSALS + "REPORT_PASS2.md": D.RUN / "REPORT_PASS2.md",
             PROPOSALS + "THAI_REVIEW.md": D.RUN / "THAI_REVIEW.md"}
    for dest, src in files.items():
        body = {"branch": D.BRANCH, "message": "Second pass: %s\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>" % dest.rsplit("/", 1)[-1],
                "content": base64.b64encode(src.read_bytes()).decode()}
        try:
            body["sha"] = json.loads(D.gh("repos/%s/contents/%s?ref=%s" % (D.REPO, dest, D.BRANCH)))["sha"]
        except RuntimeError:
            pass
        D.gh("-X", "PUT", "repos/%s/contents/%s" % (D.REPO, dest), body=body)
        D.log("pushed", dest)


if __name__ == "__main__":
    D.RUN.mkdir(parents=True, exist_ok=True)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if mode == "pilot":
            d, ctx = context()
            packs = nightly_packs()
            res = [r for r in night_results() if r["verdict"] != "rejected"]
            key = [r for r in res if packs[r["id"]]["en"] in ("Open dump", "Datum")]
            fit_check([(r["id"], packs[r["id"]], r) for r in key + res[:22]], ctx)
        elif mode in ("check", "fill", "publish"):
            {"check": check, "fill": fill, "publish": publish}[mode]()
        elif mode == "all":
            check()
            fill()
            publish()
        else:
            raise SystemExit(__doc__)
        D.log("FINISHED", mode, "spent $%.3f" % D.spent())
    except Exception:
        D.log("FATAL", traceback.format_exc()[-1500:])
        raise
