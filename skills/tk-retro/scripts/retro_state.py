#!/usr/bin/env python3
"""Prepare, merge or clean up owned retrospective runs."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time

# Isolated Python omits the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from worktree_state import (StateError, project_directory, local_state_root, local_ignore, checked_directory,
                            tree_files, maintenance, exclusive, info, WRITER_LOCK,
                            identity, initialize_local_workspace, store)
from retro_reports import KST, RUN_DATE_FORMAT, RUN_NAME, merged_report, outline, upstream_reports

REPOSITORY = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*(/[A-Za-z0-9_-][A-Za-z0-9._-]*)?")


def cleanup(base, *, dry_run=False, selected=None):
    removed = []
    if not dry_run and not shutil.rmtree.avoids_symlink_attacks:
        raise StateError("Safe recursive deletion unavailable")
    for group in sorted(base.iterdir()):
        if group.name.startswith("."):
            continue
        try:
            if not checked_directory(group):
                continue
        except (StateError, OSError):
            continue
        for run in sorted(group.iterdir()):
            if not RUN_NAME.fullmatch(run.name) or (selected is not None and run != selected):
                continue
            try:
                if not checked_directory(run):
                    continue
                created = datetime.strptime(run.name[:17], RUN_DATE_FORMAT).timestamp()
                if time.time() - max(created, run.stat().st_mtime) < 2*86400:
                    continue
                files, _ = tree_files(run)
                if any(time.time()-entry.st_mtime < 2*86400 for _,entry in files):
                    continue
                if not os.access(group, os.W_OK | os.X_OK):
                    raise StateError(f"Cannot remove a run from directory: {group}")
                if any(not os.access(directory, os.W_OK | os.X_OK) for directory, _, _ in os.walk(run)):
                    raise StateError(f"Cannot remove contents from run: {run}")
                if dry_run:
                    removed.append(str(run))
                    continue
                # No active writer or unsafe descendant may be removed.
                with exclusive(run / WRITER_LOCK):
                    files, _ = tree_files(run, own_lock=True)
                    if any(time.time()-entry.st_mtime < 2*86400 for _,entry in files):
                        continue
                shutil.rmtree(run)
                removed.append(str(run))
            except (StateError, OSError, ValueError):
                if selected is not None:
                    raise
    return removed

def prepare_run(root, session, created):
    stamp = created.strftime(RUN_DATE_FORMAT)
    for suffix in range(10000):
        name = f"{stamp}-{session}" + (f"-{suffix}" if suffix else "")
        run = root / name
        try:
            run.mkdir(mode=0o700)
        except FileExistsError:
            continue
        checked_directory(run)
        return run
    raise StateError("No free retro run directory")


def upstream_path(repository, name):
    """Upstream reports outlive the worktree: one file per run, moved to done/ once upstream has it."""
    folder = store("retro", create=True) / repository
    checked_directory(folder, create=True)
    target = folder / f"{name}.md"
    if any(info(path) is not None for path in (target, folder / "done" / target.name)):
        raise StateError(f"Upstream report already exists: {target}")
    return target


def merge_output(args):
    created = datetime.now(KST)
    texts = {}
    first_number = 1
    for filename, reports in sorted(upstream_reports(args.runs).items()):
        texts[filename] = merged_report(filename, reports, args.session, created, first_number)
        first_number += sum(len(rows) for _, rows in reports)
    name = f"{created.strftime(RUN_DATE_FORMAT)}-{args.session}"
    targets = {upstream_path(Path(filename).stem, name): text for filename, text in texts.items()}
    for target, text in targets.items():
        with target.open("x", encoding="utf-8") as report:
            report.write(text)
    return {"files": [str(target) for target in targets]}


def prepare_output(args):
    created = datetime.now(KST)
    template = outline("<주제>", args.session, created) if args.session else None
    cwd, is_git = project_directory(args.cwd)
    state = local_state_root(cwd, is_git=is_git, create=True)
    with exclusive(state / WRITER_LOCK):
        if is_git:
            initialize_local_workspace(state, identity(cwd))
        else:
            local_ignore(state, create=True)
        root = state / "retro"
        checked_directory(root, create=True, private=False)
        result = {"root": str(root), "removed": []}
        if not args.session:
            return result
        run = prepare_run(root, args.session, created)
        result["run"] = str(run)
        with exclusive(run / WRITER_LOCK):
            target = run / ".template.md"
            target.write_text(template, encoding="utf-8")
            result["template"] = str(target)
            if args.upstream:
                result["upstream"] = [str(upstream_path(repository.replace("/", "-"), run.name))
                                      for repository in args.upstream]
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("prepare", "merge", "cleanup", "cleanup-plan"))
    p.add_argument("--cwd", type=Path, default=Path.cwd())
    p.add_argument("--session", help="first eight characters of the session identifier")
    p.add_argument("--upstream", action="append", metavar="OWNER/REPO",
                   help="also return where this run's report for that repository goes")
    p.add_argument("--run", type=Path, help="absolute path of the approved legacy retro run")
    p.add_argument("--runs", nargs="+", type=Path, help="absolute paths of the source retro runs or upstream report files to merge")
    args=p.parse_args()
    if args.session is not None and (args.command not in ("prepare", "merge")
                                     or not re.fullmatch(r"[A-Za-z0-9_-]{1,8}", args.session)):
        p.error("--session requires prepare or merge and a 1–8 character session identifier")
    if args.upstream and not (args.command == "prepare" and args.session):
        p.error("--upstream requires prepare with --session")
    if any(not REPOSITORY.fullmatch(repository) for repository in args.upstream or ()):
        p.error("--upstream requires <owner>/<repo>")
    if args.command == "merge" and not (args.runs and args.session):
        p.error("merge requires --session and --runs")
    if args.runs and args.command != "merge":
        p.error("--runs requires merge")
    if (args.command == "cleanup") != (args.run is not None):
        p.error("cleanup requires --run <approved absolute path>")
    try:
        if args.command in ("cleanup", "cleanup-plan"):
            base = Path.home().resolve(strict=True) / ".tigerkit" / "retro"
            removed = []
            if checked_directory(base.parent, shared_parent=True) and checked_directory(base):
                if args.command == "cleanup-plan":
                    removed = cleanup(base, dry_run=True)
                else:
                    with maintenance(base):
                        removed = cleanup(base, selected=args.run)
            if args.command == "cleanup" and not removed:
                raise StateError(f"Approved retro run is missing or no longer eligible: {args.run}")
            result = {"candidates": removed} if args.command == "cleanup-plan" else {"root": None, "removed": removed}
        else:
            result = merge_output(args) if args.command == "merge" else prepare_output(args)
        print(json.dumps(result, ensure_ascii=False))
    except PermissionError as exc:
        path = exc.filename or args.cwd
        p.exit(1, f"회고 작업을 마치지 못했습니다. 경로에 접근할 수 없습니다: {path}\n"
                  "경로 소유자에게 현재 계정의 접근 권한을 요청하거나 쓸 수 있는 작업 공간에서 다시 실행합니다.\n")
    except (StateError,OSError,ValueError) as exc:
        p.exit(1,str(exc)+"\n")

if __name__=="__main__":
    main()
