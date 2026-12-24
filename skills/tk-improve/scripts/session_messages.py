#!/usr/bin/env python3
"""List what the user said in recent Claude Code sessions, once each, across repositories. Read-only."""
import argparse
import collections
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

# shortcut: Claude Code records only; add Codex rollouts when a host that uses them needs this list.
NOISE = re.compile(r"\s*(?:<(?:task-notification|local-command-|bash-|system-reminder)|\[Request interrupted|Caveat: )")
COMMAND = re.compile(r"<command-name>/?([^<]+)</command-name>")
ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
# A pasted credential must not reach the output: private keys, JWTs, prefixed keys, webhooks, a URL's user:password,
# bearer values, long mixed tokens, and whatever follows a secret's name and "=" or ":".
# Every look-ahead is bounded, so a long pasted line cannot stall the scan.
# shortcut: a secret told in plain words ("the password is X") is not recognised; mask it by hand before copying.
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*-----|\Z)"
                    r"|eyJ[\w-]+\.[\w-]+(?:\.[\w-]*)?"
                    r"|\b(?:sk[-_]|gh[pousr]_|github_pat_|xox[a-z]-|glpat-)(?=[\w-]{0,200}\d)[\w-]{12,}|\bAKIA[0-9A-Z]{16}"
                    r"|https://hooks\.slack\.com/[^\s\"']+|(?<=://)[^\s/:@]*:[^\s/]+(?=@)"
                    r"|(?i:\bbearer\s+)(?=\S{0,200}\d)[\w.~+/=-]{12,}"
                    r"|(?<![\w/.-])(?=[\w+=-]{0,200}\d)(?=[\w+=-]{0,200}[a-z])(?=[\w+=-]{0,200}[A-Z])[\w+=-]{32,}")
NAMED = re.compile(r"((?:password|passwd|token|secret|api[_-]?key|access[_-]?key|authorization|비밀번호|토큰)"
                   r"(?!izer|ary)[A-Za-z_-]{0,40}\\?[\"']?\s*[=:]\s*)"
                   r"(?:\\\"(?:(?!\\\").)*\\\"|\"(?:[^\"\\]|\\.)*\"|'[^']*'|(?:(?:bearer|basic|token|apikey)\s+)?\S+)", re.I)
# A slash command, not a path such as /tmp/x.log.
TYPED = re.compile(r"(?:.*?\s)??/([\w:.-]+)(?![\w:./-])")


# Hosts deliver notices, scheduled prompts and other agents' messages as user messages under these headings.
SENT = re.compile(r"\s*\[(?:T3 Code|Orca)\b")
CITED = re.compile(r"<assistant_citations>(?:(?!<assistant_citations>).)*?</assistant_citations>", re.S)


def plain(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content or [] if isinstance(part, dict)
                     and part.get("type") == "text")


def spoken(text: str) -> str:
    """The user's own words: a slash command as they typed it, without the skill body a host appends."""
    if NOISE.match(text):
        return ""
    text = CITED.sub("", text)
    name = COMMAND.search(text)
    if name:
        args = ARGS.search(text)
        typed = text.split("<command-", 1)[0].strip()
        text = f"{typed} /{name[1].strip()} {args[1].strip() if args else ''}"
    return NAMED.sub(r"\1<가림>", SECRET.sub("<가림>", text)).strip()


def read(path: Path):
    """Yield (time, id, kind, cwd, entrypoint, text) for each thing the user said, and the skills called."""
    cwd = entry = ""
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or record.get("isSidechain"):
                continue
            cwd, entry = record.get("cwd") or cwd, record.get("entrypoint") or entry
            when, extra = record.get("timestamp") or "", record.get("attachment") or {}
            content = (record.get("message") or {}).get("content")
            origin = record.get("forkedFrom") or {}
            ident = origin.get("messageUuid") or record.get("uuid") or when
            if record.get("type") == "assistant":
                for part in content if isinstance(content, list) else []:
                    if part.get("type") == "tool_use" and part.get("name") == "Skill":
                        yield when, part.get("id"), "skill", cwd, entry, str(part["input"].get("skill"))
            elif extra.get("type") == "queued_command" and extra.get("commandMode") == "prompt":
                if not extra.get("origin"):  # another agent's message carries its sender here
                    yield when, extra.get("source_uuid") or ident, "끼어듦", cwd, entry, spoken(plain(extra.get("prompt")))
            elif record.get("type") == "user":
                result = record.get("toolUseResult")
                answers = result.get("answers") if isinstance(result, dict) else None
                if isinstance(answers, dict) and answers:
                    for at, (question, answer) in enumerate(answers.items()):
                        yield when, f"{ident}:{at}", "답", cwd, entry, spoken(f"{answer} ← {question}")
                elif not any(record.get(flag) for flag in ("isMeta", "isCompactSummary", "hookFeedback",
                                                           "isVisibleInTranscriptOnly", "sourceToolUseID")):
                    if (record.get("origin") or {}).get("kind") in (None, "human"):
                        text = plain(content)
                        yield when, ident, "자동" if SENT.match(text) else "말", cwd, entry, spoken(text)


