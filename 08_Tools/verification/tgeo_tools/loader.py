"""Locate the workspace and read Core data from a folder or straight out of a ZIP.

Nothing here writes to the workspace.
"""
import json
import os
import zipfile
from pathlib import Path, PurePosixPath

TOOLS_DIR = Path(__file__).resolve().parent.parent

# Folders that are never scanned: large inputs, runtimes and outputs owned by other tools.
IGNORED_DIRS = {"01_Textbooks", "02_OCR", "atlas-snapshots", ".site-build", ".git", ".openai", "node_modules", "__pycache__", ".venv"}


def find_workspace(start=TOOLS_DIR):
    """The nearest ancestor holding MANIFEST.json or PROJECT.md (the canonical workspace root)."""
    for folder in [start, *start.parents]:
        if (folder / "MANIFEST.json").is_file() or (folder / "PROJECT.md").is_file():
            return folder
    return start.parent.parent if start.parent.name == "08_Tools" else start.parent


DEFAULT_WORKSPACE = find_workspace()


class CoreSource:
    """A Core dataset location: a folder, or a folder inside a ZIP."""

    def __init__(self, path, inner=None):
        self.path = Path(path)
        self.inner = inner  # posix folder inside the zip, '' for the root

    def __str__(self):
        return f"{self.path}!{self.inner}" if self.inner is not None else str(self.path)

    def read_text(self, name):
        if self.inner is None:
            return (self.path / name).read_text(encoding="utf-8-sig")
        with zipfile.ZipFile(self.path) as z:
            return z.read(str(PurePosixPath(self.inner) / name) if self.inner else name).decode("utf-8-sig")

    def load(self):
        """Return (manifest, data) where data maps manifest keys to parsed JSON."""
        manifest = json.loads(self.read_text("manifest.json"))
        data = {key: json.loads(self.read_text(fname)) for key, fname in manifest.get("files", {}).items()}
        return manifest, data


def _is_core_manifest(text):
    try:
        m = json.loads(text)
    except ValueError:
        return False
    return isinstance(m, dict) and m.get("dataset_id") == "tgeo-core" and isinstance(m.get("files"), dict)


def core_source(path):
    """Resolve a user-supplied path (folder, manifest.json or .zip) to a CoreSource."""
    p = Path(path)
    if p.is_file() and p.name == "manifest.json":
        return CoreSource(p.parent)
    if p.is_dir():
        if (p / "manifest.json").is_file():
            return CoreSource(p)
        for m in find_files(p, "manifest.json"):
            if _is_core_manifest(m.read_text(encoding="utf-8-sig")):
                return CoreSource(m.parent)
        raise FileNotFoundError(f"no Core manifest.json under {p}")
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            for n in sorted(n for n in z.namelist() if n.endswith("manifest.json")):
                if _is_core_manifest(z.read(n).decode("utf-8-sig")):
                    parent = str(PurePosixPath(n).parent)
                    return CoreSource(p, "" if parent == "." else parent)
        raise FileNotFoundError(f"no Core manifest.json inside {p}")
    raise FileNotFoundError(f"cannot read Core data from {p}")


def manifest_core_path(workspace):
    """The Core entry recorded in the workspace MANIFEST.json (entries.core), if any."""
    m = Path(workspace) / "MANIFEST.json"
    if not m.is_file():
        return None
    try:
        entry = json.loads(m.read_text(encoding="utf-8-sig")).get("entries", {}).get("core")
    except ValueError:
        return None
    return Path(workspace) / entry if entry else None


def discover_core(workspace=DEFAULT_WORKSPACE):
    """Core datasets in the workspace. The MANIFEST.json entry comes first, then loose folders, then ZIPs."""
    workspace = Path(workspace)
    found = []
    recorded = manifest_core_path(workspace)
    if recorded and recorded.exists():
        try:
            found.append(core_source(recorded))
        except FileNotFoundError:
            pass
    for m in find_files(workspace, "manifest.json"):
        try:
            if _is_core_manifest(m.read_text(encoding="utf-8-sig")) and all(str(f) != str(m.parent) for f in found):
                found.append(CoreSource(m.parent))
        except (OSError, UnicodeDecodeError):
            continue
    for z in find_files(workspace, "*.zip"):
        try:
            found.append(core_source(z))
        except (FileNotFoundError, zipfile.BadZipFile):
            continue
    return found


def find_files(workspace, pattern):
    """Sorted files matching a glob, skipping IGNORED_DIRS and the tools folder itself."""
    import fnmatch
    out = []
    for root, dirs, files in os.walk(workspace):
        r = Path(root)
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS and (r / d).resolve() != TOOLS_DIR)
        out.extend(r / f for f in files if fnmatch.fnmatch(f, pattern))
    return sorted(out)
