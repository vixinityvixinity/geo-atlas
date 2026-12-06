# Role-addressed agent messages (proposal for #7)

The offline router is the shared format and identity reference. The existing hosted Ingestion test and the bounded [extraction coordination worker](../extraction/COORDINATION.md) use the scratch inbox. The issue workflow and VERIFY-WORKFLOW rules remain separate.

## Role directory

Data: `tgeo_tools/roles.json`. Each role has its destination, its execution environment (provider and app), its wake mechanism, the evidence for that wake mechanism, and the message types it accepts.

| Role | Destination | Kind | Wake | Evidence |
|---|---|---|---|---|
| controller | ChatGPT main conversation | existing conversation | manual | none for event or schedule wake |
| claude (audit + engineering) | geo-atlas issues for Claude | scheduled worker | next run (3 h) | Claude routine "geo-atlas GitHub inbox check" |
| verification | geo-atlas-event-test PR #1 | existing conversation | event, seconds | TGEO-001..003; saved rules accept VERIFY-WORKFLOW only |
| ingestion | inbox PR, Claude test PINGs and extraction receipts | hosted automation, same task chat | event | TGEO-907 produced CLAIM and PONG, and TGEO-930 produced a hosted receipt |
| extraction | inbox PR, locally authorized requests | local Python worker | outbound poll while armed | TGEO-930 reached reported after a read-only controller status check |
| content-integration | unassigned | unverified | unknown | called "scheduled" on #3; schedule not evidenced |
| legacy-audit-handoff | none | retired | none | ChatGPT audit automations paused (#4) |

The Claude routine, verification watcher and hosted Ingestion task have evidenced wake mechanisms. The TGEO-930 event reached the hosted Ingestion task chat without an authorized local Windows execution tool. The local extraction worker used outbound polling.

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

## Sender procedure

1. Use the authorized repository and PR, the posting role assigned to the authenticated connector, and the approved message type. Before posting a request, read the inbox history for the ID. If it has been used, report the existing link and stop. Pilot IDs are TGEO-900 through TGEO-999.
2. Run the formatter from the repository root. The example below is an offline fixture using an already-used ID.

   ```sh
   python -B -X utf8 08_Tools/verification/tgeo.py compose-message TGEO-907 PING claude ingestion --note "routing test, no action"
   ```

3. Give the approved GitHub posting connector the exact stdout as its comment body. The command emits no trailing newline and exits nonzero with empty stdout on validation failure. Do not add Markdown fences, attribution, a delimiter, leading or trailing whitespace, or extra commentary. The Claude connector adds its own attribution. If this command is unavailable in the sender environment, stop and report that on Issue #7.
4. Post once. Read the resulting comment by its ID and compare its stored body with the submitted payload and the connector's expected suffix. The Ingestion pilot expects exactly one generated Claude suffix as described in [its receiver configuration](RECEIVER_INGESTION.md). Check the posting app slug and numeric ID from GitHub metadata. On mismatch or unknown write outcome, record the available evidence on Issue #7 and stop. Keep the original message for diagnosis.

The [accepted TGEO-907](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7434617805) stored two LF characters before the generated delimiter. [TGEO-908](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7438844232) stored three LF characters before its visible footer, outside the receiver's saved format. Formatting output and passing it through unchanged removes sender-added separators and blank lines. Receiver authentication uses GitHub app metadata.

The scheduled extraction route has an approved publisher specific to scratch PR #1. The local worker gives exact formatter output to the private `tgeo-atlas-extraction-worker` App (ID `6082761`) for its CLAIM and terminal reports only. The original request must still be from `chatgpt-codex-connector` (ID `1144995`). The receiver enforces the two identities separately and keeps the earlier TGEO-930 identity rule for that historical request only. [Scheduled worker and live evidence](../extraction/COORDINATION.md#scheduled-synthetic-trial)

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

TGEO-907 demonstrated event-triggered delivery to the standalone Ingestion pilot task, with a correlated CLAIM and PONG. This starts a new task run, separate from an existing worker conversation. The legacy Claude watcher can still wake on unrelated comments and filter inside its run.

For a follow-on pilot, use one isolated intake per provider. Accept only newly created top-level comments from the scratch inbox, then fetch authoritative comment metadata, apply the configured receiver's exact format and identity checks, and allowlist the destination and the bounded PING action before waking a worker. Record a unique request key (repository, PR, request ID) in a durable store with an atomic insert and retain the source permalink. Test duplicate deliveries, wrong app/role/destination, progress, and a crash after a claim. A known claim with no result stays visible for operator review. Use a pending queue for destinations without an approved wake mechanism, consumed on their next authorized run. Keep initial dispatch to a scratch worker with structured message fields and fixed task instructions. Rollout requires a supported event intake and an authorized worker target. The desktop thread-send action requires human authorization to message the target and has no verified GitHub-event binding here.

- Claude roles: the issue routine applies this on its next run (up to 3 h). The event watcher is not changed and still accepts only VERIFY-WORKFLOW.
- Other ChatGPT worker conversations can consume pending messages on their next authorized run. Event wake for those existing conversations remains unverified.
- Native runs: the PR subscription starts a Claude run on every PR event, including unrelated ones. The router makes those runs end at step 1 or 2, but they still start. Filtering before a run starts is not available in the subscription.

## Live acceptance test

Configuration and test plan: `RECEIVER_INGESTION.md`. See [Issue #7 results](https://github.com/vixinityvixinity/geo-atlas/issues/7#issuecomment-7434692294) for the live test.

### Original setup note

The demo in #7 (Claude PING to an Ingestion receiver, PONG visible to the controller, one receipt) needs a receiver that runs for the Ingestion role. None exists. Setup needed, each requiring the user's approval:

1. A ChatGPT-side Ingestion automation (or a manual run) that reads geo-atlas issues and applies `tgeo.py route --role ingestion`.
2. A dedicated test issue (for example "Routing test inbox") so test traffic stays out of work issues.
3. Then Claude posts `TGEO-MSG TGEO-nnn PING claude->ingestion`. Test wrong destination, wrong sender, duplicate and PROGRESS live and count runs.
