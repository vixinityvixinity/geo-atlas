"""Compare an ordinary PC folder against Git. Run from a separate clone."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]


def git(*args, cwd=REPO, data=None):
    return subprocess.check_output(["git", *args], cwd=cwd, input=data)


def documents():
    if os.name == "nt":
        import ctypes
        buf = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf):
            raise ValueError("Cannot resolve Documents")
        return Path(buf.value)
    return Path.home() / "Documents"


def digest(data):
    if b"\0" not in data:
        try:
            data.decode("utf-8")
            data = data.replace(b"\r\n", b"\n")
        except UnicodeDecodeError:
            pass
    return hashlib.sha256(data).hexdigest()


def checked(root, name):
    parts = name.split("/")
    p = root
    for part in parts:
        if (part in ("", ".", "..") or part.lower() == ".git" or ":" in part
                or "\\" in part or part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()):
            raise ValueError(f"Unsafe path {name}")
        p /= part
        if p.is_symlink() or p.is_junction():
            raise ValueError(f"Link in {name}")
    if p.exists() and not p.is_file():
        raise ValueError(f"File conflict {name}")
    return p


def blob_map(sha):
    blobs = {}
    for row in git("ls-tree", "-rz", sha).split(b"\0"):
        if row:
            info, name = row.split(b"\t", 1)
            mode, kind, oid = info.split()
            if mode not in (b"100644", b"100755"):
                raise ValueError(f"Unsupported Git entry {name!r}")
            blobs[name.decode()] = oid
    return blobs


def hashes(blobs):
    # One process, bounded memory even for large snapshots.
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=REPO,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        result = {}
        for name, oid in blobs.items():
            proc.stdin.write(oid + b"\n")
            proc.stdin.flush()
            size = int(proc.stdout.readline().split()[2])
            content = proc.stdout.read(size)
            if len(content) != size or proc.stdout.read(1) != b"\n":
                raise ValueError(f"Short blob {name}")
            result[name] = digest(content)
        proc.stdin.close()
        if proc.wait():
            raise ValueError("Git object read failed")
    return result


def compare(pc, revision):
    sha = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    blobs = blob_map(sha)
    local = checked(pc, ".gitignore")
    policies = [git("show", sha + ":.gitignore")]
    if local.exists() and local.read_bytes() != policies[0]:
        policies.append(local.read_bytes())
    # Empty index, independent policies. Local negations cannot expose
    # excluded material and ignored tracked files stay outside the mirror.
    with tempfile.TemporaryDirectory() as tmp:
        git("init", "-q", tmp)
        rules = Path(tmp, ".gitignore")
        config = ["-c", "core.ignorecase=true", "-c", "core.excludesFile=" + os.devnull]
        names = None
        for policy in policies:
            rules.write_bytes(policy)
            raw = git(*config, "--work-tree", str(pc), "ls-files", "-zo",
                      "--exclude-from=" + str(rules), cwd=tmp)
            found = set(raw.decode().split("\0")[:-1])
            names = found if names is None else names & found
            if not blobs:
                continue
            ignored = subprocess.run(["git", *config, "check-ignore", "--no-index", "-z", "--stdin"],
                                     cwd=tmp, input=("\0".join(blobs) + "\0").encode(),
                                     stdout=subprocess.PIPE)
            if ignored.returncode not in (0, 1):
                raise ValueError("Ignore check failed")
            for name in ignored.stdout.decode().split("\0")[:-1]:
                blobs.pop(name)
    if len({n.casefold() for n in names | blobs.keys()}) != len(names | blobs.keys()):
        raise ValueError("Case collision in mirror")
    remote = hashes(blobs)
    disk = {}
    changes = []
    for name in sorted(names | blobs.keys()):
        path = checked(pc, name)
        if path.exists():
            disk[name] = digest(path.read_bytes())
        if disk.get(name) != remote.get(name):
            status = "new" if name not in remote else "deleted" if name not in disk else "changed"
            changes.append(dict(path=name, status=status, pc=disk.get(name), repo=remote.get(name)))
    return dict(commit=sha, changes=changes), disk, blobs


def report(result, out):
    rows = result["changes"]
    summary = ", ".join(f"{sum(r['status'] == s for r in rows)} {s}" for s in ("new", "changed", "deleted"))
    print(result["commit"], summary)
    if out:
        for name in ("status.json", "status.md"):
            checked(out, name)
        out.mkdir(parents=True, exist_ok=True)
        lines = [f"# PC against {result['commit']}", "", summary, ""]
        lines.extend(f"- {r['status']} `{r['path']}`" for r in rows[:25])
        if len(rows) > 25:
            lines.append("See status.json for all paths and SHA-256 hashes.")
        for name, content in (("status.json", json.dumps(result, indent=2)), ("status.md", "\n".join(lines))):
            with tempfile.NamedTemporaryFile(dir=out, delete=False) as f:
                f.write((content + "\n").encode())
            os.replace(f.name, out / name)
    else:
        for r in rows:
            print(r["status"], r["path"])


def protected(name):
    return name.lower().startswith(("03_atlas_core/", "04_website/src/data/", "04_website/dist/",
                                    "04_website/src/geolab/", "04_website/world/data/",
                                    "05_renderer/data/", "06_geolab/", "09_archives/"))


def install_with_backup(pc, result, disk, blobs, work):
    if work:
        archive = checked(pc, "09_Archives/sync/backups/placeholder").parent
        archive.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(dir=archive))
        print("Backup", backup)
        (backup / "plan.json").write_bytes(json.dumps(result, indent=2).encode())
        for row in work:
            name = row["path"]
            if row["pc"]:
                saved = backup / "files" / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(checked(pc, name), saved)
                if digest(saved.read_bytes()) != row["pc"]:
                    raise ValueError(f"Changed during backup {name}")
        for row in work:
            name = row["path"]
            path = checked(pc, name)
            body = git("cat-file", "blob", blobs[name].decode())
            path.parent.mkdir(parents=True, exist_ok=True)
            if row["pc"]:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                    f.write(body)
                if digest(path.read_bytes()) != row["pc"]:
                    raise ValueError(f"Changed during pull {name}")
                os.replace(f.name, path)
            else:
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                    f.write(body)
                # Publish a complete new file only if the destination still doesn't exist.
                os.link(f.name, path)
                os.unlink(f.name)
            disk[name] = row["repo"]


def pull(pc, result, disk, blobs, force):
    state = Path(git("rev-parse", "--absolute-git-dir").decode().strip()) / (
        "pc-" + hashlib.sha256(os.fsencode(pc)).hexdigest() + ".json")
    base = json.loads(state.read_bytes()) if state.exists() else None
    rows = result["changes"]
    if rows and not force and disk != base:
        raise ValueError("Unsynced PC changes or unknown baseline. Review status before --force.")
    work = [r for r in rows if not protected(r["path"]) and r["status"] != "new"]
    for r in rows:
        if protected(r["path"]) or r["status"] == "new":
            print("Owner review, left untouched", r["path"])
    install_with_backup(pc, result, disk, blobs, work)
    # Never record unresolved local edits as a clean baseline.
    expected = disk.copy()
    for r in rows:
        if r["repo"] is None:
            expected.pop(r["path"], None)
        else:
            expected[r["path"]] = r["repo"]
    state.write_bytes(json.dumps(expected, sort_keys=True).encode())
    return int(disk != expected)


def export(pc, result, branch, paths):
    if not branch or not branch.startswith("pc/") or not paths:
        raise ValueError("Specify --branch pc/name and explicit --path entries")
    if git("status", "--porcelain"):
        raise ValueError("Export clone must be clean")
    rows = {r["path"]: r for r in result["changes"]}
    for name in paths:
        if name not in rows or protected(name) or not rows[name]["pc"]:
            raise ValueError(f"Cannot export {name}")
    git("switch", "--no-track", "-c", branch, result["commit"])
    for name in paths:
        body = checked(pc, name).read_bytes()
        if digest(body) != rows[name]["pc"]:
            raise ValueError(f"PC changed during export {name}")
        target = checked(REPO, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    git("--literal-pathspecs", "add", "--", *paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "pull", "export"])
    parser.add_argument("--pc", type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--branch")
    parser.add_argument("--path", action="append")
    args = parser.parse_args()
    pc = (args.pc or documents() / "TGeo Atlas").resolve(strict=True)
    if not pc.is_dir() or pc.is_relative_to(REPO) or (pc / ".git").exists():
        raise ValueError("Use a separate non-Git PC folder")
    if args.out and args.out.resolve().is_relative_to(pc) and not args.out.resolve().is_relative_to(pc / "09_Archives"):
        raise ValueError("Keep reports outside mirror scope")
    if args.out and args.out.resolve().is_relative_to(REPO):
        raise ValueError("Keep reports outside the Git checkout")
    if args.action != "pull" and args.force:
        parser.error("--force is pull-only")
    if args.action != "status" and not (pc / "MANIFEST.json").is_file():
        raise ValueError("Missing PC workspace manifest")
    if args.action != "status":
        if args.commit:
            parser.error("--commit is status-only")
        git("fetch", "origin", "refs/heads/main:refs/remotes/origin/main")
    result, disk, blobs = compare(pc, args.commit or "origin/main")
    report(result, args.out)
    if args.action == "pull":
        return pull(pc, result, disk, blobs, args.force)
    if args.action == "export":
        export(pc, result, args.branch, args.path)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
