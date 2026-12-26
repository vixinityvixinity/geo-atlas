"""Mine alternative names for each Core concept from text already in Core. Deterministic, $0, no network.

Reads 03_Atlas_Core/data/concepts.json. A name is proposed only when the concept's own description says
"also called / also known as / sometimes called / formerly / abbreviated" followed by a short name.
A proposal is dropped when it equals the concept's own label or an existing alias, or when it is the label of a
different concept (a synonym must never take over a name that is a concept of its own).
Output: 03_Atlas_Core/proposals/aliases/mined.json (all status "provisional").
Usage: python -B -X utf8 08_Tools/aliases/mine_aliases.py [--out PATH]
"""
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core" / "data"
LEAD = re.compile(r"\b(?:also (?:commonly |often |sometimes )?(?:called|known as|termed|referred to as|named)|"
                  r"(?:commonly|sometimes|often|informally|historically|formerly|alternatively) (?:called|known as|termed|referred to as)|"
                  r"or simply|abbreviated(?: as)?|colloquially)\s+", re.I)
STOP = re.compile(r"\s*(?:[,;.:()]|\s+(?:and|but|which|that|where|when|because|is|are|was|were|in|of the|as)\s)")
BAD = re.compile(r"^(?:the following|a |an |this|these|those|such|well|being|one|it\b|for\b|is\b|are\b|ends\b|to\b|with\b|by\b)", re.I)


def fold(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.casefold())).strip()


def names_after(text):
    for m in LEAD.finditer(text):
        rest = text[m.end():]
        out = []
        while True:
            rest = rest.lstrip("\"'“‘ ")
            s = STOP.search(rest)
            name = (rest[:s.start()] if s else rest[:60]).strip("\"'”’ ")
            if name: out.append(name)
            nxt = re.match(r"\s*(?:,\s*)?(?:or|and)\s+(?=[\"'“‘A-Za-z])", rest[s.start():] if s else "")
            if s and rest[s.start():].startswith(",") is False and nxt is None: break
            # list continuation only for "A, B, or C" / "A or B" forms
            tail = rest[s.start():] if s else ""
            m2 = re.match(r"\s*,?\s*(?:or|and)\s+", tail) or re.match(r"\s*,\s+(?=[\"'“‘]?[A-Z]?[a-z]+(?:\s[a-z]+){0,2}\s*(?:,|\s+or\s))", tail)
            if not m2 or len(out) >= 4: break
            rest = tail[m2.end():]
        yield from out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "03_Atlas_Core/proposals/aliases/mined.json"))
    a = ap.parse_args()
    concepts = json.loads((CORE / "concepts.json").read_text(encoding="utf-8"))
    owner = {}
    for c in concepts:
        owner.setdefault(fold(c["label"]["en"]), c["id"])
        for al in c.get("aliases", []): owner.setdefault(fold(al), c["id"])
    props, dropped = [], {"own_name": 0, "other_concept": 0, "shape": 0}
    for c in concepts:
        text = (c.get("description") or {}).get("en", "")
        known = {fold(c["label"]["en"])} | {fold(x) for x in c.get("aliases", [])}
        seen = set()
        for n in names_after(text):
            f = fold(n)
            if not f or f in seen: continue
            seen.add(f)
            if f in known: dropped["own_name"] += 1; continue
            parts = [re.sub(r"^the\s+", "", x.strip(), flags=re.I) for x in re.split(r"\s+or\s+", n)]
            for n in parts:
                f = fold(n)
                if not f or f in known: dropped["own_name"] += 1; continue
                if len(n) > 40 or len(n.split()) > 3 or BAD.match(n) or not re.search(r"[A-Za-z]", n): dropped["shape"] += 1; continue
                if f in owner and owner[f] != c["id"]: dropped["other_concept"] += 1; continue
                props.append({"concept": c["id"], "label": c["label"]["en"], "alias": n, "source": "own_description", "status": "provisional"})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"proposals": props, "dropped": dropped}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(props), "proposed;", dropped)


if __name__ == "__main__":
    main()
