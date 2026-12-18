#!/usr/bin/env python3
"""Record and verify the source snapshot of a post-implementation stack split.

snapshot: print SOURCE_BRANCH/ORIGINAL_HEAD/ORIGINAL_TREE/BASE_REF/BASE_TIP/
BASE_ANCHOR as JSON. verify: re-check the snapshot and, with --layers, the
linear layer chain from BASE_ANCHOR; --final also requires the top layer tree
to equal ORIGINAL_TREE. Exit 0 pass, 1 fail, 2 usage or git error (Blocked).
Run fetch first, inside the source worktree.
"""
import argparse
import json
import subprocess
import sys


def git(*args, check=True):
    done = subprocess.run(["git", "-c", "core.quotePath=false", *args],
                          capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {done.stderr.strip()}")
    return done.stdout.strip(), done.returncode


def branch(name):
    # Exact local branch only: no revision syntax such as ~1 or @{0}.
    return git("show-ref", "--verify", "--hash", f"refs/heads/{name}")[0]


def full_ref(ref):
    if ref.startswith("-"):
        raise RuntimeError(f"base ref {ref!r} is not a ref name")
    done = subprocess.run(["git", "rev-parse", "--verify", "--symbolic-full-name", ref],
                          capture_output=True, text=True)
    name = done.stdout.strip()
    if done.returncode or "ambiguous" in done.stderr or not name.startswith("refs/"):
        raise RuntimeError(f"base ref {ref!r} is missing or ambiguous")
    return name


def snapshot(source, base_ref):
    head = branch(source)
    base_ref = full_ref(base_ref)
    base_tip = git("show-ref", "--verify", "--hash", base_ref)[0]
    return {
        "source_branch": source,
        "original_head": head,
        "original_tree": git("rev-parse", f"{head}^{{tree}}")[0],
        "base_ref": base_ref,
        "base_tip": base_tip,
        "base_anchor": git("merge-base", head, base_tip)[0],
    }


def verify(snap, layers, final):
    failures = []
    now = snapshot(snap["source_branch"], snap["base_ref"])
    for key in ("original_head", "original_tree", "base_tip", "base_anchor"):
        if now[key] != snap[key]:
            failures.append(f"{key} changed: {snap[key]} -> {now[key]}")
    result = {"layers": [], "failures": failures}
    parent = snap["base_anchor"]
    for name in layers:
        tip = branch(name)
        linear = git("merge-base", "--is-ancestor", parent, tip, check=False)[1] == 0
        commits = git("rev-list", "--first-parent", f"{parent}..{tip}")[0].split()
        merges = git("rev-list", "--merges", f"{parent}..{tip}")[0].split()
        if not linear or not commits or merges:
            failures.append(f"{name}: not a linear non-empty layer on {parent}")
        paths = git("diff", "--name-status", "--no-renames", parent, tip)[0]
        result["layers"].append({
            "branch": name, "parent": parent, "head": tip,
            "tree": git("rev-parse", f"{tip}^{{tree}}")[0],
            "commits": len(commits), "paths": paths.splitlines(),
        })
        parent = tip
    result["tree_checked"] = final
    if final:
        tip_tree = result["layers"][-1]["tree"]
        if tip_tree != snap["original_tree"]:
            failures.append(f"stack tip tree {tip_tree} != original_tree")
    result["status"] = "Fail" if failures else "Pass"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot")
    snap.add_argument("--source", required=True, help="source branch name")
    snap.add_argument("--base-ref", required=True, help="fetched base ref")
    check = sub.add_parser("verify")
    check.add_argument("--snapshot", required=True, help="snapshot JSON file")
    check.add_argument("--layers", nargs="*", default=[],
                       help="layer branches bottom to top")
    check.add_argument("--final", action="store_true",
                       help="all layers given; require top tree == original")
    args = parser.parse_args()
    if args.command == "verify" and args.final and not args.layers:
        parser.error("--final needs --layers")
    try:
        if args.command == "snapshot":
            print(json.dumps(snapshot(args.source, args.base_ref), indent=2))
            return 0
        with open(args.snapshot, encoding="utf-8") as handle:
            result = verify(json.load(handle), args.layers, args.final)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print(json.dumps({"status": "Blocked", "error": repr(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "Pass" else 1


if __name__ == "__main__":
    sys.exit(main())
