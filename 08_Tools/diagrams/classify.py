#!/usr/bin/env python3
"""Classify visual need for shortlisted concepts via direct Anthropic API calls (stdlib only).

Run on the PC with the owner's ANTHROPIC_API_KEY (user env var). Never run in-session.
  python classify.py --model claude-haiku-5-5 --cap 1.00 [--limit N]
Resumable: results append to audit/classified.jsonl; finished IDs are skipped.
Then `python rank.py` builds the ranked audit. Rates below are conservative USD/Mtok; edit if pricing differs.
"""
import argparse, concurrent.futures as cf, json, os, pathlib, sys, threading, time, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[2]
AUD = ROOT / "03_Atlas_Core" / "visuals" / "audit"
RATE_IN, RATE_OUT = 1.0, 5.0
VISUALS = ["process_diagram", "cross_section", "labelled_schematic", "map", "chart", "block_diagram",
           "timeline", "comparison_table", "concept_map", "photograph_only", "none"]
SYS = ("You audit a geography atlas (olympiad level). For each concept decide whether a self-drawn original "
       "SVG visual would materially aid understanding beyond text. Be strict: only concepts whose meaning is "
       "spatial, structural, cyclic or quantitative deserve one. Return ONLY a JSON array, one object per input, "
       'with keys: id, need ("none"|"low"|"medium"|"high"), visual_type (one of ' + ", ".join(VISUALS) +
       '), shows (one sentence: what the diagram depicts, <=25 words), priority (1-5, 5 = most valuable), '
       "difficulty (1-5 to draw correctly as a static SVG).")
lock = threading.Lock()


def call(model, key, items):
    body = {"model": model, "max_tokens": 2500, "system": SYS, "messages": [{"role": "user", "content":
            json.dumps([{k: i[k] for k in ("id", "label", "type", "parent", "summary", "description", "neighbors")} for i in items],
                       ensure_ascii=False)}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                                 {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for attempt in range(4):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120))
            txt = next(b["text"] for b in r["content"] if b.get("type") == "text"); txt = txt[txt.index("["): txt.rindex("]") + 1]
            return json.loads(txt), r["usage"]
        except (urllib.error.URLError, ValueError, KeyError) as e:
            err = e; time.sleep(2 ** attempt)
    raise RuntimeError(err)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5"); ap.add_argument("--cap", type=float, default=1.0)
    ap.add_argument("--batch", type=int, default=10); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    key = os.environ.get("ANTHROPIC_API_KEY") or sys.exit("ANTHROPIC_API_KEY not set")
    items = json.load(open(AUD / "shortlist.json", encoding="utf-8"))["items"]
    out = AUD / "classified.jsonl"
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    todo = [i for i in items if i["id"] not in done][: a.limit or None]
    batches = [todo[i: i + a.batch] for i in range(0, len(todo), a.batch)]
    spent = [0.0]; stop = [False]

    def run(b):
        if stop[0]: return 0
        rows, u = call(a.model, key, b)
        cost = (u["input_tokens"] * RATE_IN + u["output_tokens"] * RATE_OUT) / 1e6
        with lock:
            spent[0] += cost
            if spent[0] >= a.cap: stop[0] = True
            ids = {i["id"] for i in b}
            with open(out, "a", encoding="utf-8") as f:
                for r in rows:
                    if r.get("id") in ids: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return len(rows)

    with cf.ThreadPoolExecutor(a.workers) as ex:
        n = sum(ex.map(run, batches))
    print(f"classified {n} concepts, est. cost ${spent[0]:.3f} (cap ${a.cap}); stopped_by_cap={stop[0]}")


main()
