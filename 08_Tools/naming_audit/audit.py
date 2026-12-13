"""Audit concept names and classification schemes. Proposals only: Core is never written.

  python audit.py --repo <snapshot or checkout> --out <dir> [--stage screen|check|schemes|report|all]

screen   Haiku reads every concept (Core + gapfill candidates) and flags naming/classification problems.
check    Sonnet re-judges each flag against Wikipedia intros fetched by this script.
schemes  Sonnet rebuilds each recognised classification from its Wikipedia article and maps it onto Core.
report   Deterministic validation; writes proposals.json and REPORT.md.

Needs ANTHROPIC_API_KEY. Every reply is saved under <out>/cache before parsing, so reruns never repay.
Spend is held under CAP_USD.
"""
import argparse
import collections
import hashlib
import json
import pathlib
import time
import urllib.parse
import urllib.request

SONNET, HAIKU = "claude-sonnet-5-5", "claude-haiku-5-5"
PRICES = {SONNET: (2.0, 10.0), HAIKU: (0.10, 0.50)}  # USD per million input, output tokens
CAP_USD = 5.0
UA = {"User-Agent": "geo-atlas-naming-audit/1.0"}

# scheme name -> English Wikipedia article that defines it. Haiku may name more; see extra_schemes().
SCHEMES = {
    "Köppen climate classification": "Köppen climate classification",
    "USDA soil taxonomy orders": "USDA soil taxonomy",
    "WMO cloud genera": "List of cloud types",
    "Atmospheric layers": "Atmosphere of Earth",
    "Air mass classification": "Air mass",
    "Rock classification": "Rock (geology)",
    "Plate boundary types": "Plate tectonics",
    "Fault types": "Fault (geology)",
    "Volcano types": "Volcano",
    "Weathering types": "Weathering",
    "Mass wasting types": "Mass wasting",
    "Soil horizons": "Soil horizon",
    "Drainage patterns": "Drainage system (geomorphology)",
    "Glacial landforms": "Glacial landform",
    "Coastal landforms": "Coastal geography",
    "Karst landforms": "Karst",
    "Aeolian landforms": "Aeolian landform",
    "Fluvial landforms": "River",
    "Biomes": "Biome",
    "Ocean zones": "Pelagic zone",
    "Seismic waves": "Seismic wave",
    "Tropical cyclone intensity scales": "Tropical cyclone scales",
    "Geologic time scale (eon, era, period)": "Geologic time scale",
    "Demographic transition stages": "Demographic transition",
    "Economic sectors": "Economic sector",
    "Map projection classes": "Map projection",
}


def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def dump(p, data):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def concepts(repo):
    core = repo / "03_Atlas_Core"
    cs = load(core / "data/concepts.json")
    name = {c["id"]: c["label"]["en"] for c in cs}
    cats = {c["id"]: c["label"] for c in load(core / "data/categories.json")}
    parents = collections.defaultdict(list)
    for n in load(core / "data/navigation.json"):
        parents[n["child"]].append(name.get(n["parent"], n["parent"]))
    for h in load(core / "data/headings.json"):
        for m in h["members"]:
            parents[m].insert(0, h["label"]["en"])
    for m in load(core / "data/memberships.json"):
        if m["role"] == "primary":
            parents[m["concept_id"]].append(cats.get(m["category_id"], m["category_id"]))
    out = [{"id": c["id"], "en": c["label"]["en"], "th": c["label"].get("th", ""), "type": c.get("type", ""),
            "under": list(dict.fromkeys(parents[c["id"]]))[:3],
            "about": (c.get("summary") or "")[:120], "status": "core"} for c in cs]
    cand = core / "proposals/gapfill-01/candidate.json"
    if cand.exists():
        for i, c in enumerate(load(cand).get("concepts", [])):
            lab = c.get("label") or c
            out.append({"id": c.get("id") or c.get("ref") or f"CAND-{i:03d}", "en": lab.get("en", ""),
                        "th": lab.get("th", ""), "type": c.get("type", ""), "under": [],
                        "about": (c.get("summary") or "")[:120], "status": "candidate_pr78"})
    return out


