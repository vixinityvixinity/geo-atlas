#!/usr/bin/env python3
"""Bulk labelling of open-licence diagrams: proposed tappable labels linked to Core concepts, for review.

  python annotate.py fetch                 # free: download Commons originals, list the Physical Geology crops
  python annotate.py read  [--limit N]     # API, Haiku: every printed label in each image and its box in pixels
  python annotate.py match [--limit N]     # free first (names, aliases, legends); Haiku only for labels left over
  python annotate.py review                # free: annotate/review.html, outlines over each image, accept or reject
  python annotate.py accept decisions.json # free: accepted parts -> visuals/links/VIS-A*.json + specs, then links.py build
  python annotate.py run   [--limit N]     # fetch, read, match, review in one go
  --dry-run: no API calls; prints what would be sent.  --out DIR: work folder (default 03_Atlas_Core/visuals/annotate)

Images are never edited: an overlay stores each label's box as fractions 0..1 of the image (links contract,
norm_polygon). Everything read and matched stays "proposed" until the owner accepts it on the review page.
API steps need ANTHROPIC_API_KEY, resume where they stopped, and stop at CAP dollars (usage.jsonl in the work folder).
Inputs: audit/commons-candidates.json (open licences only) and pg-figures/manifest.json (run pg_crop.py first).
"""
import argparse
import base64
import collections
import difflib
import hashlib
import html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import links as L  # noqa: E402

ROOT = L.ROOT
VIS = ROOT / "03_Atlas_Core/visuals"
DATA = ROOT / "03_Atlas_Core/data"
HAIKU = "claude-haiku-5-5"
PRICE = (0.10, 0.50)  # $ per million tokens in, out (prompts under 100k tokens)
CAP = float(os.environ.get("TGEO_CAP") or 2.0)  # the paid-run workflow sets TGEO_CAP
OPEN = {"CC BY", "CC BY-SA", "PD/CC0"}
UA = "TGeoAtlasDiagramPilot/0.1 (https://github.com/vixinityvixinity/geo-atlas)"
PG_URL = "https://opentextbc.ca/physicalgeology2ed/"
STOP = set("a an the of and or in on to for by with from at as is are into its this that".split())

READ_SYSTEM = """You read labelled geography and geology diagrams. You get one image and its size in pixels.
List every text label printed on the image that names a thing, place, process, layer or part, including single letters or numbers that act as keys.
Skip titles, credits, copyright lines, scale bars and axis tick numbers.
For each label give its exact text and one bounding box around all of its lines, in pixels of this image: x0,y0 is the top left corner, x1,y1 the bottom right.
Output one line per label and nothing else:
text|x0,y0,x1,y1"""

MATCH_SYSTEM = """You link the labels of one geography diagram to concepts in an atlas.
For each numbered label you get candidate concepts as ID name (type).
Choose the candidate that is exactly what the label names in this diagram. If none is the same thing (only related, broader or narrower), answer NONE.
Output one line per label and nothing else:
1|G000123   or   2|NONE"""


# ---------- files ----------

def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def jsonl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()] if Path(p).exists() else []


def append(p, row):
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def sha1(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def rel(p):
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:  # a work folder outside the repo (tests)
        return str(Path(p).resolve())


def ext_of(b):
    return ".png" if b[:4] == b"\x89PNG" else ".gif" if b[:3] == b"GIF" else ".jpg"


def media_type(b):
    return "image/png" if b[:4] == b"\x89PNG" else "image/gif" if b[:3] == b"GIF" else "image/jpeg"


def fits(w, h, edge=1568, tokens=1568):
    """True when no Claude model resizes the image, so pixel answers map straight back (standard tier limits)."""
    return math.ceil(w / 28) * 28 <= edge and math.ceil(h / 28) * 28 <= edge and math.ceil(w / 28) * math.ceil(h / 28) <= tokens


THUMBS = (250, 330, 500, 960, 1280)  # Wikimedia serves only standard thumbnail widths; others get HTTP 429


def fit_width(w, h):
    ok = [k for k in THUMBS if k <= w and fits(k, max(1, round(k * h / w)))]
    return max(ok, default=THUMBS[0])


# ---------- network ----------

def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
            time.sleep(2)  # Wikimedia asks for serial, polite fetching
            return b if binary else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or i == 2:
                raise
            time.sleep(min(int(e.headers.get("Retry-After") or 0) or 30 * (i + 1), 300))


def commons_info(title, width):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "titles": title,
                                "iiprop": "url|sha1|size|mime", "iiurlwidth": width})
    page = next(iter(get("https://commons.wikimedia.org/w/api.php?" + q)["query"]["pages"].values()))
    return page["imageinfo"][0]


