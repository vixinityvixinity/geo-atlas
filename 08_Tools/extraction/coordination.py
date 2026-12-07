"""Poll the TGeo scratch inbox for one locally authorized controller request."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
from contextlib import closing

import controller

ROOT = controller.extract.ROOT
STATE = controller.RUNS / "coordination"
REPO = "vixinityvixinity/geo-atlas-event-test"
ISSUE = f"https://api.github.com/repos/{REPO}/issues/1"
INBOX = f"https://github.com/{REPO}/pull/1#issuecomment-"
APP = ("chatgpt-codex-connector", 1144995)
REQUEST_ID = re.compile(r"TGEO-9[0-9]{2}")
BATCH = re.compile(r"batch-[0-9]{4}")
VERIFICATION = ROOT / "08_Tools" / "verification"
sys.path.insert(0, str(VERIFICATION))
from tgeo_tools import routing


def command(script, *args, timeout=None):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(script), *args], cwd=ROOT,
        capture_output=True, timeout=timeout, check=True,
    ).stdout


def compose(request_id, kind, sender, recipient, **fields):
    args = [part for key, value in fields.items() for part in ("--" + key, value)]
    return command(VERIFICATION / "tgeo.py", "compose-message", request_id, kind,
                   sender, recipient, *args, timeout=30).decode("utf-8")


def github_get(endpoint, *options):
    return json.loads(subprocess.run(
        ["gh", "api", "--hostname", "github.com", "--method", "GET",
         *options, endpoint],
        cwd=ROOT, capture_output=True, timeout=30, check=True,
    ).stdout)


def inbox():
    pages = github_get(f"repos/{REPO}/issues/1/comments?per_page=100", "--paginate", "--slurp")
    return [comment for page in pages for comment in page if in_scope(comment)]


def approve_plan(args):
    revision = args.manifest_ref.removeprefix("MANIFEST.json@")
    blob = github_get(f"repos/vixinityvixinity/geo-atlas/contents/MANIFEST.json?ref={revision}")
    if (blob.get("encoding") != "base64"
            or hashlib.sha256(base64.b64decode(blob["content"])).hexdigest() != args.manifest_sha256):
        raise ValueError("Pinned project manifest does not match the approved hash")
    out = execution_dir(args)
    pinned = (out / "plan.json").read_bytes()
    plan = json.loads(pinned)
    tokens = plan["token_limit"]
    if (len(plan["pages"]) != 6 or len(set(plan["pages"])) != 6
            or type(tokens) is not int or not 0 < tokens <= controller.TOKEN_LIMIT):
        raise ValueError("The prepared batch exceeds a controller limit")
    if getattr(args, "recover", False):
        origin = controller.RECOVERY_ORIGINS[args.batch]
        with closing(open_state()) as db:
            if not db.execute("SELECT 1 FROM requests WHERE id=? AND phase='reported'", (origin,)).fetchone():
                raise ValueError("The original request has no terminal journal record")
        controller.check_recovery(out, plan)
    return hashlib.sha256(pinned).hexdigest()


def execution_dir(args):
    out = controller.RUNS / args.batch
    return out / "recovery" if getattr(args, "recover", False) else out


def in_scope(comment):
    comment_id = comment.get("id")
    return (type(comment_id) is int and comment_id > 0 and comment.get("issue_url") == ISSUE
            and comment.get("html_url") == INBOX + str(comment_id))


def from_connector(comment):
    return from_app(comment, APP)


def from_app(comment, publisher):
    app = comment.get("performed_via_github_app") or {}
    return (app.get("slug"), app.get("id")) == publisher


def first_request(comments, args, expected):
    roles = routing.load_roles()
    for item in sorted(comments, key=lambda c: c["id"]):
        body = item.get("body") or ""
        msg = routing.parse(body)
        if (msg and msg["id"] == args.request_id and msg["type"] in routing.REQUESTS
                and routing.authentic(item, msg, roles)):
            if (item["id"] > args.after and from_connector(item) and body == expected
                    and item.get("created_at") and item["created_at"] == item.get("updated_at")):
                return item
            return None
        if from_connector(item) and body == f"{args.request_id} REQUEST VERIFY-WORKFLOW":
            return None
    return None


def posted(comments, body, after, publisher=APP):
    return next((item["id"] for item in comments if item["id"] > after
                 and from_app(item, publisher) and item.get("body") == body
                 and item.get("created_at") and item["created_at"] == item.get("updated_at")), None)


def controller_command(args, action, batch, *options, timeout=None):
    started = time.monotonic()
    try:
        return command(Path(controller.__file__), action, batch, *options, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as error:
        stderr = getattr(error, "stderr", None) or b""
        stdout = getattr(error, "stdout", None) or b""
        diagnostic = {
            "request_id": args.request_id, "batch": batch, "action": action,
            "error_type": type(error).__name__, "exit_code": getattr(error, "returncode", None),
            "elapsed_ms": round((time.monotonic() - started) * 1000),
            "os_error": getattr(error, "winerror", None) or getattr(error, "errno", None),
            "stdout_bytes": len(stdout), "stderr_bytes": len(stderr),
            "local_stderr": stderr[-4096:].decode("utf-8", errors="replace"),
        }
        path = STATE / "diagnostics" / f"{args.request_id}.json"
        try:
            controller.atomic(path, diagnostic)
        except OSError:
            # Diagnostics are local only. A disk error must not suppress BLOCKED.
            print("Could not save the local controller diagnostic.", file=sys.stderr)
        raise


def execute(args):
    if args.batch is None:
        report = json.loads(controller_command(args, "status", "batch-0001", timeout=30))
        if report["complete"] and len(report["pages_complete"]) == 6:
            return "PONG", "synthetic controller status passed"
        return "BLOCKED", "state=synthetic_check_failed"

    # The batch and billing confirmation come exclusively from the local invocation.
    # The controller checks packet fingerprints, limits, OAuth, STOP and quarantine.
    out = execution_dir(args)
    recovering = getattr(args, "recover", False)
    if ((out / "complete.json").exists() or (out / "started.json").exists()
            or (out / "attempts").exists() and not recovering):
        return "BLOCKED", "state=batch_not_fresh"
    if hashlib.sha256((out / "plan.json").read_bytes()).hexdigest() != args.approved_plan:
        return "BLOCKED", "state=batch_not_fresh"
    options = ("--recover", "--approved-plan", args.approved_plan) if recovering else ()
    controller_command(args, "run", args.batch, "--confirm-usage-credits-off", *options)
    report = json.loads(controller_command(args, "status", args.batch, *(("--recover",) if recovering else ()),
                                           timeout=30))
    tokens = report["tokens"]
    if (report["complete"] and report["stage"] == "pending_editorial_review"
            and len(report["pages_complete"]) == 6 and type(tokens) is int and tokens >= 0
            and not report["unknown_usage_attempts"] and not report["blocked"]):
        return "DONE", f"batch={args.batch} state=pending_editorial_review pages=6 tokens={tokens}"
    return "BLOCKED", "state=batch_not_complete"


def open_state():
    STATE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STATE / "requests.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS requests (
        id TEXT PRIMARY KEY, request_comment INTEGER NOT NULL UNIQUE, policy TEXT NOT NULL,
        phase TEXT NOT NULL, claim TEXT NOT NULL, result TEXT, claim_comment INTEGER,
        result_comment INTEGER, claim_dispatched INTEGER NOT NULL DEFAULT 0,
        result_dispatched INTEGER NOT NULL DEFAULT 0
    )""")
    return db


