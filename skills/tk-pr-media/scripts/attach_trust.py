#!/usr/bin/env python3
"""Classify the installed `gh attach` extension without executing it.

Covers the mechanical part of references/gh-attach.md "실행 없는 신뢰 사전 점검":
read `gh extension list`, peel the reviewed release tag through the GitHub refs/tags
API to its commit, and compare with the reviewed commit. Never runs the extension.
Exit 0: classified (any class, including absent/unknown). Exit 2: usage error.
"""
import json
import subprocess
import sys

REVIEWED = {
    "enthus-appdev/gh-attach": ("v0.7.0", "663d13d6e42b98eadf6f1d9a517813b8a0f4eaf1", "reviewed-upstream"),
    "MTGVim/gh-attach": ("v0.7.0-mtgvim.1", "77e51e2a0b8e099b6e9fc7310ad0c2d5a319c60b", "reviewed-fork"),
}
UPSTREAM = "enthus-appdev/gh-attach"


def gh(*args):
    try:
        result = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    except OSError as error:
        raise RuntimeError(f"gh unavailable: {error}") from error
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"gh exited {result.returncode}")
    return result.stdout


def peel(repo, tag):
    """Resolve a tag to its commit SHA, peeling annotated tag objects."""
    obj = json.loads(gh("api", f"repos/{repo}/git/ref/tags/{tag}"))["object"]
    for _ in range(5):
        if obj["type"] == "commit":
            return obj["sha"]
        if obj["type"] != "tag":
            break
        obj = json.loads(gh("api", f"repos/{repo}/git/tags/{obj['sha']}"))["object"]
    raise RuntimeError(f"{repo}@{tag} does not resolve to a commit")


def parse_rows(text):
    """Return gh attach rows as (repo, version), or None when the list is unparsable."""
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        cells = line.split("\t")
        if cells[0] == "NAME":
            continue
        if len(cells) < 2:
            return None
        if cells[0].strip() == "gh attach":
            # A padded name or any column count other than 3 is ambiguous: kept as an empty row -> unknown.
            exact = cells[0] == "gh attach" and len(cells) == 3
            rows.append(cells[1:] if exact else ["", ""])
    return rows


def classify(list_text, resolve):
    """Return the trust class and evidence. `resolve(repo, tag)` returns a commit SHA."""
    if list_text is None:
        return {"class": "unknown", "reason": "gh extension list failed"}
    rows = parse_rows(list_text)
    if rows is None:
        return {"class": "unknown", "reason": "gh extension list output is not tab-separated"}
    if not rows:
        return {"class": "absent"}
    if len(rows) > 1:
        return {"class": "unknown", "reason": "duplicate gh attach rows"}
    repo, version = rows[0]
    found = {"repo": repo, "version": version}
    if not repo or not version or repo not in REVIEWED:
        return {"class": "unknown", "reason": "incomplete row or unreviewed distribution", **found}
    tag, commit, reviewed = REVIEWED[repo]
    if version != tag:
        if repo == UPSTREAM:
            return {"class": "unreviewed-upstream", "reason": "version differs from reviewed tag", **found}
        return {"class": "unknown", "reason": "fork version differs from reviewed tag", **found}
    try:
        resolved = resolve(repo, tag)
    except (RuntimeError, KeyError, TypeError, ValueError) as error:
        return {"class": "unknown", "reason": f"tag resolution failed: {error}", **found}
    found["commit"] = resolved
    if resolved == commit:
        return {"class": reviewed, **found}
    if repo == UPSTREAM:
        return {"class": "unreviewed-upstream", "reason": "reviewed tag now points to another commit", **found}
    return {"class": "unknown", "reason": "fork tag points to another commit", **found}


def upstream_install_offer(resolve):
    """Whether the pinned upstream install may be offered: the tag still peels to the reviewed commit."""
    tag, commit, _ = REVIEWED[UPSTREAM]
    try:
        resolved = resolve(UPSTREAM, tag)
    except (RuntimeError, KeyError, TypeError, ValueError) as error:
        return {"offer": False, "reason": f"tag resolution failed: {error}"}
    return {"offer": resolved == commit, "commit": resolved}


def main(argv):
    if argv:
        print("usage: attach_trust.py", file=sys.stderr)
        return 2
    try:
        list_text = gh("extension", "list")
    except RuntimeError:
        list_text = None
    report = classify(list_text, peel)
    if not report["class"].startswith("reviewed-"):
        report["upstream_install"] = upstream_install_offer(peel)
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
