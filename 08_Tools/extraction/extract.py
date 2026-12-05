"""Phase 2 knowledge extraction: everything around the reading pass is deterministic.

  ledger                 account for every registered PDF page (disposition and screening signals)
  select  OUT            pick the stratified pilot pages (seeded, repeatable)
  packet  OUT            write one reader packet per discipline plus downscaled page images (needs Pillow)
  build   OUT            turn compact reader output (line ranges, not copied text) into the inventory
  validate OUT           check the built files; exit 1 on any error

OUT is the run folder, e.g. 08_Tools/extraction/pilot. The reader never retypes source text,
never allocates a permanent ID and never re-audits a claim: the build step slices the OCR lines,
issues stable inventory IDs and attaches Fact Audit records by text overlap.
"""
import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
OCR = ROOT / "02_OCR" / "outputs" / "ocr"
BATCH = OCR / "batch" / "300dpi"
CUTOVER = TOOLS / "factual-audit-cutover-2026-12-04"
SEED = "tgeo-phase2-pilot-1"
# Latest audit snapshot at pilot time. Pinned so a pointer change cannot silently alter a rebuild.
AUDIT_SNAPSHOT = "v1-15564268d084fc0594b4acdf306e8283491c15fc30b59f34f0811d52c0b1f66f"
EXISTING_INVENTORIES = [CUTOVER / "chapter-01-earth-landforms-inventory.json",
                        TOOLS / "chapter-05-gps-inventory.json",
                        TOOLS / "chapter-06-fieldwork-inventory.json",
                        TOOLS / "chapter-07-data-analysis-inventory.json"]
