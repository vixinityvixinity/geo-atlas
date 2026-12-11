"""Paid scan check of the night-01 draft claims: Sonnet compares each quote with its rendered textbook page.

  python scan_check.py run <claims dir> [--calls N]   # paid, resumable, stops before --cap dollars (default 3)
  python scan_check.py apply <claims dir>             # no model calls: results into claims-manifest.json

Replies, which may quote source text, stay in <claims dir>/scan-check (workspace only). The manifest gets the two
verdicts per claim and no text. An excerpt verification is drafted only for an exact quote that supports its
statement. This is a model check of transcription and support, not a scientific verdict.
"""
import argparse
import base64
import json
import re
import sys
from collections import Counter
from pathlib import Path

import api_review as api
import build_candidate as bc
import quote_check as qc

sys.path.insert(0, str(bc.ROOT / "08_Tools"))
from atlas_ingest import digest, encode  # noqa: E402

PAGES_PER_CALL = 10
DPI = 120
LABEL = "scan-check"
MARGIN = 0.20  # more than one call can cost: 10 images, their quotes and max_tokens of output
MATCH = ("exact", "minor", "differs", "missing", "unreadable")
SUPPORT = ("yes", "partly", "no")

SYSTEM = """You check machine-read quotations against scanned Thai textbook pages.

Each image is preceded by its page id. After the images come the claims: "n|pages|statement" and then the quote.
A quote was read from those pages by OCR. For each claim judge two things from the scan itself, not from memory:

match   exact       every word, number and name is as printed (ignore spaces, line breaks, markdown marks)
        minor       only slips that cannot change the meaning: a tone mark, punctuation, a stray margin mark
        differs     a word, number or name is wrong, missing or added
        missing     the quoted passage is not on the pages shown
        unreadable  the scan cannot be read well enough to decide
support yes         the printed passage says what the statement says about the concept it names
        partly      part of the statement, or the concept itself, goes beyond the passage
        no          the passage does not say it

Output exactly one line for every claim, no other text:
n|match|support            when match is exact and support is yes
n|match|support|note       otherwise; the note is at most 15 words
E|claims                   always the last line
"""


def pages_of(claim):
    found = re.findall(r"(?:HUM|PHYS)-\d\d-p\d{4}", claim["locator"])
    return list(dict.fromkeys(found)) or [claim["id"][len("ENRC-"):].rsplit("-", 1)[0]]


def batches(claims, size=PAGES_PER_CALL):
    """Claims in page order, packed so that one call shows at most `size` page images."""
    out, pages, rows = [], [], []
    for n, claim in sorted(enumerate(claims, 1), key=lambda x: (pages_of(x[1]), x[0])):
        new = [p for p in pages_of(claim) if p not in pages]
        if rows and len(pages) + len(new) > size:
            out.append((pages, rows))
            pages, rows, new = [], [], pages_of(claim)
        pages += new
        rows.append((n, claim))
    if rows:
        out.append((pages, rows))
    return out


def image(page_id):
    import fitz
    vol, page = qc.parse_page(page_id)
    data = fitz.open(qc.PDF_DIR / qc.PDFS[vol])[page - 1].get_pixmap(dpi=DPI).tobytes("png")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.standard_b64encode(data).decode("ascii")}}


def content(pages, rows):
    out = []
    for page in pages:
        out += [{"type": "text", "text": f"=== {page}"}, image(page)]
    text = "\n\n".join(f"{n}|{','.join(pages_of(c))}|{c['statement']}\nQUOTE:\n{c['quote']}" for n, c in rows)
    return out + [{"type": "text", "text": text}]


def parse(text, wanted):
    out = {}
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        row = re.sub(r"^(\d+)\|(?:HUM|PHYS)-[\w,-]+\|", r"\1|", row)  # some replies repeat the pages column
        parts = row.split("|", 3)
        if len(parts) < 3 or not parts[0].isdigit():
            continue
        n, match, support = int(parts[0]), parts[1].strip().lower(), parts[2].strip().lower()
        if n in wanted and n not in out and match in MATCH and support in SUPPORT:
            out[n] = {"match": match, "support": support, "note": parts[3] if len(parts) > 3 else ""}
    return out


