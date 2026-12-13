#!/usr/bin/env python3
"""Install TigerKit-owned user guidance without overwriting unrelated instructions."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

SHARED_START = "<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->"
SHARED_END = "<!-- TIGERKIT_USER_GUIDANCE_END -->"
OLD_SHARED_START = "<!-- MTGVIM_SHARED_AGENT_BASE_START -->"
OLD_SHARED_END = "<!-- MTGVIM_SHARED_AGENT_BASE_END -->"
ROUTE_START = "<!-- TIGERKIT_ROUTE_MODE_BEGIN -->"
ROUTE_END = "<!-- TIGERKIT_ROUTE_MODE_END -->"
OLD_ROUTE_START = "<!-- route-mode:begin -->"
OLD_ROUTE_END = "<!-- route-mode:end -->"
LEGACY_START = "<!-- MTGVIM_FLUENT_KOREAN_START -->"
LEGACY_END = "<!-- MTGVIM_FLUENT_KOREAN_END -->"
HOST_CONFIG = {"claude-code": ("CLAUDE_CONFIG_DIR", ".claude"),
               "codex": ("CODEX_HOME", ".codex"),
               "hermes-agent": ("HERMES_HOME", ".hermes")}
HOST_NAMES = {"claude-code": "Claude Code", "codex": "Codex", "hermes-agent": "Hermes"}
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MARKDOWN_LINE = re.compile(r"[^\r\n]*(?:\r\n|[\r\n]|$)")
HTML_COMMENT_START = re.compile(r"^ {0,3}<!--")
HTML_TAG_START = re.compile(r"^ {0,3}</?[A-Za-z][A-Za-z0-9-]*(?=[ \t/>])")
RAW_HTML_START = re.compile(r"^ {0,3}<(script|pre|style|textarea)(?=[ \t>]|$)", re.I)
HTML_SPECIAL_END = (("<![CDATA[", "]]>"), ("<?", "?>"))


def marker_range(text: str, start: str, end: str) -> tuple[int, int] | None:
    if text.count(start) != text.count(end) or text.count(start) > 1:
        raise ValueError("unbalanced or duplicate managed markers")
    if start not in text:
        return None
    i = text.index(start)
    j = text.index(end)
    if j <= i:
        raise ValueError("managed markers in the wrong order")
    for offset, marker in ((i, start), (j, end)):
        if ((offset and text[offset - 1] != "\n")
                or text[offset + len(marker):].split("\n", 1)[0] not in ("", "\r")):
            raise ValueError("managed markers must occupy standalone lines")
    return i, j + len(end)


def managed_spans(text: str) -> dict[str, tuple[str, tuple[int, int]] | None]:
    """Find managed regions and refuse partial, duplicate, mixed or overlapping markers."""
    candidates = {
        "user-guidance": (("current", SHARED_START, SHARED_END),
                          ("old", OLD_SHARED_START, OLD_SHARED_END)),
        "route-mode": (("current", ROUTE_START, ROUTE_END),
                       ("old", OLD_ROUTE_START, OLD_ROUTE_END)),
        "fluent-korean": (("old", LEGACY_START, LEGACY_END),),
    }
    found: dict[str, tuple[str, tuple[int, int]] | None] = {}
    for name, versions in candidates.items():
        matches = [(kind, span) for kind, begin, end in versions
                   if (span := marker_range(text, begin, end)) is not None]
        if len(matches) > 1:
            raise ValueError(f"mixed or duplicate managed markers: {name}")
        found[name] = matches[0] if matches else None
    active = [(name, entry[1]) for name, entry in found.items() if entry]
    for i, (left, (a, b)) in enumerate(active):
        for right, (c, d) in active[i + 1:]:
            if max(a, c) < min(b, d):
                raise ValueError(f"overlapping managed regions: {left}, {right}")
    fence = None
    fence_indent = 0
    comment = False
    possible_html_block = False
    raw_html_end = None
    ambiguous_fence = False
    for match_line in MARKDOWN_LINE.finditer(text):
        offset = match_line.start()
        line = match_line.group()
        if not line.strip(" \t\r\n"):
            possible_html_block = False
        if (fence or comment or raw_html_end or possible_html_block or ambiguous_fence) and any(
                offset == start or offset <= end - 1 < offset + len(line)
                for _, (start, end) in active):
            if fence or ambiguous_fence:
                raise ValueError("managed marker inside fenced code")
            raise ValueError("managed marker inside an HTML block or comment")
        line_at_start = line.removeprefix("\ufeff") if offset == 0 else line
        if comment or (fence is None and HTML_COMMENT_START.match(line_at_start)):
            comment = "-->" not in line_at_start
            continue
        line_at_start = line_at_start.rstrip("\r\n")
        if not fence and raw_html_end is None and (raw := RAW_HTML_START.match(line_at_start)):
            raw_html_end = f"</{raw[1].lower()}>"
        if not fence and raw_html_end is None:
            prefix = line_at_start.lstrip(" ")
            if len(line_at_start) - len(prefix) <= 3:
                raw_html_end = next((end for start, end in HTML_SPECIAL_END if prefix.startswith(start)), None)
        if raw_html_end:
            ambiguous_fence |= FENCE.match(line_at_start) is not None
            if raw_html_end in line_at_start.lower():
                raw_html_end = None
                possible_html_block = False
            continue
        if not fence and HTML_TAG_START.match(line_at_start):
            possible_html_block = True
        if fence and line_at_start.strip(" \t") and len(line_at_start) - len(line_at_start.lstrip(" ")) < fence_indent:
            ambiguous_fence = True
        if match := FENCE.match(line_at_start):
            marker, rest = match.groups()
            indent = match.start(1)
            if fence is None and (marker[0] == "~" or "`" not in rest):
                ambiguous_fence |= possible_html_block
                fence = marker
                fence_indent = indent
            elif fence and marker.startswith(fence) and not rest.strip(" \t"):
                ambiguous_fence |= indent < fence_indent
                fence = None
    return found


def migrate_route_markers(text: str) -> str:
    route = managed_spans(text)["route-mode"]
    if route is None or route[0] == "current":
        return text
    _, (a, b) = route
    original = text[a:b]
    replacement = original.replace(OLD_ROUTE_START, ROUTE_START, 1).replace(
        OLD_ROUTE_END, ROUTE_END, 1)
    return text[:a] + replacement + text[b:]


def updated_text(original: str, body: str, *, migrate_route: bool = False, clean_legacy: bool = True) -> str:
    spans = managed_spans(original)
    text = original
    fluent = spans["fluent-korean"]
    if fluent and clean_legacy:
        a, b = fluent[1]
        text = text[:a] + text[b:]

    guidance = managed_spans(text)["user-guidance"]
    newline = "\r\n" if text.partition("\n")[0].endswith("\r") else "\n"
    replacement = newline.join((SHARED_START, body.rstrip("\n").replace("\n", newline), SHARED_END))
    if guidance:
        a, b = guidance[1]
        text = text[:a] + replacement + text[b:]
    else:
        separator = "" if not text or text.endswith(newline * 2) else (
            newline if text.endswith("\n") else newline * 2)
        text += separator + replacement + newline

    if migrate_route:
        text = migrate_route_markers(text)
    managed_spans(text)
    return text


def safe_directory(directory: Path) -> bool:
    for part in (*reversed(directory.parents), directory):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return False
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"host path contains a symlink or non-directory: {part}")
    if info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError(f"host directory must be user-owned and not group/world writable: {directory}")
    return True


def safe_target(target: Path) -> os.stat_result | None:
    if not safe_directory(target.parent):
        raise ValueError(f"host directory disappeared: {target.parent}")
    try:
        info = target.lstat()
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1 or info.st_mode & 0o022):
        raise ValueError(f"expected a user-owned regular file without links or group/world write access: {target}")
    return info


def read_target(target: Path) -> bytes | None:
    info = safe_target(target)
    if info is None:
        return None
    fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if file_identity(os.fstat(stream.fileno())) != file_identity(info):
            raise ValueError(f"target changed before it could be read: {target}")
        return stream.read()


def file_identity(info: os.stat_result | None):
    if info is None:
        return None
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def guidance_target(home: Path, agent: str, *, compact: bool = False) -> Path | None:
    variable, default = HOST_CONFIG[agent]
    override = os.environ.get(variable)
    if agent == "hermes-agent" and not override:
        suffix = os.environ.get("HERMES_DATA_DIR_SUFFIX", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]*", suffix):
            raise ValueError("Hermes 데이터 디렉터리를 HERMES_HOME의 절대 경로로 지정하세요")
        default += suffix
    directory = Path(override) if override else home / default
    if not directory.is_absolute() or ".." in directory.parts:
        raise ValueError(f"{variable} must be an absolute path without parent traversal")
    if not safe_directory(directory):
        if override:
            raise ValueError(f"{variable} does not name an existing directory: {directory}")
        if compact:
            print(f"  ↷ {HOST_NAMES[agent]}  호스트 설정 없음")
        return None
    if agent == "claude-code":
        return directory / "CLAUDE.md"
    if agent == "hermes-agent":
        if not (override and directory.parent.name == "profiles"):
            active = read_target(directory / "active_profile")
            profile = (active or b"").decode("utf-8-sig").strip().lower()
            if profile and profile != "default":
                if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", profile):
                    raise ValueError("Hermes 활성 프로필 이름을 확인하세요")
                directory = directory / "profiles" / profile
                if not safe_directory(directory):
                    raise ValueError("Hermes 활성 프로필 디렉터리를 찾을 수 없습니다")
        if directory.parent.name == "profiles" and os.path.lexists(directory.parent / ".deleted" / directory.name):
            print("  ↷ Hermes  삭제된 프로필" if compact else "skipped (deleted Hermes profile):", directory)
            return None
        return directory / "SOUL.md"
    override_file = directory / "AGENTS.override.md"
    contents = read_target(override_file)
    return override_file if contents and contents.decode("utf-8").strip() else directory / "AGENTS.md"


def backup_original(target: Path, original: bytes, *, compact: bool = False) -> None:
    backup = tempfile.NamedTemporaryFile(dir=target.parent, prefix=target.name + ".bak-", delete=False)
    try:
        with backup:
            backup.write(original)
            backup.flush()
            os.fsync(backup.fileno())
    except OSError:
        Path(backup.name).unlink()
        raise
    print("    백업" if compact else "backup:", backup.name)


def atomic_write(target: Path, content: bytes, original: bytes | None, *, compact: bool = False) -> None:
    info = safe_target(target)
    identity = file_identity(info)
    if read_target(target) != original:
        raise ValueError(f"target changed since preflight: {target}")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".user-guidance-", delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if read_target(target) != original or file_identity(safe_target(target)) != identity:
            raise ValueError(f"target changed since preflight: {target}")
        if info is None:
            os.link(tmp, target)
        else:
            backup_original(target, original, compact=compact)
            tmp.chmod(info.st_mode & 0o777)
            if read_target(target) != original or file_identity(safe_target(target)) != identity:
                raise ValueError(f"target changed before replacement: {target}")
            tmp.replace(target)
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()


def plan_guidance(target: Path, agent: str, body: str, *, migrate_route: bool, managed_only: bool,
                  compact: bool = False):
    if agent == "hermes-agent" and os.path.lexists(target.with_name("distribution.yaml")):
        print("  ↷ Hermes  배포형 프로필" if compact else "skipped (Hermes distribution profile):", target)
        return []
    original = read_target(target)
    # Keep an existing UTF-8 BOM outside the managed block.
    current = (original or b"").decode("utf-8")
    prefix = "\ufeff" if current.startswith("\ufeff") else ""
    current = current.removeprefix(prefix)
    spans = managed_spans(current)
    if managed_only and spans["user-guidance"] is None:
        if compact:
            print(f"  ↷ {HOST_NAMES[agent]}  지침 등록 필요")
        else:
            print("skipped (TigerKit guidance not registered):", target)
            print("  최초 등록은 갱신된 tk-update를 다시 실행하면 진행됩니다.")
        return []
    if agent == "hermes-agent" and spans["user-guidance"] is None:
        identity = re.sub(r"<!--.*?-->", "", current, flags=re.S).strip()
        if not identity or identity == "# Hermes Agent Persona":
            if compact:
                print("  ↷ Hermes  SOUL.md 초기화 필요")
            else:
                print("skipped (Hermes identity not initialized):", target)
                print("  Hermes에서 프로필의 SOUL.md를 초기화한 후 tk-update를 다시 실행하세요.")
            return []
    if spans["route-mode"] and spans["route-mode"][0] == "old" and not migrate_route:
        command = f"route_mode.py rule migrate --file <path> --host {agent}"
        if compact:
            print(f"  ! {HOST_NAMES[agent]}  위임 규칙 표식 이전은 별도 승인 필요")
            print(f"    {command}  ({target})")
        else:
            print(f"route-mode marker migration available via tk-route's {command} "
                  "(requires separate approval):", target)
    changes = []
    if agent == "claude-code":
        payload = target.with_name("TK.md")
        previous = read_target(payload)
        if previous is not None:
            previous_text = previous.decode("utf-8")
            managed = managed_spans(previous_text)["user-guidance"]
            if managed != ("current", (0, len(previous_text.rstrip("\r\n")))):
                raise ValueError(f"cannot establish ownership of {payload}")
        guidance = spans["user-guidance"]
        unmanaged = current
        if guidance:
            a, b = guidance[1]
            unmanaged = current[:a] + current[b:]
        relative = r"(?:\./)?TK\.md"
        absolute = re.escape(str(payload).replace(" ", "\\ "))
        if re.search(rf"(?<!\S)@(?:{relative}|{absolute})(?=[\s.,;:!?)]|$)", unmanaged):
            raise ValueError(f"existing unmanaged TK.md import in {target}")
        changes.append((payload, previous, updated_text("", body).encode("utf-8")))
        body = "@TK.md"
    updated = prefix + updated_text(current, body, migrate_route=migrate_route,
                                    clean_legacy=agent != "hermes-agent" and spans["user-guidance"] is None)
    return changes + [(target, original, updated.encode("utf-8"))]


def main() -> int:
    parser = argparse.ArgumentParser(description="Install user guidance into selected agent files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="show changes without writing (default)")
    mode.add_argument("--apply", action="store_true", help="backup and write approved changes")
    parser.add_argument("--agent", choices=("all", "claude-code", "codex", "hermes-agent"),
                        default="all", help="target one agent or all")
    parser.add_argument("--migrate-route-mode", action="store_true",
                        help="also migrate legacy route-mode marker names without changing their content")
    parser.add_argument("--managed-only", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--compact", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.compact:
        sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")

    home = Path.home().absolute()
    source = Path(__file__).resolve().with_name("TK.md")
    body = source.read_text(encoding="utf-8")
    selected = HOST_CONFIG if args.agent == "all" else [args.agent]
    pending: dict[str, list[tuple[Path, bytes | None, bytes]]] = {}
    # Preflight all selected files before modifying any of them.
    for agent in selected:
        target = guidance_target(home, agent, compact=args.compact)
        if target is None:
            if not args.compact:
                print(f"skipped ({agent} not configured):", home / HOST_CONFIG[agent][1])
            continue
        pending[agent] = plan_guidance(target, agent, body, migrate_route=args.migrate_route_mode,
                                       managed_only=args.managed_only, compact=args.compact)

    # Publish Claude's import payload before the referencing file. A retry can reuse the marked payload.
    for agent, files in pending.items():
        if args.compact and files and all(original == changed for _, original, changed in files):
            print(f"  · {HOST_NAMES[agent]}  변경 없음")
            continue
        for target, original, changed in files:
            if changed == original:
                if not args.compact:
                    print("unchanged:", target)
                continue
            if args.apply:
                atomic_write(target, changed, original, compact=args.compact)
                status = "등록" if original is None else "갱신"
                legacy = "created:" if original is None else "updated:"
                marker = "✓"
            else:
                status = "등록 예정" if original is None else "갱신 예정"
                legacy = "would create:" if original is None else "would update:"
                marker = "·"
            if args.compact:
                print(f"  {marker} {HOST_NAMES[agent]}  {status}  {target}")
            else:
                print(legacy, target)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, UnicodeError) as exc:
        raise SystemExit("refusing user-guidance installation: " + str(exc))
