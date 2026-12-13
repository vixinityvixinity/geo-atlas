"""A tracked mirror must fail even when its contents still match Core."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_site


class SiteDrift(unittest.TestCase):
    def test_reject_tracked_copies(self):
        for name in ("src/data/concepts.json", "dist/index.html"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                subprocess.run(["git", "init", "-q"], cwd=root, check=True)
                file = root / "04_Website" / name
                file.parent.mkdir(parents=True)
                file.write_bytes(b"[]")
                subprocess.run(["git", "add", "-f", str(file)], cwd=root, check=True)
                with patch.object(build_site, "ROOT", root), patch.object(build_site, "revision", return_value="test"):
                    with self.assertRaisesRegex(ValueError, "Website data drift"):
                        build_site.build()
