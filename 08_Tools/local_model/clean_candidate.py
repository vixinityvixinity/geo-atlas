"""Clean the night-01 candidate taxonomy. Staging only: no IDs, no Core writes.

  python clean_candidate.py check             # apply the saved replies, write candidate-clean.json, no API
  python clean_candidate.py classify review   # one paid Sonnet call: wrong parents, duplicates, non-concepts
  python clean_candidate.py classify group1   # one paid Sonnet call: families for parents over 10 (group2 ...)

candidate-delta.json is never changed. Replies are saved in candidate/cleanup/ with the numbers they used and
are never requested again; deleting a reply and its map undoes that pass.
"""
from __future__ import annotations

import difflib
import hashlib
import re
import sys
from collections import Counter, defaultdict

import build_candidate as bc

sys.path.insert(0, str(bc.ROOT / "08_Tools" / "taxonomy"))
import taxonomy as tx  # noqa: E402

WORK = bc.OUT / "cleanup"
PASSES = ["review", "group1", "group2", "group3"]
LIMIT = 10

REVIEW = """You audit a draft geography taxonomy. Parent means "is a kind or a part of", organized the way a good
encyclopedia organizes the subject, not the way a school textbook groups it. Influence, cause, use, location and
contrast are not parent links.

TREE lists concepts as number|name, indented under their parent. A line marked * is a new draft entry that you
may change; unmarked lines are settled. [family] is a navigation container, not a concept. Text after -- is what
the source says. SUSPECT lists pairs with similar names.

Report only real errors in * entries, one per line, and nothing else:
M|k|p        move k: its parent is wrong; p is the correct existing parent
D|k|j        k means the same thing as j (synonym, plural, translation or restatement); merge k into j
X|k          k is not a concept (a statistic, sentence, activity of the book, one-off instance or property
             value); keep its source records as evidence of its parent
The last line is E.
Check every * entry. Do not move something only to refine it slightly or to balance counts: the parent must be
wrong, or a clearly more specific correct parent must exist in the tree. Two different things that are merely
related are not duplicates. A type is not a duplicate of its general concept.
"""

GROUP = """You organize overcrowded parents of a geography taxonomy. Aim for 4 to 8 direct children per parent,
never more than 10. Parent means "is a kind or a part of", as in a good encyclopedia of the subject.

For each PARENT you get its direct children as number|name -- source note. (n below) means the child has n
children of its own. [family] is a navigation container. OTHER lists further concepts a child may move under.

Answer with these lines only:
F|key|p|English|Thai|k,k,k   new navigation family "key" (A1, A2 ...) under p (a number or an earlier key)
                             holding children k
C|k|p                        move child k under p: an existing concept, family or key that k is truly a kind
                             or part of
The last line is E.
Example line: F|A1|12|Erosional landforms|ธรณีสัณฐานจากการกัดกร่อน|40,41,57

Rules:
- Handle EVERY PARENT block. Before you finish, count each one: left in place + new families directly under
  it must be 10 or fewer.
- Prefer C when a real concept (a sibling, or one in OTHER) is the correct academic parent.
- A family is a recognized academic grouping with a short noun-phrase name, an accurate Thai name, and at least
  3 members. No "Other", "General" or "Miscellaneous" families. Its name must differ from every concept name.
- After your lines each listed parent must have at most 10 direct children, counting new families and the
  children you left in place. Families themselves must hold at most 10; nest families if needed.
- Do not force an unrelated member into a family: leave it directly under the parent instead.
"""


def key_of(en):
    drop = {"natural", "the", "of"}
    return " ".join(sorted(bc.norm_en(w) for w in re.split(r"[^A-Za-z0-9]+", en.lower()) if w and w not in drop))


