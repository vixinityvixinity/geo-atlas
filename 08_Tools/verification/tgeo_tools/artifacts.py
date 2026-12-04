"""Checks over built artifacts: rebuild reproducibility, recorded hashes,
simulation asset manifests and viewer data drift against Core.

Builds run in a temporary copy; the workspace is only read.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from . import jsonschema_lite
from .loader import TOOLS_DIR, find_files
from .report import Report


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- rebuilds
def find_builds(workspace):
    """Every build.py: loose folders as (folder, None), inside ZIPs as (zip, prefix)."""
    builds = [(b.parent, None) for b in find_files(workspace, "build.py")]
    for z in find_files(workspace, "*.zip"):
        try:
            with zipfile.ZipFile(z) as zf:
                names = sorted(zf.namelist())
        except zipfile.BadZipFile:
            continue
        for n in names:
            if PurePosixPath(n).name == "build.py":
                prefix = str(PurePosixPath(n).parent)
                builds.append((z, "" if prefix == "." else prefix + "/"))
    return builds


def _tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def check_rebuild(path, prefix=None, timeout=300, label=None):
    """Run build.py in a temporary copy; every file it rewrites must come out byte-identical.

    Files the build creates that were not shipped are reported as info.
    """
    r = Report()
    label = label or (f"{path}!{prefix}" if prefix is not None else str(path))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "build"
        if prefix is None:
            shutil.copytree(path, work, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        else:
            work.mkdir()
            with zipfile.ZipFile(path) as zf:
                for n in zf.namelist():
                    if n.startswith(prefix) and not n.endswith("/"):
                        dest = work / n[len(prefix):]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(zf.read(n))
        before = _tree(work)
        proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "build.py"], cwd=work,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        if proc.returncode:
            r.error("rebuild", "build-failed", (proc.stderr or proc.stdout).strip()[-500:], label)
            return r
        after = _tree(work)
    changed = sorted(k for k in before if k in after and after[k] != before[k])
    created = sorted(k for k in after if k not in before)
    eol_only = [k for k in changed if after[k].replace(b"\r\n", b"\n") == before[k].replace(b"\r\n", b"\n")]
    real = [k for k in changed if k not in eol_only]
    for k in real:
        at = _first_difference(after[k], before[k])
        r.error("rebuild", "not-reproducible",
                f"{k}: rebuilt file differs from the shipped one at byte {at} "
                f"(rebuilt {len(after[k])} B, shipped {len(before[k])} B); sources and build output are out of sync", label)
    for k in eol_only:
        r.warn("rebuild", "line-endings-only", f"{k}: rebuilt file differs only in line endings", label)
    if created:
        r.info("rebuild", "unshipped-output", f"build creates files that were not shipped: {', '.join(created[:10])}", label)
    if not changed:
        r.info("rebuild", "reproducible", "every file the build writes is byte-identical", label)
    return r


def _first_difference(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


# --------------------------------------------------------------- copies
COPIES_FILE = Path(__file__).resolve().parent / "copies.json"


def _files_of(path):
    if path.is_file():
        return {"(file)": path}
    return {p.relative_to(path).as_posix(): p for p in sorted(path.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def _normalized(data):
    return data.replace(b"\r\n", b"\n")


def check_copies(workspace, groups=None):
    """Compare folders or files that are meant to be copies of each other.

    groups come from tgeo_tools/copies.json: each has a name, the paths to compare
    (the first is the reference), an optional 'only' list of relative file names,
    and optional 'expected_differences' (file name -> reason it may differ).
    """
    r = Report()
    workspace = Path(workspace)
    if groups is None:
        groups = json.loads(COPIES_FILE.read_text(encoding="utf-8"))["groups"]
    checked = 0
    for g in groups:
        paths = [workspace / p for p in g["paths"]]
        present = [p for p in paths if p.exists()]
        if len(present) < 2:
            continue
        checked += 1
        allowed = set(g.get("expected_differences", {}))
        only = set(g.get("only", [])) or None
        ref = present[0]
        ref_files = {k: v for k, v in _files_of(ref).items() if only is None or k in only}
        for other in present[1:]:
            files = {k: v for k, v in _files_of(other).items() if only is None or k in only}
            where = f"{g['name']}: {other.relative_to(workspace).as_posix()}"
            for name in sorted(set(ref_files) | set(files)):
                if name not in files:
                    r.warn("copies", "copy-missing-file", f"{name} is in {ref.relative_to(workspace).as_posix()} but not here", where)
                elif name not in ref_files:
                    r.warn("copies", "copy-extra-file", f"{name} is here but not in {ref.relative_to(workspace).as_posix()}", where)
                elif _normalized(ref_files[name].read_bytes()) != _normalized(files[name].read_bytes()):
                    if name in allowed:
                        r.info("copies", "expected-difference", f"{name}: {g['expected_differences'][name]}", where)
                    elif name == "(file)":
                        r.warn("copies", "copy-drift", f"differs from {ref.relative_to(workspace).as_posix()}", where)
                    else:
                        r.warn("copies", "copy-drift", f"{name} differs from {ref.relative_to(workspace).as_posix()}/{name}", where)
    r.stats["copy_groups_checked"] = checked
    return r


def check_integrations(workspace, timeout=120):
    """Re-run each GeoLab work/integrate.cjs on a temp copy and compare its output.

    The script reads viewer-base/<viewer>.html and writes outputs/tgeo-atlas-with-geolab.html.
    Skipped with an info finding when Node.js is not installed.
    """
    r = Report()
    node = shutil.which("node")
    scripts = [s for s in find_files(workspace, "integrate.cjs") if s.parent.name == "work"]
    for script in scripts:
        bundle = script.parent.parent
        label = bundle.relative_to(workspace).as_posix()
        bases = sorted((bundle / "viewer-base").glob("*.html"))
        output = bundle / "outputs" / "tgeo-atlas-with-geolab.html"
        if not bases or not output.is_file():
            r.warn("integration", "integration-inputs-missing", "needs viewer-base/*.html and outputs/tgeo-atlas-with-geolab.html", label)
            continue
        if not node:
            r.info("integration", "node-missing", "Node.js not found; integration not re-run", label)
            continue
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "bundle"
            shutil.copytree(bundle, work, ignore=shutil.ignore_patterns("*.png", "*.zip"))
            proc = subprocess.run([node, "work/integrate.cjs", f"viewer-base/{bases[0].name}"], cwd=work,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
            if proc.returncode:
                r.error("integration", "integration-failed", (proc.stderr or proc.stdout).strip()[-500:], label)
                continue
            same = (work / "outputs" / output.name).read_bytes() == output.read_bytes()
        if same:
            r.info("integration", "reproducible", "integrated viewer is byte-identical", label)
        else:
            r.error("integration", "not-reproducible", "re-running integrate.cjs gives a different integrated viewer", label)
    r.stats["integrations_checked"] = len(scripts)
    return r


# ------------------------------------------------------------------ hashes
_HEX = re.compile(r"\b[0-9A-Fa-f]{64}\b")


def manifest_hash_entries(workspace):
    """(manifest file, relative path, sha256) from Markdown tables and JSON manifests."""
    entries = []
    for md in find_files(workspace, "*.md"):
        header = None
        for line in md.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("|"):
                header = None
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            try:
                pcol = next(i for i, h in enumerate(header) if "path" in h and "original" not in h)
                hcol = next(i for i, h in enumerate(header) if "sha" in h)
            except StopIteration:
                continue
            if hcol < len(cells) and _HEX.fullmatch(cells[hcol].strip("` ")):
                entries.append((md, cells[pcol].strip("` ").replace("\\", "/"), cells[hcol].strip("` ").lower()))
    for js in find_files(workspace, "*.json"):
        if js.name.lower() not in ("manifest.json",):
            continue
        try:
            obj = json.loads(js.read_text(encoding="utf-8"))
        except ValueError:
            continue
        stack = [obj]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                path = cur.get("path") or cur.get("file")
                digest = cur.get("sha256") or cur.get("SHA-256")
                if isinstance(path, str) and isinstance(digest, str) and _HEX.fullmatch(digest):
                    entries.append((js, path.replace("\\", "/"), digest.lower()))
                stack.extend(cur.values())
            elif isinstance(cur, list):
                stack.extend(cur)
    return entries


def check_hashes(workspace):
    r = Report()
    workspace = Path(workspace)
    entries = manifest_hash_entries(workspace)
    ok = 0
    for manifest, rel, digest in entries:
        # Paths are relative to the workspace root; fall back to the manifest's folder.
        candidates = [workspace / rel, manifest.parent / rel]
        target = next((c for c in candidates if c.is_file()), None)
        where = f"{manifest.relative_to(workspace).as_posix()}: {rel}"
        if target is None:
            r.error("hashes", "hashed-file-missing", "file listed with a SHA-256 is not present", where)
        elif sha256_file(target) != digest:
            r.error("hashes", "hash-mismatch", f"SHA-256 is {sha256_file(target)}, manifest says {digest}", where)
        else:
            ok += 1
    r.stats["hashes"] = {"listed": len(entries), "matching": ok}
    return r


# ------------------------------------------------------- simulation assets
def check_simulation_assets(workspace, core_data=None):
    r = Report()
    workspace = Path(workspace)
    alias = {}
    namespaces = set()
    for a in (core_data or {}).get("id_aliases", []):
        alias[(a["namespace"], a["legacy_id"])] = a["concept_id"]
        namespaces.add(a["namespace"])
    core_assets = (core_data or {}).get("assets", [])
    files = find_files(workspace, "simulation-assets.json")
    for f in files:
        where = f.relative_to(workspace).as_posix()
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as exc:
            r.error("simulations", "unreadable-manifest", str(exc), where)
            continue
        schema_ref = doc.get("$schema")
        schema_file = (f.parent / schema_ref) if schema_ref and not schema_ref.startswith("http") else None
        if schema_file and schema_file.is_file():
            schema = json.loads(schema_file.read_text(encoding="utf-8"))
            for path, msg in jsonschema_lite.validate(doc, schema):
                r.error("simulations", "manifest-invalid", msg, f"{where} {path}")
        else:
            r.warn("simulations", "schema-not-found", f"$schema {schema_ref!r} not found beside the manifest", where)
        for asset in doc.get("assets", []):
            aid = asset.get("id")
            entry = asset.get("entry")
            if entry and not (f.parent / entry).is_file():
                r.error("simulations", "entry-missing", f"entry {entry} is not beside the manifest", f"{where} {aid}")
            for ref in asset.get("conceptRefs", []):
                ns, rid = ref.get("namespace"), ref.get("id")
                if core_data is None:
                    continue
                if ns not in namespaces:
                    r.warn("simulations", "unknown-namespace",
                           f"namespace {ns!r} is not a Core alias namespace ({', '.join(sorted(namespaces))}); "
                           f"the reference {ns}:{rid} cannot be resolved to a Core ID", f"{where} {aid}")
                    continue
                if (ns, rid) not in alias:
                    r.error("simulations", "unresolved-concept-ref", f"{ns}:{rid} has no Core alias", f"{where} {aid}")
            if core_data is not None:
                ids = {ref.get("id") for ref in asset.get("conceptRefs", [])}
                for ca in core_assets:
                    lt = ca.get("legacy_target") or {}
                    if ca.get("kind") == "simulation" and lt.get("legacy_id") in ids and ca.get("status") == "external_pending":
                        r.warn("simulations", "core-asset-still-pending",
                               f"Core asset {ca['id']} is external_pending although {where} now ships {aid} ({entry})", ca["id"])
    r.stats["simulation_manifests"] = len(files)
    return r


# ----------------------------------------------------- viewer data drift
class _JSParser:
    """Parses JS array literals made of strings, numbers, null, true and false."""

    def __init__(self, text, pos):
        self.t, self.i = text, pos

    def ws(self):
        while self.i < len(self.t) and self.t[self.i] in " \t\r\n":
            self.i += 1

    def value(self):
        self.ws()
        ch = self.t[self.i]
        if ch == "[":
            self.i += 1
            out = []
            self.ws()
            if self.t[self.i] == "]":
                self.i += 1
                return out
            while True:
                out.append(self.value())
                self.ws()
                if self.t[self.i] == ",":
                    self.i += 1
                    self.ws()
                    if self.t[self.i] == "]":
                        self.i += 1
                        return out
                elif self.t[self.i] == "]":
                    self.i += 1
                    return out
                else:
                    raise ValueError(f"unexpected {self.t[self.i]!r} at {self.i}")
        if ch in "'\"`":
            quote, self.i, buf = ch, self.i + 1, []
            while self.t[self.i] != quote:
                if self.t[self.i] == "\\":
                    self.i += 1
                    buf.append({"n": "\n", "t": "\t"}.get(self.t[self.i], self.t[self.i]))
                else:
                    buf.append(self.t[self.i])
                self.i += 1
            self.i += 1
            return "".join(buf)
        m = re.compile(r"-?\d+(?:\.\d+)?|null|true|false").match(self.t, self.i)
        if not m:
            raise ValueError(f"unsupported literal at {self.i}: {self.t[self.i:self.i + 20]!r}")
        self.i = m.end()
        tok = m.group()
        return {"null": None, "true": True, "false": False}.get(tok, float(tok) if "." in tok else int(tok) if tok.lstrip("-").isdigit() else tok)


def parse_viewer(text):
    """Return (nodes, cross_links) from viewer JS or HTML. nodes: list of 7-item rows."""
    start = text.find("const data=")
    if start < 0:
        raise ValueError("no 'const data=' array")
    nodes = _JSParser(text, text.index("[", start)).value()
    links = []
    ls = text.find("const links=")
    if ls >= 0:
        pos = text.find("[[", ls)
        end = text.find(".forEach(", ls)
        if 0 <= pos < end:
            links = _JSParser(text, pos).value()
    return nodes, links


def check_viewer_data(workspace, core_data=None, namespace="viewer-v01"):
    r = Report()
    workspace = Path(workspace)
    alias = {a["legacy_id"]: a["concept_id"] for a in (core_data or {}).get("id_aliases", []) if a["namespace"] == namespace}
    labels = {c["id"]: c["label"]["en"] for c in (core_data or {}).get("concepts", [])}
    files = [p for p in find_files(workspace, "*.js") + find_files(workspace, "*.html")
             if "const data=" in p.read_text(encoding="utf-8", errors="replace")]
    summary = {}
    for f in files:
        where = f.relative_to(workspace).as_posix()
        try:
            nodes, links = parse_viewer(f.read_text(encoding="utf-8"))
        except (ValueError, IndexError) as exc:
            r.warn("viewer", "unparsed-viewer", f"cannot read viewer arrays: {exc}", where)
            continue
        keys = [n[0] for n in nodes]
        keyset = set(keys)
        for k in sorted({k for k in keys if keys.count(k) > 1}):
            r.error("viewer", "duplicate-viewer-key", f"{k} defined more than once", where)
        for n in nodes:
            if len(n) > 5 and n[5] is not None and n[5] not in keyset:
                r.error("viewer", "broken-viewer-parent", f"{n[0]} has missing parent {n[5]}", where)
        for link in links:
            for end in link[:2]:
                if end not in keyset:
                    r.error("viewer", "broken-viewer-link", f"link {link[0]} -> {link[1]} names missing {end}", where)
        drift = []
        if core_data is not None:
            for k in keys:
                if k not in alias:
                    r.warn("viewer", "viewer-key-unaliased", f"{k} has no Core alias in {namespace}; it has no permanent ID", where)
                elif len(nodes[keys.index(k)]) > 1 and labels.get(alias[k]) != nodes[keys.index(k)][1]:
                    drift.append(k)
            missing = sorted(set(alias) - keyset)
            if missing:
                r.info("viewer", "core-alias-not-in-viewer", f"{len(missing)} Core aliases are absent: {', '.join(missing)}", where)
        summary[where] = {"nodes": len(nodes), "cross_links": len(links), "label_differs_from_core": len(drift)}
    r.stats["viewer_files"] = summary
    return r
