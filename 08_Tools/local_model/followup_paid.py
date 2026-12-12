"""Paid and network steps of the tables follow-up (ingest_followup.py): run on the workspace PC.

  python followup_paid.py external <dir>          # no model calls: fetch each reference page, check its quote verbatim
  python followup_paid.py scan <dir> [--cap 3]    # paid Sonnet: every drafted quote against its rendered scan page
  python followup_paid.py review <dir> [--cap 3]  # paid Sonnet: strict text review of what the scan check passed
  python followup_paid.py export <dir>           # no model calls: verdicts.json (parsed checks, no quotes or replies)
  python followup_paid.py status <dir>

Self-contained on purpose: it reads only <dir>/claims.json and <dir>/review-input.json (written by
`ingest_followup.py prepare`), the textbook PDFs and the ANTHROPIC_API_KEY environment variable, so it runs from the
workspace without the rest of the branch. Replies are saved before they are parsed and every call is logged to
<dir>/usage.jsonl; --cap is the total for this follow-up (scan + review), checked before each call. Resumable: a
batch whose reply exists is not sent again. Models: Sonnet only (no numbers are rechecked here; the table records'
numbers were checked by Haiku before). Claude reviews, not independent. Quotes and replies stay in <dir>.
"""
import argparse
import base64
import datetime
import hashlib
import html
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "01_Textbooks" / "OCR source set"
PDFS = {"HUM-01": "ภูมิศาสตร์มนุษย์ 1.pdf", "HUM-02": "ภูมิศาสตร์มนุษย์ 2.pdf", "HUM-03": "ภูมิศาสตร์มนุษย์ 3.pdf",
        "HUM-04": "ภูมิศาสตร์มนุษย์4.pdf", "PHYS-01": "ภูมิศาสตร์กายภาพ 1(1).pdf", "PHYS-02": "ภูมิศาสตร์กายภาพ 2(1).pdf",
        "PHYS-03": "ภูมิศาสตร์กายภาพ 3(1).pdf", "TECH-01": "ภูมิศาสตร์เทคนิค 1.pdf", "TECH-02": "ภูมิศาสตร์เทคนิค 2.pdf"}
SONNET = "claude-sonnet-5-5"
PRICES = {SONNET: (2.0, 10.0, 2.5, 0.10)}  # $/M input, output, cache write, cache read (as api_review.py)
DPI = 120
PAGES_PER_CALL = 10
REVIEW_BATCH = 40
MARGIN = 0.03  # reserved per call before the cap check (was 0.20: a small re-check could never start)

SCAN_SYSTEM = """You check machine-read quotations against scanned Thai textbook pages.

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

CONCEPT_SYSTEM = """You are the last check before records enter a geography knowledge base. Be strict: holding is cheap,
a wrong record is not.

Each record is "n|ancestors|English name|Thai name|type|statement", then the textbook quote in Thai. The ancestors
run from the top down; the concept must be a kind or a part of the last one (and so of those above it).

Hold a record if any of these fails, judged by established geography and earth science, not by the textbook:
science  the statement's factual content is wrong, outdated, overgeneralised or garbled
name     the English or Thai name is wrong, misspelled, or is not the name of a real concept
type     the type is clearly wrong (TYPES)
place    the concept is not a kind or part of its ancestors
scope    it is an exercise, an example or a one-off detail rather than a concept

A record marked [REFERENCE] gives as its statement a definition quoted from a reference work (shown after the quote);
its textbook quote only needs to name the concept. Judge the definition by established knowledge and check that the
textbook quote really names this concept; a concept that the textbook names only in an exercise is still in scope.

Output exactly one line per record, no other text:
n|OK                    everything holds
n|OK|ชื่อไทย              when the Thai name given is "?": the standard Thai academic term (hold with "name" if unsure)
n|HOLD|check|reason     check is science, name, type, place or scope; reason at most 20 words
E|records               always the last line
"""

EVIDENCE_SYSTEM = """You are the last check before textbook passages are attached as evidence to concepts that a geography
knowledge base already holds. Be strict: holding is cheap, a wrong attachment is not.

