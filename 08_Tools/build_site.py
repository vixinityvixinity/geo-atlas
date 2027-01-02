"""Build one immutable Sites package from a clean Git checkout. Never publishes."""
import argparse
import base64
import gzip
import hashlib
import html as html_lib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_KEYS = ("scientific_findings", "finding_sources", "claims")
# The map, Browse and search read only these fields before the inspector opens. Everything else about a concept
# or relationship (descriptions, sources, review trail) travels with the evidence, so it never delays the first map.
STARTUP_FIELDS = {
    "concepts": {"id", "label", "type", "aliases", "summary", "scope_note", "classification_note", "review_level",
                 "status", "preview_status"},
    "relationships": {"id", "from", "to", "type", "strength", "visibility", "scientific_status"},
}
EVIDENCE_CHUNK = 64 * 1024  # characters of JSON per line: small enough to parse inside one frame on a phone
SHARD_CHARS = 768 * 1024  # characters of JSON per concept-text file: about 40 files today, one fetch per opened concept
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
    if not (local / "src").is_dir() and (local / "dist").is_dir():
        return compare(hashes(dist), hashes(local / "dist"))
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


def split_startup(full):
    """Move inspector-only data out of `full`. Returns {key: rows}; concept and relationship rows keep their id."""
    heavy = {key: full.pop(key) for key in EVIDENCE_KEYS if key in full}
    for key, fields in STARTUP_FIELDS.items():
        details = [{"id": row["id"], **{name: value for name, value in row.items() if name not in fields | {"id"}}}
                   for row in full[key]]
        full[key] = [{name: value for name, value in row.items() if name in fields} for row in full[key]]
        heavy[key] = details
    return heavy


def description_claims(concept):
    sources = (concept.get("description") or {}).get("sources") or {}
    return {source["claim_id"] for source in sources.values() if source.get("kind") == "core_claim"}


def evidence_shards(heavy, concepts, startup_links, dump):
    """Group the inspector data by concept. Returns [(first concept id, text)]; each text holds JSON lines
    [key, rows]. A row sits in the shard of every concept that shows it (a claim cited by two concepts is in two)."""
    ids = sorted(row["id"] for row in concepts)
    known = set(ids)
    pieces = {i: {} for i in ids}  # concept id -> key -> {row id: row}

    def put(concept_id, key, row):
        if concept_id in known:
            pieces[concept_id].setdefault(key, {})[row["id"]] = row

    findings = {row["id"]: row for row in heavy.get("scientific_findings", [])}
    sources = {row["id"]: row for row in heavy.get("finding_sources", [])}
    claims = {row["id"]: row for row in heavy.get("claims", [])}
    for row in heavy["concepts"]:
        put(row["id"], "concepts", row)
    for link, row in zip(startup_links, heavy["relationships"], strict=True):
        put(link["from"], "relationships", row)
    for row in findings.values():
        for owner in {row.get("subject"), row.get("related")} - {None}:
            put(owner, "scientific_findings", row)
            if row["id"] in sources:
                put(owner, "finding_sources", sources[row["id"]])
    for row in claims.values():
        for owner in {row.get("subject"), row.get("related")} - {None}:
            put(owner, "claims", row)
    for concept in concepts:
        for claim_id in description_claims(concept):
            put(concept["id"], "claims", claims[claim_id])
    # Every row must reach at least one shard, or the page would silently lose it.
    for key, rows in (("scientific_findings", findings), ("finding_sources", sources), ("claims", claims)):
        lost = {rid for rid in rows if not any(rid in p.get(key, {}) for p in pieces.values())}
        if lost:
            raise ValueError(f"{len(lost)} {key} rows belong to no concept, e.g. {sorted(lost)[:3]}")
    shards, current, size, first = [], [], 0, None

    def close():
        lines = []
        for key in ("concepts", "relationships", "scientific_findings", "finding_sources", "claims"):
            rows = [dump(row) for part in current for row in part.get(key, {}).values()]
            batch, chars = [], 0
            for text in rows:
                if batch and chars + len(text) > EVIDENCE_CHUNK:
                    lines.append(f'["{key}",[{",".join(batch)}]]')
                    batch, chars = [], 0
                batch.append(text)
                chars += len(text)
            if batch:
                lines.append(f'["{key}",[{",".join(batch)}]]')
        shards.append((first, "\n".join(lines)))

    for concept_id in ids:
        cost = sum(len(dump(row)) for rows in pieces[concept_id].values() for row in rows.values())
        if current and size + cost > SHARD_CHARS:
            close()
            current, size, first = [], 0, None
        first = first or concept_id
        current.append(pieces[concept_id])
        size += cost
    if current:
        close()
    return shards


