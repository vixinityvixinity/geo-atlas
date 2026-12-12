import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_pr as pr


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        pr.git("init", "-q")
        self.commit({"README.md": "old\n"})

    def commit(self, files):
        for name, value in files.items():
            path = Path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value, encoding="utf8")
        pr.git("add", "-A")
        pr.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
               "commit", "-qm", "fixture", "--no-gpg-sign")

    def scan(self, files):
        self.commit(files)
        return pr.scan(*pr.resolve("HEAD~1..HEAD"))

    def verdict(self, result, status="pass"):
        return pr.report("a", "b", result, [("tests", status)], "off", False)[0]

    def test_secret_patterns(self):
        self.assertIsNone(pr.SECRET.search(Path(pr.__file__).read_text(encoding="utf8")))
        self.assertTrue(pr.SECRET.search("password=" + "a"*12))
        self.assertTrue(pr.SECRET.search("-----BEGIN " + "RSA PRIVATE KEY-----"))

    def test_docs(self):
        result = self.scan({"README.md": "risk-reduction-strategies\n"})
        self.assertFalse(result.visual)
        self.assertIn("merge-ready", self.verdict(result))
        self.assertIn("needs fixes", self.verdict(result, "FAIL"))
        self.assertIn("needs owner", pr.report("a", "b", result, [], "off", False)[0])

    def test_rules(self):
        Path("README.md").unlink()
        result = self.scan({"03_Atlas_Core/data/nodes.json": "G000100\n",
                            ".github/workflows/publish.yml": "run\n",
                            "04_Website/test.js": "x\n" * 1001})
        self.assertTrue(result.visual and result.science)
        for expected in ("needs owner", "+1 G000100", "workflow/deploy", "deleted", "large diff"):
            self.assertIn(expected, self.verdict(result))

    @patch.object(pr, "request")
    def test_sensitive(self, api):
        key = "sk-" + "ant-" + "x" * 30
        result = self.scan({"deploy.py": key})
        self.assertIn("needs fixes", self.verdict(result))
        self.assertNotIn(key, self.verdict(result))
        pr.model_review(result, True, Decimal(".30"))
        api.assert_not_called()

    @patch.object(pr, "request")
    def test_budgets(self, api):
        result = self.scan({"deploy.py": "changed"})
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            self.assertIn("no key", pr.model_review(result, True, Decimal(".30"))[0])
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "dummy"}):
            pr.model_review(result, False, Decimal(".30"))
            pr.model_review(result, True, Decimal(".00001"))
            api.assert_not_called()
            api.return_value = {"input_tokens": 5000000}
            pr.model_review(result, True, Decimal(".30"))
            api.assert_called_once()
            self.assertEqual(api.call_args.args[0], "/count_tokens")

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "dummy"})
    @patch.object(pr, "request")
    def test_routing_and_usage(self, api):
        result = self.scan({"deploy.py": "flagged\n", "README.md": "private unrelated\n"})
        reply = {"usage": {"input_tokens": 100, "output_tokens": 20},
                 "stop_reason": "end_turn", "content": [{"text": "OK"}]}
        for science, model, paid in [(False, pr.HAIKU, "0.000020"), (True, pr.SONNET, "0.000400")]:
            result.science = science
            api.side_effect = [{"input_tokens": 100}, reply]
            note, concern = pr.model_review(result, True, Decimal(".30"))
            self.assertFalse(concern)
            self.assertIn(paid, note)
            payload = api.call_args.args[1]
            self.assertEqual(payload["model"], model)
            self.assertNotIn("private unrelated", str(payload))
            self.assertIn("flagged", str(payload))

    @patch.object(pr.sp, "run")
    def test_commands(self, run):
        run.return_value = subprocess.CompletedProcess([], 0)
        for visual in (False, True):
            jobs = dict(pr.checks(".", "deadbeef", visual))
            self.assertEqual("release touch" in jobs, visual)
            self.assertEqual("world layout" in jobs, visual)
            self.assertIn("rebuild --check-drift", jobs)


if __name__ == "__main__":
    unittest.main()
