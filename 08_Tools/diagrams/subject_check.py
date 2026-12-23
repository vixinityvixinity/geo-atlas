#!/usr/bin/env python3
"""Independent model check of the diagram subject rule (text only, hard dollar cap). The rule stays deterministic;
the model's answers only TEST it and are written as proposals, never applied.

  python3 08_Tools/diagrams/subject_check.py estimate          # no API call; prints token and cost estimate
  python3 08_Tools/diagrams/subject_check.py run [--cap 0.80]  # needs ANTHROPIC_API_KEY; stops at the cap; resumable

Output: 03_Atlas_Core/visuals/links/audit/subject-check.json (+ a disagreement list printed at the end).
Per diagram the model sees the figure caption and each linked concept (name + first sentence), and says whether a reader
opening that concept would expect this diagram. No images: captions and labels are enough to judge topical fit.
"""
import json, os, sys, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import links as L

MODEL = "claude-sonnet-5-6"
PRICE_IN, PRICE_OUT = float(os.environ.get("PRICE_IN", 2)), float(os.environ.get("PRICE_OUT", 10))  # $/M tokens, Sonnet 5.6 list price
OUT = L.LINKS / "audit/subject-check.json"


def prompts():
    lists, core = L.load_lists(), L.load_core()
    specs = {i["id"]: i for i in json.loads((L.VIS / "diagrams/specs.json").read_text("utf-8"))["items"]}
    graph = L.S.Graph()
    for d in lists:
        live = [p for p in d["parts"] if L.live(p) and p["concept"]]
        cs = sorted({p["concept"] for p in live} | {d["main_concept"]})
        keep, main = L.S.subject_cluster(graph, d["main_concept"], {p["concept"] for p in live})
        keep = set(keep) | {p["concept"] for p in live if p.get("listed")}
        items = []
        for c in cs:
            desc = ((core[c].get("description") or {}).get("en") or "").split(". ")[0][:200]
            labels = sorted({p["label_en"] for p in live if p["concept"] == c})[:3]
            items.append({"concept": c, "name": core[c]["label"]["en"], "labels_on_figure": labels, "definition": desc})
        text = ("A geography atlas shows a figure inside the page of every concept it lists. Figure caption: "
                f"\"{specs[d['diagram']]['alt_en']}\"\n\nConcepts whose labels are on this figure:\n" + json.dumps(items, ensure_ascii=False) +
                "\n\nFor each concept answer whether a reader who opens that concept would expect this figure there (yes = the figure is about "
                "or directly illustrates it; no = the concept is only incidentally or wrongly linked). Also say if any label looks linked to the wrong concept. "
                'Reply with JSON only: {"concepts":{"<id>":{"fit":"yes|no|partly","why":"<8 words"}},"wrong_links":["<id>"]}')
        yield d["diagram"], text, keep, cs


def call(text):
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST", data=json.dumps(
        {"model": MODEL, "max_tokens": 2500, "thinking": {"type": "adaptive"}, "output_config": {"effort": "low"}, "messages": [{"role": "user", "content": text}]}).encode(),
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=90))
    text = "".join(b["text"] for b in r["content"] if b.get("type") == "text")  # thinking blocks are skipped; they bill as output
    return text, r["usage"]["input_tokens"], r["usage"]["output_tokens"]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "estimate"
    cap = float(sys.argv[sys.argv.index("--cap") + 1]) if "--cap" in sys.argv else 0.80
    ps = list(prompts())
    tin = sum(len(t) // 3 for _, t, _, _ in ps); tout = 1200 * len(ps)
    est = (tin * PRICE_IN + tout * PRICE_OUT) / 1e6
    print(f"{len(ps)} diagrams, ~{tin} input + ~{tout} output tokens, estimated ${est:.3f} (cap ${cap:.2f}, model {MODEL})")
    if cmd == "estimate":
        return
    if est > cap:
        sys.exit("estimate exceeds cap; refusing")
    OUT.parent.mkdir(exist_ok=True)
    res = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
    spent = res.get("_spent", 0.0)
    for vid, text, keep, cs in ps:
        if vid in res:
            continue
        if spent >= cap:
            print("cap reached; stopping"); break
        out, i, o = call(text)
        spent += (i * PRICE_IN + o * PRICE_OUT) / 1e6
        try:
            ans = json.loads(out[out.index("{"):out.rindex("}") + 1])
        except ValueError:
            ans = {"error": out[:200]}
        res[vid] = {"answer": ans, "rule_shows": sorted(keep)}
        res["_spent"] = round(spent, 4)
        OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False), "utf-8")
    print(f"spent ${spent:.3f}")
    core = L.load_core()
    for vid, r in res.items():
        if vid.startswith("_") or "concepts" not in r["answer"]:
            continue
        for c, a in r["answer"]["concepts"].items():
            shown = c in r["rule_shows"]
            if (a["fit"] == "no" and shown) or (a["fit"] == "yes" and not shown):
                print(f"DISAGREE {vid} {core[c]['label']['en']}: rule {'shows' if shown else 'hides'}, model {a['fit']} ({a['why']})")


if __name__ == "__main__":
    main()
