#!/usr/bin/env python3
"""Resolve and maintain TigerKit's private state for a Git worktree."""

import argparse
import errno
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
from urllib.parse import unquote_to_bytes


KEY = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}-[a-f0-9]{24}")
WRITER_LOCK = ".worktree-write.lock"
LEGACY_FILES = {
    "SEED.md", "seed.md", "SPEC.md", "DESIGN.md", "handoff.md", "audit.md",
    "repository.json", "sdd.md", "pr-sweep.md", "pr-open.md", "pr-respond.md", "pr-rebase.md",
}
LEGACY_DIRS = {
    "handoffs", "evidence", "tmp", "retro", "teach", "study",
    "research", "explanations", "designs", "prototypes", "qa", "sdd-tmp",
}
LOCK_NAMES = {WRITER_LOCK, ".seed-write.lock", ".handoff-write.lock"}


class StateError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(path):
    return os.path.normcase(str(Path(path).resolve(strict=True)))


def git(path, *args):
    # Ignore variables that would redirect Git to a different index or repository.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["LC_ALL"] = "C"
    return subprocess.run(
        ["git", "-C", str(path), *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=15,
    )


def git_text(path, *args, optional=False):
    result = git(path, *args)
    if result.returncode:
        if optional and result.returncode == 1:
            return None
        raise StateError(f"Git {args[0]} failed at {path}")
    return os.fsdecode(result.stdout.removesuffix(b"\n"))


def info(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def fingerprint(path):
    entry = Path(path).stat()
    # st_dev는 macOS 재부팅마다 바뀔 수 있어 저장 신원에서 뺀다.
    identity = {"inode": entry.st_ino}
    birth = getattr(entry, "st_birthtime", None)
    if birth is None and sys.platform.startswith("linux"):
        try:
            result = subprocess.run(
                ["stat", "-c", "%w", "--", str(path)], capture_output=True, timeout=5,
            )
            birth = result.stdout.decode("ascii").strip() if result.returncode == 0 else None
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    if birth and birth != "-":
        identity["birth"] = birth
    return identity


def safe_entry(path, entry, directory, private=True):
    valid_type = stat.S_ISDIR if directory else stat.S_ISREG
    if (not valid_type(entry.st_mode)
            or (hasattr(os, "getuid") and entry.st_uid != os.getuid())
            or (getattr(entry, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
            or (not directory and entry.st_nlink != 1)
            or (private and os.name != "nt" and entry.st_mode & 0o077)):
        if directory and private:
            mode = " with mode 0700" if os.name != "nt" else ""
            raise StateError(f"Unsafe directory: {path}. Expected a directory owned by the current user{mode} and no symlink.")
        raise StateError(f"Unsafe {'directory' if directory else 'file'}: {path}")


def checked_directory(path, create=False, *, shared_parent=False, private=True):
    entry = info(path)
    if entry is None and create:
        try:
            path.mkdir(mode=0o700 if private else 0o777)
        except FileExistsError:
            pass
        entry = path.lstat()
    if entry is not None:
        safe_entry(path, entry, directory=True, private=private and not shared_parent)
        if shared_parent and os.name != "nt" and entry.st_mode & 0o022:
            raise StateError(f"Shared parent is writable by other users: {path}")
    return entry is not None


def store(name, create=False):
    home = Path.home().resolve(strict=True)
    base = home / ".tigerkit"
    path = base / name
    if checked_directory(base, create, shared_parent=True):
        checked_directory(path, create)
    return path


def digest(value):
    packed = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(packed.encode("ascii")).hexdigest()


def worktree_key(common, top):
    name = re.sub(r"[^a-z0-9_-]+", "-", Path(top).name.lower()).strip("-_")
    return f"{name[:40] or 'worktree'}-{digest([common, top])[:24]}"


def identity(repo):
    top = canonical(git_text(repo, "rev-parse", "--show-toplevel"))
    common = canonical(git_text(top, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    gitdir = canonical(git_text(top, "rev-parse", "--absolute-git-dir"))
    branch = git_text(top, "symbolic-ref", "--quiet", "--short", "HEAD", optional=True)
    head = git_text(top, "rev-parse", "--verify", "--quiet", "HEAD", optional=True)
    return {
        "key": worktree_key(common, top),
        "worktree": top,
        "common_dir": common,
        "git_dir": gitdir,
        "common_identity": fingerprint(common),
        "worktree_identity": fingerprint(top),
        "worktree_parent_identity": fingerprint(Path(top).parent),
        "git_dir_identity": fingerprint(gitdir),
        "branch": branch,
        "head": head,
    }


def read_json(path, *, private=True):
    entry = info(path)
    if entry is None:
        raise StateError(f"Missing metadata: {path}")
    safe_entry(path, entry, directory=False, private=private)
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, document):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".workspace-", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(document, handle, indent=2, ensure_ascii=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def checked_metadata(root, *, local=False):
    meta = read_json(root / "workspace.json", private=not local)
    if (not isinstance(meta, dict) or meta.get("version") != 1
            or any(not isinstance(meta.get(name), str) or not Path(meta[name]).is_absolute()
                   for name in ("worktree", "common_dir", "git_dir"))
            or (not local and meta.get("key") != root.name)
            or worktree_key(meta["common_dir"], meta["worktree"]) != meta.get("key")
            or not all(isinstance(meta.get(name), dict) for name in (
                "common_identity", "worktree_identity", "worktree_parent_identity",
                "git_dir_identity",
            ))
            or not all(isinstance(meta.get(name), str) for name in ("created_at", "last_access"))
            or (meta.get("anchor") is not None
                and not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", str(meta["anchor"])))):
        raise StateError(f"Invalid workspace identity: {root}")
    for name in ("common_identity", "worktree_identity", "worktree_parent_identity", "git_dir_identity"):
        meta[name].pop("device", None)  # 장치 번호를 저장하던 이전 기록
    return meta


def verify_common(meta):
    common = meta["common_dir"]
    if canonical(common) != common or fingerprint(common) != meta["common_identity"]:
        raise StateError(f"Git common directory identity changed: {common}")
    anchor = meta.get("anchor")
    if "birth" not in meta["common_identity"] and anchor and git(common, "--git-dir", common, "cat-file", "-e", anchor + "^{commit}").returncode:
        raise StateError(f"Stored Git anchor unavailable: {common}")
    if not anchor and "birth" not in meta["common_identity"]:
        raise StateError(f"Git identity has no birth time or committed anchor: {common}")


def check_root(current, root):
    if not checked_directory(root):
        if checked_directory(store("worktree-trash")) and info(store("worktree-trash") / root.name):
            raise StateError(f"Workspace is in worktree-trash; restore {root.name} first")
        return None
    meta = checked_metadata(root)
    if any(meta[name] != current[name] for name in ("worktree", "common_dir", "common_identity")):
        raise StateError(f"Workspace identity conflict: {root}")
    verify_common(meta)
    return meta


@contextmanager
def exclusive(path):
    try:
        path.mkdir()
    except FileExistsError:
        raise StateError(f"Writer or interrupted operation holds {path}") from None
    created = path.lstat()
    try:
        yield
    finally:
        remaining = path.lstat()
        if (created.st_dev, created.st_ino) != (remaining.st_dev, remaining.st_ino):
            raise StateError(f"Writer lock identity changed: {path}")
        path.rmdir()


@contextmanager
def maintenance(base):
    path = base / ".maintenance"
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    if info(path) is not None:
        safe_entry(path, path.lstat(), directory=False)
    with os.fdopen(os.open(path, flags, 0o600), "r+b") as handle:
        safe_entry(path, os.fstat(handle.fileno()), directory=False)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise StateError(f"Workspace maintenance is busy: {path}") from error
        yield


def update_metadata(root, current, previous):
    meta = {
        **current,
        "version": 1,
        "anchor": (previous or {}).get("anchor") or current["head"],
        "created_at": (previous or {}).get("created_at") or now(),
        "last_access": now(),
    }
    verify_common(meta)
    write_json(root / "workspace.json", meta)


def legacy_base(current):
    return Path(current["worktree"]) / ".tigerkit"


def recognized(directory, name):
    return name in (LEGACY_DIRS if directory else LEGACY_FILES)


def managed_run_owners():
    catalog = Path(__file__).resolve().parents[1] / "references" / "install-catalog.json"
    with catalog.open(encoding="utf-8") as handle:
        packages = json.load(handle).get("packages")
    if not isinstance(packages, dict):
        raise StateError(f"Invalid installed package catalog: {catalog}")
    return set(packages) | {"tk-app-verify", "tk-browser-verify", "tk-prep", "tk-prototype"}


def managed_legacy_path(relative, is_dir, owners):
    name = relative.name
    parts = relative.parts
    if len(parts) == 1:
        return recognized(is_dir, name)
    if len(parts) > 2:
        return True
    if parts[0] in {"evidence", "tmp"}:
        return is_dir and name in owners
    if parts[0] == "handoffs":
        return not is_dir and re.fullmatch(r"\d{8}-\d{6}-.+\.md", name)
    if parts[0] == "retro":
        return bool(re.match(r"\d{4}-\d{2}-\d{2}-", name))
    if parts[0] == "qa":
        return not is_dir and "-" in name and name.endswith(".html")
    if parts[0] in {"designs", "prototypes", "teach", "study", "research"}:
        return is_dir
    return True


def tree_files(base, legacy=False, own_lock=False, tracked=(), scopes=(), reference_scan=False):
    """Return safe leaves, plus top-level items outside TigerKit's legacy scope."""
    files = []
    excluded = []
    owners = managed_run_owners() if legacy else set()

    def visit(directory):
        with os.scandir(directory) as iterator:
            entries = sorted(iterator, key=lambda entry: entry.name)
        for entry in entries:
            path = Path(entry.path)
            rel = path.relative_to(base)
            if own_lock and rel.parts == (WRITER_LOCK,):
                continue
            if reference_scan and entry.name in {"secret-input", "sensitive"}:
                continue
            if legacy and scopes and rel.parts[0] not in scopes and entry.name != WRITER_LOCK:
                continue
            if entry.name in LOCK_NAMES or entry.name.endswith(".lock") or entry.name.startswith(".migration-"):
                raise StateError(f"Potential active writer: {path}")
            is_dir = entry.is_dir(follow_symlinks=False)
            if legacy:
                if entry.name in {"secret-input", "sensitive"}:
                    excluded.append(str(path))
                    continue
                tracked_path = (Path(".tigerkit") / rel).as_posix().casefold()
                if tracked_path in tracked:
                    excluded.append(str(path))
                    continue
                if not managed_legacy_path(rel, is_dir, owners):
                    if entry.is_symlink() and (
                        managed_legacy_path(rel, not is_dir, owners) or managed_legacy_path(rel, True, owners)
                    ):
                        raise StateError(f"Unsafe legacy link: {path}")
                    excluded.append(str(path))
                    continue
            entry_stat = entry.stat(follow_symlinks=False)
            safe_entry(path, entry_stat, directory=is_dir, private=False)
            if is_dir:
                if os.name != "nt" and entry_stat.st_mode & 0o022:
                    raise StateError(f"Directory is writable by other users: {path}")
                visit(path)
            else:
                files.append((rel, entry_stat))

    entry = info(base)
    if entry is not None:
        safe_entry(base, entry, directory=True, private=not legacy)
        if os.name != "nt" and entry.st_mode & 0o022:
            raise StateError(f"Directory is writable by other users: {base}")
        visit(base)
    return files, excluded


def protected_path(base, relative):
    current = base
    for component in relative.parts[:-1]:
        current /= component
        if not checked_directory(current):
            break
    return base / relative


def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() if hasattr(
            hashlib, "file_digest"
        ) else streaming_hash(handle)


def streaming_hash(handle):
    sha = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        sha.update(block)
    return sha.hexdigest()


def legacy_references(path, base, targets=()):
    # Read bytes without printing contents. Match old path syntax in text, URL and JSON.
    needles = tuple(os.fsencode(f".tigerkit/{target}".lower()) for target in targets)
    if not needles:
        needles = (b".tigerkit/", os.fsencode(str(base).lower()).replace(b"\\", b"/"))
    keep = 3 * max(map(len, needles))
    previous = b""
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            data = previous + block
            normalized = unquote_to_bytes(data).lower().replace(b"\\", b"/").replace(b"//", b"/")
            if any(needle in normalized for needle in needles):
                return True
            previous = data[-keep:]
    return False


def migration_plan(current, root, cleanup=False, scopes=(), selection=(), own_lock=False,
                   own_legacy_lock=False):
    action = "legacy-cleanup" if cleanup else "migrate"
    base = legacy_base(current)
    if info(base / "workspace.json") is not None:
        raise StateError("Worktree-local TigerKit state is active; legacy migration is unavailable for this directory")
    patterns = [f":(icase).tigerkit/{scope}" for scope in scopes] or [":(icase).tigerkit/"]
    tracked = git_text(current["worktree"], "ls-files", "-z", "--", *patterns)
    tracked_paths = {path.casefold() for path in tracked.split("\0")}
    files, excluded = tree_files(
        base, legacy=True, own_lock=own_legacy_lock, tracked=tracked_paths, scopes=scopes,
    )
    entries = []
    for relative, entry in files:
        source = base / relative
        destination = Path("SEED.md") if relative == Path("seed.md") else relative
        target = protected_path(root, destination)
        size = entry.st_size
        mode = 0o600 | (entry.st_mode & stat.S_IXUSR)
        sha = file_hash(source)
        target_stat = info(target)
        status = "copy"
        if target_stat is not None:
            safe_entry(target, target_stat, directory=False)
            status = "verified" if (file_hash(target) == sha and (
                os.name == "nt" or stat.S_IMODE(target_stat.st_mode) == mode
            )) else "conflict"
        references_legacy = legacy_references(source, base)
        entries.append({
            "source": str(source), "destination": str(target), "bytes": size,
            "source_mode": stat.S_IMODE(entry.st_mode), "target_mode": mode,
            "sha256": sha, "status": status, "legacy_path_reference": references_legacy,
        })
    if {"SEED.md", "seed.md"} <= {Path(entry["source"]).name for entry in entries
                               if Path(entry["source"]).parent == base}:
        # Both names cannot safely be copied onto a case-insensitive home volume.
        raise StateError("Both legacy Seed spellings exist; resolve their identity first")
    all_entries = entries
    if selection:
        available = {Path(item["source"]).relative_to(base).as_posix(): item for item in entries}
        if set(selection) - available.keys():
            raise StateError("Every selected path must be an eligible legacy file")
        entries = [available[name] for name in sorted(set(selection))]
    protected_by = []
    if cleanup and entries:
        old_paths = tuple(Path(item["source"]).relative_to(base).as_posix() for item in entries)
        protected_by = [
            item["source"] for item in all_entries
            if item["legacy_path_reference"] and legacy_references(Path(item["source"]), base, old_paths)
        ]
        home_files, _ = tree_files(root, own_lock=own_lock, reference_scan=True)
        for relative, _ in home_files:
            candidate = root / relative
            if candidate.suffix.lower() in {
                ".md", ".html", ".json", ".yaml", ".yml", ".txt", ".csv", ".svg", ".js", ".css",
            } and legacy_references(candidate, base, old_paths):
                protected_by.append(str(candidate))
        indexed = git_text(
            current["worktree"], "grep", "-Iizl", "-E", "-e", r"(\.|%2e)tigerkit",
            "--", ".", ":(exclude,icase).tigerkit/secret-input/", optional=True,
        )
        for name in (indexed or "").split("\0"):
            if not name:
                continue
            candidate = Path(current["worktree"]) / name
            candidate_stat = info(candidate)
            if candidate_stat and stat.S_ISREG(candidate_stat.st_mode) and legacy_references(
                candidate, base, old_paths,
            ):
                protected_by.append(str(candidate))
        protected_by = sorted(set(protected_by))
    plan = {
        "action": action, "worktree": current["worktree"], "root": str(root),
        "protected_by": protected_by,
        "identity": current["common_identity"], "worktree_identity": current["worktree_identity"],
        "entries": entries, "excluded": sorted(excluded),
        "bytes": sum(item["bytes"] for item in entries),
    }
    return {**plan, "approval": digest(plan)}


def approved(plan, token):
    if token != plan["approval"]:
        raise StateError("Plan changed or approval missing; review a fresh plan")


def show(plan):
    # Hashes (including those of protected inputs) are internal approval evidence.
    public = {key: value for key, value in plan.items() if key != "entries"}
    if "entries" in plan:
        public["entries"] = [
            {key: value for key, value in row.items() if key != "sha256"}
            for row in plan["entries"]
        ]
    print(json.dumps(public, ensure_ascii=True, indent=2))


@contextmanager
def legacy_parent(worktree, relative):
    # Hold each ancestor by descriptor so replacing a component cannot redirect an unlink.
    if os.open not in os.supports_dir_fd or os.unlink not in os.supports_dir_fd:
        raise StateError("This platform cannot bind legacy file mutations to a directory descriptor")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        fd = os.open(worktree, flags)
        stack.callback(os.close, fd)
        directory = Path(worktree)
        for part in (".tigerkit", *relative.parts[:-1]):
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
            directory /= part
            entry = os.fstat(fd)
            safe_entry(directory, entry, directory=True, private=False)
            if entry.st_mode & 0o022:
                raise StateError(f"Directory is writable by other users: {directory}")
        yield fd


@contextmanager
def open_legacy(worktree, relative):
    with legacy_parent(worktree, relative) as parent:
        fd = os.open(relative.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as handle:
            source = Path(worktree) / ".tigerkit" / relative
            safe_entry(source, os.fstat(fd), directory=False, private=False)
            yield parent, handle


def no_overwrite_copy(item, root, worktree):
    source = Path(item["source"])
    target = Path(item["destination"])
    relative = target.relative_to(root)
    directory = root
    for component in relative.parts[:-1]:
        directory /= component
        checked_directory(directory, create=True)
    safe_entry(source, source.lstat(), directory=False, private=False)
    if info(target) is not None:
        raise StateError(f"Destination appeared during migration: {target}")
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".migration-", delete=False) as out:
        temporary = Path(out.name)
        try:
            source_path = source.relative_to(Path(worktree) / ".tigerkit")
            with open_legacy(worktree, source_path) as (_, handle):
                sha = hashlib.sha256()
                for block in iter(lambda: handle.read(1024 * 1024), b""):
                    sha.update(block)
                    out.write(block)
            if sha.hexdigest() != item["sha256"]:
                raise StateError(f"Source changed during migration: {source}")
            os.chmod(temporary, item["target_mode"])
            out.flush()
            os.fsync(out.fileno())
            out.close()
            # An exclusive link publishes the fully written file without replacing a race.
            os.link(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def remove_legacy(plan, base):
    if plan["protected_by"]:
        raise StateError("Selected originals still have legacy references")
    for item in plan["entries"]:
        if item["status"] != "verified" or item["legacy_path_reference"]:
            raise StateError(f"Original requires a verified copy and portable references: {item['source']}")
    parents = set()
    for item in plan["entries"]:
        source = Path(item["source"])
        target = Path(item["destination"])
        safe_entry(target, target.lstat(), directory=False)
        relative = source.relative_to(base)
        with open_legacy(base.parent, relative) as (parent_fd, handle):
            original = os.fstat(handle.fileno())
            if streaming_hash(handle) != item["sha256"] or file_hash(target) != item["sha256"]:
                raise StateError(f"Source or verified copy changed: {source}")
            latest = os.stat(relative.name, dir_fd=parent_fd, follow_symlinks=False)
            if (original.st_dev, original.st_ino, original.st_mtime_ns) != (
                latest.st_dev, latest.st_ino, latest.st_mtime_ns
            ):
                raise StateError(f"Legacy file identity changed: {source}")
            os.unlink(relative.name, dir_fd=parent_fd)
        for parent in source.parents:
            if parent == base:
                break
            parents.add(parent)
    for directory in sorted(parents, key=lambda path: (-len(path.parts), str(path))):
        relative = directory.relative_to(base)
        with legacy_parent(base.parent, relative) as fd:
            remove_empty(relative.name, fd)


def remove_empty(name, parent_fd):
    try:
        os.rmdir(name, dir_fd=parent_fd)
    except OSError as error:
        if error.errno not in {errno.ENOTEMPTY, errno.EEXIST, errno.ENOENT}:
            raise


def project_directory(cwd):
    top = Path(canonical(cwd))
    if not top.is_dir():
        raise StateError(f"Project path must be a directory: {top}")
    try:
        result = git(top, "rev-parse", "--show-toplevel")
    except FileNotFoundError:
        if any(info(path / ".git") is not None for path in (top, *top.parents)):
            raise StateError(f"Git is required to verify this worktree: {top}") from None
        return top, False
    if result.returncode == 0:
        return Path(canonical(os.fsdecode(result.stdout).removesuffix("\n"))), True
    if b"not a git repository" not in result.stderr.lower():
        raise StateError(f"Cannot establish project directory: {top}")
    return top, False


def local_state_root(directory, *, is_git, create=False):
    root = Path(directory) / ".tigerkit"
    home = Path.home().resolve()
    global_root = home / ".tigerkit"
    artifacts = global_root / "artifacts"
    if (root.parent.samefile(home)
            or (global_root.is_dir() and root.parent.samefile(global_root))
            or (artifacts.is_dir() and any(parent.samefile(artifacts) for parent in root.parents))):
        raise StateError(f"Work directory state conflicts with the home TigerKit store: {root}")
    if is_git and git_text(directory, "ls-files", "-z", "--", ":(icase).tigerkit/"):
        raise StateError(f"Tracked files in the TigerKit state directory: {root}")
    checked_directory(root, create, private=False)
    return root


def local_ignore(root, *, create=False):
    ignore = root / ".gitignore"
    entry = info(ignore)
    if entry is None and create:
        fd, temporary = tempfile.mkstemp(prefix=".ignore-", dir=root)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(b"*\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.link(temporary, ignore)
        finally:
            os.unlink(temporary)
        entry = ignore.lstat()
    if entry is not None:
        safe_entry(ignore, entry, directory=False, private=False)
        lines = ignore.read_bytes().replace(b"\r\n", b"\n").split(b"\n")
        rules = [line.rstrip(b" ") for line in lines
                 if line.rstrip(b" ") and not line.startswith(b"#")]
        if not rules or rules[-1] != b"*":
            raise StateError(f"Existing ignore rules do not exclude all TigerKit state: {ignore}")


def local_workspace_metadata(root, current):
    if info(root / "workspace.json") is None:
        return None
    meta = checked_metadata(root, local=True)
    if any(meta[name] != current[name] for name in (
        "common_dir", "common_identity", "worktree_identity", "git_dir_identity",
    )):
        raise StateError(f"Workspace identity conflict: {root}")
    verify_common(meta)
    return meta


def initialize_local_workspace(root, current):
    meta = local_workspace_metadata(root, current)
    local_ignore(root, create=True)
    update_metadata(root, current, meta)


def run_local_workspace(args, current):
    create = args.command == "create"
    root = local_state_root(current["worktree"], is_git=True, create=create)
    for scope in args.scope:
        path = root / scope
        entry = info(path)
        if entry is not None:
            safe_entry(path, entry, directory=scope not in LEGACY_FILES, private=False)
    if create:
        with exclusive(root / WRITER_LOCK):
            initialize_local_workspace(root, current)
    else:
        local_workspace_metadata(root, current)
        local_ignore(root)
    print(root)


def seed_observation(target):
    entry = info(target)
    if entry is None:
        return None
    safe_entry(target, entry, directory=False, private=False)
    return {"device": entry.st_dev, "inode": entry.st_ino, "size": entry.st_size,
            "mode": stat.S_IMODE(entry.st_mode), "sha256": file_hash(target)}


def seed_root(args):
    current = identity(args.repo)
    root = local_state_root(current["worktree"], is_git=True)
    if info(root / ".gitignore") is None or local_workspace_metadata(root, current) is None:
        raise StateError(f"State root is not prepared; run create --scope SEED.md first: {root}")
    local_ignore(root)
    if (current["head"] or "unborn") != args.expect_head:
        raise StateError(f"HEAD changed: {current['head'] or 'unborn'}")
    return current, root


def run_seed_write(args):
    # Mechanical part of the Seed write contract; the caller judges task, owner and approval.
    if args.expect != "absent" and not re.fullmatch(r"[0-9a-f]{64}", args.expect):
        raise StateError("--expect must be a SHA-256 hex digest or 'absent'")
    data = args.input.read_bytes()
    _, root = seed_root(args)
    target = root / "SEED.md"
    published = None
    try:
        with exclusive(root / WRITER_LOCK), exclusive(root / ".seed-write.lock"):
            current, root = seed_root(args)
            if "seed.md" in os.listdir(root):
                raise StateError(f"Legacy seed.md is present; migrate it with approval first: {root}")
            home = store("worktrees") / current["key"]
            if any(info(home / name) is not None for name in ("SEED.md", "seed.md")):
                raise StateError(f"Home-store Seed copy exists; reconcile it with approval first: {home}")
            before = seed_observation(target)
            if (before or {}).get("sha256", "absent") != args.expect:
                raise StateError(f"SEED.md does not match --expect: {(before or {}).get('sha256', 'absent')}")
            fd, temporary = tempfile.mkstemp(prefix=".seed-", dir=root)
            try:
                with os.fdopen(fd, "wb") as handle:
                    if before:
                        os.fchmod(handle.fileno(), before["mode"])
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                if seed_observation(target) != before:
                    raise StateError("SEED.md changed before publish")
                if before is None:
                    os.link(temporary, target)  # fails instead of clobbering a new file
                else:
                    os.replace(temporary, target)
                published = {"path": str(target), "before": before}
            finally:
                Path(temporary).unlink(missing_ok=True)
            published["after"] = after = seed_observation(target)
            if after is None or after["sha256"] != hashlib.sha256(data).hexdigest():
                raise StateError("Published SEED.md does not match the input")
    except (StateError, OSError) as error:
        if published is None:
            raise
        # Exit 3: SEED.md was already replaced; the caller must re-read it before any retry.
        print(json.dumps(published, indent=2), flush=True)
        print(f"worktree_state: PUBLISHED, then failed: {error}", file=sys.stderr)
        sys.exit(3)
    print(json.dumps(published, indent=2))


def state_target(root, relative):
    parts = Path(relative).parts
    if (Path(relative).is_absolute() or len(parts) < 2 or parts[0] not in LEGACY_DIRS
            or any(part in ("", ".", "..") or part.startswith(".") for part in parts)):
        raise StateError(f"--path must be a relative file under one of {sorted(LEGACY_DIRS)}: {relative}")
    return root.joinpath(*parts)


def prepared_root(repo, scope):
    current = identity(repo)
    root = local_state_root(current["worktree"], is_git=True)
    if info(root / ".gitignore") is None or local_workspace_metadata(root, current) is None:
        raise StateError(f"State root is not prepared; run create --scope {scope} first: {root}")
    local_ignore(root)
    return root


def run_state_write(args):
    # Locked, no-clobber write of one record under the worktree state root (evidence, handoffs, ...).
    if args.expect != "absent" and not re.fullmatch(r"[0-9a-f]{64}", args.expect):
        raise StateError("--expect must be a SHA-256 hex digest or 'absent'")
    data = sys.stdin.buffer.read()
    if not data:
        raise StateError("Refusing to write an empty record from standard input")
    state_target(Path("/"), args.path)
    scope = Path(args.path).parts[0]
    root = prepared_root(args.repo, scope)
    with exclusive(root / WRITER_LOCK):
        # Re-resolve inside the lock: the worktree identity or state root may have moved.
        if prepared_root(args.repo, scope) != root:
            raise StateError(f"State root changed while acquiring the writer lock: {root}")
        target = state_target(root, args.path)
        directory = root
        for part in target.relative_to(root).parts[:-1]:
            directory = directory / part
            if info(directory) is None:
                directory.mkdir(mode=0o700)
            checked_directory(directory, private=False)
        before = seed_observation(target)
        if (before or {}).get("sha256", "absent") != args.expect:
            raise StateError(f"{target} does not match --expect: {(before or {}).get('sha256', 'absent')}")
        fd, temporary = tempfile.mkstemp(prefix=".state-", dir=directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                os.fchmod(handle.fileno(), 0o600)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            if seed_observation(target) != before:
                raise StateError(f"{target} changed before publish")
            if before is None:
                os.link(temporary, target)  # fails instead of clobbering a file that appeared
            else:
                os.replace(temporary, target)
        finally:
            Path(temporary).unlink(missing_ok=True)
        after = seed_observation(target)
        if after is None or after["sha256"] != hashlib.sha256(data).hexdigest():
            raise StateError(f"Written record does not match the input: {target}")
    print(json.dumps({"path": str(target), "sha256": after["sha256"],
                      "replaced": (before or {}).get("sha256")}, indent=2))


def run_state_run(args):
    # One command under the writer lock, for work that writes more than the one record state-write takes:
    # what callers otherwise spell as mkdir lock, resolve again, run, rmdir.
    command = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    if not command:
        raise StateError("state-run needs a command after --")

    def checked_root():
        root = prepared_root(args.repo, args.scope[0])
        for scope in args.scope:  # the checks `resolve --scope` makes
            entry = info(root / scope)
            if entry is not None:
                safe_entry(root / scope, entry, directory=True, private=False)
        return root

    # An interrupted run keeps the lock, as any interrupted writer does: what the command started may still
    # be writing. So Ctrl-C ends this process the way other signals do, without the release that unwinding
    # a KeyboardInterrupt would run. A SIGINT that was ignored at the start stays ignored.
    if signal.getsignal(signal.SIGINT) is signal.default_int_handler:
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    root = checked_root()
    with exclusive(root / WRITER_LOCK):
        if checked_root() != root:
            raise StateError(f"State root changed while acquiring the writer lock: {root}")
        code = subprocess.run(command, env={**os.environ, "TIGERKIT_STATE_ROOT": str(root)}).returncode
    sys.exit(code if code >= 0 else 128 - code)


def prepare_secret_directory(args, current):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.run_id):
        raise StateError("Run ID must have 1–128 ASCII letters, digits, underscores or hyphens and start with a letter or digit")
    root = local_state_root(current["worktree"], is_git=True, create=True)
    scope = root / "secret-input"
    directory = scope / args.run_id
    with exclusive(root / WRITER_LOCK):
        local_state_root(current["worktree"], is_git=True)
        if os.name != "nt" and root.lstat().st_mode & 0o022:
            raise StateError(f"Secret input parent is writable by other users: {root}")
        initialize_local_workspace(root, current)
        ignore = root / ".gitignore"
        if os.name != "nt" and ignore.lstat().st_mode & 0o022:
            raise StateError(f"Secret input Git exclusion is writable by other users: {ignore}")
        for path in (scope, directory):
            checked_directory(path, create=True)
            if path.name not in os.listdir(path.parent):
                raise StateError(f"Secret input directory spelling conflicts with an existing entry: {path}")
            if os.name != "nt" and stat.S_IMODE(path.lstat().st_mode) != 0o700:
                raise StateError(f"Secret input directory must have mode 0700: {path}")
        if git(current["worktree"], "check-ignore", "-q", "--", str(directory / "input.json")).returncode:
            raise StateError(f"Cannot verify Git exclusion for secret input: {directory}")
    print(directory)


def run_workspace(args):
    current = identity(args.repo)
    command = args.command
    if command in ("resolve", "create"):
        run_local_workspace(args, current)
        return
    if command == "secret-dir":
        prepare_secret_directory(args, current)
        return
    root = store("worktrees") / current["key"]
    git_paths = registrations(current["common_dir"])
    if any(root.is_relative_to(path) for path in (*git_paths, current["common_dir"])):
        raise StateError(f"State store is inside a worktree or Git common directory: {root}")
    previous = check_root(current, root)
    cleanup = command.startswith("legacy-cleanup")
    if command.endswith("-plan"):
        show(migration_plan(current, root, cleanup, selection=args.select))
        return
    plan = migration_plan(current, root, cleanup, selection=args.select)
    approved(plan, args.approve)
    if any(item["status"] == "conflict" for item in plan["entries"]):
        raise StateError("Destination conflicts with legacy state; both copies are preserved")
    if not plan["entries"]:
        show(plan)
        return
    if cleanup and any(
        item["status"] != "verified" or item["legacy_path_reference"]
        for item in plan["entries"]
    ):
        raise StateError("Each original requires a verified copy and portable references")
    verify_common(previous or {**current, "anchor": current["head"]})
    base = store("worktrees", create=True)
    with maintenance(base):
        current = identity(args.repo)
        if current["key"] != root.name:
            raise StateError("Worktree identity changed")
        previous = check_root(current, root)
        if previous is None:
            # Publish a fully initialized state root, avoiding half-created identity records.
            with tempfile.TemporaryDirectory(dir=base, prefix=".initialize-") as stage:
                staged = Path(stage)
                update_metadata(staged, current, None)
                if info(root) is not None:
                    raise StateError(f"State root appeared during initialization: {root}")
                staged.rename(root)
        with exclusive(root / WRITER_LOCK), exclusive(legacy_base(current) / WRITER_LOCK):
            previous = check_root(current, root)
            fresh = migration_plan(
                current, root, cleanup, selection=args.select, own_lock=True, own_legacy_lock=True,
            )
            approved(fresh, args.approve)
            if cleanup:
                remove_legacy(fresh, legacy_base(current))
            else:
                for item in fresh["entries"]:
                    if item["status"] == "copy":
                        no_overwrite_copy(item, root, current["worktree"])
                verified = migration_plan(current, root, selection=args.select, own_legacy_lock=True)
                if any(item["status"] != "verified" for item in verified["entries"]):
                    raise StateError("Copy verification failed; original files are preserved")
            update_metadata(root, current, previous)
            show(fresh)
        if cleanup:
            legacy = legacy_base(current)
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            fd = os.open(legacy.parent, flags)
            try:
                remove_empty(legacy.name, fd)
            finally:
                os.close(fd)


def registrations(common):
    listing = git_text(common, "--git-dir", common, "worktree", "list", "--porcelain", "-z")
    paths = {}
    for record in listing.split("\0\0"):
        if not record:
            continue
        fields = record.split("\0")
        if not fields[0].startswith("worktree "):
            raise StateError("Invalid Git worktree registration")
        top = fields[0][len("worktree "):]
        if not Path(top).is_absolute():
            raise StateError("Git returned a nonabsolute worktree")
        normalized = os.path.normcase(str(Path(top).resolve()))
        if normalized in paths:
            raise StateError("Duplicate Git worktree registration")
        paths[normalized] = fields[1:]
    if not paths:
        raise StateError("Git returned no worktree registrations")
    return paths


def classify(meta):
    try:
        verify_common(meta)
    except StateError as error:
        return "Conflict", str(error)
    top = Path(meta["worktree"])
    known = registrations(meta["common_dir"])
    if str(top) in known:
        if info(top) is None:
            return "Unknown", "Registered path is unavailable"
        current = identity(top)
        if (current["key"] != meta["key"]
                or current["common_identity"] != meta["common_identity"]):
            return "Conflict", "Registered path resolves to a different Git identity"
        if (current["worktree_identity"] != meta["worktree_identity"]
                or current["git_dir_identity"] != meta["git_dir_identity"]):
            return "Reconnected", "Same Git identity and path with a new checkout"
        return "Active", None
    if info(top) is not None:
        return "Conflict", "Unregistered path exists"
    if fingerprint(top.parent) != meta["worktree_parent_identity"]:
        return "Unknown", "Previous worktree parent is unavailable or changed"
    if info(Path(meta["git_dir"])) is not None:
        # A linked worktree keeps its administrative directory across git worktree move.
        return "Unknown", "Previous Git worktree registration still exists or moved"
    return "Detached", None


def path_snapshot(root, files):
    return [
        [str(relative), entry.st_size, stat.S_IMODE(entry.st_mode), entry.st_ino,
         entry.st_mtime_ns, file_hash(root / relative)]
        for relative, entry in files
    ]


def inventory_record(root, own_lock=False):
    row = {"key": root.name, "path": str(root), "status": "Unknown"}
    try:
        if KEY.fullmatch(root.name) is None or not checked_directory(root):
            raise StateError(f"Invalid workspace path: {root}")
        meta = checked_metadata(root)
        row.update({key: meta[key] for key in ("worktree", "common_dir", "last_access")})
        row["status"], reason = classify(meta)
        if reason:
            row["reason"] = reason
        files, _ = tree_files(root, own_lock=own_lock)
        row["bytes"] = sum(entry.st_size for _, entry in files)
        row["important"] = sorted({relative.parts[0] for relative, _ in files} - {"workspace.json", "tmp"})
        return row, files
    except (StateError, OSError, ValueError, subprocess.SubprocessError) as error:
        row.update(status="Unknown", reason=str(error))
        return row, []


def inventory():
    root = store("worktrees")
    rows = []
    if checked_directory(root):
        rows = [inventory_record(path)[0] for path in sorted(root.iterdir())
                if not path.name.startswith(".")]
    trash = store("worktree-trash")
    trashed = [inventory_record(path)[0] for path in sorted(trash.iterdir())
               if not path.name.startswith(".")] if checked_directory(trash) else []
    print(json.dumps({"worktrees": rows, "trash": trashed}, ensure_ascii=True, indent=2))


def relocation_plan(action, keys, source, target, own_locks=False):
    rows = []
    snapshots = []
    for key in keys:
        if KEY.fullmatch(key) is None:
            raise StateError(f"Invalid workspace key: {key}")
        path = source / key
        if not checked_directory(path):
            raise StateError(f"Workspace does not exist: {path}")
        row, files = inventory_record(path, own_lock=own_locks)
        allowed = {"Detached"} if action == "cleanup" else {"Detached", "Active", "Reconnected"}
        if row["status"] not in allowed:
            raise StateError(f"{path} is {row['status']}: {row.get('reason', 'registered worktree')}")
        if info(target / key) is not None:
            raise StateError(f"Destination already exists: {target / key}")
        row["destination"] = str(target / key)
        rows.append(row)
        snapshots.append(path_snapshot(path, files))
    plan = {"action": action, "entries": rows}
    return {**plan, "approval": digest([plan, snapshots])}


def run_relocation(args):
    action = args.command.split("-")[0]
    state = store("worktrees")
    trash = store("worktree-trash")
    source, target = (state, trash) if action == "cleanup" else (trash, state)
    keys = sorted(set(args.keys))
    plan = relocation_plan(action, keys, source, target)
    if args.command.endswith("-plan"):
        show(plan)
        return
    approved(plan, args.approve)
    store("worktrees", create=True)
    store("worktree-trash", create=True)
    held = []
    moved = []
    with maintenance(state):
        try:
            for key in keys:
                lock = source / key / WRITER_LOCK
                lock.mkdir()
                held.append(source / key)
            fresh = relocation_plan(action, keys, source, target, own_locks=True)
            approved(fresh, args.approve)
            for key in keys:
                origin = source / key
                destination = target / key
                row, _ = inventory_record(origin, own_lock=True)
                earlier = next(entry for entry in fresh["entries"] if entry["key"] == key)
                if row["status"] != earlier["status"] or info(destination) is not None:
                    raise StateError(f"Workspace classification or destination changed: {origin}")
                origin.rename(destination)
                moved.append(key)
                if action == "cleanup":
                    confirmation, _ = inventory_record(destination, own_lock=True)
                    if confirmation["status"] != "Detached":
                        raise StateError(f"Workspace became available during cleanup: {origin}")
        except (StateError, OSError) as error:
            if moved:
                remaining = moved.copy()
                for key in reversed(moved):
                    try:
                        if info(source / key) is None:
                            (target / key).rename(source / key)
                            remaining.remove(key)
                    except OSError:
                        continue
                moved = remaining
            if moved:
                raise StateError(f"{error}; records still at {target}: {', '.join(moved)}") from error
            raise
        finally:
            for path in held:
                owner = target / path.name if path.name in moved else path
                (owner / WRITER_LOCK).rmdir()
    show(fresh)



def run_session(args):
    cwd, is_git = project_directory(args.cwd)
    if is_git:
        raise StateError("Git repository detected; use worktree state")
    create = args.command == "session-create"
    root = local_state_root(cwd, is_git=False, create=create)
    meta = root / "session.json"
    def verify():
        if info(meta) is not None and read_json(meta, private=False).get("cwd") != str(cwd):
            raise StateError("Session identity mismatch")
    if create:
        with exclusive(root / WRITER_LOCK):
            verify()
            local_ignore(root, create=True)
            write_json(meta, {"cwd": str(cwd), "last_access": now()})
    else:
        verify()
        local_ignore(root)
    print(root)


def session_cleanup_plan(keys, own_locks=False):
    base, trash = store("sessions"), store("session-trash")
    rows, snapshots = [], []
    for key in sorted(set(keys)):
        if KEY.fullmatch(key) is None:
            raise StateError("Invalid session key")
        root = base / key
        if not checked_directory(root):
            raise StateError(f"Missing session: {root}")
        meta = read_json(root / "session.json")
        if worktree_key("session", meta["cwd"]) != key:
            raise StateError("Session identity mismatch")
        files, _ = tree_files(root, own_lock=own_locks)
        latest = max([datetime.fromisoformat(meta["last_access"]).timestamp()] +
                     [entry.st_mtime for _, entry in files])
        if datetime.now(timezone.utc).timestamp() - latest < 14 * 86400:
            raise StateError(f"Session is within 14-day retention: {root}")
        if info(trash / key) is not None:
            raise StateError(f"Session trash destination exists: {key}")
        rows.append({"key": key, "path": str(root), "destination": str(trash / key),
                     "last_access": meta["last_access"],
                     "bytes": sum(entry.st_size for _, entry in files)})
        snapshots.append(path_snapshot(root, files))
    plan = {"action": "session-cleanup", "entries": rows}
    return {**plan, "approval": digest([plan, snapshots])}


def session_inventory():
    base = store("sessions")
    rows = []
    if checked_directory(base):
        for root in sorted(base.iterdir()):
            if not KEY.fullmatch(root.name):
                continue
            try:
                rows.append(session_cleanup_plan([root.name])["entries"][0])
            except (StateError, OSError, ValueError, KeyError) as error:
                rows.append({"key": root.name, "path": str(root), "protected": str(error)})
    print(json.dumps({"sessions": rows}, ensure_ascii=True, indent=2))


def run_session_cleanup(args):
    keys = sorted(set(args.keys))
    plan = session_cleanup_plan(keys)
    if args.command.endswith("-plan"):
        show(plan)
        return
    approved(plan, args.approve)
    base = store("sessions", create=True)
    trash = store("session-trash", create=True)
    with maintenance(base):
        held, moved = [], []
        try:
            for key in keys:
                (base / key / WRITER_LOCK).mkdir()
                held.append(key)
            fresh = session_cleanup_plan(keys, own_locks=True)
            approved(fresh, args.approve)
            for key in keys:
                (base / key).rename(trash / key)
                moved.append(key)
        except (StateError, OSError, ValueError):
            for key in reversed(moved.copy()):
                if info(base / key) is None:
                    (trash / key).rename(base / key)
                    moved.remove(key)
            raise
        finally:
            for key in held:
                ((trash if key in moved else base) / key / WRITER_LOCK).rmdir()
    show(fresh)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in (
        "resolve", "create", "migrate-plan", "migrate-apply", "legacy-cleanup-plan", "legacy-cleanup-apply",
    ):
        sub = commands.add_parser(name, aliases=["path"] if name == "resolve" else [])
        sub.add_argument("--repo", required=name != "resolve", default=Path.cwd() if name == "resolve" else None, type=Path)
        if name.endswith("-apply"):
            sub.add_argument("--approve", required=True)
        if name not in {"resolve", "create"}:
            sub.add_argument("--select", metavar="LEGACY_RELATIVE_FILE", action="append", default=[])
        if name in {"resolve", "create"}:
            sub.add_argument("--scope", action="append", default=[],
                             choices=sorted(LEGACY_FILES | LEGACY_DIRS | {"secret-input", "artifacts"}))
        sub.set_defaults(handler=run_workspace)
    sub = commands.add_parser("secret-dir")
    sub.add_argument("--repo", required=True, type=Path)
    sub.add_argument("--run-id", required=True)
    sub.set_defaults(handler=run_workspace)
    sub = commands.add_parser("seed-write")
    sub.add_argument("--repo", required=True, type=Path)
    sub.add_argument("--input", required=True, type=Path)
    sub.add_argument("--expect", required=True, help="current SEED.md SHA-256 or 'absent'")
    sub.add_argument("--expect-head", required=True,
                     help="checkout HEAD the caller verified, or 'unborn'")
    sub.set_defaults(handler=run_seed_write)
    sub = commands.add_parser("state-write", help="write standard input to one state record under the writer lock")
    sub.add_argument("--repo", required=True, type=Path)
    sub.add_argument("--path", required=True, help="path under the state root, e.g. evidence/<task>/<run>/start.md")
    sub.add_argument("--expect", default="absent", help="current record SHA-256 to replace, or 'absent' (default)")
    sub.set_defaults(handler=run_state_write)
    sub = commands.add_parser("state-run", help="run one command under the writer lock; exits with its code")
    sub.add_argument("--repo", required=True, type=Path)
    sub.add_argument("--scope", action="append", required=True, choices=sorted(LEGACY_DIRS),
                     help="state directory the command writes under; repeat for more than one")
    sub.add_argument("argv", nargs=argparse.REMAINDER, metavar="-- command",
                     help="the command and its arguments; it gets the state root as TIGERKIT_STATE_ROOT")
    sub.set_defaults(handler=run_state_run)
    commands.add_parser("inventory").set_defaults(handler=lambda _: inventory())
    for name in ("cleanup-plan", "cleanup-apply", "restore-plan", "restore-apply"):
        sub = commands.add_parser(name)
        sub.add_argument("keys", nargs="+")
        if name.endswith("-apply"):
            sub.add_argument("--approve", required=True)
        sub.set_defaults(handler=run_relocation)
    for name in ("session-resolve", "session-create"):
        sub = commands.add_parser(name)
        sub.add_argument("--cwd", required=True, type=Path)
        sub.set_defaults(handler=run_session)
    commands.add_parser("session-inventory").set_defaults(handler=lambda _: session_inventory())
    for name in ("session-cleanup-plan", "session-cleanup-apply"):
        sub = commands.add_parser(name)
        sub.add_argument("keys", nargs="+")
        if name.endswith("-apply"):
            sub.add_argument("--approve", required=True)
        sub.set_defaults(handler=run_session_cleanup)
    args = parser.parse_args()
    if args.command == "path":
        args.command = "resolve"
    try:
        args.handler(args)
    except (StateError, OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"worktree_state: {error}\n")


if __name__ == "__main__":
    main()
