"""Phase C: incremental claim review of the pages awaiting claim review (issue 3).

Subcommands (run from anywhere; paths are resolved from this file):
  plan                       create factual-audit-claude-progress.json (ordered batches of ~20 pages) if absent
  packet BATCH OUTDIR        write the reader packet (OCR text, flags, page facts) for BATCH into OUTDIR
  build BATCH READER.json    validate the reader output and write NEW files:
                               factual-audit-claude-BATCH.register.json      (schema-1 register rows)
                               factual-audit-claude-BATCH.scan-checked.json  (staged + mapped claims, scan packet)
                               factual-audit-claude-BATCH.extraction.json    (per-page screening + extracted claims, screened only)
                               factual-audit-claude-BATCH.quarantine.json    (unmapped / unresolved claims)
  checkpoint BATCH KEY=VALUE...  record batch state + file hashes in the progress file

The reader output is produced by a reading pass over the page OCR and scan crops; this script only
checks and transforms it. Original Thai is kept as printed; no claim is marked verified here.
"""
import copy, hashlib, json, re, sys, unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

T = Path(__file__).resolve().parent
ROOT = T.parent
sys.path.insert(0, str(T))
sys.path.insert(0, str(ROOT / "03_Atlas_Core"))
C = T / "factual-audit-cutover-2026-12-04"
OCR = ROOT / "02_OCR" / "outputs" / "ocr"
PROGRESS = T / "factual-audit-claude-progress.json"
BASE_SNAPSHOT = "v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64"
VERDICTS = {"supported", "correct", "qualify", "update", "correct_and_update", "unresolved"}
KINDS = {"body", "figures", "exercises", "front_matter", "title", "bibliography", "blank", "other"}
AUDIT_DATE = "2026-12-05"


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def dump(p, v, new=True):
    p = Path(p)
    if new and p.exists():
        sys.exit(f"Refusing to overwrite {p}")
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm(s):
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace("ํา", "ำ")  # nikhahit + sara aa (Tesseract) -> sara am
    return re.sub(r"\s+", "", s).lower()


def screening_pages():
    return {p["page_id"]: p for p in load(C / "screening-v2/pages.json")["pages"]}


def plan():
    if PROGRESS.exists():
        sys.exit("progress file exists")
    cov = load(C / "staged-outputs/tgeo-audit-coverage.json")["pages"]
    order = ["HUM-01", "HUM-02", "HUM-03", "HUM-04", "PHYS-01", "PHYS-02", "PHYS-03", "TECH-01", "TECH-02"]
    pages = sorted((p["page_id"] for p in cov if p["status"] == "awaiting_claim_review"),
                   key=lambda x: (order.index(x.rsplit("-p", 1)[0]), x))
    batches, cur = [], []
    for pid in pages:  # ~20 pages per batch, never crossing a volume
        if cur and (len(cur) == 20 or cur[0].rsplit("-p", 1)[0] != pid.rsplit("-p", 1)[0]):
            batches.append(cur); cur = []
        cur.append(pid)
    batches.append(cur)
    # merge a trailing short batch (<8 pages) of a volume into the previous batch of the same volume
    merged = []
    for b in batches:
        if merged and len(b) < 8 and merged[-1][0].rsplit("-p", 1)[0] == b[0].rsplit("-p", 1)[0]:
            merged[-1] += b
        else:
            merged.append(b)
    prog = {"issue": 3, "created": AUDIT_DATE, "rule": "pages with coverage status awaiting_claim_review, volume order",
            "total_pages": len(pages), "base_snapshot": BASE_SNAPSHOT, "active_snapshot": BASE_SNAPSHOT,
            "batches": {f"C{i + 1:02d}": {"pages": b, "status": "planned"} for i, b in enumerate(merged)},
            "last_page_id": None, "counts": {"pages_done": 0, "register_claims": 0, "ingested": 0, "quarantined": 0}}
    dump(PROGRESS, prog)
    print(json.dumps({"batches": len(merged), "pages": len(pages), "sizes": [len(b) for b in merged]}))


def page_facts(pid, scr):
    p = scr[pid]
    meta = load(OCR / "batch/300dpi" / pid / "page.json")
    return p, meta


