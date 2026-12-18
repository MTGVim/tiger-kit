#!/usr/bin/env python3
"""Render a PR body/comment candidate with GitHub GFM and check <del>/<code>.

Exit 0: pass. Exit 1: rendered, check failed. Exit 2: unreadable body, render
unavailable or usage error (Blocked). GitHub does not validate --repo.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from html.parser import HTMLParser


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open = {"del": [], "code": [], "pre": []}
        self.found = {"del": [], "code": [], "pre": []}

    def handle_starttag(self, tag, attrs):
        if tag in self.open:
            self.open[tag].append([])

    def handle_endtag(self, tag):
        if tag in self.open and self.open[tag]:
            self.found[tag].append("".join(self.open[tag].pop()))

    def handle_data(self, data):
        for stack in self.open.values():
            for parts in stack:
                parts.append(data)


def check(html, code=(), dels=()):
    parser = Elements()
    parser.feed(html)
    parser.close()
    found_del = parser.found["del"]
    # Highlighted fences render as <pre> without <code>.
    found_code = parser.found["code"] + parser.found["pre"]
    return {
        "del": found_del,
        "unexpected_del": [text for text in found_del if text not in dels],
        "missing_del": [text for text in dels if text not in found_del],
        "missing_code": [lit for lit in code if not any(lit in text for text in found_code)],
    }


def render(text, context):
    request = json.dumps({"text": text, "mode": "gfm", "context": context})
    result = subprocess.run(
        ["gh", "api", "--method", "POST", "markdown", "--input", "-"],
        input=request, capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"gh exited {result.returncode}")
    return result.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, help="<owner>/<repo> render context")
    ap.add_argument("--body", required=True, help="exact UTF-8 candidate file")
    ap.add_argument("--code", action="append", default=[], help="literal that must sit in one <code>")
    ap.add_argument("--del", dest="dels", action="append", default=[], help="intended strikethrough text")
    ap.add_argument("--html-out", help="save rendered HTML for table/checklist/link review")
    args = ap.parse_args()
    report = {"body": args.body, "context": args.repo}
    try:
        with open(args.body, "rb") as handle:
            raw = handle.read()
        report["sha256"] = hashlib.sha256(raw).hexdigest()
        html = render(raw.decode("utf-8"), args.repo)
        if args.html_out:
            with open(args.html_out, "x", encoding="utf-8") as out:
                out.write(html)
    except (OSError, UnicodeDecodeError, RuntimeError) as error:
        report.update(status="Blocked", error=str(error))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2
    report.update(check(html, args.code, args.dels))
    failed = report["unexpected_del"] or report["missing_del"] or report["missing_code"]
    report["status"] = "Fail" if failed else "Pass"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
