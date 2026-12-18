#!/usr/bin/env python3
"""Snapshot an active Git conflict and verify the operation freshness gate.

snapshot: print operation kind/step, HEAD, unmerged and staged paths, markers.
verify --snapshot FILE [--allow PATH ...]: re-read and report drift.
Exit 0: Fresh. Exit 1: Stale (drift, vanished operation) or Fail (markers in
worktree/index, unmerged paths left). Exit 2: Blocked (no operation at snapshot,
several operations, Git failure); the Blocked JSON goes to stderr.
Markers are matched at the default 7-character conflict-marker-size.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

MARKERS = {
    "merge": "MERGE_HEAD", "cherry-pick": "CHERRY_PICK_HEAD", "revert": "REVERT_HEAD",
    "rebase-merge": "rebase-merge", "rebase-apply": "rebase-apply",
}
CONFLICT_LINE = re.compile(rb"^(<<<<<<<|>>>>>>>)( |$)", re.M)


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, check=True).stdout.decode()


def read(path):
    return path.read_text().strip() if path.is_file() else None


class Vanished(LookupError):
    pass


def operation(repo):
    found = {}
    for kind, name in MARKERS.items():
        path = Path(repo, git(repo, "rev-parse", "--git-path", name).strip())
        if path.exists():
            found[kind] = path
    if not found:
        raise Vanished("no active operation")
    if len(found) != 1:
        raise LookupError(f"active operations: {sorted(found)}")
    (kind, path), = found.items()
    if kind == "rebase-apply" and (path / "applying").exists():
        return "am", {"current": read(path / "next"), "total": read(path / "last"), "target": None}
    if kind.startswith("rebase"):
        step = {"current": read(path / ("msgnum" if kind == "rebase-merge" else "next")),
                "total": read(path / ("end" if kind == "rebase-merge" else "last")),
                "target": read(path / "stopped-sha")}
        return "rebase", step
    return kind, {"target": read(path)}


def count_markers(data):
    return len(CONFLICT_LINE.findall(data))


def snapshot(repo, conflict_paths=()):
    kind, step = operation(repo)
    unmerged = {}
    for line in git(repo, "ls-files", "-u", "-z").split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            unmerged.setdefault(path, {})[meta.split()[2]] = meta.split()[1]
    staged = {}
    tokens = git(repo, "diff", "--cached", "--raw", "--abbrev=40", "--no-renames", "--diff-filter=u", "-z").split("\0")
    for meta, path in zip(tokens[0::2], tokens[1::2]):
        staged[path] = meta.split()[3]
    markers = {}
    for path in sorted(set(unmerged) | set(conflict_paths)):
        file = Path(repo, path)
        count = count_markers(file.read_bytes()) if file.is_file() else 0
        if path not in unmerged and staged.get(path, "0").strip("0"):
            count += count_markers(subprocess.run(["git", "-C", repo, "cat-file", "blob", staged[path]],
                                                  capture_output=True, check=True).stdout)
        markers[path] = count
    return {"operation": kind, "step": step, "head": git(repo, "rev-parse", "HEAD").strip(),
            "unmerged": unmerged, "staged": staged, "markers": markers}


def drift(before, now, allow=()):
    problems = []
    for key in ("operation", "step", "head"):
        if before[key] != now[key]:
            problems.append(f"{key} changed: {before[key]} -> {now[key]}")
    for path, stages in now["unmerged"].items():
        if before["unmerged"].get(path) != stages:
            problems.append(f"unreviewed unmerged: {path}")
    reviewed = set(before["unmerged"]) | set(allow)
    problems += [f"unreviewed staged: {p}" for p, blob in now["staged"].items()
                 if p not in reviewed and before["staged"].get(p) != blob]
    return problems


def blocked(error):
    detail = getattr(error, "stderr", b"") or b""
    print(json.dumps({"status": "Blocked", "error": f"{error} {detail.decode().strip()}".strip()}), file=sys.stderr)
    return 2


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("snapshot", "verify"))
    ap.add_argument("--repo", default=".")
    ap.add_argument("--snapshot", help="file written by an earlier snapshot")
    ap.add_argument("--allow", action="append", default=[], help="path added with recorded intent")
    args = ap.parse_args()
    if args.command == "verify" and not args.snapshot:
        ap.error("verify needs --snapshot")
    try:
        repo = git(args.repo, "rev-parse", "--show-toplevel").strip()
        before = json.loads(Path(args.snapshot).read_text()) if args.snapshot else None
        if before is not None and not (isinstance(before, dict) and isinstance(before.get("unmerged"), dict)):
            raise ValueError(f"not a snapshot: {args.snapshot}")
        now = snapshot(repo, before["unmerged"] if before else ())
    except Vanished as error:
        if before is None:
            return blocked(error)
        print(json.dumps({"status": "Stale", "drift": ["operation vanished"]}, indent=2))
        return 1
    except (LookupError, OSError, ValueError, subprocess.CalledProcessError) as error:
        return blocked(error)
    if args.command == "snapshot":
        print(json.dumps(now, ensure_ascii=False, indent=2))
        return 0
    problems = drift(before, now, args.allow)
    left = {p: n for p, n in now["markers"].items() if n}
    failed = left or now["unmerged"]
    report = {"status": "Stale" if problems else ("Fail" if failed else "Fresh"),
              "drift": problems, "markers_left": left, "unmerged_left": sorted(now["unmerged"]), "now": now}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if problems or failed else 0


if __name__ == "__main__":
    sys.exit(main())