class Tree:
    def __init__(self):
        self.known, anchors, _ = bc.known()
        self.delta = bc.load(bc.OUT / "candidate-delta.json")
        self.anchors = anchors
        self.added = {c["provisional_id"]: dict(c, evidence=list(c["evidence"])) for c in self.delta["concepts"]}
        self.extra = {k: list(v) for k, v in self.delta["evidence_additions"].items()}
        self.label, self.th, self.parent, self.family = {}, {}, {}, set()
        for ref, row in self.known.items():
            if row["source"] != "proposal":
                self.put(ref, row["en"], row["th"], row["parent"], row["family"])
        for ref, c in self.added.items():
            self.put(ref, c["label"]["en"], c["label"]["th"], c["parent"], False)
        # A parent that is only a registry proposal has no evidence here: climb to the nearest real one.
        self.skipped_parents = {}
        for ref, up in list(self.parent.items()):
            first, seen = up, set()
            while up and up not in self.label and up not in seen:
                seen.add(up)
                up = (self.known.get(up) or {}).get("parent")
            if up != first:
                self.skipped_parents[self.label[ref]] = self.known.get(first, {}).get("en", first)
                self.parent[ref] = up
        self.new_families, self.merged, self.demoted, self.moved, self.flags = {}, [], [], {}, []
        self.records = {r["id"]: r for r in bc.records()}

    def put(self, ref, en, th, parent, family):
        self.label[ref], self.th[ref], self.parent[ref] = en, th, parent
        if family:
            self.family.add(ref)

    def children(self):
        out = defaultdict(list)
        for ref, up in self.parent.items():
            if up:
                out[up].append(ref)
        for kids in out.values():
            kids.sort(key=lambda r: self.label[r].casefold())
        return out

    def above(self, ref):
        seen = []
        while ref and ref not in seen:
            seen.append(ref)
            ref = self.parent.get(ref)
        return seen

    def note(self, ref, words=14):
        rows = (self.added.get(ref) or {}).get("evidence") or []
        if not rows:
            return ""
        return " ".join(self.records[rows[0]["record"]]["gloss_en"].replace("|", " ").split()[:words])

    def move(self, child, up):
        if child not in self.label or up not in self.label or child in self.above(up):
            return False
        if self.parent[child] != up:
            self.moved.setdefault(child, self.parent[child])
            self.parent[child] = up
        return True

    def remove(self, ref, into, bucket):
        """Fold a candidate concept into another node: its evidence and children go with it."""
        if ref not in self.added or into not in self.label or ref == into:
            return False
        if ref in self.above(into):
            self.parent[into] = self.parent[ref]
        for child, up in list(self.parent.items()):
            if up == ref:
                self.parent[child] = into
        rows = self.added.pop(ref)["evidence"]
        if into in self.added:
            self.added[into]["evidence"] += rows
        else:
            self.extra.setdefault(into, []).extend(rows)
        bucket.append({"ref": ref, "label": self.label[ref], "into": into, "into_label": self.label[into],
                       "evidence": len(rows)})
        del self.label[ref], self.th[ref], self.parent[ref]
        self.moved.pop(ref, None)
        return True

    # ---- replies --------------------------------------------------------------------------------------
    def apply(self, name, text, numbers):
        rows = [x.strip() for x in text.splitlines() if x.strip()]
        if "E" not in rows:
            raise ValueError(f"{name}: reply has no E line")
        keys, gone = {}, {}

        def ref(token):
            token = token.strip()
            found = keys.get(token) or (numbers.get(token))
            while found in gone:
                found = gone[found]
            return found

        for row in rows[:rows.index("E")]:
            p = [x.strip() for x in row.split("|")]
            ok = False
            if p[0] in ("M", "C") and len(p) >= 3:
                ok = self.move(ref(p[1]), ref(p[2]))
            elif p[0] == "D" and len(p) >= 3:
                a, b = ref(p[1]), ref(p[2])
                if a and b and a not in self.added and b in self.added:
                    a, b = b, a
                if a and b and a != b and a not in self.added:
                    self.flags.append(f"two settled entries may be duplicates: {self.label[a]} / {self.label[b]}")
                    ok = True
                elif self.remove(a, b, self.merged):
                    gone[a], ok = b, True
            elif p[0] == "X" and len(p) >= 2:
                a = ref(p[1])
                up = self.parent.get(a)
                while up in self.family:
                    up = self.parent.get(up)
                if up and self.remove(a, up, self.demoted):
                    gone[a], ok = up, True
            elif p[0] == "F" and len(p) >= 6:
                up, en, th = ref(p[2]), p[3], p[4]
                if re.search("[฀-๿]", en) and not re.search("[฀-๿]", th):
                    en, th = th, en  # a reply has written Thai first
                kids = [ref(k) for k in p[5].split(",")]
                same = next((r for r, x in self.label.items() if bc.norm_en(x) == bc.norm_en(en)), None)
                if same:  # the proposed family already exists as a concept or family
                    keys[p[1]], node = same, same
                    ok = True
                elif up and re.search("[฀-๿]", th):
                    node = "NAV-N-" + hashlib.sha1(bc.norm_en(en).encode()).hexdigest()[:10]
                    self.put(node, en, th, up, True)
                    self.new_families[node] = en
                    keys[p[1]], ok = node, True
                if ok:
                    for kid in kids:
                        if kid and kid != node:
                            self.move(kid, node)
            if not ok:
                self.flags.append(f"{name}: not applied: {row}")

    def replay(self, upto=None):
        for name in PASSES:
            if name == upto:
                break
            reply, saved = WORK / f"{name}.out.txt", WORK / f"{name}.map.json"
            if reply.exists():
                self.apply(name, reply.read_text(encoding="utf-8"), bc.load(saved))
        for node in list(self.new_families):  # a category needs at least two members
            kids = [r for r, up in self.parent.items() if up == node]
            if len(kids) < 2:
                for kid in kids:
                    self.parent[kid] = self.parent[node]
                del self.new_families[node], self.label[node], self.th[node], self.parent[node]
                self.family.discard(node)
        if upto is None:
            self.apply_manual()
        return self

    def apply_manual(self):
        """cleanup/manual.json: hand corrections of the replies, by label."""
        path = WORK / "manual.json"
        if not path.exists():
            return
        manual = bc.load(path)
        find = {x.casefold(): r for r, x in self.label.items()}
        for old, (en, th) in manual.get("rename", {}).items():
            node = find[old.casefold()]
            self.label[node], self.th[node] = en, th
            self.new_families[node] = en
        for child, up in manual.get("move", {}).items():
            if not self.move(find[child.casefold()], find[up.casefold()]):
                self.flags.append(f"manual: not applied: {child} -> {up}")


