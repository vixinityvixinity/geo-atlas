#!/usr/bin/env python3
"""Offline checks for check_matches.py."""
import json
import tempfile
import types
from pathlib import Path

import check_matches as C

base = {"concept": "G1", "label": "Arkose", "statement": "s", "matched": "Arkose", "licence": "l", "url": "u"}
matches = [dict(base, source="open", quotable=True, definitions=["a"]), dict(base, source="closed", quotable=False),
           dict(base, source="gone", quotable=False)]
items, skipped = C.concepts_to_check(matches, [(("closed",), [("arkose", "secret words")])])
assert [s["definition"] for s in items[0]["sources"]] == ["a", "secret words"] and skipped == [("G1", "gone")]


class Fake:
    messages = property(lambda self: self)

    def create(self, **_):
        text = json.dumps({"verdicts": [{"n": 1, "v": "contradicts", "why": "10% not 25%"}, {"n": 2, "v": "supports"}]})
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=text)],
                                     usage=types.SimpleNamespace(input_tokens=500, output_tokens=100))


with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    assert C.run(Fake(), items, out, 1.0) == 0 and C.run(Fake(), items, out, 1.0) == 0
    assert len((out / "usage.jsonl").read_text().splitlines()) == 1  # resumed, not paid twice
    assert "secret" not in (out / "checks.jsonl").read_text() + (out / "checks.md").read_text()
    md = (out / "checks.md").read_text()
    assert "contradicts the atlas sentence: 1" in md and "link-only source: 1" in md
for bad in ('{"verdicts": []}', "no json"):
    try:
        C.parse(bad, 1)
        raise AssertionError(bad)
    except ValueError:
        pass
print("ok")
