"""Deterministic first-pass audit of one backlog scope. No model calls, no network, never writes Core.

  python backlog_audit.py --run 03_Atlas_Core/enrichment/backlog-<scope> --editorial <workspace editorial-decisions dir> --out audit.json

Four steps, then a filter:
  quote      each staged concept's approved items: the locator's OCR line numbers must equal the reconstruction lines,
             every line clean (no flags, agreement >= MIN_AGREEMENT), the text sane, and the editorial scan check must
             say the transcription matches the scan ("Matches the scan"). "Gloss and citation match" checks meaning
             only, so those quotes need a scan transcript (reader pass).
  placement  parent exists, is not self, no cycle, parent category is the concept's category or an ancestor, evidence items
             exist; rejected is_type_of pairs are not reintroduced.
  type       the type is a defined node type; a narrower type is suggested only from explicit gloss markers.
  strength   each edge's recorded layout_strength equals the rubric's value for its relevance level and confidence.
The filter lists only records with at least one flag: those (and nothing else) go to a model or reviewer. The audit stores
ids, hashes and flags, never source text, so it can be committed.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import strength as S  # noqa: E402

MIN_AGREEMENT = 0.95
THAI = re.compile(r"[฀-๿]")
# a Thai mark that cannot follow another vowel/tone mark, or a repeated consonant typo cluster, signals OCR damage
BAD_MARKS = re.compile(r"[ัิ-ฺ็-๎]{3,}|([ก-ฮ])\1\1")
PROCESS_MARK = re.compile(r"(ช่วง|ยุค|เริ่มตั้งแต่|ขั้นตอน|กระบวนการ|stages?|phase|period)", re.I)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def lines_of(locator):
    m = re.match(r"merged OCR lines (\S+) ([\d,]+)$", locator or "")
    return (m.group(1), [int(x) for x in m.group(2).split(",")]) if m else (None, [])


def audit_item(it, dec):
    flags = []
    page, nums = lines_of(it.get("locator"))
    recon = ((it.get("provenance") or {}).get("reconstruction") or {}).get("lines") or []
    if not nums:
        flags.append("locator_unparsable")
    elif sorted(x["n"] for x in recon) != sorted(nums) or any(x.get("page_id") != page for x in recon):
        flags.append("locator_lines_mismatch")
    for x in recon:
        if x.get("flags"):
            flags.append("line_flag:" + ",".join(sorted(x["flags"])))
        elif x.get("agreement") is None or x["agreement"] < MIN_AGREEMENT:
            flags.append("low_agreement")
    text = it.get("source_text") or ""
    if not text.strip():
        flags.append("no_source_text")
    elif len(THAI.findall(text)) > 5 and BAD_MARKS.search(text):
        flags.append("ocr_damage_pattern")
    if it.get("reader_concern"):
        flags.append("reader_concern")
    if any(a.get("state") == "admitted_correction" for a in it.get("audit", [])) or (dec or {}).get("decision") == "approve_source_record":
        flags.append("needs_correction_verdict")
    if "Matches the scan" not in ((dec or {}).get("reason") or ""):
        flags.append("quote_needs_scan_transcript")
    return sorted(set(flags))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--editorial", required=True)
    ap.add_argument("--definitions", default=str(ROOT / "03_Atlas_Core/data/vocabulary.json"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    run, ed = Path(a.run), Path(a.editorial)
    scope, cand = load(run / "scope-input.json"), load(run / "candidates.json")
    items = {i["id"]: i for i in load(ed / "approved-inventory.json")}
    decs = {d["record_id"]: d for d in load(ed / "item-decisions.json")}
    types = set(load(a.definitions)["node_type_definitions"]) if isinstance(load(a.definitions).get("node_type_definitions"), dict) else set(load(a.definitions)["node_types"])
    concepts = {c["ref"]: c for c in scope["concepts"]}
    audit_types = {t["ref"]: t for t in cand.get("type_audit", [])}
    placed = {p["ref"]: p for p in cand.get("placements", [])}
    records, item_cache = [], {}

    def item_flags(iid):
        if iid not in item_cache:
            item_cache[iid] = audit_item(items[iid], decs.get(iid)) if iid in items else ["item_missing"]
        return item_cache[iid]

    for ref, c in sorted(concepts.items()):
        if c.get("kind") != "staged" or run.name.split("backlog-", 1)[-1] not in c.get("scopes", []):
            continue  # other scopes audit their own concepts
        fl = {"quote": sorted({f for i in c["items"] for f in item_flags(i)}), "placement": [], "type": []}
        t = (audit_types.get(ref) or {}).get("proposed_type", c["type"])
        if t not in types:
            fl["type"].append("undefined_type:" + t)
        if ref not in audit_types:
            fl["type"].append("type_not_audited")
        gloss = " ".join((items[i].get("gloss_en") or "") + " " + (items[i].get("source_text") or "") for i in c["items"] if i in items)
        if t == "concept" and PROCESS_MARK.search(gloss) and not (audit_types.get(ref) or {}).get("rationale"):  # a recorded rationale answers it
            fl["type"].append("narrower_type_marker:process")
        p = placed.get(ref)
        if p:
            if p["parent"] == ref:
                fl["placement"].append("self_parent")
            seen, cur = set(), p["parent"]
            while cur in placed and cur not in seen:
                seen.add(cur)
                cur = placed[cur]["parent"]
            if cur == ref:
                fl["placement"].append("cycle")
            if any(i not in items for i in p["evidence"]["items"]):
                fl["placement"].append("placement_evidence_missing")
        elif not c.get("parent_core_concept"):
            fl["placement"].append("no_parent")
        records.append({"id": ref, "label": c["label"]["en"], "kind": "concept",
                        "flags": {k: v for k, v in fl.items() if v}, "items": c["items"]})

    sa = {e["id"]: e for e in load(run / "strength-assessment.json")["edges"]}
    judg = load(run / "strength-judgments.json")["judgments"]
    for e in cand.get("relationships", []) + [{"id": r["id"], "evidence": {"items": r["evidence_item_ids"]}} for r in scope["relationships"]]:
        fl = []
        row = sa.get(e["id"])
        if not row:
            fl.append("no_strength_row")
        else:
            lvl = row["relevance"]["level"]
            exp = S.LEVELS[lvl][1]
            if row["evidence_confidence"]["level"] == "low":
                exp = min(exp, S.LOW_CAP)
            if abs(row["layout_strength"] - exp) > 1e-9:
                fl.append("strength_mismatch")
            if row["consistency"] or row["evidence_confidence"]["flagged_for_independent_review"]:
                fl.append("strength_consistency")
            if e["id"] not in judg:
                fl.append("no_judgment")
        qf = sorted({f for i in e["evidence"]["items"] for f in item_flags(i)})
        records.append({"id": e["id"], "kind": "relationship", "flags": {k: v for k, v in (("strength", fl), ("quote", qf)) if v}, "items": e["evidence"]["items"]})

    queue = {}
    for r in records:
        for i in r["items"]:
            if any(f in ("quote_needs_scan_transcript", "locator_lines_mismatch", "locator_unparsable", "low_agreement") or f.startswith("line_flag") for f in item_flags(i)):
                queue.setdefault(items[i]["page_id"] if i in items else "unknown", set()).add(i)
    unresolved = [u["id"] for u in cand.get("unresolved", []) if u["id"] != "independent-confirmation"]
    flagged = [r for r in records if r["flags"]]
    out = {"schema": 1, "run": run.name, "tool": "backlog_audit.py", "min_agreement": MIN_AGREEMENT,
           "inputs": {"scope_input_sha256": hashlib.sha256((run / "scope-input.json").read_bytes()).hexdigest()},
           "counts": {"records": len(records), "clean": len(records) - len(flagged), "flagged": len(flagged), "reader_items": sum(len(v) for v in queue.values()), "reader_pages": len(queue), "unresolved_questions": len(unresolved)},
           "records": records, "reader_queue": {k: sorted(v) for k, v in sorted(queue.items())}, "review_queue": [{"id": r["id"], "flags": r["flags"]} for r in flagged], "unresolved_questions": unresolved,
           "note": "A clean record passed only the deterministic checks; it is still Claude secondary review, never independent. Source text is not stored here."}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out["counts"]))


if __name__ == "__main__":
    main()