def suspects(tree):
    refs = sorted(tree.label)
    out = set()
    by_key, by_th = defaultdict(list), defaultdict(list)
    for ref in refs:
        by_key[key_of(tree.label[ref])].append(ref)
        if tree.th[ref]:
            by_th[bc.norm_th(tree.th[ref])].append(ref)
    for group in list(by_key.values()) + list(by_th.values()):
        out |= {(a, b) for a in group for b in group if a < b}
    keys = list(by_key)
    for key in keys:
        for other in difflib.get_close_matches(key, keys, n=4, cutoff=0.92):
            out |= {(a, b) for a in by_key[key] for b in by_key[other] if a < b}
    return sorted((a, b) for a, b in out if a in tree.added or b in tree.added)


def review_prompt(tree):
    kids, lines, numbers = tree.children(), [], {}
    index = {}

    def walk(ref, depth):
        index[ref] = str(len(index) + 1)
        numbers[index[ref]] = ref
        star = "*" if ref in tree.added else ""
        tag = " [family]" if ref in tree.family else ""
        note = tree.note(ref) if star else ""
        lines.append(f"{'. ' * depth}{star}{index[ref]}|{tree.label[ref]}{tag}" + (f" -- {note}" if note else ""))
        for child in kids.get(ref, []):
            walk(child, depth + 1)

    for root in sorted((r for r, up in tree.parent.items() if not up), key=lambda r: tree.label[r]):
        walk(root, 0)
    pairs = [f"{index[a]}, {index[b]}" for a, b in suspects(tree)]
    return "TREE\n" + "\n".join(lines) + "\n\nSUSPECT\n" + "\n".join(pairs), numbers


def over(tree):
    return {p: k for p, k in tree.children().items() if len(k) > LIMIT}


def group_prompt(tree):
    kids = tree.children()
    index = {ref: str(n) for n, ref in enumerate(sorted(tree.label, key=lambda r: tree.label[r].casefold()), 1)}
    numbers = {n: ref for ref, n in index.items()}
    blocks, listed = [], set()
    for up, members in sorted(over(tree).items(), key=lambda x: -len(x[1])):
        path = " > ".join(tree.label[r] for r in reversed(tree.above(up)))
        rows = [f"PARENT {index[up]}|{path} ({len(members)} children)"]
        for ref in members:
            note = tree.note(ref, 10)
            below = f" ({len(kids[ref])} below)" if kids.get(ref) else ""
            tag = " [family]" if ref in tree.family else ""
            rows.append(f"{index[ref]}|{tree.label[ref]}{tag}{below}" + (f" -- {note}" if note else ""))
        listed |= set(members) | {up}
        blocks.append("\n".join(rows))
    other = {r for up in over(tree) for r in tree.label if up in tree.above(r)[1:]} - listed
    rows = [f"{index[r]}|{tree.label[r]}" for r in sorted(other, key=lambda r: tree.label[r].casefold())]
    return "\n\n".join(blocks) + "\n\nOTHER\n" + "\n".join(rows), numbers


