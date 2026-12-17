"""Prepare safe, line-addressable data and delegate delivery to tk-explain."""
from base64 import b64encode
from copy import deepcopy
import gzip
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote

from sources import blob, git, github_link, test_path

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


def excerpt_rows(view, left, right, old, new):
    rows = {}
    for i in sorted(view.visible):
        a, b = view.bands[i]
        if i in view.context:
            row = [a, b, new[b-1]]
            if left[a-1] != right[b-1]:
                row.append(old[a-1])
            rows[i] = [row]
        else:
            rows[i] = [[a, None, old[a-1]] if a else None, [None, b, new[b-1]] if b else None]
    return dict(rows=rows, bandCount=len(view.bands))


def prepare_file(file, left, right, views):
    old = colored(left, file["oldPath"])
    new = colored(right, file["path"])
    main = views[0]
    # Registration compares rebuilt HTML byte-for-byte, including JSON key order.
    result = dict(file, **excerpt_rows(main, left, right, old, new),
                  lineCount=len(right), test=test_path(file["path"]))
    if len(views) > 1:
        alternate = views[1]
        result["compact"] = excerpt_rows(alternate, left, right, old, new)
        for block, other in zip(main.blocks, alternate.blocks):
            block["compact"] = {k: other[k] for k in ("windows", "plain")}
    return result, main.blocks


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
    blocks = {path: iter(parts) for path, (_, parts) in loaded.items()}
    for step in annotated:
        for ref in step["refs"]:
            if pr_repo:
                ref["sourceUrl"] = source_url(pr_repo, info, files[ref["path"]], ref)
            ref.update(next(blocks[ref["path"]]))
    changed = [f for f in files.values() if f["status"] != "="]
    totals = {key: sum(f.get(key) or 0 for f in changed) for key in ("plus", "minus")}
    totals["count"] = len(changed)
    file_changes = [f for f in changed if "reason" in f or not (f["plus"] or f["minus"])]
    data = dict(meta=public, fileChanges=file_changes, overview=overview, reviewId=review_id, steps=annotated, totals=totals,
                files=[file for file, _ in loaded.values()],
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
