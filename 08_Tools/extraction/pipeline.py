"""Optimized extraction pipeline (Pilot 2 onwards). The model only reads; scripts do the rest.

  transcripts OUT        merge both OCR readings for the selected pages (needs local OCR)
  select      OUT        pick the Pilot 2 pages (seeded, repeatable; needs local OCR)
  supplement  OUT        add page pairs whose running text crosses the page break (needs local OCR)
  packet      OUT        write compact reader packets for every batch that still has pages to read
  status      OUT        which pages have complete reader output
  build       OUT        parse compact reader output into the inventory; list records to retry
  retry       OUT BATCH  write a packet holding only the failed records of one batch
  validate    OUT        check the built files; exit 1 on any error

Pilot 1 (extract.py, pilot/) is left untouched.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import statistics
import sys

import extract
import registry as reg
import transcript as ocr

HERE = Path(__file__).resolve().parent
SEED = "tgeo-phase2-pilot-2"
PACKET_VERSION = "packet-2"
IMAGE_WIDTH = 1000
CONTEXT_LINES = 4
RETRIEVAL_LIMIT = 28
STUB = "<<OUTPUT>>"
# rerun pages: a stratified slice of Pilot 1 (dense prose, unresolved claim, formula, diagram, classification, prose)
RERUN = [("HUM-01-p0058", "prose"), ("HUM-03-p0062", "prose_with_unresolved_claim"), ("TECH-01-p0089", "quantitative"),
         ("TECH-02-p0010", "diagram"), ("PHYS-02-p0058", "audit_correction"), ("PHYS-03-p0047", "classification")]
ARITY = {"P": 4, "I": 8, "N": 9, "R": 6, "X": 3, "F": 6, "V": 5, "Q": 3, "A": 3, "E": 2}
NEEDS_TERMS = extract.NEEDS_TERMS
CAPTION = re.compile(r"^\W{0,6}(?:ภาพ|รูป|ตาราง|แผนภาพ|แผนที่)\s*ที่")
ATTACHED = {"definition", "example", "case_study", "fact", "distinction", "limitation", "causal", "prerequisite"}

PROTOCOL = """# TGeo compact reader protocol (packet-2)
Extract ALL meaningful geographical knowledge on every PAGE below, ordinary content included. OCR lines are
merged from two engines and are NOT verified. Cite them by the line number shown at the left of this file.
When a page lists an image, read it once and check formulas, numbers, operators, super/subscripts, units,
diagram and map labels, and any line marked ? against it. Never invent text, G-ids or TGP-ids. Do not research.
Skip running headers, page numbers, credits and answer options. AUDIT notes: every audited passage on the page
still gets an item with an A record, quarantined ones included (the build stores those as quarantined). Gloss
them as what the source claims, never as established fact.

Output: one record per line, fields separated by |, no blank commentary, no markdown.
P|page_id|page_kind|printed_page            starts a page. page_kind: body figures exercises front_matter title bibliography blank other
I|n|type|lines|ref|english|thai|gloss       n counts from 1 on each page. lines like 40-43,47
   type: concept term definition process mechanism model theory principle method classification formula
         diagram map table illustration example case_study fact causal distinction limitation prerequisite
   ref: a known G000000 or TGP id, or new:kebab-key (declare it with N), or - (index only)
   english/thai: normalized term; both required for concept term definition process mechanism model theory
         principle method classification; otherwise english is a short label and thai may be empty
   gloss: what the SOURCE says, concise English (about 6-20 words). Never silently correct the source.
X|n|corrected original wording             RARE: only when a term, name, number, symbol or the meaning is wrong or
   missing in the cited lines. Never for spacing, Thai vowel/tone slips or punctuation. Give the wording as printed.
F|n|notation|sym=meaning[unit]; sym=meaning[-]|assumptions or -|applicability     required for formula
V|n|subject|what a learner should get|ref,ref                                    required for diagram map table illustration
Q|n|suspected scientific error not already in an AUDIT note (state it, do not correct)
A|n|claim_id
R|from_ref|relation|to_ref|n,n|S            S = stated by the source. evidence = item numbers of this same page
   Propose a relation only when the cited lines state it. Never infer one; a page may have none.
N|key|level|english|thai|node_type|category|synonym;synonym|why
   level 2 core concept, 3 detailed concept/subtype/mechanism/technique. Definitions, examples, properties,
   numbers and limitations are level 4: attach them as items to a concept, never as N. Propose a node only if
   it has independent explanatory value and relationships; genuine subtypes (e.g. cloud genera) qualify.
   category: an id below, or gap:short reason
