#!/usr/bin/env python3
"""Offline checks for match_glossaries.py."""
import match_glossaries as M

text = "Glossary\nold contents line\nGlossary\naa (Chapter 4) a lava flow\nwith a blocky surface\n705 Steven Earle\n" \
       "varves (Chapter 6) yearly layers\nAppendix 1\nnot a definition\n"
entries = M.textbook_glossary(text)
assert entries == [("aa", "a lava flow with a blocky surface"), ("varves", "yearly layers")], entries
assert M.key("Suture (geology)") == M.key("sutures") == "suture"
assert M.key("Core–mantle boundary") == M.key("core-mantle boundary")
concepts = [{"id": "G1", "label": {"en": "Varve"}}, {"id": "G2", "label": {"en": "Lava"}, "aliases": ["aa"]}]
items = [{"concept": "G1"}, {"concept": "G2"}]
assert [r["concept"] for r in M.match(items, concepts, entries)] == ["G1", "G2"]
assert [r["concept"] for r in M.match(items, concepts, entries, {("G2", "aa")})] == ["G1"]
print("ok")