class Api:
    def __init__(self, out):
        import anthropic
        self.client = anthropic.Anthropic()
        self.cache = out / "cache"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.ledger = out / "usage.jsonl"

    def spent(self):
        if not self.ledger.exists():
            return 0.0
        return sum(json.loads(x)["usd"] for x in self.ledger.read_text().splitlines())

    def ask(self, model, system, user, label, max_tokens):
        key = hashlib.sha256((model + system + user).encode()).hexdigest()[:16]
        path = self.cache / f"{label}-{key}.txt"
        if not path.exists():
            pin, pout = PRICES[model]
            worst = (len(system + user) / 2 * pin + max_tokens * pout) / 1e6
            if self.spent() + worst > CAP_USD:
                raise SystemExit(f"cost cap: spent ${self.spent():.2f}, next call could reach ${worst:.2f}")
            with self.client.messages.stream(model=model, max_tokens=max_tokens, system=system,
                                             messages=[{"role": "user", "content": user}]) as s:
                reply = s.get_final_message()
            u = reply.usage
            usd = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
            with self.ledger.open("a") as f:
                f.write(json.dumps({"label": label, "model": model, "in": u.input_tokens,
                                    "out": u.output_tokens, "usd": usd, "stop": reply.stop_reason}) + "\n")
            path.write_text("".join(b.text for b in reply.content if b.type == "text"), encoding="utf-8")
            print(f"{label}: ${usd:.3f} total ${self.spent():.2f} {reply.stop_reason}", flush=True)
        text = path.read_text(encoding="utf-8")
        try:
            return json.loads(text[text.index("{"):text.rindex("}") + 1])
        except ValueError:
            print(f"{label}: unreadable reply kept at {path}", flush=True)
            return None


def wiki(out, params):
    path = out / "cache" / ("wiki-" + hashlib.sha256(json.dumps(params).encode()).hexdigest()[:16] + ".json")
    if path.exists():
        return load(path)
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                data = json.load(r)
            break
        except OSError as e:  # includes HTTP 429; wait as long as the server asks
            if attempt == 7:
                raise
            after = getattr(e, "headers", None) and e.headers.get("Retry-After")
            time.sleep(int(after) + 1 if after and after.isdigit() else 15 * (attempt + 1))
    dump(path, data)
    time.sleep(2)
    return data


def intros(out, term):
    d = wiki(out, {"action": "query", "generator": "search", "gsrsearch": term, "gsrlimit": 2,
                   "prop": "extracts", "exintro": 1, "explaintext": 1, "exlimit": 2})
    return {p["title"]: p.get("extract", "")[:900] for p in d.get("query", {}).get("pages", {}).values()}


SCREEN = """You audit concept names in a geography atlas used to prepare for the International Geography Olympiad.
The atlas must use standard academic terms and recognised classification schemes, not textbook paraphrases.
For each concept decide whether anything is wrong. Report only concepts with a problem:
 name   the English label is not the standard scientific term, or is vague, paraphrased or ungrammatical
 code   the standard scheme has a code or formal name that is missing (e.g. Koppen Af, BWh)
 place  the parent heading is scientifically wrong, or it belongs in a recognised scheme under another parent
 thai   the Thai term is not the usual Thai academic term
 dup    it means the same as another concept in this list (give the other id)
 junk   it is not a geographical concept (a sentence fragment, a list, an example)
Reply with JSON only:
{"flags":[{"id":"","issues":["name"],"standard_en":"best standard term","scheme":"classification scheme or empty","dup_of":"","why":"under 15 words"}]}"""