def spent():
    path = api.st.OUT / "api-review" / "usage.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(LABEL))


def run(folder, calls, cap):
    claims = bc.load(folder / "claims.json")
    work = folder / "scan-check"
    work.mkdir(parents=True, exist_ok=True)
    import anthropic
    client, made = anthropic.Anthropic(), 0
    plan = batches(claims)
    for k, (pages, rows) in enumerate(plan, 1):
        target = work / f"batch-{k:02d}.out.txt"
        if target.exists():
            continue
        if calls is not None and made >= calls:
            break
        if spent() + MARGIN > cap:
            print(f"stopped before batch {k}: ${spent():.2f} spent, cap ${cap:.2f}")
            break
        api.call(client, api.SONNET, SYSTEM, content(pages, rows), target, f"{LABEL} {k:02d}", 12000,
                 output_config={"effort": "low"})
        made += 1
    done = len(list(work.glob("batch-*.out.txt")))
    print(f"{done} of {len(plan)} batches done, ${spent():.2f} spent")


def apply(folder):
    claims = bc.load(folder / "claims.json")
    results = {}
    for k, (_, rows) in enumerate(batches(claims), 1):
        reply = folder / "scan-check" / f"batch-{k:02d}.out.txt"
        if reply.exists():
            found = parse(reply.read_text(encoding="utf-8"), {n for n, _ in rows})
            results.update({c["id"]: found[n] for n, c in rows if n in found})
    path = bc.OUT / "claims-manifest.json"
    manifest = bc.load(path)
    verifications = []
    by_id = {c["id"]: c for c in claims}
    for entry in manifest["claims"]:
        result = results.get(entry["claim_id"])
        if not result:
            continue
        claim = by_id[entry["claim_id"]]
        if digest(encode(claim)) != entry["claim_sha256"]:
            raise SystemExit("claim changed since the manifest: " + claim["id"])
        entry["scan_check"] = {"match": result["match"], "support": result["support"]}
        flags = [f for f in entry["flags"] if f != "quote_needs_scan_transcript" and not f.startswith("scan_")]
        if result["match"] != "exact":
            flags.insert(0, "quote_needs_scan_transcript")
        if result["support"] != "yes":
            flags.append("scan_support_" + result["support"])
        entry["flags"] = flags
        if result["match"] == "exact" and result["support"] == "yes":
            verifications.append({"source_id": claim["source_id"], "pdf_page": claim["pdf_page"], "revision": None,
                                  "reviewer": "Claude Sonnet 5.5 scan check 2026-12-11 (not independent)",
                                  "status": "verified", "transcript": claim["quote"], "claim_id": claim["id"],
                                  "claim_sha256": entry["claim_sha256"],
                                  "fill_on_workspace": "revision from the atlas_ingest review queue"})
    rows = manifest["claims"]
    checked = [e for e in rows if "scan_check" in e]
    manifest["summary"].update(
        scan_checked=len(checked), excerpt_verifications=len(verifications),
        match=dict(sorted(Counter(e["scan_check"]["match"] for e in checked).items())),
        support=dict(sorted(Counter(e["scan_check"]["support"] for e in checked).items())),
        flags=dict(sorted(Counter(f for e in rows for f in e["flags"]).items())),
        scan_check_usd=round(spent(), 2))
    manifest["note"] = ("Claim text stays on the workspace (claims.json). Subject: nearest Core concept above the new "
                        "one. scan_check is a model reading of the page, not a scientific verdict; nothing is admitted.")
    bc.dump(path, manifest)
    bc.dump(folder / "verifications-draft.json", verifications)
    bc.dump(folder / "scan-check" / "results.json", results)
    print(manifest["summary"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run", "apply"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--calls", type=int)
    parser.add_argument("--cap", type=float, default=3.0)
    args = parser.parse_args(argv)
    if args.command == "run":
        run(args.folder, args.calls, args.cap)
    else:
        apply(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
