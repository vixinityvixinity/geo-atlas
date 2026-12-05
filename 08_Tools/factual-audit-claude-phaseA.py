"""Phase A: corrected scan transcript for the disputed claim HUM-03-p0012-c01 (issue 3).

Writes NEW file 08_Tools/factual-audit-claude-phaseA.scan-checked.json: the batch-1 claim with
quote and scan_packet.record.scan_excerpt replaced by the scan-exact passage confirmed by two
independent readings (QC reader A, factual-audit-claude-qc-reread.json, and a fresh crop check).
The audit record (audit_handoff.record), claim ID and original Thai are unchanged.
"""
import copy, hashlib, json, sys
from pathlib import Path

T = Path(__file__).resolve().parent
CID = "HUM-03-p0012-c01"
SCAN_EXACT = ("กรุงโตเกียว (Tokyo) ประเทศญี่ปุ่น ยังครองอันดับเมืองขนาดใหญ่ที่สุดในโลกใน ค.ศ. 2018 "
              "อย่างไรก็ดี คาดว่า ใน ค.ศ. 2030 กรุงเดลลี (Delhi) ประเทศอินเดีย จะขึ้นมาครองตำแหน่งนี้แทน")
OUT = T / "factual-audit-claude-phaseA.scan-checked.json"


def main():
    claims = json.loads((T / "factual-audit-supported-2026-12-02.scan-checked.json").read_text("utf-8"))
    claim = copy.deepcopy(next(c for c in claims if c["id"] == CID))
    reread = json.loads((T / "factual-audit-claude-qc-reread.json").read_text("utf-8"))
    reading = next(r for r in reread["results"] if r["claim_id"] == CID)["reading"]
    if SCAN_EXACT.replace(" ", "") not in reading.replace("\n", "").replace(" ", ""):
        sys.exit("STOP: corrected excerpt is not contained in the independent re-read")
    scan = T.parent / "02_OCR/outputs/ocr" / claim["audit_handoff"]["record"]["scan_path"]
    packet = claim["audit_handoff"]["scan_packet"]
    if hashlib.sha256(scan.read_bytes()).hexdigest() != packet["scan_sha256"]:
        sys.exit("STOP: scan hash changed")
    rec = packet["record"]
    rec["previous_staged_quote"] = claim["quote"]
    rec["scan_excerpt"] = SCAN_EXACT
    rec["quote_update_required"] = True
    rec["scan_differs_from_original_thai"] = SCAN_EXACT != claim["audit_handoff"]["record"]["original_thai"]
    rec["scan_note"] = ("Phase A correction (2026-12-05): the scan prints 'ยังครอง' (not 'ยังคงครอง') and "
                        "'กรุงเดลลี' (not 'กรุงเดลี'). Confirmed by the independent QC re-read (reader A, fresh context, "
                        "scan only) and a separate crop check of scan rows 5-6 below Table 5.1. The audit's original_thai "
                        "keeps 'กรุงเดลี'; the scan spelling is retained here as printed.")
    rec["reviewer"] = "Claude (visual scan check, phase A)"
    claim["quote"] = SCAN_EXACT
    if OUT.exists():
        sys.exit(f"Refusing to overwrite {OUT}")
    OUT.write_text(json.dumps([claim], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"written": str(OUT.name), "claim_id": CID}))


if __name__ == "__main__":
    main()
