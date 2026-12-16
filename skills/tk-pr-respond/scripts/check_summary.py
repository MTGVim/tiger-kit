"""Check literal markers and mentions in one freshly retrieved PR summary."""

import argparse
from collections import Counter
import re
import sys


def verify(body, head, mentions, rereview):
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        yield "invalid head"
        return
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name) for name in mentions + rereview):
        yield "invalid login"
        return
    if not set(rereview) <= set(mentions):
        yield "rereview login missing from approved mentions"
        return

    summary = f"<!-- tigerkit:pr-summary:{head} -->"
    total = len(re.findall(r"<!--\s*tigerkit:pr-summary:", body))
    matches = body.count(summary)
    if total > 1:
        yield f"duplicate summary markers: {total}, matching current head: {matches}"
    elif not total:
        yield "missing summary marker"
    elif not matches:
        if re.search(r"<!-- tigerkit:pr-summary:[0-9a-f]{40} -->", body):
            yield "wrong summary head"
        else:
            yield "malformed summary marker"
    expected = {f"<!-- tigerkit:pr-rereview:{head}:{name} -->": name for name in rereview}
    counts = Counter(re.findall(r"<!-- tigerkit:pr-rereview:[0-9a-f]{40}:[A-Za-z0-9_-]+ -->", body))
    for marker, name in expected.items():
        if counts[marker] != 1:
            yield f"rereview {name}: {counts[marker]} markers"
    if counts.keys() - expected.keys() or sum(counts.values()) != len(re.findall(r"<!--\s*tigerkit:pr-rereview:", body)):
        yield "unexpected or malformed rereview marker"
    for name in sorted(set(mentions)):
        if not re.search(rf"(?<![A-Za-z0-9_@-])@{re.escape(name)}(?![A-Za-z0-9_@-]|/[A-Za-z0-9_-]|\[bot\])", body):
            yield f"missing @{name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--head", required=True)
    parser.add_argument("--mentions", nargs="*", required=True)
    parser.add_argument("--rereview", nargs="*", required=True)
    args = parser.parse_args()
    try:
        body = sys.stdin.buffer.read().decode("utf-8")
    except (OSError, UnicodeError):
        parser.exit(1, "Unverifiable: unreadable body\n")
    errors = list(verify(body, args.head, args.mentions, args.rereview))
    if errors:
        parser.exit(1, "Unverifiable: " + "; ".join(errors) + "\n")
    print("Literal markers and mentions match.")


if __name__ == "__main__":
    main()
