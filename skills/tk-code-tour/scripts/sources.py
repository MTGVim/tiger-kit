"""Resolve immutable Git objects. No checkout, filters or repository scripts."""
from typing import NamedTuple
from itertools import groupby, zip_longest
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen


def git(repo, *args):
    proc = subprocess.run(["git", "--no-replace-objects", "--literal-pathspecs", "-C", repo,
                           *args], capture_output=True, timeout=180)
    if proc.returncode:
        raise ValueError(f"git {args[0]}: {proc.stderr.decode(errors='replace').strip()[:400]}")
    return proc.stdout


def commit(repo, name):
    return git(repo, "rev-parse", "--verify", "--end-of-options", name + "^{commit}").decode().strip()


def api(path):
    with urlopen("https://api.github.com/repos/" + path, timeout=25) as response:
        return json.load(response)


def pull_request(url, repo):
    match = re.fullmatch(r"https://github\.com/([\w-]+/[\w.-]+)/pull/([1-9]\d*)/?", url, re.ASCII)
    if not match or match[1].split("/")[1] in (".", ".."):
        raise ValueError("공개 GitHub PR 주소를 확인하세요.")
    project, number = match.groups()
    info = api(f"{project}/pulls/{number}")
    base, head = info["base"]["sha"], info["head"]["sha"]
    comparison = api(f"{project}/compare/{base}...{head}?per_page=1")
    start = comparison["merge_base_commit"]["sha"]
    if not all(re.fullmatch("[a-f0-9]{40}", sha) for sha in (start, head)):
        raise ValueError("PR 커밋을 확인할 수 없습니다.")
    if repo.is_symlink() or repo.exists():
        raise ValueError("PR을 받을 새 색인 경로를 지정하세요.")
    with tempfile.TemporaryDirectory(dir=repo.parent) as tmp:
        stage = Path(tmp) / "objects.git"
        stage.mkdir()
        git(stage, "init", "--bare", "-q")
        git(stage, "-c", "credential.interactive=false", "fetch", "-q", "--no-tags", "--depth=1",
            f"https://github.com/{project}.git", start + ":refs/heads/base", head + ":refs/heads/head")
        stage.rename(repo)
    return dict(project=project, pr=url, number=number, subject=info["title"],
                head=head, base=start, target=base)


def resolve(args):
    if args.index.exists():
        raise ValueError("새 색인 경로를 지정하세요.")
    if args.pr:
        if args.repo or args.head:
            raise ValueError("PR 주소와 로컬 저장소를 따로 지정하세요.")
        repo = args.index.resolve().with_suffix(".git")
        meta = pull_request(args.pr, repo)
    else:
        if args.commit and args.head:
            raise ValueError("--commit은 지정한 커밋과 첫 부모를 비교합니다.")
        repo = Path(args.repo or ".").resolve()
        # Diff paths are root-relative, so reading them from a subdirectory would miss the files.
        if git(repo, "rev-parse", "--is-inside-work-tree").strip() == b"true":
            repo = Path(git(repo, "rev-parse", "--show-toplevel").decode().removesuffix("\n"))
        head = commit(repo, args.commit or args.head or "HEAD")
        base = None
        if args.commit:
            base = commit(repo, head + "^1")
        elif args.base:
            base = git(repo, "merge-base", commit(repo, args.base), head).decode().strip()
        meta = dict(project=repo.name, head=head, base=base)
    return dict(repo=str(repo), **meta)


DIFF = ("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-relative",
        "--ignore-submodules=none", "--find-renames", "--diff-algorithm=myers")


def changes(info):
    if not info["base"]:
        return {}
    args = (info["base"], info["head"], "--")
    raw = git(info["repo"], *DIFF, "--name-status", "-z", *args)
    fields = iter(raw.decode().split("\0")[:-1])
    files = {}
    for status in fields:
        old = path = next(fields)
        if status.startswith("R"):
            path = next(fields)
        files[path] = dict(path=path, oldPath=old, status=status[0])
    stats = iter(git(info["repo"], *DIFF, "--numstat", "-z", *args).decode().split("\0")[:-1])
    for field in stats:
        plus, minus, path = field.split("\t", 2)
        if not path:
            next(stats)
            path = next(stats)
        files[path].update(plus=None if plus == "-" else int(plus),
                           minus=None if minus == "-" else int(minus))
    return files


class Unquotable(ValueError):
    """The object exists but its content cannot be included in a tour."""


def blob(repo, sha, path):
    record = git(repo, "ls-tree", "-zl", sha, "--", path)
    attrs, _, actual = record.partition(b"\t")
    if not record or actual != path.encode() + b"\0":
        raise ValueError(f"{sha[:8]}에서 파일을 찾을 수 없습니다.")
    mode, kind, oid, size = attrs.split()
    if mode == b"120000":
        raise Unquotable("심볼릭 링크")
    if mode == b"160000":
        raise Unquotable("서브모듈")
    if kind != b"blob" or mode not in (b"100644", b"100755"):
        raise Unquotable("일반 파일 아님")
    if int(size) > 600_000:
        raise Unquotable("600 KB 초과")
    raw = git(repo, "cat-file", "blob", oid)
    if b"\0" in raw:
        raise Unquotable("바이너리")
    try:
        text = raw.decode()
    except UnicodeDecodeError:
        raise Unquotable("UTF-8 이외의 인코딩") from None
    lines = text.split("\n")
    if not lines[-1]:
        lines.pop()
    if len(lines) > 16000 or any(len(line) > 4000 for line in lines):
        raise Unquotable("16,000줄 또는 한 줄 4,000자 초과")
    return oid, [line.removesuffix("\r") for line in lines]