def spent(out):
    return sum(u["cost"] for u in jsonl(out / "usage.jsonl"))


def ask(out, system, content, est_in, dry, max_out=6000):
    # the guard assumes ten times the listed price, so a wrong price table cannot break the cap
    guess = (est_in * PRICE[0] + max_out * PRICE[1]) * 10 / 1e6
    if spent(out) + guess > CAP:
        raise SystemExit("API cap reached: spent $%.3f of $%.2f" % (spent(out), CAP))
    if dry:
        print("  dry run: would send ~%d tokens to %s" % (est_in, HAIKU))
        return None
    body = json.dumps({"model": HAIKU, "max_tokens": max_out, "system": system,
                       "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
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
    append(out / "usage.jsonl", {"model": HAIKU, "in": tin, "out": u.get("output_tokens", 0),
                                 "cost": (tin * PRICE[0] + u.get("output_tokens", 0) * PRICE[1]) / 1e6})
    if j.get("stop_reason") == "refusal":
        return ""
    return "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")


# ---------- steps ----------

def fetch(a):
    """inputs.json: one row per image, with the file shown on the site and a view small enough to send unresized."""
    items, seen = [], set()
    manifest = VIS / "pg-figures/manifest.json"
    for f in read_json(manifest)["items"] if manifest.exists() else []:
        if f.get("status") != "cropped":
            continue
        p = ROOT / f["file"]
        if not p.exists():
            print("missing", f["file"], "- run pg_crop.py --pdf <Physical Geology PDF> first")
            continue
        w, h = L.image_size(p)
        items.append({"key": "PG-" + f["figure"], "origin": "textbook", "file": f["file"], "view": f["file"],
                      "width": w, "height": h, "title": "Physical Geology figure " + f["figure"], "context": f["caption"],
                      "hints": [c["id"] for c in f.get("concepts", [])], "license": f["license"], "author": "Steven Earle",
                      "source_url": PG_URL, "attribution": f["attribution"], "sha1": sha1(p)})
    dest_dir, view_dir = a.out / "originals", a.out / "view"  # accept copies the accepted originals to diagrams/commons
    dest_dir.mkdir(parents=True, exist_ok=True)
    view_dir.mkdir(parents=True, exist_ok=True)
    for it in [] if a.skip_commons else read_json(VIS / "audit/commons-candidates.json")["items"]:
        best = sorted((c for c in it["candidates"] if c["license"] in OPEN), key=lambda c: -c.get("score", 0))
        for c in best[: a.per_concept]:
            if c["file"] in seen:
                continue
            seen.add(c["file"])
            name = re.sub(r"[^\w.\-]", "_", c["file"].split(":", 1)[1].replace(" ", "_"))
            try:
                info = commons_info(c["file"], fit_width(c["width"], c["height"]))
                dest = dest_dir / name
                if not dest.exists() or sha1(dest) != info["sha1"]:
                    dest.write_bytes(get(info["url"], True))
            except urllib.error.HTTPError as e:
                print("Wikimedia refused (%s); the rest of Commons is left for the next 'fetch'" % e.code)
                break
            if sha1(dest) != info["sha1"]:
                print("skip", c["file"], "- downloaded bytes differ from Commons sha1")
                continue
            w, h = (info["width"], info["height"])
            view = dest
            if not (L.raster(dest) and fits(w, h)):  # an SVG or a large original: send Commons' own smaller rendering
                old = list(view_dir.glob(name + ".view.*"))
                if old:
                    view = old[0]
                else:
                    b = get(info["thumburl"], True)
                    view = view_dir / (name + ".view" + ext_of(b))
                    view.write_bytes(b)
            items.append({"key": "C-" + Path(name).stem, "origin": "commons", "file": rel(dest), "view": rel(view),
                          "width": w, "height": h, "title": Path(name).stem.replace("_", " "),
                          "context": c.get("description", ""), "hints": [it["id"]], "license": c["license_name"],
                          "author": c["author"], "source_url": c["source_url"], "attribution": c["attribution"],
                          "sha1": info["sha1"]})
            print("commons", name)
    (a.out / "inputs.json").write_text(json.dumps({"schema": "tgeo-annotate-inputs-0.1", "items": items}, indent=1,
                                                   ensure_ascii=False), "utf-8")
    print(len(items), "images:", sum(i["origin"] == "textbook" for i in items), "Physical Geology,",
          sum(i["origin"] == "commons" for i in items), "Commons")


def view_size(it):
    """Size of the image the model sees. Pixel answers are divided by it, so they become 0..1 of any copy."""
    return L.image_size(ROOT / it["view"])


def parse_boxes(text, w, h):
    out = []
    for line in (text or "").splitlines():
        m = re.match(r"\s*(.+?)\s*\|\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*$", line)
        if not m:
            continue
        x0, y0, x1, y1 = (int(v) for v in m.groups()[1:])
        x0, x1 = sorted((min(max(x0, 0), w), min(max(x1, 0), w)))
        y0, y1 = sorted((min(max(y0, 0), h), min(max(y1, 0), h)))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        out.append({"text": m.group(1).strip(), "box": [round(x0 / w, 4), round(y0 / h, 4), round(x1 / w, 4), round(y1 / h, 4)]})
    return out


def read_labels(a):
    items = read_json(a.out / "inputs.json")["items"]
    done = {r["key"] for r in jsonl(a.out / "labels.jsonl")}
    todo = [i for i in items if i["key"] not in done][: a.limit or None]
    for n, it in enumerate(todo, 1):
        w, h = view_size(it)
        b = (ROOT / it["view"]).read_bytes()
        content = [{"type": "image", "source": {"type": "base64", "media_type": media_type(b), "data": base64.b64encode(b).decode()}},
                   {"type": "text", "text": "Image size: %d x %d pixels.\nCaption: %s" % (w, h, (it["context"] or it["title"])[:600])}]
        est = math.ceil(w / 28) * math.ceil(h / 28) + (len(READ_SYSTEM) + 700) // 3
        print("[%d/%d] read %s" % (n, len(todo), it["key"]))
        text = ask(a.out, READ_SYSTEM, content, est, a.dry_run)
        if text is None:
            continue
        append(a.out / "labels.jsonl", {"key": it["key"], "view_size": [w, h], "labels": parse_boxes(text, w, h)})
    print("spent $%.3f" % spent(a.out))


def norm(s):
    s = re.sub(r"[^\w\s]", " ", s.lower().replace("’", "'")).split()
    return " ".join(w[:-3] + "y" if w.endswith("ies") and len(w) > 4 else w[:-1] if w.endswith("s") and len(w) > 3 and not w.endswith("ss") else w
                    for w in s if w not in ("the", "a", "an"))


def legend(context):
    """Keys explained in a caption: 'A: inflow of magma; B: central vent' -> {'A': 'inflow of magma', ...}."""
    found = {}
    for m in re.finditer(r"(?:^|[\s;,(])([A-Z]|\d{1,2})\s*[:=]\s*(.+?)(?=;|,\s*(?:[A-Z]|\d{1,2})\s*[:=]|\.(?:\s|$)|$)", context or ""):
        found.setdefault(m.group(1), m.group(2).strip())
    return found


class Core:
    def __init__(self):
        self.concepts = {c["id"]: c for c in read_json(DATA / "concepts.json")}
        self.names, self.words = collections.defaultdict(set), collections.defaultdict(set)
        for cid, c in self.concepts.items():
            for name in [c["label"]["en"]] + [x for x in c.get("aliases", []) if isinstance(x, str) and x.isascii()]:
                k = norm(name)
                self.names[k].add(cid)
                for w in k.split():
                    if w not in STOP:
                        self.words[w].add(cid)
        self._findings = None

    def name(self, cid):
        return self.concepts[cid]["label"]["en"]

    def exact(self, text):
        ids = self.names.get(norm(text), set())
        return next(iter(ids)) if len(ids) == 1 else None

    def candidates(self, text, hints, k=8):
        key = norm(text)
        pool = set(hints) | set().union(*(self.words.get(w, set()) for w in key.split() if w not in STOP))
        def score(cid):
            n = norm(self.name(cid))
            return difflib.SequenceMatcher(None, key, n).ratio() + 0.3 * (cid in hints) + 0.2 * (n in key)
        return sorted((c for c in pool if c in self.concepts), key=score, reverse=True)[:k]

    def caption(self, cid):
        c = self.concepts[cid]
        text = (c.get("description") or {}).get("en") or c.get("summary") or ""
        if not text and c.get("description_findings"):
            if self._findings is None:
                self._findings = {f["id"]: f.get("statement", "") for f in read_json(DATA / "scientific_findings.json")}
            text = self._findings.get(c["description_findings"][0], "")
        return re.split(r"(?<=\.)\s", text, 1)[0][:240] or self.name(cid)


def slug(s, taken):
    base = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "label"
    k, n = base, 2
    while k in taken:
        k, n = f"{base}-{n}", n + 1
    taken.add(k)
    return k


def match(a):
    core = Core()
    inputs = {i["key"]: i for i in read_json(a.out / "inputs.json")["items"]}
    prev = {r["key"] for r in jsonl(a.out / "matches.jsonl") if not r.get("dry")}
    rows = [r for r in jsonl(a.out / "labels.jsonl") if r["key"] not in prev][: a.limit or None]
    for r in rows:
        it, keys = inputs[r["key"]], legend(inputs[r["key"]]["context"])
        parts, left = [], []
        for lab in r["labels"]:
            meaning = keys.get(lab["text"].strip(), lab["text"])
            cid = core.exact(meaning) or core.exact(lab["text"])
            parts.append({"text": lab["text"], "meaning": meaning, "box": lab["box"], "concept": cid,
                          "method": "label_match" if cid else None})
            if not cid:
                left.append(len(parts) - 1)
        asks = [(i, core.candidates(parts[i]["meaning"], it["hints"])) for i in left]
        asks = [(i, c) for i, c in asks if c]
        if asks:
            lines = ["Diagram: %s. %s" % (it["title"], (it["context"] or "")[:500]), ""]
            for n, (i, cands) in enumerate(asks, 1):
                lines.append("%d. %s" % (n, parts[i]["meaning"]))
                lines += ["   %s %s (%s)" % (c, core.name(c), core.concepts[c]["type"]) for c in cands]
            text = ask(a.out, MATCH_SYSTEM, "\n".join(lines), len("\n".join(lines)) // 3 + 300, a.dry_run, 2000)
            for line in (text or "").splitlines():
                m = re.match(r"\s*(\d+)\s*\|\s*(G\d{6}|NONE)", line)
                if m and 1 <= int(m.group(1)) <= len(asks):
                    i, cands = asks[int(m.group(1)) - 1]
                    if m.group(2) in cands:
                        parts[i].update(concept=m.group(2), method="model")
        # a dry run keeps its free matches for the review page; a real run redoes that image later
        append(a.out / "matches.jsonl", {"key": r["key"], "parts": parts, **({"dry": True} if a.dry_run and asks else {})})
    print(len(rows), "images matched; spent $%.3f" % spent(a.out))


def proposals(out, core=None):
    core = core or Core()
    inputs = {i["key"]: i for i in read_json(out / "inputs.json")["items"]}
    items = []
    latest = {r["key"]: r for r in jsonl(out / "matches.jsonl")}
    for r in latest.values():
        it, taken, parts = inputs[r["key"]], set(), []
        for p in r["parts"]:
            x0, y0, x1, y1 = p["box"]
            pad = 0.006
            x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(1, x1 + pad), min(1, y1 + pad)
            cid = p["concept"]
            parts.append({"part": slug(p["meaning"], taken), "label_en": p["meaning"][:80], "label_text": p["text"],
                          "concept": cid, "concept_name": core.name(cid) if cid else None,
                          "region": {"norm_polygon": [[round(x0, 4), round(y0, 4)], [round(x1, 4), round(y0, 4)],
                                                      [round(x1, 4), round(y1, 4)], [round(x0, 4), round(y1, 4)]]},
                          "caption_en": core.caption(cid) if cid else p["meaning"][:240],
                          "status": "proposed" if cid else "gap", "method": p["method"] or "model"})
        triage(core, it, parts)
        items.append(dict(it, parts=parts))
    return items


def triage(core, it, parts):
    """Free rules that pre-fill the review page: obvious junk starts rejected, doubtful matches sort first, and every
    linked part gets a role (subject if the Atlas connects it to the diagram's other labels, else mention)."""
    import subjects as S
    linked = [p for p in parts if p["concept"]]
    for p in linked:
        m, name = norm(p["label_en"]), norm(core.name(p["concept"]))
        words = [w for w in m.split() if sum(c.isalpha() for c in w) >= 3]
        p["doubt"] = ""
        if not words:
            p["auto"], p["doubt"] = "single letter, number or symbol", "junk"
        elif m != name and p["method"] != "label_match":
            near = difflib.SequenceMatcher(None, m, name).ratio() >= 0.75 or set(m.split()) <= set(name.split()) or set(name.split()) <= set(m.split())
            if not near:
                p["doubt"] = "model pick"
        if p["method"] == "label_match" and m != name and not p.get("auto"):
            nw, mw = set(name.split()) - STOP, set(m.split()) - STOP
            if nw < mw:  # the concept name is only a part of the label ("Zone" for "Zone of aeration")
                p["auto"], p["doubt"] = "concept matches only part of the label", "partial"
    live = {p["concept"] for p in linked if not p.get("auto")}
    main = collections.Counter(list(it.get("hints") or []) + [p["concept"] for p in linked if not p.get("auto")]).most_common(1)
    keep = S.subject_cluster(S.Graph(), main[0][0], live)[0] if live and main else set()
    for p in linked:
        if p.get("auto"):
            p["role"] = "mention"
        elif p["concept"] in keep:
            p["role"] = "subject"
        else:
            p["role"], p["doubt"] = "mention", p["doubt"] or "unconnected"
    for p in parts:
        p.setdefault("doubt", ""); p.setdefault("auto", ""); p.setdefault("role", "")


REVIEW = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Review diagram labels</title>
<style>
body{font:14px/1.4 system-ui,sans-serif;margin:0;background:#f6f6f3;color:#1d1d1f}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:.6rem 1rem;display:flex;gap:1rem;align-items:center;z-index:2}
header b{font-weight:600}button{font:inherit;padding:.35rem .8rem;border-radius:8px;border:1px solid #bbb;background:#fff;cursor:pointer}
main{padding:1rem;display:grid;gap:1.2rem}.card{background:#fff;border:1px solid #e2e2dc;border-radius:12px;padding:1rem;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:1rem}
.card[hidden]{display:none}.card.skip{opacity:.45}.fig{position:relative;align-self:start}.fig img{width:100%;display:block}.fig svg{position:absolute;inset:0;width:100%;height:100%}
rect{fill:rgba(40,120,220,.12);stroke:#2878dc;stroke-width:.003;cursor:pointer}rect.gap{stroke:#d08000;fill:rgba(208,128,0,.12)}rect.off{stroke:#999;fill:none;stroke-dasharray:.01}rect.hl{stroke-width:.008}
table{border-collapse:collapse;width:100%}td{padding:.2rem .3rem;border-top:1px solid #eee;vertical-align:top}tr.hl{background:#eef5ff}tr.unl{background:#fff8ec}
input.cid{width:6.5rem;font:12px ui-monospace,monospace}.nm{color:#555;font-size:12px}.src{color:#666;font-size:12px}h2{font-size:15px;margin:0 0 .2rem}
@media(max-width:760px){.card{grid-template-columns:1fr}header{position:static;flex-wrap:wrap;gap:.4rem}main{padding:.5rem}td{padding:.35rem .3rem}}
</style></head><body>
<header><b>Diagram labels to review</b><span id="count"></span><span class="src">Linked labels are accepted unless you tick <b>reject</b>. You can also type another concept ID. Unlinked labels (no concept) are hidden; the toggle shows them, where a tick keeps one as a plain label.</span>
<label><input type="checkbox" id="unl"> show unlinked</label>
<button id="save">Download decisions.json</button></header><main id="list"></main>
<script>
const DATA = /*DATA*/null, NAMES = /*NAMES*/null, KEY = 'tgeo.annotate.decisions.v2';
const doubts = it => it.parts.filter(p => p.concept && p.doubt).length;
DATA.sort((a, b) => doubts(b) - doubts(a));
let showUnl = false; const repaints = [];
const dec = JSON.parse(localStorage.getItem(KEY) || '{}');
const list = document.getElementById('list'), NS = 'http://www.w3.org/2000/svg';
function state(it, p) { const d = (dec[it.key] = dec[it.key] || {skip: false, parts: {}}); return (d.parts[p.part] = d.parts[p.part] || {ok: !!p.concept && !p.auto, concept: p.concept, role: p.role || 'mention'}); }
let remote = null, tmr = 0; const note = document.createElement('span'); note.className = 'src';
function persist() { try { localStorage.setItem(KEY, JSON.stringify(dec)); } catch (e) {} count(); clearTimeout(tmr); tmr = setTimeout(remoteSave, 1500); }
async function remoteSave() { if (!remote) return; try { await remote.doc('review/decisions').set({json: JSON.stringify({schema: 'tgeo-annotate-decisions-0.1', items: dec}), at: new Date().toISOString()}); note.textContent = 'saved for Claude'; } catch (e) { note.textContent = 'not saved for Claude'; } }
(async () => { try { remote = await window.claude?.use?.('db'); } catch (e) {} if (remote) { document.querySelector('header').append(note); remoteSave(); } })();
function count() { let n = 0, t = 0; for (const it of DATA) for (const p of it.parts) { t++; if (!dec[it.key]?.skip && state(it, p).ok) n++; } document.getElementById('count').textContent = n + ' of ' + t + ' labels accepted (ticked = rejected)'; }
for (const it of DATA) {
  const card = document.createElement('section'); card.className = 'card';
  const fig = document.createElement('div'); fig.className = 'fig';
  const img = document.createElement('img'); img.src = it.src; img.alt = it.title; fig.append(img);
  const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 1 1'); svg.setAttribute('preserveAspectRatio', 'none'); fig.append(svg);
  const side = document.createElement('div');
  const h = document.createElement('h2'); h.textContent = it.key + ' · ' + it.title + (doubts(it) ? ' · ' + doubts(it) + ' to check' : ' · looks fine'); side.append(h);
  const src = document.createElement('div'); src.className = 'src'; src.textContent = it.attribution; side.append(src);
  const skip = document.createElement('label'); const sk = document.createElement('input'); sk.type = 'checkbox';
  sk.checked = !!dec[it.key]?.skip; skip.append(sk, ' skip this image'); side.append(skip);
  const tb = document.createElement('table'); side.append(tb);
  const sync = () => card.classList.toggle('skip', sk.checked);
  sk.addEventListener('change', () => { (dec[it.key] = dec[it.key] || {skip: false, parts: {}}).skip = sk.checked; sync(); persist(); }); sync();
  const order = [...it.parts].sort((a, b) => (!!b.concept && !!b.doubt) - (!!a.concept && !!a.doubt));
  for (const p of order) {
    const s = state(it, p), [[x0, y0], , [x1, y1]] = p.region.norm_polygon;
    const r = document.createElementNS(NS, 'rect');
    r.setAttribute('x', x0); r.setAttribute('y', y0); r.setAttribute('width', x1 - x0); r.setAttribute('height', y1 - y0);
    svg.append(r);
    const tr = document.createElement('tr'), ok = document.createElement('input'), cid = document.createElement('input'), nm = document.createElement('div');
    ok.type = 'checkbox'; const linked = () => !!s.concept; const sh = () => { ok.checked = linked() ? !s.ok : s.ok; ok.title = linked() ? 'tick = reject' : 'tick = keep as plain label'; tr.className = linked() ? '' : 'unl'; role.style.display = linked() ? '' : 'none'; r.style.display = tr.style.display = (linked() || showUnl) ? '' : 'none'; }; cid.className = 'cid'; cid.value = s.concept || ''; cid.placeholder = 'no concept'; nm.className = 'nm';
    const td1 = document.createElement('td'), td2 = document.createElement('td'), td3 = document.createElement('td');
    td1.append(ok); if (p.concept && p.doubt) tr.style.background = '#fff4e0'; td2.textContent = p.label_en + (p.label_text !== p.label_en ? ' [' + p.label_text + ']' : ''); const role = document.createElement('select'); for (const v of ['subject', 'mention']) role.add(new Option(v, v)); role.value = s.role || 'mention'; role.title = 'subject: the diagram is about this concept; mention: the label only appears in it'; role.addEventListener('change', () => { s.role = role.value; persist(); }); const why = document.createElement('div'); why.className = 'nm'; why.textContent = p.auto ? 'auto-rejected: ' + p.auto : p.doubt ? 'check: ' + p.doubt : ''; if (p.doubt) why.style.color = '#b45f00'; td3.append(cid, ' ', role, nm, why);
    tr.append(td1, td2, td3); tb.append(tr);
    const paint = () => { sh(); nm.textContent = s.concept ? (NAMES[s.concept] || 'not in Core') + ' · ' + (s.concept === p.concept ? p.method.replace('_', ' ') : 'your pick') : ''; r.setAttribute('class', !s.ok ? 'off' : s.concept ? '' : 'gap'); };
    ok.addEventListener('change', () => { s.ok = linked() ? !ok.checked : ok.checked; paint(); persist(); });
    cid.addEventListener('input', () => { const v = cid.value.trim().toUpperCase(); const was = linked(); s.concept = v || null; if (!was && linked()) s.ok = true; paint(); persist(); });
    r.addEventListener('click', () => { ok.checked = !ok.checked; ok.dispatchEvent(new Event('change')); });
    for (const [a, b] of [[tr, r], [r, tr]]) { a.addEventListener('mouseenter', () => { tr.classList.add('hl'); r.classList.add('hl'); }); a.addEventListener('mouseleave', () => { tr.classList.remove('hl'); r.classList.remove('hl'); }); }
    repaints.push(paint); paint();
  }
  card.append(fig, side); list.append(card);
  repaints.push(() => { card.hidden = !tb.querySelector('tr:not([style*="none"])'); }); repaints[repaints.length - 1]();
}
count();
document.getElementById('unl').addEventListener('change', e => { showUnl = e.target.checked; repaints.forEach(f => f()); });
document.getElementById('save').addEventListener('click', async () => {
  const text = JSON.stringify({schema: 'tgeo-annotate-decisions-0.1', items: dec}, null, 1);
  try { const dl = await window.claude?.use?.('downloads'); if (dl) { await dl.save({filename: 'decisions.json', data: text}); return; } } catch (e) { if (e && e.code === 'declined') return; }
  const blob = new Blob([text], {type: 'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'decisions.json'; a.click();
});
</script></body></html>"""


def data_uri(path):
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".svg": "image/svg+xml", ".webp": "image/webp"}[Path(path).suffix.lower()]
    return "data:%s;base64,%s" % (mime, base64.b64encode(Path(path).read_bytes()).decode())


def review(a):
    core = Core()
    items = proposals(a.out, core)
    (a.out / "proposed.json").write_text(json.dumps({"schema": "tgeo-annotate-proposed-0.1", "items": items}, indent=1,
                                                     ensure_ascii=False), "utf-8")
    done = set(read_json(a.out / "accepted.json")) if (a.out / "accepted.json").exists() else set()
    for f in a.out.glob("decisions*.json"):  # images already reviewed in an earlier round are not shown again
        done |= set(read_json(f)["items"])
    page = [dict({k: it[k] for k in ("key", "title", "attribution", "parts")},
                 src=data_uri(ROOT / it["file"]) if a.embed else Path(os.path.relpath(ROOT / it["file"], a.out)).as_posix()) for it in items if it["key"] not in done and (ROOT / it["file"]).exists()]
    names = {cid: core.name(cid) for cid in core.concepts}
    js = lambda v: json.dumps(v, ensure_ascii=False).replace("</", "<\\/")
    (a.out / ("review-embedded.html" if a.embed else "review.html")).write_text(REVIEW.replace("/*DATA*/null", js(page)).replace("/*NAMES*/null", js(names)), "utf-8")
    n = sum(len(i["parts"]) for i in items)
    linked = sum(p["concept"] is not None for i in items for p in i["parts"])
    print("review.html: %d images, %d labels, %d linked to a concept, %d without" % (len(items), n, linked, n - linked))


def accept(a):
    core = Core()
    decisions = read_json(a.decisions)["items"]
    items = {i["key"]: i for i in read_json(a.out / "proposed.json")["items"]}
    ids_path = a.out / "accepted.json"
    ids = read_json(ids_path) if ids_path.exists() else {}
    specs_path = VIS / "diagrams/specs.json"
    specs = read_json(specs_path)
    by_id = {s["id"]: s for s in specs["items"]}
    taken = {int(m.group(1)) for s in by_id if (m := re.match(r"VIS-A(\d+)$", s))}
    wrote = 0
    for key, d in decisions.items():
        it = items.get(key)
        if not it or d.get("skip"):
            continue
        parts = []
        for p in it["parts"]:
            s = d.get("parts", {}).get(p["part"])
            if not s or not s.get("ok"):
                continue
            cid = s.get("concept") or None
            if cid and cid not in core.concepts:
                print("skip", key, p["part"], "- unknown concept", cid)
                continue
            q = {k: p[k] for k in ("part", "label_en", "region", "method")}
            q.update(concept=cid, caption_en=core.caption(cid) if cid else p["caption_en"], status="accepted" if cid else "gap")
            if cid != p["concept"]:
                q["method"] = "manual"
            if cid:
                q["role"] = s.get("role") or p.get("role") or "mention"
            parts.append(q)
        if not any(p["concept"] for p in parts):
            continue
        if it["origin"] == "commons":  # the accepted original, byte for byte, beside the other third-party images
            dest = VIS / "diagrams/commons" / Path(it["file"]).name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / it["file"]).read_bytes())
            it = dict(it, file=rel(dest))
        vid = ids.get(key)
        if not vid:
            n = max(taken, default=0) + 1
            taken.add(n)
            vid = ids[key] = "VIS-A%03d" % n
        main = collections.Counter(it["hints"] + [p["concept"] for p in parts if p["concept"]]).most_common(1)[0][0]
        doc = {"schema": "tgeo-diagram-links-0.1", "diagram": vid, "file": it["file"],
               "source": {"origin": it["origin"], "license": it["license"], "author": it["author"],
                          "source_url": it["source_url"], "attribution": it["attribution"], "file_sha1": it["sha1"]},
               "main_concept": main,
               "authored_by": "annotate.py: labels and boxes read by %s, matched by name or by %s; accepted by the owner on review.html" % (HAIKU, HAIKU),
               "parts": parts}
        target = VIS / "links" / (vid + ".json")
        if target.exists():  # a re-accept keeps the duplicate decisions
            doc.update({k: v for k, v in read_json(target).items() if k in ("retired", "distinct_from", "translation")})
        target.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", "utf-8")
        text = (it["context"] or it["title"]).strip()
        by_id[vid] = {"id": vid, "kind": "diagram", "visual_type": "third_party_labelled_illustration", "title_en": it["title"],
                      "nodes": [main], "file": it["file"], "shows": text[:300], "alt_en": (it["title"] + ": " + text)[:300],
                      "origin": it["origin"], "derived_from_textbook_figure": it["origin"] == "textbook",
                      "scientific_basis": "%s; image unmodified, tappable labels are a separate overlay" % it["attribution"],
                      "review": {"scientific": "pending", "design": "pending"}, "status": "auto_labelled_owner_accepted"}
        wrote += 1
    specs["items"] = list(by_id.values())
    specs_path.write_text(json.dumps(specs, indent=1, ensure_ascii=False) + "\n", "utf-8")
    ids_path.write_text(json.dumps(ids, indent=1, sort_keys=True), "utf-8")
    print(wrote, "diagrams written to visuals/links")
    lists = L.load_lists()
    errors, gaps = L.validate(lists, L.load_core())
    for e in errors:
        print("error", e)
    if errors:
        raise SystemExit(1)
    L.build(lists, L.load_core())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["fetch", "read", "match", "review", "accept", "run"])
    ap.add_argument("decisions", nargs="?", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--skip-commons", action="store_true", help="fetch: textbook figures only (if Wikimedia is refusing)")
    ap.add_argument("--per-concept", type=int, default=2, help="Commons candidates kept per concept, best score first")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--embed", action="store_true", help="review: put the images inside review.html (one file, e.g. for an artifact)")
    ap.add_argument("--out", type=Path, default=VIS / "annotate")
    a = ap.parse_args()
    a.out = a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.step in ("read", "match", "run") and not a.dry_run and not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("set ANTHROPIC_API_KEY (or use --dry-run)")
    if a.step == "accept" and not a.decisions:
        raise SystemExit("accept needs the decisions.json downloaded from review.html")
    steps = {"fetch": [fetch], "read": [read_labels], "match": [match], "review": [review], "accept": [accept],
             "run": [fetch, read_labels, match, review]}[a.step]
    for f in steps:
        f(a)


if __name__ == "__main__":
    main()
