"""Collapse the Skills CLI installation audit table on stderr."""

import re
import sys


SGR = re.compile(r"\x1b\[[\d;]*m")
AUDIT_FRAMES = (
    (re.compile(r"◇  Security Risk Assessments ─+╮"), "│", re.compile(r"[├╰]─+╯")),
    (re.compile(r"o  Security Risk Assessments -+\+"), "|", re.compile(r"\+-+\+")),
    # Skills CLI 1.12 and later print the table as an indented log step without a closing border.
    (re.compile(r"◇  Security Risk Assessments"), "│", None),
    (re.compile(r"o  Security Risk Assessments"), "|", None),
)


def summarize(contents):
    """Return the warning line, an empty string for a clean table, or None for an unknown one."""
    if len(contents) < 3 or contents[0].split() != ["Gen", "Socket", "Snyk"]:
        return None
    details = contents[-1].removeprefix("Details: ")
    if not details.startswith("https://skills.sh/"):
        return None
    if "Review before installing:" not in contents:
        return ""
    if details == contents[-1]:  # The last flagged skill's page, not the source page.
        details = details.rsplit("/", 1)[0]
    return f"  ! 스킬 보안 경고  {details}\n"


def compact_skills_audit() -> None:
    sys.stdin.reconfigure(encoding="utf-8", errors="surrogateescape")
    sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")
    guide = ""
    box = []
    contents = []
    bar = ""
    footer = None
    try:
        for raw in sys.stdin:
            line = SGR.sub("", raw).strip()
            if box:
                if footer:
                    inside = len(line) >= 2 and line.startswith(bar) and line.endswith(bar)
                else:
                    inside = line == bar or line.startswith(bar + "    ")
                if inside:
                    box.append(raw)
                    content = line.strip(bar).strip()
                    if content:
                        contents.append(content)
                    continue
                summary = summarize(contents) if footer is None or footer.fullmatch(line) else None
                if summary is None:
                    sys.stdout.writelines(box)
                else:
                    sys.stdout.write(summary)
                    sys.stdout.flush()
                    if footer:
                        box = []
                        continue
                    if SGR.sub("", box[-1]).strip() == bar:
                        guide = box[-1]  # This spacer belongs to the next message.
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
    finally:  # The borderless table stays buffered until the next message, even through Ctrl-C.
        summary = summarize(contents) if box and footer is None else None
        sys.stdout.write(guide if summary is None else summary)
        if summary is None:
            sys.stdout.writelines(box)


if __name__ == "__main__":
    compact_skills_audit()
