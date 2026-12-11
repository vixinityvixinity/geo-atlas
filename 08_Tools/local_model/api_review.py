"""Review staged prose chunks with direct Anthropic API calls, no agent session. Staging only.

  python api_review.py dry-run                 # token and cost estimate per chunk, no API, no key
  python api_review.py check-filter            # score the non-content filter against chunk 01's review
  python api_review.py run 02                  # one chunk: one Sonnet review, then Haiku number check

Needs ANTHROPIC_API_KEY in the environment and `pip install anthropic` for `run` only.
Per chunk in prose/chunk-NN/review/: NN.api.txt (payload), NN.api.map.json, NN.compact.out.txt (Sonnet),
NN.numbers.K.out.txt (Haiku), NN.decisions.json and NN.reviewed.json (by record ID).
Resumable: a saved reply is never requested again; a chunk with NN.decisions.json and no pending number
check is skipped. Every call is logged to api-review/usage.jsonl. No IDs, no Core writes, nothing verified.
"""
from __future__ import annotations

import base64
import datetime
import json
import re
import struct
import sys
from collections import Counter

import compact_review as cr
import stage_candidates as st
from extract_local import extract, qc

SONNET = "claude-sonnet-5-5"
HAIKU = "claude-haiku-5-5"
# USD per million tokens: input, output, cache write, cache read. Haiku rates are for prompts up to 100K.
PRICES = {SONNET: (2.0, 10.0, 2.5, 0.10), HAIKU: (0.10, 0.50, 0.125, 0.01)}
CHARS_PER_TOKEN = 1.46  # chunk 01: a 70,285-character Thai-heavy payload was about 48k tokens
OUTPUT_GUESS = 14000   # chunk 01 wrote about 9k of decisions; the rest allows for thinking
PAGES_PER_CALL = 20

REVIEW_SYSTEM = """You review candidate records extracted by a small local model from Thai geography textbooks.

The payload is grouped by page. Lines "n:text" are that page's OCR. After "--" come the page's records:
*n lines type [N=has number, S=source-only]|English gloss|English term / Thai term

For each record, check the gloss and terms against the cited lines. Judge fidelity to the page only.
Do not research, do not use outside knowledge to improve a claim, and do not correct the textbook.

Look for these faults, which this extraction really has:
- the gloss states something the cited lines do not say: an added clause, cause, adjective or example
- a wrong name, title, place or number, or a misread word
- items missing from a list that the gloss presents as complete
- units or columns swapped
- a citation too short to carry the gloss, although the page supports it (widen the cited lines)
- a definition the model wrote itself for a bare term or heading
- content that is not geography: front matter, committee lists, index entries, headers, references,
  quiz answers, pointers to a table or figure

List exceptions only. A record you do not list is accepted. Output only these lines, no other text:
F|n|g=new gloss|l=4-7|en=term|th=term|s=1    fix; give only the fields that change (l = cited lines,
                                             one range on the same page; s=1 = also source record only)
R|n|reason    reject: not content, or the gloss cannot be repaired from the page
S|n|reason    source record only: faithful to the page, but the claim itself is doubtful or wrong
N|n|reason    needs the scan: the OCR is too damaged to decide
E|review      always the last line

Use each record number at most once. Never use the character | inside a gloss, term or reason.
Keep reasons under twelve words. Write glosses in plain English.
A gloss states the textbook's claim itself. Never write about the page, the OCR or your review inside a gloss.

Example of a complete reply for a payload in which records 4, 9, 12 and 30 have faults and all others are
faithful:
F|4|l=11-14
F|9|g=Delta soils are fertile because rivers deposit fine sediment there.|th=
R|12|index entry; the definition is not on the page
S|30|page says forests cover half the country, doubtful
E|review
An empty value, as in th= above, removes that term. A reply with no faults is the single line E|review.
When unsure whether a difference matters, prefer the smallest fix that makes the gloss say only what the
cited lines say. Do not rewrite a faithful gloss for style.
"""

NUMBER_SYSTEM = """You check numbers in textbook records against scanned Thai textbook pages.

Each image is preceded by its page id. Under it are records "*n|gloss". For each record, find every number,
year, percentage, quantity and unit the gloss states and compare it with the scan. Thai years may be given
in the Buddhist Era (B.E. = C.E. + 543); an exact conversion matches. Check the numbers only, not the wording.
Read the scan itself. Never fill in a value you cannot read.

Output exactly one line for every record, no other text:
OK|n                          every number matches the scan
X|n|what the scan shows       a number or unit differs or is not on the page
U|n|why                       the scan cannot be read well enough to decide
E|numbers                     always the last line
"""

