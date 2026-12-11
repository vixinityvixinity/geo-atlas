"""Local textbook extraction: Typhoon OCR -> local LLM (JSON) -> the existing record pipeline.

No Claude calls. Output is a STAGED PROPOSAL in 08_Tools/extraction/local-runs/<run>/ with its own
registry copy: no Core write, no permanent IDs, nothing marked verified.

  python extract_local.py bench --model qwen3.5:9b --run bench-qwen --pages dev|heldout
  python extract_local.py night --model qwen3.5:9b --run night-01 [--hours 10] [--limit N]
  python extract_local.py report --run night-01
Run with 02_OCR/work/venv/Scripts/python.exe. Create <run>/STOP to stop after the current page.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
EXTRACTION = TOOLS / "extraction"
RUNS = EXTRACTION / "local-runs"
sys.path[:0] = [str(HERE), str(EXTRACTION)]

import extract  # noqa: E402
import pipeline  # noqa: E402
import quote_check as qc  # noqa: E402
import registry as reg  # noqa: E402

GOLD = EXTRACTION / "controller-runs" / "editorial-decisions-HUM-02" / "approved-inventory.json"
CHAT = "http://127.0.0.1:11434/api/chat"
START_C = 65          # every model call starts at or below this
ABORT_C = 79          # a running call is abandoned at this temperature and retried after cooling
EXAMPLE_PAGE = "HUM-03-p0017"
DEV = ["HUM-03-p0013", "HUM-03-p0033", "HUM-03-p0063", "HUM-04-p0002"]
HELDOUT = ["HUM-02-p0053", "HUM-03-p0038", "HUM-03-p0041", "HUM-03-p0065", "HUM-03-p0068",
           "HUM-03-p0075", "HUM-03-p0078", "HUM-04-p0003", "HUM-04-p0012", "HUM-04-p0014"]
ORDER = ["HUM-04", "HUM-01", "HUM-02", "HUM-03", "PHYS-02", "PHYS-03", "PHYS-01", "TECH-01", "TECH-02"]
TYPES = [t for t in extract.ITEM_TYPES if t != "formula"]
LOG = None


class Hot(RuntimeError):
    pass


def log(message):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + message
    print(line, flush=True)
    if LOG:
        with open(LOG, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")


def ensure_ollama():
    """Start the server if it is down, detached so it outlives whoever launched the run."""
    for attempt in range(30):
        try:
            urllib.request.urlopen("http://127.0.0.1:11434/api/version", timeout=3)
            return
        except OSError:
            if attempt == 0:
                exe = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
                subprocess.Popen([str(exe) if exe.exists() else "ollama", "serve"], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0)
            time.sleep(2)
    raise RuntimeError("Ollama did not start")


def temp():
    out =subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=15).stdout
    return int(out.strip().splitlines()[0])  # no reading raises: never run the GPU blind


def wait_cool(limit=START_C):
    waited = 0
    while temp() > limit:
        time.sleep(5)
        waited += 5
        if waited >= 1800:
            raise Hot(f"GPU still above {limit} C after 30 minutes")


# ---------------------------------------------------------------- OCR

def ocr_text(page_id):
    vol, number = qc.parse_page(page_id)
    key = f"{vol}-p{number:04d}.{__import__('hashlib').sha1(qc.MODEL.encode()).hexdigest()[:8]}.txt"
    if not (qc.CACHE / key).exists():
        wait_cool()
    return qc.ocr_page(vol, number)


def lines_of(text, width=110):
    """OCR text -> short citable lines. Model-written figure descriptions are not source text."""
    text = re.sub(r"<figure>.*?(</figure>|\Z)", "\n", text, flags=re.S)
    text = re.sub(r"</tr>", "\n", text)
    text = re.sub(r"</t[dh]>", " ", text)
    text = re.sub(r"<[^>]+>", "", text).replace("**", "").replace("|", "¦")
    out = []
    for raw in text.splitlines():
        words, current = raw.split(), ""
        for word in words:
            if current and len(current) + len(word) + 1 > width:
                out.append(current)
                current = word
            else:
                current = f"{current} {word}".strip()
            while len(current) > width * 2:  # unspaced Thai runs
                out.append(current[:width])
                current = current[width:]
        if current:
            out.append(current)
    return out


def transcript(page_id):
    rows = [{"n": n, "text": t, "flags": [],
             "segments": [{"engine": "typhoon", "paddle": t, "tesseract": "", "agreement": None,
                           "tesseract_conf": None}]}
            for n, t in enumerate(lines_of(ocr_text(page_id)), 1)]
    return {"page_id": page_id, "version": "typhoon-1", "model": qc.MODEL, "lines": rows}


# ---------------------------------------------------------------- prompt

def schema(core, claims):
    text = {"type": "string"}
    item = {"type": {"type": "string", "enum": TYPES}, "lines": {"type": "array", "items": {"type": "integer"}},
            "english": text, "thai": text, "gloss": text, "about": text}
    if claims:
        item["claim_id"] = {"type": "string", "enum": [""] + [c["claim_id"] for c in claims]}
    obj = lambda props: {"type": "object", "properties": props, "required": list(props)}
    arr = lambda props: {"type": "array", "items": obj(props)}
    return obj({
        "page_kind": {"type": "string", "enum": ["body", "figures", "exercises", "front_matter", "title",
                                                 "bibliography", "blank", "other"]},
        "printed_page": text,
        "items": arr(item),
        "concepts": arr({"english": text, "thai": text, "level": {"type": "integer", "enum": [2, 3]},
                         "node_type": {"type": "string", "enum": list(core["vocabulary"]["node_types"])},
                         "category": {"type": "string", "enum": [c["id"] for c in core["categories"]]}}),
        "relations": arr({"from": text, "type": {"type": "string", "enum": list(core["vocabulary"]["relationship_types"])},
                          "to": text, "evidence": {"type": "array", "items": {"type": "integer"}}})})


def system_prompt(core):
    relations = "; ".join(f"{k}: {v}" for k, v in core["vocabulary"]["relationship_types"].items())
    return f"""You extract geographical knowledge from one page of a Thai geography textbook into JSON.
