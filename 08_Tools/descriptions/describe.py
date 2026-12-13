"""Grounded bilingual concept descriptions: local draft, rule checks, cheap API support check.

  py -3 describe.py smoke     # 2 concepts, no publishing
  py -3 describe.py night     # audit, packs, model choice, 40-concept pilot, gate, full run, PR

Writes proposals only; never touches Core data and allocates no IDs. Resumable: finished concepts are kept in
<run>/results.jsonl. API spend is capped at CAP dollars across restarts (<run>/usage.jsonl).
"""
import base64
import collections
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "08_Tools" / "descriptions" / "runs" / (sys.argv[2] if len(sys.argv) > 2 else "night1")
REPO = "vixinityvixinity/geo-atlas"
BRANCH = "claude/concept-descriptions-night1"
MODELS = ["qwen3.5:9b", "gemma4:12b"]
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M in, out (08_Tools/local_model/api_review.py)
CAP = 3.0
PILOT, BAKEOFF, GATE, BATCH = 40, 12, 0.80, 5
TEMP_PAUSE = 74
AGENT = "TGeoAtlas-descriptions/1.0"


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    with open(RUN / "progress.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout:
        try:
            print(line, flush=True)
        except OSError:
            pass


def save(name, obj):
    tmp = RUN / (name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, RUN / name)


def lines(name):
    p = RUN / name
    out = []
    if p.exists():
        for l in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def append(name, obj):
    with open(RUN / name, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def http(url, body=None, headers=None, timeout=600, tries=5):
    data = json.dumps(body).encode() if body is not None else None
    h = {"User-Agent": AGENT, "Content-Type": "application/json", **(headers or {})}
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 529) or i == tries - 1:
                raise RuntimeError("HTTP %s %s: %s" % (e.code, url.split("?")[0], e.read()[:300]))
            time.sleep(int(e.headers.get("retry-after") or 0) or 5 * (i + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def gh(*args, body=None):
    cmd = ["gh", "api", *args]
    if body is not None:
        cmd += ["--input", "-"]
    r = subprocess.run(cmd, input=json.dumps(body).encode() if body is not None else None, capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise RuntimeError("gh %s: %s" % (args, r.stderr.decode(errors="replace")[:300]))
    return r.stdout.decode("utf-8-sig")


# ---------- data ----------
def core():
    if not (RUN / "main.json").exists():
        sha = json.loads(gh("repos/%s/commits/main" % REPO))["sha"]
        for n in ("concepts", "claims", "relationships", "memberships", "categories"):
            raw = gh("-H", "Accept: application/vnd.github.raw",
                     "repos/%s/contents/03_Atlas_Core/data/%s.json?ref=%s" % (REPO, n, sha))
            (RUN / (n + ".json")).write_text(raw, encoding="utf-8")
        save("main.json", {"sha": sha})
    d = {}
    for n in ("concepts", "claims", "relationships", "memberships", "categories"):
        j = json.loads((RUN / (n + ".json")).read_text(encoding="utf-8-sig"))
        d[n] = j if isinstance(j, list) else j[n]
    return d


def ancestry(d):
    cats = {c["id"]: c for c in d["categories"]}
    prim = {}
    for m in d["memberships"]:
        if m["concept_id"] not in prim or m.get("role") == "primary":
            prim[m["concept_id"]] = m["category_id"]
    out = {}
    for c in d["concepts"]:
        chain, k = [], prim.get(c["id"])
        while k in cats and len(chain) < 8:
            chain.insert(0, cats[k]["label"])
            k = (cats[k].get("parents") or [None])[0]
        out[c["id"]] = chain
    return out


def audit(d):
    seen = collections.Counter((c.get("summary") or "").strip().lower() for c in d["concepts"])
    state = {}
    for c in d["concepts"]:
        s = (c.get("summary") or "").strip()
        if not s:
            state[c["id"]] = "missing"
        elif len(s.split()) < 15 or seen[s.lower()] > 1:
            state[c["id"]] = "placeholder"
        else:
            state[c["id"]] = "ok"
    return state


def wiki(lang, titles):
    """Intro of the exact article (redirects followed); disambiguation pages are refused."""
    for t in titles:
        q = {"action": "query", "format": "json", "formatversion": 2, "redirects": 1, "titles": t,
             "prop": "extracts|revisions|langlinks|pageprops", "exintro": 1, "explaintext": 1, "rvprop": "ids",
             "lllang": "th" if lang == "en" else "en"}
        j = http("https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(q)), timeout=60)
        time.sleep(0.3)
        p = (j.get("query", {}).get("pages") or [{}])[0]
        if p.get("missing") or p.get("invalid") or "disambiguation" in p.get("pageprops", {}):
            continue
        text = (p.get("extract") or "").strip()
        if len(text) < 80:
            continue
        rev = p["revisions"][0]["revid"]
        link = (p.get("langlinks") or [{}])[0].get("title")
        return {"title": p["title"], "text": text[:1500], "revision": rev, "license": "CC BY-SA 4.0",
                "url": "https://%s.wikipedia.org/w/index.php?oldid=%s" % (lang, rev)}, link
    return None, None


def bare(s):
    return re.sub(r"\s*\([^)]*\)", "", s or "").strip()


def pack(c, claims, chain):
    path = RUN / "packs" / (c["id"] + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    en, th = c["label"].get("en") or "", c["label"].get("th") or ""
    sources = {}
    mine = [x for x in claims if x.get("status") in ("verified", "corrected")
            and x.get("graph_policy") != "exclude_until_review"]
    own = [x for x in mine if x.get("subject") == c["id"]]
    rel = [x for x in mine if x.get("related") == c["id"] and x.get("subject") != c["id"]]
    for x in (own + rel)[:8]:
        sources[x["id"]] = {"text": x["statement"][:400], "kind": "core_claim"}
    w_en, th_title = wiki("en", [t for t in dict.fromkeys([en, bare(en)]) if t])
    w_th, en_title = wiki("th", [t for t in dict.fromkeys([th_title, th, bare(th)]) if t])
    if not w_en and en_title:
        w_en, _ = wiki("en", [en_title])
    if w_en:
        sources["WEN"] = w_en
    if w_th:
        sources["WTH"] = w_th
    p = {"id": c["id"], "en": en, "th": th, "type": c.get("type"), "path": chain, "sources": sources}
    path.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    return p


# ---------- local draft ----------
def cool():
    while True:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"],
                           capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        t = int(r.stdout.split()[0]) if r.returncode == 0 else 0
        append("temps.jsonl", t)
        if t < TEMP_PAUSE:
            return
        time.sleep(20)


SENT = {"type": "array", "minItems": 2, "maxItems": 4, "items": {
    "type": "object", "required": ["s", "src"],
    "properties": {"s": {"type": "string"}, "src": {"type": "array", "items": {"type": "string"}, "minItems": 1}}}}
SCHEMA = {"type": "object", "required": ["en", "th"], "properties": {"en": SENT, "th": SENT}}
SYSTEM = """You write short encyclopedia descriptions for a geography atlas used by Thai Geography Olympiad students.
Use ONLY facts stated in the given sources. Never add knowledge of your own.
Write "en": 2 to 4 English sentences, and "th": 2 to 4 natural academic Thai sentences.
First sentence defines the concept; the others explain how it works, its causes, effects or relations.
Each sentence has "src": the ids of the sources that state it.
The Thai text must use the given Thai name of the concept.
No numbers, dates or proper names unless copied exactly from a cited source. No bare statement that a textbook or figure mentions something."""


def prompt(p):
    src = "\n".join("[%s] %s" % (k, v["text"]) for k, v in p["sources"].items())
    return "Concept: %s\nThai name: %s\nType: %s\nField: %s\n\nSources:\n%s" % (
        p["en"], p["th"], p["type"], " > ".join(p["path"]), src)


def generate(model, p, feedback=""):
    cool()
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(p) + feedback}]
    body = {"model": model, "messages": msgs, "stream": False, "format": SCHEMA, "think": False,
            "options": {"temperature": 0.2, "num_ctx": 8192, "num_predict": 1800}, "keep_alive": "10m"}
    j = http("http://127.0.0.1:11434/api/chat", body, timeout=900)
    try:
        out = json.loads(j["message"]["content"])
        return {l: [{"s": str(x["s"]).strip(), "src": [str(i).strip("[] ") for i in x["src"]]} for x in out[l]]
                for l in ("en", "th")}
    except (ValueError, KeyError, TypeError):
        return {"en": [], "th": []}


THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
BAD = re.compile(r"textbook|this concept|is a concept|figure \d|sources? (do|does|state)|not (provided|specified)|หนังสือเรียน|ตำรา", re.I)


def numbers(s):
    return set(re.findall(r"\d+(?:\.\d+)?", s.translate(THAI_DIGITS).replace(",", "")))


def sentence_faults(x, lang, p):
    s, f = x["s"], []
    if not x["src"] or any(i not in p["sources"] for i in x["src"]):
        f.append("bad source id")
    cited = " ".join(p["sources"][i]["text"] for i in x["src"] if i in p["sources"])
    if numbers(s) - numbers(cited):
        f.append("number not in cited source")
    known = (cited + " " + p["en"] + " " + " ".join(p["path"])).lower()
    names = [w for w in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}", s) if w.lower().rstrip("s") not in known]
    if names:
        f.append("name not in cited source: " + names[0])
    if BAD.search(s):
        f.append("placeholder phrase")
    if not 20 <= len(s) <= 450:
        f.append("length")
    if lang == "th" and len(re.findall(r"[ก-๙]", s)) < 15:
        f.append("not Thai")
    if lang == "en" and re.search(r"[ก-๙]{8}", s) or re.search(r"[一-鿿]", s):
        f.append("wrong script")
    return f


def checked(draft, p):
    kept, faults = {}, []
    for lang in ("en", "th"):
        kept[lang] = []
        for x in draft[lang][:4]:
            f = sentence_faults(x, lang, p)
            if f:
                faults.append("%s: %s" % (lang, ", ".join(f)))
            else:
                kept[lang].append(x)
    if bare(p["th"]) and not any(bare(p["th"]) in x["s"] for x in kept["th"]):
        faults.append("th: Thai name %s not used" % p["th"])
        kept["th"] = []
    ok = len(kept["en"]) >= 2 and len(kept["th"]) >= 2
    return kept, faults, ok


def draft(model, p):
    t = time.time()
    first = generate(model, p)
    kept, faults, ok = checked(first, p)
    retried = False
    if faults or not ok:
        retried = True
        fb = "\n\nYour previous answer failed these checks, avoid them: " + "; ".join(faults[:6] or ["too few sentences"])
        k2, f2, ok2 = checked(generate(model, p, fb), p)
        if (ok2, -len(f2)) >= (ok, -len(faults)):
            kept, faults, ok = k2, f2, ok2
    return {"id": p["id"], "model": model, "kept": kept, "faults": faults, "ok": ok, "retried": retried,
            "seconds": round(time.time() - t, 1)}


# ---------- API check ----------
def spent():
    return sum(u["cost"] for u in lines("usage.jsonl"))


class Capped(Exception):
    pass


CHECK = """You verify geography description sentences against their cited source text. Sources may be English or Thai.
A sentence passes only if every statement in it is stated by, or directly follows from, its cited sources, its wording is
not garbled, and it is not scientifically wrong. A sentence about a different sense of the term (the source article is
about something else than this concept in this geography field) fails.
Output exactly one line per sentence, nothing else:
key|OK
key|NO|reason in at most 12 words"""


def ask(model, content):
    pin, pout = PRICES[model]
    max_out = 8000
    worst = (len(content) + len(CHECK)) / 1.4 * pin / 1e6 + max_out * pout / 1e6
    if spent() + worst > CAP:
        raise Capped()
    j = http("https://api.anthropic.com/v1/messages",
             {"model": model, "max_tokens": max_out, "system": CHECK, "messages": [{"role": "user", "content": content}]},
             {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    u = j.get("usage", {})
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    append("usage.jsonl", {"model": model, "in": tin, "out": u.get("output_tokens", 0),
                           "cost": (tin * pin + u.get("output_tokens", 0) * pout) / 1e6})
    text = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    append("replies.jsonl", {"model": model, "stop": j.get("stop_reason"), "text": text})
    out = {}
    for l in text.splitlines():
        m = re.search(r"(G\d+\.(?:en|th)\d)\W*\|\s*\**(OK|NO)\b\**\s*\|?(.*)", l)
        if m:
            out[m.group(1)] = (m.group(2) == "OK", m.group(3).strip())
    return out


def payload(items, only=None):
    out = []
    for p, r in items:
        rows = [(("%s.%s%d" % (p["id"], lang, i)), x) for lang in ("en", "th") for i, x in enumerate(r["kept"][lang])
                if only is None or "%s.%s%d" % (p["id"], lang, i) in only]
        if not rows:
            continue
        used = {s for _, x in rows for s in x["src"]}
        out.append("## Concept: %s / %s (%s)\n%s\nSentences:\n%s" % (
            p["en"], p["th"], " > ".join(p["path"]),
            "\n".join("[%s] %s" % (k, p["sources"][k]["text"]) for k in p["sources"] if k in used),
            "\n".join("%s | cites %s | %s" % (k, ",".join(x["src"]), x["s"]) for k, x in rows)))
    return "\n\n".join(out)


def verify(items):
    first = ask(HAIKU, payload(items))
    disputed = {k for k, v in first.items() if not v[0]}
    second = ask(SONNET, payload(items, disputed)) if disputed else {}
    for p, r in items:
        record = dict(r, checks={}, final={"en": [], "th": []})
        dropped = False
        for lang in ("en", "th"):
            for i, x in enumerate(r["kept"][lang]):
                key = "%s.%s%d" % (p["id"], lang, i)
                h, s = first.get(key), second.get(key)
                passed = bool(h and h[0]) or bool(s and s[0])
                record["checks"][key] = {"haiku": h, "sonnet": s, "passed": passed}
                if passed:
                    record["final"][lang].append(x)
                else:
                    dropped = True
        good = len(record["final"]["en"]) >= 2 and len(record["final"]["th"]) >= 2 \
            and any(bare(p["th"]) in x["s"] for x in record["final"]["th"])
        record["verdict"] = "rejected" if not good else "fixed" if (dropped or r["retried"] or r["faults"]) else "accepted"
        append("results.jsonl", record)


def run(model, packs, drafted=None):
    done = {r["id"] for r in lines("results.jsonl")}
    todo = [p for p in packs if p["id"] not in done]
    for n in range(0, len(todo), BATCH):
        good = []
        for p in todo[n:n + BATCH]:
            try:
                r = (drafted or {}).get(p["id"]) or draft(model, p)
                if r["ok"]:
                    good.append((p, r))
                else:
                    append("results.jsonl", dict(r, verdict="rejected", final={"en": [], "th": []}, checks={}))
            except Exception:
                append("errors.jsonl", {"id": p["id"], "error": traceback.format_exc()[-800:]})
                log("error", p["id"])
        if good:
            try:
                verify(good)
            except Capped:
                log("API cap reached, stopping")
                return False
            except Exception:
                append("errors.jsonl", {"id": [p["id"] for p, _ in good], "error": traceback.format_exc()[-800:]})
                log("check batch failed")
                if len(lines("errors.jsonl")) > 40:
                    return False
        log("done %d/%d, spent $%.3f" % (min(n + BATCH, len(todo)), len(todo), spent()))
    return True


# ---------- report and PR ----------
def report(d, state, stage, packs_by_id, model, started):
    res = lines("results.jsonl")
    n = collections.Counter(r["verdict"] for r in res)
    faults = collections.Counter(f.split(": ", 1)[-1].split(":")[0] for r in res for f in r.get("faults", []))
    api = collections.Counter(re.sub(r"\W+", " ", (c["sonnet"] or c["haiku"] or [0, "no verdict"])[1]).strip()[:60]
                              for r in res for c in r.get("checks", {}).values() if not c["passed"])
    temps = lines("temps.jsonl")
    secs = [r["seconds"] for r in res]
    good = [r for r in res if r["verdict"] != "rejected"]
    md = ["# Concept descriptions, night 1", "", stage, "",
          "Proposals only. Core is unchanged. Haiku/Sonnet checks are Claude checks, not independent scientific review.", "",
          "- Existing summaries (audit of %d concepts): %s" % (len(d["concepts"]), dict(collections.Counter(state.values()))),
          "- Processed: %d; accepted %d, fixed %d, rejected %d" % (len(res), n["accepted"], n["fixed"], n["rejected"]),
          "- No usable source (skipped): %d" % sum(1 for p in packs_by_id.values() if not p["sources"]),
          "- Local model: %s; mean %.0f s per concept; GPU max seen before a call %s C" % (
              model, sum(secs) / max(1, len(secs)), max(temps or [0])),
          "- API cost: $%.3f of $%.2f cap" % (spent(), CAP),
          "- Errors: %d; wall time %.1f h" % (len(lines("errors.jsonl")), (time.time() - started) / 3600),
          "- Rule failures seen: %s" % dict(faults.most_common(6)),
          "- Common check objections: %s" % [k for k, _ in api.most_common(5)], "", "## Sample", ""]
    for r in good[::max(1, len(good) // 5)][:5]:
        p = packs_by_id[r["id"]]
        md += ["**%s / %s** (%s, %s)" % (p["en"], p["th"], r["id"], r["verdict"]), "",
               " ".join(x["s"] for x in r["final"]["en"]), "", " ".join(x["s"] for x in r["final"]["th"]), ""]
    proposals = []
    for r in res:
        p = packs_by_id[r["id"]]
        used = {s for l in ("en", "th") for x in r["final"][l] for s in x["src"]}
        proposals.append({"concept_id": r["id"], "verdict": r["verdict"], "model": r["model"],
                          "previous_summary_state": state.get(r["id"]), "description": r["final"],
                          "sources": {k: {a: b for a, b in p["sources"][k].items() if a != "text"} for k in sorted(used)},
                          "verification": r["checks"], "rule_faults": r["faults"]})
    out = {"schema": "description-proposals/1", "base_commit": json.loads((RUN / "main.json").read_text())["sha"],
           "attribution": "Wikipedia text is CC BY-SA 4.0; each source carries its revision URL.", "proposals": proposals}
    save("proposals.json", out)
    (RUN / "REPORT.md").write_text("\n".join(md), encoding="utf-8")


def publish():
    sha = json.loads((RUN / "main.json").read_text())["sha"]
    try:
        gh("repos/%s/git/refs" % REPO, body={"ref": "refs/heads/" + BRANCH, "sha": sha})
    except RuntimeError as e:
        if "exists" not in str(e):
            raise
    files = {"08_Tools/descriptions/describe.py": Path(__file__),
             "03_Atlas_Core/proposals/descriptions-night1/proposals.json": RUN / "proposals.json",
             "03_Atlas_Core/proposals/descriptions-night1/REPORT.md": RUN / "REPORT.md"}
    for dest, src in files.items():
        body = {"branch": BRANCH, "message": "Add %s\n\nCo-Authored-By: Claude <noreply@anthropic.com>" % dest,
                "content": base64.b64encode(src.read_bytes()).decode()}
        try:
            body["sha"] = json.loads(gh("repos/%s/contents/%s?ref=%s" % (REPO, dest, BRANCH)))["sha"]
        except RuntimeError:
            pass
        gh("-X", "PUT", "repos/%s/contents/%s" % (REPO, dest), body=body)
    text = (
        '<!-- claude-projects-attribution: {"github_login":"vixinityvixinity"} -->\n'
        "_Requested by **vixinity** · [project thread](https://claude.ai/code/project/chan_011TN8DjgpmJYzqpnKvfMchr"
        "?thread=cmsg_011TN8DjgpmJYzqpnKvfMchrHKs37uodai8jvvgeZ1rB4U)_\n\n"
        "Proposals only: no Core writes, no IDs allocated. CHANGELOG/MANIFEST are left for the ingestion step.\n\n"
        + (RUN / "REPORT.md").read_text(encoding="utf-8")[:20000]
        + "\n\n\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)")
    try:
        pr = json.loads(gh("repos/%s/pulls" % REPO, body={"title": "Grounded concept description proposals (night 1)",
                                                           "head": BRANCH, "base": "main", "body": text}))
        log("PR", pr["html_url"])
        gh("repos/%s/issues/%d/assignees" % (REPO, pr["number"]), body={"assignees": ["vixinityvixinity"]})
    except RuntimeError as e:
        log("PR step:", e)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("smoke", "night"):
        raise SystemExit(__doc__)
    (RUN / "packs").mkdir(parents=True, exist_ok=True)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # keep the PC awake while running
    started = time.time()
    d = core()
    state, chains = audit(d), ancestry(d)
    log("audit", dict(collections.Counter(state.values())))
    order = sorted(d["concepts"], key=lambda c: hashlib.sha1(c["id"].encode()).hexdigest())
    by_root = collections.OrderedDict()
    for c in order:
        by_root.setdefault((chains[c["id"]] or ["none"])[0], []).append(c)
    mixed = [g[i] for i in range(max(map(len, by_root.values()))) for g in by_root.values() if i < len(g)]
    log("branches", {k: len(v) for k, v in by_root.items()})
    want = 2 if mode == "smoke" else PILOT  # sources for the rest are gathered after the gate
    packs = []
    for c in mixed:
        if len(packs) >= want if mode == "smoke" else sum(1 for p in packs if p["sources"]) >= want:
            break
        try:
            packs.append(pack(c, d["claims"], chains[c["id"]]))
        except Exception:
            append("errors.jsonl", {"id": c["id"], "error": traceback.format_exc()[-800:]})
        if len(packs) % 50 == 0:
            log("packs", len(packs))
    by_id = {p["id"]: p for p in packs}
    usable = [p for p in packs if p["sources"]]
    log("packs built", len(packs), "with sources", len(usable))
    if mode == "smoke":
        run(MODELS[0], usable)
        for r in lines("results.jsonl"):
            log(r["id"], r["verdict"], r["faults"][:3], r["seconds"], "s")
        log("spent", spent(), "errors", len(lines("errors.jsonl")))
        return
    pilot = usable[:PILOT]
    if (RUN / "model.json").exists():
        choice = json.loads((RUN / "model.json").read_text())
        model, drafted = choice["model"], {}
    else:
        trials = {m: {p["id"]: draft(m, p) for p in pilot[:BAKEOFF]} for m in MODELS}
        score = {m: (sum(r["ok"] for r in t.values()), -sum(len(r["faults"]) for r in t.values()),
                     -sum(r["seconds"] for r in t.values())) for m, t in trials.items()}
        model = max(MODELS, key=score.get)
        drafted = trials[model]
        save("model.json", {"model": model, "score(ok,-faults,-seconds)": score})
        save("bakeoff.json", trials)
        log("model", model, score)
    run(model, pilot, drafted)
    ids = {p["id"] for p in pilot}
    res = [r for r in lines("results.jsonl") if r["id"] in ids]
    rate = sum(r["verdict"] != "rejected" for r in res) / max(1, len(pilot))
    errors = sum(1 for e in lines("errors.jsonl")
                 if ids & set(e["id"] if isinstance(e["id"], list) else [e["id"]]))
    passed = rate >= GATE and not errors
    stage = "Pilot gate: %.0f%% of %d accepted or fixed (need 80%%), %d pipeline errors. %s" % (
        rate * 100, len(pilot), errors, "PASSED." if passed else "STOPPED after the pilot.")
    log(stage)
    finished = True
    if passed:
        for i, c in enumerate(mixed):
            if c["id"] not in by_id:
                try:
                    by_id[c["id"]] = pack(c, d["claims"], chains[c["id"]])
                except Exception:
                    append("errors.jsonl", {"id": c["id"], "error": traceback.format_exc()[-800:]})
            if i % 50 == 0:
                log("sources", i, "of", len(mixed))
        finished = run(model, [p for p in by_id.values() if p["sources"]])
        stage += " Full run " + ("complete." if finished else "stopped early (cap or repeated errors); see log.")
    report(d, state, stage, by_id, model, started)
    publish()
    log("FINISHED")


if __name__ == "__main__":
    try:
        RUN.mkdir(parents=True, exist_ok=True)
        main()
    except Exception:
        log("FATAL", traceback.format_exc()[-1500:])
        raise
