# Extraction coordination

The extraction worker reuses the private [TGeo scratch inbox](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1), the [role-addressed protocol](../verification/ROUTING.md), and the exact `tgeo.py compose-message` formatter. The existing Ingestion Receiver has an added [receipt-only branch](INGESTION_OBSERVER.txt) ahead of its original Claude PING rules.

## Request lifecycle

1. An authorized Work invocation arms the canonical local Python worker for one reserved request ID and records the latest existing inbox comment ID. The worker polls only the scratch inbox through outbound, read-only GitHub CLI calls.
2. The controller posts a synthetic `PING` or an explicitly armed live `HANDOFF` addressed to `extraction`. The worker checks the canonical inbox URL, earliest authenticated request, comment timestamps, exact body and the GitHub App slug and numeric ID. GitHub authenticates the shared app. Local arming limits what a message from that shared identity can do.
3. The worker persists an acknowledgement in its local outbox. An approved connector invocation reads the exact formatter output and posts the `CLAIM`. The worker requires GitHub confirmation of that exact app-attributed comment before it executes.
4. The synthetic mode invokes `controller.py status batch-0001` and requires the existing six-page completion. Live mode can invoke only `controller.py run` for an explicitly selected, fresh, locally prepared batch and requires explicit local confirmation that usage credits are off. Live arming checks the immutable GitHub manifest reference and SHA-256, pins the local six-page plan and rejects a token ceiling above the controller maximum. The controller retains its own OAuth, fingerprints, checkpoints, token and launch limits, quarantine, and review gates.
5. The worker records one terminal `PONG`, `DONE`, or `BLOCKED` with the original request permalink. It confirms delivery from GitHub after the connector posts the exact body. The Ingestion Receiver observes and correlates terminal messages, with receipt-only behavior. Live completion means pending editorial review.

The OS lock prevents overlapping local watchers. SQLite records the request, immutable local authorization, claim, execution phase and terminal outcome. Taking an outbox entry is atomic and allowed once. An uncertain post is reconciled by reading the inbox. A crashed execution can produce a correlated `BLOCKED` when the authorized watcher resumes, without repeating the controller invocation. An unmatched outbox dispatch remains visible for operator investigation. Inspect the original request before authorizing a fresh ID.

Only correlation IDs, scratch inbox permalinks, fixed status codes, the checked batch identifier, page count, and a token total can leave the worker. The manifest reference points to repository metadata. The local journal, raw scans, prompts, model responses, inventory, quarantine evidence and credentials stay local.

## Demonstrated on 2026-12-06

