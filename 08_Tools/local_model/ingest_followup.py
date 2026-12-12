"""Follow-up to the tables ingestion (PR 56): re-sourced held concepts, and evidence on concepts Core already holds.

  python ingest_followup.py prepare <dir>   # no model calls: drafts both claim sets; text stays in <dir> (workspace)
  (on the PC) followup_paid.py external|scan|review <dir>
  python ingest_followup.py ingest <dir>    # no model calls: appends what passed to 03_Atlas_Core/data
  python ingest_followup.py plan <dir>      # no model calls: what would be admitted, held and why
  python ingest_followup.py fix-prepare <dir> [--name fix-2 --fixes quote-fixes-2.json]  # no model calls: corrections -> <dir>/fix*/ (re-check only those)

Two mechanisms, both deterministic around the model checks:

1. Held concepts (`tables-candidate/held-resolution.json`, one editorial decision per held ref). A concept enters
   only with a textbook passage that names it (exact quote, scan-checked) and a statement that passes the strict
   review. `textbook`: the statement comes from a better passage found by searching the reviewed records for the
   concept's names. `external`: the textbook only names the term (or states it wrongly), so the statement is a
   definition quoted from a reference work; it is admitted only if `followup_paid.py external` found the quote
   verbatim on the fetched page. Its definition goes to scientific_findings.json (with the source URL), separate from
   the textbook claim (claims.json) and the OCR check (scan_check in the manifest): source claim, OCR verification
   and scientific verification stay three records. `reparent` moves existing Core concepts under an admitted one.

2. Evidence on existing concepts. Each table/figure record that the PR 54 candidate attached to a concept becomes an
   evidence claim (subject = that concept): its quote must be exact and supporting on the scan, and a strict review
   must find the statement correct and about that concept. A passing claim is appended to claims.json and to the
   concept's `evidence` and `claims`; the concept's own review state is not changed. Records attached to concepts
   that are not in Core wait (listed in the record).

3. Quote fixes. A concept held only because its quote carries OCR errors gets a corrected quote read from the printed
   scan: `<dir>/quote-fixes.json` ({record id: corrected quote}, workspace only). `fix-prepare` writes `<dir>/fix/`
   (claims.json, review-input.json for just those claims) and updates their hashes in the manifest; the PC then runs
   `followup_paid.py scan|review|export <dir>/fix`, and `results()` lets those verdicts replace the earlier ones for the
   same claim ids. Nothing else is re-sent, so a fix costs a few cents.

Quotes stay on the workspace; Core and the repo get hashes. Idempotent: running `ingest` twice adds nothing.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import build_candidate as bc
import build_tables_candidate as btc
import followup_paid as fp

sys.path.insert(0, str(bc.ROOT / "08_Tools"))
from atlas_ingest import digest, encode  # noqa: E402

OUT = bc.STAGED / "tables-candidate"
DECISIONS = OUT / "held-resolution.json"
MANIFEST = OUT / "followup-manifest.json"
RECORD = OUT / "followup-record.json"
RUN, DATE = "night-01-tables-followup", "2026-12-12"
AUTHORIZATION = ("owner, project thread, 2026-12-12: \"You can figure it out\" (held concepts and evidence records); "
                 "permanent IDs authorized for what passes; Claude review is enough to ingest, as for PR 45/49/56")
NOTE = "Claude model review, not independent; the quotation is held on the workspace."
EVIDENCE_NOTE = "Evidence attachment: scan-checked quote and Claude review, not independent; quotation on the workspace."
PRIOR_PREFIXES = ("ENRC-", "ENRT-", "ENRH-", "ENRE-")


def load(path):
    return bc.load(path)


def save(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def core_files():
    data = bc.CORE / "data"
    files = load(data / "manifest.json")["files"]
    return data, files, {k: load(data / v) for k, v in files.items()}


def cut(text, anchors):
    """The exact passage of `text` from the first anchor to the end of the last one."""
    if not anchors:
        return text
    start = text.find(anchors[0])
    end = text.find(anchors[1], start)
    if start < 0 or end < 0:
        raise SystemExit(f"anchor not found: {anchors}")
    return text[start:end + len(anchors[1])]


class Tree:
    """Labels and first parents of Core concepts, headings folded away, plus the decisions' new concepts."""

    def __init__(self, core, decisions):
        self.label = {c["id"]: c["label"]["en"] for c in core["concepts"]}
        self.th = {c["id"]: c["label"].get("th") for c in core["concepts"]}
        self.parent = {}
        for n in core["navigation"]:
            self.parent.setdefault(n["child"], n["parent"])
        for d in decisions.values():
            if d["action"] in ("textbook", "external"):
                self.label[d["ref"]], self.th[d["ref"]] = d["label"]["en"], d["label"]["th"]
                self.parent[d["ref"]] = d["parent"]

    def ancestors(self, ref):
        out, up = [], self.parent.get(ref)
        while up and up not in out and up != ref:
            out.append(up)
            up = self.parent.get(up)
        return out

    def path(self, ref, include_self=False):
        chain = list(reversed(self.ancestors(ref))) + ([ref] if include_self else [])
        return " > ".join(self.label.get(r, r) for r in chain)


