"""Run one bounded six-page rollout batch with Claude Code and local validation."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import signal
import shutil
import sys
import time

import claude_cli
from claude_cli import StopRun
import extract
import pipeline
import registry as reg
import rollout
import telemetry
import transcript

HERE = Path(__file__).resolve().parent
RUNS = HERE / "controller-runs"
VERSION = 1
BATCH = "cli-six"
MAX_CALLS = 6
MAX_REPAIRS = 2
RECOVERY_ORIGINS = {"batch-0002": "TGEO-932", "batch-0003": "TGEO-935", "batch-0004": "TGEO-937",
                    "batch-0005": "owner-batch-0005", "batch-0007": "owner-batch-0007",
                    "batch-0009": "owner-batch-0009", "batch-0010": "owner-batch-0010", "batch-0011": "owner-batch-0011",
                    "batch-0014": "owner-batch-0014", "batch-0017": "owner-batch-0017",
                    "batch-0019": "owner-batch-0019", "batch-0020": "owner-batch-0020"}
# Observed tokens, repairs and launches each recovery must carry forward.
RECOVERY_BUDGET = {"batch-0002": (86203, 1, 2), "batch-0003": (74819, 0, 2), "batch-0004": (131868, 2, 6),
                   "batch-0005": (79258, 2, 3), "batch-0007": (53018, 0, 1), "batch-0009": (130257, 1, 5),
                   "batch-0010": (113121, 1, 5), "batch-0011": (84514, 2, 3), "batch-0014": (124757, 1, 5),
                   "batch-0017": (15848, 0, 1), "batch-0019": (111182, 1, 5),
                   "batch-0020": (124308, 1, 6)}
# The owner approved one launch beyond the cap, for the fresh verdict on this corrected item only (2026-12-07).
EXTRA_LAUNCH_ITEM = "HUM-02-p0010-x006"
# Recoveries that apply reviewed offline corrections: the stop they answer and the only pages they may touch.
OFFLINE_CORRECTIONS = {"batch-0004": ("quality-gate", ["HUM-02-p0007", "HUM-02-p0010"]),
                       "batch-0005": ("build", ["HUM-02-p0023", "HUM-02-p0028"]),
                       "batch-0009": ("quality-gate", ["HUM-02-p0063", "HUM-02-p0065"]),
                       "batch-0010": ("quality-gate", ["HUM-02-p0083", "HUM-02-p0086", "HUM-02-p0087"]),
                       "batch-0014": ("quality-gate", ["HUM-03-p0021", "HUM-03-p0022"]),
                       "batch-0019": ("quality-gate", ["HUM-03-p0074"]),
                       "batch-0020": ("quality-gate", ["HUM-04-p0002", "HUM-04-p0003", "HUM-04-p0004", "HUM-04-p0006"])}
# Corrections after a finished review: saved verdicts carry over, with a fresh verdict only for the item named (if any).
CARRIED_REVIEW = {"TGEO-937": EXTRA_LAUNCH_ITEM, "owner-batch-0009": None, "owner-batch-0010": None, "owner-batch-0014": None,
                  "owner-batch-0019": "HUM-03-p0074-x003", "owner-batch-0020": None}
# A first launch stopped by a plan-limit warning before any reply, restarted with that launch still counted.
RESTARTED = "owner-batch-0017"
TOKEN_LIMIT = 250_000
TIMEOUT = 480


atomic = extract.write


@contextmanager
def exclusive(root):
    """Operating-system lock is released on process exit, including a hard interruption."""
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".lock").open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise StopRun("Another extraction controller owns this workspace") from None
        yield


def source_fingerprint():
    return pipeline.digest({"core": extract.core(), "audit": extract.audit_index(),
                            "code": {name: extract.sha((HERE / name).read_bytes()) for name in
                                     ("controller.py", "claude_cli.py", "extract.py", "pipeline.py",
                                      "registry.py", "rollout.py", "telemetry.py", "transcript.py")},
                            "quarantine": {path.name: extract.sha(path.read_bytes()) for path in
                                           (HERE / "quarantine" / "concern-triage.json",
                                            HERE / "pilot2" / "verification-queue.json",
                                            HERE / "pilot2" / "relationship-reconciliation.json")}})


def frozen_inputs(out):
    paths = [out / "selection.json", out / "registry-seed.json",
             out / "packets" / f"{BATCH}.txt", out / "packets" / f"{BATCH}.map.json",
             *(out / "transcripts").glob("*.json"), *(out / "work" / "images").glob("*.jpg")]
    return {p.relative_to(out).as_posix(): extract.sha(p.read_bytes()) for p in sorted(paths)}


def completed_checkpoint(path):
    if rollout.read_optional(path / "complete.json", {}).get("pass") is True:
        return path
    if path.name in RECOVERY_ORIGINS:
        staged = path / "recovery"
        plan = rollout.read_optional(staged / "plan.json", {})
        recovery = plan.get("recovery", {})
        result = rollout.read_optional(staged / "complete.json", {})
        if (recovery.get("origin_request") == RECOVERY_ORIGINS[path.name] and recovery.get("originals")
                and result.get("pass") is True and result.get("state") == "pending_editorial_review"
                and result.get("gate", {}).get("pass") is True
                and result.get("usage", {}).get("pages_complete") == sorted(plan["pages"])
                and not (staged / "quarantine" / "blocked.json").exists()
                and file_hashes(path, recovery["originals"]) == recovery["originals"]):
            return staged
    raise StopRun(f"Finish or review the stop in {path.name} before planning another batch")


def selection(out, first_page=None):
    previous = sorted(p for p in RUNS.glob("batch-*") if p.is_dir() and p != out)
    checkpoints = [completed_checkpoint(path) for path in previous]
    used = set()
    for folder in [HERE / "pilot", HERE / "pilot2", *sorted(HERE.glob("rollout[0-9]*")), *previous]:
        used.update(row["page_id"] for row in extract.load(folder / "selection.json")["pages"])
    rows = extract.ledger()
    chosen = rollout.windows(rows, used)
    if first_page is not None:
        chosen = [group for group in chosen if group[0] == first_page]
    if not chosen:
        raise StopRun("No unread six-page content window is available")
    group = chosen[0]
    available = {r["page_id"] for r in rows}
    context = [p for p in (pipeline.neighbour(group[0], -1), pipeline.neighbour(group[-1], 1)) if p in available]
    pages = []
    for page in group:
        _, features = pipeline.scored(page)
        kind = pipeline.complexity(features)
        pages.append({"page_id": page, "stratum": BATCH, "mode": "new", "complexity": kind,
                      "features": features, "image_reasons": ["controller_scan"]})
    plan = {"run": out.name, "seed": "claude-cli", "audit_snapshot": extract.AUDIT_SNAPSHOT,
            "merge_version": transcript.VERSION, "packet_version": pipeline.PACKET_VERSION,
            "image_width": pipeline.IMAGE_WIDTH, "context_lines": pipeline.CONTEXT_LINES,
            "retrieval_limit": pipeline.RETRIEVAL_LIMIT, "reader": {"model": "sonnet", "interface": "claude-code"},
            "pages": pages, "context_pages": context,
            "batches": [{"id": BATCH, "pages": group, "context": context,
                         "complexity": {p["page_id"]: p["complexity"] for p in pages}}]}
    previous_registry = checkpoints[-1] / "registry.json" if checkpoints else reg.PATH
    return plan, previous_registry


def prepare(out, token_limit, first_page=None):
    if (out / "plan.json").exists():
        raise StopRun("This batch is already planned")
    if (out / "attempts").exists():
        raise StopRun("A prepared batch with an attempt cannot be replanned")
    before = source_fingerprint()
    plan, registry = selection(out, first_page)
    atomic(out / "selection.json", plan)
    atomic(out / "registry-seed.json", extract.load(registry))
    pipeline.make_transcripts(out, [p["page_id"] for p in plan["pages"]] + plan["context_pages"])
    pipeline.packets(out, registry_path=out / "registry-seed.json")
    if source_fingerprint() != before:
        raise StopRun("Atlas source inputs changed while preparing the batch")
    return {"version": VERSION, "source": before, "frozen": frozen_inputs(out),
            "pages": plan["batches"][0]["pages"], "token_limit": token_limit}


def packet_prompt(out, pages, stage):
    path = out / "packets" / f"{BATCH}.txt"
    full = path.read_text(encoding="utf-8")
    images = {out / "work" / "images" / f"{p}.jpg" for p in pages}
    if stage == "extract":
        lines, ranges = full.splitlines(), pipeline.page_ranges(full)
        indices = list(range(1, min(first for first, _ in ranges.values())))
        for page in pages:
            first, last = ranges[page]
            indices.extend(range(first, last + 1))
        numbered = "\n".join(f"{n}: {lines[n - 1]}" for n in indices)
        data = ("Apply the protocol below. Extract exactly these pages. Cite the explicit line numbers "
                "provided by Python, including in context lines. Complete each page before starting the next.\n\n" + numbered)
    elif stage == "retry":
        data = (out / "packets" / f"{BATCH}.retry-input.txt").read_text(encoding="utf-8")
    else:
        data = (out / "review" / f"{BATCH}.txt").read_text(encoding="utf-8")
    listing = "\n".join(f"- {p}" for p in sorted(images))
    return f"Read each of these scan files once with Read:\n{listing}\n\n{data}", images


def reader_records(text, expected, partial=False):
    """Check page framing before using the original compact-record parser."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    starts = [line.split("|", 2)[1] for line in lines if line.startswith("P|")]
    if len(starts) != len(set(starts)) or not set(starts) <= set(expected):
        raise StopRun("Reader returned duplicate or out-of-scope pages")
    if any(line.startswith(("#", chr(96))) for line in lines):
        raise StopRun("Reader returned commentary in place of compact records")
    if partial:
        # Preserve completed pages if a reply ends before its final E record.
        end = max((i for i, line in enumerate(lines) if line.startswith("E|")), default=-1)
        lines = lines[:end + 1]
    pages, malformed = pipeline.parse("\n".join(lines))
    ends = sum(line.startswith("E|") for line in lines)
    if not pages or malformed or ends != len(pages) or not all(p["complete"] for p in pages.values()):
        raise StopRun("Reader reply contains malformed page records or no complete page")
    if not partial and set(pages) != set(expected):
        raise StopRun("Targeted retry did not return exactly its requested pages")
    return "\n".join(lines) + "\n", list(pages)


