"""Build an offline, revision-pinned code tour."""
import argparse
import base64
import gzip
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

from sources import Unquotable, changes, commit, excerpt, excerpt_bytes, resolve, source


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"중복 필드 {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def check_update(library, ident, info):
    if not ident.startswith("explanations/"):
        raise ValueError("코드 투어의 explanations 묶음 ID를 확인하세요.")
    api = runpy.run_path(str(library / "scripts/artifact_library.py"))
    folder, saved, _ = api["read_manifest"](api["ROOT"], ident)
    html = (folder / saved["entry"]).read_text(encoding="utf-8")
    payload = re.search(r'<script id="bundle" type="application/octet-stream">([^<]+)</script>', html)
    if "tk-code-tour" not in saved.get("tags", []) or not payload:
        raise ValueError("등록된 코드 투어가 아닙니다.")
    meta = json.loads(gzip.decompress(base64.b64decode(payload[1], validate=True)))["meta"]
    if any(meta.get(k) != info.get(k) for k in ("project", "pr", "base", "head")):
        raise ValueError("등록한 투어와 저장소, PR 또는 커밋 범위가 다릅니다. 원래 색인을 확인하세요.")


def index(args):
    info = resolve(args)
    files = changes(info)
    if info["base"] and not files:
        raise ValueError("비교할 변경이 없습니다.")
    with args.index.open("x", encoding="utf-8") as out:
        json.dump(info, out, ensure_ascii=False, indent=2)
    print(info.get("subject", info["project"]), info["head"])
    for path, f in files.items():
        count = "binary" if f["plus"] is None else f"+{f['plus']} -{f['minus']}"
        print(f["status"], path, count)
    if not files:
        print("Explore ·", info["repo"])


def text(value, label):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{label}에 글을 입력하세요.")
    return value.strip()


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError(f"필수 필드 {', '.join(required)} / 선택 필드 {', '.join(optional)}")


def location(value):
    m = re.fullmatch(r"(.+):([1-9]\d*)(?:-([1-9]\d*))?", text(value, "위치"))
    path = m[1] if m else ""
    old = path.endswith(":old") and not path.startswith("./")
    path = path.removesuffix(":old") if old else path.removeprefix("./")
    if not m or any(p in ("", ".", "..") for p in path.split("/")):
        raise ValueError(f"위치를 확인하세요. {value} (경로:시작-끝 또는 경로:old:시작-끝)")
    return dict(path=path, side="old" if old else "new", start=int(m[2]), end=int(m[3] or m[2]))



def block_index(value, refs, label):
    if type(value) is not int or not 1 <= value <= len(refs):
        raise ValueError(f"{label}에 1부터 {len(refs)}까지의 블록 번호를 넣으세요.")
    return value - 1


def comparison(value, refs, label, condition="title"):
    fields(value, [condition, "before", "after"])
    figure = {condition: text(value[condition], f"{label}.{condition}")}
    labels = {"old": "변경 전", "new": "변경 후"}
    for field, side, syntax in (("before", "old", "path:old:줄"), ("after", "new", "path:줄")):
        name = f"{label}.{field}"
        pair = value[field]
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{name}에 설명과 블록 번호를 넣으세요.")
        index = block_index(pair[1], refs, name)
        actual = refs[index]["side"]
        if actual != side:
            raise ValueError(
                f"{name}가 {index + 1}번 블록({labels[actual]} 판)을 가리킵니다. "
                f"{field}에는 {syntax} 형식의 {labels[side]} 블록이 필요합니다."
            )
        figure[field] = dict(label=text(pair[0], name), index=index)
    return figure


def items(value, label, minimum=1):
    if not isinstance(value, list) or len(value) < minimum:
        raise ValueError(f"{label}에 항목을 {minimum}개 이상 넣으세요.")
    return value


def tree_nodes(value, refs, label):
    nodes = []
    for node in items(value, label):
        fields(node, ["label"], ["block", "children"])
        result = dict(label=text(node["label"], label))
        if "block" in node:
            result["index"] = block_index(node["block"], refs, label)
        if "children" in node:
            result["children"] = tree_nodes(node["children"], refs, label)
        nodes.append(result)
    return nodes


def patterns(value, refs, label):
    result = []
    for pattern in items(value, label):
        fields(pattern, ["label", "example", "blocks"])
        indices = [block_index(number, refs, label) for number in items(pattern["blocks"], label, 2)]
        if len(set(indices)) != len(indices) or any("pattern" in refs[index] for index in indices):
            raise ValueError(f"{label}의 각 블록은 한 번만 지정하세요.")
        for index in indices:
            refs[index]["pattern"] = len(result)
        result.append(dict(label=text(pattern["label"], label), example=text(pattern["example"], label),
                           indices=indices))
    return result


