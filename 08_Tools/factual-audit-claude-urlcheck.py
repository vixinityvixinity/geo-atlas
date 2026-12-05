"""Check that every evidence URL in a reader output resolves (curl, HEAD then GET; follows redirects).
Usage: factual-audit-claude-urlcheck.py READER.json OUT.json
Prints claims whose evidence has no reachable URL. 403/429 from bot protection count as reachable-unverified.
"""
import json, subprocess, sys
from pathlib import Path

d = json.loads(Path(sys.argv[1]).read_text("utf-8-sig"))
cache, result = {}, {}


def status(url):
    if url not in cache:
        code = "000"
        # HEAD, then GET; last, a plain GET with curl's own user agent (some sites stall on unknown agents)
        for extra, ua in ((["-I"], ["-A", "Mozilla/5.0 (fact-check link test)"]),
                          ([], ["-A", "Mozilla/5.0 (fact-check link test)"]), ([], [])):
            p = subprocess.run(["curl.exe", "-s", "-o", "NUL", "-L", "--max-time", "20" if extra else "60", *ua,
                                "-w", "%{http_code}", *extra, url.split("#")[0]], capture_output=True, text=True)
            code = p.stdout.strip()[-3:] or "000"
            if code.startswith(("2", "3")):
                break
        cache[url] = code
    return cache[url]


bad = {}
for p in d["pages"]:
    for r in p.get("register", []):
        codes = {e["url"]: status(e["url"]) for e in r.get("evidence", [])}
        result[r["claim_id"]] = codes
        # 401/403/429 (bot protection) and 5xx (server-side) do not show a dead link; 404/000 do
        ok = [u for u, c in codes.items() if c.startswith(("2", "3", "5")) or c in ("403", "429", "401")]
        if not ok:
            bad[r["claim_id"]] = codes
Path(sys.argv[2]).write_text(json.dumps({"checked": result, "no_reachable_source": bad}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"claims": len(result), "no_reachable_source": bad}, ensure_ascii=False, indent=1))