class ReviewFormat(StopRun):
    """An otherwise successful review returned invalid verdict records."""


def review_lines(text, pages, expected):
    found = rollout.parse_review(text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    verdict_lines = [line for line in lines if line.startswith(("OK|", "ERR|"))]
    if (not lines or lines[-1] != "E|review" or lines.count("E|review") != 1
            or any(line.startswith(("#", chr(96))) for line in lines) or found["malformed"]
            or len(verdict_lines) != len(found["verdicts"]) or not set(found["verdicts"]) <= expected
            or any(not e["problem"] for e in found["misses"])
            or any(e and not e["problem"] for e in found["verdicts"].values())
            or any(e["page_id"] not in pages for e in found["misses"])):
        raise ReviewFormat("Review reply is incomplete or contains duplicate or out-of-scope verdicts")
    return {int(line.split("|")[1]): line for line in verdict_lines}, [
        line for line in lines if line.startswith("MISS|")]


def check_review(text, pages, mapping):
    expected = set(map(int, mapping["items"]))
    verdicts, _ = review_lines(text, pages, expected)
    if verdicts.keys() != expected:
        raise ReviewFormat("Review reply is incomplete or contains duplicate or out-of-scope verdicts")


def scoped_review(out, ids):
    """Use one stable verdict ID per item and all inventory context on the selected pages."""
    content = (out / "review" / f"{BATCH}.txt").read_text(encoding="utf-8")
    rules, *sections = content.split("=== PAGE ")
    pages, blocks = [], []
    for section in sections:
        header, *lines = section.splitlines()
        marked = {int(m[1]) for line in lines if (m := re.match(r"^\*(\d+) ", line))}
        if not marked.intersection(ids):
            continue
        pages.append(header.split()[0])
        reduced = []
        keep_details = False
        for line in lines:
            item = re.match(r"^\*(\d+) (.*)", line)
            if item:
                keep_details = int(item[1]) in ids
                reduced.append(line if keep_details else "- " + item[2].split(" || wording:")[0])
            elif not line.startswith("   ") or keep_details:
                reduced.append(line)
        blocks.extend(["=== PAGE " + header, *reduced])
    checklist = ", ".join(map(str, ids))
    prefix = (f"Required verdict IDs ({len(ids)}): {checklist}. Return one explicit OK or ERR for each. "
              "Correct items still require OK. Check the complete list before E|review.\n\n")
    images = {out / "work" / "images" / f"{page}.jpg" for page in pages}
    listing = "\n".join(f"- {path}" for path in sorted(images))
    return f"Read each of these scan files once with Read:\n{listing}\n\n{prefix}{rules}" + "\n".join(blocks) + "\n", pages, images


def attempts(out):
    return sorted(p for p in (out / "attempts").glob("[0-9][0-9]") if (p / "request.json").exists())


def receipt(folder):
    return rollout.read_optional(folder / "receipt.json", {})


def launch_max(plan):
    return MAX_CALLS + (plan.get("recovery", {}).get("origin_request") == "TGEO-937")


def attempt_usage(folder, row):
    request = extract.load(folder / "request.json")
    execution = rollout.read_optional(folder / "execution.json", {})
    end = rollout.read_optional(folder / "exit.json", {})
    stream = folder / "stdout.jsonl"
    if stream.is_file():
        accounting = telemetry.observe(telemetry.events(stream))
    else:
        usage = telemetry.usage_fields(row.get("usage"))
        accounting = {"usage": usage, "usage_known": row.get("usage_known") is True
                      and len(usage) == len(telemetry.FIELDS), "model_activity": bool(usage),
                      "rate_limits": row.get("rate_limits", []),
                      **{key: row[key] for key in ("duration_ms", "duration_api_ms")
                         if telemetry.nonnegative(row.get(key))}}
    known = accounting["usage_known"] or (execution.get("model_started") is False
                                         and not accounting["model_activity"])
    duration = accounting.get("duration_ms", end.get("elapsed_ms", execution.get("elapsed_ms")))
    return {"attempt": int(folder.name), "stage": request["stage"],
            "usage": {field: accounting["usage"].get(field, 0) for field in telemetry.FIELDS},
            "usage_known": known, "duration_ms": duration, "api_duration_ms": accounting.get("duration_api_ms"),
            "rate_limits": accounting["rate_limits"],
            "model_started": (True if end or accounting["model_activity"]
                              else execution.get("model_started"))}


def status(out):
    paths = attempts(out)
    rows = [receipt(folder) for folder in paths]
    accounting = [attempt_usage(folder, row) for folder, row in zip(paths, rows)]
    usage = {field: sum(row["usage"][field] for row in accounting) for field in telemetry.FIELDS}
    tokens = sum(usage.values())
    repairs = sum(extract.load(folder / "request.json").get("review_retry") is True
                  or row["stage"] == "retry" for folder, row in zip(paths, accounting))
    plan = rollout.read_optional(out / "plan.json", {})
    cap = plan.get("token_limit", TOKEN_LIMIT)
    unknown = sum(not row["usage_known"] for row in accounting)
    completed = {p for row in rows if row.get("stage") == "extract" and not row.get("problem")
                 for p in row.get("pages_complete", [])}
    unknown_duration = sum(row["duration_ms"] is None for row in accounting)
    return {"attempts": len(paths), "request_count": len(paths), "usage": usage, "tokens": tokens,
            "unknown_usage_attempts": unknown, "usage_state": ("partial" if tokens else "unknown") if unknown else "confirmed",
            "confirmed_launches": sum(row["model_started"] is True for row in accounting),
            "unknown_launch_attempts": sum(row["model_started"] is None for row in accounting),
            "duration_ms": sum(row["duration_ms"] or 0 for row in accounting),
            "api_duration_ms": sum(row["api_duration_ms"] or 0 for row in accounting),
            "unknown_duration_attempts": unknown_duration,
            "unknown_api_duration_attempts": sum(row["api_duration_ms"] is None and row["model_started"] is not False
                                                 for row in accounting),
            "tokens_per_completed_page": tokens / len(completed) if completed else None,
            "attempt_usage": accounting,
            "limits": {"tokens": telemetry.threshold(tokens, cap), "token_ceiling": cap,
                       "launches": telemetry.threshold(len(paths), launch_max(plan), launch_max(plan) - 1),
                       "launch_max": launch_max(plan),
                       "repairs": telemetry.threshold(repairs, MAX_REPAIRS, MAX_REPAIRS - 1), "repair_max": MAX_REPAIRS,
                       "repairs_reserved": repairs},
            "pages_complete": sorted(completed), "complete": (out / "complete.json").exists(),
            "stage": rollout.read_optional(out / "complete.json", {}).get("state", "pending"),
            "rate_limits": [event for row in accounting for event in row["rate_limits"]]}


class Runner:
    def __init__(self, out, plan, cli, credits_off, resume_uncertain):
        self.out, self.plan, self.cli = out, plan, cli
        self.credits_off, self.resume_uncertain = credits_off, resume_uncertain

    def stopped(self):
        return (self.out / "STOP").exists() or ("recovery" in self.plan and (self.out.parent / "STOP").exists())

    def settle(self, folder):
        saved = receipt(folder)
        if saved:
            return saved
        request = extract.load(folder / "request.json")
        ended = folder / "exit.json"
        if not ended.exists():
            if rollout.read_optional(folder / "execution.json", {}).get("model_started") is False:
                return {"stage": request["stage"], "problem": "Claude model subprocess could not start"}
            if not self.resume_uncertain or not self.credits_off:
                raise StopRun("An interrupted request has unknown usage. Inspect the attempt before explicitly resuming it")
            self.resume_uncertain = False
            if any(claude_cli.limit_problem(event) for event in telemetry.events(folder / "stdout.jsonl")):
                raise StopRun("Interrupted request reported a plan limit or use of credits")
            row = {"stage": request["stage"], "interrupted": True}
        else:
            try:
                row = claude_cli.inspect_stream((folder / "stdout.jsonl").read_text(encoding="utf-8"),
                                               extract.load(ended)["code"],
                                               {Path(p) for p in request["images"]})
                if not row["problem"] and request["stage"] in ("extract", "retry"):
                    try:
                        records, pages = reader_records(row["text"], request["pages"], request["stage"] == "extract")
                        row.update(records=records, pages_complete=pages)
                    except StopRun as exc:
                        row["problem"] = str(exc)
                if request["stage"] != "review" or row["problem"]:
                    del row["text"]
            except (OSError, ValueError, KeyError, TypeError, AttributeError, StopRun):
                row = {"problem": "Claude stream was incomplete or malformed"}
            row.update(stage=request["stage"])
        atomic(folder / "receipt.json", row)
        return row

    def call(self, stage, pages, *, review_ids=None, review_retry=False):
        out = self.out
        current = status(out)
        if self.stopped():
            raise StopRun("STOP file present")
        if current["attempts"] >= launch_max(self.plan) or current["tokens"] >= self.plan["token_limit"]:
            raise StopRun("Batch call or observed token limit reached")
        if (stage == "retry" or review_retry) and current["limits"]["repairs_reserved"] >= MAX_REPAIRS:
            self.quarantine("build", "Batch repair limit reached", None)
        if not self.credits_off:
            raise StopRun("Verify usage credits are off in Claude Settings > Usage before authorizing calls")
        self.cli.auth(extract.ROOT, out)
        if review_ids is None:
            prompt, images = packet_prompt(out, pages, stage)
        else:
            prompt, pages, images = scoped_review(out, review_ids)
        if self.stopped():
            raise StopRun("STOP file present")
        folder = out / "attempts" / f"{current['attempts'] + 1:02d}"
        request = {"stage": stage, "pages": pages, "images": [str(p) for p in sorted(images)],
                   "prompt_sha256": extract.sha(prompt.encode("utf-8"))}
        if review_ids is not None:
            request.update(review_ids=review_ids, review_retry=review_retry)
        atomic(folder / "request.json", request)
        started = time.monotonic()
        try:
            code = self.cli.run(out, prompt, folder / "stdout.jsonl", folder / "stderr.txt",
                                TIMEOUT, 2 * len(images) + 2)
        except claude_cli.LaunchNotStarted:
            atomic(folder / "execution.json", {"model_started": False, "elapsed_ms": round(
                (time.monotonic() - started) * 1000)})
            return self.settle(folder)
        except (subprocess.TimeoutExpired, KeyboardInterrupt, OSError, StopRun):
            atomic(folder / "execution.json", {"elapsed_ms": round((time.monotonic() - started) * 1000)})
            raise StopRun("Claude request interrupted; usage and log preserved for inspection") from None
        atomic(folder / "exit.json", {"code": code, "elapsed_ms": round((time.monotonic() - started) * 1000)})
        return self.settle(folder)

    def grouped_review(self, pages, mapping, size=None):
        expected = set(map(int, mapping["items"]))
        verdicts, misses = {}, {}
        requested = set()

        def ingest(row, ids, scope):
            lines, omissions = review_lines(row["text"], scope, ids)
            if verdicts.keys() & lines.keys():
                raise ReviewFormat("Duplicate scientific review verdict across requests")
            verdicts.update(lines)
            misses.update(dict.fromkeys(omissions))
            requested.update(ids)

        for folder in attempts(self.out):
            row = receipt(folder)
            if row.get("stage") == "review" and not row.get("interrupted"):
                request = extract.load(folder / "request.json")
                ids = set(request.get("review_ids", expected)) & expected
                ingest(row, ids, request["pages"])
                if "review_ids" not in request:
                    requested.intersection_update(verdicts)

        def ask(ids, retry):
            row = self.call("review", pages, review_ids=ids, review_retry=retry)
            folder = attempts(self.out)[-1]
            self.require_acceptable(row, folder)
            ingest(row, set(ids), extract.load(folder / "request.json")["pages"])

        pending = sorted(expected - requested)
        # Groups grow past eight only when the remaining launches could not cover the review otherwise.
        left = max(launch_max(self.plan) - status(self.out)["attempts"], 1)
        size = size or min(max(8, -(-len(pending) // left)), 12)
        for start in range(0, len(pending), size):
            ask(pending[start:start + size], False)
        while expected - verdicts.keys():
            ask(sorted(expected - verdicts.keys())[:size], True)
        return "\n".join([*(verdicts[n] for n in sorted(verdicts)), *misses, "E|review", ""])

    def item_review(self, mapping):
        """Carry each saved verdict to its unchanged item and ask only for the corrected or newly sampled one, if there is one."""
        target = CARRIED_REVIEW[self.plan["recovery"]["origin_request"]]
        saved = extract.load(self.out / "original-review" / "map.json")["items"]
        lines, misses = review_lines((self.out / "original-review" / "out.txt").read_text(encoding="utf-8"),
                                     self.plan["pages"], set(map(int, saved)))
        old = {item: lines[int(n)].split("|", 2) for n, item in saved.items()}
        numbers = {item: int(n) for n, item in mapping["items"].items()}
        if (target and target not in numbers or not set(numbers) - {target} <= set(old)
                or set(old) - set(numbers) != set(self.plan["recovery"]["withdrawn"])):
            self.quarantine("recovery", "Corrected review scope differs from the saved verdicts", None)
        wanted, fresh, more = numbers.get(target), {}, []
        if target:
            folders = attempts(self.out)[self.plan["recovery"]["attempts"]:]
            if not folders:
                row = self.call("review", self.plan["pages"], review_ids=[wanted])
                folders = attempts(self.out)[-1:]
                self.require_acceptable(row, folders[0])
            fresh, more = review_lines(receipt(folders[0])["text"],
                                       extract.load(folders[0] / "request.json")["pages"], {wanted})
        verdicts = {n: "|".join([old[item][0], str(n), *old[item][2:]]) for item, n in numbers.items() if n != wanted}
        verdicts.update(fresh)
        return "\n".join([*(verdicts[n] for n in sorted(verdicts)), *dict.fromkeys([*misses, *more]), "E|review", ""])

    def execute(self):
        out = self.out
        if self.stopped():
            raise StopRun("STOP file present")
        wanted = self.plan["pages"]
        recovery = self.plan.get("recovery")
        inherited = recovery["attempts"] if recovery else 0
        for folder in attempts(out)[inherited:]:
            self.require_acceptable(self.settle(folder), folder)
        while True:
            records = [receipt(folder) for folder in attempts(out)]
            remaining = [p for p in wanted if p not in status(out)["pages_complete"]]
            if not remaining:
                break
            if recovery and recovery["origin_request"] != RESTARTED:
                self.quarantine("recovery", "Recovery requires all original extraction checkpoints", None)
            row = self.call("extract", remaining)
            self.require_acceptable(row, attempts(out)[-1])
        primary = out / "reader" / f"{BATCH}.txt"
        atomic(primary, "".join(r["records"] for r in records if r["stage"] == "extract" and "records" in r))
        retries = [r for r in records if r["stage"] == "retry" and "records" in r]
        origin = recovery.get("origin_request") if recovery else None
        item_only = origin in CARRIED_REVIEW
        corrected = origin in {RECOVERY_ORIGINS[name] for name in OFFLINE_CORRECTIONS}
        review_only = origin == "TGEO-935" or corrected
        saved_reply = origin == "owner-batch-0007"
        released = origin == "owner-batch-0011"
        restarted = origin == RESTARTED
        if corrected or released:
            retries.append({"records": (out / "reconciled.txt").read_text(encoding="utf-8")})
        elif recovery and not review_only and not saved_reply and not restarted:
            retries.insert(0, {"records": (out / "reconciled.txt").read_text(encoding="utf-8")})
        for number, row in enumerate(retries, 1):
            atomic(pipeline.round_path(out, BATCH, "retry", number), row["records"])
        registry = out / "registry.json"
        if not registry.exists():
            atomic(registry, extract.load(out / "registry-seed.json"))
        built = pipeline.build(out, registry)
        if review_only and file_hashes(out, recovery["candidate"]) != recovery["candidate"]:
            self.quarantine("recovery", "Saved extraction candidates did not rebuild identically", None)
        while built["problems"]:
            problems = extract.load(out / "build-problems.json")
            retry_pages = sorted({row["page"] for row in problems if row["page"]})
            if (review_only or not retry_pages or any(row["page"] not in wanted for row in problems)
                    or recovery and not saved_reply and not released and not restarted and len(retry_pages) != 1):
                self.quarantine("build", "Unresolved extraction validation problems", problems)
            pipeline.retry_packet(out, BATCH)
            row = self.call("retry", retry_pages)
            self.require_acceptable(row, attempts(out)[-1])
            retries.append(row)
            atomic(pipeline.round_path(out, BATCH, "retry", len(retries)), row["records"])
            built = pipeline.build(out, registry)
        items = extract.load(out / "inventory.json")
        if built["pending_pages"] or {i["page_id"] for i in items} != set(wanted):
            self.quarantine("coverage", "Extraction has missing, empty or duplicate content pages", built)
        # Validate before calling the reviewer. The rollout gate also checks rebuild reproducibility.
        result = {key: extract.load(out / (name + ".json")) for key, name in
                  (("inventory", "inventory"), ("relationships", "relationships"),
                   ("coverage", "page-coverage"), ("problems", "build-problems"))}
        errors, _ = pipeline.check(extract.load(out / "selection.json"), extract.core(), reg.load(registry), result)
        if errors:
            self.quarantine("validator", "Inventory failed the extraction validator", errors)
        rollout.review(out, BATCH, images=False, registry_path=registry)
        mapping = extract.load(out / "review" / f"{BATCH}.map.json")
        if review_only and not corrected and file_hashes(out, [f"review/{BATCH}.map.json"]) != {
                f"review/{BATCH}.map.json": recovery["originals"][f"review/{BATCH}.map.json"]}:
            self.quarantine("recovery", "Scientific review IDs no longer match the original scope", None)
        try:
            if item_only:
                review = self.item_review(mapping)
            elif review_only or len(mapping["items"]) > 8:
                review = self.grouped_review(wanted, mapping, 7 if corrected else None)
            else:
                prior = next((folder for folder in reversed(attempts(out)) if
                              receipt(folder).get("stage") == "review" and not receipt(folder).get("interrupted")), None)
                if prior is None:
                    row = self.call("review", wanted)
                    prior = attempts(out)[-1]
                    self.require_acceptable(row, prior)
                review = receipt(prior)["text"]
            check_review(review, wanted, mapping)
        except ReviewFormat as exc:
            self.quarantine("review-format", str(exc), None)
        atomic(out / "review" / f"{BATCH}.out.txt", review)
        overlay = rollout.overlay(extract.load(HERE / "pilot2" / "verification-queue.json"),
                                  extract.load(HERE / "quarantine" / "concern-triage.json"),
                                  [(out.name, items, result["relationships"], rollout.review_findings(out / "review"))],
                                  extract.load(HERE / "pilot2" / "relationship-reconciliation.json")["decisions"])
        atomic(out / "quarantine" / "overlay.json", overlay)
        gate = rollout.gate(out, BATCH, registry, require_smoke_resume=False)
        if not gate["pass"]:
            self.quarantine("quality-gate", "Rollout quality gate failed", gate)
        if recovery:
            accounted = status(out)
            if (accounted["tokens"] > self.plan["token_limit"]
                    or accounted["unknown_usage_attempts"] > recovery.get("released_limit", 0)):
                self.quarantine("recovery", "Recovered batch has over-ceiling or unknown token usage", None)
        atomic(out / "complete.json", {"pass": True, "state": "pending_editorial_review",
                                       "gate": gate, "usage": status(out), "inventory": built})
        return extract.load(out / "complete.json")

    def require_acceptable(self, row, folder):
        if row.get("problem"):
            self.quarantine("attempt", row["problem"], folder.name)

    def quarantine(self, category, reason, details):
        atomic(self.out / "quarantine" / "blocked.json", {"category": category, "reason": reason, "details": details})
        raise StopRun(reason)


def archived_files(out):
    files = [p for folder in attempts(out)[:2] for p in folder.iterdir() if p.is_file()]
    return sorted(p.relative_to(out).as_posix() for p in files)


def file_hashes(out, names):
    return {name: extract.sha((out / name).read_bytes()) for name in names}


def prepare_recovery(original):
    """Stage the reviewed TGEO-932 checkpoint in an isolated, one-shot directory."""
    out = original / "recovery"
    if original.name not in RECOVERY_ORIGINS or out.exists() or (original / "STOP").exists():
        raise StopRun("The recovery stage is unavailable")
    if original.name == "batch-0003":
        return prepare_review_recovery(original, out)
    if original.name == "batch-0007":
        return prepare_saved_reply_recovery(original, out)
    if original.name == "batch-0011":
        return prepare_released_recovery(original, out)
    if RECOVERY_ORIGINS[original.name] == RESTARTED:
        return prepare_restarted_recovery(original, out)
    if original.name in OFFLINE_CORRECTIONS:
        return prepare_corrected_recovery(original, out)
    old = extract.load(original / "plan.json")
    report = extract.load(original / "offline-reconciliation" / "report.json")
    patch_path = original / "offline-reconciliation" / "proposed-reader-patch.txt"
    archived = archived_files(original)
    baseline = status(original)
    if (report["request"] != "TGEO-932" or report["validator_errors"] or baseline["complete"]
            or baseline["attempts"] != 2 or baseline["confirmed_launches"] != 2
            or baseline["unknown_usage_attempts"] or baseline["tokens"] != 86203
            or baseline["limits"]["repairs_reserved"] != 1 or baseline["pages_complete"] != sorted(old["pages"])
            or old["token_limit"] != TOKEN_LIMIT or old["frozen"] != frozen_inputs(original)
            or not (original / "quarantine" / "blocked.json").is_file()):
        raise StopRun("Original recovery evidence or budget differs from TGEO-932")
    extra = ["registry.json", "id-ledger.json", "quarantine/blocked.json", "plan.json", *archived]
    originals = file_hashes(original, [*old["frozen"], *extra])
    recorded = {name.replace("\\", "/"): digest for name, digest in report["original_sha256"].items()}
    if any(recorded.get(name) != digest for name, digest in originals.items()):
        raise StopRun("Original recovery evidence no longer matches the offline reconciliation")
    text = patch_path.read_text(encoding="utf-8")
    scoped, malformed = pipeline.parse(text)
    if not scoped or malformed:
        raise StopRun("Recovery patch is malformed")
    reader_records(text, sorted(scoped))
    if not set(scoped) <= set(old["pages"]):
        raise StopRun("Recovery patch is out of scope")
    source = source_fingerprint()
    out.mkdir()
    for name in [*old["frozen"], "registry.json", "id-ledger.json", *archived]:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, out / name)
    shutil.copy2(patch_path, out / "reconciled.txt")
    atomic(out / "reader" / f"{BATCH}.txt", receipt(out / "attempts" / "01")["records"])
    atomic(pipeline.round_path(out, BATCH, "retry", 1), text)
    built = pipeline.build(out, out / "registry.json")
    result = {key: extract.load(out / (name + ".json")) for key, name in
              (("inventory", "inventory"), ("relationships", "relationships"),
               ("coverage", "page-coverage"), ("problems", "build-problems"))}
    errors, _ = pipeline.check(extract.load(out / "selection.json"), extract.core(), reg.load(out / "registry.json"), result)
    if (errors or built != report["candidate"] or built["pending_pages"] or source != source_fingerprint()
            or originals != file_hashes(original, originals)):
        raise StopRun("Staged records do not reproduce the verified offline reconciliation")
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": "TGEO-932", "attempts": 2,
            "originals": originals, "frozen": file_hashes(out, ["reconciled.txt", "registry.json", "id-ledger.json", *archived])}}
    atomic(out / "plan.json", plan)
    return plan


def prepare_review_recovery(original, out):
    old = extract.load(original / "plan.json")
    paths = attempts(original)
    saved = receipt(paths[-1])
    request = extract.load(paths[-1] / "request.json")
    mapping = f"review/{BATCH}.map.json"
    number_map = extract.load(original / mapping)["items"]
    required = set(map(int, number_map))
    expected_prompt, images = packet_prompt(original, old["pages"], "review")
    archived = claude_cli.inspect_stream((paths[-1] / "stdout.jsonl").read_text(encoding="utf-8"),
                                         extract.load(paths[-1] / "exit.json")["code"], images)
    baseline = status(original)
    if (baseline["complete"] or len(paths) != 2 or baseline["tokens"] != 74819
            or baseline["confirmed_launches"] != 2 or baseline["unknown_usage_attempts"]
            or baseline["limits"]["repairs_reserved"] != 0 or baseline["pages_complete"] != sorted(old["pages"])
            or old["token_limit"] != TOKEN_LIMIT or old["frozen"] != frozen_inputs(original)
            or request["stage"] != "review" or request["pages"] != old["pages"]
            or request["prompt_sha256"] != extract.sha(expected_prompt.encode("utf-8"))
            or archived["problem"] or archived["text"] != saved.get("text")
            or extract.load(original / "quarantine" / "blocked.json")["category"] != "review-format"
            or len(required) != 23 or review_lines(saved["text"], old["pages"], required)[0].keys() != {23}):
        raise StopRun("Original review evidence or budget differs from TGEO-935")
    candidates = ["inventory.json", "relationships.json"]
    if [len(extract.load(original / name)) for name in candidates] != [27, 8]:
        raise StopRun("Original extraction candidates differ from TGEO-935")
    copies = [*old["frozen"], *archived_files(original), "registry.json", "id-ledger.json", *candidates,
              "page-coverage.json", "build-problems.json", f"reader/{BATCH}.txt", mapping]
    source = source_fingerprint()
    originals = file_hashes(original, [*copies, "plan.json", "quarantine/blocked.json", f"review/{BATCH}.txt"])
    out.mkdir()
    for name in copies:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, out / name)
    if source != source_fingerprint() or originals != file_hashes(original, originals):
        raise StopRun("Original review evidence changed during staging")
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": "TGEO-935", "attempts": 2,
            "originals": originals, "frozen": file_hashes(out, copies), "candidate": file_hashes(out, candidates)}}
    atomic(out / "plan.json", plan)
    return plan


