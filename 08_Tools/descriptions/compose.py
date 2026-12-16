"""English descriptions for the provisional fill concepts, composed verbatim from their own sourced findings.

  python compose.py pick    # API: Haiku chooses and orders finding numbers; Sonnet rechecks refusals
  python compose.py apply   # deterministic: write Core descriptions from selections.json (--check: write nothing)

No model writes any description text, so nothing can enter a description that is not already a finding.
`pick` needs ANTHROPIC_API_KEY, is resumable and stops at CAP dollars (usage.jsonl beside the selections).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core/data"
OUT = ROOT / "03_Atlas_Core/proposals/descriptions-fill"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M in, out, as in describe.py
CAP, BATCH, MOST = 3.0, 20, 3
STATUS = "provisional_composed_from_findings"
SYSTEM = """You assemble descriptions for a geography atlas. For each concept you get its name and numbered statements.
Choose 1 to 3 statement numbers that together best describe the concept, the defining statement first.
Skip statements that repeat each other, are trivia, or need missing context to be understood.
Flag D if the first chosen statement says what the concept is, N if none does.
If no statement is about this concept in the sense its name and field imply, answer NONE.
Output exactly one line per concept, nothing else:
ID|D|2,1,3   or   ID|N|1,4   or   ID|NONE|reason in at most 10 words"""


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def targets():
    findings = {f["id"]: f for f in read(DATA / "scientific_findings.json")}
    concepts = read(DATA / "concepts.json")
    fill = [c for c in concepts if c.get("record_origin") == "fill_provisional_01"]
    return concepts, fill, findings


def lines(name):
    p = OUT / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def append(name, row):
    with open(OUT / name, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def spent():
    return sum(u["cost"] for u in lines("usage.jsonl"))


def ask(model, content):
    pin, pout = PRICES[model]
    max_out = 4000
    # ten times the listed price is assumed for the guard, so a wrong price table cannot break the cap
    if spent() + ((len(content) + len(SYSTEM)) / 1.4 * pin + max_out * pout) / 1e5 > CAP:
        raise SystemExit("API cap reached, spent $%.3f" % spent())
    body = json.dumps({"model": model, "max_tokens": max_out, "system": SYSTEM,
                       "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
        "content-type": "application/json"})
    for i in range(6):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                j = json.load(r)
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code = getattr(e, "code", None)
            if i == 5 or (code and code not in (408, 429, 500, 502, 503, 529)):
                raise SystemExit("API error %s %s" % (code, e.read()[:300] if code else e))
            time.sleep(10 * (i + 1))
    u = j.get("usage", {})
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    append("usage.jsonl", {"model": model, "in": tin, "out": u.get("output_tokens", 0),
                           "cost": (tin * pin + u.get("output_tokens", 0) * pout) / 1e6})
    return "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")


def pick_round(model, todo, findings):
    """One pass over `todo`; returns {concept id: row} for every line that parses and is in range."""
    got = {}
    for n in range(0, len(todo), BATCH):
        batch = {c["id"]: c for c in todo[n:n + BATCH]}
        content = "\n\n".join("%s | %s (%s)\n%s" % (
            i, c["label"]["en"], c.get("type"),
            "\n".join("%d. %s" % (k, findings[f]["statement"]) for k, f in enumerate(c["findings"], 1)))
            for i, c in batch.items())
        for line in ask(model, content).splitlines():
            a = [x.strip(" *`") for x in line.split("|")]
            c = batch.get(a[0]) if a else None
            if not c or len(a) < 2:
                continue
            row = {"id": c["id"], "model": model}
            if a[1] == "NONE":
                row.update(flag="NONE", findings=[], reason=a[2] if len(a) > 2 else "")
            elif a[1] in ("D", "N") and len(a) > 2:
                nums = [int(x) for x in re.findall(r"\d+", a[2])]
                nums = [k for k in dict.fromkeys(nums) if 0 < k <= len(c["findings"])][:MOST]
                if not nums:
                    continue
                row.update(flag=a[1], findings=[c["findings"][k - 1] for k in nums])
            else:
                continue
            got[c["id"]] = row
        print("%s %d/%d spent $%.3f" % (model, min(n + BATCH, len(todo)), len(todo), spent()), flush=True)
    return got


def pick():
    OUT.mkdir(parents=True, exist_ok=True)
    _, fill, findings = targets()
    for _ in range(2):  # second go only for lines the model omitted or garbled
        have = {r["id"] for r in lines("haiku.jsonl")}
        for row in pick_round(HAIKU, [c for c in fill if c["id"] not in have], findings).values():
            append("haiku.jsonl", row)
    first = {r["id"]: r for r in lines("haiku.jsonl")}
    have = {r["id"] for r in lines("sonnet.jsonl")}
    refused = [c for c in fill if first.get(c["id"], {}).get("flag") == "NONE" and c["id"] not in have]
    for row in pick_round(SONNET, refused, findings).values():
        append("sonnet.jsonl", row)
    final = dict(first, **{r["id"]: r for r in lines("sonnet.jsonl")})
    rows = [final[c["id"]] for c in fill if c["id"] in final]
    (OUT / "selections.json").write_bytes((json.dumps(rows, ensure_ascii=False, indent=1) + "\n").encode())
    count = {k: sum(r["flag"] == k for r in rows) for k in ("D", "N", "NONE")}
    print("targets %d, decided %d, %s, spent $%.3f" % (len(fill), len(rows), count, spent()))


def build(fill, findings):
    own = {c["id"]: set(c["findings"]) for c in fill}
    out = {}
    for r in read(OUT / "selections.json"):
        if not r["findings"]:
            continue
        if not set(r["findings"]) <= own[r["id"]]:
            raise SystemExit("finding of another concept in %s" % r["id"])
        out[r["id"]] = {"en": " ".join(findings[f]["statement"] for f in r["findings"]),
                        "sentences": [{"text": findings[f]["statement"], "sources": [f]} for f in r["findings"]],
                        "findings": r["findings"], "defines": r["flag"] == "D",
                        "status": STATUS, "provisional": True, "sources": {}}
    return out


def apply():
    concepts, fill, findings = targets()
    out = build(fill, findings)
    for c in fill:
        if c["id"] in out:
            c["description"] = out[c["id"]]
        else:
            c.pop("description", None)
    print("written %d of %d fill concepts" % (len(out), len(fill)))
    if "--check" not in sys.argv:
        (DATA / "concepts.json").write_bytes((json.dumps(concepts, ensure_ascii=False, indent=2) + "\n").encode())


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "pick" and not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    {"pick": pick, "apply": apply}.get(mode, lambda: sys.exit(__doc__))()
