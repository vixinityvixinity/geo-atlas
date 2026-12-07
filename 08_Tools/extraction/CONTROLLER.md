# Claude Code extraction controller

The controller prepares one batch of six consecutive unread content pages. It uses the rollout transcript and packet formats, targeted repair, scan review, inventory validator and quarantine rules. Python owns the files. The native Claude Code CLI reads the packet and its six scans using Sonnet and returns compact records.

## Run a pilot

Use the OCR virtual environment from the canonical workspace root on Windows. Planning needs Pillow, the local OCR files and the pinned Fact Audit snapshot recorded by the extraction pipeline.

```powershell
$py = '02_OCR\work\venv\Scripts\python.exe'
$controller = '08_Tools/extraction/controller.py'
& $py -B -X utf8 -m unittest discover -s 08_Tools/extraction -p 'test_*.py'
& $py -B -X utf8 $controller plan
& $py -B -X utf8 $controller status batch-0001
```

Planning makes no model requests. It pins the selected pages, packets, scans, transcripts, seed registry, extraction code, audit and Core inputs. It excludes pages in Pilots 1 and 2, rollout 1 and 2, and prior controller batches. Use the batch name printed by planning.

For an authorized rollout, `plan --first-page <page-id>` selects that page's eligible six-page window. The previous batch must pass before the next can be planned because its registry seeds the next batch. The passed TGEO-934 recovery provides batch-0002's registry and completion evidence while the original quarantine remains in place.

Before starting a live batch, open Claude **Settings > Usage** and verify that usage credits (previously Extra usage) are off on the same Pro account. OAuth status alone cannot establish this billing setting. Keep credits off throughout the run. Confirm only after verifying the setting. The controller also checks first-party Pro OAuth and rejects alternate provider or billing configuration before each Claude launch. Use an explicit native executable path with `--claude` when the CLI is outside PATH and the usual per-user installation directory.

```powershell
& $py -B -X utf8 $controller run batch-0001 --confirm-usage-credits-off
```

## Monitoring and recovery

Use `status` for completed pages, attempts, token categories, plan-limit events, unknown-usage attempts and quarantine status. The default observed-token ceiling is 250,000 across all four categories. Set a lower ceiling at planning time with `--token-limit`. The ceiling is checked between requests, so a single request can cross it. Each CLI launch also has a timeout and a bounded number of turns. The controller stops at six launches per batch, with at most two targeted repairs. Plan limit warnings and usage-credit signals stop the current CLI process and block the batch. The one exception, approved by the owner on 2026-12-07, is a weekly-limit warning below 90% with no credits in use and every other limit clear.

A batch stopped by a plan-limit warning before any reply can be released once, with the owner's approval, through an isolated recovery stage. Batch-0011 used this, then a second stage with one approved citation fix. Batch-0017 stopped on its first launch and restarted the same way. The warned launch keeps counting as a launch (and as a repair if it was one), its usage stays a lower bound, and every cap is unchanged.

The attempt journal accounts for every reserved request, including targeted repairs, review, failed replies and interrupted calls. A unique terminal usage receipt with all four counters is authoritative even when the output is rejected. For incomplete receipts, the controller counts the visible lower bound once per assistant turn and marks the attempt unknown. A failed preflight or confirmed failure to start the subprocess contributes zero usage. The status includes confirmed and uncertain launch counts. Attempts still count toward the launch and repair caps when invocation is uncertain.

The status shows uncached input, cache creation, cache reads and output separately. Duration sums the CLI-reported execution time where available and uses recorded local subprocess elapsed time otherwise. It reports API duration separately and counts requests missing each duration. Tokens per completed page divides observed usage across all attempts by the number of distinct accepted extraction checkpoints. It is blank before the first checkpoint and does not indicate gate approval. Token warnings start at 80% of the local ceiling. Launch and repair warnings start with one slot left. These counters describe local evidence and limits. Claude subscription consumption and remaining allowance depend on the provider.

Create an empty `STOP` file in the batch directory or press Ctrl+C to stop. On a controlled interruption the controller terminates the CLI, releases the workspace lock and preserves the attempt journal. Restarting reuses completed replies and requests only unfinished pages. If the latest request had no recorded exit, inspect its raw logs, verify that its CLI process has ended and check account usage. After removing `STOP`, use `--resume-uncertain` only when you explicitly accept that the interrupted request may already have consumed part of the subscription allowance. It still counts against the launch cap. A completed response that fails the transport, format or quality checks goes to quarantine for review.

## Review outputs

Each batch has a private directory under `08_Tools/extraction/controller-runs/`. Its inventory, proposal registry, review, gate report and overlay stay there. A blocked batch records its issue in `quarantine/blocked.json` and keeps its evidence for inspection. The original model stream and stderr are local and may contain textbook material. Keep the run directory out of Git.