def classify(name):
    reply = WORK / f"{name}.out.txt"
    if reply.exists():
        print(f"{name}: already done")
        return
    tree = Tree().replay(upto=name)
    if name != "review" and not over(tree):
        print("no parent over 10, nothing to ask")
        return
    content, numbers = review_prompt(tree) if name == "review" else group_prompt(tree)
    bc.dump(WORK / f"{name}.map.json", numbers)
    import anthropic
    import api_review as api
    api.call(anthropic.Anthropic(), api.SONNET, REVIEW if name == "review" else GROUP, content, reply,
             f"cleanup {name}", 32000, output_config={"effort": "high"})


def check():
    tree = Tree().replay()
    kids = tree.children()
    types = set(bc.load(bc.CORE / "data" / "vocabulary.json")["node_types"])
    category_of = {anchor: cat for cat, anchor in tree.anchors.items()}
    roots = set(tx.BRANCH_ROOTS)
    memberships, unplaced = [], []
    for ref in sorted(tree.added):
        found = next((category_of[r] for r in tree.above(ref) if r in category_of), None)
        if found:
            memberships.append({"concept": ref, "category_id": found, "role": "primary"})
        else:
            unplaced.append(tree.label[ref])
    cycles = [tree.label[r] for r in tree.label if tree.parent.get(tree.above(r)[-1])]
    labels = defaultdict(list)
    for ref in tree.label:
        labels[bc.norm_en(tree.label[ref])].append(ref)
    evidence = [x["record"] for c in tree.added.values() for x in c["evidence"]]
    evidence += [x["record"] for rows in tree.extra.values() for x in rows]
    expected = len(tree.records) - len(tree.delta["source_only"]) - len(tree.delta["undecided"])
    errors = {
        "bad_type": sorted(c["label"]["en"] for c in tree.added.values() if c["type"] not in types),
        "missing_parent": sorted(tree.label[r] for r, up in tree.parent.items() if up and up not in tree.label),
        "unplaced": unplaced, "cycles": cycles,
        "duplicate_new_labels": sorted(tree.label[v[0]] for v in labels.values()
                                       if len(v) > 1 and any(r in tree.added for r in v)),
        "small_new_families": sorted(en for node, en in tree.new_families.items() if len(kids.get(node, [])) < 2),
        "evidence_lost_or_repeated": [] if len(evidence) == len(set(evidence)) == expected
        else [f"{len(set(evidence))} unique of {len(evidence)}, expected {expected}"],
    }
    settled_moves = {r: old for r, old in tree.moved.items() if r not in tree.added and r not in tree.new_families}
    new_moves = {r: old for r, old in tree.moved.items() if r in tree.added}
    out_concepts = [dict(c, parent=tree.parent[ref]) for ref, c in sorted(tree.added.items())]
    bc.dump(bc.OUT / "candidate-clean.json", {
        "schema": 1, "run": "night-01-prose", "status": "candidate_not_ingested",
        "id_authority": "provisional only; no permanent ID reserved or allocated",
        "categories": [{"id": n, "label": {"en": tree.label[n], "th": tree.th[n]}, "parent": tree.parent[n],
                        "origin": "api_cleanup_unreviewed"} for n in sorted(tree.new_families)],
        "concepts": out_concepts, "memberships": memberships,
        "moves_of_settled_entries": [{"ref": r, "label": tree.label[r], "from": old, "parent": tree.parent[r]}
                                     for r, old in sorted(settled_moves.items())],
        "evidence_additions": dict(sorted(tree.extra.items())),
        "source_only": tree.delta["source_only"], "undecided": tree.delta["undecided"]})
    name = lambda r: tree.label.get(r) or (tree.known.get(r) or {}).get("en") or r
    report = {
        "concepts": len(tree.added), "new_families": len(tree.new_families), "merged": tree.merged,
        "demoted": tree.demoted,
        "moved": sorted(f"{tree.label[r]}: {name(old)} -> {name(tree.parent[r])}" for r, old in new_moves.items()),
        "settled_entries_moved": len(settled_moves),
        "parents_over_10": {tree.label[p]: len(k) for p, k in over(tree).items()},
        "suspect_pairs_kept": [f"{tree.label[a]} / {tree.label[b]}" for a, b in suspects(tree)],
        "parents_skipped_unevidenced_proposal": tree.skipped_parents,
        "flags": tree.flags, "errors": errors,
    }
    bc.dump(bc.OUT / "clean-report.json", report)
    print({k: (v if isinstance(v, int) else len(v)) for k, v in report.items() if k != "errors"})
    print("over 10:", report["parents_over_10"])
    print("errors:", {k: v[:8] for k, v in errors.items() if v} or "none")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["check"]:
        check()
    elif sys.argv[1:2] == ["classify"] and sys.argv[2:] and sys.argv[2] in PASSES:
        classify(sys.argv[2])
    else:
        raise SystemExit(__doc__)