def decisions():
    return {d["ref"]: d for d in load(DECISIONS)["decisions"]}


def all_records():
    """Reviewed prose records and the table/figure records (number-check failures excluded)."""
    prose = {r["id"]: r for r in bc.records()}
    btc.patch()
    tables = {r["id"]: r for r in bc.records()}
    return {**prose, **tables}, set(tables)


def names(record, en, th):
    terms = record.get("terms") or {}
    found = bc.keys(terms.get("en"), terms.get("th")) | bc.keys(record.get("label"), record.get("label"))
    return bool(found & bc.keys(en, th))


def held_claim(d, record):
    printed = record.get("printed_page")
    return {"id": f"ENRH-{record['id']}", "source_id": record["source_id"], "pdf_page": record["pdf_page"],
            "locator": record["locator"], "printed_page": int(printed) if isinstance(printed, str) and printed.isdigit() else None,
            "quote": cut(record["source_text"], d.get("cut")), "statement": d["statement"],
            "subject": {"id": d["ref"], "namespace": "provisional"}, "related": None}


def evidence_claim(target, en, th, record):
    named = names(record, en, th)
    lead = f"The textbook presents {en} ({th or 'no Thai label'}): " if named else f"[NOT NAMED] The textbook states, in a record filed under {en}: "
    printed = record.get("printed_page")
    claim = {"id": f"ENRE-{record['id']}", "source_id": record["source_id"], "pdf_page": record["pdf_page"],
             "locator": record["locator"], "printed_page": int(printed) if isinstance(printed, str) and printed.isdigit() else None,
             "quote": record["source_text"], "statement": (lead + (record.get("gloss_en") or "")).strip(),
             "subject": {"id": target, "namespace": "core" if target.startswith("G") else "provisional"}, "related": None}
    flags = [] if named else ["record_does_not_name_concept"]
    if re.search(r"\d", record.get("gloss_en") or ""):
        flags.append("number_checked_by_haiku")
    return claim, flags


def fix_folders(folder):
    """<dir>/fix, <dir>/fix-2, ... in order; a later one replaces an earlier one for the same claim."""
    return [p for p in sorted(folder.glob("fix*")) if (p / "claims.json").exists()]


def overlay_claims(folder, claims):
    """`claims` with the fixed claims of every <dir>/fix*/claims.json replacing the earlier ones."""
    out = dict(claims)
    for fix in fix_folders(folder):
        out.update({c["id"]: c for c in load(fix / "claims.json")})
    return out


def fix_prepare(folder, name="fix", fixes="quote-fixes.json"):
    """Apply <dir>/<fixes> ({record id: corrected quote, or {"quote": ..., "statement": ...}}): re-draft only those
    claims into <dir>/<name>/ and refresh their manifest hashes."""
    spec = {f"ENRH-{rid}": (v if isinstance(v, dict) else {"quote": v}) for rid, v in load(folder / fixes).items()}
    claims = [dict(c, **spec[c["id"]]) for c in load(folder / "claims.json") if c["id"] in spec]
    inputs = [dict(r, **spec[r["claim_id"]]) for r in load(folder / "review-input.json") if r["claim_id"] in spec]
    if len(claims) != len(spec) or len(inputs) != len(spec):
        raise SystemExit("fixes name a record with no held claim: " + ", ".join(sorted(set(spec) - {c["id"] for c in claims})))
    out = folder / name
    fp.dump(out / "claims.json", claims)
    fp.dump(out / "review-input.json", inputs)
    fp.dump(out / "review-input-types.json", load(folder / "review-input-types.json"))
    manifest = load(MANIFEST)
    by_id = {c["id"]: c for c in claims}
    for m in manifest["claims"]:
        c = by_id.get(m["claim_id"])
        if not c:
            continue
        new_q, new_c = digest(c["quote"].encode("utf-8")), digest(encode(c))
        if m["claim_sha256"] != new_c:
            m.setdefault("quote_fix", {"quote_sha256_before": m["quote_sha256"], "claim_sha256_before": m["claim_sha256"],
                                       "reason": "OCR errors corrected from the printed scan"})
            m["quote_sha256"], m["claim_sha256"] = new_q, new_c
    save(MANIFEST, manifest)
    print(f"{len(claims)} claims re-drafted in {out}")


