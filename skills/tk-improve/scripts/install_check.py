#!/usr/bin/env python3
"""Compare installed TigerKit skills with one Git revision, read-only.

Mechanical part of references/scheduled-topics.md 「반영과 회차 기록」 step 6: every
file under skills/ at --rev must exist byte-identical in each host skills directory,
with no extra files, and the Skills CLI lock must record --rev and the same tree hash.
Executable bits must match too; .DS_Store and __pycache__ are ignored.
Exit 0: all match. Exit 1: mismatch (see "problems"). Exit 2: usage or read error.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

IGNORED = {".DS_Store", "__pycache__"}
SOURCES = {"MTGVim/tiger-kit", "https://github.com/MTGVim/tiger-kit"}
HOME = Path.home()
# Same host set and lock location as tk-update.sh / update-global-skills.mjs.
DEFAULT_HOSTS = [HOME / ".agents/skills", HOME / ".claude/skills", HOME / ".hermes/skills"]
STATE = os.environ.get("XDG_STATE_HOME")
DEFAULT_LOCK = Path(STATE, "skills/.skill-lock.json") if STATE else HOME / ".agents/.skill-lock.json"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout


def blob_id(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path, help="TigerKit Git worktree")
    parser.add_argument("--rev", required=True, help="revision that was pushed, e.g. origin/main")
    parser.add_argument("--host", action="append", type=Path, help="skills directory (repeatable)")
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    args = parser.parse_args()
    try:
        commit = git(args.repo, "rev-parse", "--verify", args.rev + "^{commit}").decode().strip()
        want, trees = {}, {}
        for entry in git(args.repo, "ls-tree", "-r", "-t", "-z", commit, "skills").split(b"\0"):
            if not entry:
                continue
            meta, path = entry.split(b"\t", 1)
            mode, kind, sha = (field.decode() for field in meta.split())
            parts = path.decode().split("/")
            if kind == "tree" and len(parts) == 2:
                trees[parts[1]] = sha
            elif kind == "blob" and len(parts) > 2:
                want["/".join(parts[1:])] = (sha, mode == "100755")
        data = json.loads(args.lock.read_text(encoding="utf-8"))
        lock = data.get("skills", {}) if isinstance(data, dict) else None
        if not isinstance(lock, dict) or not all(isinstance(v, dict) for v in lock.values()):
            raise ValueError(f"unexpected lock format: {args.lock}")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", b"") or b""
        print(f"install_check: {detail.decode(errors='replace').strip() or error}", file=sys.stderr)
        return 2

    problems = []
    for name in sorted(set(trees) | {k for k, v in lock.items() if v.get("source") in SOURCES}):
        entry = lock.get(name)
        if name not in trees:
            problems.append({"lock": name, "issue": "installed from TigerKit but absent at rev"})
        elif not entry or entry.get("source") not in SOURCES:
            problems.append({"lock": name, "issue": "no TigerKit lock entry"})
        elif entry.get("commit") != commit or entry.get("skillFolderHash") != trees[name]:
            problems.append({"lock": name, "issue": "lock commit or tree hash differs",
                             "commit": entry.get("commit"), "tree": entry.get("skillFolderHash")})
    hosts = args.host or [host for host in DEFAULT_HOSTS if host.is_dir()]
    for host in hosts:
        found = {}
        for name in trees:
            root = host / name
            if not root.is_dir():
                problems.append({"host": str(host), "path": name, "issue": "skill missing"})
                continue
            for directory, folders, files in os.walk(root.resolve()):
                folders[:] = [folder for folder in folders if folder not in IGNORED]
                for file in set(files) - IGNORED:
                    full = Path(directory, file)
                    found[f"{name}/{full.relative_to(root.resolve())}"] = full
        for relative, (sha, executable) in want.items():
            if not (host / relative.split("/")[0]).is_dir():
                continue
            if relative not in found:
                problems.append({"host": str(host), "path": relative, "issue": "missing"})
            elif blob_id(found[relative]) != sha:
                problems.append({"host": str(host), "path": relative, "issue": "content differs"})
            elif executable != os.access(found[relative], os.X_OK):
                problems.append({"host": str(host), "path": relative, "issue": "executable bit differs"})
        problems += [{"host": str(host), "path": p, "issue": "extra file"} for p in sorted(set(found) - set(want))]

    if not hosts:
        problems.append({"issue": "no host skills directory"})
    print(json.dumps({"rev": commit, "hosts": [str(h) for h in hosts], "skills": len(trees),
                      "files": len(want), "problems": problems}, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
