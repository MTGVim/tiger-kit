#!/usr/bin/env python3
"""Re-read one published PR and compare it with the approved publication values.

Covers the mechanical part of SKILL.md "발행" after create/update: open state,
head SHA, base branch, draft/ready, and the exact approved title and body.
Template compliance and evidence status stay a review step.
Exit 0 all match, 1 mismatch, 2 gh error or usage error (Blocked).
"""
import argparse
import json
import subprocess
import sys

FIELDS = "url,state,headRefOid,baseRefName,isDraft,title,body"


def normalize(text):
    # GitHub stores CRLF from web edits and may drop the final newline.
    return text.replace("\r\n", "\n").rstrip()


def first_difference(expected, actual):
    want, got = normalize(expected).split("\n"), normalize(actual).split("\n")
    for number, (a, b) in enumerate(zip(want, got), 1):
        if a != b:
            return {"line": number, "expected": a, "actual": b}
    return {"line": min(len(want), len(got)) + 1, "expected_lines": len(want), "actual_lines": len(got)}


def compare(pr, head, base, state, title, body):
    problems = []
    if pr["state"] != "OPEN":
        problems.append({"field": "state", "expected": "OPEN", "actual": pr["state"]})
    checks = [("headRefOid", head, pr["headRefOid"]), ("baseRefName", base, pr["baseRefName"]),
              ("draft", state, "draft" if pr["isDraft"] else "ready"), ("title", title, pr["title"])]
    for field, want, got in checks:
        if want != got:
            problems.append({"field": field, "expected": want, "actual": got})
    if normalize(body) != normalize(pr["body"]):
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
    args = ap.parse_args()
    try:
        body = open(args.body_file, encoding="utf-8", newline="").read()
        done = subprocess.run(["gh", "pr", "view", str(args.number), "--repo", args.repo, "--json", FIELDS],
                              capture_output=True, text=True, check=False)
        if done.returncode:
            raise RuntimeError(done.stderr.strip() or f"gh exit {done.returncode}")
        pr = json.loads(done.stdout)
    except (OSError, RuntimeError, ValueError) as error:
        print(json.dumps({"status": "Blocked", "error": str(error)}, ensure_ascii=False))
        return 2
    problems = compare(pr, args.head, args.base, args.state, args.title, body)
    print(json.dumps({"status": "Mismatch" if problems else "Match", "url": pr["url"],
                      "problems": problems}, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
