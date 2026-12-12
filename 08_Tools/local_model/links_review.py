"""Verify and ingest Astra's proposed concept links (03_Atlas_Core/proposals/relationships-astra.json).

  python links_review.py check                       # no model, no key: deterministic gates -> links-review/check.json
  python links_review.py estimate                    # no model, no key: batches and expected cost
  python links_review.py run [--cap 1.5]             # paid: Sonnet, one reply per batch; needs ANTHROPIC_API_KEY
  python links_review.py status
  python links_review.py apply [--no-core]           # no model: decisions.json, held/rejected, report, Core relationships

Review runs as direct API calls from a script (no agent session). Replies are saved before they are parsed, every
call is logged to links-review/usage.jsonl and --cap is checked before each call (stop and ask past it). Resumable: a
batch whose reply exists is never sent again; links with no parsed verdict are re-sent once as a retry round.
This is a Claude self-review: admitted links are provisional (scientific_status pending), never independent sign-off.
Direction, type and the two rubric judgments (definitional, explanatory) come from the model; strength is computed by the
rubric (00_Master/STRENGTH_RUBRIC.md), confidence below medium is capped at 0.35. Stdlib only.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core" / "data"
PROPOSALS = ROOT / "03_Atlas_Core" / "proposals" / "relationships-astra.json"
WORK = ROOT / "03_Atlas_Core" / "proposals" / "links-review"
COPIES = [ROOT / "04_Website" / "src" / "data", ROOT / "05_Renderer" / "data"]
MODEL = "claude-sonnet-5-5"
PRICE = (2.0, 10.0)  # $/M input, output
BATCH = 30
MAX_OUT = 4000
MARGIN = 0.03
FIRST_ID = 205  # R000001-R000204 are used or reserved (ingestion id-reservations.json)
MARK = "links-astra-v1"
SCORE = {4: 0.80, 3: 0.65, 2: 0.50, 1: 0.35}
LOW_CAP = 0.35
SYMMETRIC = {"contrasts_with", "associated_with", "overlaps"}
DOMAIN = {  # type -> (end, allowed node types); a soft hint to the reviewer, not a gate
    "occurs_in": ("target", {"region", "environment", "landform", "system", "entity"}),
    "studied_by": ("target", {"discipline"}),
    "observed_using": ("target", {"technique", "model"}),
    "measures": ("source", {"index", "variable", "technique", "property"}),
    "maps": ("source", {"technique", "model"}),
    "composes": ("source", {"material", "deposit"}),
}

SYSTEM = """You review proposed links between concepts of a geography knowledge base (Thai Geography Olympiad
level). Judge by established academic geography and earth science, not by any textbook's wording.

Each link is "n|from|to|type|Astra's reason|Astra's confidence". Concepts are listed first with their type, place in
the taxonomy and a defining statement. The link types, with the direction they assert:
includes whole>member; is_type_of subtype>class; part_of component>whole; drives driver>process; contributes_to
factor>outcome; modulates variable>affected process; composes material>entity; measures metric>property; maps
technique>mapped phenomenon; exemplifies example>concept; occurs_in phenomenon>location; depends_on dependent>
prerequisite; observed_using phenomenon>technique; studied_by phenomenon>discipline; counteracts process>process it
works against; explains theory/model>phenomenon; builds_on later theory>earlier. Symmetric (no direction):
contrasts_with, associated_with, overlaps.

Accept a link only if it is scientifically correct, in the stated direction, a real relationship a learner should
see (not a vague "both are about the same area" tie, not a restatement of the taxonomy parent/child), and the type is the
most accurate one. Use causal types (drives, contributes_to, modulates) only for a genuine mechanism. contrasts_with
needs a real contrast, associated_with is the weakest type: prefer a more specific type when one is true.

For each link also judge two things independent of its type:
D  definitional: without the other concept, this one is not the same thing (a constituent, subtype or defining contrast)
E  explanatory: understanding one uses the other as a cause, mechanism, model or account, but it is not definitional
N  neither

