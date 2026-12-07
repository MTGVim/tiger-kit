#!/usr/bin/env python3
"""Resolve the shared retro root and expire old, owned run directories."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import stat
import time

from worktree_state import (StateError, project_directory, local_state_root, local_ignore, private_dir,
                            safe_entry, tree_files, maintenance, exclusive, WRITER_LOCK,
                            identity, initialize_local_workspace)

RUN = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}-[A-Za-z0-9_-]{1,80}")

def cleanup(base):
    removed = []
    if not shutil.rmtree.avoids_symlink_attacks:
        raise StateError("Safe recursive deletion unavailable")
    for group in sorted(base.iterdir()):
        if group.name.startswith("."):
            continue
        try:
            if not private_dir(group):
                continue
        except (StateError, OSError):
            continue
        for run in sorted(group.iterdir()):
            if not RUN.fullmatch(run.name):
                continue
            try:
                if not private_dir(run):
                    continue
                created = datetime.strptime(run.name[:17], "%Y-%m-%d-%H%M%S").timestamp()
                if time.time() - max(created, run.stat().st_mtime) < 2*86400:
                    continue
                files, _ = tree_files(run)
                if any(time.time()-entry.st_mtime < 2*86400 for _,entry in files):
                    continue
                # No active writer or unsafe descendant may be removed.
                with exclusive(run / WRITER_LOCK):
                    files, _ = tree_files(run, own_lock=True)
                    if any(time.time()-entry.st_mtime < 2*86400 for _,entry in files):
                        continue
                shutil.rmtree(run)
                removed.append(str(run))
            except (StateError, OSError, ValueError):
                continue
    return removed

def retro_directory(path):
    try:
        private_dir(path, create=True)
    except StateError:
        entry = path.lstat()
        safe_entry(path, entry, directory=True, private=False)
        if os.name != "nt" and stat.S_IMODE(entry.st_mode) == 0o755:
            raise StateError(f"Retro directory requires mode 0700: {path}. Verify ownership and restrict its permissions before retrying.") from None
        raise


def prepare_run(root, session):
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    for suffix in range(10000):
        name = f"{stamp}-{session}" + (f"-{suffix}" if suffix else "")
        run = root / name
        try:
            run.mkdir(mode=0o700)
        except FileExistsError:
            continue
        private_dir(run)
        return run
    raise StateError("No free retro run directory")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("prepare","cleanup"))
    p.add_argument("--cwd", type=Path, default=Path.cwd())
    p.add_argument("--session", help="first eight characters of the session identifier")
    p.add_argument("--upstream", action="store_true", help="create a private upstream directory")
    args=p.parse_args()
    if args.session is not None and (args.command != "prepare" or not re.fullmatch(r"[A-Za-z0-9_-]{1,8}", args.session)):
        p.error("--session requires prepare and a 1–8 character session identifier")
    if args.upstream and args.session is None:
        p.error("--upstream requires --session")
    try:
        if args.command == "cleanup":
            base = Path.home().resolve(strict=True) / ".tigerkit" / "retro"
            removed = []
            if private_dir(base.parent, shared_parent=True) and private_dir(base):
                with maintenance(base):
                    removed = cleanup(base)
            result = {"root": None, "removed": removed}
        else:
            cwd, is_git = project_directory(args.cwd)
            state = local_state_root(cwd, is_git=is_git, create=True)
            with exclusive(state / WRITER_LOCK):
                if is_git:
                    initialize_local_workspace(state, identity(cwd))
                else:
                    local_ignore(state, create=True)
                root = state / "retro"
                retro_directory(root)
                result = {"root": str(root), "removed": []}
                if args.session:
                    run = prepare_run(root, args.session)
                    if args.upstream:
                        private_dir(run / "upstream", create=True)
                    result["run"] = str(run)
        print(json.dumps(result, ensure_ascii=False))
    except (StateError,OSError,ValueError) as exc:
        p.exit(1,str(exc)+"\n")

if __name__=="__main__":
    main()
