#!/usr/bin/env python3
"""Read one open PR's base/head evidence and classify base readiness.

Covers only the mechanical "fresh evidence" and "base assessment" steps of
references/rebase-readiness.md. Purpose (Update/Rework/Close) stays a judgment.
With --workspace/--old-head it also checks the rebase workspace guards of
SKILL.md "최신 신원과 워크스페이스" (linked worktree, outside the main checkout,
clean, no active Git operation, HEAD == remote PR head == old_head, objects fetched).
Exit 0: assessed. Exit 2: Blocked (gh/API failure, PR not open, workspace guard
failed) or usage error.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from urllib.parse import quote


def api(path):
    result = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{path}: {result.stderr.strip() or result.returncode}")
    return json.loads(result.stdout)


def side(ref):
    return {"repo": (ref.get("repo") or {}).get("full_name"), "ref": ref["ref"], "sha": ref["sha"]}


def verified(compare, base_sha, head_sha):
    """Use a compare only when GitHub returned both exact commits."""
    if (compare.get("base_commit") or {}).get("sha") != base_sha:
        return False
    if compare.get("ahead_by") == 0:
        return (compare.get("merge_base_commit") or {}).get("sha") == head_sha
    commits = compare.get("commits") or []
    return bool(commits) and commits[-1].get("sha") == head_sha


def classify(state, compare, cross_repo, base_fresh):
    if state == "dirty":
        return "conflict"
    behind = compare["behind_by"] if compare else None
    if state == "behind" or (behind or 0) > 0:
        return "behind"
    if (state == "clean" and (base_fresh or behind == 0)) or (behind == 0 and not cross_repo):
        return "no_rebase_evidence"
    return "unverifiable"


def assess(repo, number, wait=3.0):
    pr = api(f"repos/{repo}/pulls/{number}")
    if pr.get("mergeable") is None or pr.get("mergeable_state") == "unknown":
        time.sleep(wait)
        pr = api(f"repos/{repo}/pulls/{number}")
    if pr.get("state") != "open":
        return {"status": "Blocked", "pr": f"{repo}#{number}", "error": f"PR is {pr.get('state')}"}
    base, head = side(pr["base"]), side(pr["head"])
    cross_repo = base["repo"] != head["repo"]
    base_now = api(f"repos/{base['repo']}/git/ref/heads/{quote(base['ref'], safe='/')}")["object"]["sha"]
    report = {
        "status": "Assessed", "pr": f"{repo}#{number}", "base": dict(base, current_sha=base_now),
        "head": head, "cross_repo": cross_repo, "mergeable": pr.get("mergeable"),
        "mergeable_state": pr.get("mergeable_state"), "compare": None,
    }
    try:
        raw = api(f"repos/{base['repo']}/compare/{base_now}...{head['sha']}")
        if verified(raw, base_now, head["sha"]):
            report["compare"] = {k: raw.get(k) for k in ("status", "ahead_by", "behind_by")}
        else:
            report["compare_error"] = "GitHub did not return both exact commits"
    except RuntimeError as error:
        report["compare_error"] = str(error)
    report["verdict"] = classify(report["mergeable_state"], report["compare"], cross_repo, base["sha"] == base_now)
    return report


ACTIVE_OPS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "REBASE_HEAD", "rebase-merge", "rebase-apply")


def git(path, *args):
    result = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, check=False)
    return result.returncode, result.stdout.strip()


def inside(path, root):
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def workspace(path, old_head, head_sha, base_sha, fetched=False):
    """Read-only guards for a dedicated rebase workspace. Returns (facts, problems)."""
    code, out = git(path, "rev-parse", "--path-format=absolute", "--show-toplevel", "--git-dir", "--git-common-dir")
    if code:
        return {"path": path}, ["not a Git worktree"]
    top, git_dir, common = (os.path.realpath(p) for p in out.splitlines())
    _, superproject = git(path, "rev-parse", "--show-superproject-working-tree")
    _, head = git(path, "rev-parse", "HEAD")
    _, branch = git(path, "symbolic-ref", "-q", "--short", "HEAD")
    _, status = git(path, "--no-optional-locks", "status", "--porcelain", "--untracked-files=all")
    _, listing = git(path, "worktree", "list", "--porcelain")
    first = listing.split("\n\n", 1)[0].splitlines()
    # ponytail: trusts Git's own main-worktree record; --separate-git-dir without core.worktree reports the git dir.
    main_top = None if "bare" in first else os.path.realpath(first[0].split(" ", 1)[1])
    active = [op for op in ACTIVE_OPS if os.path.exists(os.path.join(git_dir, op))]
    facts = {"path": top, "branch": branch or None, "head": head, "git_dir": git_dir,
             "git_common_dir": common, "main_checkout": main_top}
    problems = []
    if superproject:
        problems.append("submodule, not a linked worktree")
    elif git_dir == common:
        problems.append("main checkout, not a linked worktree")
    if inside(top, common) or (main_top and git_dir != common and inside(top, main_top)):
        problems.append("worktree path is inside the main checkout or shared Git directory")
    if active:
        problems.append("active Git operation: " + ", ".join(active))
    if status:
        problems.append(f"not clean: {len(status.splitlines())} changed or untracked paths")
    if head != old_head:
        problems.append(f"local HEAD {head} != old_head")
    if head_sha != old_head:
        problems.append(f"remote PR head {head_sha} != old_head")
    for name, sha in (("old_head", old_head),) + ((("base.current_sha", base_sha),) if fetched else ()):
        if git(path, "cat-file", "-e", f"{sha}^{{commit}}")[0]:
            problems.append(f"{name} {sha} not fetched into the workspace")
    return facts, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, help="<owner>/<repo> of the PR")
    ap.add_argument("--number", required=True, type=int)
    ap.add_argument("--workspace", help="dedicated rebase worktree to check (needs --old-head)")
    ap.add_argument("--old-head", help="PR head SHA fixed at the start (full SHA)")
    ap.add_argument("--fetched", action="store_true", help="pre-rebase call: also require the current base SHA locally")
    args = ap.parse_args()
    if bool(args.workspace) != bool(args.old_head):
        ap.error("--workspace and --old-head go together")
    try:
        report = assess(args.repo, args.number)
        if args.workspace and report["status"] == "Assessed":
            facts, problems = workspace(args.workspace, args.old_head, report["head"]["sha"], report["base"]["current_sha"], args.fetched)
            report["workspace"] = dict(facts, problems=problems)
            if problems:
                report["status"] = "Blocked"
    except (OSError, RuntimeError, KeyError, ValueError) as error:
        report = {"status": "Blocked", "error": str(error)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "Assessed" else 2


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        assert classify("dirty", None, False, True) == "conflict"
        assert classify("blocked", {"behind_by": 2}, True, True) == "behind"
        assert classify("unstable", {"behind_by": 0}, False, False) == "no_rebase_evidence"
        assert classify("unstable", {"behind_by": 0}, True, True) == "unverifiable"
        assert classify("unknown", None, False, True) == "unverifiable"
        assert classify("clean", None, True, True) == "no_rebase_evidence"
        assert classify("clean", None, False, False) == "unverifiable"
        assert classify("clean", {"behind_by": 0}, True, False) == "no_rebase_evidence"
        print("self-check ok")
        sys.exit(0)
    sys.exit(main())
