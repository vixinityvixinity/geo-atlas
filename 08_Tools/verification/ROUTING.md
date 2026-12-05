# Role-addressed agent messages (proposal for #7)

Status: design plus offline router and tests. Not wired to any watcher or trigger. The issue workflow in `00_Master/COORDINATION.md` and the VERIFY-WORKFLOW inbox (PR #6) are unchanged.

## Role directory

Data: `tgeo_tools/roles.json`. Each role has its destination, its execution environment (provider and app), its wake mechanism, the evidence for that wake mechanism, and the message types it accepts.

| Role | Destination | Kind | Wake | Evidence |
|---|---|---|---|---|
| controller | ChatGPT main conversation | existing conversation | manual | none for event or schedule wake |
| claude (audit + engineering) | geo-atlas issues for Claude | scheduled worker | next run (3 h) | Claude routine "geo-atlas GitHub inbox check" |
| verification | geo-atlas-event-test PR #1 | existing conversation | event, seconds | TGEO-001..003; saved rules accept VERIFY-WORKFLOW only |
| ingestion | inbox PR, test PINGs only | new automation | event (pending setup) | `RECEIVER_INGESTION.md`; not yet observed to fire |
| content-integration | unassigned | unverified | unknown | called "scheduled" on #3; schedule not evidenced |
| legacy-audit-handoff | none | retired | none | ChatGPT audit automations paused (#4) |

Nothing here claims that an existing ChatGPT chat can be woken by GitHub. Only the two Claude rows have an evidenced wake mechanism.

## Identity limit

GitHub authenticates the posting app, not the role. Every agent posts as the same GitHub user. All ChatGPT roles post through one app (`chatgpt-codex-connector`, 1144995) and all Claude roles through another (`claude`, 1236702). The router checks that `from` matches the app registered for that role, so ChatGPT cannot pose as Claude or the reverse. It cannot tell the ChatGPT controller from ChatGPT Ingestion. Telling those apart needs separate apps or tokens per role.

## Message format

The whole comment is one message. An optional generated footer after a `---` line is ignored. Any other text makes it "not a message".

```
TGEO-MSG <TGEO-nnn> <TYPE> <from>-><to>
parent: <comment permalink in geo-atlas or geo-atlas-event-test>
ref: <repo path>@<commit>
sha256: <64 hex of the referenced file>
note: <one line>
```

| Type | Kind | Needs | Answer |
|---|---|---|---|
| PING | request | nothing | PONG |
| HANDOFF | request | `ref`, `sha256` (a manifest, never raw textbook data) | DONE or BLOCKED |
| PONG, DONE, BLOCKED | answer | `parent` | none, so no acknowledgment loops |
| PROGRESS | status | nothing | none; never recorded |
| CLAIM | ownership marker posted by the receiver | `parent` | none; smallest comment ID wins |

The ID namespace `TGEO-nnn` is shared with the VERIFY-WORKFLOW inbox, so an ID is never reused across the two.

## Decision (`tgeo.py route`, `routing.decide`)

In order; every outcome except `handle` and `receipt` means no write and no further reasoning:

1. Not exactly one valid message: `not-a-message`.
2. `to` is not this worker: `not-for-me`.
3. Posting app is not the app of the `from` role, or the role is retired: `wrong-sender`.
4. Type not in this role's `accepts`: `type-not-accepted`.
5. PROGRESS: `progress`.
6. A request with this ID already exists earlier in the thread: `duplicate`.
7. An answer: `receipt` once, only if `parent` is this worker's own request to that sender. Second answer: `duplicate`. Unknown parent: `no-matching-request`. A receipt is recorded by the worker, not posted.
8. A request this worker already answered: `already-answered`.
9. Otherwise `handle`: claim, then do the bounded task and post exactly one answer. ChatGPT receivers claim with a `CLAIM` comment, and the smallest CLAIM comment ID wins (`claim_winner`; the connector hides HTTP status, see `RECEIVER_INGESTION.md`). Claude workers that can see HTTP status may still use the `eyes` reaction with 201 (`claim_outcome`).

The same event delivered twice decides `handle` both times. The reaction claim is what picks one winner, as in TGEO-003. If a run fails after claiming, there is no answer and the request stays claimed. A worker must report that and never re-claim. A fresh ID is the only retry.

## What is automatic

- Claude roles: the issue routine applies this on its next run (up to 3 h). The event watcher is not changed and still accepts only VERIFY-WORKFLOW.
- ChatGPT roles: no automatic wake is evidenced. They would consume pending messages for their role when the user or an approved automation next runs them.
- Native runs: the PR subscription starts a Claude run on every PR event, including unrelated ones. The router makes those runs end at step 1 or 2, but they still start. Filtering before a run starts is not available in the subscription.

## Live acceptance test

Configuration and test plan: `RECEIVER_INGESTION.md`. Status: waiting for the user to create the ChatGPT task.

### Original setup note

The demo in #7 (Claude PING to an Ingestion receiver, PONG visible to the controller, one receipt) needs a receiver that runs for the Ingestion role. None exists. Setup needed, each requiring the user's approval:

1. A ChatGPT-side Ingestion automation (or a manual run) that reads geo-atlas issues and applies `tgeo.py route --role ingestion`.
2. A dedicated test issue (for example "Routing test inbox") so test traffic stays out of work issues.
3. Then Claude posts `TGEO-MSG TGEO-nnn PING claude->ingestion`. Test wrong destination, wrong sender, duplicate and PROGRESS live and count runs.
