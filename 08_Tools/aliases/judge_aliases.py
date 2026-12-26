#!/usr/bin/env python3
"""Haiku judges Wikipedia redirect names: keep only true synonyms, and suggest common names Wikipedia missed.

One call per concept. Input: label, first 300 chars of the description, existing aliases, and the filtered redirect names
(build_aliases.compute, uncapped, at most 15 shortest per concept). Output per concept: "keep" (subset of the given names that
mean the same thing: synonyms, variant spellings, common alternative names; NOT narrower topics, broader topics, related
terms, misspellings, or other senses) and "suggest" (up to 3 common alternative names not in the list; used for review only).
Resumable; stops at the cap (TGEO_CAP, default 1.00). Output: 03_Atlas_Core/proposals/aliases-judge/{verdicts,usage}.jsonl
Needs ANTHROPIC_API_KEY. Run from the repo root with `python -I -B -X utf8 08_Tools/aliases/judge_aliases.py`.
"""
import json, os, re, sys, time, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_aliases as B  # noqa: E402

ROOT = B.ROOT
OUT = ROOT / "03_Atlas_Core/proposals/aliases-judge"
MODEL, PIN, POUT = "claude-haiku-5-5", 0.10, 0.50  # $/M tokens, as in 08_Tools/descriptions/compose.py
CAP = float(os.environ.get("TGEO_CAP", "1.00"))
PER_CONCEPT = 15
PROMPT = """You help a geography atlas search by synonym. For the concept below, decide which candidate names are true alternative names for the SAME concept.

Concept: {label}
Description: {desc}
Existing alternative names: {have}
Candidate names (Wikipedia redirects): {cands}

keep: candidates that mean the same thing as the concept (synonyms, common alternative or older names, variant spellings, standard abbreviations). Do NOT keep narrower or broader topics, related terms, misspellings, names of other places or senses, or names that are not what a geography student would type.
suggest: up to 3 common alternative names for this concept (what textbooks or students use) that are NOT in the candidate or existing lists. Empty if none. Only names you are confident about.

Reply with JSON only: {{"keep": ["..."], "suggest": ["..."]}}"""


def call(prompt, key):
    body = json.dumps({"model": MODEL, "max_tokens": 400, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for a in range(4):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 529): raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pass
        time.sleep(2 ** (a + 1))
    return None


def main():
    key = os.environ["ANTHROPIC_API_KEY"]
    OUT.mkdir(parents=True, exist_ok=True)
    vf, uf = OUT / "verdicts.jsonl", OUT / "usage.jsonl"
    done = {json.loads(l)["concept"] for l in open(vf, encoding="utf-8")} if vf.exists() else set()
    spent = sum(json.loads(l)["cost"] for l in open(uf, encoding="utf-8")) if uf.exists() else 0.0
    props, _, by = B.compute(None, names_only_from="wikipedia_redirect")
    names = {}
    for p in props: names.setdefault(p["concept"], []).append(p["alias"])
    # Concepts without a description still get judged when Wikipedia gave names (label and summary stand in).
    todo = [c for c in by.values() if c["id"] not in done and ((c.get("description") or {}).get("en") or names.get(c["id"]))]
    lock = threading.Lock()
    state = {"spent": spent, "stop": False}

    def work(c):
        if state["stop"]: return
        cands = sorted(names.get(c["id"], []), key=lambda x: (len(x), x))[:PER_CONCEPT]
        have = [a for a in c.get("aliases", []) if B.fold(a) not in B.prov_names(c["id"]) and B.fold(a) != B.fold(c["label"]["en"])]
        p = PROMPT.format(label=c["label"]["en"], desc=((c.get("description") or {}).get("en") or c.get("summary") or "-")[:300], have="; ".join(have) or "-", cands="; ".join(cands) or "-")
        j = call(p, key)
        if not j: return
        u = j["usage"]; cost = (u["input_tokens"] * PIN + u["output_tokens"] * POUT) / 1e6
        t = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text"); m = re.search(r"\{.*\}", t, re.S)
        try:
            v = json.loads(m.group(0)); keep = [k for k in v.get("keep", []) if k in cands]; sug = [s for s in v.get("suggest", []) if isinstance(s, str)][:3]
        except Exception:
            keep, sug = [], []
        with lock:
            with open(vf, "a", encoding="utf-8") as f: f.write(json.dumps({"concept": c["id"], "label": c["label"]["en"], "given": cands, "keep": keep, "suggest": sug}, ensure_ascii=False) + "\n")
            with open(uf, "a", encoding="utf-8") as f: f.write(json.dumps({"model": MODEL, "in": u["input_tokens"], "out": u["output_tokens"], "cost": cost}) + "\n")
            state["spent"] += cost
            if state["spent"] >= CAP: state["stop"] = True

    with ThreadPoolExecutor(6) as ex: list(ex.map(work, todo))
    print("spent", round(state["spent"], 4), "cap reached" if state["stop"] else "done")
    # Apply the verdicts and rebuild the renderer copy in the same job (both are $0 and run from main).
    import apply_judged, subprocess
    apply_judged.main()
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "build.py"], cwd=ROOT / "05_Renderer", check=True)


if __name__ == "__main__":
    main()