def parse(spec, diff):
    legacy = isinstance(spec, dict) and "steps" in spec
    sequence = "steps" if legacy else "chapters"
    fields(spec, ["title", sequence], ["overview", "omit"] if diff else ["overview"])
    title = text(spec["title"], "title")
    overview = text(spec["overview"], "overview") if "overview" in spec else ""
    if not isinstance(spec[sequence], list) or not spec[sequence]:
        raise ValueError(f"{sequence}에 장을 하나 이상 넣으세요.")
    steps = []
    group = ""
    locations = set()
    for i, step in enumerate(spec[sequence], 1):
        refs = []
        if legacy:
            fields(step, ["title", "text", "at"], ["chapter", "also", "check", "cue"])
            if "chapter" in step:
                group = text(step["chapter"], "chapter")
            extra = step.get("also", [])
            if not isinstance(extra, list):
                raise ValueError(f"{i}장 also는 위치 배열입니다.")
            refs = [location(v) for v in [step["at"], *extra]]
        else:
            fields(step, ["title", "text", "blocks"], ["check", "cue", "figure", "ids",
                                                      "examples", "tree", "patterns"])
            if not isinstance(step["blocks"], list) or not step["blocks"]:
                raise ValueError(f"{i}장 blocks에 설명할 코드를 넣으세요.")
            ids = step.get("ids", [f"read-{i}-{j+1}" for j in range(len(step["blocks"]))])
            if not isinstance(ids, list) or len(ids) != len(step["blocks"]):
                raise ValueError(f"{i}장 ids는 blocks와 같은 길이의 배열이어야 합니다.")
            for j, entry in enumerate(step["blocks"], 1):
                if not isinstance(entry, list) or len(entry) not in (2, 3):
                    raise ValueError(f"{i}장 {j}번에 위치와 설명을 순서대로 넣으세요.")
                anchor = ids[j-1]
                if (not isinstance(anchor, str) or not re.fullmatch(r"read-[1-9][0-9]*-[1-9][0-9]*", anchor)
                        or anchor in locations):
                    raise ValueError(f"{i}장 {j}번의 피드백 ID가 잘못됐거나 중복됩니다.")
                locations.add(anchor)
                ref = location(entry[0])
                if "ids" in step:
                    ref["id"] = anchor
                ref["note"] = text(entry[1], f"{i}장 {j}번 설명")
                if len(entry) == 3:
                    ref["cue"] = text(entry[2], f"{i}장 {j}번 그림 문구")
                refs.append(ref)
        if not diff and any(key in step for key in ("figure", "examples", "patterns")):
            raise ValueError(f"{i}장 figure, examples, patterns는 Diff에서 사용하세요.")
        chapter = dict(title=text(step["title"], "title"), text=text(step["text"], "text"),
                       check=text(step["check"], "check") if "check" in step else "",
                       cue=text(step["cue"], "cue") if "cue" in step else "",
                       figure=comparison(step["figure"], refs, f"{i}장 figure") if "figure" in step else None,
                       chapter=group, refs=refs)
        if "examples" in step:
            chapter["examples"] = [
                comparison(row, refs, f"{i}장 examples {j}행", "input")
                for j, row in enumerate(items(step["examples"], f"{i}장 examples"), 1)
            ]
        if "tree" in step:
            chapter["tree"] = tree_nodes(step["tree"], refs, f"{i}장 tree")
        if "patterns" in step:
            chapter["patterns"] = patterns(step["patterns"], refs, f"{i}장 patterns")
        steps.append(chapter)
    return title, steps, overview


def context(path):
    return dict(path=path, oldPath=path, status="=")


def read_batches(paths, merge_ranges):
    grouped = {}
    for arg in paths:
        ref = location(arg) if re.search(r":\d+(-\d+)?$", arg) else None
        path = ref["path"] if ref else arg
        if merge_ranges:
            grouped.setdefault(path, []).append((arg, ref))
        else:
            yield path, [(arg, ref)]
    yield from grouped.items()


def mark_omissions(items, files, refs):
    if not isinstance(items, list):
        raise ValueError("omit에 제외할 파일과 사유를 배열로 넣으세요.")
    for item in items:
        fields(item, ["path", "reason"])
        path = item["path"]
        if not isinstance(path, str) or path not in files or not (files[path]["plus"] or files[path]["minus"]):
            raise ValueError(f"omit에는 변경 줄이 있는 파일의 경로를 넣으세요. {path}")
        if path in refs or "reason" in files[path]:
            raise ValueError(f"omit에 이미 인용하거나 제외한 파일이 있습니다. {path}")
        files[path]["reason"] = "원고에서 제외 · " + text(item["reason"], "omit.reason")


