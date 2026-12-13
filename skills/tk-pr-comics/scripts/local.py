"""Read the proposed Git changes without fetching, staging or creating a PR."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def inspect(repo, base=None):
    def git(*args, optional=False):
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
        if proc.returncode:
            if optional:
                return ""
            raise ValueError(proc.stderr.strip() or "Git 비교 기준을 확인하세요.")
        return proc.stdout.rstrip("\n")

    repo = Path(git("rev-parse", "--show-toplevel"))
    branch = git("symbolic-ref", "--short", "-q", "HEAD", optional=True)
    head = git("rev-parse", "--verify", "HEAD", optional=True)
    target = base or git(
        "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD", optional=True
    )
    if not target and head:
        for ref in ("origin/main", "origin/master", "main", "master"):
            if git(
                "rev-parse", "--verify", "--quiet", ref + "^{commit}", optional=True
            ):
                target = ref
                break
    if head and not target:
        raise ValueError(
            "기준 브랜치를 추론할 수 없습니다. --base로 기준을 지정하세요."
        )
    common = ""
    if target and head:
        commit = git("rev-parse", "--verify", "--end-of-options", target + "^{commit}")
        common = git("merge-base", commit, head)
    elif base:
        raise ValueError("첫 커밋 전에는 --base를 생략하세요.")
    if git("ls-files", "-u"):
        raise ValueError(
            "해결되지 않은 병합 충돌이 있어 최종 변경을 판정할 수 없습니다."
        )

    def diff(*args):
        return git("diff", "--no-ext-diff", "--no-textconv", "--no-color", *args, "--")

    untracked = git("ls-files", "--others", "--exclude-standard", "-z").strip("\0")
    result = dict(
        kind="local",
        branch=branch or "HEAD",
        head=head,
        base=target,
        merge_base=common,
        committed=diff(common, head) if common else "",
        staged=diff("--cached"),
        unstaged=diff(),
        proposed=diff(common) if common else "",
        untracked=untracked.split("\0") if untracked else [],
    )
    if not any(result[k] for k in ("committed", "staged", "unstaged", "untracked")):
        raise ValueError(
            "비교할 변경이 없습니다. 기준 브랜치와 작업 폴더를 확인하세요."
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base")
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.repo, args.base), ensure_ascii=False))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