CHECK = """You re-judge flagged concept names in a geography atlas. Be strict: keep a change only when standard
academic usage clearly supports it. A correct, ordinary term needs no change just because a longer one exists.
Classification follows academic knowledge, not any textbook. The Wikipedia intros given with each item are
your evidence; cite the one you used by its exact title, or "" if none of them supports the change.
Reply with JSON only:
{"decisions":[{"id":"","verdict":"change|keep|unsure","new_en":"label after change, code in brackets if standard, e.g. Tropical rainforest climate (Af)","new_th":"Thai academic term, or empty","aliases":["synonyms worth keeping"],"new_parent":"parent it belongs under, or empty","dup_of":"","source":"","reason":"under 20 words"}]}"""

SCHEME = """You are given a Wikipedia article (wikitext) defining one classification scheme, and the list of
concepts already in a geography atlas. Rebuild the scheme as a hierarchy, using only what the article
supports, at the depth an advanced secondary student should know (for Koppen: the five groups and every
standard subtype with its letter code). Do not invent members. For each member give the id of the atlas
concept that already means exactly this, else "". Include the groups themselves as members.
Reply with JSON only:
{"applicable":true,"root_id":"atlas id of the scheme itself or empty","members":[{"code":"","en":"standard name","th":"Thai academic term or empty","parent":"name of parent member, empty for top level","id":""}],"note":"under 30 words"}
If the article does not define a classification, reply {"applicable":false,"members":[]}."""


def screen(api, out, cs):
    listing = "\n".join(f'{c["id"]} {c["en"]}' for c in cs)
    flags = []
    for i in range(0, len(cs), 40):
        rows = "\n".join(json.dumps({k: c[k] for k in ("id", "en", "th", "type", "under", "about")},
                                    ensure_ascii=False) for c in cs[i:i + 40])
        r = api.ask(HAIKU, SCREEN + "\n\nAll concepts, for duplicate checks:\n" + listing, rows,
                    f"screen-{i // 40:02d}", 12000)
        flags += (r or {}).get("flags", [])
    ids = {c["id"] for c in cs}
    dump(out / "flags.json", [f for f in flags if f.get("id") in ids])


def check(api, out, cs):
    by = {c["id"]: c for c in cs}
    flags = load(out / "flags.json")
    done = []
    for i in range(0, len(flags), 12):
        items = []
        for f in flags[i:i + 12]:
            c = by[f["id"]]
            items.append({"concept": c, "flag": f, "wikipedia": intros(out, f.get("standard_en") or c["en"]),
                          "duplicate_of": by.get(f.get("dup_of"), "")})
        r = api.ask(SONNET, CHECK, json.dumps(items, ensure_ascii=False), f"check-{i // 12:02d}", 16000)
        for d in (r or {}).get("decisions", []):
            if d.get("id") in by:
                d["offered_sources"] = next((list(x["wikipedia"]) for x in items if x["concept"]["id"] == d["id"]), [])
                done.append(d)
    dump(out / "decisions.json", done)


def schemes(api, out, cs):
    names = "\n".join(f'{c["id"]} {c["en"]}' for c in cs)
    result = {}
    for i, (scheme, title) in enumerate(SCHEMES.items()):
        d = wiki(out, {"action": "parse", "page": title, "prop": "wikitext", "redirects": 1})
        text = d.get("parse", {}).get("wikitext", {}).get("*", "")[:45000]
        if not text:
            result[scheme] = {"error": "article not found: " + title}
            continue
        r = api.ask(SONNET, SCHEME, f"Atlas concepts:\n{names}\n\nScheme: {scheme}\nArticle: {title}\n{text}",
                    f"scheme-{i:02d}", 16000)
        result[scheme] = {"article": title, **(r or {"error": "unreadable"})}
        dump(out / "schemes.json", result)


