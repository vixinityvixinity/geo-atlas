"""Candidate semantic links for thin concepts: deterministic candidates, model verdicts, provisional apply.

  python links.py candidates [--max-per 4]   # no model, no network: text-mention + shared-heading candidates -> proposals/enrich-links/candidates.json
  python links.py estimate                   # no model: batches and expected cost
  python links.py run [--cap 8]              # paid: Sonnet verdicts, one reply per batch; resumable; stops at the cap (TGEO_CAP also read)
  python links.py apply [--check]            # no model: accepted verdicts -> Core relationships (provisional, single-model)

Targets concepts with at most one link. A pair is proposed only when one concept's label or alias is mentioned in the
other's description or findings (evidence of a real relation), or both sit under one heading with a mention nearby;
bare heading siblings are never proposed on their own, because taxonomy is not a semantic link.
Stdlib only. Spend is written to usage.jsonl (field cost).
"""
import json, os, re, sys, time, urllib.request, urllib.error, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core/data"
OUT = ROOT / "03_Atlas_Core/proposals/enrich-links"
MODEL, PRICE = "claude-sonnet-5-5", (2.0, 10.0)
BATCH, MAX_OUT = 30, 4000
MARK = "enrich-links-v1"
STRENGTH = {"H": 0.65, "M": 0.5, "L": 0.35}
SYMMETRIC = {"contrasts_with", "associated_with", "overlaps"}
TYPES = ["includes", "is_type_of", "part_of", "drives", "contributes_to", "modulates", "composes", "measures", "maps",
         "exemplifies", "occurs_in", "depends_on", "observed_using", "studied_by", "contrasts_with", "associated_with", "overlaps"]


def _opt(n, d):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


CAP = float(_opt("--cap", os.environ.get("TGEO_CAP", 8.0)))
MAXPER = int(_opt("--max-per", 4))


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def desc_text(c, finds):
    d = c.get("description")
    t = (d.get("en") if isinstance(d, dict) else d) or ""
    if not t:
        t = " ".join(finds[i]["statement"] for i in c.get("description_findings", []) if i in finds) or c.get("summary") or ""
    return t


def load():
    concepts = read(DATA / "concepts.json")
    finds = {f["id"]: f for f in read(DATA / "scientific_findings.json")}
    rels = read(DATA / "relationships.json")
    heads = read(DATA / "headings.json")
    return concepts, finds, rels, heads


def names(c):
    out = {c["label"]["en"].lower()}
    out |= {a.lower() for a in c.get("aliases", []) if isinstance(a, str)}
    out = {re.sub(r"\s*\([^)]*\)", "", n).strip() for n in out}
    return {n for n in out if len(n) >= 5}