Each record is "n|ancestors > concept|Thai name|statement", then the textbook quote in Thai. The statement says what
the passage says; the concept and its place are already settled and are not judged here.

Hold a record if either fails, judged by established geography and earth science, not by the textbook:
science  the statement's factual content is wrong, outdated without a stated date, overgeneralised or garbled
about    the passage is not about this concept: a different subject, a passing mention, or a broader or unrelated
         table or figure filed under it

A statement that starts with "[NOT NAMED]" comes from a table or figure that does not print the concept's name: mark it
OK only if it really is evidence about that concept. Dated figures (a year is given) are not outdated by themselves.

Output exactly one line per record, no other text:
n|OK
n|HOLD|check|reason     check is science or about; reason at most 20 words
E|records               always the last line
"""


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


# ---------------------------------------------------------------- spend
def exported(folder):
    """verdicts.json written by `export`: the parsed checks without the model replies (moved off the PC that way)."""
    path = folder / "verdicts.json"
    return load(path) if path.exists() else None


def spent(folder):
    path = folder / "usage.jsonl"
    if not path.exists():
        return exported(folder)["usd"] if exported(folder) else 0.0
    return sum(json.loads(x)["usd"] for x in path.read_text(encoding="utf-8").splitlines() if x.strip())


def call(client, system, content, target, label, max_tokens, folder, effort):
    with client.messages.stream(
            model=SONNET, max_tokens=max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": content}], output_config={"effort": effort}) as stream:
        reply = stream.get_final_message()
    u = reply.usage
    usage = {"input": u.input_tokens, "output": u.output_tokens,
             "cache_write": u.cache_creation_input_tokens or 0, "cache_read": u.cache_read_input_tokens or 0}
    p = PRICES[SONNET]
    usd = round((usage["input"] * p[0] + usage["output"] * p[1] + usage["cache_write"] * p[2]
                 + usage["cache_read"] * p[3]) / 1e6, 5)
    with (folder / "usage.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "call": label,
                            "model": SONNET, "stop_reason": reply.stop_reason, "usd": usd, **usage}) + "\n")
    print(f"{label}: {usage} ${usd:.4f} stop={reply.stop_reason}")
    text = "".join(b.text for b in reply.content if b.type == "text")
    if reply.stop_reason != "end_turn":
        target.with_name(target.name + ".incomplete").write_text(text, encoding="utf-8")
        raise SystemExit(f"{label} stopped with {reply.stop_reason}; reply saved as .incomplete, not applied")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(x for x in text.splitlines() if not x.startswith("```")).strip() + "\n", encoding="utf-8")


def guard(folder, cap):
    if spent(folder) + MARGIN > cap:
        raise SystemExit(f"stopped: ${spent(folder):.2f} spent, cap ${cap:.2f}")


# ---------------------------------------------------------------- scan check
def pages_of(claim):
    found = re.findall(r"(?:HUM|PHYS|TECH)-\d\d-p\d{4}", claim["locator"])
    return list(dict.fromkeys(found))


def scan_batches(claims, size=PAGES_PER_CALL):
    """Claims in page order, packed so that one call shows at most `size` page images. Deterministic."""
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
    vol, page = page_id.rsplit("-p", 1)
    data = fitz.open(PDF_DIR / PDFS[vol])[int(page) - 1].get_pixmap(dpi=DPI).tobytes("png")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.standard_b64encode(data).decode("ascii")}}


def scan_content(pages, rows):
    out = []
    for page in pages:
        out += [{"type": "text", "text": f"=== {page}"}, image(page)]
    text = "\n\n".join(f"{n}|{','.join(pages_of(c))}|{c['statement']}\nQUOTE:\n{c['quote']}" for n, c in rows)
    return out + [{"type": "text", "text": text}]


def parse_scan(text, wanted):
    out = {}
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        row = re.sub(r"^(\d+)\|(?:HUM|PHYS|TECH)-[\w,-]+\|", r"\1|", row)
        parts = row.split("|", 3)
        if len(parts) < 3 or not parts[0].isdigit():
            continue
        n, match, support = int(parts[0]), parts[1].strip().lower(), parts[2].strip().lower()
        if n in wanted and n not in out and match in ("exact", "minor", "differs", "missing", "unreadable") \
                and support in ("yes", "partly", "no"):
            out[n] = {"match": match, "support": support, "note": parts[3].strip() if len(parts) > 3 else ""}
    return out


def scan_results(folder):
    if not (folder / "scan-check").exists() and exported(folder):
        return exported(folder)["scan"]
    claims = load(folder / "claims.json")
    out = {}
    for k, (_, rows) in enumerate(scan_batches(claims), 1):
        reply = folder / "scan-check" / f"batch-{k:03d}.out.txt"
        if reply.exists():
            found = parse_scan(reply.read_text(encoding="utf-8"), {n for n, _ in rows})
            out.update({c["id"]: found[n] for n, c in rows if n in found})
    return out


def scan(folder, cap):
    import anthropic
    client = anthropic.Anthropic()
    plan = scan_batches(load(folder / "claims.json"))
    for k, (pages, rows) in enumerate(plan, 1):
        target = folder / "scan-check" / f"batch-{k:03d}.out.txt"
        if target.exists():
            continue
        guard(folder, cap)
        call(client, SCAN_SYSTEM, scan_content(pages, rows), target, f"followup-scan {k:03d}", 12000, folder, "low")
    print(f"{sum(1 for k in range(1, len(plan) + 1) if (folder / 'scan-check' / f'batch-{k:03d}.out.txt').exists())}"
          f" of {len(plan)} scan batches done, ${spent(folder):.2f} spent")


# ---------------------------------------------------------------- review
def passed_scan(folder):
    return {i for i, r in scan_results(folder).items() if r["match"] == "exact" and r["support"] == "yes"}


def review_batches(folder):
    """{"concept": [...], "evidence": [...]}: review-input rows whose claim passed the scan check, in batches."""
    ok, rows = passed_scan(folder), load(folder / "review-input.json")
    out = {}
    for kind in ("concept", "evidence"):
        chosen = [r for r in rows if r["kind"] == kind and r["claim_id"] in ok]
        out[kind] = [list(enumerate(chosen[i:i + REVIEW_BATCH], 1)) for i in range(0, len(chosen), REVIEW_BATCH)]
    return out


def review_text(kind, batch):
    out = []
    for n, r in batch:
        if kind == "concept":
            mark = "[REFERENCE] " if r.get("reference") else ""
            line = f"{n}|{r['path']}|{r['en']}|{r['th'] or '?'}|{r['type']}|{mark}{r['statement']}\n{r['quote']}"
            if r.get("reference"):
                line += "\nREFERENCE: " + r["reference"]
        else:
            line = f"{n}|{r['path']}|{r['th'] or '?'}|{r['statement']}\n{r['quote']}"
        out.append(line)
    return "\n\n".join(out)


def parse_review(text, wanted):
    out = {}
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        parts = row.split("|", 3)
        if len(parts) < 2 or not parts[0].isdigit() or int(parts[0]) not in wanted or int(parts[0]) in out:
            continue
        if parts[1] == "OK":
            out[int(parts[0])] = {"result": "ok", "th": parts[2].strip() if len(parts) > 2 else ""}
        elif parts[1] == "HOLD" and len(parts) > 2:
            out[int(parts[0])] = {"result": "hold", "check": parts[2].strip(), "reason": parts[3].strip() if len(parts) > 3 else ""}
    return out


def review_results(folder):
    if not (folder / "review").exists() and exported(folder):
        return exported(folder)["review"]
    out = {}
    for kind, batches in review_batches(folder).items():
        for k, batch in enumerate(batches, 1):
            reply = folder / "review" / f"{kind}-{k:02d}.out.txt"
            found = parse_review(reply.read_text(encoding="utf-8"), {n for n, _ in batch}) if reply.exists() else {}
            for n, r in batch:
                out[r["claim_id"]] = found.get(n, {"result": "unchecked"})
    return out


def review(folder, cap, types):
    import anthropic
    client = anthropic.Anthropic()
    for kind, batches in review_batches(folder).items():
        system = CONCEPT_SYSTEM.replace("TYPES", types) if kind == "concept" else EVIDENCE_SYSTEM
        for k, batch in enumerate(batches, 1):
            target = folder / "review" / f"{kind}-{k:02d}.out.txt"
            if target.exists():
                continue
            guard(folder, cap)
            call(client, system, review_text(kind, batch), target, f"followup-review {kind} {k:02d}", 16000, folder,
                 "medium")
    print(f"review done, ${spent(folder):.2f} spent")


# ---------------------------------------------------------------- external references
def norm(text):
    text = unicodedata.normalize("NFKC", html.unescape(text))
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                                         "–": "-", "—": "-", "‐": "-", "‑": "-", "\xa0": " "}))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r" ([;:,.)!?])", r"\1", re.sub(r"\( ", "(", text))  # tag stripping leaves "word ;" around links
    return text.casefold()


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return re.sub(r"(?s)<[^>]+>", " ", raw)


def fetch(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/124.0 Safari/537.36", "Accept-Language": "en"})
    with urllib.request.urlopen(request, timeout=60) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def external(folder, opener=fetch):
    """One row per (concept, source): verified only if the quote occurs verbatim (after normalising case, spaces,
    quote marks and dashes) in the fetched page text."""
    rows, cache = [], {}
    for r in load(folder / "review-input.json"):
        for s in r.get("sources", []):
            if s["url"] not in cache:
                try:
                    cache[s["url"]] = ("ok", norm(page_text(opener(s["url"]))))
                except Exception as error:  # noqa: BLE001 - any failure leaves the source unverified
                    cache[s["url"]] = ("fetch_error", repr(error)[:200])
            state, text = cache[s["url"]]
            found = state == "ok" and norm(s["quote"]) in text
            rows.append({"ref": r["ref"], "url": s["url"], "locator": s["locator"],
                         "quote_sha256": hashlib.sha256(norm(s["quote"]).encode("utf-8")).hexdigest(),
                         "status": "verified" if found else ("quote_not_found" if state == "ok" else state),
                         "detail": "" if state == "ok" else text,
                         "checked": datetime.date.today().isoformat()})
    dump(folder / "external-check.json", rows)
    for row in rows:
        print(row["ref"], row["status"], row["url"])
    return rows


def export(folder):
    """verdicts.json: per claim id the parsed scan row (note cut to 160 characters) and review row, plus the spend.
    It carries no quote and no model reply, so it can leave the workspace; `ingest_followup.py` reads it."""
    scans = {i: {**r, "note": r.get("note", "")[:160]} for i, r in scan_results(folder).items()}
    value = {"schema": 1, "claims": len(load(folder / "claims.json")), "scan": scans,
             "review": review_results(folder) if (folder / "review").exists() else {}, "usd": round(spent(folder), 4)}
    dump(folder / "verdicts.json", value)
    print(f"verdicts.json: {len(scans)} scan rows, {len(value['review'])} review rows, ${value['usd']:.3f}")


def status(folder):
    scans = scan_results(folder)
    reviews = review_results(folder) if (folder / "review").exists() else {}
    print(json.dumps({"claims": len(load(folder / "claims.json")), "scan_checked": len(scans),
                      "scan_passed": sum(r["match"] == "exact" and r["support"] == "yes" for r in scans.values()),
                      "reviewed": sum(r["result"] != "unchecked" for r in reviews.values()),
                      "review_ok": sum(r["result"] == "ok" for r in reviews.values()),
                      "usd": round(spent(folder), 3)}, indent=1))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("external", "scan", "review", "export", "status"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cap", type=float, default=3.0)
    args = parser.parse_args(argv)
    if args.command == "external":
        external(args.folder)
    elif args.command == "scan":
        scan(args.folder, args.cap)
    elif args.command == "review":
        review(args.folder, args.cap, load(args.folder / "review-input-types.json"))
    elif args.command == "export":
        export(args.folder)
    else:
        status(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
