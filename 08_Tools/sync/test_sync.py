import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import sync


class Mirror(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.pc = root / "PC folder"
        self.pc.mkdir()
        self.upstream = root / "origin"
        self.clone = root / "clone"
        self.out = root / "reports"
        sync.git("init", "-q", "-b", "main", str(self.upstream))
        for place in (self.pc, self.upstream):
            (place / ".gitignore").write_bytes(
                b"09_Archives/\n07_Visual_Assets/\n*.pdf\n02_OCR/*\n!02_OCR/script.py\n")
            (place / "MANIFEST.json").write_bytes(b"{}")
            (place / "a file").write_bytes(b"old\n")
        self.commit()
        sync.git("clone", "-q", str(self.upstream), str(self.clone))
        self.script = self.clone / "08_Tools/sync/sync.py"
        self.script.parent.mkdir(parents=True)
        self.script.write_bytes(Path(sync.__file__).read_bytes())
        (self.clone / ".git/info/exclude").write_text("/08_Tools/\n")

    def commit(self):
        sync.git("add", "-A", cwd=self.upstream)
        sync.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "fixture", cwd=self.upstream)

    def cli(self, *args, code=0):
        run = subprocess.run([sys.executable, "-B", str(self.script), *args, "--pc", str(self.pc)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        return run

    def test_reviewed_website_subset(self):
        from website_71 import select
        name = "04_Website/main.js"
        added = "04_Website/new.js"
        keep = "04_Website/RENDERER.md"
        for base in (self.pc, self.upstream):
            (base / "04_Website").mkdir()
            (base / keep).write_bytes(b"notes")
        (self.pc / name).write_bytes(b"old")
        (self.upstream / name).write_bytes(b"new")
        (self.upstream / added).write_bytes(b"added")
        self.commit()
        sync.git("pull", "--ff-only", cwd=self.clone)
        runner = self.script.with_name("website_71.py")
        runner.write_bytes(Path(sync.__file__).with_name(runner.name).read_bytes())
        plan = {name: sync.digest(b"old"), added: None}
        runner.with_name("website-71.json").write_text(json.dumps(plan))
        self.script = runner
        sha = sync.git("rev-parse", "HEAD", cwd=self.clone).decode().strip()
        self.cli()
        self.cli("--apply", "0" * 40, code=2)
        self.assertFalse((self.pc / added).exists())
        self.assertEqual((self.pc / name).read_bytes(), b"old")
        self.cli("--apply", sha)
        self.assertEqual((self.pc / added).read_bytes(), b"added")
        self.assertEqual((self.pc / name).read_bytes(), b"new")
        self.assertEqual((self.pc / keep).read_bytes(), b"notes")
        saved = list(self.pc.glob("09_Archives/sync/backups/*/files/" + name))
        self.assertEqual([f.read_bytes() for f in saved], [b"old"])
        for path in (keep, "04_Website/src/data/relationships.json", "03_Atlas_Core/x"):
            with self.assertRaises(ValueError):
                select([dict(path=path, repo="1", pc=None)], {path: None})
        with self.assertRaises(ValueError):
            select([dict(path=name, repo="1", pc="changed")], {name: "old"})

    def test_report(self):
        (self.pc / "a file").write_bytes(b"old\r\n")
        (self.pc / "x.PDF").write_bytes(b"private")
        (self.pc / "02_OCR").mkdir()
        (self.pc / "02_OCR/runtime").touch()
        (self.pc / "02_OCR/script.py").touch()
        (self.pc / "MANIFEST.json").write_bytes(b"changed")
        (self.upstream / "absent").touch()
        self.commit()
        sync.git("fetch", "-q", cwd=self.clone)
        self.cli("status", "--commit", "origin/main", "--out", str(self.out))
        raw = (self.out / "status.json").read_bytes()
        self.cli("status", "--out", str(self.out))
        self.assertEqual(raw, (self.out / "status.json").read_bytes())
        rows = json.loads(raw)["changes"]
        self.assertEqual([(r["path"], r["status"]) for r in rows],
                         [("02_OCR/script.py", "new"), ("MANIFEST.json", "changed"), ("absent", "deleted")])
        self.assertEqual(rows[1]["repo"], sync.digest(b"{}"))
        self.assertIn("1 deleted", (self.out / "status.md").read_text())
        self.assertNotEqual(sync.digest(b"\0\r\n"), sync.digest(b"\0\n"))

    def test_pull(self):
        self.cli("pull")
        (self.upstream / "a file").write_bytes(b"incoming")
        (self.upstream / "added").touch()
        self.commit()
        self.cli("pull")
        self.assertTrue((self.pc / "added").exists())
        path = self.pc / "a file"
        self.assertEqual(path.read_bytes(), b"incoming")
        path.write_bytes(b"local\r\n")
        self.assertIn("Unsynced", self.cli("pull", code=1).stderr)
        self.assertEqual(path.read_bytes(), b"local\r\n")
        self.cli("pull", "--force")
        backups = {p.read_bytes() for p in self.pc.glob("09_Archives/sync/backups/*/files/a file")}
        self.assertEqual(backups, {b"old\n", b"local\r\n"})
        self.assertEqual(path.read_bytes(), b"incoming")

    def test_force_cannot_remove_or_overwrite_core(self):
        (self.pc / "unique").touch()
        for place in (self.pc, self.upstream):
            (place / "03_Atlas_Core").mkdir()
            (place / "03_Atlas_Core/x").write_text(place.name)
        self.commit()
        self.cli("pull", code=1)
        self.cli("pull", "--force", code=1)
        self.assertTrue((self.pc / "unique").exists())
        self.assertEqual((self.pc / "03_Atlas_Core/x").read_text(), self.pc.name)

    def test_export(self):
        (self.pc / "a file").write_bytes(b"edited")
        (self.pc / "another").touch()
        self.cli("export", "--branch", "main", "--path", "a file", code=1)
        self.cli("export", "--branch", "pc/test", "--path", "a file")
        self.assertEqual(sync.git("branch", "--show-current", cwd=self.clone).strip(), b"pc/test")
        self.assertEqual(sync.git("diff", "--cached", "--name-only", cwd=self.clone), b"a file\n")
        self.assertEqual(sync.git("show", ":a file", cwd=self.clone), b"edited")
        self.assertEqual(sync.git("show", "main:a file", cwd=self.clone), b"old\n")

    def test_paths(self):
        for name in ("../x", ".git/config", "x:y", "/root", "dir\\evil"):
            with self.assertRaises(ValueError):
                sync.checked(self.pc, name)
    def test_link(self):
        try:
            (self.pc / "link").symlink_to(self.upstream, target_is_directory=True)
        except OSError:
            self.skipTest("Link privilege unavailable")
        with self.assertRaises(ValueError):
            sync.checked(self.pc, "link/a file")
