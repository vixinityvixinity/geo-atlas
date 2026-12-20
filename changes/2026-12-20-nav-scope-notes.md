## NAV heading scope notes (provisional ingestion)

704 of 743 NAV headings in headings.json now carry `scope_note` (+ `scope_note_status: model_drafted_provisional`), written deterministically from the earlier Haiku drafts in proposals/descriptions-missing/scope.jsonl by 08_Tools/enrichment/apply_scope_notes.py ($0, idempotent, never overwrites). The Regions panel shows the note above the "Groups N topics" line for a navigation category. 39 newer headings have no note yet.
