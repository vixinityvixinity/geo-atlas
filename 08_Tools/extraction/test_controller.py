"""Offline coverage of the controller and Claude Code's machine-readable contract."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import claude_cli
import controller
import extract
import pipeline
import registry
import telemetry
from test_pipeline import CORE, fake_transcript


def stream(text, images=(), *, warning=False, read_error=False, model="claude-sonnet-4-6"):
    uses = [{"type": "tool_use", "name": "Read", "id": str(n), "input": {"file_path": str(path)}}
            for n, path in enumerate(sorted(images))]
    results = [{"type": "tool_result", "tool_use_id": use["id"], "is_error": read_error} for use in uses]
    events = [
        {"type": "assistant", "message": {"model": model, "content": uses}},
        {"type": "user", "message": {"content": results}},
        {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning" if warning else "allowed"}},
        {"type": "result", "subtype": "success", "is_error": False,
         "usage": {"input_tokens": 1, "cache_creation_input_tokens": 2, "cache_read_input_tokens": 3,
                   "output_tokens": 4}, "duration_ms": 500, "duration_api_ms": 400,
         "result": text, "permission_denials": []},
    ]
    return "\n".join(json.dumps(event) for event in events)


class Transport(unittest.TestCase):
    def test_partial_usage_deduplicates_turns_and_never_counts_a_final_twice(self):
        def turn(id, **counts):
            return {"type": "assistant", "message": {"id": id, "usage": counts}}

        turns = [turn("one", input_tokens=4, output_tokens=1), turn("one", input_tokens=4, output_tokens=6),
                 turn("two", cache_read_input_tokens=30, output_tokens=2)]
        final = {"type": "result", "usage": dict(zip(telemetry.FIELDS, (4, 11, 31, 8)))}
        self.assertEqual(telemetry.observe(turns + [final])["usage"], final["usage"])
        self.assertTrue(telemetry.observe(turns + [final])["usage_known"])
        for events in (turns, turns + [final, final]):
            observed = telemetry.observe(events)
            self.assertFalse(observed["usage_known"])
            self.assertEqual(list(observed["usage"].values()), [4, 0, 30, 8])
        final["usage"]["output_tokens"] = True
        partial = telemetry.observe(turns + [final])
        self.assertFalse(partial["usage_known"])
        self.assertEqual(list(partial["usage"].values()), [4, 11, 31, 8])

    def test_rejects_alternate_billing_configuration(self):
        claude_cli.validate_auth({"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty",
                                  "subscriptionType": "pro"})
        for provider in ("bedrock", "vertex", None):
            with self.subTest(provider=provider), self.assertRaises(claude_cli.StopRun):
                claude_cli.validate_auth({"loggedIn": True, "authMethod": "claude.ai", "apiProvider": provider,
                                          "subscriptionType": "pro"})
        for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CONFIG_DIR"):
            with self.subTest(name=name), self.assertRaises(claude_cli.StopRun) as err:
                claude_cli.check_env({name: "private-value"})
            self.assertNotIn("private-value", str(err.exception))
        with self.assertRaises(claude_cli.StopRun):
            claude_cli.check_settings({"permissions": {"defaultMode": "bypassPermissions"}})

    def test_rejects_wrong_model_failed_reads_and_usage_warning(self):
        image = Path.cwd() / "scan.jpg"
        good = claude_cli.inspect_stream(stream("E|review", [image]), 0, {image})
        self.assertIsNone(good["problem"])
        self.assertEqual(sum(good["usage"].values()), 10)
        for flagged in ({"read_error": True}, {"warning": True}, {"model": "claude-opus-4"}):
            with self.subTest(flagged=flagged):
                self.assertTrue(claude_cli.inspect_stream(stream("E|review", [image], **flagged), 0, {image})["problem"])
        self.assertTrue(claude_cli.inspect_stream(stream("E|review", [image]), 0, set())["problem"])

    def test_only_a_weekly_warning_below_ninety_percent_is_tolerated(self):
        def stops(**changes):
            info = {"status": "allowed_warning", "rateLimitType": "seven_day", "utilization": 0.75, "isUsingOverage": False,
                    "unifiedWindows": {"five_hour": {"status": "allowed"}, "seven_day": {"status": "allowed_warning"}}}
            return claude_cli.limit_problem({"type": "rate_limit_event", "rate_limit_info": {**info, **changes}})

        self.assertFalse(stops())
        self.assertFalse(stops(utilization=0.89))
        for changes in ({"utilization": 0.9}, {"utilization": None}, {"utilization": True}, {"isUsingOverage": True},
                        {"isUsingOverage": None}, {"status": "rejected"}, {"rateLimitType": "five_hour"},
                        {"unifiedWindows": None}, {"unifiedWindows": {}},
                        {"unifiedWindows": {"five_hour": {"status": "allowed_warning"}}},
                        {"status": "allowed", "isUsingOverage": True}):
            with self.subTest(changes=changes):
                self.assertTrue(stops(**changes))


class FakeCLI:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.calls = []
        self.auth_checks = 0

    def auth(self, workspace, cwd):
        self.auth_checks += 1

    def run(self, cwd, prompt, stdout, stderr, timeout, turns):
        assert self.auth_checks == len(self.calls) + 1
        header = prompt.split("\n\n", 1)[0].splitlines()[1:]
        images = {Path(line[2:]) for line in header}
        self.calls.append(images)
        text = next(self.outputs)
        if isinstance(text, Exception):
            stdout.write_text('{"type":"assistant"}\n', encoding="utf-8")
            raise text
        stdout.write_text(stream(text, images), encoding="utf-8")
        return 0


class SixPageBatch(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name).resolve()
        self.pages = [f"HUM-01-p{n:04d}" for n in range(1, 7)]
        self.plan = {"pages": self.pages, "token_limit": 60}
        batch = {"id": controller.BATCH, "pages": self.pages, "context": [],
                 "complexity": dict.fromkeys(self.pages, "prose")}
        sentences = ["Monsoon brings heavy rain", "Erosion removes loose topsoil", "Water runs downhill",
                     "Rainwater infiltrates deep soil", "Strong winds reach the coast", "Ripples form on sandy beds"]
        transcripts = {p: fake_transcript(p, [sentence]) for p, sentence in zip(self.pages, sentences)}
        images = {p: self.out / "work" / "images" / f"{p}.jpg" for p in self.pages}
        packet, linemap, _ = pipeline.build_packet(batch, transcripts, CORE, registry.empty(), {}, images)
        for p, value in transcripts.items():
            pipeline.write_transcript(pipeline.transcript_path(self.out, p), value)
            extract.write(images[p], "simulated scan")
        extract.write(self.out / "packets" / f"{controller.BATCH}.txt", packet)
        extract.write(self.out / "packets" / f"{controller.BATCH}.map.json", {"lines": linemap})
        extract.write(self.out / "registry-seed.json", registry.empty())
        extract.write(self.out / "selection.json", {"run": "controller-test", "batches": [batch], "pages": [
            {"page_id": p, "mode": "new", "stratum": "test", "complexity": "prose", "image_reasons": ["test"]}
            for p in self.pages]})
        self.lines = {p: n for n, (p, _) in linemap.items()}
        self.records = [f"P|{p}|body|{n}\nI|1|fact|{self.lines[p]}|-|{sentence}||{sentence}\n"
                        f"{'Q|1|source statement needs review' + chr(10) if n == 1 else ''}E|{p}\n"
                        for n, (p, sentence) in enumerate(zip(self.pages, sentences), 1)]
        self.review = "\n".join([*(f"OK|{n}" for n in range(1, 7)), "E|review", ""])
        for function, value in (("core", CORE), ("audit_index", ({}, {}))):
            patched = patch.object(extract, function, return_value=value)
            patched.start()
            self.addCleanup(patched.stop)

    def run_with(self, cli, confirm=True, resume=False):
        return controller.Runner(self.out, self.plan, cli, confirm, resume).execute()

    def test_checkpoints_partial_completion_and_uses_real_rollout_gate(self):
        cli = FakeCLI(["".join(self.records[:3]), "".join(self.records[3:]), self.review])
        result = self.run_with(cli)
        self.assertTrue(result["pass"])
        self.assertEqual(result["inventory"]["items"], 6)
        self.assertEqual(result["usage"]["tokens"], 30)
        accounted = controller.status(self.out)
        self.assertEqual(accounted["usage"], dict(zip(telemetry.FIELDS, (3, 6, 9, 12))))
        self.assertEqual(accounted["tokens_per_completed_page"], 5)
        self.assertEqual(accounted["request_count"], 3)
        self.assertEqual((accounted["duration_ms"], accounted["api_duration_ms"]), (1500, 1200))
        self.assertEqual([len(call) for call in cli.calls], [6, 3, 6])
        self.assertTrue(result["gate"]["checks"]["idempotent_rebuild"]["pass"])
        overlay = extract.load(self.out / "quarantine" / "overlay.json")
        self.assertIn("HUM-01-p0001-x001", {item["item"] for item in overlay["items"]})

    def test_retries_bad_record_only_for_affected_page(self):
        bad = self.records[0].replace(f"|{self.lines[self.pages[0]]}|", "|0|")
        cli = FakeCLI([bad + "".join(self.records[1:]), self.records[0], self.review])
        result = self.run_with(cli)
        self.assertTrue(result["pass"])
        self.assertEqual([len(call) for call in cli.calls], [6, 1, 6])

    def test_retry_packet_requires_all_pages_when_only_one_has_an_audit_repair(self):
        first, audited, third = self.pages[:3]
        extract.write(self.out / "reader" / "cli-six.txt", "".join(self.records))
        extract.write(self.out / "build-problems.json", [
            {"batch": controller.BATCH, "page": first, "record": "I|1", "errors": ["bad reference"]},
            {"batch": controller.BATCH, "page": audited, "record": "A|fixture-c01", "errors": ["missing audit"]},
            {"batch": controller.BATCH, "page": third, "record": "R|fixture", "errors": ["bad endpoint"]},
        ])
        self.assertEqual(pipeline.retry_packet(self.out, controller.BATCH), 3)
        prompt, images = controller.packet_prompt(self.out, [first, audited, third], "retry")
        self.assertEqual({path.stem for path in images}, {first, audited, third})
        self.assertLess(prompt.index("Required page blocks (3):"), prompt.index("# TGeo compact reader protocol"))
        self.assertIn(f"Required page blocks (3): {first}, {audited}, {third}", prompt)
        audit_hint = prompt.index("For missing audit items")
        self.assertLess(prompt.index(f"## {audited}"), audit_hint)
        self.assertLess(audit_hint, prompt.index(f"## {third}"))
        self.assertLess(prompt.index("BAD I|1"), audit_hint)
        with self.assertRaisesRegex(claude_cli.StopRun, "exactly its requested pages"):
            controller.reader_records(self.records[1], [first, audited, third])
        _, pages = controller.reader_records("".join(self.records[:3]), [first, audited, third])
        self.assertEqual(pages, [first, audited, third])

    def test_interrupted_call_requires_explicit_recovery_and_keeps_completed_pages(self):
        cli = FakeCLI(["".join(self.records[:3]), subprocess.TimeoutExpired("claude", 1)])
        with self.assertRaisesRegex(claude_cli.StopRun, "interrupted"):
            self.run_with(cli)
        self.assertEqual(len(controller.status(self.out)["pages_complete"]), 3)
        interrupted = controller.attempts(self.out)[1] / "stdout.jsonl"
        turn = {"type": "assistant", "message": {"id": "received", "usage": {"input_tokens": 7}}}
        interrupted.write_text(json.dumps(turn) + "\n" + json.dumps(turn) + "\n{", encoding="utf-8")
        partial = controller.status(self.out)
        self.assertEqual((partial["tokens"], partial["usage_state"]), (17, "partial"))
        self.assertEqual(partial["tokens_per_completed_page"], 17 / 3)
        recovering = FakeCLI(["".join(self.records[3:]), self.review])
        with self.assertRaisesRegex(claude_cli.StopRun, "unknown usage"):
            self.run_with(recovering)
        self.assertEqual(recovering.calls, [])
        self.assertTrue(self.run_with(recovering, resume=True)["pass"])
        self.assertEqual([len(call) for call in recovering.calls], [3, 6])
        self.assertEqual(controller.status(self.out)["unknown_usage_attempts"], 1)
        self.assertEqual(controller.status(self.out)["tokens"], 37)

    def test_failed_auth_and_failed_process_creation_are_confirmed_zero(self):
        cli = FakeCLI([claude_cli.LaunchNotStarted("test")])
        with patch.object(cli, "auth", side_effect=claude_cli.StopRun("auth rejected")):
            with self.assertRaisesRegex(claude_cli.StopRun, "auth rejected"):
                self.run_with(cli)
        before = controller.status(self.out)
        self.assertEqual((before["tokens"], before["attempts"], before["usage_state"]), (0, 0, "confirmed"))
        with self.assertRaisesRegex(claude_cli.StopRun, "could not start"):
            self.run_with(cli)
        failed = controller.status(self.out)
        self.assertEqual((failed["tokens"], failed["attempts"], failed["usage_state"]), (0, 1, "confirmed"))
        self.assertEqual(failed["confirmed_launches"], 0)
        self.assertIsNone(failed["tokens_per_completed_page"])

    def test_incomplete_repair_retains_usage_and_original_checkpoint(self):
        wrong = [row.replace(f"|{self.lines[page]}|", "|0|") for page, row in
                 zip(self.pages[:2], self.records[:2])]
        cli = FakeCLI(["".join(wrong + self.records[2:]), self.records[1]])
        with self.assertRaisesRegex(claude_cli.StopRun, "exactly its requested pages"):
            self.run_with(cli)
        saved = controller.status(self.out)
        self.assertEqual((saved["tokens"], saved["confirmed_launches"], saved["unknown_usage_attempts"]), (20, 2, 0))
        self.assertEqual(saved["pages_complete"], self.pages)
        self.assertEqual(saved["limits"]["repairs"], "approaching")
        self.assertFalse(saved["complete"])

    def test_recovery_reuses_checkpoints_and_accounts_for_the_rejected_repair(self):
        extract.write(self.out / "packets" / "cli-six.retry-input.txt", "archived repair fixture")
        archived = FakeCLI(["".join(self.records), self.records[0]])
        seed = controller.Runner(self.out, self.plan, archived, True, False)
        seed.call("extract", self.pages)
        self.assertTrue(seed.call("retry", self.pages[:2])["problem"])
        extract.write(self.out / "reconciled.txt", self.records[0])
        evidence = [(folder / "receipt.json").read_bytes() for folder in controller.attempts(self.out)]
        self.plan["recovery"] = {"attempts": 2}
        recovered = FakeCLI([self.review])
        result = self.run_with(recovered)
        self.assertTrue(result["pass"])
        self.assertEqual([len(images) for images in recovered.calls], [6])
        self.assertEqual(result["usage"]["tokens"], 30)
        self.assertEqual([row["stage"] for row in result["usage"]["attempt_usage"]], ["extract", "retry", "review"])
        self.assertEqual([(f / "receipt.json").read_bytes() for f in controller.attempts(self.out)[:2]], evidence)

    def test_recovery_stops_if_multiple_pages_need_model_repair(self):
        extract.write(self.out / "packets" / "cli-six.retry-input.txt", "archived repair fixture")
        bad = [row.replace(f"|{self.lines[page]}|", "|0|") for page, row in
               zip(self.pages[:2], self.records[:2])]
        archived = FakeCLI(["".join(bad + self.records[2:]), self.records[2]])
        seed = controller.Runner(self.out, self.plan, archived, True, False)
        seed.call("extract", self.pages)
        seed.call("retry", self.pages[:3])
        extract.write(self.out / "reconciled.txt", self.records[2])
        self.plan["recovery"] = {"attempts": 2}
        recovered = FakeCLI([])
        with self.assertRaisesRegex(claude_cli.StopRun, "Unresolved extraction validation"):
            self.run_with(recovered)
        self.assertEqual(recovered.calls, [])
        self.assertEqual(controller.status(self.out)["tokens"], 20)

    def test_recovery_can_use_the_last_repair_slot_for_one_page(self):
        extract.write(self.out / "packets" / "cli-six.retry-input.txt", "archived repair fixture")
        bad = self.records[0].replace(f"|{self.lines[self.pages[0]]}|", "|0|")
        archived = FakeCLI([bad + "".join(self.records[1:]), self.records[1]])
        seed = controller.Runner(self.out, self.plan, archived, True, False)
        seed.call("extract", self.pages)
        seed.call("retry", self.pages[:3])
        extract.write(self.out / "reconciled.txt", self.records[1])
        self.plan["recovery"] = {"attempts": 2}
        recovered = FakeCLI([self.records[0], self.review])
        result = self.run_with(recovered)
        self.assertTrue(result["pass"])
        self.assertEqual([len(images) for images in recovered.calls], [1, 6])
        self.assertEqual(result["usage"]["tokens"], 40)
        self.assertEqual(result["usage"]["limits"]["repairs_reserved"], 2)

    def test_interrupted_repairs_still_reserve_the_repair_limit(self):
        cli = FakeCLI([subprocess.TimeoutExpired("claude", 1), subprocess.TimeoutExpired("claude", 1)])
        runner = controller.Runner(self.out, self.plan, cli, True, False)
        with patch.object(controller, "packet_prompt", return_value=("prefix\n\nrequest", set())):
            for _ in range(2):
                with self.assertRaisesRegex(claude_cli.StopRun, "interrupted"):
                    runner.call("retry", self.pages[:1])
            with self.assertRaisesRegex(claude_cli.StopRun, "repair limit"):
                runner.call("retry", self.pages[:1])
        self.assertEqual(len(cli.calls), 2)

    def test_billing_stop_and_observed_token_cap_stop_before_next_call(self):
        cli = FakeCLI(["".join(self.records), self.review])
        with self.assertRaisesRegex(claude_cli.StopRun, "usage credits"):
            self.run_with(cli, confirm=False)
        self.assertEqual(cli.auth_checks, 0)
        self.plan["token_limit"] = 10
        with self.assertRaisesRegex(claude_cli.StopRun, "token limit"):
            self.run_with(cli)
        self.assertEqual(len(cli.calls), 1)
        self.assertEqual(controller.status(self.out)["tokens"], 10)

    def test_stop_file_blocks_launch(self):
        extract.write(self.out / "STOP", "")
        cli = FakeCLI([])
        with self.assertRaisesRegex(claude_cli.StopRun, "STOP"):
            self.run_with(cli)
        self.assertEqual(cli.calls, [])

    def test_high_error_rate_keeps_batch_quarantined(self):
        cli = FakeCLI(["".join(self.records), self.review.replace("OK|1", "ERR|1|high|Major fidelity error")])
        with self.assertRaisesRegex(claude_cli.StopRun, "quality gate failed"):
            self.run_with(cli)
        self.assertFalse(controller.status(self.out)["complete"])
        report = extract.load(self.out / "quarantine" / "blocked.json")
        self.assertEqual(report["category"], "quality-gate")

    def test_review_rejects_duplicate_or_out_of_scope_verdicts(self):
        expected = {"items": {"1": "item1"}}
        for text in ("OK|1\nOK|1\nE|review", "OK|1\nOK|2\nE|review", "E|review\nOK|1",
                     "OK|1\nMISS|OTHER|high|missing formula\nE|review"):
            with self.subTest(text=text), self.assertRaises(claude_cli.StopRun):
                controller.check_review(text, self.pages, expected)

    def test_grouped_review_keeps_original_finding_and_retries_only_missing_ids(self):
        ids = {str(n): f"fixture-{n}" for n in range(1, 24)}
        content = ["Review.", f"=== PAGE {self.pages[0]} | image: fixture",
                   *(f"*{n} fact: example {n} || wording: checked" for n in range(1, 24))]
        extract.write(self.out / "review" / "cli-six.txt", "\n".join(content))
        archived = FakeCLI(["ERR|23|high|Archived finding\nE|review"])
        seed = controller.Runner(self.out, self.plan, archived, True, False)
        seed.call("review", self.pages)

        def reply(numbers):
            return "\n".join([*(f"OK|{n}" for n in numbers), "E|review"])

        recovered = FakeCLI([reply(range(1, 8)), reply(range(9, 17)), reply(range(17, 23)), reply([8])])
        result = controller.Runner(self.out, self.plan, recovered, True, False).grouped_review(self.pages, {"items": ids})
        controller.check_review(result, self.pages, {"items": ids})
        self.assertIn("ERR|23|high|Archived finding", result)
        requested = [extract.load(folder / "request.json") for folder in controller.attempts(self.out)[1:]]
        self.assertEqual([r["review_ids"] for r in requested], [
            list(range(1, 9)), list(range(9, 17)), list(range(17, 23)), [8]])
        self.assertEqual([r["review_retry"] for r in requested], [False, False, False, True])
        self.assertEqual(controller.status(self.out)["limits"]["repairs_reserved"], 1)
        prompt, pages, _ = controller.scoped_review(self.out, [8])
        self.assertIn("Required verdict IDs (1): 8.", prompt)
        self.assertEqual(pages, self.pages[:1])
        self.assertNotIn("*23", prompt)

    def test_saved_reply_recovery_repairs_only_its_bad_pages_within_the_remaining_budget(self):
        short = [r.replace("\nE|", "\nV|1|subject|TGP-x\nE|") for r in self.records[:2]]
        text = "".join(short + self.records[2:])
        seed = controller.Runner(self.out, self.plan, FakeCLI([text]), True, False)
        row = seed.call("extract", self.pages)
        self.assertIn("malformed", row["problem"])
        records, pages = controller.saved_reply_records(text, self.pages)
        extract.write(self.out / "attempts" / "01" / "receipt.json",
                      {**{k: v for k, v in row.items() if k != "problem"}, "records": records, "pages_complete": pages})
        self.plan["recovery"] = {"origin_request": "owner-batch-0007", "attempts": 1}
        recovered = FakeCLI(["".join(self.records[:2]), self.review])
        result = self.run_with(recovered)
        self.assertTrue(result["pass"])
        self.assertEqual([len(images) for images in recovered.calls], [2, 6])
        self.assertEqual((result["usage"]["attempts"], result["usage"]["tokens"],
                          result["usage"]["limits"]["repairs_reserved"]), (3, 30, 1))

    def released_batch(self, released):
        """Extraction read, then a targeted repair stopped by a plan-limit warning before any reply."""
        bad = self.records[0].replace(f"|{self.lines[self.pages[0]]}|", "|0|")
        seed = controller.Runner(self.out, self.plan, FakeCLI([bad + "".join(self.records[1:]), "unused"]), True, False)
        seed.call("extract", self.pages)
        extract.write(self.out / "packets" / "cli-six.retry-input.txt", "archived repair fixture")
        seed.call("retry", self.pages[:1])
        last = controller.attempts(self.out)[-1]
        extract.write(last / "receipt.json", {"stage": "retry", "problem": "plan limit warning"})
        (last / "stdout.jsonl").write_text('{"type":"assistant"}\n', encoding="utf-8")
        self.plan["recovery"] = {"origin_request": "owner-batch-0011", "attempts": 2, "released_limit": released}
        extract.write(self.out / "reconciled.txt", self.records[0])
        return FakeCLI([self.review])

    def test_released_limit_stop_resumes_with_the_warned_launch_still_counted(self):
        cli = self.released_batch(1)
        self.assertEqual(controller.status(self.out)["unknown_usage_attempts"], 1)
        result = self.run_with(cli)
        self.assertTrue(result["pass"])
        self.assertEqual([len(images) for images in cli.calls], [6])
        self.assertEqual((result["usage"]["attempts"], result["usage"]["limits"]["repairs_reserved"],
                          result["usage"]["unknown_usage_attempts"]), (3, 1, 1))

    def test_restart_after_a_first_launch_warning_still_counts_that_launch(self):
        seed = controller.Runner(self.out, self.plan, FakeCLI(["unused"]), True, False)
        seed.call("extract", self.pages)
        first = controller.attempts(self.out)[0]
        extract.write(first / "receipt.json", {"stage": "extract", "problem": "plan limit warning"})
        (first / "stdout.jsonl").write_text('{"type":"assistant"}\n', encoding="utf-8")
        self.plan["recovery"] = {"origin_request": controller.RESTARTED, "attempts": 1, "released_limit": 1}
        cli = FakeCLI(["".join(self.records), self.review])
        result = self.run_with(cli)
        self.assertTrue(result["pass"])
        self.assertEqual([len(images) for images in cli.calls], [6, 6])
        self.assertEqual((result["usage"]["attempts"], result["usage"]["unknown_usage_attempts"]), (3, 1))

    def test_unknown_usage_beyond_the_release_still_quarantines(self):
        with self.assertRaisesRegex(claude_cli.StopRun, "unknown token usage"):
            self.run_with(self.released_batch(0))

    def test_saved_reply_recovery_refuses_any_other_defect(self):
        short = self.records[0].replace("\nE|", "\nV|1|subject|TGP-x\nE|")
        for text in ("".join([short, *self.records[1:5]]), "".join(self.records),
                     "".join([short, self.records[1].replace("I|1|", "Z|1|"), *self.records[2:]]),
                     "commentary\n" + "".join([short, *self.records[1:]])):
            with self.subTest(text[:30]), self.assertRaises(claude_cli.StopRun):
                controller.saved_reply_records(text, self.pages)

    def corrected_recovery(self, replies):
        for n in range(1, 4):
            extract.write(self.out / "attempts" / f"{n:02d}" / "request.json",
                          {"stage": "extract" if n == 1 else "retry"})
        extract.write(self.out / "review" / "cli-six.txt", "Rules.\n" + "".join(
            f"=== PAGE {page} | image: x\n" + "".join(f"*{n} fact: item || wording: x\n" for n in range(4 * i + 1, 4 * i + 5))
            for i, page in enumerate(self.pages[:5])))
        self.plan["recovery"] = {"origin_request": "owner-batch-0005", "attempts": 3}
        extract.write(self.out / "plan.json", self.plan)
        cli = FakeCLI(replies)
        runner = controller.Runner(self.out, self.plan, cli, True, False)
        return runner, cli, {"items": {str(n): f"item-{n}" for n in range(1, 21)}}

    def test_corrected_recovery_reviews_twenty_items_in_its_three_remaining_launches(self):
        groups = [range(1, 8), range(8, 15), range(15, 21)]
        runner, cli, mapping = self.corrected_recovery(
            ["\n".join([*(f"OK|{n}" for n in group), "E|review"]) for group in groups])
        controller.check_review(runner.grouped_review(self.pages, mapping, 7), self.pages, mapping)
        requests = [extract.load(f / "request.json") for f in controller.attempts(self.out)[3:]]
        self.assertEqual([r["review_ids"] for r in requests], [list(g) for g in groups])
        self.assertEqual((len(cli.calls), controller.launch_max(self.plan)), (3, 6))
        with self.assertRaisesRegex(claude_cli.StopRun, "limit reached"):
            runner.call("review", self.pages, review_ids=[1])

    def test_review_groups_grow_only_to_fit_the_remaining_launches(self):
        runner, cli, mapping = self.corrected_recovery(
            ["\n".join([*(f"OK|{n}" for n in group), "E|review"]) for group in (range(1, 11), range(11, 21))])
        extract.write(self.out / "attempts" / "04" / "request.json", {"stage": "extract"})
        controller.check_review(runner.grouped_review(self.pages, mapping), self.pages, mapping)
        self.assertEqual(len(cli.calls), 2)

    def test_corrected_recovery_cannot_re_ask_for_a_missing_verdict(self):
        runner, cli, mapping = self.corrected_recovery(["OK|1\nE|review"] + [
            "\n".join([*(f"OK|{n}" for n in group), "E|review"]) for group in (range(8, 15), range(15, 21))])
        with self.assertRaisesRegex(claude_cli.StopRun, "limit reached"):
            runner.grouped_review(self.pages, mapping, 7)
        self.assertEqual(len(cli.calls), 3)

    def item_recovery(self, reply):
        ids = [f"fixture-{n}" for n in range(1, 21)]
        target = controller.EXTRA_LAUNCH_ITEM
        saved = {"1": "withdrawn", "2": target, **{str(n): ids[n - 3] for n in range(3, 23)}}
        extract.write(self.out / "original-review" / "map.json", {"items": saved})
        extract.write(self.out / "original-review" / "out.txt", "\n".join([
            "ERR|1|high|wrong page", "ERR|2|high|audit text", "ERR|3|low|spelling",
            *(f"OK|{n}" for n in range(4, 23)), f"MISS|{self.pages[1]}|low|photo", "E|review"]))
        extract.write(self.out / "review" / "cli-six.txt",
                      f"Rules.\n=== PAGE {self.pages[0]} | image: x\n*1 fact: corrected || wording: checked\n")
        for n in range(1, 7):
            extract.write(self.out / "attempts" / f"{n:02d}" / "request.json", {"stage": "review"})
        self.plan["recovery"] = {"origin_request": "TGEO-937", "attempts": 6, "withdrawn": ["withdrawn"]}
        extract.write(self.out / "plan.json", self.plan)
        mapping = {"items": {"1": target, **{str(n): ids[n - 2] for n in range(2, 22)}}}
        cli = FakeCLI([reply])
        runner = controller.Runner(self.out, self.plan, cli, True, False)
        return runner, cli, mapping

    def test_item_recovery_carries_verdicts_and_spends_exactly_one_extra_launch(self):
        runner, cli, mapping = self.item_recovery("OK|1\nE|review")
        text = runner.item_review(mapping)
        controller.check_review(text, self.pages, mapping)
        self.assertEqual(text.splitlines()[:3], ["OK|1", "ERR|2|low|spelling", "OK|3"])
        self.assertIn(f"MISS|{self.pages[1]}|low|photo", text)
        self.assertEqual([len(images) for images in cli.calls], [1])
        request = extract.load(controller.attempts(self.out)[-1] / "request.json")
        self.assertEqual((request["review_ids"], request["review_retry"]), ([1], False))
        with self.assertRaisesRegex(claude_cli.StopRun, "limit reached"):
            runner.call("review", self.pages, review_ids=[1])
        self.assertEqual(len(cli.calls), 1)

    def test_item_recovery_keeps_a_bad_verdict_and_rejects_a_missing_one(self):
        runner, _, mapping = self.item_recovery("ERR|1|high|still wrong\nE|review")
        self.assertIn("ERR|1|high|still wrong", runner.item_review(mapping))
        runner, _, mapping = self.item_recovery("E|review")
        for path in (self.out / "attempts" / "07").iterdir():
            path.unlink()
        with self.assertRaises(claude_cli.StopRun):
            controller.check_review(runner.item_review(mapping), self.pages, mapping)

    def test_withdrawals_after_a_finished_review_carry_verdicts_without_any_call(self):
        runner, cli, mapping = self.item_recovery("unused")
        self.plan["recovery"]["origin_request"] = "owner-batch-0009"
        text = runner.item_review(mapping)
        controller.check_review(text, self.pages, mapping)
        self.assertEqual(text.splitlines()[:3], ["ERR|1|high|audit text", "ERR|2|low|spelling", "OK|3"])
        del mapping["items"]["21"]  # only the recorded withdrawals may leave the review
        with self.assertRaisesRegex(claude_cli.StopRun, "scope differs"):
            runner.item_review(mapping)
        self.assertEqual(cli.calls, [])

    def test_item_recovery_asks_for_the_approved_new_sample_and_refuses_any_other(self):
        runner, cli, mapping = self.item_recovery("OK|1\nE|review")
        path = self.out / "original-review" / "map.json"
        saved = extract.load(path)
        saved["items"]["2"] = "also withdrawn"  # the target was not in the original sample
        extract.write(path, saved)
        self.plan["recovery"]["withdrawn"].append("also withdrawn")
        extra = {"items": {**mapping["items"], "22": "unapproved"}}
        with self.assertRaisesRegex(claude_cli.StopRun, "scope differs"):
            runner.item_review(extra)
        self.assertEqual(cli.calls, [])
        text = runner.item_review(mapping)
        controller.check_review(text, self.pages, mapping)
        self.assertEqual(text.splitlines()[:3], ["OK|1", "ERR|2|low|spelling", "OK|3"])
        self.assertEqual(len(cli.calls), 1)

    def test_item_recovery_refuses_an_unexplained_scope_change_before_calling(self):
        runner, cli, mapping = self.item_recovery("OK|1\nE|review")
        del mapping["items"]["21"]
        with self.assertRaisesRegex(claude_cli.StopRun, "scope differs"):
            runner.item_review(mapping)
        self.assertEqual(cli.calls, [])


class Planning(unittest.TestCase):
    def test_recovered_batch_is_a_planning_checkpoint_with_unchanged_origin(self):
        with tempfile.TemporaryDirectory() as path:
            original = Path(path) / "batch-0002"
            recovery = original / "recovery"
            blocked = original / "quarantine/blocked.json"
            extract.write(blocked, {"reason": "original episode"})
            originals = controller.file_hashes(original, ["quarantine/blocked.json"])
            pages = [f"HUM-01-p{n:04d}" for n in range(71, 77)]
            extract.write(recovery / "plan.json", {"pages": pages, "recovery": {
                "origin_request": "TGEO-932", "originals": originals}})
            result = {"pass": True, "state": "pending_editorial_review",
                      "gate": {"pass": True}, "usage": {"pages_complete": pages}}
            with self.assertRaises(claude_cli.StopRun):
                controller.completed_checkpoint(original)
            extract.write(recovery / "complete.json", result)
            self.assertEqual(controller.completed_checkpoint(original), recovery)
            extract.write(blocked, {"reason": "changed"})
            with self.assertRaises(claude_cli.StopRun):
                controller.completed_checkpoint(original)

    def test_selects_first_unread_window_and_pins_source_changes(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            here = root / "extraction"
            runs = here / "controller-runs"
            out = runs / "batch-0001"
            pages = [f"HUM-01-p{n:04d}" for n in range(1, 10)]
            for name, used in (("pilot", []), ("pilot2", []), ("rollout1", [pages[0]]), ("rollout2", [pages[1]])):
                extract.write(here / name / "selection.json", {"pages": [{"page_id": p} for p in used]})
            rows = [{"page_id": p, "disposition": "pending_extraction",
                     "signals": {"thai": 500, "reference_cues": 0}} for p in pages]
            with (patch.object(controller, "HERE", here), patch.object(controller, "RUNS", runs),
                  patch.object(extract, "ledger", return_value=rows),
                  patch.object(pipeline, "scored", return_value=({}, {"formula": 0})),
                  patch.object(pipeline, "complexity", return_value="prose")):
                planned, seed = controller.selection(out)
                selected, _ = controller.selection(out, first_page=pages[3])
                self.assertEqual(selected["batches"][0]["pages"], pages[3:9])
                with self.assertRaises(claude_cli.StopRun):
                    controller.selection(out, first_page=pages[1])
            self.assertEqual(planned["batches"][0]["pages"], pages[2:8])
            self.assertEqual(planned["context_pages"], [pages[1], pages[8]])
            self.assertEqual(seed, registry.PATH)
            for file in ("selection.json", "registry-seed.json", f"packets/{controller.BATCH}.txt",
                         f"packets/{controller.BATCH}.map.json"):
                extract.write(out / file, "original")
            before = controller.frozen_inputs(out)
            extract.write(out / "selection.json", "changed")
            self.assertNotEqual(controller.frozen_inputs(out), before)


if __name__ == "__main__":
    unittest.main()