def report(out, cs):
    by = {c["id"]: c for c in cs}
    labels = {c["en"].casefold(): c["id"] for c in cs}
    renames, moves, dups, unsure = [], [], [], []
    for d in {x["id"]: x for x in load(out / "decisions.json")}.values():
        c = by[d["id"]]
        if d.get("verdict") == "unsure":
            unsure.append({**d, "en": c["en"]})
        if d.get("verdict") != "change":
            continue
        base = {"id": d["id"], "en": c["en"], "status": c["status"], "reason": d.get("reason", ""),
                "source": d["source"] if d.get("source") in d["offered_sources"] else ""}
        other = d.get("dup_of") or labels.get(d.get("new_en", "").casefold(), "")
        if other in by and other != d["id"]:
            dups.append({**base, "duplicate_of": other, "other_en": by[other]["en"]})
            continue
        if d.get("new_en") and d["new_en"] != c["en"]:
            renames.append({**base, "new_en": d["new_en"], "new_th": d.get("new_th", ""),
                            "keep_as_aliases": list(dict.fromkeys([c["en"], *d.get("aliases", [])]))})
        if d.get("new_parent") and d["new_parent"] not in c["under"]:
            moves.append({**base, "from": c["under"], "to": d["new_parent"]})
    schemes_ = load(out / "schemes.json")
    for s in schemes_.values():
        for m in s.get("members", []):
            if m.get("id") not in by:
                m["id"] = labels.get(m.get("en", "").casefold(), "")
    proposals = {"status": "proposals only; owner approval needed before any Core change",
                 "concepts_audited": dict(collections.Counter(c["status"] for c in cs)),
                 "renames": renames, "moves": moves, "duplicates": dups, "unsure": unsure, "schemes": schemes_}
    dump(out / "proposals.json", proposals)

    spent = sum(json.loads(x)["usd"] for x in (out / "usage.jsonl").read_text().splitlines())
    L = ["# Naming and classification audit 01", "",
         "Proposals only. Nothing in Core changed. Every item is model-judged and unverified; "
         "Thai terms need review.", "",
         f"- Audited: {proposals['concepts_audited']}",
         f"- Flagged by Haiku: {len({f['id'] for f in load(out / 'flags.json')})} (re-judged: {len({d['id'] for d in load(out / 'decisions.json')})})",
         f"- Renames: {len(renames)} ({sum(bool(r['source']) for r in renames)} with a Wikipedia source)",
         f"- Moves: {len(moves)}", f"- Duplicates: {len(dups)}", f"- Unsure: {len(unsure)}",
         f"- API spend: ${spent:.2f}", "", "## Classification schemes", "",
         "| Scheme | Members | In Atlas | Missing |", "|---|---:|---:|---:|"]
    rows = []
    for name, s in schemes_.items():
        m = s.get("members", [])
        have = sum(bool(x.get("id")) for x in m)
        rows.append((len(m) - have, name, len(m), have))
    L += [f"| {n} | {t} | {h} | {miss} |" for miss, n, t, h in sorted(rows, reverse=True)]
    failed = [f"{n}: {s['error']}" for n, s in schemes_.items() if s.get("error")]
    if failed:
        L += ["", "Not audited: " + "; ".join(failed)]
    where = collections.Counter((by[r["id"]]["under"] or ["(no parent)"])[0] for r in renames + moves + dups)
    L += ["", "## Headings with most problems", ""] + [f"- {k}: {v}" for k, v in where.most_common(12)]
    L += ["", "## Renames", "", "| ID | Now | Proposed | Source |", "|---|---|---|---|"]
    L += [f"| {r['id']} | {r['en']} | {r['new_en']} | {r['source']} |" for r in renames]
    L += ["", "## Moves", ""] + [f"- {m['id']} {m['en']}: {m['from']} → {m['to']}" for m in moves]
    L += ["", "## Duplicates", ""] + [f"- {d['id']} {d['en']} = {d['duplicate_of']} {d['other_en']}" for d in dups]
    (out / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:50]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stage", default="all")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cs = concepts(pathlib.Path(a.repo))
    print(f"{len(cs)} concepts", flush=True)
    api = None if a.stage == "report" else Api(out)
    for name, step in (("screen", screen), ("check", check), ("schemes", schemes)):
        if a.stage in (name, "all"):
            step(api, out, cs)
    if a.stage in ("report", "all"):
        report(out, cs)
