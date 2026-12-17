"""Deterministically write English descriptions from the PR 72 proposals into Core concepts.

Only proposals with source_fit == 'fit', verdict accepted/fixed, every English sentence
verified, and no English rule fault are written. Thai text is not written. `summary` is untouched.
Idempotent: re-running yields identical output. No model calls.
Usage: python apply_descriptions.py [--check]
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PROP = ROOT / "03_Atlas_Core/proposals/descriptions-night1/proposals.json"
CONC = ROOT / "03_Atlas_Core/data/concepts.json"
CLAIMS = ROOT / "03_Atlas_Core/data/claims.json"

def usable(x):
    if x.get("source_fit") != "fit" or x.get("verdict") not in ("accepted", "fixed"):
        return False
    if any(f.startswith("en:") for f in x.get("rule_faults") or []):
        return False
    en = x["description"]["en"]
    if not en:
        return False
    return all(x["verification"].get(f"{x['concept_id']}.en{i}", {}).get("passed") for i in range(len(en)))

def build():
    doc = json.loads(PROP.read_text(encoding="utf-8"))
    claim_ids = {c["id"] for c in json.loads(CLAIMS.read_text(encoding="utf-8"))}
    out, skipped = {}, []
    for x in doc["proposals"]:
        if not usable(x):
            skipped.append(x["concept_id"]); continue
        used = {s for sent in x["description"]["en"] for s in sent["src"]}
        src = {}
        for k in sorted(used):
            v = x["sources"][k]
            if "url" in v:
                src[k] = {"kind": "wikipedia_revision", "title": v["title"], "url": v["url"],
                          "revision": v["revision"], "license": v["license"]}
            elif v.get("kind") == "core_claim" and k in claim_ids:
                src[k] = {"kind": "core_claim", "claim_id": k}
            else:
                raise SystemExit(f"unresolvable source {k} in {x['concept_id']}")
        out[x["concept_id"]] = {
            "en": " ".join(s["s"] for s in x["description"]["en"]),
            "sentences": [{"text": s["s"], "sources": list(s["src"])} for s in x["description"]["en"]],
            "sources": src,
            "status": "model_drafted_source_checked",
            "provenance": "03_Atlas_Core/proposals/descriptions-night1 (PR 72), written by 08_Tools/descriptions/apply_descriptions.py",
        }
    return out, skipped

def main():
    out, skipped = build()
    concepts = json.loads(CONC.read_text(encoding="utf-8"))
    ids = {c["id"] for c in concepts}
    missing = set(out) - ids
    if missing: raise SystemExit(f"unknown concepts: {sorted(missing)}")
    for c in concepts:
        if c["id"] in out: c["description"] = out[c["id"]]
        elif not str((c.get("description") or {}).get("status", "")).endswith("_provisional"):
            c.pop("description", None)  # keep fill_missing.py descriptions
    print(f"written {len(out)}, not written {len(concepts)-len(out)}")
    if "--check" in sys.argv: return
    CONC.write_text(json.dumps(concepts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