def prepare_corrected_recovery(original, out):
    """Stage reviewed offline corrections on the saved extraction. Nothing is extracted or repaired again."""
    origin, (category, pages) = RECOVERY_ORIGINS[original.name], OFFLINE_CORRECTIONS[original.name]
    old = extract.load(original / "plan.json")
    offline = original / "offline-reconciliation"
    report = extract.load(offline / "report.json")
    text = (offline / "proposed-reader-patch.txt").read_text(encoding="utf-8")
    baseline = status(original)
    tokens, repairs, launches = RECOVERY_BUDGET[original.name]
    originals = report["original_sha256"]
    if (report["request"] != origin or report["validator_errors"] or baseline["complete"]
            or (baseline["tokens"], baseline["limits"]["repairs_reserved"], baseline["confirmed_launches"],
                baseline["attempts"]) != (tokens, repairs, launches, launches)
            or baseline["unknown_usage_attempts"] or baseline["pages_complete"] != sorted(old["pages"])
            or old["token_limit"] != TOKEN_LIMIT or old["frozen"] != frozen_inputs(original)
            or extract.load(original / "quarantine" / "blocked.json")["category"] != category
            or file_hashes(original, originals) != originals):
        raise StopRun(f"Original evidence or budget differs from {origin}")
    reader_records(text, pages)
    attempted = [p.relative_to(original).as_posix() for folder in attempts(original)
                 for p in sorted(folder.iterdir()) if p.is_file()]
    copies = [*old["frozen"], *attempted, "registry.json", "id-ledger.json"]
    source = source_fingerprint()
    out.mkdir()
    for name in copies:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, out / name)
    verdicts = []
    if origin in CARRIED_REVIEW:
        (out / "original-review").mkdir()
        for name in ("map.json", "out.txt"):
            verdicts.append(f"original-review/{name}")
            shutil.copy2(original / "review" / f"{BATCH}.{name}", out / verdicts[-1])
    elif report["review_scope_after_correction"]["items"] > 7 * (MAX_CALLS - launches):
        raise StopRun("The remaining launches cannot cover the required review")
    atomic(out / "reconciled.txt", text)
    records = [receipt(folder) for folder in attempts(out)]
    atomic(out / "reader" / f"{BATCH}.txt", "".join(r["records"] for r in records if r["stage"] == "extract"))
    repaired = [r["records"] for r in records if r["stage"] == "retry"]
    for number, value in enumerate([*repaired, text], 1):
        atomic(pipeline.round_path(out, BATCH, "retry", number), value)
    built = pipeline.build(out, out / "registry.json")
    candidates = ["inventory.json", "relationships.json"]
    if (built != report["candidate"] or file_hashes(out, candidates) != file_hashes(offline / "candidate", candidates)
            or source != source_fingerprint() or file_hashes(original, originals) != originals):
        raise StopRun("Staged records do not reproduce the verified offline reconciliation")
    frozen = [*attempted, "id-ledger.json", "reconciled.txt", *verdicts]
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": origin, "attempts": launches,
            "withdrawn": report["review_scope_after_correction"]["withdrawn"], "originals": originals,
            "frozen": file_hashes(out, frozen), "candidate": file_hashes(out, candidates)}}
    atomic(out / "plan.json", plan)
    return plan


