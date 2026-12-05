"""Deterministic merge of the PaddleOCR and Tesseract readings of one page, by page coordinates.

Tesseract text lines are the spine and keep Tesseract's own reading order. Each Paddle detection box
joins the Tesseract line that covers it, and boxes no Tesseract line covers are inserted by page
position, so text one engine dropped survives. The stronger reading is chosen per segment. Both
originals, both confidences and every decision stay in the record. A merged transcript is still
unverified OCR. Standard library only.
"""
from difflib import SequenceMatcher
import csv
import io
import json
import re
import unicodedata

VERSION = "merge-3"
THAI = r"\u0e01-\u0e5b"
MARKS = "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d\u0e4e"
# Tesseract gets a head start on long Thai lines, where the Paddle recognizer collapses. Checked on
# the development half of the benchmark pages only.
THAI_LONG_BONUS = 0.12
LATIN_BONUS = 0.04


def clean(text):
    """NFC, one sara am spelling, single spaces. Characters are never guessed."""
    text = unicodedata.normalize("NFC", text or "").replace("\u0e4d\u0e32", "\u0e33")
    text = re.sub(f"\u0e4d([\u0e48-\u0e4b])\u0e32", "\\1\u0e33", text)
    return re.sub(r"\s+", " ", text).strip()


def squash(text):
    return re.sub(r"\s+", "", clean(text)).casefold()


def similarity(a, b):
    a, b = squash(a), squash(b)
    if not a and not b:
        return 1.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def orphan_marks(text):
    """Thai combining marks that sit on nothing a Thai mark can sit on."""
    return len(re.findall(f"(?:^|[^{THAI}])[{MARKS}]", text))


def mixed_tokens(text):
    """Latin words contaminated with Thai letters (a typical Thai-model failure)."""
    return [t for t in re.findall(f"[A-Za-z{THAI}]+", text)
            if re.search(f"[A-Za-z][{THAI}]{{1,4}}[A-Za-z]|^[{THAI}]{{1,3}}[a-z]{{3,}}|[a-z]{{3,}}[{THAI}]{{1,3}}$", t)]


