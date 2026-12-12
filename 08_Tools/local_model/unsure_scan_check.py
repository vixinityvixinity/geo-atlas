"""Scan check of the Core claims that the independent review (issue #57) left "unsure".

  python unsure_scan_check.py plan  --review R.json --core CLAIMS.json --sources SOURCES.json     # no API
  python unsure_scan_check.py run   ... [--cap 1.0]       # paid: Haiku per page, Sonnet only to escalate; resumable
  python unsure_scan_check.py export ... --out OUT.json   # no API: verdict file without page text

Needs the textbook PDFs under 01_Textbooks/OCR source set, `pip install pymupdf anthropic` and ANTHROPIC_API_KEY.
Every reply is saved under <work>/ before it is parsed; a saved reply is never requested again. Spend is read from
<work>/usage.jsonl and the run stops before a call that could pass --cap. Verdicts are model checks against the printed
page, not edits: nothing here writes Core.
"""
import argparse
import base64
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "01_Textbooks" / "OCR source set"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {SONNET: (2.0, 10.0), HAIKU: (0.10, 0.50)}  # USD per million tokens: input, output
DPI = 130
VERDICTS = ("supported", "corrected", "wrong", "unsure")

SYSTEM = """You check claims in a geography knowledge base against one scanned page of a Thai school textbook.

The image is the page. After it come claims as "id|statement|concern": the statement is what the knowledge base says
the textbook page shows or says; the concern is why an earlier reviewer could not decide without seeing the page.
Judge from the scan itself, not from memory. Verdict per claim:
supported  the page shows or says what the statement says, including every number, name, label and direction
corrected  the statement is close but a detail differs from the page; give the corrected statement
wrong      the page contradicts the statement or does not contain it at all
unsure     the page is unreadable, cropped, or the statement cannot be decided from this page alone

Output exactly one line per claim and nothing else:
id|verdict|reason                        for supported, unsure, wrong
id|corrected|reason|corrected statement  for corrected
The reason is at most 25 words, in English, and quotes at most three words of the book. The corrected statement is one
sentence in the style of the original. Never invent text that is not on the page."""


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def selection(review_path, core_path, sources_path):
    review = {c["id"]: c for c in load(review_path)["claims"]}
    core = {c["id"]: c for c in load(core_path)}
    files = {s["id"]: s["filename"] for s in load(sources_path)}
    rows = []
    for cid, r in sorted(review.items()):
        if r["verdict"] != "unsure":
            continue
        claim = core[cid]
        rows.append({"id": cid, "statement": claim["statement"], "concern": r["explanation"],
                     "pages": [(l["source_id"], l["pdf_page"]) for l in r["source_locations"]],
                     "locators": [l["locator"] for l in r["source_locations"]]})
    return rows, files


def groups(rows):
    """One call per page; a claim citing several pages is shown on its first page and is not repeated."""
    out = defaultdict(list)
    for row in rows:
        out[row["pages"][0]].append(row)
    return dict(sorted(out.items()))


def image(files, source, page):
    import fitz
    data = fitz.open(PDF_DIR / files[source])[page - 1].get_pixmap(dpi=DPI).tobytes("png")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.standard_b64encode(data).decode("ascii")}}


def content(files, pages, rows):
    blocks = []
    for source, page in pages:
        blocks += [{"type": "text", "text": f"Page {source} p{page}:"}, image(files, source, page)]
    lines = [f"{r['id']}|{r['statement']}|{r['concern']}" for r in rows]
    return blocks + [{"type": "text", "text": "\n".join(lines)}]


def parse(text, wanted):
    got = {}
    for line in text.splitlines():
        part = line.strip().split("|")
        if len(part) < 3 or part[0] not in wanted or part[1].strip() not in VERDICTS:
            continue
        verdict = part[1].strip()
        row = {"verdict": verdict, "reason": part[2].strip()}
        if verdict == "corrected":
            row["corrected_statement"] = "|".join(part[3:]).strip() or None
        got[part[0]] = row
    return got


def usd(model, u):
    rin, rout = PRICES[model]
    return (u.input_tokens * rin + u.output_tokens * rout) / 1e6


def spent(work):
    log = work / "usage.jsonl"
    return sum(json.loads(x)["usd"] for x in log.read_text().splitlines()) if log.exists() else 0.0