def candidates():
    concepts, finds, rels, heads = load()
    by = {c["id"]: c for c in concepts}
    deg = collections.Counter()
    pairs = set()
    for r in rels:
        deg[r["from"]] += 1; deg[r["to"]] += 1
        pairs.add(frozenset((r["from"], r["to"])))
    text = {}
    for c in concepts:
        t = desc_text(c, finds) + " " + " ".join(finds[i]["statement"] for i in c.get("findings", []) if i in finds)
        text[c["id"]] = t.lower()
    nm = {c["id"]: names(c) for c in concepts}
    # index: name -> concept ids (skip ambiguous names)
    idx = collections.defaultdict(set)
    for cid, ns in nm.items():
        for n in ns:
            idx[n].add(cid)
    idx = {n: next(iter(v)) for n, v in idx.items() if len(v) == 1}
    rx = re.compile(r"(?<![a-z])(" + "|".join(re.escape(n) for n in sorted(idx, key=len, reverse=True)) + r")(?![a-z])")
    mention = collections.Counter()  # (a,b) a's text mentions b
    for cid, t in text.items():
        for m in set(rx.findall(t)):
            o = idx[m]
            if o != cid:
                mention[(cid, o)] += 1
    parent = {}
    for h in heads:
        for m in h.get("members", []):
            parent.setdefault(m, h["id"])
    score = collections.defaultdict(float)
    for (a, b), n in mention.items():
        k = frozenset((a, b))
        if k in pairs:
            continue
        score[k] += 1.0
        if (b, a) in mention:
            score[k] += 1.5
        if parent.get(a) and parent.get(a) == parent.get(b):
            score[k] += 0.5
    thin = {c["id"] for c in concepts if deg[c["id"]] <= 1}
    per = collections.defaultdict(list)
    for k, s in score.items():
        for x in k:
            if x in thin:
                per[x].append((s, k))
    chosen = {}
    for x, lst in per.items():
        for s, k in sorted(lst, key=lambda t: (-t[0], sorted(t[1])))[:MAXPER]:
            chosen[k] = s
    rows = []
    for k, s in sorted(chosen.items(), key=lambda t: (-t[1], sorted(t[0]))):
        a, b = sorted(k)
        ev = text[a] if (a, b) in mention else text[b]
        rows.append({"a": a, "b": b, "score": s, "a_mentions_b": (a, b) in mention, "b_mentions_a": (b, a) in mention})
    covered = {x for r in rows for x in (r["a"], r["b"]) if x in thin}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "candidates.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("thin concepts %d, with a candidate %d, candidate pairs %d" % (len(thin), len(covered), len(rows)))
    return rows


def lines(name):
    p = OUT / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def spent():
    return sum(u["cost"] for u in lines("usage.jsonl"))


def block(rows, by, finds, heads_of):
    seen, txt = set(), []
    for r in rows:
        for x in (r["a"], r["b"]):
            if x not in seen:
                seen.add(x)
                c = by[x]
                txt.append("%s|%s|%s|%s|%s" % (x, c["label"]["en"], c.get("type"), heads_of.get(x, "-"), desc_text(c, finds)[:300]))
    pairs = ["%d|%s|%s" % (i, r["a"], r["b"]) for i, r in enumerate(rows)]
    return "CONCEPTS (id|label|type|heading|description)\n" + "\n".join(txt) + "\n\nPAIRS (n|A|B)\n" + "\n".join(pairs)


SYSTEM = """You review candidate links between concepts of a geography knowledge base (Thai Geography Olympiad level and beyond).
Judge by established academic geography and earth science. Accept a pair only if there is a real, scientifically correct
relationship a learner should see: not a vague "same area" tie, not just parent/child in the taxonomy, not a mere mention.
Types and the direction they assert (from>to): includes whole>member; is_type_of subtype>class; part_of component>whole;
drives driver>process; contributes_to factor>outcome; modulates variable>affected process; composes material>entity;
measures metric>property; maps technique>mapped phenomenon; exemplifies example>concept; occurs_in phenomenon>location;
depends_on dependent>prerequisite; observed_using phenomenon>technique; studied_by phenomenon>discipline.
Symmetric: contrasts_with, associated_with, overlaps (use associated_with only when nothing sharper fits).
One output line per pair, nothing else:
n|Y|type|AB|H   (A is the "from" end; use BA if B is the "from" end; AB for symmetric; confidence H, M or L)
n|N|reason in at most 8 words"""


def batches(rows):
    return [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]


def estimate():
    rows = json.loads((OUT / "candidates.json").read_text())
    n = len(batches(rows))
    cost = n * ((BATCH * 2 * 110 + 400) / 3.5 * PRICE[0] + BATCH * 14 * PRICE[1]) / 1e6
    print("pairs %d, batches %d, expected about $%.2f (cap $%.2f)" % (len(rows), n, cost, CAP))