def evidence_targets(core, dec):
    """[(target ref or Core id, record id)] for every table/figure evidence record, and {ref: n} that must wait."""
    delta = load(OUT / "candidate-delta.json")
    in_core = {c.get("provisional_id"): c["id"] for c in core["concepts"] if c.get("provisional_id")}
    folded = {d["ref"]: d["into"] for d in dec.values() if d["action"] == "fold"}
    pairs, waiting = [], Counter()
    rows = [(cid, e["record"]) for cid, ev in delta["evidence_additions_core"].items() for e in ev]
    rows += [(ref, e["record"]) for ref, ev in delta["evidence_additions_pending_candidate"].items() for e in ev]
    rows += [(c["provisional_id"], e["record"]) for c in delta["concepts"] for e in c["evidence"]]
    for target, record in rows:
        target = folded.get(target, target)
        target = in_core.get(target, target)
        if target.startswith("G") or dec.get(target, {}).get("action") in ("textbook", "external"):
            pairs.append((target, record))
        else:
            waiting[target] += 1
    return sorted(set(pairs), key=lambda x: x[1]), waiting


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    _, _, core = core_files()
    dec = decisions()
    records, _ = all_records()
    tree = Tree(core, dec)
    used = {c.get("source_claim", "") for c in core["claims"]}
    used = {u.split("-", 1)[1] for u in used if u.startswith(PRIOR_PREFIXES)}
    claims, inputs, manifest = [], [], []
    held_records = set()
    for ref, d in sorted(dec.items()):
        if d["action"] not in ("textbook", "external"):
            continue
        record = records[d["record"]]
        claim = held_claim(d, record)
        held_records.add(record["id"])
        claims.append(claim)
        row = {"kind": "concept", "claim_id": claim["id"], "ref": ref, "path": tree.path(ref), "en": d["label"]["en"],
               "th": d["label"]["th"], "type": d["type"], "statement": d.get("finding") or d["statement"],
               "quote": claim["quote"]}
        if d["action"] == "external":
            row["sources"] = d["sources"]
            row["reference"] = " | ".join(f"{s['title']}: \"{s['quote']}\"" for s in d["sources"])
            row["textbook_statement"] = d["statement"]
        inputs.append(row)
        manifest.append({"claim_id": claim["id"], "kind": "concept", "target": ref, "record": record["id"], "flags": [],
                         "quote_sha256": digest(claim["quote"].encode("utf-8")), "claim_sha256": digest(encode(claim))})
    pairs, waiting = evidence_targets(core, dec)
    skipped = Counter()
    for target, rid in pairs:
        if rid in held_records or rid in used:
            skipped["record already used by a claim"] += 1
            continue
        if rid not in records:
            skipped["record not in the candidate (number check failed or source only)"] += 1
            continue
        en, th = tree.label.get(target, target), tree.th.get(target)
        claim, flags = evidence_claim(target, en, th, records[rid])
        claims.append(claim)
        inputs.append({"kind": "evidence", "claim_id": claim["id"], "target": target,
                       "path": tree.path(target, include_self=True), "th": th, "statement": claim["statement"],
                       "quote": claim["quote"]})
        manifest.append({"claim_id": claim["id"], "kind": "evidence", "target": target, "record": rid, "flags": flags,
                         "quote_sha256": digest(claim["quote"].encode("utf-8")), "claim_sha256": digest(encode(claim))})
    ids = Counter(c["id"] for c in claims)
    if max(ids.values()) > 1:
        raise SystemExit("one record claimed twice: " + ", ".join(k for k, n in ids.items() if n > 1))
    order = sorted(range(len(claims)), key=lambda i: claims[i]["id"])
    fp.dump(folder / "claims.json", [claims[i] for i in order])
    fp.dump(folder / "review-input.json", sorted(inputs, key=lambda r: r["claim_id"]))
    fp.dump(folder / "review-input-types.json", ", ".join(core["vocabulary"]["node_types"]))
    summary = {"concept_claims": sum(m["kind"] == "concept" for m in manifest),
               "evidence_claims": sum(m["kind"] == "evidence" for m in manifest),
               "evidence_targets": len({m["target"] for m in manifest if m["kind"] == "evidence"}),
               "evidence_skipped": dict(skipped), "evidence_waiting_for_concept": dict(sorted(waiting.items())),
               "pages": len({p for c in claims for p in fp.pages_of(c)}),
               "scan_batches": len(fp.scan_batches([claims[i] for i in order]))}
    save(MANIFEST, {"schema": 1, "run": RUN, "stage": "drafted", "summary": summary,
                    "note": "Claim text stays on the workspace (<dir>/claims.json). Nothing here is admitted.",
                    "claims": sorted(manifest, key=lambda m: m["claim_id"])})
    print(json.dumps(summary, ensure_ascii=False))