def ask(client, work, label, model, system, blocks, cap, ceiling):
    if spent(work) + ceiling > cap:
        raise SystemExit(f"stop: ${spent(work):.3f} spent, next call could reach ${ceiling:.2f}, cap ${cap:.2f}")
    reply = client.messages.create(model=model, max_tokens=3000, system=system,
                                   messages=[{"role": "user", "content": blocks}])
    text = "".join(b.text for b in reply.content if b.type == "text")
    (work / f"{label}.txt").write_text(text, encoding="utf-8")
    with (work / "usage.jsonl").open("a") as log:
        log.write(json.dumps({"call": label, "model": model, "usd": round(usd(model, reply.usage), 5),
                              "in": reply.usage.input_tokens, "out": reply.usage.output_tokens}) + "\n")
    return text


def run(args):
    import anthropic
    rows, files = selection(args.review, args.core, args.sources)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    client = anthropic.Anthropic()
    byid = {r["id"]: r for r in rows}
    for pages_key, batch in groups(rows).items():
        for model, tag, ceiling in ((HAIKU, "h", 0.02), (SONNET, "s", 0.12)):
            wanted = {r["id"] for r in batch}
            have = {}
            for t in ("h", "s"):
                f = work / f"{pages_key[0]}-p{pages_key[1]}.{t}.txt"
                if f.exists():
                    have[t] = parse(f.read_text(encoding="utf-8"), wanted)
            if tag == "h":
                todo = [] if "h" in have and set(have["h"]) == wanted else batch
            else:  # escalate only what Haiku left unsure or called wrong
                bad = [r for r in batch if have.get("h", {}).get(r["id"], {}).get("verdict") in ("unsure", "wrong", None)]
                todo = [r for r in bad if r["id"] not in have.get("s", {})]
            if not todo:
                continue
            label = f"{pages_key[0]}-p{pages_key[1]}.{tag}"
            pagelist = sorted({p for r in todo for p in r["pages"]})
            # a claim citing several pages sees all of them; the page set is a superset of the key page
            blocks = content(files, pagelist, todo)
            ask(client, work, label, model, SYSTEM, blocks, args.cap, ceiling * max(1, len(pagelist)))
    print(f"spent ${spent(work):.3f}")


def merged(work, rows):
    out = {}
    for pages_key, batch in groups(rows).items():
        wanted = {r["id"] for r in batch}
        res = {}
        for t in ("h", "s"):
            f = Path(work) / f"{pages_key[0]}-p{pages_key[1]}.{t}.txt"
            if f.exists():
                for k, v in parse(f.read_text(encoding="utf-8"), wanted).items():
                    res[k] = {**v, "checked_by": "haiku" if t == "h" else "sonnet"}
        out.update(res)
    return out


def export(args):
    rows, _ = selection(args.review, args.core, args.sources)
    res = merged(args.work, rows)
    claims = []
    for r in rows:
        v = res.get(r["id"], {"verdict": "unsure", "reason": "not checked", "checked_by": None})
        claims.append({"id": r["id"], "locations": [f"{s} p{p}" for s, p in r["pages"]], "codex_concern": r["concern"],
                       **v})
    counts = Counter(c["verdict"] for c in claims)
    cost = spent(Path(args.work))
    Path(args.out).write_text(json.dumps({
        "about": "Scan check of the claims the independent review (issue #57) marked unsure. Model verdicts against "
                 "the printed page, not edits; Core is untouched. Reasons are short paraphrases.",
        "source_review": "03_Atlas_Core/review/independent-claim-review-codex.json", "models": {"first": HAIKU,
        "escalation": SONNET}, "counts": dict(counts), "usd_total": round(cost, 3), "claims": claims},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(dict(counts), f"${cost:.3f}")


def plan(args):
    rows, files = selection(args.review, args.core, args.sources)
    g = groups(rows)
    missing = [s for s in {p[0] for r in rows for p in r["pages"]} if s not in files or not (PDF_DIR / files[s]).exists()]
    print(f"{len(rows)} claims, {len(g)} page calls, missing PDFs: {missing}")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("plan", "run", "export"))
    p.add_argument("--review", required=True)
    p.add_argument("--core", required=True)
    p.add_argument("--sources", required=True)
    p.add_argument("--work", default="unsure-scan-work")
    p.add_argument("--cap", type=float, default=1.0)
    p.add_argument("--out")
    args = p.parse_args(argv)
    {"plan": plan, "run": run, "export": export}[args.command](args)


if __name__ == "__main__":
    main()
