import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claim_sample_review as audit


class PublishedReviewTests(unittest.TestCase):
    @unittest.skipUnless(audit.RESULT.exists(), "No saved review")
    def test_saved_results(self):
        state = json.loads(audit.RESULT.read_bytes())
        rows = state["sample"]
        expected = audit.sample(audit.population(), state["seed"])
        self.assertEqual(expected, [{k: r[k] for k in original}
                                    for r, original in zip(rows, expected, strict=True)])
        completed = []
        for attempt in state["attempts"]:
            if attempt["status"] == "ok":
                completed.extend(attempt["ids"])
                self.assertEqual(attempt["micro_usd"],
                                 2 * attempt["input_tokens"] + 10 * attempt["output_tokens"])
        self.assertCountEqual(completed, [r["id"] for r in rows if "verdict" in r])
        for r in rows:
            if "verdict" in r:
                self.assertIn(r["verdict"], audit.VERDICTS)
                self.assertTrue(r["reason"].strip())
        self.assertLessEqual(audit.spent(state), audit.CAP)
        self.assertEqual(audit.report(state), audit.RESULT.with_suffix(".md").read_text(encoding="utf8"))


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = audit.population()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "results.json"
        self.enterContext(patch.object(audit, "RESULT", self.path))
        self.enterContext(patch.dict(audit.os.environ, ANTHROPIC_API_KEY="dummy"))
        self.enterContext(patch.object(audit.time, "sleep"))
        self.post = self.enterContext(patch.object(audit, "post"))

    def test_draw(self):
        chosen = audit.sample(self.rows, 83)
        self.assertEqual(len({r["id"] for r in chosen}), 400)
        self.assertEqual(chosen, audit.sample(self.rows[::-1], 83))
        self.assertNotEqual(chosen, audit.sample(self.rows, 84))
        def cells(rows):
            return {(r["branch"], r["batch"]) for r in rows}
        self.assertEqual(cells(chosen), cells(self.rows))

    def test_interval(self):
        rows = [dict(population=10, drawn=10, verdict="supported") for _ in range(10)]
        self.assertAlmostEqual(audit.estimate(rows)[2], 0.27753, places=5)
        rows.append(dict(population=10, drawn=1, verdict="corrected"))
        self.assertAlmostEqual(audit.estimate(rows)[0], .5)

    def test_invalid_answers(self):
        for data in ({}, {"x": ["ok", "why"]}, {"x": ["wrong", " "]}, {"y": ["unsure", "no"]}):
            with self.assertRaises(ValueError):
                audit.parse(dict(stop_reason="end_turn", content=[
                    dict(type="text", text=json.dumps(data))]), ["x"])

    def test_crash_retry_resume_and_cap(self):
        self.post.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            audit.run(83, True)
        state = json.loads(self.path.read_bytes())
        reserved = audit.spent(state)
        self.assertGreater(reserved, 0)
        with patch.object(audit, "CAP", 2 * reserved - 1), self.assertRaises(SystemExit):
            audit.run(83, True)
        self.post.assert_called_once()
        first = state["sample"][:10]
        body = json.loads(self.post.call_args.args[0])
        sent = json.loads(body["messages"][0]["content"])
        for actual, source in zip(sent, first, strict=True):
            for k in ("id", "statement", "quote", "url"):
                self.assertEqual(actual[k], source[k])
        reply = {r["id"]: ["supported", "quote matches"] for r in first}
        self.post.side_effect = [TimeoutError(), dict(usage=dict(input_tokens=50, output_tokens=20),
            stop_reason="end_turn", content=[dict(type="text", text=json.dumps(reply))]), KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            audit.run(83, True)
        state = json.loads(self.path.read_bytes())
        self.assertEqual(state["attempts"][2]["micro_usd"], 300)
        self.assertEqual(state["attempts"][1]["micro_usd"], reserved)
        self.assertNotIn(first[0]["id"], state["attempts"][-1]["ids"])
        self.assertIn("pending", audit.report(state))
        with self.assertRaises(SystemExit):
            audit.run(84, True)


if __name__ == "__main__":
    unittest.main()
