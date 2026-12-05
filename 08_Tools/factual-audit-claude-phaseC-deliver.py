"""Phase C delivery for one batch: queues -> verifications -> verdicts -> tests -> snapshot -> gates -> activation.

Usage: factual-audit-claude-phaseC-deliver.py BATCH REPORT_DIR [--extra-claims FILE ...] [--no-activate]
Inputs:  08_Tools/factual-audit-claude-BATCH.scan-checked.json (+ optional extra scan-checked files, e.g. phase A)
Writes NEW files: factual-audit-claude-BATCH.ingest-claims.json, .verifications.json, .verdicts.json, .delivery.json
Large ingest reports go to REPORT_DIR (outside the repo); their sha256 is recorded.
Activation only if: atlas_ingest dry run has no claim rows left, run1 == run2 (idempotent, same version),
test_atlas_ingest.py OK, verification/run_tests.py OK, tgeo.py all --gate exit 0. Stops at the first failure.
"""
import argparse, hashlib, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

T = Path(__file__).resolve().parent
ROOT = T.parent
PY = str(ROOT / "02_OCR/work/python/python.exe")
SNAPS = T / "atlas-snapshots"


def run(args, out=None, check=True):
    p = subprocess.run([PY, "-B", "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if out:
        Path(out).write_text(p.stdout, encoding="utf-8")
    if check and p.returncode != 0:
        sys.exit(f"STOP: {' '.join(args[:2])} exit {p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-3000:]}")
    return p


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("batch"); ap.add_argument("report_dir")
    ap.add_argument("--extra-claims", nargs="*", default=[]); ap.add_argument("--no-activate", action="store_true")
    ap.add_argument("--parent", help="build on this snapshot version instead of CURRENT.json (for unactivated chains)")
    a = ap.parse_args()
    b, rd = a.batch, Path(a.report_dir); rd.mkdir(parents=True, exist_ok=True)
    f = lambda k: T / f"factual-audit-claude-{b}.{k}.json"
    for k in ("ingest-claims", "verifications", "verdicts", "delivery"):
        if f(k).exists():
            sys.exit(f"STOP: {f(k).name} exists")
    prev = a.parent or load(SNAPS / "CURRENT.json")["version"]
    if not (SNAPS / prev).is_dir():
        sys.exit(f"STOP: parent snapshot {prev} not found")
    claims = [*[c for x in a.extra_claims for c in load(x)], *load(f("scan-checked"))]
    ids = [c["id"] for c in claims]
    if len(ids) != len(set(ids)):
        sys.exit("STOP: duplicate claim ids")
    f("ingest-claims").write_text(json.dumps(claims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    base = ["08_Tools/atlas_ingest.py", "--core", f"08_Tools/atlas-snapshots/{prev}", "--state", "08_Tools/atlas-ingestion.sqlite",
            "--claims", str(f("ingest-claims").relative_to(ROOT))]
    log = {"batch": b, "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "previous_version": prev,
           "claims": len(claims)}
    run([*base, "--dry-run"], rd / f"{b}-queue1.json")
    run(["08_Tools/factual-audit-claude-deliver.py", "verify", str(rd / f"{b}-queue1.json"), str(f("ingest-claims")), str(f("verifications"))])
    vargs = ["--verifications", str(f("verifications").relative_to(ROOT))]
    run([*base, *vargs, "--dry-run"], rd / f"{b}-queue2.json")
    run(["08_Tools/factual-audit-claude-deliver.py", "verdicts", str(rd / f"{b}-queue2.json"), str(f("ingest-claims")), str(f("verdicts"))])
    full = [*base, *vargs, "--verdicts", str(f("verdicts").relative_to(ROOT)),
            "--audit-coverage", "08_Tools/factual-audit-cutover-2026-12-04/staged-outputs/tgeo-audit-coverage.json"]
    run([*full, "--dry-run"], rd / f"{b}-dryrun.json")
    dry = load(rd / f"{b}-dryrun.json")
    left = [r for r in dry["review_queue"] if "claim_id" in r]
    log["dryrun"] = {"graph": dry["graph"], "claim_rows_left": len(left), "sha256": sha(rd / f"{b}-dryrun.json")}
    if left:
        sys.exit(f"STOP: claim rows left in queue: {left[:5]}")
    t = run(["-m", "unittest", "discover", "-s", "08_Tools", "-p", "test_atlas_ingest.py"])
    log["test_atlas_ingest"] = (t.stderr.strip().splitlines() or ["?"])[-1]
    run([*full, "--snapshot-dir", "08_Tools/atlas-snapshots"], rd / f"{b}-run1.json")
    run([*full, "--snapshot-dir", "08_Tools/atlas-snapshots"], rd / f"{b}-run2.json")
    r1, r2 = load(rd / f"{b}-run1.json"), load(rd / f"{b}-run2.json")
    v1 = r1.get("snapshot") or r1.get("version"); v2 = r2.get("snapshot") or r2.get("version")
    log["run"] = {"run1_sha256": sha(rd / f"{b}-run1.json"), "run2_sha256": sha(rd / f"{b}-run2.json"),
                  "identical": sha(rd / f"{b}-run1.json") == sha(rd / f"{b}-run2.json"), "snapshot": v1, "graph": r1["graph"]}
    if not log["run"]["identical"] or v1 != v2:
        sys.exit("STOP: ingestion not idempotent")
    version = Path(str(v1)).name
    log["new_version"] = version
    rt = run(["08_Tools/verification/run_tests.py"], check=False)
    gate = run(["08_Tools/verification/tgeo.py", "all", "--gate"], check=False)
    log["run_tests"] = {"exit": rt.returncode, "tail": (rt.stderr.strip().splitlines() or [""])[-1]}
    log["gate"] = {"exit": gate.returncode, "tail": "\n".join(gate.stdout.strip().splitlines()[-4:])}
    ok = rt.returncode == 0 and gate.returncode == 0
    log["activated"] = False
    if ok and not a.no_activate:
        run(["08_Tools/atlas_ingest.py", "--snapshot-dir", "08_Tools/atlas-snapshots", "--select-version", version])
        log["activated"] = load(SNAPS / "CURRENT.json")["version"] == version
    log["active_at_delivery"] = load(SNAPS / "CURRENT.json")["version"]
    log["activation_command"] = (f"02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --snapshot-dir "
                                 f"08_Tools/atlas-snapshots --select-version {version}")
    log["rollback"] = (f"02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --snapshot-dir "
                       f"08_Tools/atlas-snapshots --select-version {prev}")
    f("delivery").write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=1))
    if not ok:
        sys.exit("NOT ACTIVATED: tests or gate failed (see delivery file)")


if __name__ == "__main__":
    main()
