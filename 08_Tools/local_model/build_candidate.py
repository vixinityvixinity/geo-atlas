"""Turn the kept night-01 prose records into an ingestion candidate. Staging only: no IDs, no Core writes.

  python build_candidate.py match            # deterministic label matching, no API
  python build_candidate.py estimate         # batch sizes and a cost guess, no API
  python build_candidate.py classify 07      # one paid Sonnet call per batch number ("all" for the rest)
  python build_candidate.py assemble         # candidate-delta.json from the matches and saved replies

Output in night-01-staged/candidate/. A saved reply is never requested again.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core"
STAGED = ROOT / "08_Tools" / "extraction" / "local-runs" / "night-01-staged"
OUT = STAGED / "candidate"
BATCH = 150

SYSTEM = """You place records from Thai geography textbooks into an existing concept taxonomy.

CONCEPTS lists the known concepts as number|name|parent number. A name marked [family] is a navigation
family: it may be a parent, but a record is never about it.
RECORDS lists n|type|English term / Thai term|what the textbook says.

Answer every record with exactly one line:
n|A|k                     the record is evidence about concept k
n|N|p|type|English|Thai   the record is about a geographical concept not yet listed; p is its parent
n|S                       rare: not about any geographical subject; keep it as a source record only
The last line is E.
k and p are concept numbers, or m<n> for the concept you create on the N line of record n.

Rules:
- Classify by established academic knowledge (the way a good encyclopedia organizes the subject), not by
  how the textbook groups things. Do not judge or correct the record's claim.
- Parent means "is a kind or a part of". Influence, cause and contrast are not parent links.
- Give every new concept its most specific correct parent; create an intermediate concept only if it is a
  real academic one that some record names.
- Work in two steps. First, create (N) every named geographical concept the records introduce that is not
  listed: each type, subtype, layer, process, method or indicator with an established name, even if only one
  record names it (for example each coal rank or each atmospheric layer). A statistic, a description or a
  one-off statement is not a concept.
- Then attach (A) every other record to the most specific concept that covers its subject, listed or created
  by you (m<n>), even when that concept is broader than the record. Use S only for exercise or book text, or
  a detail with no geographical subject; expect S for fewer than one record in ten.
- Nest new concepts. When a new concept is a kind or part of another concept, listed or new, that concept is
  its parent (p = m<n> for a new one): lignite under coal rank under coal, stratosphere under atmosphere.
  Never hang a subtype directly on a discipline when a closer parent exists or should be created.
- A named place or organization is a new concept only when geography treats it as an object of study.
- New concept names are short singular noun phrases. Leave Thai empty unless the record gives the Thai name
  of that concept.
