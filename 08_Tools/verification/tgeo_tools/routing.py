"""Role-addressed agent messages on GitHub comments: parse, compose and decide.

Pure functions, no network. A worker passes in the triggering comment and the
comments already on the same issue or PR, and gets back one decision. Only the
decision "handle" may lead to a GitHub write, and only after a successful claim
(see claim_outcome). Everything else means: stop, write nothing, think no further.

Message body (whole comment, nothing else except an optional footer after '---'):

    TGEO-MSG <ID> <TYPE> <from>-><to>
    parent: <permalink of the message this answers>      (required for replies)
    ref: <repo path>@<commit>                             (optional, HANDOFF needs it)
    sha256: <64 hex>                                      (optional, HANDOFF needs it)
    note: <one line of plain text>                        (optional)

See 08_Tools/verification/ROUTING.md.
"""
import json
import re
from pathlib import Path

ROLES_FILE = Path(__file__).resolve().parent / "roles.json"

HEADER = re.compile(r"^TGEO-MSG (TGEO-[0-9]{3,}) ([A-Z]+) ([a-z][a-z-]*)->([a-z][a-z-]*)$")
FIELD = re.compile(r"^(parent|ref|sha256|note): (\S.*)$")
PERMALINK = re.compile(r"^https://github\.com/vixinityvixinity/geo-atlas(-event-test)?/(issues|pull)/[0-9]+#issuecomment-[0-9]+$")
REF = re.compile(r"^[^@\s]+@[0-9a-f]{7,40}$")
SHA = re.compile(r"^[0-9a-f]{64}$")

REQUESTS = {"PING", "HANDOFF"}          # may get exactly one answer
ANSWERS = {"PONG", "DONE", "BLOCKED"}   # never answered (no acknowledgment loops)
PROGRESS = {"PROGRESS"}                 # never answered, never recorded
CLAIMS = {"CLAIM"}                      # receiver's ownership marker; never answered
TYPES = REQUESTS | ANSWERS | PROGRESS | CLAIMS
REPLY_TO = {"PING": "PONG", "HANDOFF": "DONE"}


