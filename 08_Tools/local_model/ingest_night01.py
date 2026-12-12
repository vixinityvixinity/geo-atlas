"""Review the clean night-01 claims and ingest the ones that pass (owner authorized 2026-12-11).

  python ingest_night01.py review <claims dir> [--cap 1.0]   # paid Sonnet calls, resumable
  python ingest_night01.py ingest <claims dir>               # no model calls: appends to 03_Atlas_Core/data

Clean means: quote read as exact and supporting by the scan check, and no other flag. The review is a Claude model
review, not independent, and each ingested record says so. Quotes stay on the workspace; Core gets their hashes.
Concepts that were not ingested are skipped in navigation: a new concept hangs under its nearest ancestor that is in
Core. Running `ingest` twice adds nothing.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import api_review as api
import build_candidate as bc

LABEL = "science-review"
BATCH = 40
MARGIN = 0.20
RUN, DATE = "night-01-prose", "2026-12-11"
AUTHORIZATION = "owner, project thread, 2026-12-11: Claude review is enough to ingest for now"
EXTRA_HELD = {}  # provisional ref -> {"result": "hold", "check": ..., "reason": ...}: held before the review (set by a caller)
FIRST_NOTE = "Claude model review, not independent; the quotation is held on the workspace."

SYSTEM = """You are the last check before records enter a geography knowledge base. Be strict: holding is cheap,
a wrong record is not.

Each record is "n|ancestors|English name|Thai name|type|statement", then the textbook quote in Thai. The ancestors
run from the top down; the concept must be a kind or a part of the last one (and so of those above it).

Hold a record if any of these fails, judged by established geography and earth science, not by the textbook:
science  the statement's factual content is wrong, outdated, overgeneralised or garbled
name     the English or Thai name is wrong, misspelled, or is not the name of a real concept
type     the type is clearly wrong (TYPES)
place    the concept is not a kind or part of its ancestors
scope    it is an exercise, an example or a one-off detail rather than a concept

Output exactly one line per record, no other text:
n|OK                    everything holds
n|OK|ชื่อไทย              when the Thai name given is "?": the standard Thai academic term (hold with "name" if unsure)
n|HOLD|check|reason     check is science, name, type, place or scope; reason at most 20 words
E|records               always the last line

