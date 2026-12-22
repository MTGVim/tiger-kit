#!/usr/bin/env python3
"""검토할 소스의 파일 목록과 확인할 위치를 읽기 전용으로 모은다. 위치는 단서이며 위험 판정이 아니다.

대상 파일을 실행·import하지 않고 심볼릭 링크를 따라가지 않는다. 단서 줄과 주석의 내용은 출력하지 않는다.
사용: python3 -I -B scan_source.py <소스 루트> [--all]
"""
import argparse
from collections import Counter, defaultdict
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata

LIMIT = 4 * 1024 * 1024
SHOWN = 60
PIECE = 4000
SHELL = r"(?:env\s+|sudo\s+)*(?:/[^\s|]*/)?(?:(?:ba|z|da|k)?sh|python[\d.]*|node|perl|ruby|php)\b"
CLUES = {
    "명령 실행": r"subprocess|child_process|os\.(?:system|popen|exec|spawn)|\bpopen\b|\b(?:exec|eval)\b|\bexec(?:File|Sync|a)|"
                r"\bspawn|shell\s*[=:]\s*true|new Function|\b(?:ba|z)?sh\s+-\w*c\b|\b(?:python[\d.]*|node|perl|ruby)\s+(?:-\w+\s+){0,3}-\w*[ce]\b|\|\s*" + SHELL + r"|Invoke-Expression|\biex\b|"
                r"runpy|__import__|importlib|osascript|!`",
    "외부 통신": r"urllib|\brequests\b|httpx|aiohttp|urlopen|http\.client|\bhttps?\.(?:request|get)|['\"](?:node:)?(?:https?|net|tls|dns|dgram)['\"]|"
                r"\bfetch\s*\(|axios|XMLHttpRequest|WebSocket|sendBeacon|\bsocket(?:server)?\b|net\.connect|smtplib|ftplib|paramiko|"
                r"\b(?:curl|wget|ssh|scp|sftp|rsync|telnet)\b|\b(?:nc|ncat)\s+-|/dev/tcp/|Invoke-WebRequest",
    "URL": r"://",
    "비밀·환경": r"api[_-]?key|token|secret|passw(?:or)?d|credential|keychain|environ\b|getenv|process\.env|\.env\b|\.ssh\b|\.aws\b|\.npmrc|\.netrc|auth\.json",
    "설치·삭제·지속 실행": r"rmtree|\brm\s+-\w*[rf]|os\.remove|unlink|rmSync|rmdir|chmod|\bsudo\b|crontab|launchctl|LaunchAgents|systemctl|"
                r"\.(?:bash|zsh)rc|\.(?:bash_|z)?profile\b|(?:pre|post)install|\b(?:pip3?|npm|pnpm|yarn|bun|brew|uv|cargo)\s+(?:i|install|add|tool|dlx)\b|"
                r"\b(?:gem|go|apt(?:-get)?)\s+(?:-\S+\s+){0,3}install\b|\b(?:np|uv|bun|pip)x\b|PreToolUse|PostToolUse|SessionStart",
    "인코딩·역직렬화": r"base64|\batob\b|fromCharCode|fromhex|codecs\.decode|marshal|pickle|yaml\.load\b|coding[:=]\s*(?!utf-?8\b)[\w.-]+|[A-Za-z0-9+/]{200}",
}
CLUES = {name: re.compile(pattern, re.I) for name, pattern in CLUES.items()}
ENTRY = re.compile(r"(?:^|/)(?:(?:SKILL|AGENTS|CLAUDE)\.md|(?:plugin|marketplace|package|hooks?|settings(?:\.local)?|\.?mcp)\.json|pyproject\.toml|setup\.py|"
                   r"Makefile|Dockerfile|\.gitmodules|\.gitattributes|(?:un)?install[^/]*|[^/]*\.(?:sh|bash|zsh|ps1|command))$|(?:^|/)(?:hooks|commands|agents)/", re.I)
FILLERS = {0x115F, 0x1160, 0x17B4, 0x17B5, 0x3164, 0xFFA0, 0x034F, 0x2065, *range(0x180B, 0x1810), *range(0xFE00, 0xFE0F), *range(0xFFF0, 0xFFF9), *range(0xE0000, 0xE1000)}


def safe(value):
    """Untrusted text must not reach the terminal with control or invisible characters."""
    return "".join(f"<U+{ord(c):04X}>" if unicodedata.category(c)[0] in "CZ" and c != " " or ord(c) in FILLERS else c for c in value)


def hidden(line, first):
    for i, char in enumerate(line):
        category = unicodedata.category(char)
        if category not in ("Cf", "Co", "Zl", "Zp") and ord(char) not in FILLERS and (category != "Cc" or char in "\t\f"):
            continue
        if char == "\ufeff" and first and i == 0:
            continue  # an ordinary byte order mark
        if char == "\u200d" and 0 < i < len(line) - 1 and unicodedata.category(line[i + 1]) == "So" \
                and (unicodedata.category(line[i - 1]) in ("So", "Sk") or line[i - 1] == "\ufe0f"):
            continue  # a joined emoji
        yield f"U+{ord(char):04X}"