def saved_reply_records(text, expected):
    """A saved extraction reply that framed every page but left short V records for the normal targeted repair."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    pages, malformed = pipeline.parse("\n".join(lines))
    framing = [line.split("|")[:2] for line in lines if line.startswith(("P|", "E|"))]
    if (framing != [[tag, page] for page in expected for tag in "PE"] or not malformed
            or lines[0][0] != "P" or lines[-1][0] != "E" or any(m["error"] != "V needs 4 fields" for m in malformed)):
        raise StopRun("Saved reply has defects beyond short V records")
    return "\n".join(lines) + "\n", list(pages)


def prepare_saved_reply_recovery(original, out):
    """Stage batch-0007's complete reply. The original rejected receipt stays in place; only the staged copy is accepted."""
    old = extract.load(original / "plan.json")
    baseline = status(original)
    tokens, repairs, launches = RECOVERY_BUDGET[original.name]
    if (baseline["complete"] or (baseline["tokens"], baseline["limits"]["repairs_reserved"],
                                 baseline["confirmed_launches"], baseline["attempts"]) != (tokens, repairs, launches, launches)
            or baseline["unknown_usage_attempts"] or old["token_limit"] != TOKEN_LIMIT
            or old["frozen"] != frozen_inputs(original)
            or extract.load(original / "quarantine" / "blocked.json")["category"] != "attempt"):
        raise StopRun("Original evidence or budget differs from the approved batch-0007 recovery")
    folder = attempts(original)[0]
    request = extract.load(folder / "request.json")
    reply = claude_cli.inspect_stream((folder / "stdout.jsonl").read_text(encoding="utf-8"),
                                      extract.load(folder / "exit.json")["code"], {Path(p) for p in request["images"]})
    if reply["problem"] or request["stage"] != "extract" or request["pages"] != old["pages"]:
        raise StopRun("The saved reply did not end normally")
    records, pages = saved_reply_records(reply["text"], old["pages"])
    originals = file_hashes(original, [p.relative_to(original).as_posix() for p in sorted(original.rglob("*")) if p.is_file()])
    attempted = [p.relative_to(original).as_posix() for p in sorted(folder.iterdir()) if p.is_file()]
    source = source_fingerprint()
    out.mkdir()
    for name in [*old["frozen"], *attempted]:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, out / name)
    staged = {**receipt(folder), "records": records, "pages_complete": pages}
    staged["recovered_from"] = staged.pop("problem")
    atomic(out / "attempts" / folder.name / "receipt.json", staged)
    if source != source_fingerprint() or file_hashes(original, originals) != originals:
        raise StopRun("Original evidence changed during staging")
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": RECOVERY_ORIGINS[original.name],
            "attempts": launches, "originals": originals, "frozen": file_hashes(out, attempted)}}
    atomic(out / "plan.json", plan)
    return plan