A record whose statement starts with "[NOT NAMED]" is a textbook table or figure filed under the concept without naming
it. Mark it OK only if the statement really describes that concept as the name says; otherwise hold it ("scope" or
"place"). Hold anything you are unsure of.
"""


def load(path):
    return bc.load(path)


def save(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


class Candidate:
    def __init__(self):
        clean = load(bc.OUT / "candidate-clean.json")
        self.concepts = {c["provisional_id"]: c for c in clean["concepts"]}
        self.categories = {m["concept"]: m["category_id"] for m in clean["memberships"]}
        known = bc.known()[0]
        self.parent = {r: v["parent"] for r, v in known.items()}
        self.label = {r: v["en"] for r, v in known.items()}
        for row in clean["categories"] + clean["moves_of_settled_entries"]:
            ref = row.get("id") or row["ref"]
            self.parent[ref] = row["parent"]
            self.label[ref] = row["label"]["en"] if isinstance(row["label"], dict) else row["label"]
        for ref, c in self.concepts.items():
            self.parent[ref], self.label[ref] = c["parent"], c["label"]["en"]

    def ancestors(self, ref):
        """Nearest first."""
        out, up = [], self.parent.get(ref)
        while up and up != ref and up not in out:
            out.append(up)
            up = self.parent.get(up)
        return out


def clean_entries():
    rows = load(bc.OUT / "claims-manifest.json")["claims"]
    return [e for e in rows if e.get("scan_check") == {"match": "exact", "support": "yes"} and not e["flags"]]


def prompt(cand, claims, rows):
    out = []
    for n, entry in rows:
        ref, claim = entry["provisional_ref"], claims[entry["claim_id"]]
        c = cand.concepts[ref]
        path = " > ".join(cand.label[r] for r in reversed(cand.ancestors(ref)))
        mark = "[NOT NAMED] " if "record_does_not_name_concept" in entry["flags"] else ""
        out.append(f"{n}|{path}|{c['label']['en']}|{c['label']['th'] or '?'}|{c['type']}|{mark}{claim['statement']}\n"
                   f"{claim['quote']}")
    return "\n\n".join(out)


def parse(text, wanted):
    out = {}
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        parts = row.split("|", 3)
        if len(parts) < 2 or not parts[0].isdigit() or int(parts[0]) not in wanted or int(parts[0]) in out:
            continue
        if parts[1] == "OK":
            out[int(parts[0])] = {"result": "ok", "th": parts[2].strip() if len(parts) > 2 else ""}
        elif parts[1] == "HOLD" and len(parts) > 2:
            out[int(parts[0])] = {"result": "hold", "check": parts[2], "reason": parts[3] if len(parts) > 3 else ""}
    return out


def spent():
    path = api.st.OUT / "api-review" / "usage.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(LABEL))


def batches():
    rows = list(enumerate(clean_entries(), 1))
    return [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]


def review(folder, cap):
    cand = Candidate()
    claims = {c["id"]: c for c in load(folder / "claims.json")}
    work = folder / "science-review"
    work.mkdir(parents=True, exist_ok=True)
    types = ", ".join(load(bc.CORE / "data" / "vocabulary.json")["node_types"])
    import anthropic
    client = anthropic.Anthropic()
    for k, rows in enumerate(batches(), 1):
        target = work / f"batch-{k:02d}.out.txt"
        if target.exists():
            continue
        if spent() + MARGIN > cap:
            print(f"stopped before batch {k}: ${spent():.2f} spent, cap ${cap:.2f}")
            break
        api.call(client, api.SONNET, SYSTEM.replace("TYPES", types), prompt(cand, claims, rows), target,
                 f"{LABEL} {k:02d}", 16000, output_config={"effort": "medium"})
    print(f"${spent():.2f} spent")


def verdicts(folder):
    out = {}
    for k, rows in enumerate(batches(), 1):
        reply = folder / "science-review" / f"batch-{k:02d}.out.txt"
        found = parse(reply.read_text(encoding="utf-8"), {n for n, _ in rows}) if reply.exists() else {}
        for n, entry in rows:
            out[entry["claim_id"]] = found.get(n, {"result": "unchecked"})
    return out


def same_name(label):
    return bc.keys(label.get("en"), label.get("th"))


def build(core, cand, entries, claims, results, first_free):
    """Return (new core, mapping, held). Pure: no files."""
    d = json.loads(json.dumps(core))
    done = {c.get("provisional_id") for c in d["concepts"]}
    taken = set()
    for c in d["concepts"]:
        taken |= same_name(c["label"])
        for alias in c.get("aliases", []):
            taken |= bc.keys(alias, alias) if isinstance(alias, str) else set()
    held, admitted = {}, {}
    for entry in entries:
        ref, result = entry["provisional_ref"], results[entry["claim_id"]]
        if ref in done:
            continue
        if result["result"] != "ok":
            held[ref] = result
            continue
        c = cand.concepts[ref]
        label = {"en": c["label"]["en"], "th": c["label"]["th"] or result.get("th")}
        if not label["th"] or not re.search("[฀-๿]", label["th"]):
            held[ref] = {"result": "hold", "check": "name", "reason": "no Thai name"}
        elif same_name(label) & taken:
            held[ref] = {"result": "hold", "check": "duplicate", "reason": "name already in Core or in this run"}
        else:
            taken |= same_name(label)
            admitted[ref] = (entry, label)
    depth = lambda ref: len(cand.ancestors(ref))
    ids = {ref: f"G{first_free + i:06d}" for i, ref in enumerate(sorted(admitted, key=lambda r: (depth(r), r)))}
    in_core = {c["id"] for c in d["concepts"]}
    ids.update({c["provisional_id"]: c["id"] for c in d["concepts"] if c.get("provisional_id")})
    categories = {c["id"] for c in d["categories"]}
    primary = {m["concept_id"]: m["category_id"] for m in d["memberships"] if m["role"] == "primary"}
    cluster_of = {x["concept_id"]: x["cluster_id"] for x in d["spatial_memberships"]}
    cluster_for = {x["category_hint"]: x["id"] for x in d["clusters"] if x.get("category_hint")}
    claim_number = max((int(x["id"][1:]) for x in d["claims"] if re.fullmatch(r"C\d{6}", x["id"])), default=0)
    claim_ids = {}
    for ref in sorted(admitted, key=lambda r: ids[r]):
        claim_number += 1
        claim_ids[ref] = f"C{claim_number:06d}"
        entry, label = admitted[ref]
        claim, c, new = claims[entry["claim_id"]], cand.concepts[ref], ids[ref]
        evidence = [{"source_id": claim["source_id"], "pdf_page": claim["pdf_page"], "locator": claim["locator"],
                     "printed_page": None, "method": "model_scan_check"}]  # the run's page numbers are unreliable
        chain = cand.ancestors(ref)
        parent = next(ids.get(r, r) for r in chain if r in ids or r in in_core)
        anchor = next(r for r in chain if r in in_core)
        category = cand.categories.get(ref)
        category = category if category in categories else primary[anchor]
        record = {"id": new, "label": label, "type": c["type"], "aliases": [], "origin": "source",
                  "label_status": "editorial_normalization", "inventory_id": entry["inventory_id"],
                  "evidence": evidence, "claims": [claim_ids[ref]],
                  "review": {"transcription": "model_scan_checked", "scientific": "claude_reviewed",
                             "independent": False},
                  "record_origin": "night01_ingestion", "provisional_id": ref}
        if not c["label"]["th"]:
            record["label_th_status"] = "claude_proposed_unverified"
        d["concepts"].append(record)
        d["claims"].append({"id": claim_ids[ref], "source_claim": claim["id"], "subject": claim["subject"]["id"], "related": None,
                            "statement": claim["statement"], "evidence": evidence,
                            "claim_sha256": entry["claim_sha256"], "quote_sha256": entry["quote_sha256"],
                            "status": "verified", "graph_policy": "audited", "reference_date": None,
                            "qualification": FIRST_NOTE})
        d["memberships"].append({"concept_id": new, "category_id": category, "role": "primary"})
        d["navigation"].append({"parent": parent, "child": new, "origin": "ingestion"})
        d["spatial_memberships"].append({"concept_id": new, "cluster_id": cluster_for.get(category, cluster_of[anchor]),
                                         "placement": "provisional"})
    pages = {row["source_id"]: row for row in d.get("coverage", [])}
    for ref in admitted:
        claim = claims[admitted[ref][0]["claim_id"]]
        row = pages.get(claim["source_id"])
        if row is not None and claim["pdf_page"] not in row.get("pdf_pages", []):
            row["audit_excerpt_pages"] = sorted(set(row.get("audit_excerpt_pages", [])) | {claim["pdf_page"]})
    mapping = [{"provisional": r, "permanent": ids[r], "claim": claim_ids[r], "source_claim": admitted[r][0]["claim_id"]}
               for r in sorted(admitted, key=lambda r: ids[r])]
    return d, mapping, held


def first_free(core):
    """Above every number in Core and every number another run has reserved."""
    numbers = [int(c["id"][1:]) for c in core["concepts"]]
    for path in (bc.CORE / "ingestion").glob("*/id-reservations.json"):
        numbers += [int(v[1:]) for v in load(path)["concepts"].values()]
    return max(numbers) + 1


def ingest(folder):
    sys.path.insert(0, str(bc.CORE))
    from validate import validate
    data = bc.CORE / "data"
    files = load(data / "manifest.json")["files"]
    core = {k: load(data / v) for k, v in files.items()}
    claims = {c["id"]: c for c in load(folder / "claims.json")}
    results = verdicts(folder)
    new, mapping, held = build(core, Candidate(), clean_entries(), claims, results, first_free(core))
    stats = validate(new)
    if not mapping:
        print("nothing to add", stats)
        return
    for key in ("concepts", "claims", "memberships", "navigation", "spatial_memberships", "coverage"):
        save(data / files[key], new[key])
    children = Counter(n["parent"] for n in new["navigation"])
    names = {c["id"]: c["label"]["en"] for c in new["concepts"]}
    summary = {"reviewed": len(results), "results": dict(Counter(r["result"] for r in results.values())),
               "held_by_check": dict(Counter(h.get("check", h["result"]) for h in held.values())),
               "ingested": len(mapping), "first": mapping[0]["permanent"], "last": mapping[-1]["permanent"],
               "thai_names_proposed_by_review": sum("label_th_status" in c for c in new["concepts"]),
               "core_after": stats,
               "parents_over_10": {names[p]: n for p, n in children.most_common() if n > 10}}
    bc.dump(bc.OUT / "ingestion-record.json", {
        "schema": 1, "run": RUN, "date": DATE,
        "authorization": AUTHORIZATION,
        "summary": summary, "ids": mapping,
        "held": {r: {k: v for k, v in h.items() if k != "th"} for r, h in sorted({**EXTRA_HELD, **held}.items())},
        "rollback": "remove the listed concept IDs, their claims and the membership, navigation and spatial rows"})
    print(json.dumps(summary, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("review", "ingest"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cap", type=float, default=1.0)
    args = parser.parse_args(argv)
    if args.command == "review":
        review(args.folder, args.cap)
    else:
        ingest(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
