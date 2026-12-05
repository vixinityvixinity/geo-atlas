"""Rollout 2 selection: the next 30 unprocessed content pages in textbook order, six per batch.

Run once from the workspace root with the Pillow interpreter; reuses rollout.py and pipeline.py unchanged.
"""
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
import extract  # noqa: E402
import pipeline  # noqa: E402
import rollout  # noqa: E402
import transcript as ocr  # noqa: E402

SEED = "tgeo-phase2-rollout-2"
COUNT = 30


def main():
    if (OUT / "selection.json").exists():
        sys.exit("selection.json exists; delete it to replan")
    rows = extract.ledger()
    used = set()
    for earlier in sorted(OUT.parent.glob("*/selection.json")):
        used |= {p["page_id"] for p in extract.load(earlier)["pages"]}
    # ledger order is textbook order; reference lists are not content
    chosen = [r["page_id"] for r in rows if r["disposition"] == "pending_extraction" and r["page_id"] not in used
              and r["signals"]["reference_cues"] < 4][:COUNT]
    available = {r["page_id"] for r in rows}
    pages, batches = [], []
    for number in range(COUNT // rollout.GROUP):
        group = chosen[number * rollout.GROUP:(number + 1) * rollout.GROUP]
        identifier = "r2-smoke" if number == 0 else f"r2-b{number + 1}"
        near = {pipeline.neighbour(p, step) for p in group for step in (-1, 1)}
        kinds = {}
        for page_id in group:
            _, f = pipeline.scored(page_id)
            kinds[page_id] = kind = pipeline.complexity(f)
            pages.append({"page_id": page_id, "stratum": identifier, "mode": "new", "complexity": kind,
                          "image_reasons": pipeline.image_policy(page_id, kind, f, SEED), "features": f})
        batches.append({"id": identifier, "pages": group, "context": sorted((near - set(group)) & available),
                        "complexity": kinds})
    selection = {"run": OUT.name, "seed": SEED, "audit_snapshot": extract.AUDIT_SNAPSHOT, "merge_version": ocr.VERSION,
                 "packet_version": pipeline.PACKET_VERSION, "image_width": pipeline.IMAGE_WIDTH,
                 "context_lines": pipeline.CONTEXT_LINES, "retrieval_limit": pipeline.RETRIEVAL_LIMIT,
                 "reader": {"model": "sonnet", "agent": "tgeo-reader"}, "smoke_batch": "r2-smoke",
                 "pages": sorted(pages, key=lambda e: e["page_id"]),
                 "context_pages": sorted({c for b in batches for c in b["context"]} - set(chosen)),
                 "batches": batches}
    extract.write(OUT / "selection.json", selection)
    pipeline.make_transcripts(OUT, chosen + selection["context_pages"])
    for b in batches:
        print(b["id"], " ".join(f"{p[-4:]}:{k[:4]}" for p, k in b["complexity"].items()), "| context", " ".join(c[-4:] for c in b["context"]))


if __name__ == "__main__":
    main()
