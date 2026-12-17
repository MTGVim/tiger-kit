#!/usr/bin/env python3
"""Prepare a new movie manifest from integer-millisecond event capture ranges."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_movie import cut_capture
from scan_visual import save_details


def evidence_root(repo):
    package = Path(__file__).resolve().parents[4] / "tk-ask-repo"
    script = package / "scripts/worktree_state.py"
    identity = package / "SKILL.md"
    if not repo.is_absolute() or not repo.is_dir() or repo.resolve(strict=True) != repo:
        raise ValueError("expected a canonical worktree directory")
    if (not script.is_file() or script.resolve(strict=True) != script
            or identity.is_symlink() or not identity.is_file()
            or not identity.read_text(encoding="utf-8").startswith("---\nname: tk-ask-repo\n")):
        raise ValueError(f"missing or invalid tk-ask-repo resolver in the tk-video installation at {package.parent}")
    result = subprocess.run([sys.executable, "-I", "-B", str(script), "resolve", "--repo", str(repo),
                             "--scope", "evidence"], capture_output=True, text=True, check=True, timeout=15)
    root = Path(result.stdout.removesuffix("\n"))
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError("invalid worktree state root")
    return root


@contextmanager
def evidence_writer(repo, target):
    root = evidence_root(repo)
    parts = target.relative_to(root / "evidence").parts
    if len(parts) < 2 or any(part.startswith(".") for part in parts):
        raise ValueError("expected an existing run under the worktree evidence directory")
    lock = root / ".worktree-write.lock"
    lock.mkdir()
    created = lock.lstat()
    try:
        if root != evidence_root(repo):
            raise ValueError("worktree state changed")
        directory = root
        for name in ("evidence", *parts):
            directory /= name
            info = directory.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
                raise ValueError("expected a run directory owned by the current user")
        yield
    finally:
        if not os.path.samestat(created, lock.lstat()):
            raise ValueError("worktree lock changed")
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="absolute capture worktree")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--range-ms", type=int, nargs=2, action="append", required=True,
                        metavar=("START", "END"), help="keep [START, END) in the given order")
    args = parser.parse_args()
    try:
        if (not args.manifest.is_absolute() or args.manifest.suffix != ".json"
                or args.output.parent != args.manifest.parent or args.output.suffix != ".json"):
            raise ValueError("use an absolute capture JSON and a new sibling JSON output")
        with evidence_writer(args.repo, args.manifest.parent):
            result = cut_capture(args.manifest, args.range_ms)
            payload = json.dumps(result, ensure_ascii=False, allow_nan=False)
            save_details(args.output, payload)
            if args.output.read_bytes() != payload.encode():
                raise ValueError("could not verify the saved edit")
    except FileExistsError:
        print(json.dumps({"status": "blocked", "detail": "worktree lock or output exists"}))
        return 2
    except (ValueError, TypeError, OSError, OverflowError, KeyError, subprocess.SubprocessError) as error:
        detail = str(error) if isinstance(error, ValueError) else "check capture paths and new output"
        print(json.dumps({"status": "failed", "detail": detail}))
        return 1
    print(json.dumps({"manifest": str(args.output), "timing": "edited", "end_ms": result["end_ms"],
                      "frame_count": len(result["frames"]), "range_count": len(args.range_ms)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