def missing_ranges(path, view):
    missing = []
    # Either side of a replacement shows both lines. Prefer the new location.
    ranges = []
    for i, (old, new) in enumerate(view.bands):
        if i in view.context or i in view.visible:
            continue
        side, line = ("", new) if new else (":old", old)
        if ranges and ranges[-1][0] == side and ranges[-1][2] + 1 == line:
            ranges[-1][2] = line
        else:
            ranges.append([side, line, line])
    for side, start, end in ranges:
        suffix = f"-{end}" if end != start else ""
        prefix = "./" if not side and path.endswith(":old") else ""
        missing.append(f"{prefix}{path}{side}:{start}{suffix}")
    return missing


def collect(info, spec, prepare=None):
    title, steps, overview = parse(spec, bool(info["base"]))
    files = changes(info)
    refs = {}
    for i, step in enumerate(steps, 1):
        for ref in step["refs"]:
            refs.setdefault(ref["path"], []).append((i, ref))

    mark_omissions(spec.get("omit", []), files, refs)
    remaining = 1_500_000
    loaded = {}
    missing = []
    for path, entries in refs.items():
        file = files.setdefault(path, context(path))
        try:
            left, right, comparisons = source(info, file, both_views=True)
            for i, ref in entries:
                limit = len(right if ref["side"] == "new" else left)
                if not ref["start"] <= ref["end"] <= limit:
                    raise ValueError(f"{i}장 {ref['side']} 원본은 {limit}줄입니다.")
            citations = [ref for _, ref in entries]
            views = [excerpt(pairs, citations, plain=file["status"] == "=") for pairs in comparisons]
            if file["status"] != "=":
                # Ignoring whitespace can move a real change outside the original window.
                missing.extend(dict.fromkeys(loc for view in views for loc in missing_ranges(path, view)))
            remaining -= excerpt_bytes(left, right, views)
            if remaining < 0:
                raise ValueError("인용한 코드와 주변 줄의 합계가 용량 한도 1,500,000바이트를 넘습니다.")
            loaded[path] = prepare(file, left, right, views) if prepare else None
        except ValueError as exc:
            raise ValueError(f"{path} · {exc}") from exc
    for path, file in files.items():
        if path in refs or "reason" in file or not (file["plus"] or file["minus"]):
            continue
        try:
            _, _, (pairs,) = source(info, file)
        except Unquotable as exc:
            file["reason"] = str(exc)
            continue
        missing.extend(missing_ranges(path, excerpt(pairs, [])))
    if missing:
        raise ValueError("다음 변경 구간을 원고에 추가하세요.\n" + "\n".join(missing))
    return title, steps, files, loaded, overview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("map", "read", "check", "build", "register"):
        p = sub.add_parser(name)
        p.add_argument("index", type=Path)
        if name == "map":
            p.add_argument("--repo")
            p.add_argument("--head")
            group = p.add_mutually_exclusive_group()
            for flag in ("--base", "--commit", "--pr"):
                group.add_argument(flag)
        elif name == "read":
            p.add_argument("paths", nargs="+")
            p.add_argument("--all", action="store_true")
            p.add_argument("--context", type=int, default=0, choices=range(51), metavar="0..50")
            p.add_argument("--merge-ranges", action="store_true",
                           help="같은 파일의 요청 범위를 모아 겹치는 행을 한 번만 표시")
        else:
            p.add_argument("story", type=Path)
            if name in ("build", "register"):
                p.add_argument("output", type=Path)
            if name == "build":
                p.add_argument("--replace", action="store_true", help="기존 HTML 파일을 새 빌드로 교체")
                variants = p.add_mutually_exclusive_group()
                p.set_defaults(variant="local")
                variants.add_argument("--share", dest="variant", action="store_const", const="share",
                                      help="피드백과 로컬 원고 경로를 뺀 HTML")
                variants.add_argument("--gallery", dest="variant", action="store_const", const="gallery",
                                      help="원고 경로를 뺀 피드백용 Page")
            if name == "register":
                target = p.add_mutually_exclusive_group(required=True)
                target.add_argument("--source", help="최초 등록 시 tk-artifacts capture-source 결과")
                target.add_argument("--update", nargs=2, metavar=("ID", "REVISION"),
                                    help="피드백을 받은 기존 투어의 묶음 ID와 리비전")
                p.add_argument("--review-status", required=True, choices=("pass", "unverifiable"))
                p.add_argument("--review-reason")
    args = parser.parse_args()
    if args.command == "map":
        return index(args)
    info = read(args.index)
    for key in ("base", "head"):
        sha = info[key]
        if key == "base" and sha is None:
            continue
        if not re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", sha) or commit(info["repo"], sha) != sha:
            raise ValueError("색인의 커밋이 일치하지 않습니다.")
    if args.command == "read":
        files = changes(info)
        for path, requests in read_batches(args.paths, args.merge_ranges):
            file = files.get(path, context(path))
            left, right, (pairs,) = source(info, file)
            print(path)
            for arg, ref in requests:
                if ref and not ref["start"] <= ref["end"] <= len(right if ref["side"] == "new" else left):
                    if file["status"] == "=":
                        bounds = f"원본은 {len(right)}줄입니다."
                        if right and ref["side"] == "old":
                            bounds += " :old:를 빼고 범위를 지정하세요."
                    else:
                        bounds = f"변경 전 {len(left)}줄, 변경 후 {len(right)}줄입니다."
                    raise ValueError(f"{arg} · {bounds}")
            def selected(ref, a, b):
                if ref:
                    line = a if ref["side"] == "old" else b
                    return line and ref["start"] <= line <= ref["end"]
                return args.all or not a or not b
            indices = set()
            for i, pair in enumerate(pairs):
                if any(selected(ref, *pair) for _, ref in requests):
                    indices.update(range(i-args.context, i+args.context+1))
            for i, (a, b) in enumerate(pairs):
                if i in indices:
                    print(f"{a or '':>5} {b or '':>5} ", right[b-1] if b else left[a-1])
        return
    prepare = None
    if args.command != "check":
        from render import prepare_file, render, write_html
        prepare = prepare_file
    data = collect(info, read(args.story), prepare)
    log = sys.stderr if args.command == "register" else sys.stdout
    print(f"{len(data[1])}장 · 참조 파일 {len(data[3])}개", file=log)
    for path, file in data[2].items():
        if "reason" in file:
            print(f"{path} · 개요에만 표시 · {file['reason']}", file=log)
    if args.command == "check":
        for i, step in enumerate(data[1], 1):
            for j, ref in enumerate(step["refs"], 1):
                for paragraph in re.split(r"\n\s*\n", ref.get("note", "")):
                    if paragraph.startswith("예:") and not re.search(r"`[^`]+`|[0-9→]", paragraph[2:]):
                        print(f"경고 · {i}장 {j}번 블록 · 예시에 구체적인 입력과 결과가 있는지 확인하세요.",
                              file=sys.stderr)
        return
    output = args.output.absolute()
    if output.suffix != ".html":
        raise ValueError("출력 파일 확장자는 .html이어야 합니다.")
    if args.command == "build":
        write_html(output, render(info, *data, args.story, args.variant), replace=args.replace)
        return
    variants = [(output, "local"), (output.with_name("gallery.html"), "gallery"),
                (output.with_name("share.html"), "share")]
    for path, variant in variants:
        if path.is_symlink() or path.read_bytes() != render(info, *data, args.story, variant).encode():
            raise ValueError(f"{path} 파일이 현재 원고와 다릅니다. 새 묶음에 다시 생성하고 검증하세요.")
    library = Path(__file__).resolve().parents[2] / "tk-artifacts"
    if not re.search(r"^name: tk-artifacts$", (library / "SKILL.md").read_text(encoding="utf-8"), re.M):
        raise ValueError("같은 설치 위치의 tk-artifacts를 확인하세요.")
    if args.update:
        ident, revision = args.update
        check_update(library, ident, info)
        target = ["--id", ident, "--update-revision", revision]
    else:
        target = ["--id", "explanations/" + output.parent.name, "--source", args.source]
    cmd = [sys.executable, "-B", library / "scripts/artifact_library.py", "register",
           *target, "--title", data[0],
           "--project", info["project"], "--from-dir", output.parent,
           "--entry", output.name, "--primary", "gallery.html", "--export", "share.html",
           "--review-status", args.review_status,
           "--tag", "tk-code-tour", "--tag", "diff" if info["base"] else "explore"]
    if args.review_reason:
        cmd.extend(["--review-reason", args.review_reason])
    result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, encoding="utf-8")
    print(result.stdout, end="")
    if not json.loads(result.stdout).get("open_artifacts", {}).get("view_url"):
        raise ValueError("로컬 기록은 저장했지만 Page 등록에 실패했습니다. 등록 결과를 확인하세요.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"tour: {exc}")
