#!/usr/bin/env python3
"""Re-read one published PR and compare it with the approved publication values.

Covers the mechanical part of SKILL.md "발행" after create/update: open state,
head SHA, base branch, stack membership, draft/ready, and the exact approved title and body.
A PR based on another open PR must be in a GitHub stack unless --allow-unstacked is given.
Reference link definitions that an integration appends to the body are reported, not failed.
Template compliance and evidence status stay a review step.
Exit 0 all match, 1 mismatch, 2 gh error or usage error (Blocked).
"""
import argparse
import json
import re
import subprocess
import sys

FIELDS = "url,state,headRefOid,baseRefName,isDraft,title,body"
REFERENCE = re.compile(r""" {0,3}\[[^\]^][^\]]*\]:[ \t]*<?https?://[^\s>]+>?([ \t]+("[^"]*"|'[^']*'|\([^)]*\)))?[ \t]*""")


def gh(*args):
    done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or f"gh exit {done.returncode}")
    return json.loads(done.stdout)


def normalize(text):
    # GitHub stores CRLF from web edits and may drop the final newline.
    return text.replace("\r\n", "\n").rstrip()


def first_difference(expected, actual):
    want, got = normalize(expected).split("\n"), normalize(actual).split("\n")
    for number, (a, b) in enumerate(zip(want, got), 1):
        if a != b:
            return {"line": number, "expected": a, "actual": b}
    return {"line": min(len(want), len(got)) + 1, "expected_lines": len(want), "actual_lines": len(got)}


def appended_references(expected, actual):
    """Return link definitions added after the approved body, or [] when anything else changed."""
    want, got = normalize(expected), normalize(actual)
    if not got.startswith(want + "\n"):
        return []
    added = [line for line in got[len(want):].split("\n") if line.strip()]
    return added if all(REFERENCE.fullmatch(line) for line in added) else []


def open_parents(repo, number, base):
    """Return (stack, open same-repository PRs this PR is based on but not stacked with)."""
    pull = gh("api", f"repos/{repo}/pulls/{number}")
    stack = pull.get("stack")
    # The bottom PR of a stack can still sit on an open PR that was left out of that stack.
    if base == pull["base"]["repo"]["default_branch"] or stack and base != stack["base"]["ref"]:
        return stack, []
    rows = gh("pr", "list", "--repo", repo, "--head", base, "--state", "open", "--json", "number,isCrossRepository")
    return stack, [row["number"] for row in rows if not row["isCrossRepository"]]


def compare(pr, head, base, state, title, body):
    problems = []
    if pr["state"] != "OPEN":
        problems.append({"field": "state", "expected": "OPEN", "actual": pr["state"]})
    checks = [("headRefOid", head, pr["headRefOid"]), ("baseRefName", base, pr["baseRefName"]),
              ("draft", state, "draft" if pr["isDraft"] else "ready"), ("title", title, pr["title"])]
    for field, want, got in checks:
        if want != got:
            problems.append({"field": field, "expected": want, "actual": got})
    if normalize(body) != normalize(pr["body"]) and not appended_references(body, pr["body"]):
        problems.append(dict(field="body", **first_difference(body, pr["body"])))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="<owner>/<repo>")
    ap.add_argument("--number", required=True, type=int)
    ap.add_argument("--head", required=True, help="pushed full head SHA")
    ap.add_argument("--base", required=True, help="approved base branch name")
    ap.add_argument("--state", required=True, choices=("draft", "ready"), help="approved PR state")
    ap.add_argument("--title", required=True, help="approved exact title")
    ap.add_argument("--body-file", required=True, help="approved exact body (UTF-8 file)")
    ap.add_argument("--allow-unstacked", action="store_true",
                    help="publishing without a stack was approved, or the base is a long-lived branch")
    args = ap.parse_args()
    try:
        with open(args.body_file, encoding="utf-8", newline="") as file:
            body = file.read()
        pr = gh("pr", "view", str(args.number), "--repo", args.repo, "--json", FIELDS)
        stack, parents = open_parents(args.repo, args.number, pr["baseRefName"])
    except (OSError, RuntimeError, ValueError) as error:
        print(json.dumps({"status": "Blocked", "error": str(error)}, ensure_ascii=False))
        return 2
    problems = compare(pr, args.head, args.base, args.state, args.title, body)
    if parents and not args.allow_unstacked:
        problems.append({"field": "stack", "expected": f"stacked on open PR {parents}",
                         "actual": stack and stack["number"]})
    result = {"status": "Mismatch" if problems else "Match", "url": pr["url"],
              "stack": stack and stack["number"], "problems": problems}
    if appended := appended_references(body, pr["body"]):
        result["appended_references"] = appended
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
