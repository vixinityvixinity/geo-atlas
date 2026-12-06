from argparse import Namespace
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import coordination as worker
import coordination_service as service
from coordination_github import AppTransport, SLUG, TransportError, approved_message
from test_coordination import comment


class Scratch:
    identity = (SLUG, 543210)

    def __init__(self, request):
        self.history = [request]
        self.sent = []
        self.drop_response = False

    def authorized(self):
        return "fixture-only"

    def comments(self):
        return list(self.history)

    def publish(self, body):
        self.sent.append(body)
        self.history.append(comment(1001 + len(self.sent), body, self.identity))
        if self.drop_response:
            self.drop_response = False
            raise TransportError("synthetic lost response after server accepted the post")


class Service(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.state = Path(tmp)
        self.enterContext(patch.object(worker, "STATE", self.state))
        self.args = Namespace(request_id="TGEO-932", after=1000, hours=1, batch=None,
                              manifest_ref=None, manifest_sha256=None, confirm_usage_credits_off=False)
        service.authorize(self.args)
        self.approval = next(service.approvals(self.state))
        expected = service.expected_request(self.approval)
        self.remote = Scratch(comment(1001, expected))

    def tick(self, db, may_start=True):
        return service.step(db, self.approval, self.remote, self.remote.comments(), may_start=may_start)

    def test_one_unexpired_recovery_approval_is_persisted(self):
        request = Namespace(request_id="TGEO-934", after=1000, hours=1, batch="batch-0002", recover=True,
                            manifest_ref="MANIFEST.json@" + "b" * 40, manifest_sha256="c" * 64,
                            confirm_usage_credits_off=True)
        with (patch.object(service, "load_installation", return_value={"terminal_usage_version": 1}),
              patch.object(worker, "approve_plan", return_value="a" * 64)):
            service.authorize(request)
            self.assertTrue(next(row for row in service.approvals(self.state) if row.request_id == "TGEO-934").recover)
            request.request_id = "TGEO-935"
            with self.assertRaisesRegex(ValueError, "unexpired recovery"):
                service.authorize(request)
        self.assertFalse((self.state / "approvals" / "TGEO-935.json").exists())

    def test_live_terminal_usage_survives_restart_and_duplicate_delivery(self):
        self.approval.batch = "batch-0002"
        self.approval.approved_plan = "a" * 64
        self.approval.manifest_ref = "MANIFEST.json@" + "b" * 40
        self.approval.manifest_sha256 = "c" * 64
        expected = service.expected_request(self.approval)
        self.remote = Scratch(comment(1001, expected))
        self.remote.usage_v1 = True
        runs = self.state / "runs"
        worker.controller.atomic(runs / "batch-0002" / "plan.json", {"token_limit": 250_000})
        self.enterContext(patch.object(worker.controller, "RUNS", runs))
        with closing(worker.open_state()) as db:
            self.tick(db)
            with patch.object(worker, "execute", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    self.tick(db)
        folder = runs / "batch-0002" / "attempts" / "01"
        worker.controller.atomic(folder / "request.json", {"stage": "extract"})
        (folder / "stdout.jsonl").write_text(
            '{"type":"assistant","message":{"id":"test","usage":{"input_tokens":7}}}\n', encoding="utf-8")
        with closing(worker.open_state()) as db, patch.object(worker, "execute") as execute:
            with patch.object(worker.controller, "exclusive", side_effect=worker.controller.StopRun):
                self.assertEqual(self.tick(db), "running")
                self.assertEqual(len(self.remote.sent), 1)
            self.remote.drop_response = True
            with self.assertRaises(TransportError):
                self.tick(db)
            execute.assert_not_called()
        body = self.remote.sent[-1]
        self.assertTrue(body.endswith("state=execution_interrupted tokens=7 attempts=1 unknown_usage=1 token_limit=below"))
        self.assertTrue(approved_message(body))
        self.assertFalse(approved_message(body.replace("unknown_usage=1", "unknown_usage=2")))
        self.assertFalse(approved_message(body + " raw=C:/private"))
        worker.controller.atomic(folder / "exit.json", {"code": 0})
        with closing(worker.open_state()) as db:
            self.assertEqual(self.tick(db), "reported")
            self.assertEqual(db.execute("SELECT result FROM requests").fetchone()[0], body)
        self.assertEqual(len(self.remote.sent), 2)

    def test_done_and_blocked_usage_notes_and_legacy_are_allowed(self):
        self.approval.batch = "batch-0002"
        runs = self.state / "runs"
        worker.controller.atomic(runs / "batch-0002" / "plan.json", {})
        self.enterContext(patch.object(worker.controller, "RUNS", runs))
        done = "batch=batch-0002 state=pending_editorial_review pages=6 tokens=15"
        report = {"tokens": 15, "attempts": 1, "unknown_usage_attempts": 0, "limits": {"tokens": "below"}}
        with patch.object(worker.controller, "status", return_value=report):
            self.assertEqual(worker.terminal_usage(self.approval, "DONE", done),
                             ("DONE", done + " attempts=1 unknown_usage=0 token_limit=below"))
        for kind, note in [
            ("DONE", done),
            ("DONE", done + " attempts=1 unknown_usage=0 token_limit=below"),
            ("BLOCKED", "state=controller_failed"),
            worker.terminal_usage(self.approval, "BLOCKED", "state=controller_failed"),
        ]:
            body = worker.compose("TGEO-932", kind, "extraction", "controller", parent=worker.INBOX + "1001", note=note)
            self.assertTrue(approved_message(body), body)
        with patch.object(worker.controller, "status", side_effect=OSError("private path")):
            self.assertEqual(worker.terminal_usage(self.approval, "BLOCKED", "state=controller_failed"),
                             ("BLOCKED", "state=controller_failed tokens=0 attempts=unknown "
                                         "unknown_usage=unknown token_limit=unknown"))

    def test_independent_worker_reconciles_claim_and_terminal_after_lost_responses(self):
        result = ("PONG", "synthetic controller status passed")
        with patch.object(worker, "execute", return_value=result) as execute:
            with closing(worker.open_state()) as db:
                self.remote.drop_response = True
                with self.assertRaises(TransportError):
                    self.tick(db)
            # Reopen the journal as a new scheduled pass would. The claim is confirmed
            # from history rather than posted a second time.
            with closing(worker.open_state()) as db:
                self.remote.history.append(comment(1009, self.remote.history[0]["body"]))
                self.remote.drop_response = True
                with self.assertRaises(TransportError):
                    self.tick(db)
            with closing(worker.open_state()) as db:
                self.assertEqual(self.tick(db), "reported")
                self.assertEqual(self.tick(db), "reported")
            execute.assert_called_once()
        self.assertEqual(len(self.remote.sent), 2)
        self.assertIn("CLAIM extraction->controller", self.remote.sent[0])
        self.assertIn("PONG extraction->controller", self.remote.sent[1])

    def test_shutdown_and_restart_after_interrupt_does_not_execute_again(self):
        with closing(worker.open_state()) as db:
            self.tick(db)
            with patch.object(worker, "execute", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    self.tick(db)
        (self.state / service.STOP).touch()
        open_transport = Mock()
        report = Mock()
        service.serve(2, open_transport, report=report)
        open_transport.assert_not_called()
        report.assert_called_once_with("stopped")
        (self.state / service.STOP).unlink()
        with closing(worker.open_state()) as db, patch.object(worker, "execute") as execute:
            self.assertEqual(self.tick(db), "awaiting_result")
            self.assertEqual(self.tick(db), "reported")
            execute.assert_not_called()
        self.assertTrue(self.remote.sent[-1].endswith("state=execution_interrupted"))

    def test_network_failure_before_post_and_expired_claim(self):
        with closing(worker.open_state()) as db:
            with patch.object(self.remote, "authorized", side_effect=TransportError):
                with self.assertRaises(TransportError):
                    self.tick(db)
            self.assertEqual(db.execute("SELECT claim_dispatched FROM requests").fetchone()[0], 0)
            self.tick(db)
            with patch.object(worker, "execute") as execute:
                self.assertEqual(self.tick(db, may_start=False), "awaiting_result")
                execute.assert_not_called()
            self.assertEqual(self.tick(db, may_start=False), "reported")
        self.assertTrue(self.remote.sent[-1].endswith("state=authorization_expired"))

    def test_foreign_bot_cannot_claim_approved_request(self):
        with closing(worker.open_state()) as db:
            self.tick(db)
            self.remote.history[-1] = comment(1002, self.remote.sent[0], worker.APP)
            with patch.object(worker, "execute") as execute:
                self.assertEqual(self.tick(db), "awaiting_claim")
                execute.assert_not_called()
        self.assertEqual(len(self.remote.sent), 1)
        with self.assertRaisesRegex(ValueError, "already exists"):
            service.authorize(self.args)

    def test_scheduled_pass_recovers_after_a_read_outage(self):
        read = self.remote.comments
        actions = iter([Mock(side_effect=TransportError("synthetic offline")), read, read, read])
        # Drive the real scheduler loop without sleeps or a network listener.
        with patch.object(self.remote, "comments", side_effect=lambda: next(actions)()), \
             patch.object(worker, "execute", return_value=("PONG", "synthetic controller status passed")):
            report = Mock()
            service.serve(30, lambda: self.remote, report=report, sleep=lambda _: None)
        self.assertIn(("network_or_post_unconfirmed",), [call.args for call in report.call_args_list])
        self.assertEqual(report.call_args.args, ("idle",))
        self.assertEqual(len(self.remote.sent), 2)


class Transport(unittest.TestCase):
    def setUp(self):
        self.app = AppTransport({"app_id": 543210, "installation_id": 21, "repository_id": 30}, Path("fixture"))

    def test_token_requests_are_repo_and_permission_scoped(self):
        response = {"permissions": {"pull_requests": "write", "metadata": "read"}, "token": "synthetic",
                    "expires_at": "2099-01-01T00:00:00Z"}
        rows = {"total_count": 1, "repositories": [{"id": 30, "full_name": worker.REPO}]}
        replies = [{"slug": SLUG, "id": 543210}, response, rows]
        with patch("coordination_github.unprotect", return_value=b"fixture"), \
             patch("coordination_github.jwt", return_value="signed-fixture"), \
             patch.object(self.app, "request", side_effect=replies) as api:
            self.assertEqual(self.app.authorized(), "synthetic")
            self.assertEqual(self.app.authorized(), "synthetic")
            self.assertEqual(api.call_args_list[1].kwargs["body"],
                             {"repository_ids": [30], "permissions": {"pull_requests": "write"}})
        self.app.token = ""
        response["permissions"]["contents"] = "write"
        with patch("coordination_github.unprotect", return_value=b"fixture"), \
             patch("coordination_github.jwt", return_value="signed-fixture"), \
             patch.object(self.app, "request", side_effect=replies):
            with self.assertRaises(TransportError):
                self.app.authorized()

    def test_post_is_exact_and_requires_app_metadata(self):
        body = "TGEO-MSG TGEO-932 CLAIM extraction->controller\nparent: " + worker.INBOX + "1001"
        self.app.token, self.app.expires = "synthetic", time.time() + 600
        reply = comment(1002, body, self.app.identity)
        opener = Mock()
        self.app.opener = opener
        opener.open.return_value = BytesIO(json.dumps(reply).encode())
        self.app.publish(body)
        req = opener.open.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.github.com/repos/" + worker.REPO + "/issues/1/comments")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(json.loads(req.data), {"body": body})
        with self.assertRaises(ValueError):
            self.app.publish(body + "\nsecret: do not send")
        self.assertEqual(opener.open.call_count, 1)
        opener.open.return_value = BytesIO(json.dumps(comment(1002, body, worker.APP)).encode())
        with self.assertRaises(TransportError):
            self.app.publish(body)


if __name__ == "__main__":
    unittest.main()