def terminal_usage(args, kind, note):
    try:
        out = execution_dir(args)
        if not (out / "plan.json").is_file():
            raise FileNotFoundError
        report = controller.status(out)
        attempts, unknown = report["attempts"], report["unknown_usage_attempts"]
        tokens = report["tokens"]
        limit = report["limits"]["tokens"]
    except (OSError, ValueError, KeyError, TypeError):
        # Zero observed evidence is not a confirmed zero if local accounting cannot be read.
        attempts, unknown, tokens, limit = "unknown", "unknown", 0, "unknown"
    if kind == "DONE":
        if unknown != 0 or note.rsplit(" ", 1)[-1] != f"tokens={tokens}":
            kind, note = "BLOCKED", "state=batch_not_complete"
    if kind == "BLOCKED":
        note += f" tokens={tokens}"
    return kind, f"{note} attempts={attempts} unknown_usage={unknown} token_limit={limit}"


def advance(db, args, comments, expected, publisher=APP, *, may_start=True, usage_v1=False):
    policy = json.dumps([expected, args.after, args.batch] +
                        ([args.approved_plan] if args.batch is not None else []) +
                        (["recover"] if getattr(args, "recover", False) else []) +
                        ([publisher, args.expires] if publisher != APP else []))
    db.execute("BEGIN IMMEDIATE")
    row = db.execute("SELECT * FROM requests WHERE id = ?", (args.request_id,)).fetchone()
    if row is None:
        event = first_request(comments, args, expected) if may_start else None
        if event:
            claim = compose(args.request_id, "CLAIM", "extraction", "controller",
                            parent=event["html_url"])
            db.execute("INSERT INTO requests (id,request_comment,policy,phase,claim) VALUES (?,?,?,?,?)",
                       (args.request_id, event["id"], policy, "awaiting_claim", claim))
        db.commit()
        return "awaiting_claim" if event else "awaiting_request"
    if row["policy"] != policy:
        db.rollback()
        raise ValueError("Request ID is already bound to a different local authorization")
    phase = row["phase"]
    if phase == "awaiting_claim":
        event = first_request(comments, args, expected)
        claim_id = posted(comments, row["claim"], row["request_comment"], publisher)
        if not event or event["id"] != row["request_comment"]:
            db.commit()
            return "awaiting_claim"
        if claim_id is None or not row["claim_dispatched"]:
            db.commit()
            return "awaiting_claim"
        db.execute("UPDATE requests SET phase='running', claim_comment=? WHERE id=?",
                   (claim_id, args.request_id))
        db.commit()
        if may_start:
            try:
                kind, note = execute(args)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                kind, note = "BLOCKED", "state=controller_failed"
        else:
            kind, note = "BLOCKED", "state=authorization_expired"
        phase = "running"
    elif phase == "running":
        # The watch process holds an OS lock. A persisted running row means an
        # earlier process ended with an uncertain execution outcome.
        kind, note = "BLOCKED", "state=execution_interrupted"
    elif phase == "awaiting_result":
        result_id = posted(comments, row["result"], row["claim_comment"], publisher)
        if row["result_dispatched"] and result_id is not None:
            db.execute("UPDATE requests SET phase='reported', result_comment=? WHERE id=?",
                       (result_id, args.request_id))
            phase = "reported"
        db.commit()
        return phase
    if phase == "running":
        if args.batch is not None and usage_v1:
            if note == "state=execution_interrupted":
                # The controller may outlive a terminated polling worker. Wait for its
                # journal to stop changing before freezing an interrupted usage report.
                try:
                    with controller.exclusive(controller.RUNS):
                        kind, note = terminal_usage(args, kind, note)
                except controller.StopRun:
                    db.commit()
                    return phase
            else:
                kind, note = terminal_usage(args, kind, note)
        result = compose(args.request_id, kind, "extraction", "controller",
                         parent=INBOX + str(row["request_comment"]), note=note)
        db.execute("UPDATE requests SET phase='awaiting_result', result=? WHERE id=?",
                   (result, args.request_id))
        phase = "awaiting_result"
    db.commit()
    return phase


