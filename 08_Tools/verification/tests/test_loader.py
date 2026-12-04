import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURE, write_json

from tgeo_tools import loader


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def copy_core(self, rel):
        dest = self.ws / rel
        dest.mkdir(parents=True)
        for f in FIXTURE.iterdir():
            (dest / f.name).write_bytes(f.read_bytes())
        return dest

    def test_find_workspace_walks_up_to_manifest(self):
        (self.ws / "MANIFEST.json").write_text("{}", encoding="utf-8")
        deep = self.ws / "08_Tools" / "verification"
        deep.mkdir(parents=True)
        self.assertEqual(loader.find_workspace(deep), self.ws)

    def test_manifest_entry_wins(self):
        self.copy_core("05_Renderer/data")
        canonical = self.copy_core("03_Atlas_Core/data")
        write_json(self.ws / "MANIFEST.json", {"entries": {"core": "03_Atlas_Core/data/manifest.json"}})
        found = loader.discover_core(self.ws)
        self.assertEqual(found[0].path, canonical)
        self.assertEqual(len(found), 2)

    def test_ignored_folders_are_not_scanned(self):
        self.copy_core("02_OCR/work/data")
        self.copy_core("08_Tools/atlas-snapshots/v1")
        self.assertEqual(loader.discover_core(self.ws), [])

    def test_bom_tolerated(self):
        core = self.copy_core("core")
        text = (core / "manifest.json").read_text(encoding="utf-8")
        (core / "manifest.json").write_text("﻿" + text, encoding="utf-8")
        manifest, data = loader.core_source(core).load()
        self.assertEqual(manifest["dataset_id"], "tgeo-core")


if __name__ == "__main__":
    unittest.main()
