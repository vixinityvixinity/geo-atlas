"""The full set of checks over one workspace, shared by `tgeo.py all`, the baseline and the gate test."""
import json
from pathlib import Path

from . import artifacts, core_checks
from .loader import TOOLS_DIR, core_source, discover_core
from .report import WARNING, Report

BASELINE = TOOLS_DIR / "tests" / "workspace-baseline.json"


def other_core_errors(workspace, primary):
    """Errors in the other loose Core copies (renderer, website). Warnings there repeat the primary's."""
    r = Report()
    for other in discover_core(workspace):
        if other.inner is not None or primary is None or str(other) == str(primary):
            continue
        manifest, data = other.load()
        sub = core_checks.run_core_checks(manifest, data, base=other.path)
        where = _relative(other.path, workspace)
        for f in sub.findings:
            if f["severity"] == "error":
                r.error(f["check"], f["code"], f["message"], f"{where}: {f['location']}")
        r.stats.setdefault("other_core_copies", []).append(where)
    return r


def full_report(workspace, core=None):
    """Return (report, core_source). core_source is None when no Core dataset is found."""
    src = core_source(core) if core else next(iter(discover_core(workspace)), None)
    r = Report()
    data = None
    if src is None:
        r.error("workspace", "core-not-found", f"no Core dataset under {workspace}")
    else:
        manifest, data = src.load()
        r.merge(core_checks.run_core_checks(manifest, data, base=src.path if src.inner is None else None))
        r.stats["core_source"] = _relative(src, workspace)
        r.merge(other_core_errors(workspace, src))
    for path, prefix in artifacts.find_builds(workspace):
        label = _relative(f"{path}!{prefix}" if prefix is not None else path, workspace)
        r.merge(artifacts.check_rebuild(path, prefix, label=label))
    r.merge(artifacts.check_integrations(workspace))
    r.merge(artifacts.check_copies(workspace))
    r.merge(artifacts.check_hashes(workspace))
    r.merge(artifacts.check_simulation_assets(workspace, data))
    r.merge(artifacts.check_viewer_data(workspace, data))
    return r, src


def _relative(location, workspace):
    text = str(location)
    for root in {str(Path(workspace).resolve()), str(Path(workspace))}:
        text = text.replace(root + "/", "").replace(root + "\\", "")
    return text.replace("\\", "/")


def warning_keys(report, workspace):
    return sorted({f"{f['check']}/{f['code']}@{_relative(f['location'], workspace)}"
                   for f in report.findings if f["severity"] == WARNING})


def read_baseline():
    if not BASELINE.exists():
        return set()
    return set(json.loads(BASELINE.read_text(encoding="utf-8"))["accepted_warnings"])


def write_baseline(report, workspace):
    keys = warning_keys(report, workspace)
    with open(BASELINE, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({
            "note": "Warnings accepted as known. Regenerate with: python 08_Tools/verification/tgeo.py baseline",
            "accepted_warnings": keys,
        }, indent=2, ensure_ascii=False) + "\n")
    return keys
