"""Bind browser evidence to the selected worktree's existing TigerKit state."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


def state_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo", type=Path, required=True, help="absolute Git worktree path")
    parser.add_argument("--state-resolver", type=Path, required=True,
                        help="installed tk-doctor/scripts/worktree_state.py")


def state_root(repo: Path, resolver: Path) -> Path:
    if not all(path.is_absolute() and ".." not in path.parts for path in (repo, resolver)):
        raise ValueError("absolute worktree and resolver paths are required")
    valid_name = resolver.parts[-3:] == ("tk-doctor", "scripts", "worktree_state.py")
    if not valid_name or resolver.resolve(strict=True) != resolver or not resolver.is_file():
        raise ValueError("expected the installed tk-doctor worktree state resolver")
    identity = resolver.parents[1] / "SKILL.md"
    if identity.is_symlink() or not identity.is_file():
        raise ValueError("tk-doctor package identity is unavailable")
    frontmatter = identity.read_text(encoding="utf-8").split("---", 2)
    if (len(frontmatter) != 3 or frontmatter[0] != ""
            or not re.search(r"(?m)^name:[ \t]*tk-doctor[ \t]*$", frontmatter[1])):
        raise ValueError("tk-doctor package identity mismatch")
    command = subprocess.run([sys.executable, "-E", "-s", str(resolver), "resolve",
                              "--repo", str(repo), "--scope", "evidence"],
                             capture_output=True, text=True, timeout=15)
    if command.returncode:
        raise ValueError("worktree state resolution failed: " + command.stderr.strip())
    root = Path(command.stdout.removesuffix("\n"))
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("resolver did not return an existing canonical state directory")
    return root


def evidence_path(root: Path, output: Path, *, existing: bool, owner: str | None) -> Path:
    if not output.is_absolute() or ".." in output.parts:
        raise ValueError("an absolute evidence path without parent traversal is required")
    relative = output.relative_to(root).parts
    if (len(relative) < 3 or relative[0] != "evidence"
            or any(part.startswith(".") for part in relative)
            or (owner is not None and (len(relative) != 3 or relative[1] != owner))):
        raise ValueError("expected a run directory under the selected worktree's evidence root")
    directory = output if existing else output.parent
    while directory != root:
        info = directory.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o022
                or (hasattr(os, "getuid") and info.st_uid != os.getuid())):
            raise ValueError("evidence directory must be owned, ordinary and protected against other writers")
        directory = directory.parent
    if output.resolve(strict=existing) != output:
        raise ValueError("output must not traverse symlinks")
    return output


@contextmanager
def evidence_writer(repo: Path, resolver: Path, output: Path, *, existing: bool,
                    owner: str | None = None):
    root = state_root(repo, resolver)
    target = evidence_path(root, output, existing=existing, owner=owner)
    lock = root / ".worktree-write.lock"
    lock.mkdir(mode=0o700)
    try:
        if state_root(repo, resolver) != root:
            raise ValueError("worktree state changed before the evidence write")
        yield evidence_path(root, target, existing=existing, owner=owner)
    finally:
        lock.rmdir()
