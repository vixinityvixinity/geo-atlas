import hashlib
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

from helpers import fixture, write_json

from tgeo_tools import artifacts
from tgeo_tools.report import ERROR, INFO, WARNING

BUILD = """from pathlib import Path
root = Path(__file__).resolve().parent
page = (root / 'shell.html').read_text(encoding='utf-8').replace('<!-- data -->', (root / 'data.js').read_text(encoding='utf-8'))
(root / 'index.html').write_bytes(page.encode('utf-8'))
"""

VIEWER = """const NS='x';
const data=[
['geomorph','Geomorphology','Discipline',1,2,null,'Study of landforms.'],
['dunes','Sand dune','Morphology',3,4.5,'geomorph','Can\\'t stay still.'],
['erg','Erg','Morphology',5,6,'geomorph',"Sand sea"],
];
const groupOf=1;
const links=nodes.filter(n=>n.parent).map(n=>n);
[['dunes','erg','part of'],['erg','geomorph','studied by']].forEach(([a,b,kind])=>links.push({a,b,kind}));
"""


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)
        _, self.core = fixture()

    def tearDown(self):
        self.tmp.cleanup()

    def make_build(self, folder, data="const x=1;"):
        folder.mkdir(parents=True)
        (folder / "build.py").write_text(BUILD, encoding="utf-8")
        (folder / "shell.html").write_text("<html><!-- data --></html>", encoding="utf-8")
        (folder / "data.js").write_text(data, encoding="utf-8")
        (folder / "index.html").write_text(f"<html>{data}</html>", encoding="utf-8")

    def test_rebuild_reproducible_and_stale(self):
        self.make_build(self.ws / "good")
        self.make_build(self.ws / "stale")
        (self.ws / "stale" / "data.js").write_text("const x=2;", encoding="utf-8")
        builds = artifacts.find_builds(self.ws)
        self.assertEqual(len(builds), 2)
        results = {p.name: artifacts.check_rebuild(p, pre) for p, pre in builds}
        self.assertIn("reproducible", results["good"].codes(INFO))
        self.assertIn("not-reproducible", results["stale"].codes(ERROR))
        self.assertEqual((self.ws / "stale" / "index.html").read_text(encoding="utf-8"), "<html>const x=1;</html>")

    def test_rebuild_from_zip(self):
        self.make_build(self.ws / "src" / "pkg")
        z = self.ws / "bundle.zip"
        with zipfile.ZipFile(z, "w") as zf:
            for f in (self.ws / "src" / "pkg").iterdir():
                zf.write(f, f"pkg/{f.name}")
        shutil.rmtree(self.ws / "src")
        builds = artifacts.find_builds(self.ws)
        self.assertEqual(builds, [(z, "pkg/")])
        self.assertTrue(artifacts.check_rebuild(*builds[0]).ok())

    def test_build_failure(self):
        self.make_build(self.ws / "broken")
        (self.ws / "broken" / "build.py").write_text("raise SystemExit('boom')", encoding="utf-8")
        self.assertIn("build-failed", artifacts.check_rebuild(self.ws / "broken").codes(ERROR))

    def test_hash_table(self):
        (self.ws / "Data").mkdir()
        (self.ws / "Data" / "a.zip").write_bytes(b"abc")
        good = hashlib.sha256(b"abc").hexdigest().upper()
        (self.ws / "Manifest.md").write_text(
            "| Collection path | SHA-256 |\n|---|---|\n"
            f"| `Data\\a.zip` | `{good}` |\n| `Data\\gone.zip` | `{'0' * 64}` |\n", encoding="utf-8")
        r = artifacts.check_hashes(self.ws)
        self.assertEqual(r.stats["hashes"], {"listed": 2, "matching": 1})
        self.assertIn("hashed-file-missing", r.codes(ERROR))
        (self.ws / "Data" / "a.zip").write_bytes(b"abd")
        self.assertIn("hash-mismatch", artifacts.check_hashes(self.ws).codes(ERROR))

    def test_hash_json_manifest(self):
        (self.ws / "f.txt").write_bytes(b"x")
        write_json(self.ws / "MANIFEST.json", {"files": [{"path": "f.txt", "sha256": hashlib.sha256(b"x").hexdigest()}]})
        self.assertEqual(artifacts.check_hashes(self.ws).stats["hashes"], {"listed": 1, "matching": 1})

    def test_viewer_parser(self):
        nodes, links = artifacts.parse_viewer(VIEWER)
        self.assertEqual([n[0] for n in nodes], ["geomorph", "dunes", "erg"])
        self.assertEqual(nodes[1][4], 4.5)
        self.assertEqual(nodes[1][6], "Can't stay still.")
        self.assertEqual(links, [["dunes", "erg", "part of"], ["erg", "geomorph", "studied by"]])

    def test_viewer_drift(self):
        (self.ws / "atlas-data.js").write_text(VIEWER, encoding="utf-8")
        r = artifacts.check_viewer_data(self.ws, self.core)
        self.assertEqual(r.codes(ERROR), [])
        self.assertIn("viewer-key-unaliased", r.codes(WARNING))  # 'erg' has no permanent ID
        (self.ws / "atlas-data.js").write_text(VIEWER.replace("'erg','geomorph'", "'erg','nowhere'"), encoding="utf-8")
        self.assertIn("broken-viewer-link", artifacts.check_viewer_data(self.ws, self.core).codes(ERROR))

    def simulation_bundle(self, namespace="viewer-v01", entry="lab.html", create_entry=True):
        out = self.ws / "outputs"
        schema = {"type": "object", "required": ["assets"], "properties": {"assets": {"type": "array", "minItems": 1}}}
        write_json(out / "simulation-assets.schema.json", schema)
        write_json(out / "simulation-assets.json", {"$schema": "./simulation-assets.schema.json", "assets": [
            {"id": "geolab.lab", "entry": entry, "conceptRefs": [{"namespace": namespace, "id": "dunes"}]}]})
        if create_entry:
            (out / entry).write_text("<html></html>", encoding="utf-8")

    def test_simulation_assets_resolve(self):
        self.simulation_bundle()
        r = artifacts.check_simulation_assets(self.ws, self.core)
        self.assertEqual(r.codes(ERROR), [])
        self.assertIn("core-asset-still-pending", r.codes(WARNING))

    def test_simulation_assets_problems(self):
        self.simulation_bundle(namespace="tgeo.viewer", create_entry=False)
        r = artifacts.check_simulation_assets(self.ws, self.core)
        self.assertIn("entry-missing", r.codes(ERROR))
        self.assertIn("unknown-namespace", r.codes(WARNING))

    def test_rebuild_into_dist_folder(self):
        site = self.ws / "site"
        (site / "src").mkdir(parents=True)
        (site / "src" / "a.js").write_text("one", encoding="utf-8")
        (site / "build.py").write_text(
            "from pathlib import Path\nr = Path(__file__).resolve().parent\n(r / 'dist').mkdir(exist_ok=True)\n"
            "(r / 'dist' / 'index.html').write_text((r / 'src' / 'a.js').read_text())\n", encoding="utf-8")
        (site / "dist").mkdir()
        (site / "dist" / "index.html").write_text("one", encoding="utf-8")
        self.assertIn("reproducible", artifacts.check_rebuild(site).codes(INFO))
        (site / "src" / "a.js").write_text("two", encoding="utf-8")
        found = artifacts.check_rebuild(site)
        self.assertIn("not-reproducible", found.codes(ERROR))
        self.assertIn("dist/index.html", found.findings[0]["message"])

    def test_copies(self):
        for name in ("a", "b"):
            (self.ws / name).mkdir()
            (self.ws / name / "same.json").write_text("{}\n", encoding="utf-8")
            (self.ws / name / "assets.json").write_text(f"{{\"v\": \"{name}\"}}", encoding="utf-8")
        (self.ws / "b" / "extra.json").write_text("1", encoding="utf-8")
        (self.ws / "a" / "crlf.txt").write_bytes(b"x\r\ny")
        (self.ws / "b" / "crlf.txt").write_bytes(b"x\ny")
        groups = [{"name": "g", "paths": ["a", "b", "missing"]}]
        r = artifacts.check_copies(self.ws, groups)
        self.assertEqual(sorted(r.codes(WARNING)), ["copy-drift", "copy-extra-file"])
        groups[0]["expected_differences"] = {"assets.json": "integration copy"}
        self.assertEqual(artifacts.check_copies(self.ws, groups).codes(WARNING), ["copy-extra-file"])

    def test_copies_of_renamed_files(self):
        (self.ws / "v1.py").write_text("x", encoding="utf-8")
        (self.ws / "v2.py").write_text("y", encoding="utf-8")
        r = artifacts.check_copies(self.ws, [{"name": "validator", "paths": ["v1.py", "v2.py"]}])
        self.assertEqual(r.codes(WARNING), ["copy-drift"])

    def test_default_copy_groups_load(self):
        self.assertEqual(artifacts.check_copies(self.ws).stats["copy_groups_checked"], 0)

    def test_integration_inputs_missing(self):
        (self.ws / "lab" / "work").mkdir(parents=True)
        (self.ws / "lab" / "work" / "integrate.cjs").write_text("", encoding="utf-8")
        self.assertIn("integration-inputs-missing", artifacts.check_integrations(self.ws).codes(WARNING))


if __name__ == "__main__":
    unittest.main()
