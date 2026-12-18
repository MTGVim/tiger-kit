#!/usr/bin/env python3
"""Fingerprint a worktree (review target, approved local commit input) and re-check it later.

snapshot [--repo DIR]: print JSON with HEAD, branch, status entries and one
digest over the top-level path, HEAD, branch, porcelain status, the staged binary diff and the
worktree bytes of every unstaged-changed or untracked (non-ignored) path.
Read-only: writes no files, not even an index refresh (plain `git diff` would).
The snapshot output also reports workspace-safety facts that are not digested: default_branch
(origin/HEAD target), submodule (superproject path), linked_worktree (Git dir differs from the
common dir and this is not a submodule), worktrees (count) and branch_elsewhere (other worktrees
on the same branch), so callers need not print `git worktree list`. If they cannot be read
(Git older than 2.36), facts_error replaces them and the digest result is unchanged.
verify --expect DIGEST [--repo DIR]: recompute and compare.
--index-bytes (both commands, same on each): also digest the raw index file bytes, so even a
stat-only index refresh reads as Stale. Off by default: a refresh by another tool is not a change.
Exit 0: Snapshot / Fresh. Exit 1: Stale (digest differs). Exit 2: Blocked
(not a work tree, active merge/rebase/cherry-pick/revert/am/bisect/sequencer,
held index.lock, unmerged paths, dirty submodule, unreadable changed path,
Git failure).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

OPERATIONS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply",
              "sequencer", "BISECT_LOG", "index.lock")
DIFF = ("--no-ext-diff", "--no-textconv", "--no-color", "--binary", "--full-index", "--no-renames")


class Blocked(Exception):
    pass


# Keep status from refreshing the index; ignore a caller's repository overrides.
ENV = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
ENV["GIT_OPTIONAL_LOCKS"] = "0"


def git(repo, *args):
    done = subprocess.run(["git", "-C", repo, *args], capture_output=True, env=ENV)
    if done.returncode:
        raise Blocked(f"git {args[0]} failed: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def snapshot(repo, index_bytes=False, with_facts=True):
    if git(repo, "rev-parse", "--is-inside-work-tree").strip() != b"true":
        raise Blocked("not inside a work tree")
    top = os.fsdecode(git(repo, "rev-parse", "--show-toplevel").strip())
    active = [n for n in OPERATIONS
              if Path(top, git(top, "rev-parse", "--git-path", n).decode().strip()).exists()]
    if active:
        raise Blocked(f"active Git operation: {active}")
    head = subprocess.run(["git", "-C", top, "rev-parse", "--verify", "-q", "HEAD"],
                          capture_output=True, env=ENV).stdout.decode().strip() or None
    branch = subprocess.run(["git", "-C", top, "symbolic-ref", "-q", "HEAD"],
                            capture_output=True, env=ENV).stdout.decode().strip() or None
    status = git(top, "status", "--porcelain=v2", "-z", "--untracked-files=all", "--ignore-submodules=none")
    digest = hashlib.sha256()
    for part in (top, head or "", branch or ""):
        digest.update(part.encode() + b"\0")
    digest.update(status)
    entries, hashed = [], []
    tokens = status.split(b"\0")
    i = 0
    while i < len(tokens):
        token = tokens[i].decode(errors="surrogateescape")
        i += 1
        if not token:
            continue
        kind = token[0]
        if kind == "u":
            raise Blocked(f"unmerged path: {token.split(' ', 10)[-1]}")
        if kind in "12":
            fields = token.split(" ", 8 if kind == "1" else 9)
            path = fields[-1]
            if kind == "2":
                i += 1  # original path of a rename/copy follows
            sub = fields[2]
            if sub.startswith("S") and sub != "S...":
                raise Blocked(f"dirty submodule: {path} ({sub})")
            entries.append({"xy": fields[1], "path": path})
            if fields[1][1] != ".":
                hashed.append(path)
        elif kind == "?":
            path = token[2:]
            hashed.append(path)
            entries.append({"xy": "??", "path": path})
    digest.update(hashlib.sha256(git(top, "diff", "--cached", *DIFF)).digest())
    if index_bytes:
        index = Path(top, git(top, "rev-parse", "--git-path", "index").decode().strip())
        try:
            raw = index.read_bytes()
        except FileNotFoundError:
            raw = None
        except OSError as error:
            raise Blocked(f"unreadable index: {error.strerror}")
        digest.update(b"index\0" + (hashlib.sha256(raw).digest() if raw is not None else b"missing"))
    for path in hashed:
        file = Path(top, path)
        try:
            if file.is_symlink():
                content = hashlib.sha256(b"link:" + os.fsencode(os.readlink(file)))
            elif not file.exists():
                content = hashlib.sha256(b"deleted")
            elif file.is_dir():
                raise Blocked(f"untracked directory, likely a nested repository: {path}")
            else:
                content = hashlib.sha256(oct(file.stat().st_mode).encode() + b":")
                with file.open("rb") as handle:
                    for chunk in iter(lambda: handle.read(1 << 20), b""):
                        content.update(chunk)
        except OSError as error:
            raise Blocked(f"unreadable changed path: {path} ({error.strerror})")
        digest.update(os.fsencode(path) + b"\0" + content.digest())
    return {"repo": top, "head": head, "branch": branch, **(safe_facts(top, branch) if with_facts else {}),
            "entries": entries, "index_bytes": index_bytes, "digest": digest.hexdigest()}


def safe_facts(top, branch):
    try:
        return facts(top, branch)
    except Exception as error:  # facts are advisory: never turn a digest into Blocked
        return {"facts_error": f"{type(error).__name__}: {error}"}


def facts(top, branch):
    origin = subprocess.run(["git", "-C", top, "symbolic-ref", "-q", "refs/remotes/origin/HEAD"],
                            capture_output=True, env=ENV).stdout.decode().strip()
    superproject = git(top, "rev-parse", "--show-superproject-working-tree").decode().strip() or None
    # Relative paths are relative to top; join() keeps absolute ones (no Git 2.31 --path-format).
    dirs = [os.path.join(top, d) for d in git(top, "rev-parse", "--git-dir", "--git-common-dir").decode().split("\n")[:2]]
    here = {os.path.realpath(top), os.path.realpath(dirs[0])}
    others, count = [], 0
    for record in git(top, "worktree", "list", "--porcelain", "-z").split(b"\0\0"):
        fields = dict(f.decode(errors="surrogateescape").partition(" ")[::2] for f in record.split(b"\0") if f)
        if "worktree" not in fields:
            continue
        count += 1
        # --separate-git-dir lists the main worktree by its own Git dir, so that is "here" too.
        if branch and fields.get("branch") == branch and os.path.realpath(fields["worktree"]) not in here:
            others.append(fields["worktree"])
    return {"default_branch": origin.removeprefix("refs/remotes/") or None, "submodule": superproject,
            "linked_worktree": superproject is None and os.path.realpath(dirs[0]) != os.path.realpath(dirs[1]),
            "worktrees": count, "branch_elsewhere": others}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("snapshot", "verify"))
    parser.add_argument("--repo", default=".")
    parser.add_argument("--expect", help="digest printed by snapshot (verify only)")
    parser.add_argument("--index-bytes", action="store_true", help="also digest the raw index file bytes")
    args = parser.parse_args()
    if args.command == "verify" and not args.expect:
        parser.error("verify requires --expect")
    try:
        result = snapshot(args.repo, args.index_bytes, args.command == "snapshot")
    except Exception as error:  # any failure is Blocked (2), never Stale (1)
        print(json.dumps({"status": "Blocked", "reason": f"{type(error).__name__}: {error}"}))
        return 2
    if args.command == "snapshot":
        print(json.dumps({"status": "Snapshot", **result}))
        return 0
    fresh = result["digest"] == args.expect
    print(json.dumps({"status": "Fresh" if fresh else "Stale", "expected": args.expect, **result}))
    return 0 if fresh else 1


if __name__ == "__main__":
    sys.exit(main())