def prepare_released_recovery(original, out):
    """Second stage of batch-0011. The owner released its plan-limit stop; that stage (kept as recovery-1) then ran out
    of repairs with one record citing an AUDIT note. The owner approved removing that one line number, nothing else."""
    prior = original / "recovery-1"
    old = extract.load(prior / "plan.json")
    baseline = status(prior)
    tokens, repairs, launches = RECOVERY_BUDGET[original.name]
    problems = extract.load(prior / "build-problems.json")
    if (baseline["complete"] or (baseline["tokens"], baseline["limits"]["repairs_reserved"],
                                 baseline["confirmed_launches"], baseline["attempts"]) != (tokens, repairs, launches, launches)
            or baseline["unknown_usage_attempts"] != 1 or old["token_limit"] != TOKEN_LIMIT
            or baseline["pages_complete"] != sorted(old["pages"]) or old["frozen"] != frozen_inputs(prior)
            or old["recovery"]["origin_request"] != RECOVERY_ORIGINS[original.name]
            or file_hashes(original, old["recovery"]["originals"]) != old["recovery"]["originals"]
            or extract.load(prior / "quarantine" / "blocked.json") != {
                "category": "build", "reason": "Batch repair limit reached", "details": None}
            or [(p["page"], p["record"], p["errors"]) for p in problems] != [
                ("HUM-02-p0089", "I|12", ["line 50 is not a text line of this packet"])]
            or problems[0]["text"].count("|50,71-75|") != 1):
        raise StopRun("Original evidence or budget differs from the approved batch-0011 correction")
    text = f"P|HUM-02-p0089|body|161\n{problems[0]['text'].replace('|50,71-75|', '|71-75|')}\nE|HUM-02-p0089\n"
    reader_records(text, ["HUM-02-p0089"])
    originals = file_hashes(original, [p.relative_to(original).as_posix() for p in sorted(original.rglob("*")) if p.is_file()])
    attempted = [p.relative_to(prior).as_posix() for folder in attempts(prior) for p in sorted(folder.iterdir()) if p.is_file()]
    source = source_fingerprint()
    out.mkdir()
    for name in [*old["frozen"], *attempted]:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(prior / name, out / name)
    atomic(out / "reconciled.txt", text)
    if source != source_fingerprint() or file_hashes(original, originals) != originals:
        raise StopRun("Original evidence changed during staging")
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": RECOVERY_ORIGINS[original.name],
            "attempts": launches, "originals": originals,
            "frozen": file_hashes(out, [*attempted, "reconciled.txt"]), "released_limit": 1}}
    atomic(out / "plan.json", plan)
    return plan