def load_roles(path=ROLES_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parse(body):
    """Return a message dict, or None when the body is not exactly one valid message."""
    text = (body or "").replace("\r\n", "\n")
    text = text.split("\n---\n", 1)[0].strip("\n")  # drop the generated footer
    lines = text.split("\n")
    m = HEADER.match(lines[0])
    if not m:
        return None
    msg = {"id": m.group(1), "type": m.group(2), "from": m.group(3), "to": m.group(4), "fields": {}}
    if msg["type"] not in TYPES:
        return None
    for line in lines[1:]:
        f = FIELD.match(line)
        if not f or f.group(1) in msg["fields"]:
            return None
        msg["fields"][f.group(1)] = f.group(2)
    fields = msg["fields"]
    if "parent" in fields and not PERMALINK.match(fields["parent"]):
        return None
    if msg["type"] in ANSWERS | CLAIMS and "parent" not in fields:
        return None
    if msg["type"] == "HANDOFF" and not ("ref" in fields and "sha256" in fields):
        return None
    if "ref" in fields and not REF.match(fields["ref"]):
        return None
    if "sha256" in fields and not SHA.match(fields["sha256"]):
        return None
    return msg


def compose(msg_id, mtype, sender, to, **fields):
    """Build a message body; raises ValueError if parse() would reject it."""
    lines = [f"TGEO-MSG {msg_id} {mtype} {sender}->{to}"]
    lines += [f"{k}: {v}" for k, v in fields.items() if v is not None]
    body = "\n".join(lines)
    if parse(body) is None:
        raise ValueError(f"not a valid message: {body!r}")
    return body


def _app(comment):
    app = comment.get("performed_via_github_app") or {}
    return app.get("slug"), app.get("id")


def authentic(comment, msg, roles):
    """The comment's app must be the app of the 'from' role, with the registered app id."""
    role = roles["roles"].get(msg["from"])
    if not role or role["status"] != "active":
        return False
    slug, app_id = _app(comment)
    known = roles["apps"].get(slug)
    return slug == role["app"] and known is not None and app_id == known["app_id"]


def _order(comment):
    return (comment.get("created_at", ""), comment.get("id", 0))


def _valid(comment, roles):
    msg = parse(comment.get("body"))
    return msg if msg and authentic(comment, msg, roles) else None


def decide(event, history, me, roles=None):
    """Decide what worker role `me` does with the comment `event`.

    history: every comment on the same thread (may include event).
    Returns {"action": ..., "reason": ..., ...}. Actions:
      ignore  - no writes, no further reasoning
      receipt - record locally that an answer to my request arrived (no GitHub write)
      handle  - claim (reaction 201), do the bounded task, post exactly one `reply_type`
    """
    roles = roles or load_roles()
    msg = parse(event.get("body"))
    if msg is None:
        return {"action": "ignore", "reason": "not-a-message"}
    if msg["to"] != me:
        return {"action": "ignore", "reason": "not-for-me", "id": msg["id"]}
    if not authentic(event, msg, roles):
        return {"action": "ignore", "reason": "wrong-sender", "id": msg["id"]}
    role = roles["roles"].get(me)
    if not role or role["status"] != "active" or msg["type"] not in role["accepts"]:
        return {"action": "ignore", "reason": "type-not-accepted", "id": msg["id"]}
    if msg["type"] in PROGRESS:
        return {"action": "ignore", "reason": "progress", "id": msg["id"]}
    if msg["type"] in CLAIMS:
        return {"action": "ignore", "reason": "claim", "id": msg["id"]}

    same = [(c, m) for c in history for m in [_valid(c, roles)] if m and m["id"] == msg["id"]]
    earlier = [c for c, m in same if m["type"] in REQUESTS and _order(c) < _order(event)]
    if msg["type"] in REQUESTS and earlier:
        return {"action": "ignore", "reason": "duplicate", "id": msg["id"], "first": earlier[0].get("html_url")}

    if msg["type"] in ANSWERS:
        prior = [c for c, m in same if m["type"] in ANSWERS and m["to"] == me and _order(c) < _order(event)]
        if prior:
            return {"action": "ignore", "reason": "duplicate", "id": msg["id"], "first": prior[0].get("html_url")}
        asked = [c for c, m in same if m["type"] in REQUESTS and m["from"] == me and m["to"] == msg["from"]
                 and c.get("html_url") == msg["fields"]["parent"]]
        if not asked:
            return {"action": "ignore", "reason": "no-matching-request", "id": msg["id"]}
        return {"action": "receipt", "reason": "answer-to-my-request", "id": msg["id"], "status": msg["type"],
                "request": msg["fields"]["parent"], "answer": event.get("html_url")}

    answered = [c for c, m in same if m["type"] in ANSWERS | CLAIMS and m["from"] == me]
    if answered:
        return {"action": "ignore", "reason": "already-claimed-or-answered", "id": msg["id"],
                "first": answered[0].get("html_url")}
    claim = compose(msg["id"], "CLAIM", me, msg["from"], parent=event.get("html_url"))
    reply = compose(msg["id"], REPLY_TO[msg["type"]], me, msg["from"], parent=event.get("html_url"),
                    note="receipt only, no action taken" if msg["type"] == "PING" else None)
    return {"action": "handle", "reason": "new-request", "id": msg["id"], "type": msg["type"],
            "reply_type": REPLY_TO[msg["type"]], "reply_to": msg["from"], "parent": event.get("html_url"),
            "claim_body": claim, "reply_body": reply}


def claim_winner(comments, msg_id, claimant, roles=None):
    """Comment-based claim: the valid CLAIM for msg_id from `claimant` with the smallest comment id wins.

    Each run posts one CLAIM, reads the thread, and continues only if the winner is the comment it
    created. Comment ids are assigned by GitHub in creation order, so every run computes the same winner
    without needing the HTTP status of any call. Returns the winning comment, or None.
    """
    roles = roles or load_roles()
    claims = [c for c in comments for m in [_valid(c, roles)]
              if m and m["type"] in CLAIMS and m["id"] == msg_id and m["from"] == claimant]
    return min(claims, key=lambda c: c["id"]) if claims else None


def claim_outcome(http_status):
    """One POST of the 'eyes' reaction on the request comment. Only 201 wins the claim."""
    if http_status == 201:
        return {"proceed": True, "reason": "claimed"}
    if http_status == 200:
        return {"proceed": False, "reason": "already-claimed"}
    return {"proceed": False, "reason": f"claim-failed-{http_status}"}