E|page_id                                  ends the page. A page without its E line is discarded.
An item that continues across pages is written once, citing lines from both pages (context lines included).
Every item must cite at least one line of its own page. Never write an item from context lines alone.
"""


def digest(value):
    return extract.sha(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def transcript_path(out, page_id):
    return out / "transcripts" / f"{page_id}.json"


def load_transcript(out, page_id):
    return extract.load(transcript_path(out, page_id))


def write_transcript(path, value):
    """One line of JSON per merged line keeps the committed transcripts readable and small."""
    body = ",\n".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) for line in value["lines"])
    head = json.dumps({k: v for k, v in value.items() if k != "lines"}, ensure_ascii=False)[:-1]
    extract.write(path, f'{head}, "lines": [\n{body}\n]}}\n')


def make_transcripts(out, pages):
    made = {}
    for page_id in pages:
        folder = extract.BATCH / page_id
        value = {"page_id": page_id, "paddle_sha256": extract.sha((folder / "paddle.json").read_bytes()),
                 "tesseract_sha256": extract.sha((folder / "tesseract.tsv").read_bytes()), **ocr.merge_page(folder)}
        write_transcript(transcript_path(out, page_id), value)
        made[page_id] = len(value["lines"])
    return made


def neighbour(page_id, step):
    volume, number = page_id.rsplit("-p", 1)
    return f"{volume}-p{int(number) + step:04d}"


def features(value):
    lines = [x for x in value["lines"] if x["text"]]
    text = "\n".join(x["text"] for x in lines)
    segments = [x["segments"][0] for x in lines]
    both = [s for s in segments if s["agreement"] is not None]
    return {"lines": len(lines), "thai": len(re.findall(r"[ก-๛]", text)),
            "latin_words": len(ocr.latin_words(text)),
            "equations": sum(1 for x in lines if re.search(r"=|×|÷|∑|√", x["text"])),
            "formula_cues": len(re.findall(r"สูตร|สมการ|คำนวณ|อัตราส่วน", text)),
            # only lines that open like a caption: in-text references do not put a figure on the page
            "captions": sum(bool(CAPTION.match(x["text"])) for x in lines),
            "short_share": round(sum(len(ocr.squash(x["text"])) < 14 for x in lines) / max(len(lines), 1), 3),
            "disagreement_share": round(sum(s["agreement"] < 0.6 for s in both) / max(len(both), 1), 3),
            "numbers_differ": sum("numbers_differ" in s["flags"] for s in segments),
            "continues": bool(lines) and not re.search(r"[.?!)\]”\"]\s*$", lines[-1]["text"])}


def complexity(f):
    if f["thai"] + 4 * f["latin_words"] < 150:
        return "non_content"
    if f["equations"] >= 2 or (f["equations"] and f["formula_cues"] >= 2):
        return "quantitative"
    if f["short_share"] >= 0.4 or (f["captions"] >= 2 and f["thai"] < 1500):
        return "visual"
    if f["thai"] >= 2000 or f["disagreement_share"] >= 0.25:
        return "dense"
    if f["latin_words"] >= 30:
        return "terminology"
    return "prose"


def image_policy(page_id, kind, f, seed=SEED):
    """Page images are loaded for risk, plus a seeded one-in-three sample of the low-risk pages."""
    reasons = []
    if kind in ("quantitative", "visual"):
        reasons.append(kind)
    if f["captions"]:
        reasons.append("figure_or_table")
    if f["disagreement_share"] >= 0.25:
        reasons.append("ocr_disagreement")
    if f["numbers_differ"] >= 8:
        reasons.append("numbers_differ")
    if not reasons and int(extract.sha(f"{seed}:image:{page_id}".encode()), 16) % 3 == 0:
        reasons.append("low_risk_sample")
    return reasons


def retrieve(text, core, registry, limit=RETRIEVAL_LIMIT):
    """Existing concepts and proposals whose labels occur on the page (OCR-tolerant for long Thai labels)."""
    page = ocr.squash(text)
    words = " " + re.sub(r"[^a-z0-9]+", " ", text.casefold()) + " "
    rows = [(c["id"], c["label"].get("en"), c["label"].get("th"), c.get("aliases", [])) for c in core["concepts"]]
    rows += [(e["pid"], e.get("en"), e.get("th"), [a["label"] for a in e["aliases"]]) for e in registry["entries"]]
    scored = []
    for ref, en, th, aliases in rows:
        best = 0.0
        for name in (en, th, *aliases):
            if not name:
                continue
            if reg.language(name) == "th":
                key = ocr.squash(name)
                count = page.count(key)
                if count:
                    best = max(best, min(count, 5) + len(key) / 20)
                elif len(key) >= 10 and ocr.distance(key, page) <= len(key) // 8:
                    best = max(best, 0.5 + len(key) / 40)
            else:
                key = re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()
                if len(key) >= 3:
                    count = len(re.findall(f" {re.escape(key)}(?:s|es)? ", words))
                    if count:
                        best = max(best, min(count, 5) + len(key) / 20)
        if best:
            scored.append((-best, ref, en, th))
    return [(ref, en, th) for _, ref, en, th in sorted(scored)[:limit]]


def packet_line(line):
    segment = line["segments"][0]
    text = line["text"].replace("|", "¦")
    other = segment["paddle"] if segment["engine"] == "tesseract" else segment["tesseract"]
    risky = "low_confidence" in line["flags"] or (segment["agreement"] is not None and segment["agreement"] < 0.5)
    if risky:
        text = "? " + text
    wants_alternative = "numbers_differ" in line["flags"] or (risky and "math_or_unit_symbols" in line["flags"]) \
        or (segment["agreement"] is not None and segment["agreement"] < 0.5 and (segment["tesseract_conf"] or 0) < 0.6)
    if wants_alternative and other and (segment["agreement"] or 0) < 0.85:
        text += "  ⟨alt: " + other.replace("|", "¦") + "⟩"
    return text


def build_packet(batch, transcripts, core, registry, audit, images):
    """Return (packet text, line map). Line map: packet line number -> [page_id, transcript line n]."""
    out, linemap = PROTOCOL.rstrip("\n").split("\n"), {}
    out.append("CATEGORIES " + " ".join(c["id"] for c in core["categories"]))
    out.append("NODE TYPES " + " ".join(core["vocabulary"]["node_types"]))
    out.append("RELATIONS (from->to) " + "; ".join(f"{k}: {v}" for k, v in core["vocabulary"]["relationship_types"].items())
               + "; or proposed:name when none fits")
    pages = batch["pages"]
    offered = {}
    text = "\n".join(ocr.text(transcripts[p]) for p in pages)
    for ref, en, th in retrieve(text, core, registry, RETRIEVAL_LIMIT + 6 * len(pages)):
        offered[ref] = f"{ref} {en or ''}" + (f" / {th}" if th else "")
    out.append("KNOWN CONCEPTS (matched to these pages)")
    out += list(offered.values())

    def emit(page_id, lines):
        for line in lines:
            out.append(packet_line(line))
            linemap[len(out)] = [page_id, line["n"]]

    def useful(line, has_image):
        # with the page image attached, short unreliable fragments (diagram debris) only cost tokens
        return bool(line["text"]) and not (has_image and "low_confidence" in line["flags"] and len(ocr.squash(line["text"])) < 12)

    for page_id in pages:
        image = images.get(page_id)
        out.append(f"=== PAGE {page_id} | image: {image or 'none'}")
        for claim in audit.get(page_id, []):
            state = "QUARANTINED" if claim["state"] == "quarantined_unresolved" else claim["state"]
            note = (claim.get("english_gloss") or "")[:160]
            finding = (claim.get("finding") or "")[:220]
            out.append(f"AUDIT {claim['claim_id']} {state}: {note}" + (f" || {finding}" if finding else ""))
        previous, following = neighbour(page_id, -1), neighbour(page_id, 1)
        if previous not in pages and previous in transcripts and previous in batch.get("context", []):
            out.append(f"--- context: end of {previous}")
            emit(previous, [x for x in transcripts[previous]["lines"] if x["text"]][-CONTEXT_LINES:])
            out.append(f"--- text of {page_id}")
        emit(page_id, [x for x in transcripts[page_id]["lines"] if useful(x, image)])
        if following not in pages and following in transcripts and following in batch.get("context", []):
            out.append(f"--- context: start of {following}")
            emit(following, [x for x in transcripts[following]["lines"] if x["text"]][:CONTEXT_LINES])
    out.append("=== END OF PACKET")
    return "\n".join(out) + "\n", {str(k): v for k, v in linemap.items()}, sorted(offered)


def parse(text):
    """Compact records per page. Returns (pages, malformed). A page is complete only with its E line."""
    pages, malformed, current = {}, [], None
    for number, raw in enumerate(text.splitlines(), 1):
        raw = raw.strip()
        if not raw or raw.startswith(("```", "#")):
            continue
        tag = raw.split("|", 1)[0]
        if tag not in ARITY:
            malformed.append({"line": number, "page": current, "text": raw[:200], "error": "unknown record"})
            continue
        if tag == "A" and raw.count("|") == 1:
            # an audit note without an item number carries no information the overlap linker lacks
            if current:
                pages[current]["notes"].append(raw)
                continue
        fields = raw.split("|", ARITY[tag] - 1)
        if len(fields) != ARITY[tag]:
            malformed.append({"line": number, "page": current, "text": raw[:200],
                              "error": f"{tag} needs {ARITY[tag] - 1} fields"})
            continue
        fields = [f.strip() for f in fields]
        if tag == "P":
            current = fields[1]
            pages[current] = {"page_kind": fields[2], "printed_page": None if fields[3] in ("", "-") else fields[3],
                              "records": [], "notes": [], "complete": False}
        elif current is None:
            malformed.append({"line": number, "page": None, "text": raw[:200], "error": "record before any P line"})
        elif tag == "E":
            if fields[1] != current:
                malformed.append({"line": number, "page": current, "text": raw, "error": "E names another page"})
            else:
                pages[current]["complete"] = True
                current = None
        else:
            pages[current]["records"].append(fields)
    return pages, malformed


def record_key(fields):
    if fields[0] == "R":
        return ("R", "|".join(fields[1:4]))
    # one item may carry several audited claims, so the claim is part of an A record's identity
    return tuple(fields[:3] if fields[0] == "A" else fields[:2])


def relation_identity(fields):
    """The assertion an R record makes apart from its type: endpoints and evidence items."""
    return fields[1], fields[3], frozenset(n.strip() for n in fields[4].split(","))


def superseded_relation(records, row, reply, relation_types):
    """Key of the one invalid-type relation this retry record corrects, or None. Ambiguity replaces nothing."""
    valid = lambda r: r[2] in relation_types or r[2].startswith("proposed:")
    same = lambda r: r[0] == "R" and r[5] != "drop" and relation_identity(r) == relation_identity(row)
    if not relation_types or not valid(row):
        return None
    bad = [k for k, r in records.items() if same(r) and not valid(r)]
    fixes = {record_key(r) for r in reply if same(r)}
    return bad[0] if len(bad) == 1 and len(fixes) == 1 else None


def apply_retry(pages, retry_pages, relation_types=(), history=None, source=None):
    """A retry replaces records of the same kind and number, or adds missing ones; nothing else changes.

    A relation's type is part of its key, so a retry that corrects an invalid type names a new key. It
    supersedes the invalid record in place; the original goes to history and stays in the reader file."""
    for page_id, fixed in retry_pages.items():
        if page_id not in pages:
            continue
        records = {record_key(r): r for r in pages[page_id]["records"]}
        for row in fixed["records"]:
            old = records.get(record_key(row))
            if row[0] == "I" and old and old[2] in extract.ITEM_TYPES and row[2] not in (old[2], "drop"):
                # allowed, but visible: a retry must not quietly retype an item to escape a requirement
                pages[page_id].setdefault("retyped", {})[row[1]] = old[2]
            if row[0] == "I" and len(row) > 2 and row[2] == "drop":
                records = {k: v for k, v in records.items() if not (v[0] in "IXFVQA" and v[1] == row[1])}
            elif row[0] == "R" and row[5] == "drop":
                if old:  # keeps its place, so later relations of the page keep their IDs and saved verdicts
                    records[record_key(row)] = [*old[:5], "drop"]
            elif row[0] == "R" and (bad := superseded_relation(records, row, fixed["records"], relation_types)):
                if history is not None:
                    history.append({"kind": "relation_superseded_by_retry", "page": page_id, "retry": source,
                                    "original": "|".join(records[bad]), "replacement": "|".join(row)})
                key = record_key(row)
                records = {(key if k == bad else k): (row if k == bad else r) for k, r in records.items()
                           if k != key}
            else:
                records[record_key(row)] = row
        pages[page_id]["records"] = list(records.values())


def unwritten(path):
    return path.read_text(encoding="utf-8-sig").strip() in ("", STUB)


def round_path(out, batch_id, kind, number):
    return out / "reader" / f"{batch_id}.{kind}{number if number > 1 else ''}.txt"


def rounds(out, batch_id, kind):
    """Written resume or retry files in the order they were issued; unfilled stubs are ignored."""
    number, found = 1, []
    while round_path(out, batch_id, kind, number).exists():
        path = round_path(out, batch_id, kind, number)
        if not unwritten(path):
            found.append(path)
        number += 1
    return found


def next_round(out, batch_id, kind):
    """The stub a reader fills next: an unfilled one if it exists, else a new one. Readers can only edit."""
    number = 1
    while round_path(out, batch_id, kind, number).exists() and not unwritten(round_path(out, batch_id, kind, number)):
        number += 1
    path = round_path(out, batch_id, kind, number)
    if not path.exists():
        extract.write(path, STUB + "\n")
    return path


def collect(out, batches, relation_types=()):
    """Merge reader output across batches. Incomplete pages are left for a resumed run."""
    pages, problems, duplicates = {}, [], []
    for batch in batches:
        path = out / "reader" / f"{batch['id']}.txt"
        if not path.exists() or unwritten(path):
            continue
        found, malformed = parse(path.read_text(encoding="utf-8-sig"))
        for resume in rounds(out, batch["id"], "resume"):
            again, more = parse(resume.read_text(encoding="utf-8-sig"))
            for page_id, page in again.items():
                if page_id in found and found[page_id]["complete"]:
                    duplicates.append({"kind": "page_read_twice", "page": page_id, "ignored_batch": f"{batch['id']}.resume"})
                    continue
                found[page_id] = page
                malformed = [m for m in malformed if m["page"] != page_id]
            malformed += more
        # retry rounds apply in order: <batch>.retry.txt, <batch>.retry2.txt, ...
        for retry in rounds(out, batch["id"], "retry"):
            fixes, more = parse(retry.read_text(encoding="utf-8-sig"))
            apply_retry(found, fixes, relation_types, duplicates, retry.name)
            fixed_pages = set(fixes)
            malformed = [m for m in malformed if m["page"] not in fixed_pages] + more
        problems += [{"batch": batch["id"], "page": m["page"], "record": None, "errors": [m["error"]], "text": m["text"]}
                     for m in malformed]
        for page_id, page in found.items():
            if page_id not in batch["pages"]:
                problems.append({"batch": batch["id"], "page": page_id, "record": None, "errors": ["page not in batch"]})
            elif not page["complete"]:
                problems.append({"batch": batch["id"], "page": page_id, "record": None,
                                 "errors": ["interrupted: page has no E line"]})
            elif page_id in pages:
                duplicates.append({"kind": "page_read_twice", "page": page_id, "ignored_batch": batch["id"]})
            else:
                pages[page_id] = {**page, "batch": batch["id"]}
    return pages, problems, duplicates


def pending(out, selection):
    pages, _, _ = collect(out, selection["batches"])
    return [p for b in selection["batches"] for p in b["pages"] if p not in pages]


def page_ranges(packet_text):
    """page_id -> [first, last] packet line of its section, so an interrupted batch is resumed by reading only those lines."""
    lines = packet_text.split("\n")
    starts = [(i, line.split()[2]) for i, line in enumerate(lines, 1) if line.startswith("=== PAGE ")]
    end = next((i for i, line in enumerate(lines, 1) if line == "=== END OF PACKET"), len(lines) + 1)
    bounds = [i for i, _ in starts[1:]] + [end]
    return {page: [first, bound - 1] for (first, page), bound in zip(starts, bounds)}


def resume_plan(out, selection):
    left = set(pending(out, selection))
    plan = {}
    for batch in selection["batches"]:
        mine = [p for p in batch["pages"] if p in left]
        path = out / "packets" / f"{batch['id']}.txt"
        if mine and path.exists():
            text = path.read_text(encoding="utf-8")
            ranges = page_ranges(text)
            header = min(first for first, _ in ranges.values()) - 1
            main = out / "reader" / f"{batch['id']}.txt"
            if not main.exists() or unwritten(main):
                continue  # nothing was read yet: this batch is simply started, not resumed
            plan[batch["id"]] = {"read_lines": [[1, header], *(ranges[p] for p in mine)], "pages": mine,
                                 "write_to": f"reader/{next_round(out, batch['id'], 'resume').name}",
                                 "interrupted_sha256": extract.sha(main.read_bytes()),
                                 "complete_before": [p for p in batch["pages"] if p not in left]}
    log = out / "resume-log.json"
    if plan:
        known = extract.load(log) if log.exists() else {}
        for batch_id, row in plan.items():
            known.setdefault(batch_id, row)  # the first interruption is the evidence; later calls keep it
        extract.write(log, known)
    return plan


def resolve(ref, mapping, known):
    if ref in ("", "-"):
        return None
    if ref.startswith("new:"):
        return mapping.get(ref[4:], ref)
    return ref


def cited(spec, linemap):
    """Packet line numbers -> [(page, transcript line)] in order."""
    result = []
    for number in extract.line_numbers(spec, 10 ** 6):
        if str(number) in linemap:
            result.append(tuple(linemap[str(number)]))
        elif number < int(max(linemap, key=int, default=0)) and number > int(min(linemap, key=int, default=0)):
            continue  # a range may span page headers and AUDIT notes
        else:
            raise ValueError(f"line {number} is not a text line of this packet")
    if not result:
        raise ValueError(f"{spec} cites no text line")
    return result


def assemble(out, selection, core, audit, registry, id_ledger):
    """Turn parsed reader output into records. Pure apart from the registry and ID ledger it extends."""
    relation_types = set(core["vocabulary"]["relationship_types"])
    pages, problems, duplicates = collect(out, selection["batches"], relation_types)
    maps = {b["id"]: extract.load(out / "packets" / f"{b['id']}.map.json") for b in selection["batches"]
            if (out / "packets" / f"{b['id']}.map.json").exists()}
    transcripts = {p.stem: extract.load(p) for p in sorted((out / "transcripts").glob("*.json"))}
    concept_ids = {c["id"] for c in core["concepts"]}
    categories = {c["id"] for c in core["categories"]}
    node_types = set(core["vocabulary"]["node_types"])
    core_terms = {}
    for concept in core["concepts"]:
        for name in (*concept["label"].values(), *concept.get("aliases", [])):
            if name:
                core_terms.setdefault(reg.norm(name), concept["id"])

    def fail(page_id, row, *errors):
        problems.append({"batch": pages[page_id]["batch"], "page": page_id, "record": "|".join(row[:2]),
                         "errors": list(errors), "text": "|".join(row)[:600]})

    # proposals first, so every reference resolves to a stable provisional ID
    rows, mapping = defaultdict(list), {}
    for page_id, page in sorted(pages.items()):
        for row in page["records"]:
            if row[0] != "N":
                continue
            _, key, level, en, th, node_type, category, synonyms, why = row
            errors = []
            if level not in ("2", "3"):
                errors.append("level must be 2 or 3 (level 4 is attached knowledge)")
            if not en or not th:
                errors.append("needs english and thai labels")
            if node_type not in node_types:
                errors.append(f"unknown node type {node_type}")
            if category not in categories and not category.startswith("gap:"):
                errors.append(f"unknown category {category}")
            if errors:
                fail(page_id, row, *errors)
                continue
            key = key.removeprefix("new:")
            exact = core_terms.get(reg.norm(en)) or core_terms.get(reg.norm(th))
            if exact:
                mapping[key] = exact
                duplicates.append({"kind": "proposal_is_core_concept", "key": key, "core": exact, "page": page_id})
                continue
            gap = category[4:].strip() if category.startswith("gap:") else None
            rows[page["batch"]].append({"key": key, "en": en, "th": th, "type": node_type, "level": int(level),
                                        "level_basis": "reader", "category": None if gap else category, "gap": gap,
                                        "synonyms": [s for s in synonyms.split(";") if s.strip() and s.strip() != "-"],
                                        "why": why})
    for batch in sorted(rows):
        unique = {}
        for row in rows[batch]:
            unique.setdefault(row["key"], row)
        source = f"{selection['run']}:{batch}"
        added = reg.register(registry, source, list(unique.values()))
        created = {e["pid"]: e["seen"][0]["batch"] for e in registry["entries"]}
        for key, pid in added.items():
            mapping[key] = pid
            if created[pid] != source:
                duplicates.append({"kind": "proposal_matches_registry", "key": key, "pid": pid, "batch": batch})
    known = concept_ids | {e["pid"] for e in registry["entries"]}

    for page_id, page in sorted(pages.items()):
        duplicates += [{"kind": "audit_record_without_item_ignored", "page": page_id, "record": note}
                       for note in page.get("notes", [])]
    inventory, relationships, coverage, seen = [], [], [], []
    for entry in selection["pages"]:
        page_id = entry["page_id"]
        page = pages.get(page_id)
        if page is None:
            coverage.append({"page_id": page_id, "mode": entry["mode"], "stratum": entry["stratum"], "status": "pending"})
            continue
        linemap = maps[page["batch"]]["lines"]
        ledger_rows = id_ledger.setdefault(page_id, {})
        items, local, used = [], {}, set()
        extras = defaultdict(dict)
        for row in page["records"]:
            if row[0] in "XFVQA":
                extras[row[1]].setdefault(row[0], []).append(row)
        for row in page["records"]:
            if row[0] != "I":
                continue
            _, n, kind, spec, ref, en, th, gloss = row
            attached = extras.get(n, {})
            errors = []
            if kind not in extract.ITEM_TYPES:
                errors.append(f"unknown type {kind}")
            if kind in NEEDS_TERMS and not (en and th):
                errors.append(f"{kind} needs english and thai")
            if not gloss:
                errors.append("missing gloss")
            if not (en or th):
                errors.append("missing label")
            if n in local:
                errors.append("item number repeated on this page")
            target = resolve(ref, mapping, known)
            if target and target not in known:
                errors.append(f"unknown reference {ref}")
            try:
                where = cited(spec, linemap)
            except ValueError as error:
                errors.append(str(error))
                where = []
            formula = visual = None
            if kind == "formula":
                if "F" not in attached:
                    errors.append("formula needs an F record")
                else:
                    _, _, notation, variables, assumptions, applicability = attached["F"][0]
                    parsed = []
                    for part in filter(None, (v.strip() for v in variables.split(";"))):
                        match = re.fullmatch(r"(.+?)=(.*)\[([^\]]*)\]", part)
                        if not match:
                            errors.append(f"variable '{part}' is not sym=meaning[unit]")
                            continue
                        symbol, meaning, unit = (x.strip() for x in match.groups())
                        parsed.append({"symbol": symbol, "meaning": meaning, "unit": None if unit in ("", "-") else unit})
                    if not notation or not parsed or not applicability:
                        errors.append("F needs notation, variables and applicability")
                    formula = {"notation": notation, "variables": parsed,
                               "assumptions": None if assumptions in ("", "-") else assumptions, "applicability": applicability}
            if kind in extract.VISUALS:
                if "V" not in attached:
                    errors.append(f"{kind} needs a V record")
                else:
                    _, _, subject, purpose, refs = attached["V"][0]
                    links = [resolve(r.strip(), mapping, known) for r in refs.split(",") if r.strip() not in ("", "-")]
                    bad = [r for r in links if r not in known]
                    if bad or not subject or not purpose or not links:
                        errors.append(f"V needs subject, purpose and known concept refs {bad or ''}")
                    visual = {"subject": subject, "purpose": purpose, "concepts": links}
            if errors:
                fail(page_id, row, *errors)
                continue
            own = [w for w in where if w[0] == page_id]
            elsewhere = defaultdict(list)
            for other, line in where:
                if other != page_id:
                    elsewhere[other].append(line)
            signature = (kind, reg.norm(en or th), frozenset(where))
            twin = next((s for s in seen if s[0][0] == kind and (s[0][2] == signature[2] and s[0][1] == signature[1]
                         or s[1] != page_id and s[0][1] == signature[1] and s[0][2] & signature[2])), None)
            if twin:
                local[n] = twin[2]
                duplicates.append({"kind": "item_extracted_twice", "page": page_id, "n": n, "kept": twin[2]})
                used.update(own)
                continue
            if not own:
                # its knowledge belongs to the page it was printed on, where it is or will be read
                fail(page_id, row, f"cites only {', '.join(elsewhere)}, not its own page: cite this page or drop the item")
                continue
            lines = [transcripts[p]["lines"][i - 1] for p, i in where]
            merged_text = "\n".join(x["text"] for x in lines)
            fingerprint = extract.sha(f"{kind}|{sorted(where)}|{reg.norm(en or th)}".encode("utf-8"))[:16]
            if fingerprint not in ledger_rows:
                highest = max([int(v[-3:]) for v in ledger_rows.values()], default=0)
                ledger_rows[fingerprint] = f"{page_id}-x{highest + 1:03d}"
            identifier = ledger_rows[fingerprint]
            local[n] = identifier
            seen.append((signature, page_id, identifier))
            used.update(own)
            fix = attached["X"][0][2] if "X" in attached else None
            raw = "\n".join(t for x in lines for t in (x["segments"][0]["paddle"], x["segments"][0]["tesseract"]) if t)
            agreements = [x["segments"][0]["agreement"] for x in lines]
            if fix:
                support = round(max(extract.contained(fix, merged_text), extract.contained(fix, raw)), 3)
                status = "scan_correction_ocr_supported" if support >= 0.8 else "scan_correction_single_reader"
            else:
                support = round(statistics.mean([a or 0 for a in agreements]), 3)
                status = "merged_engines_agree" if all(a and a >= 0.9 for a in agreements) else "merged_ocr_unverified"
            item = {
                "id": identifier, "source_id": extract.source_id(page_id), "volume_id": page_id.rsplit("-p", 1)[0],
                "page_id": page_id, "pdf_page": int(page_id[-4:]), "printed_page": page["printed_page"],
                "locator": "merged OCR lines " + "; ".join(
                    f"{p} {','.join(str(i) for q, i in where if q == p)}" for p in dict.fromkeys(p for p, _ in where)),
                "source_text": fix or merged_text, "kind": extract.ITEM_TYPES[kind], "item_type": kind,
                "label": en or th, "terms": {"th": th or None, "en": en or None}, "gloss_en": gloss,
                "knowledge_level": 4 if kind in ATTACHED else None,
                "continuation_refs": [{"page_id": p, "lines": v} for p, v in sorted(elsewhere.items())],
                "provenance": {"basis": "source", "source_text_status": status, "similarity": support,
                               "ocr_text": merged_text if fix else None,
                               "reconstruction": {
                                   "merge_version": transcripts[page_id]["version"],
                                   "lines": [{"page_id": p, "n": i, "engine": x["segments"][0]["engine"],
                                              "agreement": x["segments"][0]["agreement"], "flags": x["flags"]}
                                             for (p, i), x in zip(where, lines)]},
                               "reader_batch": page["batch"]},
                "concept_mapping": {"ref": target, "status": "proposed" if target else "index_only",
                                    "exact_core_label_match": core_terms.get(reg.norm(en)) or core_terms.get(reg.norm(th))},
                "audit": [], "reader_concern": attached["Q"][0][2] if "Q" in attached else None,
                "review_status": "pending_editorial",
                "_span": merged_text, "_audit_hint": [a[2] for a in attached.get("A", [])]}
            if formula:
                item["formula"] = formula
            if visual:
                item["visual"] = visual
            items.append(item)
        claims = audit.get(page_id, [])
        extract._link_audit(items, claims)
        for n, original in sorted(page.get("retyped", {}).items()):
            if n in local:
                for item in items:
                    if item["id"] == local[n]:
                        item["provenance"]["retyped_on_retry_from"] = original
        linked = {a["claim_id"] for item in items for a in item["audit"]}
        for claim in claims:
            if claim["claim_id"] not in linked:
                # silence about a claim loses traceability, above all for quarantined ones
                problems.append({"batch": page["batch"], "page": page_id, "record": f"A|{claim['claim_id']}",
                                 "errors": ["audited passage has no item: add an I record for it and an A record"],
                                 "text": f"AUDIT {claim['claim_id']} {claim['state']}: {claim.get('english_gloss') or ''}"})
        for item in items:
            if item["reader_concern"] and item["review_status"] == "pending_editorial":
                item["review_status"] = "pending_scientific_check"
            del item["_span"], item["_audit_hint"]
        by_id = {i["id"]: i for i in inventory + items}
        index = 0
        for row in page["records"]:
            if row[0] != "R":
                continue
            _, source, kind, target, evidence, basis = row
            source, target = resolve(source, mapping, known), resolve(target, mapping, known)
            proof = [local.get(n.strip()) for n in evidence.split(",")]
            errors = []
            if source not in known or target not in known:
                errors.append("unknown endpoint")
            if source == target:
                errors.append("self relationship")
            if kind not in relation_types and not kind.startswith("proposed:"):
                errors.append(f"unknown relation {kind}")
            if None in proof:
                errors.append("evidence item unknown or rejected")
            if basis not in ("S", "I", "drop"):
                errors.append("basis must be S or I")
            if basis == "drop":
                index += not errors  # an accepted relation's number is never reused
                continue
            if errors:
                problems.append({"batch": page["batch"], "page": page_id, "record": "R|" + "|".join(row[1:4]),
                                 "errors": errors, "text": "|".join(row)})
                continue
            states = [a["state"] for i in proof for a in by_id[i]["audit"]]
            concern = any(by_id[i]["reader_concern"] for i in proof)
            status = ("quarantined" if "quarantined_unresolved" in states else
                      "needs_audit_reconciliation" if "admitted_correction" in states else
                      "pending_scientific_check" if concern else
                      "provisional_inferred" if basis == "I" else "pending_editorial")
            index += 1
            relationships.append({"id": f"{page_id}-xr{index:02d}", "page_id": page_id, "from": source, "to": target,
                                  "type": kind, "direction": "from_to", "basis": "source" if basis == "S" else "inferred",
                                  "vocabulary": "proposed_pending_approval" if kind.startswith("proposed:") else "core",
                                  "evidence_item_ids": proof, "review_status": status})
        inventory += items
        content = {(page_id, x["n"]) for x in transcripts[page_id]["lines"] if len(ocr.squash(x["text"])) >= 8}
        size = lambda keys: sum(len(ocr.squash(transcripts[p]["lines"][i - 1]["text"])) for p, i in keys)
        kind = page["page_kind"]
        if kind in ("quantitative", "visual", "dense", "terminology", "prose"):
            # packet-2 showed the complexity class next to the page id and some readers echoed it
            duplicates.append({"kind": "page_kind_echoed_complexity_label", "page": page_id, "value": kind})
            kind = "body"
        coverage.append({"page_id": page_id, "mode": entry["mode"], "stratum": entry["stratum"], "status": "read",
                         "complexity": entry["complexity"], "image": entry["image_reasons"], "batch": page["batch"],
                         "page_kind": kind, "printed_page": page["printed_page"], "items": len(items),
                         "audit_claims": len(claims),
                         "line_coverage": round(size(content & used) / max(size(content), 1), 3),
                         "uncovered_lines": sorted(i for _, i in content - used)})
    return {"inventory": inventory, "relationships": relationships, "coverage": coverage,
            "problems": problems, "duplicates": duplicates, "mapping": mapping}


def check(selection, core, registry, result):
    errors, warnings = [], []
    inventory, relationships = result["inventory"], result["relationships"]
    ids = Counter(i["id"] for i in inventory)
    errors += [f"duplicate inventory id {i}" for i, n in ids.items() if n > 1]
    errors += [f"{p['batch']} {p['page']} {p['record'] or ''}: {'; '.join(p['errors'])}" for p in result["problems"]]
    pids = Counter(e["pid"] for e in registry["entries"])
    errors += [f"duplicate provisional id {p}" for p, n in pids.items() if n > 1]
    errors += [f"not a provisional id: {p}" for p in pids if not re.fullmatch(r"TGP-[0-9a-f]{10}", p)]
    known = {c["id"] for c in core["concepts"]} | set(pids)
    accounted = {c["page_id"] for c in result["coverage"]}
    errors += [f"page not accounted for: {p['page_id']}" for p in selection["pages"] if p["page_id"] not in accounted]
    errors += [f"page not read: {c['page_id']}" for c in result["coverage"] if c["status"] != "read"]
    for row in result["coverage"]:
        if row["status"] == "read" and row["page_kind"] not in extract.PAGE_KINDS:
            errors.append(f"{row['page_id']}: page kind {row['page_kind']}")
        if row["status"] == "read" and row["page_kind"] not in extract.NON_CONTENT:
            if not row["items"]:
                errors.append(f"{row['page_id']}: content page without items")
            elif row["line_coverage"] < 0.5:
                warnings.append(f"{row['page_id']}: line coverage {row['line_coverage']}")
    for item in inventory:
        for field in ("source_id", "locator", "source_text", "label"):
            if not str(item.get(field) or "").strip():
                errors.append(f"{item['id']}: empty {field}")
        ref = item["concept_mapping"]["ref"]
        if ref and ref not in known:
            errors.append(f"{item['id']}: unknown reference {ref}")
        exact = item["concept_mapping"]["exact_core_label_match"]
        if exact and ref != exact:
            warnings.append(f"{item['id']}: label equals Core {exact} but mapped to {ref}")
        if item["provenance"]["source_text_status"] == "scan_correction_single_reader" and item["provenance"]["similarity"] < 0.5:
            warnings.append(f"{item['id']}: scan wording has little OCR support ({item['provenance']['similarity']})")
        for link in item["audit"]:
            if link["state"] == "quarantined_unresolved" and (item["review_status"] != "quarantined" or link["reviewed_correction"]):
                errors.append(f"{item['id']}: quarantined claim promoted")
        if "verified" in item["provenance"]["source_text_status"].replace("unverified", ""):
            errors.append(f"{item['id']}: OCR text marked verified")
    for row in relationships:
        errors += [f"{row['id']}: unknown endpoint {row[k]}" for k in ("from", "to") if row[k] not in known]
        errors += [f"{row['id']}: missing evidence {e}" for e in row["evidence_item_ids"] if e not in ids]
        if row["basis"] == "inferred" and row["review_status"] == "pending_editorial":
            errors.append(f"{row['id']}: inferred relationship not provisional")
    return errors, warnings


def build(out, registry_path=reg.PATH):
    selection = extract.load(out / "selection.json")
    core = extract.core()
    audit = {p: [c for c in claims] for p, claims in extract.audit_index()[0].items()}
    registry = reg.load(registry_path)
    id_path = out / "id-ledger.json"
    issued = extract.load(id_path) if id_path.exists() else {}
    result = assemble(out, selection, core, audit, registry, issued)
    reg.save(registry, registry_path)
    extract.write(id_path, issued)
    for name, key in (("inventory", "inventory"), ("relationships", "relationships"), ("page-coverage", "coverage"),
                      ("build-problems", "problems"), ("duplicates", "duplicates")):
        extract.write(out / f"{name}.json", result[key])
    return {"items": len(result["inventory"]), "relationships": len(result["relationships"]),
            "problems": len(result["problems"]), "duplicates": len(result["duplicates"]),
            "pending_pages": [c["page_id"] for c in result["coverage"] if c["status"] != "read"]}


def retry_packet(out, batch_id):
    problems = [p for p in extract.load(out / "build-problems.json") if p["batch"] == batch_id]
    by_page = defaultdict(list)
    for problem in problems:
        by_page[problem["page"]].append(problem)
    packet = (out / "packets" / f"{batch_id}.txt").read_text(encoding="utf-8").split("\n")
    header = []
    for line in packet:
        if line.startswith("=== PAGE "):
            break
        header.append(line)
    pages = ", ".join(str(page) for page in by_page)
    parts = ["=== TARGETED RETRY",
             f"Required page blocks ({len(by_page)}): {pages}",
             "Return one complete P|page|kind|printed ... E|page block for every required page and no other pages.",
             "Address every BAD record under each page heading, including item, relation and audit repairs.",
             "Only emit corrected or explicitly dropped records. A corrected record keeps its n.",
             "Use a known concept ID or a new:key with a matching N record. For index-only items, use -.",
             "To delete a bad item answer I|n|drop|-|-|-|-|- ; for a bad relation repeat the R line with last field drop.",
             "A relation rejected only because its evidence item was bad must be repeated once the item is fixed.",
             "", "Shared record syntax and vocabulary. The targeted scope above overrides the initial extraction scope.",
             *header]
    reader = (out / "reader" / f"{batch_id}.txt").read_text(encoding="utf-8-sig")
    declared = [line for line in reader.splitlines() if line.startswith("N|")]
    ranges = page_ranges("\n".join(packet))
    original, _ = parse(reader)
    parts += ["Concepts you already declared (reuse as new:key):", *declared]
    for page_id, page_problems in by_page.items():
        parts.append(f"## {page_id}")
        if any((p["record"] or "").startswith("A|") for p in page_problems):
            first, last = ranges[page_id]
            numbers = [int(r[1]) for r in original[page_id]["records"] if r[0] == "I"]
            parts += [f"For missing audit items, new items start at n={max(numbers, default=0) + 1}. Cite these line numbers:",
                      *(f"{n}: {packet[n - 1]}" for n in range(first, last + 1))]
        for problem in page_problems:
            parts.append(f"BAD {problem.get('text', problem['record'])}")
            parts.append(f"WHY {'; '.join(problem['errors'])}")
            fields = problem.get("text", "").split("|")
            if len(fields) > 3 and fields[0] == "I":
                try:
                    for n in extract.line_numbers(fields[3], len(packet))[:12]:
                        parts.append(f"{n}: {packet[n - 1]}")
                except ValueError:
                    pass
    parts.extend(["", f"Before returning, check that the complete page blocks cover exactly: {pages}."])
    extract.write(out / "packets" / f"{batch_id}.retry-input.txt", "\n".join(parts) + "\n")
    if problems:
        next_round(out, batch_id, "retry")
    return len(problems)


def packets(out, registry_path=reg.PATH):
    from PIL import Image
    selection = extract.load(out / "selection.json")
    core, registry = extract.core(), reg.load(registry_path)
    audit = extract.audit_index()[0]
    transcripts = {p.stem: extract.load(p) for p in sorted((out / "transcripts").glob("*.json"))}
    sizes = {}
    for batch in selection["batches"]:
        target = out / "reader" / f"{batch['id']}.txt"
        if target.exists() and target.read_text(encoding="utf-8-sig").strip() != STUB:
            continue  # reader output refers to the existing packet's line numbers; never renumber under it
        images = {}
        for entry in selection["pages"]:
            if entry["page_id"] in batch["pages"] and entry["image_reasons"]:
                path = out / "work" / "images" / f"{entry['page_id']}.jpg"
                path.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(extract.BATCH / entry["page_id"] / "scan.png") as scan:
                    scan.convert("L").resize((IMAGE_WIDTH, round(scan.height * IMAGE_WIDTH / scan.width))).save(path, quality=80)
                images[entry["page_id"]] = str(path)
        text, linemap, offered = build_packet(batch, transcripts, core, registry, audit, images)
        # image paths are machine specific, so the committed record is the line map and the packet digest
        extract.write(out / "packets" / f"{batch['id']}.txt", text)
        portable = text.replace(str(out), "OUT")
        extract.write(out / "packets" / f"{batch['id']}.map.json",
                      {"packet_version": PACKET_VERSION, "packet_sha256": extract.sha(portable.encode("utf-8")),
                       "offered_concepts": offered, "lines": linemap})
        extract.write(target, STUB + "\n")
        sizes[batch["id"]] = {"pages": len(batch["pages"]), "characters": len(text), "lines": text.count("\n"),
                              "images": len(images), "offered": len(offered)}
    return sizes


SECTION = re.compile(r"^\W{0,3}(?:\d{1,2}[.)]|\d+\.\d+|[\u0e01-\u0e09A-F]\.|[-\u2022*])\s|^(?:บทที่|ตอนที่)")


def body(value):
    """Running-text lines of a page: long, not a caption, source note or running header."""
    return [x for x in value["lines"][1:] if len(ocr.squash(x["text"])) >= 25 and not CAPTION.match(x["text"])
            and not x["text"].startswith("ที่มา")]


def splits_sentence(first, second):
    """Page geometry, because Thai has no sentence-final period: the first page's last running line fills
    the measure and the next page opens with an unindented line that starts no new section."""
    a, b = body(first), body(second)
    if len(a) < 8 or len(b) < 8:
        return False
    right = sorted(x["box"][2] for x in a)[int(len(a) * 0.8)]
    left = sorted(x["box"][0] for x in b)[int(len(b) * 0.2)]
    last, opening = a[-1], b[0]
    lowest = max(x["box"][3] for x in first["lines"] if x["text"])
    highest = [x for x in second["lines"][1:] if len(ocr.squash(x["text"])) >= 10]
    return (last["box"][2] >= right - 25 and lowest - last["box"][3] < 60 and highest and highest[0] is opening
            and opening["box"][0] <= left + 25 and not SECTION.match(opening["text"])
            and not last["text"].rstrip().endswith((".", ")", "?")))


def supplement(out, pairs=2, seed=SEED):
    """Add page pairs whose text really runs over the page break, as one extra batch per pair."""
    selection = extract.load(out / "selection.json")
    used = {p["page_id"] for p in extract.load(HERE / "pilot" / "selection.json")["pages"]}
    used |= {e["page_id"] for e in selection["pages"]}
    rows = {r["page_id"]: r for r in extract.ledger()}
    usable = lambda p: p in rows and p not in used and rows[p]["disposition"] == "pending_extraction" \
        and rows[p]["signals"]["thai"] >= 1200 and rows[p]["signals"]["reference_cues"] < 4
    found, disciplines = [], set()
    for page in sorted(rows, key=lambda p: extract.sha(f"{seed}:supplement:{p}".encode())):
        other = neighbour(page, 1)
        if not (usable(page) and usable(other)) or extract.discipline(page) in disciplines:
            continue
        values = [{"page_id": p, **ocr.merge_page(extract.BATCH / p)} for p in (page, other)]
        if not splits_sentence(*values) or any(features(v)["short_share"] >= 0.3 for v in values):
            continue
        found.append((page, other))
        disciplines.add(extract.discipline(page))
        if len(found) == pairs:
            break
    for number, pair in enumerate(found, 1):
        complexities = {}
        for page_id in pair:
            value, f = scored(page_id)
            kind = complexity(f)
            complexities[page_id] = kind
            selection["pages"].append({"page_id": page_id, "stratum": "cross_page_split", "mode": "new", "complexity": kind,
                                       "image_reasons": image_policy(page_id, kind, f, seed), "features": f})
        selection["batches"].append({"id": f"xpage-{number}", "pages": list(pair), "context": [], "complexity": complexities})
    selection["pages"].sort(key=lambda e: e["page_id"])
    extract.write(out / "selection.json", selection)
    make_transcripts(out, [p for pair in found for p in pair])
    return found


def scored(page_id):
    value = {"page_id": page_id, **ocr.merge_page(extract.BATCH / page_id)}
    return value, features(value)


def select(out, seed=SEED):
    rows = extract.ledger()
    used = {p["page_id"] for p in extract.load(HERE / "pilot" / "selection.json")["pages"]}
    pool = [r["page_id"] for r in rows if r["disposition"] == "pending_extraction" and r["page_id"] not in used
            and r["signals"]["thai"] >= 150 and r["signals"]["reference_cues"] < 4]
    available = {r["page_id"] for r in rows}
    stats = {p: scored(p)[1] for p in pool}
    tie = lambda p: extract.sha(f"{seed}:{p}".encode())
    chosen, picked = set(), []

    def spaced(p):
        return all(p.rsplit("-p", 1)[0] != c.rsplit("-p", 1)[0] or abs(int(p[-4:]) - int(c[-4:])) > 2 for c in chosen)

    def take(stratum, quota, score, eligible=lambda f: True):
        disciplines = Counter()
        for _ in range(quota):
            usable = [p for p in pool if p not in chosen and spaced(p) and eligible(stats[p]) and score(stats[p]) > 0]
            best = sorted(usable, key=lambda p: (-score(stats[p]), tie(p)))[:14]
            page = min(best, key=lambda p: (disciplines[extract.discipline(p)], -score(stats[p]), tie(p)))
            chosen.add(page)
            disciplines[extract.discipline(page)] += 1
            picked.append({"page_id": page, "stratum": stratum, "mode": "new"})

    take("formula_rich", 4, lambda f: 3 * f["equations"] + 2 * f["formula_cues"])
    take("complex_diagram", 4, lambda f: f["captions"] * (0.3 + f["short_share"]), lambda f: f["thai"] >= 400)
    take("ocr_disagreement", 3, lambda f: f["disagreement_share"], lambda f: f["thai"] >= 800 and f["lines"] >= 20)
    # two consecutive pairs whose first page ends mid-sentence
    pairs = [p for p in pool if p not in chosen and neighbour(p, 1) in pool and spaced(p) and stats[p]["continues"]
             and stats[p]["thai"] >= 1200 and stats[neighbour(p, 1)]["thai"] >= 1200
             and stats[p]["short_share"] < 0.3]
    disciplines = set()
    for page in sorted(pairs, key=tie):
        if extract.discipline(page) in disciplines or not spaced(page) or neighbour(page, 1) in chosen:
            continue
        disciplines.add(extract.discipline(page))
        for p in (page, neighbour(page, 1)):
            chosen.add(p)
            picked.append({"page_id": p, "stratum": "cross_page", "mode": "new"})
        if len(disciplines) == 2:
            break
    picked += [{"page_id": p, "stratum": s, "mode": "rerun"} for p, s in RERUN]
    for entry in picked:
        value, f = scored(entry["page_id"])
        entry.update(complexity=complexity(f), image_reasons=image_policy(entry["page_id"], complexity(f), f, seed),
                     features=f)
    picked.sort(key=lambda e: e["page_id"])
    context = []
    for entry in picked:
        for step in (-1, 1):
            other = neighbour(entry["page_id"], step)
            if other in available and entry["stratum"] == "cross_page" and other not in chosen:
                context.append(other)
    return {"run": "pilot2", "seed": seed, "audit_snapshot": extract.AUDIT_SNAPSHOT, "merge_version": ocr.VERSION,
            "packet_version": PACKET_VERSION, "image_width": IMAGE_WIDTH, "context_lines": CONTEXT_LINES,
            "retrieval_limit": RETRIEVAL_LIMIT, "reader": {"model": "sonnet", "agent": "statusline-setup"},
            "pages": picked, "context_pages": sorted(set(context)), "batches": batches(picked, context)}


def batches(picked, context, size=3):
    """Group related pages: same discipline, ordered by complexity then page, consecutive pairs together."""
    result = []
    for field in ("PHYS", "HUM", "TECH"):
        mine = [e for e in picked if extract.discipline(e["page_id"]) == field]
        heavy = [e for e in mine if e["complexity"] in ("quantitative", "visual")]
        light = [e for e in mine if e not in heavy]
        for label, group in (("heavy", heavy), ("text", light)):
            current = []
            for entry in sorted(group, key=lambda e: e["page_id"]):
                paired = current and neighbour(current[-1]["page_id"], 1) == entry["page_id"]
                if len(current) >= size and not paired:
                    result.append((field, label, current))
                    current = []
                current.append(entry)
            if current:
                result.append((field, label, current))
    counter = Counter()
    final = []
    for field, label, group in result:
        counter[field, label] += 1
        pages = [e["page_id"] for e in group]
        nearby = [c for c in sorted(set(context)) if any(c in (neighbour(p, -1), neighbour(p, 1)) for p in pages)]
        final.append({"id": f"{field.lower()}-{label}-{counter[field, label]}", "pages": pages, "context": nearby,
                      "complexity": {e["page_id"]: e["complexity"] for e in group}})
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["select", "supplement", "transcripts", "packet", "status", "build", "retry", "validate"])
    parser.add_argument("out", type=Path, nargs="?", default=HERE / "pilot2")
    parser.add_argument("batch", nargs="?")
    args = parser.parse_args()
    out = args.out.resolve()
    if args.command == "select":
        if (out / "selection.json").exists():
            sys.exit("selection.json exists; delete it to reselect")
        chosen = select(out)
        extract.write(out / "selection.json", chosen)
        for e in chosen["pages"]:
            print(e["page_id"], e["stratum"], e["complexity"], ",".join(e["image_reasons"]) or "text-only")
        for b in chosen["batches"]:
            print(b["id"], b["pages"], "context", b["context"])
    elif args.command == "supplement":
        selection = extract.load(out / "selection.json")
        if any(b["id"].startswith("xpage") for b in selection["batches"]):
            sys.exit("supplement already added")
        print(json.dumps(supplement(out)))
    elif args.command == "transcripts":
        selection = extract.load(out / "selection.json")
        wanted = [e["page_id"] for e in selection["pages"]] + selection["context_pages"]
        print(json.dumps(make_transcripts(out, wanted)))
    elif args.command == "packet":
        print(json.dumps(packets(out), indent=1))
    elif args.command == "status":
        selection = extract.load(out / "selection.json")
        left = pending(out, selection)
        print(json.dumps({"pages": len(selection["pages"]), "pending": left, "resume": resume_plan(out, selection)}))
    elif args.command == "build":
        print(json.dumps(build(out)))
    elif args.command == "retry":
        count = retry_packet(out, args.batch)
        target = next_round(out, args.batch, "retry").name if count else None
        print(json.dumps({"problems": count, "read": f"packets/{args.batch}.retry-input.txt", "write_to": target and f"reader/{target}"}))
    else:
        selection = extract.load(out / "selection.json")
        result = {name.replace("page-", "").replace("build-", ""): extract.load(out / f"{name}.json")
                  for name in ("inventory", "relationships", "page-coverage", "build-problems")}
        errors, warnings = check(selection, extract.core(), reg.load(), result)
        print("\n".join([*(f"ERROR {e}" for e in errors), *(f"WARN {w}" for w in warnings)]))
        print(f"{'FAIL' if errors else 'PASS'}: {len(errors)} error(s), {len(warnings)} warning(s)")
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