def moment(when: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))


def once(said: list) -> list:
    """Drop a queued message that the host stored again, minutes later and under another id, as a normal one."""
    typed = collections.defaultdict(list)
    for when, session, kind, _, text in said:
        if kind in ("말", "자동"):
            typed[session, text].append(moment(when))
    kept = []
    for row in sorted(said):
        copies = typed[row[1], row[4]] if row[2] == "끼어듦" else []
        copy = next((at for at in copies if 0 <= (at - moment(row[0])).total_seconds() <= 3600), None)
        if copy:
            copies.remove(copy)
        else:
            kept.append((*row[:2], "자동", *row[3:]) if SENT.match(row[4]) else row)
    return kept


def main() -> None:
    sys.stdout.reconfigure(errors="replace")  # one broken character in a log must not lose the whole list
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=float, default=14, help="최근 며칠(기본 14)")
    parser.add_argument("--cwd", default="", help="작업 폴더 경로가 이 정규식에 맞는 세션만(예: 'app|skills')")
    parser.add_argument("--grep", default="", help="문장이 이 정규식에 맞는 것만")
    parser.add_argument("--width", type=int, default=300, help="한 문장에서 보여 줄 글자 수(기본 300, 0은 전부)")
    parser.add_argument("--skills", action="store_true", help="문장 대신 스킬마다 호출한 세션 수와 횟수")
    parser.add_argument("--headless", action="store_true", help="스크립트가 claude -p로 띄운 세션도 포함")
    args = parser.parse_args()
    since = time.time() - args.days * 86400
    start = datetime.datetime.fromtimestamp(since, datetime.timezone.utc).isoformat()
    root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    seen, said, calls = set(), [], collections.defaultdict(list)
    recent = []
    for path in root.glob("*/*.jsonl"):
        try:  # other tools delete their short sessions while this runs
            changed = path.stat().st_mtime
            if changed >= since:
                recent.append((changed, path, list(read(path))))
        except OSError:
            continue
    for _, path, found in sorted(recent, key=lambda item: item[:2]):
        for when, ident, kind, cwd, entry, text in found:
            if (when < start or not text or ident in seen or not re.search(args.cwd, cwd)
                    or entry.startswith("sdk") and not args.headless):
                continue
            seen.add(ident)
            if kind == "skill":
                calls[text].append(path.stem)
                continue
            said.append((when, path.stem, kind, cwd, text))
    said = once(said)
    if args.skills:
        for _, session, kind, _, text in said:
            typed = TYPED.match(text.split("\n", 1)[0])
            if kind != "답" and typed:
                calls[typed[1]].append(session)
        for name, sessions in sorted(calls.items(), key=lambda item: -len(item[1])):
            print(f"{len(set(sessions)):4} 세션 {len(sessions):4} 번  {name}")
        return
    said = [row for row in said if re.search(args.grep, row[4])]
    for when, session, kind, cwd, text in said:
        local = moment(when).astimezone()
        line = re.sub(r"\s+", " ", text)
        if args.width and len(line) > args.width:
            line = f"{line[:args.width]}…(+{len(line) - args.width}자)"
        print(f"{local:%m-%d %H:%M} {session[:8]} {kind} [{Path(cwd).parent.name}/{Path(cwd).name}] {line}")
    print(f"# {len(said)}건, 세션 {len({row[1] for row in said})}개, 최근 {args.days:g}일")


if __name__ == "__main__":
    main()