# ---------------------------------------------------------------- results
def reference_checks(folder):
    """{ref: rows} from the PC fetch check (external-check.json in <dir>), with a refused or split fetch replaced by
    the browser check of the same URL and quote (tables-candidate/external-browser.json) where that found it."""
    path = folder / "external-check.json"
    browser = {(r["url"], r["quote_sha256"]): r for r in load(OUT / "external-browser.json")["rows"] if r["found"]}
    checks = defaultdict(list)
    for row in (load(path) if path.exists() else []):
        hit = browser.get((row["url"], row["quote_sha256"]))
        if row["status"] != "verified" and hit:
            row = {**row, "status": "verified_in_browser", "checked": hit["checked"], "page_sha256": hit["page_sha256"]}
        checks[row["ref"]].append(row)
    return checks


def results(folder):
    """{claim id: verdict} with the scan check, the review and (concepts) the reference check folded together."""
    scans = fp.scan_results(folder)
    reviews = fp.review_results(folder) if (folder / "review").exists() or fp.exported(folder) else {}
    for fix in fix_folders(folder):  # re-checked claims: only their new verdicts count
        fixed = {c["id"] for c in load(fix / "claims.json")}
        fix_reviews = fp.review_results(fix) if (fix / "review").exists() or fp.exported(fix) else {}
        scans = {**{i: v for i, v in scans.items() if i not in fixed}, **fp.scan_results(fix)}
        reviews = {**{i: v for i, v in reviews.items() if i not in fixed}, **fix_reviews}
    checks = reference_checks(folder)
    out = {}
    for m in load(MANIFEST)["claims"]:
        s, r = scans.get(m["claim_id"]), reviews.get(m["claim_id"], {"result": "unchecked"})
        if not s:
            v = {"result": "hold", "check": "scan", "reason": "scan check not run"}
        elif (s["match"], s["support"]) != ("exact", "yes"):
            v = {"result": "hold", "check": "scan", "reason": f"scan check: quote {s['match']}, support {s['support']}"
                 + (f" ({s['note']})" if s.get("note") else "")}
        elif r["result"] != "ok":
            v = {"result": "hold", "check": r.get("check", "review"), "reason": r.get("reason", "not reviewed")}
        else:
            v = {"result": "ok", "th": r.get("th", "")}
        out[m["claim_id"]] = v
    return out, checks


def plan(folder):
    verdicts, checks = results(folder)
    dec = decisions()
    for m in load(MANIFEST)["claims"]:
        v = verdicts[m["claim_id"]]
        if m["kind"] == "concept" and v["result"] == "ok" and dec[m["target"]]["action"] == "external":
            bad = [c for c in checks.get(m["target"], []) if not c["status"].startswith("verified")] or (
                [] if checks.get(m["target"]) else [{"status": "not run"}])
            if bad:
                v = {"result": "hold", "check": "reference", "reason": "reference quote " + bad[0]["status"]}
        verdicts[m["claim_id"]] = v
    return verdicts