def load_core(data):
    manifest = read(data / "manifest.json")
    records = {key: read(data / name) for key, name in manifest["files"].items()}
    return dict(records, manifest=manifest)


def lab_files(site, records):
    # Keep packaging independent of the Core asset's editorial status.
    labs = read(site / "src/geolab/simulation-assets.json")["assets"]
    launches = {}
    for asset in records["assets"]:
        if asset["kind"] != "simulation" or asset["status"] == "archived":  # GeoLab V1: 06_GeoLab/ARCHIVED.md
            continue
        legacy = asset.get("legacy_target", {}).get("legacy_id")
        nodes = {n.lower() for n in asset.get("nodes", [])}
        entries = [lab["entry"] for lab in labs if (legacy and
                   {"namespace": "tgeo.viewer", "id": legacy} in lab["conceptRefs"]) or
                   (not legacy and nodes and nodes <= {r["id"].lower() for r in lab["conceptRefs"] if r["namespace"] == "tgeo.core"})]
        if len(entries) != 1 or not re.fullmatch(r"[\w-]+\.html", entries[0]):
            raise ValueError(f"Unresolved GeoLab mapping for {asset['id']}")
        launches[asset["id"]] = "geolab/" + entries[0]
    if not launches and not any(a.get("status") == "archived" for a in records["assets"]):
        raise ValueError("Missing GeoLab integration")
    return launches


def load_preview(site, data):
    # Preview renderers expect launch info on the asset. Never write this back to Core.
    packed = load_core(data)
    labs = lab_files(site, packed)
    for asset in packed["assets"]:
        if asset["id"] in labs:
            asset.update(status="integrated", file=labs[asset["id"]])
    return packed


def packaged_labs(snapshot, dist, records):
    launches = lab_files(snapshot / "04_Website", records)
    for file in launches.values():
        if not (dist / file).is_file():
            raise ValueError(f"Missing lab {file}")
    data = json.dumps(launches, sort_keys=True).replace("<", r"\u003c")
    return f'<script id="atlas-labs" type="application/json">{data}</script>'


def pack(text):
    raw = bytearray(gzip.compress(text.encode("utf-8"), mtime=0))
    raw[9] = 3  # gzip OS byte: Windows writes 10, Python 3.13 writes 255; pin it so every build has the same hashes
    return base64.b64encode(raw).decode("ascii")


