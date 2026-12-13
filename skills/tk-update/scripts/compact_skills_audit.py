"""Collapse the Skills CLI installation audit table on stderr."""

import re
import sys


SGR = re.compile(r"\x1b\[[\d;]*m")
AUDIT_FRAMES = (
    (re.compile(r"◇  Security Risk Assessments ─+╮"), "│", re.compile(r"[├╰]─+╯")),
    (re.compile(r"o  Security Risk Assessments -+\+"), "|", re.compile(r"\+-+\+")),
)


def compact_skills_audit() -> None:
    sys.stdin.reconfigure(encoding="utf-8", errors="surrogateescape")
    sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")
    guide = ""
    box = []
    contents = []
    bar = ""
    footer = None
    for raw in sys.stdin:
        line = SGR.sub("", raw).strip()
        if box:
            if len(line) >= 2 and line.startswith(bar) and line.endswith(bar):
                box.append(raw)
                content = line[1:-1].strip()
                if content:
                    contents.append(content)
                continue
            if (footer.fullmatch(line) and len(contents) >= 3 and contents[0].split() == ["Gen", "Socket", "Snyk"]
                    and contents[-1].startswith("Details: https://skills.sh/")):
                if "Review before installing:" in contents:
                    details = contents[-1].removeprefix("Details: ")
                    print(f"  ! 스킬 보안 경고  {details}", flush=True)
                box = []
                continue
            sys.stdout.writelines(box)
            box = []
        frame = next(((bar, footer) for title, bar, footer in AUDIT_FRAMES if title.fullmatch(line)), None)
        if frame:
            bar, footer = frame
            if guide and SGR.sub("", guide).strip() != bar:
                sys.stdout.write(guide)
                guide = ""
            box = [guide, raw]
            guide = ""
            contents = []
            continue
        if guide:
            sys.stdout.write(guide)
            guide = ""
        if line in ("│", "|"):
            guide = raw
        else:
            sys.stdout.write(raw)
            sys.stdout.flush()
    sys.stdout.write(guide)
    sys.stdout.writelines(box)


if __name__ == "__main__":
    compact_skills_audit()
