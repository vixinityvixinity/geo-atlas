# Reader protocol, version 2 (compact packets)

Used from Pilot 2. The authoritative text is `PROTOCOL` in `pipeline.py`, which is written at the top of every
reader packet; the copy below is generated from it. Version 1 (`READER_PROTOCOL.md`) stays for Pilot 1.

## Concept levels
1. Major disciplines and subject domains.
2. Core geographical concepts.
3. Detailed concepts, subtypes, mechanisms and techniques.
4. Attached knowledge: definitions, examples, properties, numbers, limitations. Not a node.

Levels 1 to 3 are eligible for nodes. Level 4 is stored as items attached to a concept. Proposals live in
`registry/proposals.json` with stable provisional `TGP-` IDs. Permanent IDs are allocated by the controller.

## Orchestration
`pipeline.py packet` writes `packets/<batch>.txt` and an empty `reader/<batch>.txt`. A reader gets only the packet
path and the output path. `build` then `validate`. For rejected records: `retry OUT <batch>`, and the reader writes
only corrected records to `reader/<batch>.retry.txt` (then `.retry2.txt`). For interrupted batches `status` lists the
packet line ranges still to read; that output goes to `reader/<batch>.resume.txt`. `retry` and `status` create these
output files as stubs, because the reader can only edit.

From rollout 1 on, the reader is the `tgeo-reader` subagent (`.claude/agents/tgeo-reader.md`), batches are six
consecutive pages, and `rollout.py` adds the quality review, batch gates, concern quarantine and token breakdown
(see `rollout1/RUNBOOK.md`).

## Packet text
```
# TGeo compact reader protocol (packet-2)
Extract ALL meaningful geographical knowledge on every PAGE below, ordinary content included. OCR lines are
merged from two engines and are NOT verified. Cite them by the line number shown at the left of this file.
When a page lists an image, read it once and check formulas, numbers, operators, super/subscripts, units,
diagram and map labels, and any line marked ? against it. Never invent text, G-ids or TGP-ids. Do not research.
Skip running headers, page numbers, credits and answer options. AUDIT notes: every audited passage on the page
still gets an item with an A record, quarantined ones included (the build stores those as quarantined). Gloss
them as what the source claims, never as established fact.

Output: one record per line, fields separated by |, no blank commentary, no markdown.
P|page_id|page_kind|printed_page            starts a page. page_kind: body figures exercises front_matter title bibliography blank other
I|n|type|lines|ref|english|thai|gloss       n counts from 1 on each page. lines like 40-43,47
   type: concept term definition process mechanism model theory principle method classification formula
         diagram map table illustration example case_study fact causal distinction limitation prerequisite
   ref: a known G000000 or TGP id, or new:kebab-key (declare it with N), or - (index only)
   english/thai: normalized term; both required for concept term definition process mechanism model theory
         principle method classification; otherwise english is a short label and thai may be empty
   gloss: what the SOURCE says, concise English (about 6-20 words). Never silently correct the source.
X|n|corrected original wording             RARE: only when a term, name, number, symbol or the meaning is wrong or
   missing in the cited lines. Never for spacing, Thai vowel/tone slips or punctuation. Give the wording as printed.
F|n|notation|sym=meaning[unit]; sym=meaning[-]|assumptions or -|applicability     required for formula
V|n|subject|what a learner should get|ref,ref                                    required for diagram map table illustration
Q|n|suspected scientific error not already in an AUDIT note (state it, do not correct)
A|n|claim_id
R|from_ref|relation|to_ref|n,n|S            S = stated by the source. evidence = item numbers of this same page
   Propose a relation only when the cited lines state it. Never infer one; a page may have none.
N|key|level|english|thai|node_type|category|synonym;synonym|why
   level 2 core concept, 3 detailed concept/subtype/mechanism/technique. Definitions, examples, properties,
   numbers and limitations are level 4: attach them as items to a concept, never as N. Propose a node only if
   it has independent explanatory value and relationships; genuine subtypes (e.g. cloud genera) qualify.
   category: an id below, or gap:short reason
E|page_id                                  ends the page. A page without its E line is discarded.
An item that continues across pages is written once, citing lines from both pages (context lines included).
Every item must cite at least one line of its own page. Never write an item from context lines alone.
```