# ---------------------------------------------------------------- ingest
def first_free(core):
    numbers = [int(c["id"][1:]) for c in core["concepts"]]
    for path in (bc.CORE / "ingestion").glob("*/id-reservations.json"):
        numbers += [int(v[1:]) for v in load(path)["concepts"].values()]
    return max(numbers) + 1


def build(core, dec, manifest, claims, verdicts, external_rows):
    """Return (new core, concept mapping, evidence added, held). Pure: no files."""
    d = json.loads(json.dumps(core))
    concepts = {c["id"]: c for c in d["concepts"]}
    done = {c.get("provisional_id"): c["id"] for c in d["concepts"] if c.get("provisional_id")}
    present = {c.get("source_claim") for c in d["claims"]}
    taken = set()
    for c in d["concepts"]:
        taken |= bc.keys(c["label"]["en"], c["label"].get("th"))
    held = {ref: {"result": x["action"], "reason": x.get("reason", "")} for ref, x in dec.items()
            if x["action"] not in ("textbook", "external")}
    entry = {m["target"]: m for m in manifest if m["kind"] == "concept"}
    admitted = {}
    for ref, m in sorted(entry.items()):
        x, v = dec[ref], verdicts[m["claim_id"]]
        if ref in done:
            continue
        if v["result"] != "ok":
            held[ref] = v
            continue
        label = {"en": x["label"]["en"], "th": x["label"]["th"] or v.get("th") or None}
        if not label["th"] or not re.search("[฀-๿]", label["th"]):
            held[ref] = {"result": "hold", "check": "name", "reason": "no Thai name"}
        elif bc.keys(label["en"], label["th"]) & taken:
            held[ref] = {"result": "hold", "check": "duplicate", "reason": "name already in Core"}
        else:
            taken |= bc.keys(label["en"], label["th"])
            admitted[ref] = label

    def parent_of(ref):
        x = dec[ref]
        for p in (x["parent"], x.get("fallback_parent")):
            if p and (p in concepts or p in admitted or p in done):
                return p
        return None

    for ref in list(admitted):
        if parent_of(ref) is None:
            held[ref] = {"result": "hold", "check": "place", "reason": "parent not in Core"}
            del admitted[ref]
    depth = lambda r: 1 + depth(parent_of(r)) if parent_of(r) in admitted else 0  # noqa: E731
    ids = {ref: f"G{first_free(d) + i:06d}" for i, ref in enumerate(sorted(admitted, key=lambda r: (depth(r), r)))}
    ids.update(done)
    categories = {c["id"] for c in d["categories"]}
    primary = {m["concept_id"]: m["category_id"] for m in d["memberships"] if m["role"] == "primary"}
    cluster_of = {x["concept_id"]: x["cluster_id"] for x in d["spatial_memberships"]}
    headings = {h["id"]: h for h in d["headings"]}
    number = max((int(x["id"][1:]) for x in d["claims"] if re.fullmatch(r"C\d{6}", x["id"])), default=0)
    findings = {f["id"] for f in d["scientific_findings"]}
    mapping, moved = [], []
    for ref in sorted(admitted, key=lambda r: ids[r]):
        x, m, label, new = dec[ref], entry[ref], admitted[ref], ids[ref]
        claim = claims[m["claim_id"]]
        number += 1
        cid = f"C{number:06d}"
        parent = parent_of(ref)
        parent = ids.get(parent, parent)
        anchor = parent
        while anchor not in primary:  # a parent admitted in this run has its primary category set just below
            anchor = next(n["parent"] for n in d["navigation"] if n["child"] == anchor)
        evidence = [{"source_id": claim["source_id"], "pdf_page": claim["pdf_page"], "locator": claim["locator"],
                     "printed_page": None, "method": "model_scan_check"}]
        record = {"id": new, "label": label, "type": x["type"], "aliases": list(x.get("aliases", [])),
                  "origin": "source", "label_status": "editorial_normalization", "inventory_id": x["record"],
                  "evidence": evidence, "claims": [cid],
                  "review": {"transcription": "model_scan_checked", "scientific": "claude_reviewed", "independent": False},
                  "record_origin": "night01_followup", "provisional_id": ref}
        if not x["label"]["th"]:
            record["label_th_status"] = "claude_proposed_unverified"
        statement = x["statement"]
        if x["action"] == "external":
            record["summary"] = x["finding"]
            record["review"]["scientific"] = "reference_checked"
        d["concepts"].append(record)
        concepts[new] = record
        d["claims"].append({"id": cid, "source_claim": claim["id"], "subject": new, "related": None,
                            "statement": statement, "evidence": evidence, "claim_sha256": m["claim_sha256"],
                            "quote_sha256": m["quote_sha256"], "status": "verified", "graph_policy": "audited",
                            "reference_date": None, "qualification": NOTE})
        if x["action"] == "external":
            fid = f"FND-{x['record']}"
            if fid not in findings:
                checked = {r["url"]: r for r in external_rows.get(ref, [])}
                d["scientific_findings"].append({
                    "claim_sha256": m["claim_sha256"], "evidence": evidence, "id": fid, "related": None,
                    "scientific_sources": [{"url": s["url"], "title": s["title"], "locator": s["locator"],
                                            "quote_sha256": checked[s["url"]]["quote_sha256"],
                                            "check": ("verbatim on the page, " + ("script fetch" if checked[s["url"]]["status"] == "verified"
                                                                    else "browser page text") + ", " + checked[s["url"]]["checked"])}
                                           for s in x["sources"]],
                    "source_excerpt_sha256": m["quote_sha256"], "statement": x["finding"], "subject": new})
                d["finding_sources"].append({"id": fid, "claim_sha256": m["claim_sha256"], "statement": statement,
                                             "scan_status": "verified"})
        category = primary[anchor]
        d["memberships"].append({"concept_id": new, "category_id": category, "role": "primary"})
        primary[new] = category
        d["navigation"].append({"parent": parent, "child": new, "origin": "ingestion"})
        if x.get("heading") in headings:
            headings[x["heading"]]["members"].append(new)
        d["spatial_memberships"].append({"concept_id": new, "cluster_id": cluster_of.get(anchor) or cluster_of[parent],
                                         "placement": "provisional"})
        cluster_of[new] = d["spatial_memberships"][-1]["cluster_id"]
        for child in x.get("reparent", []):
            for n in d["navigation"]:
                if n["child"] == child and n["parent"] != new:
                    moved.append({"concept": child, "from": n["parent"], "to": new})
                    n["parent"], n["origin"] = new, "ingestion_reparent"
            for h in headings.values():
                if child in h["members"]:
                    h["members"].remove(child)
        mapping.append({"provisional": ref, "permanent": new, "label": label["en"], "claim": cid,
                        "source_claim": claim["id"], "basis": x["action"]})
    for h in d["headings"]:  # a heading left with one child no longer groups anything
        kids = len(h["members"]) + sum(y["parent"] == h["id"] for y in d["headings"])
        if kids < 2:
            raise SystemExit(f"heading {h['id']} would keep {kids} child(ren)")
    # evidence on concepts that are in Core now
    added, waiting = [], Counter()
    for m in manifest:
        if m["kind"] != "evidence":
            continue
        claim, v = claims[m["claim_id"]], verdicts[m["claim_id"]]
        target = ids.get(m["target"], m["target"])
        if claim["id"] in present:
            continue
        if target not in concepts:
            waiting[m["target"]] += 1
            continue
        if v["result"] != "ok":
            held[m["claim_id"]] = {**{k: val for k, val in v.items() if k != "th"}, "target": target}
            continue
        number += 1
        cid = f"C{number:06d}"
        ev = {"source_id": claim["source_id"], "pdf_page": claim["pdf_page"], "locator": claim["locator"],
              "printed_page": None, "method": "model_scan_check"}
        d["claims"].append({"id": cid, "source_claim": claim["id"], "subject": target, "related": None,
                            "statement": claim["statement"].removeprefix("[NOT NAMED] "), "evidence": [ev],
                            "claim_sha256": m["claim_sha256"], "quote_sha256": m["quote_sha256"], "status": "verified",
                            "graph_policy": "audited", "reference_date": None, "qualification": EVIDENCE_NOTE,
                            "role": "evidence"})
        concept = concepts[target]
        if not any((e["source_id"], e["pdf_page"], e["locator"]) == (ev["source_id"], ev["pdf_page"], ev["locator"])
                   for e in concept["evidence"]):
            concept["evidence"].append(ev)
        concept.setdefault("claims", []).append(cid)
        added.append({"claim": cid, "concept": target, "source_claim": claim["id"]})
    pages = {row["source_id"]: row for row in d.get("coverage", [])}
    for c in d["claims"][len(core["claims"]):]:
        for e in c["evidence"]:
            row = pages.get(e["source_id"])
            if row is not None and e["pdf_page"] not in row.get("pdf_pages", []):
                row["audit_excerpt_pages"] = sorted(set(row.get("audit_excerpt_pages", [])) | {e["pdf_page"]})
    return d, mapping, moved, added, held, waiting