An item that cites only a neighboring page is a build problem. The existing targeted repair must cite its own page or drop it.

The reader is told to propose only relationships the page states, not its own inferences.

Withdrawing an item can bring another into the review sample. Recovery then asks only for that item's verdict, if the owner approved it by ID and a launch remains.

Withdrawing a relationship never renumbers the others on its page, so saved verdicts stay with the right IDs.

Every candidate relationship gets its own verdict, shown with the evidence items it cites. These verdicts are gated apart from items, so they cannot dilute the 5% item threshold. A relationship judged wrong is quarantined, and a second high-severity one fails the batch. Review groups hold eight verdicts and grow to at most twelve only when the remaining launches could not cover the review otherwise.

The scan review uses the same model family in a fresh CLI session. The existing serious-error and omission thresholds apply. Completed output is pending editorial review. Registry changes stay provisional, and the quarantine overlay includes errors and relationships grounded in affected items. The controller never invokes publication, ingestion, merge or deployment.

### TGEO-932 checkpoint recovery

The one-shot batch-0002 recovery stages the six original extraction blocks, both attempt journals, the reviewed offline patch and the existing ID ledger in a separate ignored directory. `prepare-recovery batch-0002` is offline. It verifies the original hashes, frozen inputs and 86,203-token baseline, then reproduces the checked offline candidate. The local approval binds the staged plan and the current controller code. Recovery rechecks these inputs before reserving the one-shot start. The original batch, quarantine and attempt records remain intact.

Recovery never launches extraction. It uses the last repair slot only if structural validation isolates a repair to exactly one page. It always requires the independent scan review and the original final quality gate. A scan-review failure leaves the proposal quarantined. The original and recovery STOP files both halt the approved run. Use `status batch-0002 --recover` for cumulative usage and review state.

### TGEO-935 review-only recovery

TGEO-935's review ended normally after six successful scan reads. The saved prompt and response show a required set of 23 verdicts and only one returned verdict. The review-only stage preserves that high-severity finding, the two original attempts, and all 27 items, eight relationships and six extraction checkpoints. It checks the original files, prompt fingerprint and review IDs before allowing a fresh recovery request.

The controller lists the exact outstanding IDs at the start of each grouped review packet. It requests up to eight IDs per launch, retains other items on the selected pages as omission-check context, and repeats only missing IDs. A missing-verdict retry counts toward the existing repair cap. Extra, duplicate or malformed verdicts do not pass. The original quality gate runs on the combined verdicts. The scan review checks fidelity to the source. Claims still require separate editorial and scientific admission.

### TGEO-937 single-item recovery

Batch-0004 spent all six launches and both repairs, then failed the gate with two high-severity findings in 18 verdicts. `prepare-recovery batch-0004` is offline. It checks every original file against the offline reconciliation, replays the saved extraction and repairs, applies the correction patch and requires the exact reconciled candidate. Verdicts on unchanged items carry over by item ID. The misattributed figure is withdrawn from this candidate. The owner approved one launch beyond the cap, so the recovery requests one fresh verdict on `HUM-02-p0010-x006`. The thresholds are unchanged, and all other batches keep the six-launch cap.

### Batch-0005 offline-correction recovery

Batch-0005 spent both repairs because each corrected relationship was added beside the invalid one. The merge now treats a repair as a replacement only when the endpoints and evidence match, the old type is invalid, the new type is valid, and there is exactly one candidate on each side. It logs the original and replacement as `relation_superseded_by_retry`. Anything ambiguous stays a build problem.

`prepare-recovery batch-0005` uses the TGEO-937 staging checks. It withdraws `HUM-02-p0023-x001` and `HUM-02-p0028-x006`, which scans place on p0022 and p0029. No extraction or model repair is allowed. The three remaining launches review the candidate in groups of up to seven, and the launch, repair and quality limits are unchanged.

### Batch-0007 saved-reply recovery

Batch-0007's extraction reply framed all six pages but had four figure records with a missing field, so the format check rejected it. The owner approved recovery from that reply. `prepare-recovery batch-0007` is offline and accepts only that defect. The original receipt and quarantine stay in place, and the staged copy carries forward the launch and tokens already used. The bad records go through the normal targeted repair, then the usual validator, review and gate. The strict format check is unchanged for new replies.

## GitHub coordination

The [coordination worker](COORDINATION.md) uses the existing TGEO-MSG inbox for one locally authorized request. Its synthetic route reads existing controller status. Its live route calls the same six-page controller entry point using a locally approved plan and usage-credit confirmation.

