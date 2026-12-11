"""Re-extract thin or failed pages in two halves (local model only) into a separate staged run.

  python retry_split.py --run night-01     -> extraction/local-runs/night-01-retry/
A page qualifies if it failed, or is a body page with under 2 items from at least 1000 characters.
The source run is not changed.
"""
from __future__ import annotations

import argparse
import json

import extract_local as ex
from extract_local import extract, pipeline, reg, squash


def pages_to_retry(source):
    coverage = {c["page_id"]: c for c in extract.load(source / "page-coverage.json")}
    out = []
    for path in sorted((source / "transcripts").glob("*.json")):
        page = path.stem
        chars = sum(len(x["text"]) for x in extract.load(path)["lines"])
        failed = not (source / "reader" / f"{page}.txt").exists()
        row = coverage.get(page, {})
        if failed or (row.get("page_kind") == "body" and row.get("items", 0) < 2 and chars >= 1000):
            out.append(page)
    return out


def retry(out, source, page_id, model, context):
    core, audit, system, example = context
    value = extract.load(source / "transcripts" / f"{page_id}.json")
    pipeline.write_transcript(out / "transcripts" / f"{page_id}.json", value)
    registry = reg.load(out / "registry.json")
    claims = audit.get(page_id, [])
    batch = {"id": page_id, "pages": [page_id], "context": []}
    _, linemap, _ = pipeline.build_packet(batch, {page_id: value}, core, registry, audit, {})
    extract.write(out / "packets" / f"{page_id}.map.json", {"packet_version": "local-1", "lines": linemap})
    merged = {"page_kind": "body", "printed_page": "", "items": [], "concepts": [], "relations": []}
    middle = (len(value["lines"]) + 1) // 2
    for part in (value["lines"][:middle], value["lines"][middle:]):
        known = pipeline.retrieve("\n".join(x["text"] for x in part), core, registry, 20)
        raw, _ = ex.chat(model, [{"role": "system", "content": system}, *example,
                                 {"role": "user", "content": ex.user_prompt(page_id, {"lines": part}, known, claims)}],
                         ex.schema(core, claims))
        answer, offset = json.loads(raw), len(merged["items"])
        for relation in answer["relations"]:
            relation["evidence"] = [n + offset for n in relation["evidence"]]
        for key in ("items", "concepts", "relations"):
            merged[key] += answer[key]
        merged["printed_page"] = merged["printed_page"] or answer["printed_page"]
    records, _ = ex.to_records(page_id, merged, value, linemap, core, registry, claims)
    extract.write(out / "reader" / f"{page_id}.txt", records)
    selection = extract.load(out / "selection.json")
    if page_id not in [p["page_id"] for p in selection["pages"]]:
        selection["pages"].append({"page_id": page_id, "mode": "new", "stratum": "local", "complexity": "unknown",
                                   "image_reasons": []})
        selection["batches"].append(batch)
        extract.write(out / "selection.json", selection)
    return sum(line.startswith("I|") for line in records.splitlines())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", default="qwen3.5:9b")
    a = ap.parse_args()
    source = ex.RUNS / a.run
    out = ex.init_run(a.run + "-retry", source / "registry.json")
    ex.ensure_ollama()
    context = ex.context_for()
    for page_id in pages_to_retry(source):
        if (out / "STOP").exists():
            break
        if (out / "reader" / f"{page_id}.txt").exists():
            continue
        try:
            print(page_id, retry(out, source, page_id, a.model, context), flush=True)
        except Exception as error:  # one bad page must not stop the rest
            print(page_id, "FAILED", repr(error)[:200], flush=True)
    print(ex.rebuild(out))