def numbers(text):
    return re.findall(r"\d+(?:[.,]\d+)*", text.translate(str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")))


def latin_words(text):
    return [w.casefold() for w in re.findall(r"[A-Za-z]{3,}", text)]


def strength(text, confidence, longest, engine):
    letters = len(squash(text))
    if not letters:
        return -1.0
    score = confidence
    score -= 1.5 * (orphan_marks(text) + len(mixed_tokens(text))) / max(letters / 10, 1)
    # a reading much shorter than the other has usually lost characters
    score -= 0.5 * max(0.0, 0.85 - letters / max(longest, 1))
    single = len(re.findall(r"(?:^| )\S(?= |$)", text))
    score -= 0.04 * min(single, 8) if single > 2 else 0
    if engine == "tesseract" and len(re.findall(f"[{THAI}]", text)) >= 20:
        score += THAI_LONG_BONUS
    if engine == "tesseract" and latin_words(text) and not mixed_tokens(text):
        score += LATIN_BONUS
    return score


def paddle_segments(payload):
    res = payload["res"]
    return [{"box": [int(v) for v in box], "text": clean(text), "conf": round(float(score), 3)}
            for text, score, box in zip(res["rec_texts"], res["rec_scores"], res["rec_boxes"])]


def tesseract_words(tsv):
    rows = csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE)
    words = []
    for row in rows:
        if row["level"] != "5" or not (row["text"] or "").strip():
            continue
        x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        words.append({"line": (int(row["block_num"]), int(row["par_num"]), int(row["line_num"])),
                      "box": [x, y, x + w, y + h], "text": row["text"], "conf": max(float(row["conf"]), 0) / 100})
    return words


def join_words(words):
    """Rebuild text from Tesseract glyphs. Order inside a Tesseract line is its own (Thai marks share
    their consonant's x position, so sorting by coordinate scrambles them); separate Tesseract lines
    are ordered top to bottom. A space is a horizontal gap wide against the glyph height."""
    if not words:
        return "", 0.0
    heights = sorted(w["box"][3] - w["box"][1] for w in words)
    body = heights[len(heights) // 2]
    lines = {}
    for word in words:
        lines.setdefault(word["line"], []).append(word)

    def position(group):
        centres = sorted((w["box"][1] + w["box"][3]) / 2 for w in group)
        return round(centres[len(centres) // 2] / max(body * 1.5, 1)), min(w["box"][0] for w in group)

    pieces = []
    for group in sorted(lines.values(), key=position):
        right = None
        if pieces:
            pieces.append(" ")
        for word in group:
            if right is not None and word["box"][0] - right > 0.3 * body:
                pieces.append(" ")
            pieces.append(word["text"])
            right = max(word["box"][2], right or 0)
    weight = sum(len(w["text"]) for w in words)
    return clean("".join(pieces)), round(sum(w["conf"] * len(w["text"]) for w in words) / weight, 3)


def overlap_share(inner, outer):
    width = min(inner[2], outer[2]) - max(inner[0], outer[0])
    height = min(inner[3], outer[3]) - max(inner[1], outer[1])
    if width <= 0 or height <= 0:
        return 0.0
    return width * height / max((inner[2] - inner[0]) * (inner[3] - inner[1]), 1)


def union(boxes):
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def repair_latin(chosen, other):
    """Swap a contaminated Latin token for the other engine's clean token when they clearly match."""
    repairs = []
    candidates = re.findall(r"[A-Za-z]{3,}", other)
    for token in mixed_tokens(chosen):
        skeleton = re.sub(f"[{THAI}]", "?", token).casefold()
        scored = sorted(((SequenceMatcher(None, skeleton, c.casefold(), autojunk=False).ratio(), c) for c in candidates
                         if abs(len(c) - len(token)) <= 2), reverse=True)
        if scored and scored[0][0] >= 0.7:
            chosen = chosen.replace(token, scored[0][1], 1)
            repairs.append([token, scored[0][1]])
    return chosen, repairs


def tesseract_lines(tsv):
    grouped = {}
    for word in tesseract_words(tsv):
        grouped.setdefault(word["line"], []).append(word)
    lines = []
    for words in grouped.values():
        text_, conf = join_words(words)
        lines.append({"box": union([w["box"] for w in words]), "text": text_, "conf": conf})
    return lines


def attach(lines, paddle):
    """Each Paddle box joins the Tesseract line covering most of it."""
    attached, alone = [[] for _ in lines], []
    for p in paddle:
        best, score = None, 0.0
        for index, line in enumerate(lines):
            left, top, right, bottom = line["box"]
            share = overlap_share(p["box"], [left - 12, top - 8, right + 12, bottom + 8])
            if share > score:
                best, score = index, share
        if best is not None and score >= 0.45:
            attached[best].append(p)
        else:
            alone.append(p)
    return attached, alone


def combine(parts):
    parts = sorted(parts, key=lambda p: p["box"][0])
    weights = [max(len(p["text"]), 1) for p in parts]
    return {"box": union([p["box"] for p in parts]), "text": " ".join(p["text"] for p in parts),
            "conf": round(sum(p["conf"] * w for p, w in zip(parts, weights)) / sum(weights), 3)}


def insert(ordered, item):
    """Place a Paddle-only segment below the nearest segment above it in the same columns, but never
    between lines of one paragraph, so it cannot split a sentence."""
    centre = (item["box"][1] + item["box"][3]) / 2
    best = None
    for index, other in enumerate(ordered):
        if (other["box"][1] + other["box"][3]) / 2 <= centre and \
                min(item["box"][2], other["box"][2]) > max(item["box"][0], other["box"][0]):
            best = index
    if best is None:
        ordered.append(item)
        return
    while best + 1 < len(ordered) and ordered[best + 1]["box"][1] - ordered[best]["box"][3] < 12:
        best += 1
    ordered.insert(best + 1, item)


def respace(chosen, other):
    """Drop a space between two Thai characters when the other reading has the same two characters
    touching. Only whitespace changes; Tesseract splits Thai words where Paddle usually does not."""
    if not other or " " not in chosen:
        return chosen
    a = [c for c in chosen if c != " "]
    b = [c for c in other if c != " "]
    spaced, position = set(), 0
    for c in other:
        if c == " ":
            spaced.add(position)
        else:
            position += 1
    joined = set()
    for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(1, block.size):
            i = block.a + k
            if block.b + k not in spaced and re.match(f"[{THAI}]", a[i]) and re.match(f"[{THAI}]", a[i - 1]):
                joined.add(i)
    result, position = [], 0
    for c in chosen:
        if c == " ":
            if position not in joined:
                result.append(c)
        else:
            result.append(c)
            position += 1
    return "".join(result)


def segment(box, p, t):
    ptext, pconf = (p["text"], p["conf"]) if p else ("", None)
    ttext, tconf = t if t else ("", None)
    longest = max(len(squash(ptext)), len(squash(ttext)))
    ps = strength(ptext, pconf or 0, longest, "paddle")
    ts = strength(ttext, tconf or 0, longest, "tesseract")
    engine = "tesseract" if ts > ps else "paddle"
    text, other = (ttext, ptext) if engine == "tesseract" else (ptext, ttext)
    text, repairs = repair_latin(text, other)
    text = respace(text, other)
    agree = similarity(ptext, ttext) if ptext and ttext else None
    flags = []
    if not ptext:
        flags.append("paddle_omitted")
    if not ttext:
        flags.append("tesseract_omitted")
    if agree is not None and agree < 0.9:
        flags.append("disagreement")
    if ptext and ttext and numbers(ptext) != numbers(ttext):
        flags.append("numbers_differ")
    elif numbers(text) and (not ptext or not ttext):
        flags.append("numbers_single_engine")
    if re.search(r"[=±×÷√∑≤≥°λρμ^]|\d\s*[x/]\s*\d", ptext + " " + ttext):
        flags.append("math_or_unit_symbols")
    if mixed_tokens(text) or orphan_marks(text):
        flags.append("suspect_characters")
    if repairs:
        flags.append("latin_repaired")
    confidence = tconf if engine == "tesseract" else pconf
    letters = len(re.findall(f"[A-Za-z0-9{THAI}]", text))
    debris = (letters < 2 and not numbers(text)) or ((confidence or 0) < 0.45 and (agree or 0) < 0.5 and letters < 12) \
        or (not ptext and (confidence or 0) < 0.6 and letters < 8)
    if debris:
        flags.append("debris")
    elif (confidence or 0) < 0.6:
        flags.append("low_confidence")
    return {"box": box, "text": text, "engine": engine, "agreement": None if agree is None else round(agree, 3),
            "paddle": ptext or None, "paddle_conf": pconf, "tesseract": ttext or None, "tesseract_conf": tconf,
            "flags": flags, "repairs": repairs}


def merge(paddle_payload, tsv):
    lines = tesseract_lines(tsv)
    attached, alone = attach(lines, paddle_segments(paddle_payload))
    segments = [segment(line["box"], combine(parts) if parts else None, (line["text"], line["conf"]))
                for line, parts in zip(lines, attached)]
    for p in sorted(alone, key=lambda p: (p["box"][1] + p["box"][3], p["box"][0])):
        insert(segments, segment(p["box"], p, None))
    result = []
    for item in segments:
        kept = "debris" not in item["flags"]
        result.append({"n": len(result) + 1, "box": item["box"], "text": item["text"] if kept else "",
                       "flags": item["flags"], "segments": [item]})
    return {"version": VERSION, "status": "merged_ocr_unverified", "lines": result}


def merge_page(folder):
    return merge(json.loads((folder / "paddle.json").read_text(encoding="utf-8-sig")),
                 (folder / "tesseract.tsv").read_text(encoding="utf-8-sig"))


def text(transcript):
    return "\n".join(line["text"] for line in transcript["lines"] if line["text"])


def distance(pattern, text_):
    """Smallest edit distance between pattern and any substring of text (Myers bit-parallel)."""
    m = len(pattern)
    if not m:
        return 0
    peq = {}
    for i, c in enumerate(pattern):
        peq[c] = peq.get(c, 0) | (1 << i)
    mask, high = (1 << m) - 1, 1 << (m - 1)
    pv, mv, score = mask, 0, m
    best = m
    for c in text_:
        eq = peq.get(c, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask)
        mh = pv & xh
        if ph & high:
            score += 1
        elif mh & high:
            score -= 1
        ph = (ph << 1) & mask
        mh = (mh << 1) & mask
        pv = mh | (~(xv | ph) & mask)
        mv = ph & xv
        best = min(best, score)
    return best