- [TGEO-930 request](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7453427203) → [CLAIM](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7453428777) → local controller status → [PONG](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7453430448). The local journal reached `reported`. An authorized Work invocation drove the approved posting connector without any user copying a message. The existing batch still had two Claude attempts and 81,294 tokens after the test.
- The hosted Ingestion Receiver was reopened after its prompt update. It retained the GitHub PR #1 trigger and the original Claude PING rules. The saved trigger exposed a same-chat destination with no local host or workspace selector.
- The event-triggered receiver recorded `TGEO-930 RECEIVED PONG`, confirmed the request, claim and terminal report, and said no authorized read-only local Windows Codex tool was available. It could not read the one-time local nonce. This demonstrates hosted receipt and rules out direct local activation on this configured route. [Receiver history](https://chatgpt.com/c/6b130ef2-6a9c-83ec-bd67-7ea266c20856)
- An outbound replay of TGEO-930 returned the existing `reported` row and refused a second terminal dispatch. All 56 extraction tests passed. The workspace gate passed with 11 baseline warnings and no errors. The separate verification test suite passed 119 of 120 tests. Its existing pinned-input test reports that the current audit pointer and the older Content Integration handoff select different snapshots.

## Operational limits

The original TGEO-930 route used a bounded local watch, GitHub CLI reads and the approved Work connector for posting. The scheduled route below reads GitHub and publishes acknowledgements and terminal reports directly as the dedicated App. Requests are still exact messages from the approved Work connector. Shared Work App attribution does not prove which individual ChatGPT role originated a message.

The synthetic run exercised local ingress, acknowledgement, real controller status execution and terminal publication. The live HANDOFF path is covered by offline checks and remains unexercised against Claude. The production repository, ingestion pipeline and website remain outside the scratch route.

## Local commands

Use the canonical workspace and OCR Python. Replace the example ID and latest comment ID with fresh verified values when authorized to run another test.

```powershell
$py = '02_OCR/work/venv/Scripts/python.exe'
& $py -B -X utf8 08_Tools/extraction/coordination.py watch TGEO-931 --after <latest-comment-id>
& $py -B -X utf8 08_Tools/extraction/coordination.py status TGEO-931
```

The Work bridge reads `dispatch <ID> claim` and later `dispatch <ID> result`, passes their exact stdout through the approved connector, and verifies the worker reaches `reported`. Run the formatter for the PING using the note `synthetic controller status`. Use the existing [sender procedure](../verification/ROUTING.md#sender-procedure) for exact posting and unknown outcomes.

## Scheduled worker

`New-CoordinationTaskXml.ps1` emits a definition without registering it. The approved `TGeo Atlas Extraction Worker` task is registered under the existing Windows account with its interactive token and least privilege. It starts at logon and every five minutes and ignores overlapping launches. The task invokes `coordination_service.py serve` directly with absolute local paths. It can run while that user is logged in, including when the desktop is locked. A logged-out or powered-off host needs a separate approved design. [Microsoft Task Scheduler logon types](https://learn.microsoft.com/en-us/windows/win32/taskschd/principal-logontype)

The worker processes only expiring, locally armed request IDs. The persistent approvals, journal, stop marker and redacted `health.json` live below the ignored `controller-runs/coordination/` folder. `STOP-WORKER` halts polling or prevents the next pass from starting. For an already active extraction, use the existing batch-level STOP procedure. On restart, an interrupted execution produces a correlated BLOCKED. An uncertain comment submission is reconciled by reading the inbox, with no automatic second POST. If the record remains unresolved, inspect the journal and GitHub before authorizing any replacement request.

The candidate publisher requires explicit approval for a private App with slug `tgeo-atlas-extraction-worker`, installed only on `geo-atlas-event-test`. Locally bind its exact app ID, installation ID and scratch repository ID in the ignored `approved-publisher.json` with `approved_scratch_publisher` set to true. Grant the installation Pull requests write and Metadata read only. Mint each short-lived token with that repository ID and only Pull requests write. The earlier Issues-only token could read a regular issue but GitHub returned HTTP 403 for PR #1's conversation. The adapter verifies the actual token permissions and the accessible repository, then performs writes only on the hardcoded PR #1 conversation endpoint. GitHub's permission is repository-wide. PR #1 restriction and exact message schemas are enforced by the adapter. A user PAT would replace app attribution and is unsuitable for this route. [Issue comment permissions](https://docs.github.com/en/rest/issues/comments#create-an-issue-comment) · [Installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)

On Windows the publisher uses the OCR runtime's `truststore` package so Windows can build and validate GitHub's certificate chain. The adapter keeps TLS verification enabled and rejects redirects.

The App's RSA private key is stored as a Windows CurrentUser DPAPI blob under the scheduled account at `%LOCALAPPDATA%/TGeoAtlas/extraction-app-key.dpapi`, in a directory restricted to that account. The worker reads it for JWT signing and keeps installation tokens in memory. The existing Ingestion Receiver checks the request against the Codex connector and the CLAIM and terminal against the dedicated App's exact slug and numeric ID. It retains the historical TGEO-930 identity rule for that request only. It correlates the terminal report and records a receipt without triggering ingestion.

### Scheduled synthetic trial

On 2026-12-06, the controller seeded [TGEO-931](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7455213035) through the approved request identity. The scheduled worker ran the existing batch's read-only status check and directly published [CLAIM](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7455216898) and [PONG](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7455218379) with dedicated App attribution. GitHub showed exactly one message of each type. The journal reached `reported` and Scheduler recorded exit code 0. The pilot remained at two Claude attempts and 81,294 tokens. No Work connector relay handled the worker's replies.

The existing Ingestion Receiver recorded `TGEO-931 RECEIVED PONG`. A second scheduled pass exited idle and retained the same terminal comment ID. [Ingestion Receiver history](https://chatgpt.com/c/6b130ef2-6a9c-83ec-bd67-7ea266c20856)

Synthetic transport tests cover exact independent CLAIM and PONG bodies, sender rejection, duplicate deliveries, expiry, stop and restart, read outages, and responses lost after GitHub accepted a write. The canonical workspace passed 63 extraction tests and 120 verification tests with the workspace gate at zero errors and 11 baseline warnings. The clean Windows review checkout passed 57 portable extraction tests and skipped six tests requiring local OCR. It reproduced the Renderer line-ending warning on the untouched PR #30 base. No real posting credential was used to run the new adapter.

### First unattended live pilot

TGEO-932 was authenticated, claimed, and reported as BLOCKED by the dedicated App. The Ingestion Receiver recorded the correlated receipt. The Task Scheduler action ran normally under the existing interactive account at least privilege. The first Sonnet call returned all six extraction page blocks. Validation rejected 17 records or checks, mostly undeclared proposal references and their dependent relationship endpoints, plus one missing audit attachment. The repair request asked for five affected pages and Sonnet returned only the audit page. The controller applied its existing exact-scope check, quarantined attempt 02, and stopped before scan review or the final quality gate. Both Claude processes exited 0 and reported no overage. The controller's outer exit is inferred as 1 from its StopRun handler because the previous worker discarded that status and stderr.

The pilot recorded 86,203 tokens across two launches and 51.442 seconds of CLI execution, including 51.006 seconds of API time. The pre-repair build held 33 candidate items and three candidate relationships. The run remains quarantined. Preserve the original packet, attempt receipts, validator output, frozen plan and GitHub terminal report. [Blocked result](https://github.com/vixinityvixinity/geo-atlas-event-test/pull/1#issuecomment-7457270627)

Repair packets now list the complete required page scope before the shared schema and group audit context under its own page. The controller still rejects incomplete replies. Worker subprocess failures record the exit code, elapsed time, output lengths and a bounded stderr tail in the ignored `controller-runs/coordination/diagnostics/` directory. GitHub still receives just the existing status code. Treat diagnostics as private.

### Telemetry and recovery review

The archived receipts resolve both TGEO-932 launches. The initial extraction observed 50,067 tokens and took 40.184 seconds. The rejected repair observed 36,136 and took 11.258 seconds. The aggregate was 8 uncached input, 49,206 cache creation, 29,528 cache reads and 7,461 output tokens. No usage remains unknown. There were 14,367.17 observed tokens per checkpointed page across six page blocks and no gate-approved pages. The provider reported no overage. These are observed counters, with no estimate of remaining Claude Pro allowance.

Offline reconciliation preserved the original files and rebuilt an isolated proposal. It kept nine source records without assigning unresolved concept IDs, withheld seven edges with unresolved endpoints, and reused one supported audit attachment from the archived repair. The proposal rebuilt idempotently with 43 candidate items, three relationships, one duplicate logged, zero validation errors and one low OCR support warning that requires checking against the scan. It remains subject to scan review and the final quality gate. The proposal and retrospective are local artifacts.

The checkpoint-preserving path for batch-0002 requires TGEO-932's original journal record to remain terminal. The controller stages the reviewed offline patch beside the original batch, fingerprints the stage and rechecks the original evidence. A fresh expiring authorization uses `coordination_service.py arm ... --batch batch-0002 --recover` with the existing immutable manifest binding and confirmation that usage credits are off. The main project chat posts the exact HANDOFF through the approved connector. The recovery flag lives only in the local approval and does not alter the wire HANDOFF schema. A start marker prevents the stage from being used twice. The existing scheduled route for all other batches still requires a fresh batch.

When recovery starts, four launch slots, one repair slot and 163,797 observed tokens of headroom remain. The approved run rebuilds the vetted proposal and performs the separate scan review and full gate. If structural validation needs model repair on exactly one page, the remaining repair slot can target that page. The controller stops if multiple pages require repair, the repair reply is incomplete or the scan-review gate fails. Pending editorial review remains the only completion state.

The active receiver accepts the optional telemetry defined in the [receiver specification](INGESTION_OBSERVER.txt). Its saved trigger remains the existing GitHub event on scratch pull request #1. The local publisher opts in with `"terminal_usage_version": 1`. The terminal body is journaled once and survives duplicate delivery and restart. It adds observed token total, reserved attempts, unknown-usage count and local token-ceiling status to the legacy metadata. The hosted smoke test uses a HANDOFF to an already completed batch to exercise BLOCKED before any Claude call.

### Audit verification

The canonical `CURRENT.json` selects `v1-15564268…`, the later audit snapshot used by extraction. The completed historical Content Integration handoff and PR #30 identify `v1-6925f129…`. The repository regression test reconstructs that historical handoff, so it now uses the original pointer bytes from commit `1e1ada3` alongside the existing historical Core fixtures. The original pointer SHA-256 is `ecfc37c6be1638d35c12cccd52ee2d8815a6a82bfcb29f9937b813d4e13ccc38`. The historical fixture reproduces all 30 hashes. The standalone check run against the current workspace still reports the one pointer mismatch, as intended when validating a different active snapshot. The canonical pointer and contract were kept intact.