def dispatch(db, request_id, kind):
    if kind not in ("claim", "result"):
        raise ValueError("Unknown outbox entry")
    with db:
        phase = "awaiting_claim" if kind == "claim" else "awaiting_result"
        updated = db.execute(f"UPDATE requests SET {kind}_dispatched=1 "
                             f"WHERE id=? AND phase=? AND {kind}_dispatched=0 RETURNING {kind}",
                             (request_id, phase)).fetchone()
    return updated[0] if updated else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    watch = sub.add_parser("watch")
    watch.add_argument("request_id")
    watch.add_argument("--after", required=True, type=int, help="latest inbox comment ID before arming")
    watch.add_argument("--seconds", type=int, default=120)
    watch.add_argument("--batch")
    watch.add_argument("--manifest-ref")
    watch.add_argument("--manifest-sha256")
    watch.add_argument("--confirm-usage-credits-off", action="store_true")
    send = sub.add_parser("dispatch")
    send.add_argument("request_id")
    send.add_argument("kind", choices=("claim", "result"))
    status = sub.add_parser("status")
    status.add_argument("request_id")
    args = parser.parse_args()
    if not REQUEST_ID.fullmatch(args.request_id):
        parser.error("expected a reserved TGEO-900 through TGEO-999 ID")
    if args.action == "watch":
        args.approved_plan = None
        if not 10 <= args.seconds <= 900 or args.after <= 0:
            parser.error("watch requires a positive inbox baseline and 10–900 seconds")
        if args.batch is not None:
            if (not BATCH.fullmatch(args.batch) or not args.confirm_usage_credits_off
                    or not re.fullmatch(r"MANIFEST\.json@[0-9a-f]{40}", args.manifest_ref or "")
                    or not routing.SHA.fullmatch(args.manifest_sha256 or "")):
                parser.error("live watch requires a locally selected batch, pinned manifest and credits confirmation")
            args.approved_plan = approve_plan(args)
            expected = compose(args.request_id, "HANDOFF", "controller", "extraction",
                               ref=args.manifest_ref, sha256=args.manifest_sha256)
        else:
            if args.manifest_ref or args.manifest_sha256 or args.confirm_usage_credits_off:
                parser.error("live options require an explicit local batch")
            expected = compose(args.request_id, "PING", "controller", "extraction",
                               note="synthetic controller status")
        with controller.exclusive(STATE), closing(open_state()) as db:
            deadline = time.monotonic() + args.seconds
            previous = None
            while time.monotonic() < deadline:
                phase = advance(db, args, inbox(), expected)
                if phase != previous:
                    print(phase, flush=True)
                    previous = phase
                if phase == "reported":
                    return 0
                time.sleep(4)
        return 1
    with closing(open_state()) as db:
        if args.action == "dispatch":
            body = dispatch(db, args.request_id, args.kind)
            if body:
                sys.stdout.buffer.write(body.encode("utf-8"))
                return 0
            return 1
        row = db.execute("""SELECT phase,request_comment,claim_comment,result_comment,
                            claim_dispatched,result_dispatched FROM requests WHERE id=?""",
                         (args.request_id,)).fetchone()
        print(json.dumps(dict(row) if row else {"phase": "awaiting_request"}))
        return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, sqlite3.Error, controller.StopRun, subprocess.SubprocessError):
        print("Coordination stopped. Check the local inbox connection and request journal.", file=sys.stderr)
        sys.exit(1)