The page text is OCR output with numbered lines. Report only what these lines say. Never add outside knowledge.

items: one per distinct piece of knowledge, in reading order. Cover the WHOLE page: every definition, type,
cause, effect, example, case study, number and named place. A typical full page has 5 to 9 items.
Keep one idea per item; do not merge several paragraphs. Skip running headers, page numbers, photo credits,
web addresses and review questions.
  type: concept, term, definition, process, mechanism, model, theory, principle, method, classification
        (a list of kinds or components), diagram, map, table, illustration, example, case_study, fact,
        causal (X leads to Y), distinction (how X differs from Y), limitation, prerequisite
  lines: the line numbers that state it (consecutive lines of that passage)
  english: short English term or label. thai: the Thai term only, exactly as written on the page,
        a few words and never a clause or sentence.
  gloss: the actual content, 12 to 40 English words. State what is said, not that something is said: list the
        named members, factors, places and examples, and keep EVERY number, year and unit exactly as printed.
  A figure or table caption (ภาพที่ / ตารางที่) gets its own diagram, map or table item.
  about: English name of the concept this item belongs to.
  claim_id: only for the passage an AUDIT note describes, otherwise "".
concepts: only NEW concepts (not in KNOWN CONCEPTS) that deserve their own map node: real geographical
concepts or subtypes, not examples, places, numbers or definitions. level 2 core concept, 3 subtype or technique.
relations: only links the page states in words between two concepts named in "about" or "concepts" or KNOWN
CONCEPTS. evidence = item numbers (1 = first item). If unsure, leave it out; an empty list is fine.
Relation types (from->to): {relations}"""


def user_prompt(page_id, value, known, claims):
    parts = [f"PAGE {page_id}"]
    if known:
        parts.append("KNOWN CONCEPTS\n" + "\n".join(f"{en or ''} / {th or ''}" for _, en, th in known))
    for claim in claims:
        parts.append(f"AUDIT {claim['claim_id']}: {(claim.get('english_gloss') or '')[:200]}")
    parts.append("TEXT\n" + "\n".join(f"{x['n']}: {x['text']}" for x in value["lines"]))
    return "\n\n".join(parts)


def squash(text):
    return qc.norm(text or "")


def span_overlap(a, b):
    """Characters of a and b that align, ignoring tiny coincidences."""
    return sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size >= 4)


def example_turn(core):
    """One reviewed page as a worked example; line numbers are recovered from the OCR by overlap."""
    gold = [i for i in extract.load(GOLD) if i["page_id"] == EXAMPLE_PAGE]
    value = transcript(EXAMPLE_PAGE)
    items = []
    for row in gold:
        target = squash(row["source_text"])
        hits = [x["n"] for x in value["lines"]
                if len(squash(x["text"])) >= 12 and span_overlap(squash(x["text"]), target) >= 0.6 * len(squash(x["text"]))]
        if not hits or not row["gloss_en"]:
            continue
        thai = row["terms"].get("th") or ""
        items.append({"type": row["item_type"] if row["item_type"] in TYPES else "fact", "lines": hits,
                      "english": row["terms"].get("en") or row["label"], "thai": thai, "gloss": row["gloss_en"],
                      "about": row["terms"].get("en") or row["label"]})
    answer = {"page_kind": "body", "printed_page": gold[0]["printed_page"] or "" if gold else "",
              "items": sorted(items, key=lambda i: i["lines"][0]), "concepts": [], "relations": []}
    return [{"role": "user", "content": user_prompt(EXAMPLE_PAGE, value, [], [])},
            {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)}]


# ---------------------------------------------------------------- model call

def chat(model, messages, fmt, num_gpu=None):
    """Streamed so a call that overheats the GPU can be abandoned."""
    options = {"temperature": 0, "num_ctx": 16384, "num_predict": 6000, "seed": 1}
    if num_gpu is not None:
        options["num_gpu"] = num_gpu
    body = {"model": model, "messages": messages, "format": fmt, "stream": True, "options": options,
            "keep_alive": "5m"}
    for attempt in range(2):
        body["think"] = False
        wait_cool()
        peak, stop = [temp()], threading.Event()

        def watch():
            while not stop.wait(3):
                try:
                    peak[0] = max(peak[0], temp())
                except Exception:
                    peak[0] = 999

        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        parts, final = [], {}
        try:
            req = urllib.request.Request(CHAT, json.dumps(body).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=900) as response:
                for raw in response:
                    row = json.loads(raw)
                    if row.get("error"):
                        raise RuntimeError(row["error"])
                    parts.append(row.get("message", {}).get("content", ""))
                    if peak[0] >= ABORT_C:
                        raise Hot(f"GPU reached {peak[0]} C")
                    if row.get("done"):
                        final = row
        except Hot:
            if attempt:
                raise
            log(f"abandoned a call at {peak[0]} C, cooling")
            wait_cool(55)
            body["options"]["num_gpu"] = 24  # part of the model on the CPU: slower and cooler
            continue
        finally:
            stop.set()
            watcher.join()
        return "".join(parts), {"peak_c": peak[0], "out_tokens": final.get("eval_count"),
                                "in_tokens": final.get("prompt_eval_count"), "done_reason": final.get("done_reason")}
    raise Hot("could not finish a call within the temperature limit")


# ---------------------------------------------------------------- JSON -> compact records

def clean(value):
    return " ".join(str(value or "").replace("|", "¦").split())


def to_records(page_id, answer, value, linemap, core, registry, claims):
    """Deterministic conversion. Returns (record text, dropped list). Invented IDs are impossible: the model
    only names concepts, and names are resolved here against Core and the registry."""
    inverse = {n: int(k) for k, (page, n) in linemap.items() if page == page_id}
    table = reg.index(registry)
    for concept in core["concepts"]:
        for name in (*concept["label"].values(), *concept.get("aliases", [])):
            if name:
                table[reg.norm(name)] = concept["id"]
    text_all = squash(" ".join(x["text"] for x in value["lines"]))
    dropped, new = [], {}
    for row in answer.get("concepts", []):
        en, th = clean(row.get("english")), clean(row.get("thai"))
        if not en or not th or reg.norm(en) in table or reg.norm(th) in table:
            continue
        if reg.language(th) != "th" or squash(th) not in text_all:
            dropped.append({"kind": "concept_term_not_on_page", "english": en, "thai": th})
            continue
        key = "new:" + (re.sub(r"[^a-z0-9]+", "-", en.lower()).strip("-") or f"c{len(new)}")
        new[reg.norm(en)] = (key, [f"N|{key}|{row.get('level', 3)}|{en}|{th}|{row.get('node_type')}|"
                                   f"{row.get('category')}||proposed by local model"], th)
    by_thai = {reg.norm(v[2]): v[0] for v in new.values()}

    def ref(*names):
        for name in names:
            key = reg.norm(name or "")
            if not key:
                continue
            if key in table:
                return table[key]
            if key in new:
                return new[key][0]
            if key in by_thai:
                return by_thai[key]
        return "-"

    printed = clean(answer.get("printed_page"))
    out = [f"P|{page_id}|{answer.get('page_kind', 'body')}|{printed or '-'}"]
    numbers, spans = {}, {}
    for position, row in enumerate(answer.get("items", []), 1):
        cited = sorted({n for n in row.get("lines", []) if n in inverse})
        en, th, gloss = clean(row.get("english")), clean(row.get("thai")), clean(row.get("gloss"))
        if not cited or not gloss or not (en or th):
            dropped.append({"kind": "item_without_lines_or_gloss", "english": en})
            continue
        if th and (reg.language(th) != "th" or len(th) > 70):
            th = ""  # a sentence is not a term
        kind = row.get("type") if row.get("type") in TYPES else "fact"
        target = ref(row.get("about"), en, th)
        if kind in pipeline.NEEDS_TERMS and not (en and th):
            kind = "fact"
        if kind in extract.VISUALS and target == "-":
            kind = "fact"
        number = len(numbers) + 1
        numbers[position] = number
        spans[number] = squash(" ".join(value["lines"][n - 1]["text"] for n in cited))
        out.append(f"I|{number}|{kind}|{','.join(str(inverse[n]) for n in cited)}|{target}|{en or th}|{th}|{gloss}")
        if kind in extract.VISUALS:
            out.append(f"V|{number}|{en or th}|{gloss}|{target}")
        claim = row.get("claim_id")
        if claim and any(c["claim_id"] == claim for c in claims):
            out.append(f"A|{number}|{claim}")
    labels = {}
    for concept in core["concepts"]:
        labels[concept["id"]] = [*concept["label"].values()]
    for entry in registry["entries"]:
        labels[entry["pid"]] = [entry.get("en"), entry.get("th")]
    for en_key, (key, _, th) in new.items():
        labels[key] = [en_key, th]
    seen = set()
    for row in answer.get("relations", []):
        source, target = ref(row.get("from")), ref(row.get("to"))
        proof = [numbers[n] for n in row.get("evidence", []) if n in numbers]
        span = "".join(spans[n] for n in proof)
        named = [any(squash(x) and squash(x) in span for x in labels.get(r, [])) for r in (source, target)]
        if "-" in (source, target) or source == target or not proof or not all(named) or (source, target) in seen:
            dropped.append({"kind": "relation_not_supported", "from": row.get("from"), "type": row.get("type"),
                            "to": row.get("to")})
            continue
        seen.add((source, target))
        out.append(f"R|{source}|{row.get('type')}|{target}|{','.join(map(str, proof))}|S")
    used = {part for line in out for part in line.split("|")}
    for key, record, _ in new.values():
        if key in used:
            out += record
    out.append(f"E|{page_id}")
    return "\n".join(out) + "\n", dropped


# ---------------------------------------------------------------- run folder

def init_run(name, seed_registry):
    out = RUNS / name
    for folder in ("transcripts", "packets", "reader", "answers"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    if not (out / "selection.json").exists():
        extract.write(out / "selection.json", {"run": f"local-{name}", "pages": [], "batches": []})
    if not (out / "registry.json").exists():
        reg.save(reg.load(seed_registry), out / "registry.json")
    return out


def extract_page(out, page_id, model, context):
    core, audit, system, example = context
    value = transcript(page_id)
    pipeline.write_transcript(out / "transcripts" / f"{page_id}.json", value)
    registry = reg.load(out / "registry.json")
    claims = audit.get(page_id, [])
    batch = {"id": page_id, "pages": [page_id], "context": []}
    packet, linemap, _ = pipeline.build_packet(batch, {page_id: value}, core, registry, audit, {})
    extract.write(out / "packets" / f"{page_id}.map.json", {"packet_version": "local-1", "lines": linemap})
    usage, started = {}, time.time()
    if sum(len(squash(x["text"])) for x in value["lines"]) < 150:
        answer = {"page_kind": "blank", "printed_page": "", "items": [], "concepts": [], "relations": []}
    else:
        known = pipeline.retrieve("\n".join(x["text"] for x in value["lines"]), core, registry, 20)
        messages = [{"role": "system", "content": system}, *example,
                    {"role": "user", "content": user_prompt(page_id, value, known, claims)}]
        raw, usage = chat(model, messages, schema(core, claims))
        extract.write(out / "answers" / f"{page_id}.json", raw)
        answer = json.loads(raw)  # truncated output raises and the page is retried on the next run
    records, dropped = to_records(page_id, answer, value, linemap, core, registry, claims)
    extract.write(out / "reader" / f"{page_id}.txt", records)
    extract.write(out / "answers" / f"{page_id}.meta.json",
                  {"model": model, "seconds": round(time.time() - started), "dropped": dropped, **usage})
    selection = extract.load(out / "selection.json")
    if page_id not in [p["page_id"] for p in selection["pages"]]:
        selection["pages"].append({"page_id": page_id, "mode": "new", "stratum": "local", "complexity": "unknown",
                                   "image_reasons": []})
        selection["batches"].append(batch)
        extract.write(out / "selection.json", selection)
    return len(re.findall(r"^I\|", records, re.M)), usage


def flags(out):
    """Cheap doubt signals for the morning review. A clean record is still unverified."""
    inventory = extract.load(out / "inventory.json")
    rows, other = [], {}
    for item in inventory:
        page = item["page_id"]
        if page not in other:
            folder = extract.BATCH / page
            other[page] = [squash((folder / f"{e}.txt").read_text(encoding="utf-8-sig"))
                           for e in ("paddle", "tesseract") if (folder / f"{e}.txt").exists()]
        source = squash(item["source_text"])
        why = []
        missing = [n for n in qc.numbers(item["gloss_en"]) if n.replace(",", "") not in
                   {x.replace(",", "") for x in qc.numbers(item["source_text"])}]
        if missing:
            why.append("gloss_number_not_in_source:" + ",".join(missing))
        thai = squash(item["terms"].get("th"))
        if thai and thai not in source:
            why.append("thai_term_not_in_cited_lines")
        if other[page] and source:
            agreement = max(span_overlap(source, o) / len(source) for o in other[page])
            if agreement < 0.55:
                why.append(f"second_ocr_disagrees:{agreement:.2f}")
        if item["audit"] or item["review_status"] != "pending_editorial":
            why.append(item["review_status"])
        if why:
            rows.append({"id": item["id"], "label": item["label"], "gloss": item["gloss_en"], "why": why})
    extract.write(out / "flags.json", rows)
    return rows


def rebuild(out):
    result = pipeline.build(out, registry_path=out / "registry.json")
    result["flagged"] = len(flags(out))
    return result


def context_for():
    core = extract.core()
    return core, extract.audit_index()[0], system_prompt(core), example_turn(core)


def done_pages():
    done = set()
    for path in list(EXTRACTION.rglob("page-coverage.json")) + list(TOOLS.glob("chapter-*-page-coverage.json")):
        if "local-runs" in path.parts:
            continue
        data = extract.load(path)
        for row in data if isinstance(data, list) else data.get("pages", []):
            if row.get("status") != "pending" and row.get("page_id"):
                done.add(row["page_id"])
    return done


# ---------------------------------------------------------------- benchmark

def score(out, pages):
    gold = [i for i in extract.load(GOLD) if i["page_id"] in pages]
    found = [i for i in extract.load(out / "inventory.json") if i["page_id"] in pages]
    totals, detail = Counter(), []
    for page in pages:
        g = [i for i in gold if i["page_id"] == page]
        p = [i for i in found if i["page_id"] == page]
        gs, ps = [squash(i["source_text"]) for i in g], [squash(i["source_text"]) for i in p]
        matrix = [[span_overlap(a, b) for b in ps] for a in gs]
        pairs = sorted(((2 * matrix[x][y] / max(len(gs[x]) + len(ps[y]), 1), x, y)
                        for x in range(len(g)) for y in range(len(p))), reverse=True)
        used_g, used_p, matched = set(), set(), []
        for value, x, y in pairs:
            if value >= 0.35 and x not in used_g and y not in used_p:
                used_g.add(x)
                used_p.add(y)
                matched.append((x, y))
        covered = sum(any(matrix[x][y] >= 0.5 * len(gs[x]) for y in range(len(p))) for x in range(len(g)))
        supported = sum(any(matrix[x][y] >= 0.5 * len(ps[y]) for x in range(len(g))) for y in range(len(p)))
        terms = sum(bool(squash(g[x]["terms"].get("th")) and squash(p[y]["terms"].get("th"))
                         and span_overlap(squash(g[x]["terms"]["th"]), squash(p[y]["terms"]["th"]))
                         >= 0.6 * len(squash(p[y]["terms"]["th"]))) for x, y in matched)
        kinds = sum(g[x]["kind"] == p[y]["kind"] for x, y in matched)
        numbers_gold = {n for i in g for n in qc.numbers(i["gloss_en"])}
        numbers_found = {n for i in p for n in qc.numbers(i["gloss_en"])}
        totals.update(gold=len(g), found=len(p), matched=len(matched), covered=covered, supported=supported,
                      terms=terms, kinds=kinds, numbers_gold=len(numbers_gold),
                      numbers_kept=len(numbers_gold & numbers_found))
        detail.append({"page": page, "gold": len(g), "found": len(p), "matched": len(matched), "covered": covered})
    share = lambda a, b: round(totals[a] / max(totals[b], 1), 3)
    return {"totals": dict(totals),
            "recall_gold_passage_covered": share("covered", "gold"), "recall_one_to_one": share("matched", "gold"),
            "precision_on_a_reviewed_passage": share("supported", "found"),
            "precision_one_to_one": share("matched", "found"),
            "thai_term_agrees_on_matches": share("terms", "matched"), "kind_agrees_on_matches": share("kinds", "matched"),
            "gold_numbers_kept": share("numbers_kept", "numbers_gold"), "pages": detail}


def bench(a):
    pages = {"dev": DEV, "heldout": HELDOUT}.get(a.pages) or a.pages.split(",")
    out = init_run(a.run, reg.PATH)
    ensure_ollama()
    context = context_for()
    for page_id in pages:  # all OCR first: avoids swapping the two models in and out of the GPU
        ocr_text(page_id)
    for page_id in pages:
        if not (out / "reader" / f"{page_id}.txt").exists():
            count, usage = extract_page(out, page_id, a.model, context)
            log(f"{page_id}: {count} items {usage}")
    log(str(rebuild(out)))
    result = score(out, pages)
    result["model"] = a.model
    extract.write(out / "score.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- overnight

def keep_awake():
    if os.name == "nt":  # lasts only while this process lives; changes no power settings
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)


def night(a):
    global LOG
    latest = sorted(EXTRACTION.glob("controller-runs/batch-*/registry.json"))
    out = init_run(a.run, latest[-1] if latest else reg.PATH)
    LOG = out / "run.log"
    lock = out / ".lock"
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        sys.exit(f"{lock} exists: a run is active, or one was killed (delete the file then)")
    os.write(handle, str(os.getpid()).encode())
    os.close(handle)
    try:
        keep_awake()
        done = done_pages()
        todo = sorted((p for p in extract.all_pages() if p not in done and not (out / "reader" / f"{p}.txt").exists()),
                      key=lambda p: (ORDER.index(p.rsplit("-p", 1)[0]), p))[:a.limit or None]
        log(f"start: {len(todo)} pages, model {a.model}, budget {a.hours} h")
        ensure_ollama()
        context = context_for()
        deadline, failures = time.time() + a.hours * 3600, 0
        for start in range(0, len(todo), 8):
            chunk = todo[start:start + 8]
            for page_id in chunk:
                if (out / "STOP").exists() or time.time() > deadline:
                    break
                try:
                    ensure_ollama()
                    ocr_text(page_id)
                except Exception as error:
                    log(f"{page_id}: OCR failed: {error!r}")
            for page_id in chunk:
                if (out / "STOP").exists() or time.time() > deadline:
                    break
                try:
                    ensure_ollama()
                    count, usage =extract_page(out, page_id, a.model, context)
                    failures = 0
                    log(f"{page_id}: {count} items, peak {usage.get('peak_c')} C")
                except Exception as error:
                    failures += 1
                    log(f"{page_id}: FAILED {error!r}")
                    if failures >= 6:
                        raise RuntimeError("six failures in a row, stopping")
                    time.sleep(30)
                    ensure_ollama()
            if (out / "selection.json").exists() and extract.load(out / "selection.json")["pages"]:
                log(f"checkpoint: {rebuild(out)}")
            if (out / "STOP").exists() or time.time() > deadline:
                break
        log("finished")
        report(a)
    except Exception as error:
        log(f"stopped: {error!r}")
        raise
    finally:
        lock.unlink(missing_ok=True)


def report(a):
    out = RUNS / a.run
    inventory = extract.load(out / "inventory.json")
    marked = extract.load(out / "flags.json")
    metas = [extract.load(p) for p in (out / "answers").glob("*.meta.json")]
    coverage = [c for c in extract.load(out / "page-coverage.json") if c["status"] == "read"]
    reasons = Counter(w.split(":")[0] for row in marked for w in row["why"])
    thin = [c["page_id"] for c in coverage if c["page_kind"] == "body" and (c["items"] < 2 or c["line_coverage"] < 0.4)]
    summary = {"pages": len(coverage), "items": len(inventory),
               "relationships": len(extract.load(out / "relationships.json")), "flagged_items": len(marked),
               "flag_reasons": dict(reasons), "thin_pages": thin,
               "build_problems": len(extract.load(out / "build-problems.json")),
               "hottest_c": max((m.get("peak_c") or 0 for m in metas), default=0),
               "model_seconds": sum(m.get("seconds") or 0 for m in metas)}
    extract.write(out / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["bench", "night", "report"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", default="qwen3.5:9b")
    ap.add_argument("--pages", default="dev")
    ap.add_argument("--hours", type=float, default=10)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    {"bench": bench, "night": night, "report": report}[a.command](a)


if __name__ == "__main__":
    main()