# ---- non-content filter -------------------------------------------------------------------------------
FRONT = re.compile("เจ้าฟ้ากัลยาณิ|คณะกรรมการ|คณะผู้เขียน")
INDEX_HEAD = re.compile(r"^#*\s*(ดัชนี|index\b)", re.I)
INDEX_ENTRY = re.compile(r"\([A-Za-z][^()]*\)\s*[\d,\s–-]*$")
REFERENCES = re.compile("เอกสารและสิ่งอ้างอิง|เอกสารอ้างอิง|บรรณานุกรม")
ANSWERS = re.compile("เฉลย")
NUMBERED = re.compile(r"^\s*\(?\d{1,2}\\?[.)]")
RUNNING = re.compile(r"^\d*\s*โครงการตำราวิทยาศาสตร์และคณิตศาสตร์มูลนิธิ\s*สอวน\.?\s*\d*$")


def page_kind(lines):
    """lines: {n: text}. Returns (kind, first line number it applies from) or (None, None)."""
    rows = sorted(lines.items())
    head = rows[:5]
    if any(INDEX_HEAD.match(t) for _, t in head[:3]):
        return "index", rows[0][0]
    if len(rows) >= 8 and sum(bool(INDEX_ENTRY.search(t)) and len(t) <= 90 for _, t in rows) >= 0.7 * len(rows):
        return "index", rows[0][0]
    # Only the title area: the preface and body text also name the committee and the patron.
    if any(FRONT.search(t) for _, t in head[:2]):
        return "front_matter", rows[0][0]
    for n, text in rows:
        if REFERENCES.search(text) and len(text) <= 60:
            return "references", n
    for n, text in head[:3]:
        if ANSWERS.search(text) and len(text) <= 60:
            return "answer_key", n
    return None, None


def noncontent(item, lines):
    """Reason to leave the record out of the payload, or None."""
    source = [t.strip() for t in item["source_text"].split("\n") if t.strip()]
    if source and all(RUNNING.match(t) for t in source):
        return "running_header"
    if not lines:
        return None
    kind, start = page_kind(lines)
    cited = cr.cited(item)
    page = int(item["page_id"].rsplit("p", 1)[1])
    if kind == "front_matter" and page > 15:
        return None
    if kind == "index":
        return kind
    if kind and cited and min(cited) >= start:
        if kind == "answer_key" and not (source and NUMBERED.match(source[0])):
            return None
        return kind
    return None


def split_items(items):
    keep, filtered, pages = [], {}, {}
    for item in items:
        key = (item["staging"]["run"], item["page_id"])
        if key not in pages:
            pages[key] = cr.transcript(item)
        reason = noncontent(item, pages[key])
        if reason:
            filtered[item["id"]] = reason
        else:
            keep.append(item)
    return keep, filtered


# ---- payloads -----------------------------------------------------------------------------------------
def payload(items):
    return cr.packet(items)[len(cr.HEADER):]


def png_tokens(data):
    width, height = struct.unpack(">II", data[16:24])
    return width * height // 750


def numbered(items):
    """(n, record) for reviewed records whose gloss states a number."""
    return [(n, i) for n, i in enumerate(items, 1) if qc.numbers(i["gloss_en"])]


def number_batches(items, size=PAGES_PER_CALL):
    pages = {}
    for n, item in numbered(items):
        pages.setdefault(item["page_id"], []).append((n, item))
    rows = list(pages.items())
    return [rows[i:i + size] for i in range(0, len(rows), size)]


def image_block(page_id):
    data = qc.render(*qc.parse_page(page_id))
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.standard_b64encode(data).decode("ascii")}}


# ---- API ----------------------------------------------------------------------------------------------
def cost(model, usage):
    rate_in, rate_out, rate_write, rate_read = PRICES[model]
    return (usage["input"] * rate_in + usage["output"] * rate_out
            + usage["cache_write"] * rate_write + usage["cache_read"] * rate_read) / 1e6


def log_usage(row):
    path = st.OUT / "api-review" / "usage.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")


