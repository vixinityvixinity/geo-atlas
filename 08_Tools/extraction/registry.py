"""Persistent cross-batch registry of proposed concepts, with stable provisional IDs.

A provisional ID (TGP-xxxxxxxxxx) is derived from the labels at first registration and never
recomputed, reused or removed. It is not a Core ID. Later batches that use any registered label or
alias resolve to the same entry. Standard library only.
"""
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re

import extract

PATH = Path(__file__).resolve().parent / "registry" / "proposals.json"
LEVELS = {1: "discipline or subject domain", 2: "core geographical concept",
          3: "detailed concept, subtype, mechanism or technique", 4: "attached knowledge, not a node"}


def empty():
    return {"version": 1, "id_authority": "provisional only; permanent Core IDs are allocated by the controller",
            "levels": {str(k): v for k, v in LEVELS.items()}, "entries": []}


def load(path=PATH):
    return extract.load(path) if Path(path).exists() else empty()


def save(registry, path=PATH):
    registry["entries"].sort(key=lambda e: e["pid"])
    extract.write(path, registry)


def norm(label):
    return extract.term_key(label)


def language(label):
    return "th" if re.search(r"[ก-๛]", label or "") else "en"


def labels_of(entry):
    return {norm(x) for x in (entry.get("en"), entry.get("th"), *(a["label"] for a in entry["aliases"]))} - {""}


def index(registry):
    """normalized label or alias -> pid; primary labels win over aliases."""
    table = {}
    entries = sorted(registry["entries"], key=lambda e: (e["order"], e["pid"]))
    for primary in (True, False):
        for entry in entries:
            names = (entry.get("en"), entry.get("th")) if primary else [a["label"] for a in entry["aliases"]]
            for name in names:
                if norm(name):
                    table.setdefault(norm(name), entry["pid"])
    return table


def provisional_id(en, th, taken):
    seed = f"{norm(en)}|{norm(th)}"
    for salt in range(1000):
        pid = "TGP-" + hashlib.sha256(f"{seed}|{salt}".encode("utf-8") if salt else seed.encode("utf-8")).hexdigest()[:10]
        if pid not in taken:
            return pid
    raise RuntimeError("no free provisional ID")


def register(registry, batch, rows):
    """Add or merge proposal rows. Returns {row key: pid}. Registering a batch twice changes nothing."""
    entries = {e["pid"]: e for e in registry["entries"]}
    table = index(registry)
    mapping = {}
    for row in sorted(rows, key=lambda r: r["key"]):
        en, th = (row.get("en") or "").strip(), (row.get("th") or "").strip()
        if not (norm(en) or norm(th)):
            raise ValueError(f"proposal {row['key']} has no label")
        hits = list(dict.fromkeys(table[n] for n in (norm(en), norm(th)) if n in table))
        synonyms = [s.strip() for s in row.get("synonyms") or [] if norm(s)]
        if hits:
            entry = entries[hits[0]]
        else:
            pid = provisional_id(en, th, entries)
            entry = {"pid": pid, "order": len(entries) + 1, "en": en or None, "th": th or None,
                     "type": row.get("type"), "category": row.get("category"), "gap": row.get("gap"),
                     "why": row.get("why"), "level": row.get("level"),
                     "level_basis": row.get("level_basis") if row.get("level") else None,
                     "status": "proposed_pending_editorial", "aliases": [], "seen": [],
                     "possible_duplicates": [], "label_conflicts": []}
            entries[pid] = entry
            registry["entries"].append(entry)
        known = labels_of(entry)
        for name in (en, th, *synonyms):
            if norm(name) and norm(name) not in known:
                entry["aliases"].append({"label": name, "lang": language(name), "from_batch": batch})
                known.add(norm(name))
        entry["aliases"].sort(key=lambda a: (a["lang"], norm(a["label"])))
        if not entry.get("level") and row.get("level"):
            entry["level"], entry["level_basis"] = row["level"], row.get("level_basis")
        sighting = {"batch": batch, "key": row["key"]}
        if sighting not in entry["seen"]:
            entry["seen"].append(sighting)
        for other in hits[1:]:
            conflict = sorted([entry["pid"], other])
            if conflict not in entry["label_conflicts"]:
                entry["label_conflicts"].append(conflict)
        # a shared synonym is only a hint: it is recorded, never merged automatically
        for name in synonyms:
            other = table.get(norm(name))
            if other and other != entry["pid"] and other not in entry["possible_duplicates"]:
                entry["possible_duplicates"].append(other)
        for name in (en, th, *synonyms):
            if norm(name):
                table.setdefault(norm(name), entry["pid"])
        mapping[row["key"]] = entry["pid"]
    return mapping


def near_duplicates(registry, threshold=0.84):
    rows = [(e["pid"], norm(e.get("en"))) for e in registry["entries"] if norm(e.get("en"))]
    found = []
    for i, (a, x) in enumerate(rows):
        for b, y in rows[i + 1:]:
            if abs(len(x) - len(y)) <= 4:
                matcher = SequenceMatcher(None, x, y, autojunk=False)
                if matcher.quick_ratio() >= threshold and matcher.ratio() >= threshold:
                    found.append({"a": a, "b": b, "score": round(matcher.ratio(), 3)})
    return found


def seed_from_pilot1(path=PATH):
    """Register all Pilot 1 proposals unchanged, for editorial review."""
    registry = load(path)
    rows = extract.load(Path(__file__).resolve().parent / "pilot" / "pilot-proposed-concepts.json")
    mapping = register(registry, "pilot1", rows)
    save(registry, path)
    return mapping


if __name__ == "__main__":
    result = seed_from_pilot1()
    print(json.dumps({"pilot1_keys": len(result), "entries": len(load()["entries"]),
                      "near_duplicates": len(near_duplicates(load()))}))