- type is one of: TYPES
Output only these lines.
"""


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def norm_en(text):
    text = re.sub(r"\([^()]*\)", " ", (text or "").lower())
    words = re.sub(r"[^a-z0-9]+", " ", text).split()
    if words:
        last = words[-1]
        if len(last) > 4 and last.endswith("ies"):
            words[-1] = last[:-3] + "y"
        elif len(last) > 3 and last.endswith("s") and not last.endswith(("ss", "us", "is", "ics")):
            words[-1] = last[:-1]
    return " ".join(words)


def norm_th(text):
    return re.sub(r"\([^()]*\)|[\s​\"'.,-]", "", text or "")


def keys(en, th):
    out = set()
    if norm_en(en):
        out.add("en:" + norm_en(en))
    if re.search("[฀-๿]", th or ""):
        out.add("th:" + norm_th(th))
    return out


# ---- known concepts -----------------------------------------------------------------------------------
def known():
    """ref -> {en, th, keys, parent, type, source, family, category}."""
    data = lambda name: load(CORE / "data" / (name + ".json"))
    delta = load(CORE / "ingestion" / "combined" / "candidate-delta.json")
    overlay = load(CORE / "taxonomy" / "overlay.json")
    proposals = load(ROOT / "08_Tools" / "extraction" / "registry" / "proposals.json")["entries"]
    out, by_key, reserved = {}, {}, {}

    def add(ref, en, th, aliases=(), **extra):
        found = set(keys(en, th))
        for alias in aliases:
            label = alias["label"] if isinstance(alias, dict) else alias
            found |= keys(label, label)
        row = out.get(ref)
        if row is None:
            row = out[ref] = {"en": en, "th": th, "keys": set(), "parent": None, "family": False, **extra}
        row["keys"] |= found
        for key in found:
            by_key.setdefault(key, set()).add(ref)

    for c in data("concepts"):
        add(c["id"], c["label"]["en"], c["label"].get("th"), c.get("aliases", []), source="core", type=c["type"])
    for c in delta["concepts"]:
        ref = c["provisional_id"]
        reserved[c["id"]] = ref
        add(ref, c["label"]["en"], c["label"].get("th"), c.get("aliases", []), source="pr37_candidate",
            type=c["type"])
    for p in proposals:
        if p["pid"] in out:
            ref = p["pid"]
        else:
            same = by_key.get("en:" + norm_en(p["en"]), set())
            ref = sorted(same)[0] if same else p["pid"]
        add(ref, p["en"], p.get("th"), p.get("aliases", []), source="proposal", type=p["type"],
            category=p.get("category"))
        reserved.setdefault(p["pid"], ref)
    for n in overlay["categories"]:
        out[n["id"]] = {"en": n["label"]["en"], "th": n["label"].get("th"), "keys": set(),
                        "parent": n["parent"], "family": True, "source": "family", "type": None}

    real = lambda ref: reserved.get(ref, ref)
    for link in data("navigation") + delta["navigation"] + overlay["moves"]:
        child = real(link.get("child") or link.get("ref"))
        if child in out:
            out[child]["parent"] = real(link["parent"])
    anchors = {c["id"]: real(c["anchor"]) for c in data("categories") + delta["categories"]}
    for row in out.values():
        row["parent"] = real(row["parent"]) if row["parent"] else anchors.get(row.get("category"))
    for ref, row in out.items():
        if row["parent"] == ref or row["parent"] not in out:
            row["parent"] = None
    return out, anchors, reserved


def records():
    rows = []
    for path in sorted(STAGED.glob("prose/chunk-*/review/*.reviewed.json")):
        rows += [r for r in load(path) if r["staging"].get("review") in ("accept", "fix")]
    return sorted(rows, key=lambda r: (r["volume_id"], r["pdf_page"], r["id"]))


def match_one(record, index):
    terms = record.get("terms") or {}
    found = set()
    for key in keys(terms.get("en"), terms.get("th")) | keys(record.get("label"), None):
        found |= index.get(key, set())
    return sorted(found)


def match():
    concepts, _, _ = known()
    index = defaultdict(set)
    for ref, row in concepts.items():
        for key in row["keys"]:
            index[key].add(ref)
    rows = records()
    matched, rest = {}, []
    for r in rows:
        found = match_one(r, index)
        if len(found) == 1:
            matched[r["id"]] = found[0]
        else:
            rest.append({"id": r["id"], "candidates": found})
    result = {"records": len(rows), "matched": matched, "unresolved": rest,
              "counts": {"matched": len(matched), "ambiguous": sum(bool(x["candidates"]) for x in rest),
                         "unmatched": sum(not x["candidates"] for x in rest), "known_concepts": len(concepts)}}
    dump(OUT / "match.json", result)
    print(result["counts"], "of", len(rows))


# ---- classification -----------------------------------------------------------------------------------
def batches():
    ids = [x["id"] for x in load(OUT / "match.json")["unresolved"]]
    return [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]


def new_ref(en):
    return "TGN-" + hashlib.sha1(norm_en(en).encode("utf-8")).hexdigest()[:10]


def parse(text, ids, numbers, lift=None):
    """ids: record id per line number (1-based). numbers: concept number -> ref. Returns (decisions, problems).

    lift maps a navigation family to the concept above it, for records filed on the family itself.
    """
    rows = [x.strip() for x in text.splitlines() if x.strip()]
    if "E" not in rows:
        raise ValueError("reply is incomplete: no E line")
    rows = rows[:rows.index("E")]  # a reply has ended with a remark after its E line
    raw, problems = {}, []
    for row in rows:
        parts = [p.strip() for p in row.split("|")]
        if len(parts) < 2 or not parts[0].isdigit() or not 1 <= int(parts[0]) <= len(ids):
            problems.append(row)
            continue
        n = int(parts[0])
        if re.fullmatch(r"m?\d+", parts[1]):  # "9|m8": Sonnet has left out the A
            parts[1:2] = ["A", parts[1]]
        # Sonnet has written "n|N|type|English|Thai|p", with the parent last.
        if (parts[1] == "N" and len(parts) >= 5 and not re.fullmatch(r"m?\d+", parts[2])
                and re.fullmatch(r"m?\d+", parts[-1])):
            parts[2:] = [parts[-1]] + parts[2:-1]
        if parts[1] == "S":
            raw[n] = ("S",)
        elif parts[1] == "A" and len(parts) >= 3:
            raw[n] = ("A", parts[2])
        elif parts[1] == "N" and len(parts) >= 5 and norm_en(parts[4]):
            raw[n] = ("N", parts[2], parts[3], parts[4], parts[5] if len(parts) > 5 else "")
        else:
            problems.append(row)

    def ref(token):
        if token.startswith("m") and token[1:].isdigit():
            other = raw.get(int(token[1:]))
            return new_ref(other[3]) if other and other[0] == "N" else None
        return numbers.get(int(token)) if token.isdigit() else None

    out = {}
    for n, row in raw.items():
        record = ids[n - 1]
        if row[0] == "S":
            out[record] = {"action": "source_only"}
        elif row[0] == "A" and ref(row[1]) and not ref(row[1]).startswith("NAV-"):
            out[record] = {"action": "attach", "ref": ref(row[1])}
        elif row[0] == "A" and (lift or {}).get(ref(row[1])):
            out[record] = {"action": "attach", "ref": lift[ref(row[1])], "via_family": ref(row[1])}
        elif row[0] == "N":
            out[record] = {"action": "new", "ref": new_ref(row[3]), "parent": ref(row[1]), "type": row[2],
                           "en": row[3], "th": row[4]}
        else:
            problems.append(f"{n}: unusable {row}")
    return out, problems


def earlier(number):
    """New concepts from batches before this one, as {ref: decision}."""
    found = {}
    for k in range(1, number):
        path = OUT / f"batch-{k:02d}.decisions.json"
        if path.exists():
            for d in load(path)["decisions"].values():
                if d["action"] == "new":
                    found.setdefault(d["ref"], d)
    return found


def lifted(concepts):
    out = {}
    for ref, row in concepts.items():
        up, seen = row["parent"], set()
        while row["family"] and up in concepts and concepts[up]["family"] and up not in seen:
            seen.add(up)
            up = concepts[up]["parent"]
        if row["family"] and up in concepts and not concepts[up]["family"]:
            out[ref] = up
    return out


def prompt(number, concepts, rows_by_id):
    types = load(CORE / "data" / "vocabulary.json")["node_types"]
    order = sorted(concepts)
    index = {ref: k for k, ref in enumerate(order, 1)}
    listing = []
    for ref in order:
        row = concepts[ref]
        tag = " [family]" if row["family"] else ""
        listing.append(f"{index[ref]}|{row['en']}{tag}|{index.get(row['parent'], '')}")
    system = SYSTEM.replace("TYPES", ", ".join(types)) + "\nCONCEPTS\n" + "\n".join(listing)
    added = {ref: d for ref, d in earlier(number).items() if ref not in index}
    for ref in sorted(added):
        index[ref] = len(index) + 1
    extra = [f"{index[ref]}|{d['en']}|{index.get(d['parent'], '')}" for ref, d in sorted(added.items())]
    ids = batches()[number - 1]
    candidates = {x["id"]: x["candidates"] for x in load(OUT / "match.json")["unresolved"]}
    lines = []
    for n, key in enumerate(ids, 1):
        r = rows_by_id[key]
        terms = r.get("terms") or {}
        name = " / ".join(x.replace("|", " ") for x in (terms.get("en") or r.get("label"), terms.get("th")) if x)
        gloss = " ".join(r["gloss_en"].replace("|", " ").split())
        hint = candidates[key]
        if hint:
            gloss += " [label matches concepts " + ", ".join(str(index[h]) for h in hint) + "]"
        lines.append(f"{n}|{r['item_type']}|{name}|{gloss}")
    content = ("CONCEPTS added by earlier batches\n" + "\n".join(extra) + "\n\n" if extra else "")
    content += "RECORDS\n" + "\n".join(lines)
    return system, content, ids, {k: ref for ref, k in index.items()}


def classify(names):
    import anthropic
    import api_review as api

    client = anthropic.Anthropic()
    concepts, _, _ = known()
    rows_by_id = {r["id"]: r for r in records()}
    total = len(batches())
    wanted = range(1, total + 1) if names == ["all"] else [int(x) for x in names]
    for number in wanted:
        stem = OUT / f"batch-{number:02d}"
        if stem.with_suffix(".decisions.json").exists():
            print(f"batch {number:02d}: already done, skipped")
            continue
        system, content, ids, numbers = prompt(number, concepts, rows_by_id)
        reply, saved = stem.with_suffix(".out.txt"), stem.with_suffix(".map.json")
        if reply.exists() and saved.exists():  # numbers mean what they meant when the reply was written
            numbers = {int(k): v for k, v in load(saved).items()}
        if not reply.exists():
            dump(saved, numbers)
            api.call(client, api.SONNET, system, content, reply, f"candidate batch-{number:02d}", 32000,
                     output_config={"effort": "medium"})
        decisions, problems = parse(reply.read_text(encoding="utf-8"), ids, numbers, lifted(concepts))
        dump(stem.with_suffix(".decisions.json"), {"decisions": decisions, "problems": problems})
        print(f"batch {number:02d}: {dict(Counter(d['action'] for d in decisions.values()))}, "
              f"{len(ids) - len(decisions)} undecided")


def estimate():
    concepts, _, _ = known()
    rows_by_id = {r["id"]: r for r in records()}
    total = len(batches())
    system, content, ids, _ = prompt(1, concepts, rows_by_id)
    chars = sum(len(prompt(n, concepts, rows_by_id)[1]) for n in range(1, total + 1))
    sizes = [len(x) for x in batches()]
    print(f"{total} batches of up to {BATCH}, {sum(sizes)} records; system {len(system)} chars, "
          f"records {chars} chars (about {int(chars / 3 / 1000)}k tokens)")


# ---- assembly -----------------------------------------------------------------------------------------
def assemble():
    concepts, anchors, _ = known()
    matched = load(OUT / "match.json")
    rows_by_id = {r["id"]: r for r in records()}
    decisions = {k: {"action": "attach", "ref": v, "by": "label"} for k, v in matched["matched"].items()}
    problems = []
    for path in sorted(OUT.glob("batch-*.decisions.json")):
        saved = load(path)
        decisions.update(saved["decisions"])
        problems += saved["problems"]

    index = {}
    for ref, row in concepts.items():
        for key in row["keys"]:
            index.setdefault(key, ref)
    new, evidence = {}, defaultdict(list)
    for key, d in decisions.items():
        if d["action"] == "source_only":
            continue
        ref = d["ref"]
        if d["action"] == "new":
            same = index.get("en:" + norm_en(d["en"]))
            if same:
                ref = same
            else:
                new.setdefault(ref, d)
        r = rows_by_id[key]
        row = {"record": key, "source_id": r["source_id"], "pdf_page": r["pdf_page"],
               "printed_page": r["printed_page"], "locator": r["locator"]}
        flags = [f for f in r["staging"].get("flags", []) if f.startswith("number_")]
        if flags:
            row["flags"] = flags
        evidence[ref].append(row)

    gates = ["api_classification_unreviewed", "needs_evidence_claim"]
    added = {}
    types = set(load(CORE / "data" / "vocabulary.json")["node_types"])
    for ref, d in new.items():
        if d["type"] not in types:
            d["type"] = "technique" if d["type"] == "method" else "concept"
        added[ref] = {"provisional_id": ref, "label": {"en": d["en"], "th": d["th"] or None},
                      "type": d["type"], "parent": d["parent"]}
    for ref in evidence:
        if ref in concepts and concepts[ref]["source"] == "proposal":
            c = concepts[ref]
            added[ref] = {"provisional_id": ref, "label": {"en": c["en"], "th": c["th"]},
                          "type": c["type"], "parent": c["parent"]}

    parent = {ref: row["parent"] for ref, row in concepts.items()}
    parent.update({ref: row["parent"] for ref, row in added.items()})
    category_of = {anchor: cat for cat, anchor in anchors.items()}

    def category(ref):
        seen = set()
        while ref and ref not in seen:
            seen.add(ref)
            if ref in category_of:
                return category_of[ref], False
            ref = parent.get(ref)
        return None, ref in seen

    memberships, unplaced, cycles = [], [], []
    for ref, row in added.items():
        found, cycle = category(ref)
        row.update(ingestion_gates=gates, evidence=evidence.get(ref, []))
        if cycle:
            cycles.append(ref)
        if found:
            memberships.append({"concept": ref, "category_id": found, "role": "primary"})
        else:
            unplaced.append(ref)
    children = Counter(p for ref, p in parent.items() if p and (ref in added or concepts[ref]["source"] != "proposal"))
    undecided = [x["id"] for x in matched["unresolved"] if x["id"] not in decisions]
    dump(OUT / "candidate-delta.json", {
        "schema": 1, "run": "night-01-prose", "status": "candidate_not_ingested",
        "id_authority": "provisional only; no permanent ID reserved or allocated",
        "concepts": sorted(added.values(), key=lambda c: c["provisional_id"]),
        "memberships": sorted(memberships, key=lambda m: m["concept"]),
        "evidence_additions": {ref: rows for ref, rows in sorted(evidence.items()) if ref not in added},
        "source_only": sorted(k for k, d in decisions.items() if d["action"] == "source_only"),
        "undecided": undecided})
    report = {"records": matched["records"], "match": matched["counts"],
              "actions": dict(Counter(d["action"] for d in decisions.values())),
              "undecided": len(undecided), "candidate_concepts": len(added), "llm_new_concepts": len(new),
              "evidence_only_concepts": len(evidence) - len(set(evidence) & set(added)),
              "unplaced": unplaced, "cycles": cycles, "reply_problems": problems,
              "parents_over_10": {concepts.get(p, added.get(p, {})).get("en") or p: n
                                  for p, n in children.most_common() if n > 10}}
    dump(OUT / "report.json", report)
    print({k: (len(v) if isinstance(v, (list, dict)) and k not in ("match", "actions") else v)
           for k, v in report.items()})


def main(argv):
    command, names = (argv[0], argv[1:]) if argv else ("", [])
    if command == "match":
        match()
    elif command == "estimate":
        estimate()
    elif command == "classify" and names:
        classify(names)
    elif command == "assemble":
        assemble()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
