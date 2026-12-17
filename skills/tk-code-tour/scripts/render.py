"""Prepare safe, line-addressable data and delegate delivery to tk-explain."""
from base64 import b64encode
from copy import deepcopy
from itertools import groupby, zip_longest
import gzip
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote

from sources import blob, git, github_link, source, test_path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SHARED = ROOT.parent / "tk-explain"
if not re.search(r"^name: tk-explain$", (SHARED / "SKILL.md").read_text(encoding="utf-8"), re.M):
    raise ValueError("같은 설치 위치의 tk-explain을 확인하세요.")
sys.path.insert(0, str(SHARED / "references/html/scripts"))
from add_feedback_studio import inject, safe_input
from check_page import static_check
from deliver_page import share_markup
from html_controls import download_button, export_script, write_html
from package_html import package
from highlight_code import ALIASES, KEYWORDS, tokens


def colored(lines, path):
    ext = Path(path).suffix[1:].lower()
    lang = ALIASES.get(ext, ext)
    if lang not in KEYWORDS:
        return [escape(line, quote=False) for line in lines]
    if len(lines) > 1000:
        return [line for start in range(0, len(lines), 500)
                for line in colored(lines[start:start+500], path)]
    pieces = []
    parts = tokens("\n".join(lines), lang)
    for value, role in parts:
        encoded = escape(value, quote=False)
        if role and role != "punctuation":
            encoded = "\n".join(f'<span class="{role}">{part}</span>' if part else ""
                                for part in encoded.split("\n"))
        pieces.append(encoded)
    return "".join(pieces).split("\n")


def notices(info):
    repo = info["repo"]
    names = git(repo, "ls-tree", "--name-only", "-z", info["head"]).decode().split("\0")
    notices = []
    for path in names:
        if re.fullmatch(r"(LICENSE|COPYING|NOTICE)([.-][\w.-]+)?", path, re.I):
            try:
                _, lines = blob(repo, info["head"], path)
                notices.append(path + "\n\n" + "\n".join(lines))
            except ValueError:
                print("고지를 직접 확인하세요.", path)
    return "\n\n".join(notices)


def excerpts(file, source, refs):
    """Align replacements before cropping so both layouts show the same evidence."""
    left, right, pairs = source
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

    # A long insertion inside an old range can leave separate visible windows.
    positions = [{pair[side]: i for i, pair in enumerate(bands) if pair[side]} for side in (0, 1)]
    visible = set()
    for ref in refs:
        index = positions[ref["side"] == "new"]
        windows = []
        for line in range(ref["start"], ref["end"] + 1):
            center = index[line]
            start, stop = max(0, center - 3), min(len(bands), center + 4)
            if windows and start <= windows[-1][1]:
                windows[-1][1] = stop
            else:
                windows.append([start, stop])
        ref["windows"] = windows
        ref["plain"] = file["status"] == "=" or all(
            i in context for start, stop in windows for i in range(start, stop)
        )
        for start, stop in windows:
            visible.update(range(start, stop))

    old = colored(left, file["oldPath"])
    new = colored(right, file["path"])
    rows = {}
    for i in sorted(visible):
        a, b = bands[i]
        if i in context:
            row = [a, b, new[b-1]]
            if left[a-1] != right[b-1]:
                row.append(old[a-1])
            rows[i] = [row]
        else:
            rows[i] = [[a, None, old[a-1]] if a else None, [None, b, new[b-1]] if b else None]
    return dict(file, rows=rows, bandCount=len(bands), lineCount=len(right))


def excerpt_views(info, file, lines, refs):
    result = excerpts(file, lines, refs)
    result["test"] = test_path(file["path"])
    if not file.get("minus") or not file.get("plus"):
        return result
    compact = source(info, file, ignore_space=True)
    if compact[2] != lines[2]:
        filtered = [dict(ref) for ref in refs]
        alternate = excerpts(file, compact, filtered)
        result["compact"] = {k: alternate[k] for k in ("rows", "bandCount")}
        for ref, view in zip(refs, filtered):
            ref["compact"] = {k: view[k] for k in ("windows", "plain")}
    return result


def source_url(repo_url, info, file, ref):
    old = ref["side"] == "old"
    revision = info["base" if old else "head"]
    path = quote(file["oldPath" if old else "path"])
    lines = f"L{ref['start']}"
    if ref["end"] != ref["start"]:
        lines += f"-L{ref['end']}"
    return f"{repo_url}/blob/{revision}/{path}#{lines}"


def render(info, title, steps, files, loaded, overview, story, variant):
    public = {k: v for k, v in info.items() if k != "repo"}
    public["link"] = github_link(info)
    pr_repo = public["link"].rsplit("/pull/", 1)[0] if info.get("pr") else None
    identity = [public["project"], info["base"], info["head"], title, overview, steps, list(files)]
    review_id = sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    annotated = deepcopy(steps)
    refs = {path: [] for path in loaded}
    for step in annotated:
        for ref in step["refs"]:
            refs[ref["path"]].append(ref)
            if pr_repo:
                ref["sourceUrl"] = source_url(pr_repo, info, files[ref["path"]], ref)
    changed = [f for f in files.values() if f["status"] != "="]
    totals = {key: sum(f.get(key) or 0 for f in changed) for key in ("plus", "minus")}
    totals["count"] = len(changed)
    data = dict(meta=public, overview=overview, reviewId=review_id, steps=annotated, totals=totals,
                files=[excerpt_views(info, files[path], lines, refs[path]) for path, lines in loaded.items()],
                notices=notices(info))
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    fallback = "".join(f'<h2>{escape(step["title"])}</h2><p>{escape(step["text"])}</p>'
                       for step in steps)
    js = (ASSETS / "tour.js").read_text(encoding="utf-8")
    for module in ("code", "reader"):
        js = js.replace(f"/* {module}.js */", (ASSETS / f"{module}.js").read_text(encoding="utf-8"))
    summary = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(overview))
    values = dict(title=escape(title), summary=summary, narrative=f"<p>{summary}</p>" + fallback,
                  payload=b64encode(gzip.compress(raw, mtime=0)).decode(),
                  css=(ASSETS / "tour.css").read_text(encoding="utf-8"),
                  download=download_button(), export_js=export_script(), js=js)
    template = (ASSETS / "tour.html").read_text(encoding="utf-8")
    page = re.sub(r"@@(\w+)@@", lambda m: values[m[1]], template)
    # As in deliver_page, a private local download strips the studio. Only
    # gallery and share builds must pass the publication path policy.
    share = inject(page, feedback=False) if variant == "local" else share_markup(page, hosted=False)
    result = share if variant == "share" else inject(
        page, owner="tk-code-tour", source=safe_input(story) if variant == "local" else None)
    # Use the same payload for local, gallery and re-downloaded copies.
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "code-tour.html"
        output.write_text(result, encoding="utf-8")
        for check in (False, True):
            package(tmp, [output.name], output.name, check=check, download_html=share)
        result = output.read_text(encoding="utf-8")
    errors = static_check(result, profile="gallery", require_studio=variant != "share")
    if errors:
        raise ValueError(", ".join(errors))
    return result