def prepare_restarted_recovery(original, out):
    """Restart a batch whose first launch was stopped by a plan-limit warning. That launch and its usage keep counting."""
    old = extract.load(original / "plan.json")
    baseline = status(original)
    tokens, repairs, launches = RECOVERY_BUDGET[original.name]
    if (baseline["complete"] or baseline["pages_complete"] or old["token_limit"] != TOKEN_LIMIT
            or (baseline["tokens"], baseline["limits"]["repairs_reserved"], baseline["confirmed_launches"],
                baseline["attempts"], baseline["unknown_usage_attempts"]) != (tokens, repairs, launches, launches, 1)
            or old["frozen"] != frozen_inputs(original)
            or extract.load(original / "quarantine" / "blocked.json") != {
                "category": "attempt", "details": "01",
                "reason": "Claude reported a plan limit warning or consumption of usage credits"}
            or any(claude_cli.limit_problem(event) for event in telemetry.events(attempts(original)[0] / "stdout.jsonl"))):
        raise StopRun("Original evidence or budget differs from the approved restart")
    originals = file_hashes(original, [p.relative_to(original).as_posix() for p in sorted(original.rglob("*")) if p.is_file()])
    attempted = [p.relative_to(original).as_posix() for folder in attempts(original)
                 for p in sorted(folder.iterdir()) if p.is_file()]
    source = source_fingerprint()
    out.mkdir()
    for name in [*old["frozen"], *attempted]:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original / name, out / name)
    if source != source_fingerprint() or file_hashes(original, originals) != originals:
        raise StopRun("Original evidence changed during staging")
    plan = {"version": VERSION, "pages": old["pages"], "source": source, "token_limit": old["token_limit"],
            "frozen": frozen_inputs(out), "recovery": {"origin_request": RECOVERY_ORIGINS[original.name],
            "attempts": launches, "originals": originals, "frozen": file_hashes(out, attempted), "released_limit": 1}}
    atomic(out / "plan.json", plan)
    return plan


