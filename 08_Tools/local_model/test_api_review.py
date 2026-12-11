"""Offline tests for api_review.py: a fake client stands in for the API."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import api_review as ar


def record(i, gloss, lines=(2,), text="line", page="HUM-09-p0040"):
    return {"id": f"x{i}", "page_id": page, "item_type": "fact", "gloss_en": gloss, "terms": {},
            "source_text": text, "staging": {"run": "r", "flags": []},
            "provenance": {"reconstruction": {"lines": [{"page_id": page, "n": n} for n in lines]}}}


class FakeClient:
    def __init__(self, replies, stop="end_turn"):
        self.replies, self.stop, self.requests = list(replies), stop, []
        self.messages = self

    @contextlib.contextmanager
    def stream(self, **request):
        self.requests.append(request)
        usage = SimpleNamespace(input_tokens=100, output_tokens=10, cache_creation_input_tokens=0,
                                cache_read_input_tokens=0)
        message = SimpleNamespace(usage=usage, stop_reason=self.stop,
                                  content=[SimpleNamespace(type="text", text=self.replies.pop(0))])
        yield SimpleNamespace(get_final_message=lambda: message)


class FilterTests(unittest.TestCase):
    def test_noncontent(self):
        index = {1: "ดัชนี (Index)", 2: "สาเหตุ (cause)"}
        self.assertEqual(ar.noncontent(record(1, "g"), index), "index")
        answers = {1: "คำเฉลยชวนคิด", 2: "1\\. ภาพ (a)", 3: "body"}
        self.assertEqual(ar.noncontent(record(1, "g", text="1\\. ภาพ (a)"), answers), "answer_key")
        self.assertIsNone(ar.noncontent(record(1, "g", (3,), "body"), answers))
        refs = {1: "body text", 2: "เอกสารอ้างอิง", 3: "Smith 2010"}
        self.assertEqual(ar.noncontent(record(1, "g", (3,)), refs), "references")
        self.assertIsNone(ar.noncontent(record(1, "g", (1,)), refs))
        self.assertIsNone(ar.noncontent(record(1, "g"), {1: "บทที่ 3", 2: "ภูมิอากาศ"}))


class RepairTests(unittest.TestCase):
    def test_duplicate_and_backwards_range(self):
        text, notes = ar.repair("F|2|g=a|l=3-4\nR|2|quiz\nF|1|g=b|l=27-4\nE|review")
        self.assertEqual(text.splitlines(), ["R|2|quiz", "F|1|g=b", "E|review"])
        self.assertEqual(sorted(notes), [1, 2])


class RunTests(unittest.TestCase):
    def run_chunk(self, client, folder):
        items = [record(1, "Rain is common."), record(2, "There are 5 zones."), record(3, "Bad.")]
        paths = lambda name: (folder, folder / name)
        loaded = ar.extract.load
        load = lambda p: items if Path(p).name == "inventory.json" else loaded(p)
        with mock.patch.object(ar.cr, "paths", paths), mock.patch.object(ar.extract, "load", load), \
                mock.patch.object(ar.cr, "transcript", lambda item: {2: "line"}), \
                mock.patch.object(ar, "image_block", lambda page: {"type": "text", "text": "img"}), \
                mock.patch.object(ar.st, "OUT", folder), mock.patch("sys.stdout", io.StringIO()):
            ar.run_chunk(client, "02", "medium")

    def test_run_resume_and_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            client = FakeClient(["R|3|not content\nE|review", "X|2|scan shows 6\nE|numbers"])
            self.run_chunk(client, folder)
            decisions = ar.extract.load(folder / "02.decisions.json")
            self.assertEqual(decisions["x3"]["action"], "reject")
            self.assertEqual(decisions["x2"]["number_check"]["result"], "mismatch")
            reviewed = ar.extract.load(folder / "02.reviewed.json")
            self.assertEqual(reviewed[1]["staging"]["flags"], ["number_mismatch"])
            self.assertEqual([r["model"] for r in client.requests], [ar.SONNET, ar.HAIKU])
            self.assertEqual(len((folder / "api-review" / "usage.jsonl").read_text().splitlines()), 2)
            again = FakeClient([])
            self.run_chunk(again, folder)
            self.assertEqual(again.requests, [])

    def test_cut_off_reply_is_not_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaises(SystemExit):
                self.run_chunk(FakeClient(["R|3|x"], stop="max_tokens"), folder)
            self.assertFalse((folder / "02.compact.out.txt").exists())
            self.assertFalse((folder / "02.decisions.json").exists())


if __name__ == "__main__":
    unittest.main()
