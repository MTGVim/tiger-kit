#!/usr/bin/env python3
"""수정 전 코드를 읽기 전용으로 비교할 임시 checkout을 만들고 지웁니다.

create는 <state-root>/tmp/<skill>/<run-id>/baseline-source/에 지정한 revision을 detached로 만듭니다.
원래 저장소의 객체만 빌려 쓰는 별도 저장소라서 원래 저장소의 ref, worktree 목록과 설정은 그대로입니다.
lockfile이 있는 폴더마다 lockfile이 현재 worktree와 같으면 node_modules의 패키지를 심볼릭 링크로 연결합니다.
.vite 같은 캐시 폴더는 연결하지 않아, 여기서 띄운 서버의 캐시가 현재 worktree에 섞이지 않습니다.
workspace 패키지 링크가 있으면 현재 코드가 섞이므로 연결하지 않습니다. 연결하지 못한 폴더와 이유는
not_linked에 나옵니다. submodule은 받지 않습니다.

remove는 create가 남긴 표식의 실행 ID와 경로가 맞는 폴더만 지웁니다. 추적 파일의 변경, 새 파일, 새 commit이나
복사한 파일의 변경이 있으면 지우지 않고 알립니다. 그 checkout의 .gitignore가 제외하는 빌드 산출물은 함께 지웁니다.
그 폴더에서 띄운 서버는 먼저 끝냅니다. 만들 권한과 승인은 호출한 업무가 확인합니다.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys

import worktree_state
from worktree_state import StateError

LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb")
# Hidden folders that hold packages. Any other one is a cache, which a server here would rewrite under the current one.
PACKAGE_FOLDERS = (".bin", ".pnpm", ".bun", ".store")
MARKER = ".git/tigerkit-base-checkout.json"


def git(path, *args):
    # worktree_state.git gives up after 15 seconds, too short for checking out a large repository.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    done = subprocess.run(["git", "-C", str(path), "-c", "core.hooksPath=/dev/null",
                           "-c", "core.excludesFile=/dev/null", *args],
                          capture_output=True, env={**env, "LC_ALL": "C"})
    if done.returncode:
        raise StateError(f"git {args[0]} failed at {path}: {os.fsdecode(done.stderr).strip()}")
    return done.stdout


def names(raw):
    return [os.fsdecode(name) for name in raw.split(b"\0") if name]


def workspace_links(modules):
    """Links in node_modules that lead to a package's working source instead of an installed copy."""
    entries = [entry for path in modules.iterdir()
               for entry in (path.iterdir() if path.name.startswith("@") and path.is_dir() else [path])]
    return [entry.name for entry in entries if entry.is_symlink() and "node_modules" not in entry.resolve().parts]


