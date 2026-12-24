"""Prepare the retrospective report outline and combine existing upstream findings."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re

from worktree_state import StateError, WRITER_LOCK, info, safe_entry

KST = timezone(timedelta(hours=9))
RUN_DATE_FORMAT = "%Y-%m-%d-%H%M%S"
REPORT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
RUN_NAME = re.compile(r"\d{4}-\d{2}-\d{2}-\d{6}-[A-Za-z0-9_-]{1,80}")
TEMPLATE = Path(__file__).resolve().parents[1] / "references" / "report-template.md"
# The heading above a findings table; older report files are named after the repository alone.
UPSTREAM_HEADING = re.compile(r"^\*\*📤 upstream · ([A-Za-z0-9_-][A-Za-z0-9._-]*)/([A-Za-z0-9_-][A-Za-z0-9._-]*)\*\*\s*$", re.M)
FINDINGS_HEADER = ["#", "대상", "이슈", "해결방안"]


def korean_time(value):
    return value.astimezone(KST).strftime(REPORT_DATE_FORMAT) + " (KST)"


def outline(topic, session, created):
    template = TEMPLATE.read_text(encoding="utf-8")
    return (template.replace("{{session}}", session)
                    .replace("{{timestamp}}", korean_time(created))
                    .replace("{{topic}}", topic))


def source_directory(path, *, optional=False):
    entry = info(path) if optional else path.lstat()
    if entry is not None:
        safe_entry(path, entry, directory=True, private=False)
        if os.name != "nt" and entry.st_mode & 0o022:
            raise StateError(f"Shared parent is writable by other users: {path}")
    return entry


def require_same_source(path, before, after):
    def version(entry):
        if entry is not None:
            return entry.st_dev, entry.st_ino, entry.st_ctime_ns, entry.st_mtime_ns, entry.st_size
        return None

    if version(before) != version(after):
        raise StateError(f"Source retrospective changed during collection: {path}")


def report_contents(path, before):
    require_same_source(path, before, info(path))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "r", encoding="utf-8") as source:
        opened = os.fstat(source.fileno())
        safe_entry(path, opened, directory=False, private=False)
        require_same_source(path, before, opened)
        text = source.read()
        require_same_source(path, before, os.fstat(source.fileno()))
    return text, korean_time(datetime.fromtimestamp(before.st_mtime, KST))


def table_cells(line):
    line = line.strip()
    if not line.startswith("|"):
        return []
    start = 1
    cells = []
    for token in re.finditer(r"\\.|\|", line[1:]):
        if token[0] == "|":
            end = token.start() + 1
            cells.append(line[start:end].strip())
            start = end + 1
    if start < len(line):
        cells.append(line[start:].strip())
    return cells


def report_findings(text, path):
    table_width = 0
    fence = None
    numbers = set()
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if fence is not None:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            table_width = 0
            continue
        cells = table_cells(line)
        if cells[:4] == FINDINGS_HEADER:
            table_width = len(cells)
        elif table_width and cells:
            if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                continue
            if len(cells) != table_width or not re.fullmatch(r"[0-9]+", cells[0]) or cells[0] in numbers:
                raise StateError(f"Invalid upstream findings row: {path}")
            numbers.add(cells[0])
            yield cells[:4]
        else:
            table_width = 0
    if not numbers:
        raise StateError(f"No upstream findings table rows: {path}")


def upstream_reports(runs):
    reports = defaultdict(list)
    snapshots = {}
    source_files = []
    runs_seen = set()
    repository_names = {}

    def add_source(name, path, folder_timestamp, filename):
        previous = repository_names.setdefault(filename.casefold(), filename)
        if previous != filename:
            raise StateError(f"Source upstream filenames differ only in case: {previous}, {filename}")
        entry = path.lstat()
        safe_entry(path, entry, directory=False, private=False)
        snapshots[path] = entry
        source_files.append((name, path, folder_timestamp, filename))

    # Inventory the full selection before reading any report. Directory metadata
    # also reveals writer locks or file entries created and removed in the meantime.
    for run in runs:
        single = run.suffix == ".md"  # ~/.tigerkit/retro/<repository>/[done/]<run>.md
        name = run.stem if single else run.name
        if not RUN_NAME.fullmatch(name) or not run.is_absolute() or run != run.resolve(strict=True):
            raise StateError(f"Expected an absolute, nonsymlink retrospective run: {run}")
        if run in runs_seen:
            raise StateError(f"Duplicate source run: {run}")
        runs_seen.add(run)
        folder_timestamp = datetime.strptime(name[:17], RUN_DATE_FORMAT).strftime(REPORT_DATE_FORMAT)
        if single:
            folder = run.parent
            repository = folder.parent if folder.name == "done" else folder
            snapshots[folder] = source_directory(folder)
            if info(repository / WRITER_LOCK) is not None:
                raise StateError(f"Source retrospective has an active writer: {run}")
            add_source(name, run, folder_timestamp, f"{repository.name}.md")
            continue
        snapshots[run] = source_directory(run)
        if info(run / WRITER_LOCK) is not None:
            raise StateError(f"Source retrospective has an active writer: {run}")
        upstream = run / "upstream"
        snapshots[upstream] = source_directory(upstream, optional=True)
        if snapshots[upstream] is None:
            continue
        for path in sorted(upstream.glob("*.md")):
            if path.name.startswith("."):
                continue
            add_source(name, path, folder_timestamp, path.name)

    for name, path, folder_timestamp, filename in source_files:
        for directory in (path.parent.parent, path.parent):
            if directory in snapshots:
                require_same_source(directory, snapshots[directory], info(directory))
        text, modified = report_contents(path, snapshots[path])
        session = name[18:26]
        recorded = re.search(r"^- 세션:\s*`?([A-Za-z0-9_-]{1,8})`?\s*$", text, re.M)
        if recorded and (name[18:] == recorded[1] or name[18:].startswith(recorded[1] + "-")):
            session = recorded[1]
        patched = bool(re.search(r"^## 패치\s*$", text, re.M))  # merged_report() leaves the patch itself behind
        source = (name, session, folder_timestamp, modified, patched)
        heading = UPSTREAM_HEADING.search(text)
        if heading:
            filename = f"{heading[1]}-{heading[2]}.md"
            filename = repository_names.setdefault(filename.casefold(), filename)
        reports[filename].append((source, list(report_findings(text, path))))

    for run in runs:
        # A lock beside a single report changes its folder, which the snapshots below compare.
        if (run.suffix != ".md" and info(run / WRITER_LOCK) is not None) or run != run.resolve(strict=True):
            raise StateError(f"Source retrospective changed during collection: {run}")
    for path, before in snapshots.items():
        require_same_source(path, before, info(path))
    if not reports:
        raise StateError("No upstream reports in the selected runs")
    return reports


def merged_report(filename, reports, session, created, first_number):
    header = outline(f"{Path(filename).stem} 제안 통합", session, created).partition("\n## ")[0]
    lines = [header.rstrip(), "", "## 원본 회고", "",
             "| 실행 폴더 이름 | 세션 | 폴더에 기록된 작성 시각 | 원본 파일 마지막 쓰기 (KST) | 패치 |",
             "| --- | --- | --- | --- | --- |"]
    rows = []
    matches = defaultdict(list)
    runs_by_session = defaultdict(set)
    for source, findings in reports:
        run, original_session, timestamp, modified, patched = source
        runs_by_session[original_session].add(run)
        lines.append(f"| `{run}` | `{original_session}` | {timestamp} | {modified.removesuffix(' (KST)')} |"
                     f" {'원본 파일에 있음' if patched else '-'} |")
        for original_number, target, issue, solution in findings:
            key = tuple(" ".join(value.casefold().split()) for value in (target, issue))
            rows.append((run, original_session, original_number, target, issue, solution, key))
            matches[key].append(first_number + len(rows) - 1)
    lines.extend(["", "## 결함과 해결방안", "", "| # | 대상 | 이슈 | 해결방안 | 원본 | 중복 후보 |",
                  "| --- | --- | --- | --- | --- | --- |"])
    for index, (run, original_session, original_number, target, issue, solution, key) in enumerate(rows, first_number):
        duplicates = ", ".join(f"#{other}" for other in matches[key] if other != index) or "-"
        origin = f"`{original_session}:#{original_number}`"
        if len(runs_by_session[original_session]) > 1:
            origin += f" (`{run}`)"
        lines.append(f"| {index} | {target} | {issue} | {solution} | {origin} | {duplicates} |")
    return "\n".join(lines) + "\n"