def ingest(folder):
    sys.path.insert(0, str(bc.CORE))
    from validate import validate
    data, files, core = core_files()
    dec = decisions()
    manifest = load(MANIFEST)["claims"]
    claims = overlay_claims(folder, {c["id"]: c for c in load(folder / "claims.json")})
    for m in manifest:
        if digest(encode(claims[m["claim_id"]])) != m["claim_sha256"]:
            raise SystemExit("claim changed since the manifest: " + m["claim_id"])
    verdicts = plan(folder)
    external_rows = reference_checks(folder)
    new, mapping, moved, added, held, waiting = build(core, dec, manifest, claims, verdicts, external_rows)
    stats = validate(new)
    if not mapping and not added:
        print("nothing to add", stats)
        return
    for key in ("concepts", "claims", "memberships", "navigation", "headings", "spatial_memberships", "coverage",
                "scientific_findings", "finding_sources"):
        save(data / files[key], new[key])
    manifest_doc = load(MANIFEST)
    for m in manifest_doc["claims"]:
        v = verdicts[m["claim_id"]]
        m["verdict"] = {k: val for k, val in v.items() if k in ("result", "check")}
    manifest_doc["stage"] = "checked"
    save(MANIFEST, manifest_doc)
    usd = fp.spent(folder)
    concept_held = {r: h for r, h in held.items() if not r.startswith("ENRE-")}
    evidence_held = {r: h for r, h in held.items() if r.startswith("ENRE-")}
    summary = {"concepts_admitted": len(mapping), "first": mapping[0]["permanent"] if mapping else None,
               "last": mapping[-1]["permanent"] if mapping else None, "reparented": len(moved),
               "evidence_claims_added": len(added), "evidence_concepts": len({a["concept"] for a in added}),
               "evidence_held": len(evidence_held),
               "evidence_held_by_check": dict(Counter(h.get("check", h["result"]) for h in evidence_held.values())),
               "evidence_waiting_for_concept": sum(waiting.values()),
               "concepts_held_or_closed": dict(Counter(h.get("check", h["result"]) for h in concept_held.values())),
               "findings_added": sum(1 for f in new["scientific_findings"][len(core["scientific_findings"]):]),
               "usd": round(usd, 3), "core_after": stats}
    save(RECORD, {"schema": 1, "run": RUN, "date": DATE, "authorization": AUTHORIZATION, "summary": summary,
                  "ids": mapping, "reparented": moved, "evidence": added,
                  "held_concepts": dict(sorted(concept_held.items())),
                  "held_evidence": dict(sorted(evidence_held.items())),
                  "waiting_for_concept": dict(sorted(waiting.items())),
                  "rollback": "remove the listed concept IDs, their claims, findings and membership, navigation, heading "
                              "and spatial rows; restore the reparented navigation edges (from); remove the evidence "
                              "claims and their ids and evidence rows from the concepts"})
    print(json.dumps(summary, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("prepare", "plan", "ingest", "fix-prepare"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--name", default="fix", help="fix-prepare: output folder under <dir> (fix, fix-2, ...)")
    parser.add_argument("--fixes", default="quote-fixes.json", help="fix-prepare: corrections file under <dir>")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        prepare(args.folder)
    elif args.command == "fix-prepare":
        fix_prepare(args.folder, args.name, args.fixes)
    elif args.command == "plan":
        verdicts = plan(args.folder)
        print(json.dumps(dict(Counter(v["result"] if v["result"] == "ok" else v.get("check", "hold")
                                      for v in verdicts.values())), ensure_ascii=False))
    else:
        ingest(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