def link_dependencies(repo, base):
    linked, not_linked = {}, {}
    folders = {Path(name).parent for name in names(git(base, "ls-files", "-z")) if Path(name).name in LOCKFILES}
    for folder in sorted(folders):
        ours, theirs = repo / folder, base / folder
        modules = ours / "node_modules"
        same = all((ours / name).is_file() == (theirs / name).is_file()
                   and (not (ours / name).is_file() or (ours / name).read_bytes() == (theirs / name).read_bytes())
                   for name in LOCKFILES)
        if not same:
            reason = "lockfile이 다릅니다"
        elif not modules.is_dir():
            reason = "현재 worktree에 node_modules가 없습니다"
        elif (theirs / "pnpm-workspace.yaml").exists() or workspace_links(modules):
            reason = "workspace 패키지가 현재 코드를 가리킵니다"
        elif os.path.lexists(theirs / "node_modules"):
            reason = "revision에 node_modules가 있습니다"
        else:
            (theirs / "node_modules").mkdir()
            for entry in modules.resolve().iterdir():
                if not (entry.name.startswith(".") and entry.is_dir()) or entry.name in PACKAGE_FOLDERS:
                    (theirs / "node_modules" / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
            linked[(folder / "node_modules").as_posix()] = str(modules.resolve())
            continue
        not_linked[folder.as_posix()] = reason
    return linked, not_linked


def copy_files(repo, base, wanted):
    copied = {}
    for name in wanted:
        relative = Path(name)
        source, target = repo / relative, base / relative
        if relative.is_absolute() or {"..", ".git", ".tigerkit"} & set(relative.parts):
            raise StateError(f"--copy takes a path inside the worktree: {name}")
        if not source.is_file() or source.resolve() != source:
            raise StateError(f"--copy takes a regular file, not a link or directory: {name}")
        if names(git(repo, "ls-files", "-z", "--", f":(literal){name}")) or os.path.lexists(target):
            raise StateError(f"--copy takes untracked files that the revision does not have: {name}")
        if base not in target.parent.resolve().parents and target.parent.resolve() != base:
            raise StateError(f"--copy target leaves the checkout: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
            handle.write(source.read_bytes())
        copied[relative.as_posix()] = worktree_state.file_hash(target)
    return copied


def create(args, root, base):
    repo = Path(worktree_state.identity(args.repo)["worktree"])
    revision = git(repo, "rev-parse", "--verify", "--end-of-options", f"{args.rev}^{{commit}}").decode().strip()
    objects = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    algorithm = git(repo, "rev-parse", "--show-object-format").decode().strip()
    for path in (root / "tmp", base.parent.parent, base.parent):
        worktree_state.checked_directory(path, create=True)
    base.mkdir(mode=0o700)
    try:
        git(base, "init", "-q", "--template=", f"--object-format={algorithm}")
        (base / ".git/objects/info/alternates").write_bytes(objects)
        record = {"run_id": args.run_id, "path": str(base), "revision": revision, "linked": {}, "copied": {}}
        worktree_state.write_json(base / MARKER, record)
        git(base, "checkout", "-q", "--detach", revision)
        record["copied"] = copy_files(repo, base, args.copy)
        record["linked"], not_linked = link_dependencies(repo, base)
        excluded = "".join("/" + re.sub(r"([\\*?\[ ])", r"\\\1", name) + "\n" for name in (*record["copied"], *record["linked"]))
        (base / ".git/info").mkdir(exist_ok=True)
        (base / ".git/info/exclude").write_text(excluded, encoding="utf-8")
        worktree_state.write_json(base / MARKER, record)
    except BaseException:
        shutil.rmtree(base)  # made above by this call; links are removed, not followed
        raise
    return {**record, "not_linked": not_linked}


def user_changes(base, record):
    """What would be lost by deleting the checkout."""
    status = names(git(base, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames"))
    changes = [entry[3:] for entry in status]
    if git(base, "rev-parse", "HEAD").decode().strip() != record["revision"] or git(base, "for-each-ref"):
        changes.append("새 commit, branch 또는 stash")
    if os.path.lexists(base / ".tigerkit"):  # ignores itself, so git status does not show it
        changes.append(".tigerkit")
    for name, digest in record["copied"].items():
        path = base / name
        if os.path.lexists(path) and (path.is_symlink() or not path.is_file() or worktree_state.file_hash(path) != digest):
            changes.append(name)
    return changes


def remove(args, root, base):
    if not all(worktree_state.checked_directory(path) for path in (root / "tmp", base.parent.parent, base.parent, base)):
        raise StateError(f"No checkout for this run: {base}")
    if not worktree_state.checked_directory(base / ".git", private=False):
        raise StateError(f"Marker is missing; nothing was removed: {base}")
    record = worktree_state.read_json(base / MARKER)
    if record.get("run_id") != args.run_id or record.get("path") != str(base):
        raise StateError(f"Marker belongs to another run; nothing was removed: {base}")
    changes = user_changes(base, record)
    if changes:
        raise StateError("변경이 있어 지우지 않았습니다. 옮기거나 되돌린 뒤 다시 실행합니다: " + ", ".join(changes))
    shutil.rmtree(base)
    return {"removed": str(base)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for handler in (create, remove):
        sub = commands.add_parser(handler.__name__)
        sub.add_argument("--repo", type=Path, required=True, help="현재 worktree 절대 경로")
        sub.add_argument("--skill", required=True, help="호출한 업무의 tmp 폴더 이름. 예: tk-browser-verify")
        sub.add_argument("--run-id", required=True, help="이번 실행 ID")
        sub.set_defaults(handler=handler)
        if handler is create:
            sub.add_argument("--rev", required=True, help="수정 전 commit")
            sub.add_argument("--copy", action="append", default=[], metavar="FILE",
                             help="함께 복사할 비추적 파일의 worktree 상대 경로. 반복 가능")
    args = parser.parse_args()
    # Unwind on these signals too, so that a cancelled create leaves neither a half checkout nor the lock.
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), lambda number, frame: sys.exit(128 + number))
    try:
        for value in (args.skill, args.run_id):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", value):
                raise StateError("--skill and --run-id take letters, digits, underscores and hyphens")
        prepared = subprocess.run(
            [sys.executable, worktree_state.__file__, "create" if args.command == "create" else "resolve",
             "--repo", str(args.repo), "--scope", "tmp"], capture_output=True, text=True)
        if prepared.returncode:
            raise StateError(prepared.stderr.strip())
        root = Path(prepared.stdout.removesuffix("\n"))
        with worktree_state.exclusive(root / worktree_state.WRITER_LOCK):
            result = args.handler(args, root, root / "tmp" / args.skill / args.run_id / "baseline-source")
    except (StateError, OSError, ValueError) as error:
        parser.exit(1, f"base_checkout: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
