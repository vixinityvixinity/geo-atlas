"""Run a bounded unattended coordination pass using explicit local approvals."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import time

import coordination as worker
from coordination_github import AppTransport, TransportError, load_installation

STOP = "STOP-WORKER"
FIELDS = {"request_id", "after", "expires", "batch", "approved_plan", "manifest_ref", "manifest_sha256"}


def expected_request(args):
    if args.batch:
        return worker.compose(args.request_id, "HANDOFF", "controller", "extraction",
                              ref=args.manifest_ref, sha256=args.manifest_sha256)
    return worker.compose(args.request_id, "PING", "controller", "extraction",
                          note="synthetic controller status")


def authorize(args):
    if not worker.REQUEST_ID.fullmatch(args.request_id) or args.after <= 0 or not 1 <= args.hours <= 24:
        raise ValueError("Expected a reserved ID, verified inbox baseline and 1–24 approval hours")
    args.approved_plan = None
    recover = getattr(args, "recover", False)
    if recover and (args.batch not in worker.controller.RECOVERY_ORIGINS
                    or args.request_id == worker.controller.RECOVERY_ORIGINS[args.batch]):
        raise ValueError("Recovery requires the original batch and a fresh request ID")
    if recover and load_installation(worker.STATE).get("terminal_usage_version") != 1:
        raise ValueError("Enable the approved terminal telemetry before arming recovery")
    if args.batch is not None:
        if (not worker.BATCH.fullmatch(args.batch) or not args.confirm_usage_credits_off
                or not re.fullmatch(r"MANIFEST\.json@[0-9a-f]{40}", args.manifest_ref or "")
                or not worker.routing.SHA.fullmatch(args.manifest_sha256 or "")):
            raise ValueError("Live approval requires a prepared batch, pinned manifest and credits confirmation")
        args.approved_plan = worker.approve_plan(args)
    elif args.manifest_ref or args.manifest_sha256 or args.confirm_usage_credits_off:
        raise ValueError("Live options require a prepared batch")
    args.expires = int(time.time()) + args.hours * 3600
    approval_dir = worker.STATE / "approvals"
    approval_dir.mkdir(parents=True, exist_ok=True)
    # Serialize creation with all worker passes. A stopped pass never rewrites an approval.
    with worker.controller.exclusive(worker.STATE), closing(worker.open_state()) as db:
        if db.execute("SELECT 1 FROM requests WHERE id=?", (args.request_id,)).fetchone():
            raise ValueError("The request ID already exists in the journal")
        if recover and any(entry.recover and entry.expires > time.time() for entry in approvals(worker.STATE)):
            raise ValueError("An unexpired recovery authorization already exists")
        file = approval_dir / (args.request_id + ".json")
        with file.open("x", encoding="utf-8") as stream:
            entry = {key: getattr(args, key) for key in sorted(FIELDS)}
            if recover:
                entry["recover"] = True
            json.dump(entry, stream)
            stream.flush()
            os.fsync(stream.fileno())


def approvals(state):
    for path in sorted((state / "approvals").glob("TGEO-*.json")):
        entry = json.loads(path.read_bytes())
        recover = entry.pop("recover", False)
        if (entry.keys() != FIELDS or type(recover) is not bool or not worker.REQUEST_ID.fullmatch(path.stem)
                or entry["request_id"] != path.stem or type(entry["after"]) is not int
                or entry["after"] <= 0 or type(entry["expires"]) is not int):
            raise ValueError("Invalid local approval file")
        if entry["batch"] is None:
            if any(entry[key] is not None for key in ("approved_plan", "manifest_ref", "manifest_sha256")):
                raise ValueError("Unexpected live setting on synthetic approval")
        elif (not worker.BATCH.fullmatch(entry["batch"])
              or not worker.routing.SHA.fullmatch(entry["approved_plan"])
              or not re.fullmatch(r"MANIFEST\.json@[0-9a-f]{40}", entry["manifest_ref"])
              or not worker.routing.SHA.fullmatch(entry["manifest_sha256"])):
            raise ValueError("Invalid local batch approval")
        if recover and (entry["batch"] not in worker.controller.RECOVERY_ORIGINS
                        or path.stem == worker.controller.RECOVERY_ORIGINS[entry["batch"]]):
            raise ValueError("Invalid recovery approval")
        yield argparse.Namespace(**entry, recover=recover)


def step(db, args, transport, comments, *, may_start):
    expected = expected_request(args)
    phase = worker.advance(db, args, comments, expected, transport.identity, may_start=may_start,
                           usage_v1=getattr(transport, "usage_v1", False))
    kind = {"awaiting_claim": "claim", "awaiting_result": "result"}.get(phase)
    if kind is None or kind == "claim" and not may_start:
        return phase
    # Authenticate while the outbox is still retryable. After reservation, an
    # ambiguous network outcome is reconciled only by reading the inbox.
    transport.authorized()
    body = worker.dispatch(db, args.request_id, kind)
    if body is not None:
        transport.publish(body)
    return phase


def serve(seconds, open_transport, *, report, sleep=time.sleep):
    state = worker.STATE
    with worker.controller.exclusive(state), closing(worker.open_state()) as db:
        end = time.monotonic() + seconds
        transport = None
        while time.monotonic() < end and not (state / STOP).exists():
            pending = []
            for args in approvals(state):
                row = db.execute("SELECT phase FROM requests WHERE id=?", (args.request_id,)).fetchone()
                if (row and row["phase"] != "reported") or (row is None and time.time() < args.expires):
                    pending.append(args)
            if not pending:
                report("idle")
                return
            try:
                if transport is None:
                    transport = open_transport()
                comments = transport.comments()
                for args in pending:
                    if (state / STOP).exists():
                        break
                    phase = step(db, args, transport, comments, may_start=time.time() < args.expires)
                    report(phase, args.request_id)
            except TransportError:
                report("network_or_post_unconfirmed")
            sleep(min(4, max(0, end - time.monotonic())))
        report("stopped" if (state / STOP).exists() else "pass_ended")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    arm = sub.add_parser("arm")
    arm.add_argument("request_id")
    arm.add_argument("--after", type=int, required=True)
    arm.add_argument("--hours", type=int, default=1)
    arm.add_argument("--batch")
    arm.add_argument("--recover", action="store_true")
    arm.add_argument("--manifest-ref")
    arm.add_argument("--manifest-sha256")
    arm.add_argument("--confirm-usage-credits-off", action="store_true")
    sub.add_parser("serve")
    args = parser.parse_args()
    if args.action == "arm":
        authorize(args)
        return

    def transport():
        key = Path(os.environ["LOCALAPPDATA"]) / "TGeoAtlas" / "extraction-app-key.dpapi"
        return AppTransport(load_installation(worker.STATE), key)

    def health(phase, request_id=None):
        worker.controller.atomic(worker.STATE / "health.json",
                                 {"phase": phase, "request_id": request_id, "time": int(time.time())})

    serve(45, transport, report=health)


if __name__ == "__main__":
    def interrupt(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, interrupt)
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130)
    except (OSError, ValueError, KeyError, TypeError, ImportError, sqlite3.Error, worker.controller.StopRun,
            subprocess.SubprocessError, TransportError):
        raise SystemExit("Coordination stopped. Check local approval, identity and worker state.") from None