Output exactly one line per link, no other text:
n|V|D/E/N|m/l                    valid as proposed; m = well established, l = plausible but weaker or contested
n|T|newtype|D/E/N|m/l             valid but a different type is right (same direction)
n|S|D/E/N|m/l                     valid but the direction is reversed (from and to swap; type unchanged)
n|H|reason                        hold: plausible but too vague, mixed, or beyond what the passages support
n|X|reason                        reject: wrong, trivial, redundant or misleading
E|links                           always the last line
Reasons are at most 15 words."""


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jdump(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def core():
    return {k: jload(DATA / f"{k}.json") for k in ("concepts", "claims", "navigation", "relationships", "vocabulary")}


def ancestors(nav):
    parent = {}
    for e in nav:
        parent.setdefault(e["child"], []).append(e["parent"])
    memo = {}

    def up(c):
        if c not in memo:
            memo[c] = set()
            for p in parent.get(c, []):
                memo[c] |= {p} | up(p)
        return memo[c]
    return parent, up


def check():
    c = core()
    props = jload(PROPOSALS)["proposals"]
    cmap = {x["id"]: x for x in c["concepts"]}
    types = set(c["vocabulary"]["relationship_types"])
    parent, up = ancestors(c["navigation"])
    existing = {frozenset((r["from"], r["to"])) for r in c["relationships"]}
    seen, out = set(), []
    for i, p in enumerate(props):
        a, b, t = p["source"], p["target"], p["type"]
        rej, flags = [], []
        if a not in cmap or b not in cmap:
            rej.append("unknown concept id")
        if t not in types:
            rej.append("type not in vocabulary")
        if a == b:
            rej.append("self-link")
        pair = frozenset((a, b))
        if pair in existing:
            rej.append("pair already linked in Core")
        if pair in seen:
            rej.append("duplicate pair in proposals")
        seen.add(pair)
        if a in cmap and b in cmap and a != b:
            if a in up(b) or b in up(a):
                rej.append("restates taxonomy (ancestor/descendant)")
        sym = t in SYMMETRIC
        if sym != (p["direction"] == "symmetric"):
            flags.append("direction field disagrees with type symmetry")
        if t in DOMAIN and a in cmap and b in cmap:
            end, allowed = DOMAIN[t]
            nt = cmap[a if end == "source" else b]["type"]
            if nt not in allowed:
                flags.append(f"{t}: {end} is a {nt}")
        out.append({"i": i, "status": "reject" if rej else "pass", "reasons": rej, "flags": flags})
    jdump(WORK / "check.json", out)
    n = sum(x["status"] == "pass" for x in out)
    print(f"{len(out)} proposals: {n} pass, {len(out) - n} rejected, {sum(bool(x['flags']) for x in out)} flagged")
    from collections import Counter
    print(Counter(r for x in out for r in x["reasons"]))
    return out


def context(cid, cmap, claims_of, parent):
    x = cmap[cid]
    path, cur = [], cid
    for _ in range(3):
        ps = parent.get(cur)
        if not ps:
            break
        cur = ps[0]
        path.append(cmap[cur]["label"]["en"])
    st = (x.get("summary") or "")[:200]
    cl = claims_of.get(cid)
    ct = f" | {cl[:220]}" if cl else ""
    return f'{cid}|{x["label"]["en"]}|{x["type"]}|{" < ".join(path)}|{st}{ct}'


def first_claims(c):
    out = {}
    for cl in c["claims"]:
        if cl.get("graph_policy") == "exclude_until_review" or cl.get("status") == "flagged":
            continue
        out.setdefault(cl["subject"], cl["statement"])
    return out


def batches(c, props, chk, done):
    cmap = {x["id"]: x for x in c["concepts"]}
    parent, _ = ancestors(c["navigation"])
    claims_of = first_claims(c)
    todo = [i for i, x in enumerate(chk) if x["status"] == "pass" and i not in done]
    res = []
    for k in range(0, len(todo), BATCH):
        idx = todo[k:k + BATCH]
        ids = []
        for i in idx:
            for e in (props[i]["source"], props[i]["target"]):
                if e not in ids:
                    ids.append(e)
        lines = ["Concepts: id|name|type|taxonomy path|statement"]
        lines += [context(e, cmap, claims_of, parent) for e in ids]
        lines.append("")
        lines.append("Links:")
        for i in idx:
            p = props[i]
            fl = "; ".join(chk[i]["flags"])
            lines.append(f'{i}|{p["source"]}|{p["target"]}|{p["type"]}|{p["justification"]}|{p["confidence"]}' + (f"|CHECK: {fl}" if fl else ""))
        res.append((idx, "\n".join(lines)))
    return res


def est_cost(text):
    tin = (len(SYSTEM) + len(text)) / 2.6
    return tin * PRICE[0] / 1e6 + (text.count("\n") * 0 + 30 * 25) * PRICE[1] / 1e6, tin


def parse(text, wanted=None):
    res = {}
    for ln in text.splitlines():
        f = [x.strip() for x in ln.strip().split("|")]
        if len(f) < 2 or not f[0].isdigit():
            continue
        n, v = int(f[0]), f[1]
        try:
            if v == "V" and f[2] in "DEN" and f[3] in ("m", "l"):
                res[n] = {"verdict": "V", "rel": f[2], "conf": f[3]}
            elif v == "T" and f[3] in "DEN" and f[4] in ("m", "l"):
                res[n] = {"verdict": "T", "newtype": f[2], "rel": f[3], "conf": f[4]}
            elif v == "S" and f[2] in "DEN" and f[3] in ("m", "l"):
                res[n] = {"verdict": "S", "rel": f[2], "conf": f[3]}
            elif v in ("H", "X"):
                res[n] = {"verdict": v, "note": "|".join(f[2:])[:160]}
        except (IndexError, ValueError):
            continue
    return res


def saved():
    out = {}
    for f in sorted(WORK.glob("r*-*.out.txt")):
        out.update(parse(f.read_text(encoding="utf-8")))
    return out


def usage_total():
    f = WORK / "usage.jsonl"
    return sum(json.loads(x)["usd"] for x in f.read_text().splitlines() if x.strip()) if f.exists() else 0.0


def estimate():
    c = core()
    props = jload(PROPOSALS)["proposals"]
    chk = jload(WORK / "check.json") if (WORK / "check.json").exists() else check()
    bs = batches(c, props, chk, set(saved()))
    tot = sum(est_cost(t)[0] for _, t in bs)
    print(f"{len(bs)} batches of up to {BATCH}, expected about ${tot:.2f} (Sonnet, no thinking)")


def call(key, text, label):
    body = json.dumps({"model": MODEL, "max_tokens": MAX_OUT,
                       "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": text}]}).encode()
    rq = urllib.request.Request("https://api.anthropic.com/v1/messages", body, {
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(rq, timeout=600) as r:
        d = json.load(r)
    u = d["usage"]
    usd = (u["input_tokens"] + 1.25 * u.get("cache_creation_input_tokens", 0) + 0.05 * u.get("cache_read_input_tokens", 0)) * PRICE[0] / 1e6 \
        + u["output_tokens"] * PRICE[1] / 1e6
    with open(WORK / "usage.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "call": label, "model": MODEL,
                            "stop": d.get("stop_reason"), "usd": round(usd, 5), **u}) + "\n")
    print(f"{label}: ${usd:.4f} stop={d.get('stop_reason')}")
    return "".join(b["text"] for b in d["content"] if b["type"] == "text"), d.get("stop_reason")


def run(cap):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("ANTHROPIC_API_KEY is not set")
    c = core()
    props = jload(PROPOSALS)["proposals"]
    chk = jload(WORK / "check.json") if (WORK / "check.json").exists() else check()
    for rnd in (1, 2):
        done = set(saved())
        bs = batches(c, props, chk, done)
        if not bs:
            break
        for k, (idx, text) in enumerate(bs):
            f = WORK / f"r{rnd}-{k:02d}.out.txt"
            if f.exists():
                continue
            spent, nxt = usage_total(), est_cost(text)[0]
            if spent + nxt + MARGIN > cap:
                sys.exit(f"stop: spent ${spent:.2f} + next ~${nxt:.2f} would pass the cap ${cap:.2f}; ask before raising it")
            reply, stop = call(key, text, f"r{rnd}-{k:02d}")
            f.write_text(reply, encoding="utf-8")
            if stop != "end_turn":
                f.rename(f.with_suffix(".incomplete"))
                sys.exit(f"r{rnd}-{k:02d} stopped with {stop}; reply kept as .incomplete")
    status()


def status():
    chk = jload(WORK / "check.json")
    v = saved()
    npass = sum(x["status"] == "pass" for x in chk)
    from collections import Counter
    print(f"{len(v)}/{npass} reviewed, spent ${usage_total():.2f}", dict(Counter(x["verdict"] for x in v.values())))


def level(i, p, c_claims_pages, rel):
    if rel == "D":
        return 4
    if rel == "E":
        return 3
    a, b = c_claims_pages.get(p["source"], set()), c_claims_pages.get(p["target"], set())
    return 2 if a & b else 1


def apply(write_core):
    c = core()
    props = jload(PROPOSALS)["proposals"]
    chk = jload(WORK / "check.json") if (WORK / "check.json").exists() else check()
    ver = saved()
    pages = {}
    for cl in c["claims"]:
        for e in cl.get("evidence", []):
            pages.setdefault(cl["subject"], set()).add((e["source_id"], e["pdf_page"]))
    admitted, held, rejected = [], [], []
    for i, p in enumerate(props):
        ck = chk[i]
        if ck["status"] == "reject":
            rejected.append({"i": i, "source": p["source"], "target": p["target"], "type": p["type"], "reason": "; ".join(ck["reasons"]), "by": "deterministic"})
            continue
        v = ver.get(i)
        if not v:
            held.append({"i": i, "source": p["source"], "target": p["target"], "type": p["type"], "reason": "no model verdict"})
            continue
        if v["verdict"] in ("H", "X"):
            (held if v["verdict"] == "H" else rejected).append(
                {"i": i, "source": p["source"], "target": p["target"], "type": p["type"], "reason": v["note"], "by": "sonnet"})
            continue
        a, b, t = p["source"], p["target"], v.get("newtype", p["type"])
        if t not in c["vocabulary"]["relationship_types"]:
            held.append({"i": i, "source": a, "target": b, "type": t, "reason": "reviewer proposed an unknown type"})
            continue
        if c["vocabulary"].get("relationship_semantics", {}).get(t, {}).get("requires_evidence"):
            held.append({"i": i, "source": a, "target": b, "type": t, "reason": f"{t} requires an evidence record (vocabulary); none for a proposed link"})
            continue
        if v["verdict"] == "S":
            a, b = b, a
        if t in SYMMETRIC and a > b:
            a, b = b, a
        low = v["conf"] == "l" or p["confidence"] == "low"
        lv = level(i, p, pages, v["rel"])
        s = min(SCORE[lv], LOW_CAP) if low else SCORE[lv]
        admitted.append({"i": i, "from": a, "to": b, "type": t, "strength": s, "level": lv,
                         "confidence": "low" if low else "medium", "retyped": v["verdict"] == "T", "swapped": v["verdict"] == "S",
                         "astra": p})
    base = [r for r in c["relationships"] if r.get("link_review", {}).get("set") != MARK]
    nxt = max(FIRST_ID, 1 + max(int(r["id"][1:]) for r in base))
    new = []
    for k, x in enumerate(admitted):
        p = x["astra"]
        new.append({"id": f"R{nxt + k:06d}", "from": x["from"], "to": x["to"], "type": x["type"], "evidence": [],
                    "origin": "inferred", "scientific_status": "pending", "strength": x["strength"], "visibility": "provisional",
                    "justification": p["justification"], "references": p.get("references", []), "context_claims": p.get("contextClaims", []),
                    "link_review": {"set": MARK, "proposal": x["i"], "by": f"{MODEL} API review of Astra proposal, provisional self-review",
                                    "relevance_level": x["level"], "confidence": x["confidence"], "retyped": x["retyped"], "swapped": x["swapped"]}})
    from collections import Counter
    rep = {"proposals": len(props), "admitted": len(new), "held": len(held), "rejected": len(rejected),
           "admitted_by_type": dict(Counter(r["type"] for r in new)), "strength": dict(Counter(r["strength"] for r in new)),
           "held_reasons": dict(Counter(x["reason"] for x in held).most_common(15)),
           "rejected_reasons": dict(Counter(x["reason"].split(";")[0] if x["by"] == "deterministic" else "sonnet" for x in rejected)),
           "retyped": sum(x["retyped"] for x in admitted), "swapped": sum(x["swapped"] for x in admitted), "spent_usd": round(usage_total(), 2)}
    jdump(WORK / "decisions.json", {"report": rep, "held": held, "rejected": rejected, "admitted": [{k: v for k, v in x.items() if k != "astra"} for x in admitted]})
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    if write_core:
        for d in [DATA] + COPIES:
            f = d / "relationships.json"
            if f.exists():
                cur = jload(f)
                keep = [r for r in cur if r.get("link_review", {}).get("set") != MARK]
                jdump(f, keep + new)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "estimate", "run", "status", "apply"])
    ap.add_argument("--cap", type=float, default=1.5)
    ap.add_argument("--no-core", action="store_true")
    a = ap.parse_args(argv)
    {"check": check, "estimate": estimate, "run": lambda: run(a.cap), "status": status, "apply": lambda: apply(not a.no_core)}[a.cmd]()


if __name__ == "__main__":
    main(sys.argv[1:])