REUSE_PAGES = ["PHYS-01-p0017", "TECH-02-p0036", "TECH-02-p0095"]
SOURCE_IDS = {"PHYS": "PHY", "HUM": "HUM", "TECH": "TEC"}
QUOTA = [("quantitative", 2), ("classification", 3), ("diagram", 2), ("prose", 2)]
PAGE_KINDS = {"body", "figures", "exercises", "front_matter", "title", "bibliography", "blank", "other"}
NON_CONTENT = {"blank", "title", "bibliography", "front_matter"}
# item type -> inventory-contract kind (03_Atlas_Core/INGESTION.md allows exactly six)
ITEM_TYPES = {
    "concept": "concept", "process": "concept", "mechanism": "concept", "model": "concept",
    "theory": "concept", "principle": "concept", "method": "concept",
    "term": "terminology", "definition": "terminology",
    "classification": "classification", "formula": "formula",
    "diagram": "figure", "map": "figure", "table": "figure", "illustration": "figure",
    "example": "example", "case_study": "example", "fact": "example", "causal": "example",
    "distinction": "example", "limitation": "example", "prerequisite": "example",
}
VISUALS = {"diagram", "map", "table", "illustration"}
NEEDS_TERMS = {"concept", "process", "mechanism", "model", "theory", "principle", "method", "term",
               "definition", "classification"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def text_of(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as temporary:
            temporary.write(value if isinstance(value, str) else text_of(value))
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def squash(text):
    """OCR comparison key: NFC, Thai sara am unified, no whitespace, case folded."""
    text = unicodedata.normalize("NFC", text or "").replace("ํา", "ำ")
    return re.sub(r"\s+", "", text).casefold()


def term_key(text):
    return "".join(c for c in squash(text) if c.isalnum() or unicodedata.category(c).startswith("M"))


def contained(needle, haystack):
    """Share of needle found in haystack, as matching blocks of 4+ characters."""
    a, b = squash(needle), squash(haystack)
    if not a:
        return 0.0
    if a in b:
        return 1.0
    blocks = SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return sum(x.size for x in blocks if x.size >= 4) / len(a)


def discipline(page_id):
    return page_id.split("-")[0]


def source_id(page_id):
    volume = page_id.rsplit("-p", 1)[0]
    prefix, number = volume.split("-")
    return f"{SOURCE_IDS[prefix]}-V{number}"


def ocr_lines(page_id, engine="paddle"):
    return (BATCH / page_id / f"{engine}.txt").read_text(encoding="utf-8-sig").split("\n")


def all_pages():
    pages = []
    for volume in load(OCR / "sources.json"):
        pages += [f"{volume['id']}-p{n:04d}" for n in range(1, volume["pages"] + 1)]
    return sorted(pages)


def core():
    folder = ROOT / "03_Atlas_Core" / "data"
    return {k: load(folder / v) for k, v in load(folder / "manifest.json")["files"].items()}


def audit_index():
    """Latest Fact Audit record per claim, with its admission state in the audit snapshot."""
    registers = [CUTOVER / "staged-outputs" / "tgeo-correction-register.json",
                 *sorted(TOOLS.glob("factual-audit-claude-C*.register.json")),
                 *sorted(TOOLS.glob("factual-audit-claude-U*.register.json"))]
    claims = {}
    for path in registers:
        for row in load(path)["claims"]:
            claims[row["claim_id"]] = row
    snapshot = TOOLS / "atlas-snapshots" / AUDIT_SNAPSHOT
    admitted = {r["id"]: r for name in ("claims.json", "scientific_findings.json") for r in load(snapshot / name)}
    by_page = defaultdict(list)
    for claim_id, row in sorted(claims.items()):
        if claim_id in admitted:
            state = "admitted_supported" if row["verdict"] == "supported" else "admitted_correction"
        else:
            state = "quarantined_unresolved" if row["verdict"] == "unresolved" else "quarantined_unmapped"
        by_page[row["page_id"]].append({
            "claim_id": claim_id, "verdict": row["verdict"], "state": state,
            "original_thai": row.get("original_thai") or "", "english_gloss": row.get("english_gloss"),
            "finding": row.get("finding"), "printed_page": row.get("printed_page")})
    return by_page, claims


def existing_items():
    items = []
    for path in EXISTING_INVENTORIES:
        rows = load(path)
        items += [(path.name, row) for row in rows]
    return items


def screened_kinds():
    kinds = {}
    for path in sorted(TOOLS.glob("factual-audit-claude-C*.extraction.json")):
        for page_id, row in load(path)["pages"].items():
            kinds[page_id] = row["page_kind"]
    return kinds


def signals(page_id):
    lines = ocr_lines(page_id)
    text = "\n".join(lines)
    count = lambda pattern: len(re.findall(pattern, text))
    thai = count(r"[฀-๿]")
    equations = sum(1 for line in lines if "=" in line)
    return {"lines": len([x for x in lines if x.strip()]), "characters": len(squash(text)), "thai": thai,
            "figure_captions": count(r"ภาพ\s*ที่|รูป\s*ที่"), "table_captions": count(r"ตาราง\s*ที่"),
            "classification_cues": count(r"ประเภท|จำแนก|แบ่ง[^\n]{0,20}ออกเป็น|แบ่งได้"),
            "equations": equations, "formula_cues": count(r"สูตร|สมการ|คำนวณ|อัตราส่วน"),
            "digits": count(r"[0-9๐-๙]"), "reference_cues": count(r"บรรณานุกรม|เอกสารอ้างอิง|https?:|www\.")}


def scores(s):
    quantitative = 4 * min(s["equations"], 12) + 5 * min(s["formula_cues"], 8) + min(s["digits"], 100) / 20
    return {"quantitative": quantitative if s["equations"] + s["formula_cues"] else 0,
            "classification": s["classification_cues"],
            "diagram": (4 * s["figure_captions"] + 3 * s["table_captions"]) * 1500 / max(s["characters"], 600),
            "prose": s["thai"] / 1000 if s["figure_captions"] <= 1 and s["equations"] <= 1 else 0}


def ledger():
    kinds = screened_kinds()
    status = {p["page_id"]: p["status"] for p in load(CUTOVER / "staged-outputs" / "tgeo-audit-coverage.json")["pages"]}
    inventoried = Counter(row["page_id"] for _, row in existing_items())
    audit, _ = audit_index()
    rows = []
    for page_id in all_pages():
        s = signals(page_id)
        kind = kinds.get(page_id)
        if status.get(page_id) == "blank_confirmed":
            kind = "blank"
        elif status.get(page_id) == "bibliography_only":
            kind = "bibliography"
        if page_id in inventoried:
            disposition, basis = "inventoried_existing", "chapter inventory"
        elif kind in NON_CONTENT:
            disposition, basis = "non_content", f"fact audit page kind: {kind}"
        elif s["characters"] < 40:
            disposition, basis = "needs_scan_triage", "almost no OCR text"
        else:
            disposition, basis = "pending_extraction", f"fact audit page kind: {kind}" if kind else "not classified"
        rows.append({"page_id": page_id, "source_id": source_id(page_id), "disposition": disposition,
                     "basis": basis, "existing_items": inventoried.get(page_id, 0),
                     "audit_claims": len(audit.get(page_id, [])), "signals": s,
                     "ocr_sha256": sha("\n".join(ocr_lines(page_id)).encode("utf-8"))})
    return rows


def select(rows, seed=SEED):
    audit, _ = audit_index()
    tie = lambda page_id: sha(f"{seed}:{page_id}".encode())
    picked = []
    for field in ("PHYS", "HUM", "TECH"):
        pool = [r for r in rows if discipline(r["page_id"]) == field and r["disposition"] == "pending_extraction"
                and r["signals"]["thai"] >= 150 and r["signals"]["reference_cues"] < 4]
        volumes = Counter()
        chosen = []
        for stratum, quota in QUOTA:
            def rank(r):
                claims = audit.get(r["page_id"], [])
                # prose pages double as the test of audit handling: unresolved first, then any claim
                bonus = (any(c["state"] == "quarantined_unresolved" for c in claims), bool(claims)) if stratum == "prose" else (False, False)
                return (volumes[r["page_id"].rsplit("-p", 1)[0]], not bonus[0], not bonus[1],
                        -round(scores(r["signals"])[stratum], 2), tie(r["page_id"]))
            for _ in range(quota):
                usable = [r for r in pool if scores(r["signals"])[stratum] > 0 and all(
                    r["page_id"].rsplit("-p", 1)[0] != c.rsplit("-p", 1)[0]
                    or abs(int(r["page_id"][-4:]) - int(c[-4:])) > 3 for c in chosen)]
                if not usable:
                    raise SystemExit(f"No page left for {field}/{stratum}")
                # rank within the better half of the stratum so volume spread cannot pick a weak page
                best = sorted(usable, key=lambda r: -scores(r["signals"])[stratum])[:max(12, len(usable) // 10)]
                row = min(best, key=rank)
                chosen.append(row["page_id"])
                volumes[row["page_id"].rsplit("-p", 1)[0]] += 1
                picked.append({"page_id": row["page_id"], "stratum": stratum, "mode": "extract"})
    picked += [{"page_id": p, "stratum": "existing_inventory", "mode": "reuse"} for p in REUSE_PAGES]
    return {"seed": seed, "audit_snapshot": AUDIT_SNAPSHOT, "pages": sorted(picked, key=lambda r: r["page_id"])}


def packet(out):
    from PIL import Image
    selection = load(out / "selection.json")
    data = core()
    audit, _ = audit_index()
    concepts = "\n".join(f"{c['id']} {c['label'].get('en')}" + (f" / {c['label']['th']}" if c["label"].get("th") else "")
                         for c in data["concepts"])
    categories = ", ".join(f"{c['id']} ({c['label']})" for c in data["categories"])
    vocabulary = "\n".join(f"{k}: {v}" for k, v in data["vocabulary"]["relationship_types"].items())
    nodes = ", ".join(data["vocabulary"]["node_types"])
    sizes = {}
    for field in ("PHYS", "HUM", "TECH"):
        pages = [p for p in selection["pages"] if p["mode"] == "extract" and discipline(p["page_id"]) == field]
        parts = [f"# Reader packet {field}", "", "## Existing Core concepts", concepts, "", "## Categories", categories,
                 "", "## Node types", nodes, "", "## Relationship types (from -> to)", vocabulary, ""]
        for page in pages:
            page_id = page["page_id"]
            image = out / "work" / "images" / f"{page_id}.jpg"
            image.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(BATCH / page_id / "scan.png") as scan:
                scan.convert("L").resize((1000, round(scan.height * 1000 / scan.width))).save(image, quality=80)
            parts += [f"## PAGE {page_id}  (stratum: {page['stratum']})", f"image: {image}"]
            for claim in audit.get(page_id, []):
                parts.append(f"AUDIT {claim['claim_id']} [{claim['state']}] {claim['english_gloss']}"
                             + (f" || finding: {claim['finding']}" if claim["finding"] else ""))
            parts += [f"{i}| {line}" for i, line in enumerate(ocr_lines(page_id), 1)]
            parts.append("")
        write(out / "work" / f"packet-{field}.md", "\n".join(parts))
        sizes[field] = {"pages": len(pages), "characters": len("\n".join(parts))}
    return sizes


def line_numbers(spec, total):
    numbers = []
    for part in str(spec).split(","):
        a, _, b = part.strip().partition("-")
        a, b = int(a), int(b or a)
        if not 1 <= a <= b <= total:
            raise ValueError(f"line range {part} outside 1-{total}")
        numbers += range(a, b + 1)
    return numbers


def reader_files(out):
    pages, proposals = {}, []
    for path in sorted((out / "reader").glob("*.json")):
        data = load(path)
        for page in data["pages"]:
            if page["page"] in pages:
                raise ValueError(f"page read twice: {page['page']}")
            pages[page["page"]] = {**page, "reader_file": path.name}
        proposals += [{**c, "reader_file": path.name} for c in data.get("concepts", [])]
    return pages, proposals


def merge_proposals(proposals):
    """Same key or same Thai/English label means one proposal; record every merge."""
    merged, alias, log = {}, {}, []
    proposals = [{**r, "key": r["key"].removeprefix("new:")} for r in proposals]
    for row in sorted(proposals, key=lambda r: (r["key"], r["reader_file"])):
        labels = {term_key(row.get(k)) for k in ("en", "th")} - {""}
        target = merged.get(row["key"]) or next((m for m in merged.values() if labels & m["_labels"]), None)
        if target:
            alias[row["key"]] = target["key"]
            target["_labels"] |= labels
            target["synonyms"] = sorted(set(target["synonyms"]) | set(row.get("synonyms", [])))
            log.append({"merged_key": row["key"], "into": target["key"], "reader_file": row["reader_file"]})
        else:
            merged[row["key"]] = {**row, "synonyms": sorted(row.get("synonyms", [])), "_labels": labels}
            alias[row["key"]] = row["key"]
    return merged, alias, log


def build(out):
    selection = load(out / "selection.json")
    data = core()
    audit, _ = audit_index()
    pages, raw_proposals = reader_files(out)
    proposals, alias, merge_log = merge_proposals(raw_proposals)
    core_terms = {}
    for concept in data["concepts"]:
        for name in (*concept["label"].values(), *concept["aliases"]):
            if name:
                core_terms.setdefault(term_key(name), concept["id"])
    id_path = out / "id-ledger.json"
    issued = load(id_path) if id_path.exists() else {}
    inventory, relationships, coverage, problems = [], [], [], []
    mapped = lambda ref: "new:" + alias.get(ref[4:], ref[4:]) if ref and ref.startswith("new:") else ref
    for entry in selection["pages"]:
        page_id = entry["page_id"]
        claims = audit.get(page_id, [])
        if entry["mode"] == "reuse":
            reused = [(name, row) for name, row in existing_items() if row["page_id"] == page_id]
            for name, row in reused:
                inventory.append({**row, "item_type": {"terminology": "term", "figure": "illustration"}.get(row["kind"], row["kind"]),
                                  "provenance": {"basis": "source", "reused_from": name, "source_text_status": "scan_checked_excerpt"},
                                  "audit": [], "review_status": "pending_editorial"})
            coverage.append({"page_id": page_id, "mode": "reuse", "stratum": entry["stratum"], "page_kind": "body",
                             "items": len(reused), "line_coverage": None, "audit_claims": len(claims)})
            _link_audit(inventory[len(inventory) - len(reused):], claims)
            continue
        page = pages.get(page_id)
        if page is None:
            problems.append(f"{page_id}: no reader output")
            continue
        lines = ocr_lines(page_id)
        tesseract = "\n".join(ocr_lines(page_id, "tesseract"))
        ledger_rows = issued.setdefault(page_id, {})
        used, page_items, local = set(), [], {}
        for position, item in enumerate(page.get("items", []), 1):
            where = f"{page_id} item {item.get('n', position)}"
            try:
                numbers = line_numbers(item["L"], len(lines))
                kind = ITEM_TYPES[item["t"]]
            except (KeyError, ValueError) as error:
                problems.append(f"{where}: {error!r}")
                continue
            used.update(numbers)
            span = "\n".join(lines[i - 1] for i in numbers)
            fingerprint = sha(f"{item['t']}|{item['L']}|{term_key(item.get('en'))}".encode("utf-8"))[:16]
            if fingerprint not in ledger_rows:
                ledger_rows[fingerprint] = f"{page_id}-i{max([int(v[-3:]) for v in ledger_rows.values()], default=0) + 1:03d}"
            identifier = ledger_rows[fingerprint]
            if item.get("n", position) in local:
                problems.append(f"{where}: repeated item number")
            local[item.get("n", position)] = identifier
            fix = item.get("fix")
            if fix:
                # the second OCR engine is an independent witness for wording the reader took from the scan
                similarity = round(max(contained(fix, span), contained(fix, tesseract)), 3)
                status = "scan_correction_ocr_supported" if similarity >= 0.8 else "scan_correction_single_reader"
                source_text = fix
            else:
                similarity = round(contained(span, tesseract), 3)
                status = "ocr_engines_agree" if similarity >= 0.9 else "ocr_unverified"
                source_text = span
            ref = mapped(item.get("c"))
            exact = core_terms.get(term_key(item.get("en"))) or core_terms.get(term_key(item.get("th")))
            record = {
                "id": identifier, "source_id": source_id(page_id), "volume_id": page_id.rsplit("-p", 1)[0],
                "page_id": page_id, "pdf_page": int(page_id[-4:]), "printed_page": page.get("printed_page"),
                "locator": (item.get("loc") + "; " if item.get("loc") else "") + f"paddle OCR lines {item['L']}",
                "source_text": source_text, "kind": kind, "item_type": item["t"],
                "label": item.get("en") or item.get("th") or item.get("g"),
                "terms": {"th": item.get("th"), "en": item.get("en")}, "gloss_en": item.get("g"),
                "provenance": {"basis": "source", "source_text_status": status, "similarity": similarity,
                               "ocr_lines": str(item["L"]), "ocr_text": span if fix else None,
                               "ocr_sha256": sha("\n".join(lines).encode("utf-8")),
                               "reader": page["reader_file"]},
                "concept_mapping": {"ref": ref, "status": "proposed" if ref else "index_only",
                                    "exact_core_label_match": exact},
                "audit": [], "reader_concern": item.get("concern"), "review_status": "pending_editorial",
                "_span": span, "_audit_hint": item.get("audit", [])}
            for extra in ("formula", "visual"):
                if item.get(extra):
                    value = dict(item[extra])
                    if "concepts" in value:
                        value["concepts"] = [mapped(c) for c in value["concepts"]]
                    record[extra] = value
            page_items.append(record)
        _link_audit(page_items, claims)
        for index, relation in enumerate(page.get("rels", []), 1):
            evidence = [local.get(n) for n in relation.get("e", [])]
            if None in evidence or not evidence:
                problems.append(f"{page_id} relation {index}: unknown evidence item")
                continue
            states = [a["state"] for i in page_items if i["id"] in evidence for a in i["audit"]]
            relationships.append({
                "id": f"{page_id}-r{index:02d}", "page_id": page_id, "from": mapped(relation["s"]),
                "to": mapped(relation["to"]), "type": relation["type"], "direction": "from_to",
                "basis": relation.get("basis", "source"), "evidence_item_ids": evidence,
                "review_status": ("quarantined" if "quarantined_unresolved" in states else
                                  "needs_audit_reconciliation" if "admitted_correction" in states else "pending_editorial")})
        content = {i for i, line in enumerate(lines, 1) if len(squash(line)) >= 8}
        weight = lambda numbers: sum(len(squash(lines[i - 1])) for i in numbers)
        coverage.append({"page_id": page_id, "mode": "extract", "stratum": entry["stratum"],
                         "page_kind": page.get("page_kind"), "printed_page": page.get("printed_page"),
                         "items": len(page_items), "audit_claims": len(claims),
                         "line_coverage": round(weight(content & used) / max(weight(content), 1), 3),
                         "uncovered_lines": sorted(content - used), "note": page.get("note")})
        for record in page_items:
            del record["_span"], record["_audit_hint"]
        inventory += sorted(page_items, key=lambda r: r["id"])
    referenced = Counter()
    for item in inventory:
        ref = item.get("concept_mapping", {}).get("ref")
        refs = [ref, *item.get("visual", {}).get("concepts", [])]
        referenced.update(r[4:] for r in refs if r and r.startswith("new:"))
    for relation in relationships:
        referenced.update(r[4:] for r in (relation["from"], relation["to"]) if r.startswith("new:"))
    proposed = []
    for key in sorted(proposals):
        row = {k: v for k, v in proposals[key].items() if k not in ("_labels", "reader_file")}
        names = proposals[key]["_labels"]
        row["core_label_collision"] = sorted({core_terms[n] for n in names if n in core_terms})
        row["references"] = referenced[key]
        row["status"] = "proposed_no_permanent_id"
        proposed.append(row)
    near = []
    for i, a in enumerate(proposed):
        for b in proposed[i + 1:]:
            score = SequenceMatcher(None, term_key(a.get("en")), term_key(b.get("en")), autojunk=False).ratio()
            if score >= 0.82:
                near.append({"a": a["key"], "b": b["key"], "score": round(score, 3)})
    report = summarize(inventory, relationships, proposed, coverage, merge_log, near, audit, selection)
    write(id_path, issued)
    for name, value in (("pilot-inventory.json", inventory), ("pilot-relationships.json", relationships),
                        ("pilot-proposed-concepts.json", proposed), ("pilot-page-coverage.json", coverage),
                        ("pilot-report.json", report), ("pilot-build-problems.json", problems)):
        write(out / name, value)
    return {"items": len(inventory), "relationships": len(relationships), "proposed": len(proposed),
            "pages": len(coverage), "problems": len(problems)}


def _link_audit(items, claims):
    """Attach Fact Audit records to items by text overlap; the source wording is never replaced."""
    for claim in claims:
        for item in items:
            span = item.get("_span", item["source_text"])
            a, b = squash(claim["original_thai"]), squash(span)
            overlap = max(contained(claim["original_thai"], span), contained(span, claim["original_thai"]) if len(b) >= 25 else 0)
            same_claim = item.get("existing_claim_id") == claim["claim_id"]
            hinted = claim["claim_id"] in item.get("_audit_hint", [])
            if same_claim or hinted or (a and len(b) >= 12 and overlap >= 0.6):
                item["audit"].append({"claim_id": claim["claim_id"], "verdict": claim["verdict"], "state": claim["state"],
                                      "linked_by": "existing_claim_id" if same_claim else "reader" if hinted else "text_overlap",
                                      "overlap": round(overlap, 3),
                                      "reviewed_correction": claim["finding"] if claim["state"] == "admitted_correction" else None,
                                      "unadmitted_finding": claim["finding"] if claim["state"] == "quarantined_unmapped" else None})
    for item in items:
        states = {a["state"] for a in item["audit"]}
        if "quarantined_unresolved" in states:
            item["review_status"] = "quarantined"
        elif "admitted_correction" in states:
            item["review_status"] = "has_reviewed_correction"
        elif "quarantined_unmapped" in states:
            item["review_status"] = "audit_finding_awaiting_mapping"


def summarize(inventory, relationships, proposed, coverage, merge_log, near, audit, selection):
    fresh = [i for i in inventory if "reused_from" not in i["provenance"]]
    counts = lambda values: dict(sorted(Counter(values).items()))
    repeats = defaultdict(list)
    for item in inventory:
        key = term_key(item.get("label"))
        if key and item["kind"] in ("concept", "terminology", "classification"):
            repeats[key].append(item["id"])
    pages = [p["page_id"] for p in selection["pages"]]
    claims = [c for p in pages for c in audit.get(p, [])]
    linked = {a["claim_id"] for i in inventory for a in i["audit"]}
    extracted = [c for c in coverage if c["mode"] == "extract"]
    return {
        "pages": {"total": len(coverage), "extracted": len(extracted),
                  "reused_from_existing_inventories": len(coverage) - len(extracted),
                  "by_discipline": counts(discipline(p) for p in pages),
                  "by_stratum": counts(c["stratum"] for c in coverage)},
        "items": {"total": len(inventory), "new": len(fresh), "reused": len(inventory) - len(fresh),
                  "by_item_type": counts(i["item_type"] for i in inventory),
                  "by_contract_kind": counts(i["kind"] for i in inventory),
                  "source_text_status_new": counts(i["provenance"]["source_text_status"] for i in fresh),
                  "review_status": counts(i["review_status"] for i in inventory)},
        "extraction_coverage": {
            "mean_line_coverage": round(sum(c["line_coverage"] for c in extracted) / max(len(extracted), 1), 3),
            "lowest": [[c["page_id"], c["line_coverage"]] for c in sorted(extracted, key=lambda c: c["line_coverage"])[:5]],
            "measure": "share of OCR characters (lines of 8+ characters) cited by at least one item; headers, credits and diagram debris count against it"},
        "concepts": {
            "existing_matches": counts(i["concept_mapping"]["ref"] for i in fresh
                                       if (i["concept_mapping"]["ref"] or "").startswith("G")),
            "items_mapped_existing": sum((i["concept_mapping"]["ref"] or "").startswith("G") for i in fresh),
            "items_mapped_proposed": sum((i["concept_mapping"]["ref"] or "").startswith("new:") for i in fresh),
            "items_index_only": sum(not i["concept_mapping"]["ref"] for i in fresh),
            "proposed_new": len(proposed), "proposed_by_category": counts(p.get("category") or "gap" for p in proposed),
            "proposed_cited_by_one_item_or_edge": sorted(p["key"] for p in proposed if p["references"] <= 1)},
        "relationships": {"total": len(relationships), "by_type": counts(r["type"] for r in relationships),
                          "by_basis": counts(r["basis"] for r in relationships),
                          "by_review_status": counts(r["review_status"] for r in relationships)},
        "duplicates": {"proposals_merged": merge_log, "near_duplicate_proposals": near,
                       "proposals_colliding_with_core": [p["key"] for p in proposed if p["core_label_collision"]],
                       "repeated_labels": {k: v for k, v in sorted(repeats.items()) if len(v) > 1}},
        "scientific": {"audit_claims_on_pilot_pages": len(claims), "by_state": counts(c["state"] for c in claims),
                       "claims_linked_to_items": len(linked),
                       "claims_without_item": sorted(c["claim_id"] for c in claims if c["claim_id"] not in linked),
                       "unaudited_reader_concerns": [{"item": i["id"], "concern": i["reader_concern"]}
                                                     for i in inventory if i.get("reader_concern")]},
    }


def validate(out):
    errors, warnings = [], []
    data = core()
    selection = load(out / "selection.json")
    inventory = load(out / "pilot-inventory.json")
    relationships = load(out / "pilot-relationships.json")
    proposed = load(out / "pilot-proposed-concepts.json")
    coverage = load(out / "pilot-page-coverage.json")
    errors += load(out / "pilot-build-problems.json")
    ids = Counter(i["id"] for i in inventory)
    errors += [f"duplicate inventory id {i}" for i, n in ids.items() if n > 1]
    concept_ids = {c["id"] for c in data["concepts"]}
    keys = {p["key"] for p in proposed}
    categories = {c["id"] for c in data["categories"]}
    node_types = set(data["vocabulary"]["node_types"])
    relation_types = set(data["vocabulary"]["relationship_types"])
    page_ids = {p["page_id"] for p in selection["pages"]}
    errors += [f"page not accounted for: {p}" for p in page_ids - {c["page_id"] for c in coverage}]
    known = lambda ref: ref in concept_ids or (ref.startswith("new:") and ref[4:] in keys)
    for row in coverage:
        if row["page_kind"] not in PAGE_KINDS:
            errors.append(f"{row['page_id']}: page kind {row['page_kind']}")
        if row["page_kind"] not in NON_CONTENT and not row["items"]:
            errors.append(f"{row['page_id']}: content page without items")
        if row["line_coverage"] is not None and row["line_coverage"] < 0.5:
            warnings.append(f"{row['page_id']}: line coverage {row['line_coverage']}")
    offsets = defaultdict(Counter)
    for row in coverage:
        printed = str(row.get("printed_page") or "")
        if printed.isdigit():
            offsets[row["page_id"].rsplit("-p", 1)[0]][int(row["page_id"][-4:]) - int(printed)] += 1
    for volume, seen in offsets.items():
        if len(seen) > 1:
            warnings.append(f"{volume}: printed/PDF page offsets differ {dict(seen)}")
    for item in inventory:
        where = item["id"]
        if not re.fullmatch(re.escape(item["page_id"]) + r"-i\d{3}", where) or item["page_id"] not in page_ids:
            errors.append(f"{where}: bad id or page")
        for field in ("source_id", "locator", "source_text", "kind", "item_type"):
            if not str(item.get(field) or "").strip():
                errors.append(f"{where}: empty {field}")
        if item["source_id"] != source_id(item["page_id"]):
            errors.append(f"{where}: source id does not match page")
        if "reused_from" in item["provenance"]:
            continue
        if ITEM_TYPES.get(item["item_type"]) != item["kind"]:
            errors.append(f"{where}: kind does not follow item type")
        if item["item_type"] in NEEDS_TERMS and not (item["terms"]["th"] and item["terms"]["en"]):
            errors.append(f"{where}: {item['item_type']} needs Thai and English terms")
        if not item.get("gloss_en"):
            errors.append(f"{where}: no English gloss")
        ref = item["concept_mapping"]["ref"]
        if ref and not known(ref):
            errors.append(f"{where}: unknown concept reference {ref}")
        exact = item["concept_mapping"]["exact_core_label_match"]
        if exact and ref != exact:
            warnings.append(f"{where}: label equals Core {exact} but mapped to {ref}")
        if item["provenance"]["source_text_status"] == "scan_correction_single_reader" and item["provenance"]["similarity"] < 0.5:
            warnings.append(f"{where}: scan wording has little OCR support, check the scan ({item['provenance']['similarity']})")
        if item["item_type"] == "formula":
            formula = item.get("formula") or {}
            if not formula.get("notation") or not formula.get("variables") or not formula.get("applicability"):
                errors.append(f"{where}: formula needs notation, variables and applicability")
            elif any(not v.get("symbol") or not v.get("meaning") or "unit" not in v for v in formula["variables"]):
                errors.append(f"{where}: variable needs symbol, meaning and unit (null if none)")
        if item["item_type"] in VISUALS:
            visual = item.get("visual") or {}
            if not visual.get("subject") or not visual.get("purpose") or not visual.get("concepts"):
                errors.append(f"{where}: visual needs subject, purpose and concepts")
            errors += [f"{where}: unknown visual concept {c}" for c in visual.get("concepts", []) if not known(c)]
        for link in item["audit"]:
            if link["state"] == "quarantined_unresolved" and (item["review_status"] != "quarantined" or link["reviewed_correction"]):
                errors.append(f"{where}: quarantined claim promoted")
    for row in relationships:
        if row["type"] not in relation_types and not row["type"].startswith("proposed:"):
            errors.append(f"{row['id']}: relationship type {row['type']}")
        errors += [f"{row['id']}: unknown endpoint {row[k]}" for k in ("from", "to") if not known(row[k])]
        if row["from"] == row["to"]:
            errors.append(f"{row['id']}: self relationship")
        if row["basis"] not in ("source", "inferred"):
            errors.append(f"{row['id']}: basis {row['basis']}")
        errors += [f"{row['id']}: missing evidence item {e}" for e in row["evidence_item_ids"] if e not in ids]
    edges = Counter((r["from"], r["type"], r["to"]) for r in relationships)
    warnings += [f"relationship repeated {n}x: {k}" for k, n in edges.items() if n > 1]
    for row in proposed:
        if not row.get("en") or not row.get("th") or row.get("type") not in node_types:
            errors.append(f"proposal {row['key']}: needs en, th and a Core node type")
        if row.get("category") is not None and row["category"] not in categories:
            errors.append(f"proposal {row['key']}: unknown category {row['category']}")
        if row.get("category") is None and not row.get("gap"):
            errors.append(f"proposal {row['key']}: no category and no gap note")
        if row["core_label_collision"]:
            warnings.append(f"proposal {row['key']}: label already in Core {row['core_label_collision']}")
        if not row["references"]:
            warnings.append(f"proposal {row['key']}: unused")
        if re.fullmatch(r"G\d+", row["key"]):
            errors.append(f"proposal {row['key']}: permanent IDs are not allocated here")
    _, claims = audit_index()
    unresolved = sum(c["verdict"] == "unresolved" for c in claims.values())
    if unresolved != 41:
        errors.append(f"expected 41 unresolved audit claims, found {unresolved}")
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["ledger", "select", "packet", "build", "validate"])
    parser.add_argument("out", type=Path, nargs="?", default=TOOLS / "extraction" / "pilot")
    args = parser.parse_args()
    out = args.out.resolve()
    if args.command == "ledger":
        rows = ledger()
        write(out / "corpus-page-ledger.json", rows)
        print(json.dumps({"pages": len(rows), **Counter(r["disposition"] for r in rows)}))
    elif args.command == "select":
        if (out / "selection.json").exists():
            sys.exit("selection.json exists; delete it to reselect")
        chosen = select(ledger())
        write(out / "selection.json", chosen)
        print("\n".join(f"{p['page_id']} {p['stratum']}" for p in chosen["pages"]))
    elif args.command == "packet":
        print(json.dumps(packet(out)))
    elif args.command == "build":
        print(json.dumps(build(out)))
    else:
        errors, warnings = validate(out)
        print("\n".join([*(f"ERROR {e}" for e in errors), *(f"WARN {w}" for w in warnings)]))
        print(f"{'FAIL' if errors else 'PASS'}: {len(errors)} error(s), {len(warnings)} warning(s)")
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