def build():
    commit = revision()
    if git("ls-files", "--", "04_Website/src/data", "04_Website/dist"):
        raise ValueError("Website data drift: remove tracked src/data and dist. Build from Core.")
    output = ROOT / ".site-build" / commit
    output.parent.mkdir(exist_ok=True)
    # Keep deep repository paths out of the checkout prefix on Windows.
    # Stage the package beside its destination for a same-volume rename.
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir=output.parent) as staging:
        # Verify and render the same tracked bytes, isolated from local preview outputs.
        snapshot = Path(tmp) / "source"
        archive = Path(tmp) / "source.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), commit], cwd=ROOT, check=True)
        with zipfile.ZipFile(archive) as files:
            files.extractall(snapshot)
        subprocess.run(PYTHON + ["08_Tools/verification/tgeo.py", "all", "--gate"], cwd=snapshot, check=True)
        target = read(snapshot / "MANIFEST.json")["website"]
        config = snapshot / "04_Website/.openai/hosting.json"
        if read(config) != {"project_id": target["projectId"], "static": {"directory": "dist"}}:
            raise ValueError("Hosting identity or static configuration mismatch")
        package = Path(staging) / "site"
        dist = package / "dist"
        subprocess.run(PYTHON + ["04_Website/build_regions.py", "--core-only", "--out", str(dist)],
                       cwd=snapshot, check=True)
        data = snapshot / "03_Atlas_Core/data"
        records = load_core(data)
        core = records.pop("manifest")
        html = (dist / "index.html").read_text(encoding="utf-8")
        payload = html.split('<script id="atlas-data" type="application/json">', 1)[1].split("</script>", 1)[0]
        embedded = json.loads(payload)
        embedded.pop("diagrams", None)  # diagram links are a separate layer (03_Atlas_Core/visuals/links), validated by 08_Tools/diagrams/links.py
        embedded.pop("text_links", None)  # in-text concept links ride with each concept's text shard
        embedded.pop("owner_articles", None)  # owner article layer is separate from Core data (03_Atlas_Core/articles)
        if embedded != dict(records, manifest=core):
            raise ValueError("Embedded data differs from Core")
        # Run the release renderer's own graph, layout and contour code in the clean snapshot.
        geometry = subprocess.check_output(
            ["node", "04_Website/regions/precompute.cjs"], cwd=snapshot, input=payload.encode("utf-8")
        ).decode("utf-8")
        layers = json.loads(geometry)
        cache = layers["overview"]
        ids = sorted(row["id"] for key in ("concepts", "headings") for row in records[key])
        if (cache["ids"] != ids or len(cache["x"]) != len(ids) or len(cache["y"]) != len(ids)
                or None in cache["x"] or None in cache["y"] or not cache["regions"]):
            raise ValueError("Invalid regions geometry")
        marker = "<!-- atlas-geometry -->"
        if html.count(marker) != 1:
            raise ValueError("Missing or repeated geometry slot")
        # Keep launch geometry inline. Only finer contours require another file.
        name = "contours-" + hashlib.sha256(geometry.encode()).hexdigest()[:20] + ".js"
        contours = json.dumps(layers["detail"], separators=(",", ":"), allow_nan=False)
        (dist / name).write_bytes(("window.atlasContours(" + contours + ");\n").encode())
        overview = json.dumps(cache, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
        # Keep both JSON documents embedded and lossless, including offline file: use.
        # Findings, claims, descriptions and link justifications only feed the inspector. They ship as concept-grouped
        # files (sorted by concept id), fetched only for the concept being opened. The type is not application/gzip:
        # the shell inflates a file on demand.
        full = json.loads(payload)
        text_links = full.pop("text_links", {})
        heavy = split_startup(full)
        for key, fields in STARTUP_FIELDS.items():
            if [dict(a, **b) for a, b in zip(full[key], heavy[key], strict=True)] != records[key]:
                raise ValueError(f"Startup split lost {key} data")
        for row in heavy["concepts"]:
            if row["id"] in text_links:
                row["description_links"] = text_links[row["id"]]
        def dump(value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        shard_files = []
        for first, text in evidence_shards(heavy, records["concepts"], full["relationships"], dump):
            packed = pack(text)
            name_ = "evidence-" + hashlib.sha256(packed.encode()).hexdigest()[:20] + ".js"
            (dist / name_).write_bytes(f'window.atlasEvidence("{name_}","{packed}");\n'.encode())
            shard_files.append((first, name_))
        # Each diagram is its own lazy file (its overlay SVG and parts), fetched only for a concept that lists it. A third-party
        # figure image leaves the SVG as a static file with its bytes unchanged; the SVG then points at that file by name.
        diagrams = full.pop("diagrams", [])
        diagram_index = []
        for d in diagrams:
            def externalise(match):
                raw = base64.b64decode(match.group(2), validate=True)
                image = "diagram-" + hashlib.sha256(raw).hexdigest()[:20] + "." + {"jpeg": "jpg", "svg+xml": "svg"}.get(match.group(1), match.group(1))
                (dist / image).write_bytes(raw)
                return f'href="{image}"'
            d["svg"] = re.sub(r'href="data:image/([a-z+]+);base64,([A-Za-z0-9+/=]+)"', externalise, d["svg"])
            file_text = pack(dump(d))
            file_name = "diagram-" + hashlib.sha256(file_text.encode()).hexdigest()[:20] + ".js"
            (dist / file_name).write_bytes(f'window.atlasDiagram("{file_name}","{file_text}");\n'.encode())
            # same rule the shell uses to decide which concepts list a diagram
            concepts = d["subjects"] if d.get("subjects") else sorted(({d.get("main")} | {p.get("concept") for p in d["parts"]}) - {None})
            diagram_index.append({"id": d["id"], "file": file_name, "concepts": concepts, "main": d.get("main"), "title": d["title"]})
        evidence_tag = ('<script id="atlas-diagrams" type="application/gzip-lazy" data-index="'
                        + html_lib.escape(json.dumps(diagram_index, separators=(",", ":")), quote=True) + '"></script>') if diagrams else ""
        evidence = (f'<script id="atlas-evidence" type="application/gzip-lazy" data-first="{",".join(f for f, _ in shard_files)}" '
                    f'data-files="{",".join(n for _, n in shard_files)}"></script>')
        html = html.replace('<script id="atlas-data" type="application/json">' + payload,
                            evidence + evidence_tag + '<script id="atlas-data" type="application/gzip">' + pack(dump(full)))
        overview = pack(overview)
        slot = f'<script id="atlas-geometry" type="application/gzip" data-detail="{name}">'
        html = html.replace(marker, packaged_labs(snapshot, dist, records) + slot + overview + "</script>")
        (dist / "index.html").write_bytes(html.encode("utf-8"))
        counts = {key: len(rows) for key, rows in records.items() if isinstance(rows, list)}
        counts["descriptions"] = sum(bool(c.get("description", {}).get("en") or c.get("description_findings")) for c in records["concepts"])
        manifest = {
            "commit": commit,
            "coreVersion": core["schema_version"],
            "coreTree": git("rev-parse", f"{commit}:03_Atlas_Core/data"),
            "counts": counts,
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
