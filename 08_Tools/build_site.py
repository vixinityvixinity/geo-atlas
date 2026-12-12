"""Build one immutable Sites package from a clean Git checkout. Never publishes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "04_Website"
CORE = ROOT / "03_Atlas_Core/data"
PYTHON = [sys.executable, "-B", "-X", "utf8"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8").strip()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hashes(folder):
    if not folder.is_dir():
        raise ValueError(f"Missing directory {folder}")
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected link {path}")
        if path.is_file():
            files[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def compare(expected, actual):
    changes = []
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual:
            changes.append(f"missing  {name}")
        elif name not in expected:
            changes.append(f"extra    {name}")
        elif expected[name] != actual[name]:
            changes.append(f"changed  {name}")
    return changes


def drift(dist, local):
    # Accept a static directory or the owner's complete Website folder.
    if not (local / "dist").is_dir() and not (local / "src").is_dir():
        return compare(hashes(dist), hashes(local))
    expected = {}
    for name in git("ls-files", "-z", "04_Website").split("\0"):
        if name and not name.startswith("04_Website/dist/"):
            expected[name.removeprefix("04_Website/")] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    expected.update({"dist/" + name: digest for name, digest in hashes(dist).items()})
    return compare(expected, hashes(local))


def revision():
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit tracked changes or build in a clean checkout")
    return git("rev-parse", "HEAD")


def build():
    commit = revision()
    subprocess.run(PYTHON + ["08_Tools/verification/tgeo.py", "all", "--gate"], cwd=ROOT, check=True)
    target = read(ROOT / "MANIFEST.json")["website"]
    config = SITE / ".openai/hosting.json"
    if read(config) != {"project_id": target["projectId"], "static": {"directory": "dist"}}:
        raise ValueError("Hosting identity or static configuration mismatch")

    output = ROOT / ".site-build" / commit
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        package = Path(tmp) / "site"
        dist = package / "dist"
        subprocess.run(PYTHON + [str(SITE / "build_regions.py"), "--core-only", "--out", str(dist)],
                       cwd=ROOT, check=True)
        # Require every packaged asset to be tracked, including ignored local files.
        assets = set(git("ls-files", "-z", "04_Website/src/geolab").split("\0")) - {""}
        if assets != {"04_Website/src/geolab/" + name for name in hashes(dist / "geolab")}:
            raise ValueError("Unexpected or missing GeoLab assets")
        core = read(CORE / "manifest.json")
        records = {key: read(CORE / name) for key, name in core["files"].items()}
        html = (dist / "index.html").read_text(encoding="utf-8")
        payload = html.split('<script id="atlas-data" type="application/json">', 1)[1].split("</script>", 1)[0]
        if json.loads(payload) != dict(records, manifest=core):
            raise ValueError("Embedded data differs from Core")
        manifest = {
            "commit": commit,
            "coreVersion": core["schema_version"],
            "coreTree": git("rev-parse", f"{commit}:03_Atlas_Core/data"),
            "counts": {key: len(rows) for key, rows in records.items() if isinstance(rows, list)},
            "renderer": "regions",
            "url": target["url"],
            "sha256": hashes(dist),
        }
        (dist / "build-manifest.json").write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
        (package / ".openai").mkdir()
        shutil.copyfile(config, package / ".openai/hosting.json")
        if revision() != commit:
            raise ValueError("Checkout changed during build")
        if output.exists():
            changes = compare(hashes(package), hashes(output))
            if changes:
                raise ValueError("Existing build differs:\n" + "\n".join(changes))
        else:
            package.rename(output)
    print(f"Built {output} ({manifest['counts']['concepts']} concepts)")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-drift", type=Path, metavar="WEBSITE_OR_DIST")
    args = parser.parse_args()
    package = build()
    if args.check_drift:
        changes = drift(package / "dist", args.check_drift)
        print("\n".join(changes) or "No drift")
        return int(bool(changes))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
