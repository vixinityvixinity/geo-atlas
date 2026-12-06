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

The local worker runs only while an authorized host process is watching. This integration installs no service, recurring job or inbound listener. The local GitHub CLI supplies comment metadata through GET. The approved ChatGPT GitHub connector supplies posting attribution through an authorized Work invocation. Python has no configured unattended posting interface for that connector. The watch and outbox are implemented, while unattended startup and publishing require an approved execution and connector binding. Shared app attribution also does not prove which individual ChatGPT role originated a message.

The synthetic run exercised local ingress, acknowledgement, real controller status execution and terminal publication. The live HANDOFF path is covered by offline checks and remains unexercised against Claude. The production repository, ingestion pipeline and website remain outside the scratch route.

## Local commands

Use the canonical workspace and OCR Python. Replace the example ID and latest comment ID with fresh verified values when authorized to run another test.

```powershell
$py = '02_OCR/work/venv/Scripts/python.exe'
& $py -B -X utf8 08_Tools/extraction/coordination.py watch TGEO-931 --after <latest-comment-id>
& $py -B -X utf8 08_Tools/extraction/coordination.py status TGEO-931
```

The Work bridge reads `dispatch <ID> claim` and later `dispatch <ID> result`, passes their exact stdout through the approved connector, and verifies the worker reaches `reported`. Run the formatter for the PING using the note `synthetic controller status`. Use the existing [sender procedure](../verification/ROUTING.md#sender-procedure) for exact posting and unknown outcomes.

## Unattended worker review

`New-CoordinationTaskXml.ps1` emits an unregistered definition. Run it under the existing Windows account in the canonical workspace. The definition selects that account's interactive token and least privilege, starts at logon and every five minutes, and ignores overlapping launches. The task invokes `coordination_service.py serve` directly with absolute local paths. It can run while that user is logged in, including when the desktop is locked. A logged-out or powered-off host needs a separate approved design. The local service accepted the XML in memory and a direct invocation exited idle without contacting GitHub. Scheduler registration and a scheduler-launched run still require approval. [Microsoft Task Scheduler logon types](https://learn.microsoft.com/en-us/windows/win32/taskschd/principal-logontype)

The worker processes only expiring, locally armed request IDs. The persistent approvals, journal, stop marker and redacted `health.json` live below the ignored `controller-runs/coordination/` folder. `STOP-WORKER` halts polling or prevents the next pass from starting. For an already active extraction, use the existing batch-level STOP procedure. On restart, an interrupted execution produces a correlated BLOCKED. An uncertain comment submission is reconciled by reading the inbox, with no automatic second POST. If the record remains unresolved, inspect the journal and GitHub before authorizing any replacement request.

The candidate publisher requires explicit approval for a private App with slug `tgeo-atlas-extraction-worker`, installed only on `geo-atlas-event-test`. Locally bind its exact app ID, installation ID and scratch repository ID in the ignored `approved-publisher.json` with `approved_scratch_publisher` set to true. Grant the installation Issues write and Metadata read only. Mint each short-lived token with that repository ID and only Issues write. The adapter verifies the actual token permissions and the accessible repository, then performs writes only on the hardcoded PR #1 conversation endpoint. GitHub's permission is repository-wide. PR #1 restriction and exact message schemas are enforced by the adapter. A user PAT would replace app attribution and is unsuitable for this route. [Issue comment permissions](https://docs.github.com/en/rest/issues/comments#create-an-issue-comment) · [Installation tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app)

On Windows the publisher uses the OCR runtime's `truststore` package so Windows can build and validate GitHub's certificate chain. The adapter keeps TLS verification enabled and rejects redirects.

After credential approval, provision the App's RSA private key as a Windows CurrentUser DPAPI blob at `%LOCALAPPDATA%/TGeoAtlas/extraction-app-key.dpapi` under the scheduled account. Restrict the directory to that account. The worker reads it only for JWT signing and keeps the installation token in memory. The canonical OCR Python includes the signing library. Never use a credential or a plaintext key in task XML, command arguments, repository files, or inbox comments. The existing hosted Ingestion Receiver still pins the Codex connector for its TGEO-930 path. Enabling the candidate App requires approving its posting identity in the sender procedure and updating the existing receiver to authenticate the request as the Codex connector and the CLAIM and terminal as the exact dedicated App. Add `authorization_expired` to that receiver's bounded failure outcomes. Keep its existing correlation and receipt-only behavior. First verify live App attribution and receipt on a fresh synthetic PING.

Synthetic transport tests cover exact independent CLAIM and PONG bodies, sender rejection, duplicate deliveries, expiry, stop and restart, read outages, and responses lost after GitHub accepted a write. The canonical workspace passed 63 extraction tests and 120 verification tests with the workspace gate at zero errors and 11 baseline warnings. The clean Windows review checkout passed 57 portable extraction tests and skipped six tests requiring local OCR. It reproduced the Renderer line-ending warning on the untouched PR #30 base. No real posting credential was used to run the new adapter.

### Audit verification

The canonical `CURRENT.json` selects `v1-15564268…`, the later audit snapshot used by extraction. The completed historical Content Integration handoff and PR #30 identify `v1-6925f129…`. The repository regression test reconstructs that historical handoff, so it now uses the original pointer bytes from commit `1e1ada3` alongside the existing historical Core fixtures. The original pointer SHA-256 is `ecfc37c6be1638d35c12cccd52ee2d8815a6a82bfcb29f9937b813d4e13ccc38`. The historical fixture reproduces all 30 hashes. The standalone check run against the current workspace still reports the one pointer mismatch, as intended when validating a different active snapshot. The canonical pointer and contract were kept intact.
