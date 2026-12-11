"""Local quote check: does a stored quote appear on its textbook scan page?

A local OCR model (Ollama) transcribes the scan page once (cached); Python then
aligns the quote against that text and checks every number in the quote.
Verdicts: supported / unsupported / unclear. This is a transcription match only.
It never judges scientific correctness, gloss meaning, or ontology.

Usage:
  python quote_check.py check --page HUM-02-p0011 --quote "..."
  python quote_check.py batch --in claims.json --out results.json
     (claims.json: list of {"id", "page" or "item_id", "quote"})
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import unicodedata
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "01_Textbooks" / "OCR source set"
CACHE = Path(__file__).resolve().parent / "cache"
OLLAMA = "http://127.0.0.1:11434/api/generate"
MODEL = "scb10x/typhoon-ocr1.5-3b"
DPI = 150
PDFS = {
    "HUM-01": "ภูมิศาสตร์มนุษย์ 1.pdf",
    "HUM-02": "ภูมิศาสตร์มนุษย์ 2.pdf",
    "HUM-03": "ภูมิศาสตร์มนุษย์ 3.pdf",
    "HUM-04": "ภูมิศาสตร์มนุษย์4.pdf",
    "PHYS-01": "ภูมิศาสตร์กายภาพ 1(1).pdf",
    "PHYS-02": "ภูมิศาสตร์กายภาพ 2(1).pdf",
    "PHYS-03": "ภูมิศาสตร์กายภาพ 3(1).pdf",
    "TECH-01": "ภูมิศาสตร์เทคนิค 1.pdf",
    "TECH-02": "ภูมิศาสตร์เทคนิค 2.pdf",
}
PROMPT = ("Extract all text from this textbook page in reading order. "
          "Return plain text only, no commentary.")
SUPPORTED, UNSUPPORTED = 0.85, 0.60  # thresholds on aligned similarity
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
PAGE_RE = re.compile(r"^([A-Z]+-\d{2})-p(\d{4})")


def parse_page(ref: str) -> tuple[str, int]:
    m = PAGE_RE.match(ref)
    if not m:
        raise ValueError(f"bad page ref {ref!r} (want e.g. HUM-02-p0011)")
    return m.group(1), int(m.group(2))


def render(vol: str, page: int, part: str = "") -> bytes:
    import fitz  # PyMuPDF, in 02_OCR/work/venv
    doc = fitz.open(PDF_DIR / PDFS[vol])
    pg = doc[page - 1]
    clip = None
    if part:  # top/bottom half with 8% overlap, for pages where full-page OCR derails
        r = pg.rect
        clip = fitz.Rect(r.x0, r.y0, r.x1, r.y0 + r.height * 0.54) if part == "a" else \
            fitz.Rect(r.x0, r.y0 + r.height * 0.46, r.x1, r.y1)
    return pg.get_pixmap(dpi=DPI, clip=clip).tobytes("png")


def ocr_page(vol: str, page: int, model: str = MODEL, part: str = "") -> str:
    key = f"{vol}-p{page:04d}{part}.{hashlib.sha1(model.encode()).hexdigest()[:8]}.txt"
    hit = CACHE / key
    if hit.exists():
        return hit.read_text(encoding="utf-8")
    body = json.dumps({
        "model": model, "prompt": PROMPT, "stream": False,
        "images": [base64.b64encode(render(vol, page, part)).decode()],
        # num_predict caps runaway map/legend descriptions seen on figure-heavy pages
        "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 4096, "repeat_penalty": 1.1},
    }).encode()
    req = urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        text = json.load(r)["response"]
    CACHE.mkdir(exist_ok=True)
    hit.write_text(text, encoding="utf-8")
    return text


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s).translate(THAI_DIGITS).lower()
    s = re.sub(r"<[^>]+>", "", s)  # html/markdown tags from OCR output
    return "".join(ch for ch in s if ch.isalnum() or unicodedata.category(ch).startswith("M"))


def numbers(s: str) -> list[str]:
    return re.findall(r"\d+(?:[.,]\d+)?", unicodedata.normalize("NFC", s).translate(THAI_DIGITS))


_LETTER = re.compile(r"[ก-ฮะ-ฺA-Za-z]")
_KEEP1 = set("ๆฯณ")  # one-character Thai words that are printed text


def clean_quote(quote: str) -> tuple[str, int]:
    """Drop OCR noise from a stored merged-OCR quote before matching (deterministic; the scan text is untouched).

    Noise: (1) a line whose tokens are all at most 2 characters, or whose letters are under half its characters;
    (2) a line's last token when it is at most 2 characters (margin marks such as '9', 'ซ', 'น');
    (3) a lone Latin letter or a lone Thai consonant (not ๆ ฯ ณ) inside a line. Digits inside a line are kept, so a
    changed number in real text is still caught. Returns the cleaned quote and the number of dropped tokens.
    """
    out, dropped = [], 0
    for line in quote.splitlines():
        toks = line.split()
        if not toks:
            continue
        chars = re.sub(r"[0-9.,\-/()%:]", "", "".join(toks))  # digits do not count against a line: table rows stay
        if all(len(t) <= 2 for t in toks) or len(_LETTER.findall(chars)) < len(chars) / 2:
            dropped += len(toks)
            continue
        if len(toks) > 1 and len(toks[-1]) <= 2:
            toks, dropped = toks[:-1], dropped + 1
        kept = [t for t in toks if not (len(t) == 1 and t not in _KEEP1 and _LETTER.fullmatch(t))]
        dropped += len(toks) - len(kept)
        out.append(" ".join(kept))
    return "\n".join(out), dropped


def align(quote: str, page: str) -> float:
    """Best similarity of the quote to any window of the page text."""
    q, p = norm(quote), norm(page)
    if not q:
        return 0.0
    if q in p:
        return 1.0
    w = max(len(q), 1)
    step = max(w // 4, 1)
    best = 0.0
    for i in range(0, max(len(p) - w, 0) + 1, step):
        win = p[max(i - w // 10, 0): i + w + w // 10]
        sm = SequenceMatcher(None, q, win, autojunk=False)
        if sm.quick_ratio() <= best:
            continue
        best = max(best, sm.ratio())
    return round(best, 3)


def check(page_ref: str, quote: str, model: str = MODEL) -> dict:
    vol, page = parse_page(page_ref)
    quote, dropped = clean_quote(quote)
    text = ocr_page(vol, page, model)
    score = align(quote, text)
    passes = "full"
    if score < SUPPORTED:  # second pass: OCR the page in halves, keep the better reading
        halves = ocr_page(vol, page, model, "a") + "\n" + ocr_page(vol, page, model, "b")
        s2 = align(quote, halves)
        if s2 > score:
            score, passes = s2, "halves"
        text = text + "\n" + halves  # numbers may be read in either pass
    page_nums = set(numbers(text))
    missing = [n for n in numbers(quote) if n not in page_nums]
    if score >= SUPPORTED and not missing:
        verdict = "supported"
    elif score < UNSUPPORTED:
        verdict = "unsupported"
    else:
        verdict = "unclear"
    return {"page": f"{vol}-p{page:04d}", "verdict": verdict, "similarity": score,
            "missing_numbers": missing, "ocr_pass": passes, "noise_tokens_dropped": dropped, "model": model}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("--page", required=True); c.add_argument("--quote", required=True)
    b = sub.add_parser("batch"); b.add_argument("--in", dest="inp", required=True); b.add_argument("--out", required=True)
    for p in (c, b):
        p.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        print(json.dumps(check(a.page, a.quote, a.model), ensure_ascii=False, indent=1))
        return 0
    rows = json.loads(Path(a.inp).read_text(encoding="utf-8"))
    out = []
    for r in rows:
        res = check(r.get("page") or r["item_id"], r["quote"], a.model)
        out.append({"id": r.get("id") or r.get("claim_id"), **res})
        print(out[-1]["id"], res["verdict"], res["similarity"], file=sys.stderr)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
