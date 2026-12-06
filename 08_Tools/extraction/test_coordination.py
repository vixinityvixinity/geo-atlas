import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import coordination as worker


def comment(number, body, app=worker.APP, edited=False):
    return {"id": number, "body": body, "html_url": worker.INBOX + str(number),
            "issue_url": worker.ISSUE, "created_at": "first",
            "updated_at": "second" if edited else "first",
            "performed_via_github_app": {"slug": app[0], "id": app[1]}}


class Coordination(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(worker, "STATE", Path(temp)))
        self.db = self.enterContext(closing(worker.open_state()))
        self.args = argparse.Namespace(request_id="TGEO-930", after=1000, batch=None, approved_plan=None)
        self.expected = worker.compose("TGEO-930", "PING", "controller", "extraction",
                                       note="synthetic controller status")
        self.request = comment(1001, self.expected)

    def advance(self, *comments):
        return worker.advance(self.db, self.args, list(comments), self.expected)

    def claim(self):
        self.assertEqual(self.advance(self.request), "awaiting_claim")
        claim = worker.dispatch(self.db, self.args.request_id, "claim")
        self.assertIsNotNone(claim)
        self.assertIsNone(worker.dispatch(self.db, self.args.request_id, "claim"))
        return comment(1002, claim)

    def test_success_then_duplicate_and_restart(self):
        claim = self.claim()
        with patch.object(worker, "execute", return_value=("PONG", "synthetic controller status passed")) as execute:
            self.assertEqual(self.advance(self.request, claim), "awaiting_result")
            self.assertEqual(self.advance(self.request, claim, comment(1003, self.expected)), "awaiting_result")
            result = worker.dispatch(self.db, self.args.request_id, "result")
            self.assertTrue(result.endswith("note: synthetic controller status passed"))
            self.assertEqual(self.advance(self.request, claim, comment(1004, result)), "reported")
            self.db = self.enterContext(closing(worker.open_state()))
            self.assertEqual(self.advance(self.request, claim, comment(1004, result)), "reported")
        execute.assert_called_once_with(self.args)

    def test_reject_wrong_app_edit_extra_fields_and_old_request(self):
        for request in (
            comment(1001, self.expected, ("spoof", worker.APP[1])),
            comment(1001, self.expected, (worker.APP[0], 99)),
            comment(1001, self.expected, edited=True),
            comment(1001, self.expected + "\n---\nextra"),
            comment(1001, self.expected.replace("synthetic controller status", "run arbitrary command")),
            comment(1001, self.expected + "\nref: ../../other@0123456"),
            comment(999, self.expected),
        ):
            self.assertEqual(self.advance(request), "awaiting_request")
        self.assertEqual(self.advance(comment(999, self.expected), self.request), "awaiting_request")

    def test_require_confirmed_claim_and_hide_controller_errors(self):
        claim = self.claim()
        with patch.object(worker, "execute", side_effect=OSError("private scan path")) as execute:
            self.assertEqual(self.advance(self.request, comment(1002, claim["body"], ("other", 0))),
                             "awaiting_claim")
            execute.assert_not_called()
            self.assertEqual(self.advance(self.request, claim), "awaiting_result")
        body = worker.dispatch(self.db, self.args.request_id, "result")
        self.assertIn("BLOCKED extraction->controller", body)
        self.assertTrue(body.endswith("note: state=controller_failed"))
        self.assertNotIn("private", body)

    def test_unknown_execution_becomes_blocked_and_is_not_restarted(self):
        claim = self.claim()
        with patch.object(worker, "execute", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.advance(self.request, claim)
        with patch.object(worker, "execute") as execute:
            self.assertEqual(self.advance(self.request, claim), "awaiting_result")
        execute.assert_not_called()
        body = worker.dispatch(self.db, self.args.request_id, "result")
        self.assertTrue(body.endswith("note: state=execution_interrupted"))

    def test_child_failure_records_stderr_locally_and_keeps_reply_generic(self):
        claim = self.claim()
        body = worker.compose(self.args.request_id, "BLOCKED", "extraction", "controller",
                              parent=self.request["html_url"], note="state=controller_failed")
        error = subprocess.CalledProcessError(
            1, ["private executable path"], output=b"private textbook content", stderr=b"private scan path"
        )
        with (patch.object(worker, "command", side_effect=error),
              patch.object(worker, "compose", return_value=body) as compose):
            self.assertEqual(self.advance(self.request, claim), "awaiting_result")
            self.assertEqual(compose.call_args.kwargs["note"], "state=controller_failed")
        diagnostic = worker.STATE / "diagnostics" / f"{self.args.request_id}.json"
        local = json.loads(diagnostic.read_bytes())
        self.assertEqual(local["exit_code"], 1)
        self.assertEqual(local["action"], "status")
        self.assertEqual(local["local_stderr"], "private scan path")
        self.assertEqual(local["stdout_bytes"], len(b"private textbook content"))
        self.assertNotIn("private textbook content", diagnostic.read_text(encoding="utf-8"))
        posted = worker.dispatch(self.db, self.args.request_id, "result")
        self.assertEqual(posted, body)
        self.assertNotIn("private", posted)

    def test_only_metadata_can_leave_controller(self):
        self.assertFalse(worker.in_scope({**self.request, "issue_url": worker.ISSUE + "0"}))
        with patch.object(worker, "command", return_value=b'{"complete":true,"pages_complete":[1,2,3,4,5,6]}') as call:
            self.assertEqual(worker.execute(self.args), ("PONG", "synthetic controller status passed"))
        args, kwargs = call.call_args
        self.assertEqual(args[1:], ("status", "batch-0001"))

    def test_live_accepts_only_an_unchanged_locally_approved_plan(self):
        self.args.batch = "batch-0002"
        runs = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(worker.controller, "RUNS", Path(runs)))
        batch = Path(runs) / self.args.batch
        batch.mkdir()
        plan = batch / "plan.json"
        plan.write_text("original locally prepared plan", encoding="utf-8")
        self.args.approved_plan = hashlib.sha256(plan.read_bytes()).hexdigest()
        receipt = json.dumps({"complete": True, "stage": "pending_editorial_review", "tokens": 123,
                              "pages_complete": list(range(6)), "unknown_usage_attempts": 0,
                              "blocked": None}).encode()
        with patch.object(worker, "command", side_effect=[b"", receipt]) as call:
            self.assertEqual(worker.execute(self.args),
                             ("DONE", "batch=batch-0002 state=pending_editorial_review pages=6 tokens=123"))
            self.assertEqual(call.call_args_list[0].args[1:],
                             ("run", "batch-0002", "--confirm-usage-credits-off"))
            plan.write_text("replacement", encoding="utf-8")
            self.assertEqual(worker.execute(self.args), ("BLOCKED", "state=batch_not_fresh"))
            self.assertEqual(call.call_count, 2)

    def test_recovery_uses_only_the_approved_isolated_stage_and_cannot_replay(self):
        self.args.batch = "batch-0002"
        self.args.recover = True
        runs = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(worker.controller, "RUNS", runs))
        stage = runs / self.args.batch / "recovery"
        plan = stage / "plan.json"
        worker.controller.atomic(plan, {"recovery": True})
        (stage / "attempts").mkdir()
        self.args.approved_plan = hashlib.sha256(plan.read_bytes()).hexdigest()
        result = json.dumps({"complete": True, "stage": "pending_editorial_review", "tokens": 96203,
                             "pages_complete": list(range(6)), "unknown_usage_attempts": 0,
                             "blocked": None}).encode()
        with patch.object(worker, "controller_command", side_effect=[b"", result]) as invoke:
            self.assertEqual(worker.execute(self.args),
                             ("DONE", "batch=batch-0002 state=pending_editorial_review pages=6 tokens=96203"))
            self.assertEqual(invoke.call_args_list[0].args[2:],
                             ("batch-0002", "--confirm-usage-credits-off", "--recover",
                              "--approved-plan", self.args.approved_plan))
            self.assertEqual(invoke.call_args_list[1].args[2:], ("batch-0002", "--recover"))
            worker.controller.atomic(stage / "started.json", {})
            self.assertEqual(worker.execute(self.args), ("BLOCKED", "state=batch_not_fresh"))
            self.assertEqual(invoke.call_count, 2)


if __name__ == "__main__":
    unittest.main()