def align(repo, before, after, *, ignore_space=False):
    """Turn Git zero-context hunk boundaries into pairs of 1-based line numbers."""
    a, left = before
    b, right = after
    if not a:
        return [(None, n) for n in range(1, len(right)+1)]
    if not b:
        return [(n, None) for n in range(1, len(left)+1)]
    flags = ("--ignore-all-space",) if ignore_space else ()
    patch = git(repo, *DIFF, *flags, "--text", "--unified=0", "--inter-hunk-context=0", a, b, "--")
    if ignore_space:
        left, right = ([re.sub(r"\s", "", line, flags=re.ASCII) for line in lines] for lines in (left, right))
    rows = []
    i = j = 0
    for hunk in re.finditer(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", patch, re.M):
        x, deleted, y, added = map(int, hunk.groups(b"1"))
        x -= int(deleted > 0)
        y -= int(added > 0)
        if x-i != y-j or left[i:x] != right[j:y]:
            raise ValueError("Git 변경 범위가 원본과 다릅니다.")
        rows.extend((i+n+1, j+n+1) for n in range(x-i))
        rows.extend((x+n+1, None) for n in range(deleted))
        rows.extend((None, y+n+1) for n in range(added))
        i, j = x+deleted, y+added
    if left[i:] != right[j:]:
        raise ValueError("마지막 변경 뒤의 코드가 원본과 다릅니다.")
    rows.extend((i+n+1, j+n+1) for n in range(len(left)-i))
    return rows


def aligned_rows(pairs):
    bands = []
    context = set()
    for changed, group in groupby(pairs, lambda pair: None in pair):
        if changed:
            run = list(group)
            bands.extend(zip_longest([a for a, _ in run if a], [b for _, b in run if b]))
        else:
            for pair in group:
                context.add(len(bands))
                bands.append(pair)
    positions = [{row[side]: i for i, row in enumerate(bands) if row[side]} for side in (0, 1)]
    return bands, context, positions


class Excerpt(NamedTuple):
    bands: list
    context: set
    visible: set
    blocks: list


def excerpt(pairs, refs, *, plain=False):
    """Select the same aligned rows for validation, sizing and rendering."""
    bands, context, positions = aligned_rows(pairs)
    visible = set()
    blocks = []
    for ref in refs:
        index = positions[ref["side"] == "new"]
        windows = []
        background = True
        # Insertions can split a single old range into several windows.
        for line in range(ref["start"], ref["end"] + 1):
            center = index[line]
            if center not in context:
                background = False
            start, stop = max(0, center - 3), min(len(bands), center + 4)
            if windows and start <= windows[-1][1]:
                windows[-1][1] = stop
            else:
                windows.append([start, stop])
        selected = {i for start, stop in windows for i in range(start, stop)}
        visible.update(selected)
        block = {"background": True} if background or plain else {}
        block.update(windows=windows, plain=plain or selected <= context)
        blocks.append(block)
    return Excerpt(bands, context, visible, blocks)


def excerpt_bytes(left, right, views):
    """Shared context is stored on the new side unless the two texts differ."""
    old, new = set(), set()
    for view in views:
        for i in view.visible:
            a, b = view.bands[i]
            if b:
                new.add(b)
            if a and (i not in view.context or left[a-1] != right[b-1]):
                old.add(a)
    return sum(len(lines[n-1].encode()) + 1
               for lines, numbers in ((left, old), (right, new)) for n in numbers)


def revisions(info, file):
    repo, base, head = (info[k] for k in ("repo", "base", "head"))
    path, status = file["path"], file["status"]
    if file.get("plus", 0) is None:
        raise Unquotable("바이너리")
    absent = (None, [])
    before = blob(repo, base, file["oldPath"]) if base and status not in ("A", "=") else absent
    after = blob(repo, head, path) if status != "D" else absent
    return before, after


def source(info, file, *, both_views=False):
    before, after = revisions(info, file)
    status = file["status"]
    pairs = align(info["repo"], before, after)
    if status != "=":
        counts = sum(a is None for a, _ in pairs), sum(b is None for _, b in pairs)
        if counts != (file["plus"], file["minus"]):
            raise ValueError("변경 줄 수와 Git 통계가 다릅니다.")
    views = [pairs]
    if both_views and file.get("minus") and file.get("plus"):
        compact = align(info["repo"], before, after, ignore_space=True)
        if compact != pairs:
            views.append(compact)
    return before[1], after[1], views


def github_link(info):
    """Only emit a public-form GitHub URL. Never embed a raw remote or credentials."""
    if info.get("pr"):
        url = info["pr"]
        if re.fullmatch(r"https://github\.com/[\w-]+/[\w.-]+/pull/[1-9]\d*/?", url, re.ASCII):
            return url
        raise ValueError("GitHub PR 주소를 확인하세요.")
    try:
        url = git(info["repo"], "config", "--get", "remote.origin.url").decode().strip()
    except (ValueError, UnicodeError):
        return None
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w-]+)/([\w.-]+?)(?:\.git)?/?", url, re.ASCII | re.I)
    if match and match[2] not in (".", ".."):
        return f"https://github.com/{match[1]}/{match[2]}"
    return None


def test_path(path):
    """Conventional test roots and filename boundaries, not a substring search."""
    parts = path.split("/")
    if any(part.lower() in {"test", "tests", "__tests__", "spec", "specs", "__specs__",
                            "unittests", "androidtest", "integrationtest", "e2e"} for part in parts[:-1]):
        return True
    stem = parts[-1].rsplit(".", 1)[0]
    return bool(re.search(r"(?:^|[._-])(?:tests?|specs?|e2e|cy)(?:$|[._-])", stem, re.I)
                or re.search(r"(?:Test|Tests|Spec|Specs|TestCase)$", stem))