def packet(batch, outdir):
    prog = load(PROGRESS)
    pages = prog["batches"][batch]["pages"]
    scr = screening_pages()
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    lines = [f"# Packet {batch}: {len(pages)} pages", ""]
    for pid in pages:
        p, meta = page_facts(pid, scr)
        text = (OCR / "batch/300dpi" / pid / "paddle.txt").read_text("utf-8").splitlines()
        flagged = {}
        for f in p.get("ocr_flagged_line_examples", []):
            if f["engine"] == "paddle":
                flagged.setdefault(f["line_number"], set()).add(f["reason"])
        cands = [c["quote"] for c in p.get("validated_model_candidates", [])]
        lines += [f"## {pid}  (pdf_page {meta['pdf_page']}, pdf '{meta['pdf']}', screening {p['screening_status']})",
                  f"scan: {OCR / 'batch/300dpi' / pid / 'scan.png'}",
                  f"tesseract: {OCR / 'batch/300dpi' / pid / 'tesseract.txt'}"]
        if cands:
            lines.append("model leads (unverified): " + " | ".join(cands))
        for i, t in enumerate(text, 1):
            mark = f"  <<{','.join(sorted(flagged[i]))}>>" if i in flagged else ""
            lines.append(f"{i:3d}: {t}{mark}")
        lines.append("")
    (out / f"{batch}-packet.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"batch": batch, "pages": len(pages), "packet": str(out / f"{batch}-packet.md"),
                      "chars": sum(len(x) for x in lines)}))


def concept_ids():
    snap = T / "atlas-snapshots" / BASE_SNAPSHOT
    return {c["id"]: c["label"].get("en") for c in load(snap / "concepts.json")}