def call(client, model, system, content, target, label, max_tokens, **extra):
    """One request. The reply is saved before anything parses it, so a paid reply is never lost."""
    with client.messages.stream(
            model=model, max_tokens=max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": content}], **extra) as stream:
        reply = stream.get_final_message()
    u = reply.usage
    usage = {"input": u.input_tokens, "output": u.output_tokens,
             "cache_write": u.cache_creation_input_tokens or 0, "cache_read": u.cache_read_input_tokens or 0}
    usd = round(cost(model, usage), 5)
    log_usage({"time": datetime.datetime.now().isoformat(timespec="seconds"), "call": label, "model": model,
               "stop_reason": reply.stop_reason, "usd": usd, **usage})
    print(f"{label} {model}: {usage} ${usd:.4f} stop={reply.stop_reason}")
    text = "".join(b.text for b in reply.content if b.type == "text")
    if reply.stop_reason != "end_turn":
        extract.write(target.with_name(target.name + ".incomplete"), text)
        raise SystemExit(f"{label} stopped with {reply.stop_reason}; reply saved as .incomplete, not applied")
    extract.write(target, clean(text))


def clean(text):
    return "\n".join(x for x in text.splitlines() if not x.startswith("```")).strip() + "\n"


def repair(text):
    """Mend the two slips a paid reply has really had, without asking again. The saved reply is not changed.

    A record listed twice keeps the stricter line; an impossible line range (l=27-4) is ignored, so the
    original citation stays. Returns (text, {record number: note}).
    """
    strictness = {"R": 3, "N": 2, "S": 1, "F": 0}
    rows, notes, other = {}, {}, []
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        parts = row.split("|")
        if parts[0] not in strictness or len(parts) < 3 or not parts[1].isdigit():
            other.append(row)
            continue
        n = int(parts[1])
        if parts[0] == "F":
            for part in parts[2:]:
                span = re.fullmatch(r"l=(\d+)(?:-(\d+))?", part)
                if part.startswith("l=") and (not span or int(span[2] or span[1]) < int(span[1])):
                    parts.remove(part)
                    notes[n] = "ignored bad line range " + part
        if n in rows:
            notes[n] = "listed twice; the stricter line was used"
            if strictness[parts[0]] <= strictness[rows[n][0]]:
                continue
        rows[n] = parts
    kept = ["|".join(p) for p in rows.values() if len(p) > 2]
    return "\n".join(kept + other) + "\n", notes


def parse_numbers(text, wanted):
    rows = [x.strip() for x in text.splitlines() if x.strip()]
    # Haiku has closed with "E|<summary>"; a cut-off reply is already refused by its stop reason.
    if not rows or not rows[-1].startswith("E|"):
        raise ValueError("number check is incomplete: no E| last line")
    out = {}
    for row in rows[:-1]:
        code, number, *rest = row.split("|")
        n = int(number)
        if code not in ("OK", "X", "U") or n not in wanted or n in out:
            raise ValueError("bad number line: " + row)
        out[n] = {"result": {"OK": "match", "X": "mismatch", "U": "unreadable"}[code]}
        if rest:
            out[n]["detail"] = "|".join(rest)
    for n in set(wanted) - set(out):
        out[n] = {"result": "unchecked"}
    return out


def run_chunk(client, name, effort):
    folder, stem = cr.paths(name)
    sibling = lambda suffix: stem.with_name(name + suffix)
    done = sibling(".api.done.json")
    if done.exists() or (sibling(".decisions.json").exists() and not sibling(".api.map.json").exists()):
        print(f"chunk {name}: already reviewed, skipped")
        return
    items, filtered = split_items(extract.load(folder / "inventory.json"))
    ids = [i["id"] for i in items]
    if sibling(".api.map.json").exists() and extract.load(sibling(".api.map.json")) != ids:
        raise SystemExit(f"chunk {name}: records changed since the saved reply; move NN.api.* and "
                         "NN.compact.out.txt aside before running again")
    extract.write(sibling(".api.map.json"), ids)
    extract.write(sibling(".api.txt"), payload(items))
    reply = sibling(".compact.out.txt")
    if not reply.exists():
        call(client, SONNET, REVIEW_SYSTEM, payload(items), reply, f"chunk-{name} review", 32000,
             output_config={"effort": effort})
    text, notes = repair(reply.read_text(encoding="utf-8"))
    found = cr.parse(text, len(items))
    decisions, reviewed = cr.apply(items, found)
    for n, note in notes.items():
        decisions[ids[n - 1]]["repaired"] = note
        print(f"record {n}: {note}")
    for key, reason in filtered.items():
        decisions[key] = {"action": "filtered", "reason": reason}

    # Record numbers in the number check follow the full payload, so rejected records are skipped, not renumbered.
    by_id = {i["id"]: i for i in reviewed}
    current = [by_id.get(i["id"], dict(i, gloss_en="")) for i in items]
    checks = {}
    for k, batch in enumerate(number_batches(current), 1):
        target = sibling(f".numbers.{k}.out.txt")
        wanted = [n for _, rows in batch for n, _ in rows]
        if not target.exists():
            content = []
            for page, rows in batch:
                content += [{"type": "text", "text": f"=== {page}"}, image_block(page),
                            {"type": "text", "text": "\n".join(f"*{n}|{i['gloss_en']}" for n, i in rows)}]
            call(client, HAIKU, NUMBER_SYSTEM, content, target, f"chunk-{name} numbers {k}", 16000)
        checks.update(parse_numbers(target.read_text(encoding="utf-8"), wanted))
    for n, check in checks.items():
        item = by_id[ids[n - 1]]
        decisions[item["id"]]["number_check"] = check
        if check["result"] != "match":
            item["staging"]["flags"] = item["staging"]["flags"] + ["number_" + check["result"]]

    extract.write(sibling(".decisions.json"), decisions)
    extract.write(sibling(".reviewed.json"), reviewed)
    summary = {"records": len(decisions), "kept": len(reviewed),
               "actions": dict(Counter(d["action"] for d in decisions.values())),
               "numbers": dict(Counter(c["result"] for c in checks.values()))}
    extract.write(done, summary)
    print(f"chunk {name}: {summary}")


# ---- reports ------------------------------------------------------------------------------------------
def chunk_names():
    return sorted(p.name.split("-")[1] for p in (st.OUT / "prose").glob("chunk-*"))


def estimate(name):
    folder, stem = cr.paths(name)
    items, filtered = split_items(extract.load(folder / "inventory.json"))
    review_in = int((len(REVIEW_SYSTEM) + len(payload(items))) / CHARS_PER_TOKEN)
    batches = number_batches(items)
    number_in = 0
    for batch in batches:
        number_in += int(len(NUMBER_SYSTEM) / CHARS_PER_TOKEN)
        for page, rows in batch:
            number_in += png_tokens(qc.render(*qc.parse_page(page)))
            number_in += int(sum(len(i["gloss_en"]) + 8 for _, i in rows) / CHARS_PER_TOKEN)
    number_out = 20 * len(numbered(items)) + 1000 * len(batches)
    usd = (cost(SONNET, {"input": review_in, "output": OUTPUT_GUESS, "cache_write": 0, "cache_read": 0})
           + cost(HAIKU, {"input": number_in, "output": number_out, "cache_write": 0, "cache_read": 0}))
    return {"chunk": name, "done": stem.with_name(name + ".decisions.json").exists(), "records": len(items),
            "filtered": len(filtered), "sonnet_in": review_in, "sonnet_out": OUTPUT_GUESS,
            "numbered": len(numbered(items)), "haiku_calls": len(batches), "haiku_in": number_in,
            "haiku_out": number_out, "usd": usd}


def dry_run(names):
    print("Estimates only: no API call made. Output tokens are a guess.")
    print("chunk records filtered sonnet_in sonnet_out numbered haiku_calls haiku_in   usd")
    total = 0.0
    for name in names:
        r = estimate(name)
        total += 0 if r["done"] else r["usd"]
        print(f"{r['chunk']:>5} {r['records']:>7} {r['filtered']:>8} {r['sonnet_in']:>9} {r['sonnet_out']:>10} "
              f"{r['numbered']:>8} {r['haiku_calls']:>11} {r['haiku_in']:>8} {r['usd']:>6.3f}"
              + ("  done" if r["done"] else ""))
    print(f"Remaining chunks: about ${total:.2f}")


def check_filter():
    folder, stem = cr.paths("01")
    items = extract.load(folder / "inventory.json")
    gold = extract.load(stem.with_name("01.decisions.json"))
    _, filtered = split_items(items)
    rejects = {k for k, d in gold.items() if d["action"] == "reject"}
    wrong = sorted(set(filtered) - rejects)
    print(f"chunk 01: filtered {len(filtered)}; {len(set(filtered) & rejects)} of {len(rejects)} rejects caught; "
          f"{len(wrong)} kept records wrongly filtered {wrong}")


def main(argv):
    effort = "medium"
    for arg in list(argv):
        if arg.startswith("--effort="):
            effort = arg.split("=", 1)[1]
            argv.remove(arg)
    command, names = (argv[0], argv[1:]) if argv else ("", [])
    unknown = set(names) - set(chunk_names())
    if unknown:
        raise SystemExit(f"no such chunk: {sorted(unknown)}")
    if command == "dry-run":
        dry_run(names or chunk_names())
    elif command == "check-filter":
        check_filter()
    elif command == "run" and names:
        try:
            import anthropic
        except ImportError:
            raise SystemExit("the SDK is not installed: run `pip install anthropic` with this Python")
        client = anthropic.Anthropic()
        for name in names:
            run_chunk(client, name, effort)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
