"""Prepare safe, line-addressable data and delegate delivery to tk-explain."""
from base64 import b64encode
import gzip
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys

from sources import blob, git

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SHARED = ROOT.parent / "tk-explain"
if not re.search(r"^name: tk-explain$", (SHARED / "SKILL.md").read_text(encoding="utf-8"), re.M):
    raise ValueError("같은 설치 위치의 tk-explain을 확인하세요.")
sys.path.insert(0, str(SHARED / "references/html/scripts"))
from add_feedback_studio import inject, safe_input
from check_page import static_check
from html_controls import write_html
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


def render(info, title, steps, files, loaded, overview, story, variant):
    for path, (left, right, pairs) in loaded.items():
        file = files[path]
        old = colored(left, file["oldPath"])
        new = colored(right, path)
        file["rows"] = [[a, b, new[b-1] if b else old[a-1]] for a, b in pairs]
    public = {k: v for k, v in info.items() if k != "repo"}
    identity = [public["project"], info["base"], info["head"], title, overview, steps, list(files)]
    review_id = sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    data = dict(meta=public, overview=overview, reviewId=review_id, steps=steps,
                files=list(files.values()), notices=notices(info))
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    fallback = "".join(f'<h2>{escape(step["title"])}</h2><p>{escape(step["text"])}</p>'
                       for step in steps)
    js = (ASSETS / "tour.js").read_text(encoding="utf-8")
    for module in ("code", "reader"):
        js = js.replace(f"/* {module}.js */", (ASSETS / f"{module}.js").read_text(encoding="utf-8"))
    values = dict(title=escape(title), narrative='<p>' + escape(overview) + '</p>' + fallback,
                  payload=b64encode(gzip.compress(raw, mtime=0)).decode(),
                  css=(ASSETS / "tour.css").read_text(encoding="utf-8"),
                  js=js)
    template = (ASSETS / "tour.html").read_text(encoding="utf-8")
    page = re.sub(r"@@(\w+)@@", lambda m: values[m[1]], template)
    if variant == "share":
        page = page.replace('id="note"', 'id="note" hidden')
        result = inject(page, feedback=False)
    else:
        result = inject(page, owner="tk-code-tour", source=safe_input(story) if variant == "local" else None)
    errors = static_check(result, profile="gallery", require_studio=variant != "share")
    if errors:
        raise ValueError(", ".join(errors))
    return result
