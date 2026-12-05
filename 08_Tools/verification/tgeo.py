#!/usr/bin/env python3
"""TGeo Atlas verification tools. Python 3.9+, standard library only.

From the workspace root on Windows:
    & 02_OCR/work/python/python.exe -B -X utf8 08_Tools/verification/tgeo.py <command> [options]
Exit code 0 means no errors (and no warnings with --strict); 1 means findings; 2 means bad usage.
See 08_Tools/verification/README.md.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tgeo_tools import artifacts, core_checks, handoff, ingest_idempotence, routing, workspace  # noqa: E402
from tgeo_tools.loader import DEFAULT_WORKSPACE, core_source, discover_core  # noqa: E402
from tgeo_tools.report import Report  # noqa: E402


def load_core(args):
    if args.core:
        src = core_source(args.core)
    else:
        found = discover_core(args.workspace)
        if not found:
            raise SystemExit("No Core dataset found. Pass --core <folder|manifest.json|zip>.")
        src = found[0]
    manifest, data = src.load()
    return src, manifest, data


def emit(report, args, title):
    if args.json:
        print(report.to_json())
    else:
        print(f"== {title}")
        print(report.to_text(show_info=args.verbose))
    return report.exit_code(args.strict)


def cmd_check(args):
    src, manifest, data = load_core(args)
    only = set(args.only.split(",")) if args.only else None
    report = core_checks.run_core_checks(manifest, data, only, base=src.path if src.inner is None else None)
    report.stats["core_source"] = str(src)
    return emit(report, args, f"Core checks: {src}")


def cmd_coverage(args):
    src, _, data = load_core(args)
    rows, summary = core_checks.coverage_table(data)
    if args.json:
        print(json.dumps({"core_source": str(src), "summary": summary, "sources": rows}, indent=2, ensure_ascii=False))
        return 0
    cols = ["source_id", "pdf_page_count", "declared_pages", "cited_pages"]
    print("\t".join(cols))
    for row in rows:
        print("\t".join(str(row[c]) for c in cols))
    total = summary["total_pdf_pages"] or 1
    print(f"TOTAL\t{summary['total_pdf_pages']}\t{summary['declared_pages']}\t{summary['cited_pages']}")
    print(f"Declared Core coverage {summary['declared_pages'] / total:.1%} of {summary['total_pdf_pages']} PDF pages. "
          "OCR page coverage is reported by atlas_ingest.py (page_coverage).")
    return 0


def cmd_ingest_idempotence(args):
    extra = args.ingest_args[1:] if args.ingest_args[:1] == ["--"] else args.ingest_args
    report = ingest_idempotence.check(args.workspace, extra, args.script, args.from_state, not args.no_snapshot)
    return emit(report, args, "atlas_ingest.py idempotence")


def _handoff_base(args):
    return Path(args.base) if args.base else Path(args.workspace)


def cmd_handoff_generate(args):
    _, _, core = load_core(args)
    base = _handoff_base(args)
    files = {role: (base / p if not Path(p).is_absolute() else Path(p)) for role, p in
             {"claims": args.claims, "verifications": args.verifications, "verdicts": args.verdicts,
              "parent-claims": args.parent_claims, "checkpoint": args.checkpoint, "queue": args.queue}.items() if p}
    try:
        manifest = handoff.generate(args.batch_id, args.stage, base, files, core, args.producer, args.created)
    except (ValueError, OSError, KeyError) as exc:
        print(f"Cannot generate manifest: {exc}", file=sys.stderr)
        return 1
    text = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:  # a manifest that fails its own preflight is never written
        probe = Path(tmp) / "manifest.json"
        probe.write_text(text, encoding="utf-8", newline="\n")
        check = handoff.preflight(probe, base, core)
    if not check.ok():
        print(check.to_text(), file=sys.stderr)
        print("Not writing a manifest for inconsistent inputs.", file=sys.stderr)
        return 1
    if args.out:
        out = Path(args.out)
        if out.exists() and out.read_text(encoding="utf-8") != text and not args.force:
            print(f"{out} exists with different content; choose a new name or pass --force", file=sys.stderr)
            return 1
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {out} ({manifest['counts']['claims']} claims, {manifest['counts']['mapped']} mapped, "
              f"{manifest['counts']['unresolved']} unresolved)")
    else:
        sys.stdout.write(text)
    return 0


def cmd_handoff_preflight(args):
    _, _, core = load_core(args)
    report = handoff.preflight(args.manifest, _handoff_base(args), core, args.ledger)
    return emit(report, args, f"Handoff preflight: {args.manifest}")


def cmd_handoff_ingest_dry_run(args):
    _, _, core = load_core(args)
    script = args.script or Path(args.workspace) / "08_Tools" / "atlas_ingest.py"
    report = handoff.ingest_dry_run(args.manifest, _handoff_base(args), core, script)
    return emit(report, args, f"Handoff preflight and ingest dry run: {args.manifest}")


def cmd_handoff_record(args):
    _, _, core = load_core(args)
    report = handoff.preflight(args.manifest, _handoff_base(args), core, args.ledger)
    if not report.ok():
        return emit(report, args, "Not recording: preflight failed")
    handoff.record_applied(args.ledger, handoff.read_json(args.manifest))
    print(f"Recorded batch in {args.ledger}")
    return 0


def cmd_rebuild(args):
    report = Report()
    builds = artifacts.find_builds(args.workspace)
    for path, prefix in builds:
        report.merge(artifacts.check_rebuild(path, prefix))
    report.stats["builds_checked"] = len(builds)
    report.merge(artifacts.check_integrations(args.workspace))
    return emit(report, args, "Rebuild reproducibility")


def cmd_copies(args):
    return emit(artifacts.check_copies(args.workspace), args, "Copies that should match")


def cmd_hashes(args):
    return emit(artifacts.check_hashes(args.workspace), args, "Recorded SHA-256 hashes")


def _core_or_none(args):
    try:
        return load_core(args)[2]
    except (SystemExit, FileNotFoundError):
        return None


def cmd_simulations(args):
    return emit(artifacts.check_simulation_assets(args.workspace, _core_or_none(args)), args, "Simulation asset manifests")


def cmd_viewer(args):
    return emit(artifacts.check_viewer_data(args.workspace, _core_or_none(args)), args, "Viewer data against Core")


def cmd_all(args):
    report, _ = workspace.full_report(args.workspace, args.core)
    accepted = workspace.read_baseline()
    new = [k for k in workspace.warning_keys(report, args.workspace) if k not in accepted]
    report.stats["new_warnings_vs_baseline"] = new
    code = emit(report, args, f"All checks: workspace {Path(args.workspace).resolve()}")
    return code or (1 if args.gate and new else 0)


def cmd_baseline(args):
    report, _ = workspace.full_report(args.workspace, args.core)
    if not report.ok():
        print(report.to_text())
        print("Not writing a baseline while errors remain.")
        return 1
    keys = workspace.write_baseline(report, args.workspace)
    print(f"Accepted {len(keys)} warning(s) in {workspace.BASELINE}")
    return 0


def cmd_route(args):
    event = json.loads(Path(args.event).read_text(encoding="utf-8"))
    history = json.loads(Path(args.history).read_text(encoding="utf-8")) if args.history else [event]
    print(json.dumps(routing.decide(event, history, args.role), indent=2, ensure_ascii=False))
    return 0


def cmd_compose_message(args):
    roles = routing.load_roles()["roles"]
    for role in (args.sender, args.destination):
        if roles.get(role, {}).get("status") != "active":
            print(f"Unknown or inactive role: {role}", file=sys.stderr)
            return 2
    if args.message_type not in roles[args.destination]["accepts"]:
        print("Message type is not accepted by the destination", file=sys.stderr)
        return 2
    try:
        body = routing.compose(args.message_id, args.message_type, args.sender, args.destination,
                               parent=args.parent, ref=args.ref, sha256=args.sha256, note=args.note)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    sys.stdout.buffer.write(body.encode("utf-8"))
    return 0


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE,
                        help="TGeo Atlas root (default: the folder holding MANIFEST.json above this tool)")
    common.add_argument("--core", help="Core data: folder, manifest.json or .zip (default: MANIFEST.json entries.core)")
    common.add_argument("--json", action="store_true", help="machine-readable output")
    common.add_argument("--strict", action="store_true", help="warnings also fail")
    common.add_argument("-v", "--verbose", action="store_true", help="also print info findings")

    p = argparse.ArgumentParser(prog="tgeo.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("check", parents=[common], help="schema, duplicates, references, traceability, coverage on Core")
    s.add_argument("--only", help="comma list of: " + ",".join(core_checks.ALL_CHECKS))
    s.set_defaults(fn=cmd_check)
    sub.add_parser("coverage", parents=[common], help="declared and cited pages per source").set_defaults(fn=cmd_coverage)
    s = sub.add_parser("ingest-idempotence", parents=[common],
                       help="run atlas_ingest.py twice on throwaway state and compare everything")
    s.add_argument("--script", help="ingestion script (default: 08_Tools/atlas_ingest.py)")
    s.add_argument("--from-state", help="start from a copy of this SQLite state (the original is not modified)")
    s.add_argument("--no-snapshot", action="store_true", help="do not ask atlas_ingest.py for a snapshot")
    s.add_argument("ingest_args", nargs=argparse.REMAINDER, help="after --, the atlas_ingest.py inputs (--batch, --claims, ...)")
    s.set_defaults(fn=cmd_ingest_idempotence)
    h = sub.add_parser("handoff", help="audit handoff manifests and fail-closed preflight (issue #5)")
    hsub = h.add_subparsers(dest="handoff_command", required=True)
    hb = argparse.ArgumentParser(add_help=False)
    hb.add_argument("--base", help="folder the manifest's relative paths start from (default: the workspace)")
    s = hsub.add_parser("generate", parents=[common, hb], help="write a manifest for the files of one batch")
    s.add_argument("--batch-id", required=True)
    s.add_argument("--stage", required=True, choices=handoff.STAGES)
    s.add_argument("--claims", required=True)
    s.add_argument("--verifications")
    s.add_argument("--verdicts")
    s.add_argument("--parent-claims", help="baseline claims file this batch derives from")
    s.add_argument("--checkpoint")
    s.add_argument("--queue")
    s.add_argument("--producer", default="Claude (verification)")
    s.add_argument("--created", help="UTC timestamp (default: now)")
    s.add_argument("--out", help="manifest file to write (default: print)")
    s.add_argument("--force", action="store_true", help="overwrite an existing, different manifest")
    s.set_defaults(fn=cmd_handoff_generate)
    s = hsub.add_parser("preflight", parents=[common, hb], help="validate a manifest against the files; reads only")
    s.add_argument("manifest")
    s.add_argument("--ledger", help="JSON ledger of applied batches, to detect replays")
    s.set_defaults(fn=cmd_handoff_preflight)
    s = hsub.add_parser("ingest-dry-run", parents=[common, hb], help="preflight, then run atlas_ingest.py --dry-run with the manifest's files")
    s.add_argument("manifest")
    s.add_argument("--script")
    s.set_defaults(fn=cmd_handoff_ingest_dry_run)
    s = hsub.add_parser("record", parents=[common, hb], help="after a real import: preflight again and add the batch to the ledger")
    s.add_argument("manifest")
    s.add_argument("--ledger", required=True)
    s.set_defaults(fn=cmd_handoff_record)
    for name, fn, text in [("rebuild", cmd_rebuild, "re-run every build.py and GeoLab integrate.cjs in a temp copy and compare outputs"),
                           ("copies", cmd_copies, "compare folders and files listed in tgeo_tools/copies.json"),
                           ("hashes", cmd_hashes, "verify SHA-256 values recorded in manifests"),
                           ("simulations", cmd_simulations, "validate simulation-assets.json files and their Core links"),
                           ("viewer", cmd_viewer, "compare legacy viewer data arrays with Core aliases")]:
        sub.add_parser(name, parents=[common], help=text).set_defaults(fn=fn)
    s = sub.add_parser("all", parents=[common], help="every check except ingest-idempotence")
    s.add_argument("--gate", action="store_true", help="also fail on warnings not in tests/workspace-baseline.json")
    s.set_defaults(fn=cmd_all)
    sub.add_parser("baseline", parents=[common], help="accept the current warnings (refused while errors remain)").set_defaults(fn=cmd_baseline)
    s = sub.add_parser("route", help="decide what a role does with one GitHub comment (no network, no writes)")
    s.add_argument("--role", required=True, help="the receiving worker's role in tgeo_tools/roles.json")
    s.add_argument("--event", required=True, help="the triggering comment, as GitHub REST JSON")
    s.add_argument("--history", help="JSON list of all comments on the same issue or PR")
    s.set_defaults(fn=cmd_route)
    s = sub.add_parser("compose-message", help="emit the exact body for a GitHub connector")
    s.add_argument("message_id")
    s.add_argument("message_type", choices=sorted(routing.TYPES))
    s.add_argument("sender")
    s.add_argument("destination")
    s.add_argument("--parent")
    s.add_argument("--ref")
    s.add_argument("--sha256")
    s.add_argument("--note")
    s.set_defaults(fn=cmd_compose_message)
    args = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # Thai labels on Windows consoles
        except (AttributeError, ValueError):
            pass
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
