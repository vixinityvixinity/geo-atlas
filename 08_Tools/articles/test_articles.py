import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("articles", Path(__file__).parent / "articles.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
GOOD = """---
id: G000001
title: Geomorphology
author: grok-assisted
status: draft
needs_diagram: true
diagram_note: Landform processes
sources:
  - A real book | https://example.com/x | p. 4
---
""" + "Geomorphology studies landforms and the processes that shape them over time. " * 2


class T(unittest.TestCase):
    def check(self, text, name="G000001.md"):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / name
            p.write_text(text, "utf-8")
            return A.check_article(p, {"G000001": "Geomorphology"})[0]

    def test_good(self):
        self.assertEqual(self.check(GOOD), [])

    def test_parse(self):
        m, body = A.parse_article(GOOD)
        self.assertTrue(m["needs_diagram"])
        self.assertEqual(m["sources"][0], {"title": "A real book", "url": "https://example.com/x", "locator": "p. 4"})
        self.assertTrue(body.startswith("Geomorphology"))

    def test_bad(self):
        self.assertTrue(any("does not match" in e for e in self.check(GOOD.replace("id: G000001", "id: G000002"))))
        self.assertTrue(any("not a concept" in e for e in self.check(GOOD, "G000009.md")))
        self.assertTrue(any("source" in e for e in self.check(GOOD.replace("  - A real book | https://example.com/x | p. 4\n", ""))))
        self.assertTrue(any("https" in e for e in self.check(GOOD.replace("https://example.com/x", "http://example.com/x"))))
        self.assertTrue(any("author" in e for e in self.check(GOOD.replace("grok-assisted", "bot"))))
        self.assertTrue(any("HTML" in e for e in self.check(GOOD + "<script>x</script>")))
        self.assertTrue(any("short" in e for e in self.check(GOOD.split("---\n")[0] + "---\n" + GOOD.split("---\n")[1] + "---\nshort")))
        self.assertTrue(any("template" in e or "placeholder" in e for e in self.check(A.TEMPLATE.format(id="G000001", title="x") + "y" * 100)))
        self.assertTrue(self.check("no front matter"))

    def test_real_core(self):
        ids = A.known_ids()
        self.assertGreater(len(ids), 4000)
        self.assertTrue(any(i.startswith("NAV-") for i in ids))
        rows = A.build_rows()
        self.assertEqual(len(rows), len(ids))
        self.assertTrue(all(r["branch"] for r in rows))
        self.assertEqual(sum(r["branch"] == "Unplaced" for r in rows), 0)
        self.assertEqual(A.cmd_validate([]), 0)


if __name__ == "__main__":
    unittest.main()