def call(system, content):
    key = os.environ["ANTHROPIC_API_KEY"]
    body = json.dumps({"model": MODEL, "max_tokens": MAX_OUT, "system": system, "messages": [{"role": "user", "content": content}]}).encode()
    for i in range(5):
        try:
            rq = urllib.request.Request("https://api.anthropic.com/v1/messages", body, {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            with urllib.request.urlopen(rq, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 529) or i == 4:
                raise
            time.sleep(8 * (i + 1))
    raise RuntimeError


def run():
    rows = json.loads((OUT / "candidates.json").read_text())
    concepts, finds, rels, heads = load()
    by = {c["id"]: c for c in concepts}
    heads_of = {}
    for h in heads:
        for m in h.get("members", []):
            heads_of.setdefault(m, h["label"]["en"])
    OUT.mkdir(parents=True, exist_ok=True)
    done = {r["batch"] for r in lines("verdicts.jsonl")}
    for bi, b in enumerate(batches(rows)):
        if bi in done:
            continue
        content = block(b, by, finds, heads_of)
        worst = len(content) / 3.5 * PRICE[0] / 1e6 + MAX_OUT * PRICE[1] / 1e6
        if spent() + worst > CAP:
            raise SystemExit("cap reached: $%.3f of $%.2f" % (spent(), CAP))
        j = call(SYSTEM, content)
        u = j.get("usage", {})
        tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        with open(OUT / "usage.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"model": MODEL, "in": tin, "out": u.get("output_tokens", 0), "cost": (tin * PRICE[0] + u.get("output_tokens", 0) * PRICE[1]) / 1e6}) + "\n")
        reply = "".join(x.get("text", "") for x in j["content"] if x.get("type") == "text")
        out = []
        for l in reply.splitlines():
            m = re.match(r"\s*(\d+)\s*\|\s*(Y|N)\b\s*\|?\s*(.*)", l)
            if not m or int(m.group(1)) >= len(b):
                continue
            r = b[int(m.group(1))]
            if m.group(2) == "N":
                out.append({"a": r["a"], "b": r["b"], "ok": False, "why": m.group(3).strip()})
                continue
            p = [x.strip() for x in m.group(3).split("|")]
            if len(p) >= 3 and p[0] in TYPES and p[1] in ("AB", "BA") and p[2] in STRENGTH:
                fr, to = (r["a"], r["b"]) if p[1] == "AB" else (r["b"], r["a"])
                out.append({"a": r["a"], "b": r["b"], "ok": True, "from": fr, "to": to, "type": p[0], "conf": p[2]})
        with open(OUT / "verdicts.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"batch": bi, "n": len(b), "verdicts": out}) + "\n")
        print("batch %d/%d, %d parsed, $%.3f" % (bi + 1, len(batches(rows)), len(out), spent()), flush=True)


def apply():
    p = DATA / "relationships.json"
    rels = read(p)
    have = {frozenset((r["from"], r["to"])) for r in rels}
    base = [r for r in rels if r.get("link_review", {}).get("set") != MARK]
    nxt = max(int(r["id"][1:]) for r in rels) + 1
    ids = {c["id"] for c in read(DATA / "concepts.json")}
    new, seen = [], {frozenset((r["from"], r["to"])) for r in base}
    for row in lines("verdicts.jsonl"):
        for v in row["verdicts"]:
            k = frozenset((v.get("from"), v.get("to")))
            weak = v.get("conf") == "L" or (v.get("type") == "associated_with" and v.get("conf") != "H")  # vague ties stay out
            if not v["ok"] or weak or k in seen or not (v["from"] in ids and v["to"] in ids and v["from"] != v["to"]):
                continue
            seen.add(k)
            new.append({"id": "R%06d" % (nxt + len(new)), "from": v["from"], "to": v["to"], "type": v["type"], "evidence": [],
                        "origin": "inferred", "scientific_status": "pending", "strength": STRENGTH[v["conf"]], "visibility": "provisional",
                        "review_level": "single-model", "provisional": True, "record_origin": "enrich_links_01",
                        "link_review": {"set": MARK, "model": MODEL, "confidence": v["conf"]}})
    print("accepted links %d (existing %d)" % (len(new), len(base)))
    if "--check" not in sys.argv:
        p.write_text(json.dumps(base + new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"candidates": candidates, "estimate": estimate, "run": run, "apply": apply}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
