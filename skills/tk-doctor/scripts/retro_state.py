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

from worktree_state import (StateError, canonical, git, store, private_dir,
                            safe_entry, tree_files, maintenance, exclusive, WRITER_LOCK)

RUN = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}-[A-Za-z0-9_-]{1,80}")

def bucket(cwd):
    cwd = Path(canonical(cwd))
    result = git(cwd, "rev-parse", "--show-toplevel")
    if result.returncode == 0:
        name = Path(os.fsdecode(result.stdout).strip()).name
    elif b"not a git repository" in result.stderr.lower():
        name = "dir-" + cwd.name
    else:
        raise StateError("Cannot establish repository identity")
    return re.sub(r"[^A-Za-z0-9_.-]", "-", name).strip(".") or "dir-root"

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

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("prepare","cleanup"))
    p.add_argument("--cwd", type=Path, default=Path.cwd())
    args=p.parse_args()
    try:
        base=store("retro", create=True)
        with maintenance(base):
            removed=cleanup(base)
            root=None
            if args.command=="prepare":
                root=base/bucket(args.cwd)
                private_dir(root, create=True)
            print(json.dumps({"root":str(root) if root else None,"removed":removed},ensure_ascii=False))
    except (StateError,OSError,ValueError) as exc:
        p.exit(1,str(exc)+"\n")

if __name__=="__main__":
    main()