def ocr_match(pid, quote):
    """Best normalized similarity of the quote against each OCR engine's text (sliding window)."""
    q = norm(quote)
    best = 0.0
    for eng in ("paddle", "tesseract"):
        t = norm((OCR / "batch/300dpi" / pid / f"{eng}.txt").read_text("utf-8"))
        if q and q in t:
            return 1.0, eng
        step = max(1, len(q) // 4)
        for i in range(0, max(1, len(t) - len(q) + 1), step):
            r = SequenceMatcher(None, q, t[i:i + len(q)], autojunk=False).ratio()
            if r > best:
                best, beng = r, eng
    return round(best, 3), (beng if best else None)


def build(batch, reader):
    from atlas_ingest import read, source_pages
    from stage_factual_audit import stage
    prog = load(PROGRESS)
    pages = prog["batches"][batch]["pages"]
    data = load(reader)
    scr = screening_pages()
    labels = concept_ids()
    errors, rows, extraction, quarantine, mapping, ocrcheck = [], [], {}, {}, {}, {}
    existing = {c["claim_id"] for c in load(C / "staged-outputs/tgeo-correction-register.json")["claims"]}
    # evidence reuse: prior 2026-12-02 register + earlier batch registers (+ earlier claims in this reader file)
    reuse = {c["claim_id"]: c.get("evidence", []) for c in load(C / "staged-outputs/tgeo-correction-register.json")["claims"]}
    for f in sorted(T.glob("factual-audit-claude-C*.register.json")):
        reuse.update({c["claim_id"]: c.get("evidence", []) for c in load(f)["claims"]})
    for pg in data["pages"]:
        reuse.update({r["claim_id"]: r.get("evidence", []) for r in pg.get("register", []) if r.get("evidence")})
    for pg in data["pages"]:
        for r in pg.get("register", []):
            if r.get("reused_from") and not r.get("evidence"):
                if not reuse.get(r["reused_from"]):
                    errors.append(f"{r.get('claim_id')}: reused_from {r['reused_from']} has no evidence to reuse")
                else:
                    r["evidence"] = copy.deepcopy(reuse[r["reused_from"]])
    # dead evidence links: require a fresh urlcheck beside the reader output (BATCH-urls.json)
    urls = Path(reader).with_name(f"{batch}-urls.json")
    if not urls.exists() or urls.stat().st_mtime < Path(reader).stat().st_mtime:
        errors.append(f"run factual-audit-claude-urlcheck.py on the current reader output first ({urls.name})")
    else:
        unresolved_ids = {r["claim_id"] for pg in data["pages"] for r in pg.get("register", []) if r.get("verdict") == "unresolved"}
        for cid, codes in load(urls).get("no_reachable_source", {}).items():
            if cid not in unresolved_ids and codes:
                errors.append(f"{cid}: no reachable evidence URL {codes}")
    got = {p["page_id"] for p in data["pages"]}
    if got != set(pages):
        errors.append(f"pages mismatch: missing {sorted(set(pages) - got)} extra {sorted(got - set(pages))}")
    for pg in data["pages"]:
        pid = pg["page_id"]
        if pid not in scr:
            continue
        p, meta = page_facts(pid, scr)
        if pg.get("page_kind") not in KINDS:
            errors.append(f"{pid}: page_kind {pg.get('page_kind')}")
        extraction[pid] = {"page_kind": pg.get("page_kind"), "screen": pg.get("screen"),
                           "extracted": pg.get("extracted", []), "note": pg.get("note"),
                           "status": "screened_only" if not pg.get("register") else "claims_reviewed"}
        seen = set()
        for r in pg.get("register", []):
            cid = r.get("claim_id", "")
            if not re.fullmatch(re.escape(pid) + r"-c[0-9]{2,}", cid) or cid in existing or cid in seen:
                errors.append(f"{pid}: bad or duplicate claim_id {cid}")
                continue
            seen.add(cid)
            if r.get("verdict") not in VERDICTS:
                errors.append(f"{cid}: verdict {r.get('verdict')}")
            for k in ("original_thai", "english_gloss", "locator", "subject"):
                if not (isinstance(r.get(k), str) and r[k].strip()):
                    errors.append(f"{cid}: missing {k}")
            if r.get("verdict") not in ("unresolved",) and not r.get("evidence"):
                errors.append(f"{cid}: no evidence")
            for e in r.get("evidence", []):
                if not str(e.get("url", "")).startswith(("http://", "https://")) or not e.get("locator"):
                    errors.append(f"{cid}: evidence without url/locator")
            if r.get("verdict") not in ("supported", "unresolved") and not r.get("finding"):
                errors.append(f"{cid}: correction without finding")
            if not r.get("scan_checked"):
                errors.append(f"{cid}: original_thai not scan-checked")
            cpt = r.get("concept_id")
            if cpt is not None and cpt not in labels:
                errors.append(f"{cid}: unknown concept {cpt}")
            score, eng = ocr_match(pid, r.get("original_thai", ""))
            ocrcheck[cid] = {"ocr_similarity": score, "engine": eng}
            row = {"claim_id": cid, "subject": r["subject"], "page_id": pid, "region_ids": [],
                   "pdf_file": meta["pdf"], "pdf_page": meta["pdf_page"], "printed_page": r.get("printed_page"),
                   "locator": r["locator"], "scan_path": f"batch/300dpi/{pid}/scan.png",
                   "scan_status": "visually_verified", "original_thai": r["original_thai"],
                   "english_gloss": r["english_gloss"], "verdict": r["verdict"],
                   "issue_types": r.get("issue_types", []), "ocr_note": r.get("ocr_note"),
                   "finding": r.get("finding"), "suggested_thai": r.get("suggested_thai"),
                   "uncertainty": r.get("uncertainty"), "evidence": r.get("evidence", [])}
            if r.get("reused_from"):
                row["reused_from"] = r["reused_from"]
            rows.append(row)
            mapping[cid] = {"concept_id": cpt, "rationale": r.get("concept_rationale"),
                            "reference_date": r.get("reference_date"), "qualification": r.get("qualification")}
    low = {k: v for k, v in ocrcheck.items() if v["ocr_similarity"] < 0.85}
    if errors:
        sys.exit("STOP, nothing written:\n" + "\n".join(errors))
    register = {"title": f"Claude Fact Audit register, batch {batch}", "schema_version": 1, "audit_date": AUDIT_DATE,
                "status": "claims_reviewed", "provenance": {"batch": batch, "reader_output_sha256": sha(reader),
                                                             "pages": pages}, "claims": rows}
    core_dir = ROOT / "03_Atlas_Core" / "data"
    manifest = read(core_dir / "manifest.json")
    core = {k: read(core_dir / v) for k, v in manifest["files"].items()}
    staged = stage(register, core, read(OCR / "sources.json"), OCR)
    derived = []
    for claim in staged:
        cid, m = claim["id"], mapping[claim["id"]]
        rec = claim["audit_handoff"]["record"]
        if m["concept_id"] is None:
            quarantine[cid] = {"batch": batch, "reason": "unmapped: no existing Core concept fits; left for ChatGPT Ingestion"}
            continue
        if rec["verdict"] == "unresolved":
            quarantine[cid] = {"batch": batch, "reason": "unresolved scientific verdict"}
            continue
        scan = OCR / rec["scan_path"]
        claim["subject"] = {"id": m["concept_id"], "label": labels[m["concept_id"]]}
        claim["audit_handoff"]["concept_review"] = {"status": "proposed", "rationale": m["rationale"] or "Claude concept identification"}
        claim["audit_handoff"]["scan_packet"] = {
            "schema_version": 1, "scan_sha256": sha(scan),
            "record": {"claim_id": cid, "page_id": claim["page_id"], "source_id": claim["source_id"],
                       "pdf_page": claim["pdf_page"], "printed_page": claim.get("printed_page"),
                       "locator": claim["locator"], "region_ids": [], "scan_path": rec["scan_path"],
                       "previous_staged_quote": claim["quote"], "scan_excerpt": claim["quote"],
                       "quote_update_required": False, "original_thai": rec["original_thai"],
                       "scan_differs_from_original_thai": False,
                       "scan_note": f"Scan-checked by the batch reader; OCR similarity {ocrcheck[cid]['ocr_similarity']} ({ocrcheck[cid]['engine']}).",
                       "reference_date": m["reference_date"], "qualification": m["qualification"],
                       "evidence": rec.get("evidence", []),
                       "proposed_subject": {"id": m["concept_id"], "label": labels[m["concept_id"]]},
                       "mapping_note": m["rationale"], "reviewer": "Claude (visual scan check)"}}
        derived.append(claim)
    names = {k: T / f"factual-audit-claude-{batch}.{k}.json" for k in ("register", "scan-checked", "extraction", "quarantine")}
    for p in names.values():
        if p.exists():
            sys.exit(f"STOP: {p.name} exists")
    dump(names["register"], register)
    dump(names["scan-checked"], derived)
    dump(names["extraction"], {"batch": batch, "date": AUDIT_DATE, "scientific_status": "screened_only_unless_in_register",
                               "ocr_check": ocrcheck, "pages": extraction})
    dump(names["quarantine"], {"batch": batch, "date": AUDIT_DATE, "count": len(quarantine), "claims": quarantine})
    print(json.dumps({"register": len(rows), "ingest_candidates": len(derived), "quarantined": len(quarantine),
                      "low_ocr_similarity": low}, ensure_ascii=False))


def checkpoint(batch, *kv):
    prog = load(PROGRESS)
    b = prog["batches"][batch]
    for item in kv:
        k, v = item.split("=", 1)
        try:
            v = json.loads(v)
        except ValueError:
            pass
        b[k] = v
    files = sorted(T.glob(f"factual-audit-claude-{batch}*"))
    b["files"] = {f.name: sha(f) for f in files}
    b["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if b.get("status") in ("built", "delivered", "activated", "delivered_not_activated"):
        done = [x for x in prog["batches"].values() if x.get("status") in ("built", "delivered", "activated", "delivered_not_activated")]
        prog["counts"]["pages_done"] = sum(len(x["pages"]) for x in done)
        for k, src in (("register_claims", "register"), ("ingested", "ingested"), ("quarantined", "quarantined")):
            prog["counts"][k] = sum(int(x.get(src) or 0) for x in done)
        prog["last_page_id"] = b["pages"][-1]
    current = T / "atlas-snapshots" / "CURRENT.json"
    if current.exists():
        prog["active_snapshot"] = load(current)["version"]
    dump(PROGRESS, prog, new=False)
    print(json.dumps({batch: {k: v for k, v in b.items() if k not in ("pages", "files")}}, ensure_ascii=False))


def auto(batch):
    """Checkpoint a delivered batch from its own files (delivery, register, quarantine)."""
    d = load(T / f"factual-audit-claude-{batch}.delivery.json")
    reg = load(T / f"factual-audit-claude-{batch}.register.json")["claims"]
    q = load(T / f"factual-audit-claude-{batch}.quarantine.json")["count"]
    status = "activated" if d.get("activated") else "delivered_not_activated"
    checkpoint(batch, f"status={status}", f"snapshot={d['new_version']}", f"previous={d['previous_version']}",
               f"register={len(reg)}", f"ingested={d['claims']}", f"quarantined={q}")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    {"plan": plan, "packet": packet, "build": build, "checkpoint": checkpoint, "auto": auto}[cmd](*args)
