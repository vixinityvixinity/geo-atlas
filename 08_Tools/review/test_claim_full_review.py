"""Run offline with python -B -X utf8 08_Tools/review/test_claim_full_review.py."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "extraction"))
import claim_full_review as full
import claim_verdicts as policy
import fill_preview as preview

ROW = dict(id="TGC-test", subject="Lake", branch="physical", batch=2, statement="All lakes are deep.",
           quote="Some lakes are deep.", url="https://example.org/lakes")
FIX = "Some lakes are deep."


def response(data):
    return dict(content=[dict(type="text", text=json.dumps(data))], stop_reason="end_turn",
                usage=dict(input_tokens=200, output_tokens=100))


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(full, "OUT", Path(tmp.name) / "audit"))
        self.enterContext(patch.dict(full.os.environ, ANTHROPIC_API_KEY="only-a-test"))
        self.enterContext(patch.object(full.time, "sleep"))
        self.post = self.enterContext(patch.object(full.audit, "post"))
        self.rows = [ROW, dict(ROW, id="TGC-other")]
        self.state = full.start(self.rows, set(), {})

    def test_reservation_across_restarts_and_phases(self):
        self.post.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            full.checkpoint(self.state, "batch-01", self.rows)
        state = full.start(self.rows, set(), {})
        reserve = full.audit.spent(state)
        self.assertGreater(reserve, 1400)
        with patch.object(full, "CAP", reserve * 2 - 1), self.assertRaises(SystemExit):
            full.checkpoint(state, "retest", self.rows)
        self.post.assert_called_once()
        with self.assertRaises(SystemExit):
            full.start(self.rows[::-1], set(), {})

    def test_partial_and_invalid_retries(self):
        bad = response({"0": ["maybe", "uncertain"]})
        good = response({"0": ["corrected", FIX]})
        self.post.side_effect = [bad, good, KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            full.checkpoint(self.state, "batch-01", self.rows, size=1)
        self.assertEqual([a["micro_usd"] for a in self.state["attempts"][:2]], [1400, 1400])
        self.post.side_effect = [HTTPError(ROW["url"], 429, "", {}, None), good]
        answers = full.checkpoint(self.state, "batch-01", self.rows, size=1)
        self.assertEqual(set(answers), {r["id"] for r in self.rows})
        self.assertEqual(self.post.call_count, 5)
        body = json.loads(self.post.call_args.args[0])
        self.assertEqual(body["system"], full.audit.SYSTEM)
        for field in ("subject", "quote", "url", "statement"):
            self.assertIn(ROW[field], body["messages"][0]["content"])
        self.assertEqual(answers, full.checkpoint(self.state, "batch-01", self.rows, size=1))
        self.assertEqual(self.post.call_count, 5)
        with self.assertRaises(SystemExit):
            full.checkpoint(self.state, "batch-01", self.rows, extra="different", size=1)

    def test_duplicate_or_truncated_response(self):
        dup = response({})
        dup["content"][0]["text"] = '{"0":["wrong","a"],"0":["supported","b"]}'
        short = dict(response({"0": ["supported", "ok"]}), stop_reason="max_tokens")
        self.post.side_effect = [dup, short, response({"0": ["unsure", "fragment"]})]
        actual = full.ask(self.state, "retest/0", [ROW])
        self.assertEqual(actual[ROW["id"]][0], "unsure")
        self.assertEqual(full.audit.spent(self.state), 4200)


class DecisionTests(unittest.TestCase):
    def test_only_verified_substantive_edits(self):
        pair = ["corrected", FIX]
        verified = ["supported", "exact"]
        decision = full.decide(ROW, pair, verified, "previous finding")
        self.assertEqual(policy.project(ROW, decision), FIX)
        for field in ("url", "statement", "quote", "subject", "batch"):
            with self.assertRaises(ValueError):
                policy.project(dict(ROW, **{field: "different"}), decision)
        with self.assertRaises(ValueError):
            policy.project(ROW, dict(decision, replacement="Another sentence."))
        for check in (None, ["corrected", "change it"], ["wrong", "no"], ["unsure", "fragment"]):
            self.assertEqual(full.decide(ROW, pair, check, None)["verdict"], "unsure")
        for text in ("", "Replace the claim", ROW["statement"], "all lakes are deep"):
            self.assertEqual(full.decide(ROW, ["corrected", text], verified, None)["verdict"], "unsure")

    def test_regression_overrules_missed_original(self):
        pair = ["supported", "ok"]
        rows = [dict(ROW, id=str(i)) for i in range(300)]
        first = {r["id"]: pair for r in rows}
        with patch.object(full, "CAP", 1):
            chosen = full.select_scope({"attempts": []}, rows, {"27": "review"}, first)
        self.assertEqual(chosen, [rows[27]])
        hold = full.decide(ROW, pair, None, "review")
        self.assertEqual(hold["verdict"], "unsure")
        self.assertIsNone(policy.project(ROW, hold))
        with self.assertRaises(ValueError):
            policy.project(ROW, dict(hold, verdict="supported"))

    def test_disjoint_draw_uses_projected_text(self):
        rows = [dict(ROW, id=str(i)) for i in range(240)]
        choices = {r["id"]: full.decide(r, ["corrected", FIX], ["supported", "ok"], None)
                   for r in rows}
        choices["0"] = full.decide(rows[0], ["wrong", "conflict"], None, None)
        choices["1"] = full.decide(rows[1], ["unsure", "gap"], None, None)
        exclude = {str(i) for i in range(2, 40)}
        sampled = full.draw(rows, choices, exclude)
        self.assertEqual(sampled, full.draw(rows[::-1], choices, exclude))
        self.assertEqual({r["id"] for r in sampled}, {str(i) for i in range(40, 240)})
        self.assertTrue(all(r["statement"] == FIX for r in sampled))
        self.assertEqual(rows[-1]["statement"], ROW["statement"])


@unittest.skipUnless(policy.FILE.exists(), "No published verdicts")
class PublishedTests(unittest.TestCase):
    def test_projection_coverage_and_integrity(self):
        batches, candidates = preview.inputs(preview.PROPOSALS / "full-concepts-01")
        projected, decisions = policy.apply(batches, candidates)
        ids, known = full.original()
        self.assertEqual(len(decisions), 10679)
        self.assertTrue(all(decisions[i]["verdict"] != "supported" for i in known))
        self.assertIs(projected["gapfill-01"], batches["gapfill-01"])
        self.assertIs(projected["core-concepts-01"], batches["core-concepts-01"])
        source = {c["provisional_id"]: c for k, d in batches.items() if k.startswith("batch-")
                  for c in d["claims"]}
        kept = {c["provisional_id"]: c for k, d in projected.items() if k.startswith("batch-")
                for c in d["claims"]}
        checks = json.loads((full.OUT / "checks.json").read_bytes())["answers"]
        for key, d in decisions.items():
            self.assertEqual(key in kept, d["verdict"] in ("supported", "corrected"))
            if d["verdict"] == "corrected":
                self.assertEqual(checks[key][0], "supported")
                self.assertEqual(kept[key]["statement"], d["replacement"])
                self.assertEqual(kept[key]["original_statement"], source[key]["statement"])
                self.assertEqual(kept[key]["evidence"], source[key]["evidence"])
        sample = json.loads((full.OUT / "sample.json").read_bytes())["sample"]
        self.assertEqual(len({r["id"] for r in sample}), 200)
        self.assertTrue(ids.isdisjoint({r["id"] for r in sample}))
        self.assertEqual([r["id"] for r in sample],
                         [r["id"] for r in full.draw(full.audit.population(), decisions, ids)])
        for r in sample:
            self.assertEqual(r["statement"], kept[r["id"]]["statement"])
        state = json.loads((full.OUT / "usage.json").read_bytes())
        self.assertLessEqual(full.audit.spent(state), full.CAP)
        for attempt in state["attempts"]:
            if attempt["status"] == "ok":
                self.assertEqual(attempt["micro_usd"],
                                 2 * attempt["input_tokens"] + 10 * attempt["output_tokens"])


if __name__ == "__main__":
    unittest.main()