def check_recovery(out, plan):
    recovery = plan["recovery"]
    if (out.parent.name not in RECOVERY_ORIGINS or recovery["origin_request"] != RECOVERY_ORIGINS[out.parent.name]
            or (out / "started.json").exists() or (out.parent / "STOP").exists()
            or (out / "STOP").exists() or plan["source"] != source_fingerprint() or plan["frozen"] != frozen_inputs(out)
            or len(attempts(out)) != recovery["attempts"]
            or file_hashes(out, recovery["frozen"]) != recovery["frozen"]
            or file_hashes(out.parent, recovery["originals"]) != recovery["originals"]):
        raise StopRun("Recovery evidence changed, was stopped, or was already used")
    accounting = status(out)
    tokens, repairs, launches = RECOVERY_BUDGET[out.parent.name]
    if (accounting["tokens"] != tokens or accounting["unknown_usage_attempts"] > recovery.get("released_limit", 0)
            or accounting["confirmed_launches"] != launches
            or accounting["limits"]["repairs_reserved"] != repairs
            or accounting["pages_complete"] != ([] if recovery["origin_request"] == RESTARTED else sorted(plan["pages"]))
            or plan["token_limit"] != TOKEN_LIMIT):
        raise StopRun("Recovery accounting does not match the original budget")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Prepare one six-page batch without calling Claude")
    plan.add_argument("--token-limit", type=int, default=TOKEN_LIMIT)
    plan.add_argument("--first-page", help="Start at an eligible unread page instead of the first available window")
    for name in ("run", "status", "prepare-recovery"):
        command = commands.add_parser(name)
        command.add_argument("batch", help="Batch directory name printed by plan")
        if name != "prepare-recovery":
            command.add_argument("--recover", action="store_true")
        if name == "run":
            command.add_argument("--claude", help="Path to the native Claude Code executable")
            command.add_argument("--confirm-usage-credits-off", action="store_true")
            command.add_argument("--resume-uncertain", action="store_true")
            command.add_argument("--approved-plan")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            if not 0 < args.token_limit <= TOKEN_LIMIT:
                raise StopRun(f"Observed token ceiling must be between 1 and {TOKEN_LIMIT}")
            with exclusive(RUNS):
                existing = sorted(RUNS.glob("batch-[0-9][0-9][0-9][0-9]"))
                if existing and not (existing[-1] / "plan.json").exists():
                    out = existing[-1]
                else:
                    out = RUNS / f"batch-{len(existing) + 1:04d}"
                planned = prepare(out, args.token_limit, args.first_page)
                atomic(out / "plan.json", planned)
                print(json.dumps({"batch": out.name, "pages": planned["pages"]}))
        else:
            if not re.fullmatch(r"batch-[0-9]{4}", args.batch):
                raise StopRun("Expected a batch name of the form batch-0001")
            out = (RUNS / args.batch).resolve()
            if out.parent != RUNS.resolve() or not (out / "plan.json").is_file():
                raise StopRun("No prepared controller batch at that path")
            if args.command == "prepare-recovery":
                with exclusive(RUNS):
                    staged = prepare_recovery(out)
                    print(json.dumps({"batch": args.batch, "pages": len(staged["pages"])}))
                return 0
            if args.recover:
                out = out / "recovery"
                if out.resolve() != out or not (out / "plan.json").is_file():
                    raise StopRun("No isolated recovery stage")
            if args.command == "status":
                blocked = rollout.read_optional(out / "quarantine" / "blocked.json", None)
                print(json.dumps({**status(out), "blocked": blocked, "stop_requested": (out / "STOP").exists()}))
            else:
                with exclusive(RUNS):
                    if (out / "complete.json").exists() and not args.recover:
                        print(json.dumps(extract.load(out / "complete.json")))
                        return 0
                    if (out / "quarantine" / "blocked.json").exists():
                        raise StopRun("Batch is quarantined and requires review")
                    planned = extract.load(out / "plan.json")
                    if (planned["version"] != VERSION or planned["source"] != source_fingerprint()
                            or planned["frozen"] != frozen_inputs(out)):
                        raise StopRun("Prepared batch inputs changed")
                    cli = claude_cli.ClaudeCLI(args.claude)
                    if args.recover:
                        if (args.resume_uncertain or not args.confirm_usage_credits_off
                                or args.approved_plan != extract.sha((out / "plan.json").read_bytes())):
                            raise StopRun("Recovery needs exact, one-shot local approval")
                        check_recovery(out, planned)
                        atomic(out / "started.json", {"state": "started"})
                    runner = Runner(out, planned, cli, args.confirm_usage_credits_off, args.resume_uncertain)
                    print(json.dumps(runner.execute()))
        return 0
    except (StopRun, OSError, ValueError, KeyboardInterrupt) as exc:
        print(f"Stopped: {exc or 'interrupted'}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    def interrupted(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, interrupted)
    sys.exit(main())