def walk(root, unread):
    def fail(error):
        unread.append((Path(error.filename), "폴더를 읽지 못함"))
    for folder, dirs, files in os.walk(root, onerror=fail):
        base = Path(folder)
        if base == root and ".git" in dirs:
            dirs.remove(".git")
            unread.append((base / ".git", "Git 관리 폴더, 제외"))
        for name in list(dirs):
            if os.path.islink(base / name):
                dirs.remove(name)
                files.append(name)
        dirs.sort()
        for name in sorted(files):
            yield base / name


def read(path):
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(descriptor, "rb") as file:
        return file.read(LIMIT + 1)


def scan(root):
    result, unread = defaultdict(list), []
    clues = {name: {} for name in CLUES}
    comments, folders, total = {}, defaultdict(list), 0
    for path in walk(root, unread):
        relative = path.relative_to(root).as_posix()
        name = safe(relative)
        try:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                inside = os.path.commonpath([os.path.realpath(path), root]) == str(root)
                result["links"].append(f"{name} -> {safe(os.readlink(path))}" + ("" if inside else " (루트 밖)"))
                continue
            folders[safe(path.parent.relative_to(root).as_posix())].append(f"{safe(path.name)}({info.st_size})")
            total += info.st_size
            if ENTRY.search(relative):
                result["entries"].append(name)
            if not stat.S_ISREG(info.st_mode):
                unread.append((path, "일반 파일 아님"))
                continue
            if info.st_mode & 0o111:
                result["executables"].append(name)
            data = read(path)
            if len(data) > LIMIT:
                unread.append((path, f"{info.st_size}바이트, 크기 한도 초과"))
                continue
        except (OSError, RecursionError):
            unread.append((path, "읽지 못함"))
            continue
        if b"\0" in data:
            unread.append((path, "바이너리"))
            continue
        text = data.decode("utf-8", errors="replace")
        if "\ufffd" in text:
            unread.append((path, "UTF-8이 아닌 글자는 빼고 검사함"))
        for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
            marks = Counter(hidden(line, number == 1))
            if marks:
                result["hidden"].append(f"{name}:{number} " + " ".join(f"{mark}×{count}" for mark, count in marks.most_common(12)) + (f" 외 {len(marks) - 12}종" if len(marks) > 12 else ""))
            # Overlapping pieces keep any pattern from rescanning a hostile multi-megabyte line.
            pieces = [line[i:i + PIECE + 400] for i in range(0, len(line), PIECE)]
            if not line.isascii():
                pieces = [unicodedata.normalize("NFKC", piece) for piece in pieces]
            for clue, pattern in CLUES.items():
                if any(map(pattern.search, pieces)):
                    clues[clue].setdefault(name, []).append(str(number))
        line, end = 1, 0
        for match in re.finditer(r"<!--(.*?)(?:-->|\Z)", text, re.S):
            line += text.count("\n", end, match.start())
            end = match.start()
            comments.setdefault(name, []).append(f"{line}({len(match[1])}자)")
    result["unread"] = [f"{safe(path.relative_to(root).as_posix())} ({why})" for path, why in unread]
    return result, comments, clues, folders, total


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path)
    parser.add_argument("--all", action="store_true", help=f"{SHOWN}개로 줄이지 않고 모두 출력")
    args = parser.parse_args()
    if args.root.is_symlink() or not args.root.is_dir():
        parser.error("심볼릭 링크가 아닌 소스 폴더가 필요합니다.")
    sys.stdout.reconfigure(encoding="utf-8")
    root = args.root.resolve()
    result, comments, clues, folders, total = scan(root)
    print(f"루트 {safe(str(root))}\n파일 {sum(map(len, folders.values()))}개, {total}바이트. 아래는 단서이며 판정이 아닙니다.")

    def cut(items, joiner, unit):
        shown = items if args.all else items[:SHOWN]
        return joiner.join(shown) + (f"{joiner}… {len(items) - len(shown)}{unit} 더 있음 (--all)" if len(shown) < len(items) else "")

    def section(title, rows):
        # The bullet keeps a hostile file name from posing as a section heading.
        print(f"\n## {title}: {len(rows)}\n" + cut([f"- {row}" for row in rows], "\n", "줄") if rows else f"\n## {title}: 없음")

    def places(files, joiner=",", unit="곳"):
        return [f"{name}: {cut(items, joiner, unit)}" for name, items in files.items()]

    section("검사하지 못한 곳", result["unread"])
    section("심볼릭 링크", result["links"])
    section("숨은 문자", result["hidden"])
    section("HTML 주석 (파일: 줄)", places(comments))
    section("진입점·설정·설치 파일", result["entries"])
    section("실행 권한", result["executables"])
    for clue, files in clues.items():
        section(f"{clue} 단서 (파일: 줄)", places(files))
    section("파일 목록 (폴더: 이름과 바이트)", places(folders, " ", "개"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
