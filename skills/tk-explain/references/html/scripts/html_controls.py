"""Shared offline HTML controls and explicit replacement of owned delivery files."""
from base64 import b64encode
from pathlib import Path
from html import escape
from html.parser import HTMLParser
import hashlib
import json
import os
import re
import tempfile
from urllib.parse import unquote, urlsplit

WRITING = Path(__file__).resolve().parent.parent
STUDIO_MARK = "<!-- feedback-studio -->"
DOWNLOAD_ICON = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
                 'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                 'stroke-linejoin="round" aria-hidden="true">'
                 '<path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/></svg>')


def llm_label(record):
    if "llm" not in record:
        return ""
    llm = record["llm"]
    if (not isinstance(llm, dict) or set(llm) != {"model", "effort"}
            or not all(isinstance(value, str) and value.strip() for value in llm.values())):
        raise ValueError("llm requires nonempty model and effort strings")
    return escape(f'LLM 모델: {llm["model"]} / 추론 강도: {llm["effort"]}')


def external_link(tag, attrs):
    """Web destinations include other pages on the local artifact host."""
    if tag not in ("a", "area") or "download" in attrs:
        return False
    href = (attrs.get("href") or attrs.get("xlink:href") or "").strip()
    if not href or href.startswith(("#", "?")):
        return False
    return not re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.lower().startswith(("http:", "https:"))


def safe_link(attrs):
    rel = (attrs.get("rel") or "").lower().split()
    return (attrs.get("target") == "_blank" and "opener" not in rel
            and {"noopener", "noreferrer"}.issubset(rel))


def new_tab_tag(tag, attrs, original):
    # Preserve link labels, unrelated attributes and existing rel tokens.
    rel = [t for t in (attrs.get("rel") or "").split()
           if t.lower() not in ("opener", "noopener", "noreferrer")]
    attrs.update(target="_blank", rel=" ".join([*rel, "noopener", "noreferrer"]))
    fields = "".join(f' {k}="{escape(v, quote=True)}"' if v is not None else f" {k}"
                     for k, v in attrs.items())
    return f"<{tag}{fields}" + (" />" if original.endswith("/>") else ">")


class DeliveryShell(HTMLParser):
    # Older HTMLParser versions report tags inside text-only elements as real markup.
    if not hasattr(HTMLParser, "RCDATA_CONTENT_ELEMENTS"):
        CDATA_CONTENT_ELEMENTS = HTMLParser.CDATA_CONTENT_ELEMENTS + ("title", "textarea", "xmp", "iframe", "noembed", "noframes")

    def __init__(self, page):
        super().__init__()
        self.count = self.studio = self.template_depth = 0
        self.body_end = self.head_start = self.body_start = None
        self.report = self.download = False
        self.component_start = None
        self.component_spans = []
        self.link_edits = []
        self.html_tags = []
        self.line_offsets = [0, *(match.end() for match in re.finditer("\\n", page))]
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        if tag == "html":
            self.html_tags.append((self.absolute_offset(), self.get_starttag_text()))
        attrs = dict(attrs)
        if external_link(tag, attrs) and not safe_link(attrs):
            start = self.absolute_offset()
            original = self.get_starttag_text()
            self.link_edits.append((start, start + len(original), new_tab_tag(tag, attrs, original)))
        if "data-ht-download" in attrs:
            self.download = True
        if tag == "html" and "data-tk-report" in attrs:
            self.report = True
        if tag == "head" and self.head_start is None:
            self.head_start = self.absolute_offset() + len(self.get_starttag_text())
        if tag == "body" and self.body_start is None:
            self.body_start = self.absolute_offset() + len(self.get_starttag_text())
        if tag == "style" and "data-tk-components" in attrs:
            self.component_start = self.absolute_offset()
        if tag == "div" and "data-tk-delivery-shell" in attrs:
            self.count += 1

    def handle_endtag(self, tag):
        if tag == "template":
            self.template_depth = max(0, self.template_depth - 1)
        if not self.template_depth and tag == "style" and self.component_start is not None:
            self.component_spans.append((self.component_start, self.absolute_offset()))
            self.component_start = None
        if not self.template_depth and tag == "body" and self.body_end is None:
            self.body_end = self.absolute_offset()

    def absolute_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def handle_comment(self, comment):
        if not self.template_depth and comment.strip() == "feedback-studio":
            self.studio += 1


def apply_edits(page, edits):
    chunks = []
    cursor = 0
    for start, end, text in sorted(edits):
        chunks.extend((page[cursor:start], text))
        cursor = end
    chunks.append(page[cursor:])
    return "".join(chunks)


def normalize_links(page):
    """Apply the same policy to standalone reports, including raw figures."""
    return apply_edits(page, DeliveryShell(page).link_edits)


def has_delivery_shell(page):
    parser = DeliveryShell(page)
    return parser.count == 1 and parser.studio == 1


_MEDIA_TYPES = {
    ".mp4": "video/mp4", ".webm": "video/webm", ".vtt": "text/vtt",
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg",
    ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".gif": "image/gif", ".svg": "image/svg+xml",
    ".avif": "image/avif",
}


def media_data_url(path):
    path = Path(path).absolute()
    mime = _MEDIA_TYPES.get(path.suffix.lower())
    if not mime or path.resolve() != path or not path.is_file():
        raise ValueError(f"expected a supported nonsymlink media file: {path}")
    data = path.read_bytes()
    if not data:
        raise ValueError(f"empty media file: {path}")
    return f"data:{mime};base64," + b64encode(data).decode("ascii")


def embed_local_media(page, root, share=True):
    """Embed local media declared in markup while keeping the editable source intact.

    With share, a file that both a player and its download link use is stored once in the
    tk-offline-media map that media-playback.js reads.
    """
    root = Path(root).resolve(strict=True)
    offsets = [0, *(match.end() for match in re.finditer("\n", page))]
    edits = []
    cache = {}
    shared = {}
    if share and not re.search(r'\bid=["\']tk-offline-media["\']', page):
        class Uses(HTMLParser):
            def handle_starttag(self, tag, fields):
                attrs = dict(fields)
                value = attrs.get("data-media-src") if tag in ("video", "audio") else (
                    attrs.get("href") if tag == "a" and "download" in attrs and "data-media-download" in attrs else None)
                if value and _MEDIA_TYPES.get(Path(value).suffix.lower(), "").startswith(("video/", "audio/")):
                    shared[value] = shared.get(value, 0) + 1

        uses = Uses()
        uses.feed(page)
        uses.close()
        shared = {value: f"#tk-media-{number}" for number, value in
                  enumerate((value for value, count in shared.items() if count > 1), 1)}
    payloads = {}

    class Media(HTMLParser):
        def handle_starttag(self, tag, fields):
            attrs = dict(fields)
            names = {"img": ("src",), "video": ("src", "poster", "data-media-src"),
                     "source": ("src",), "track": ("src",), "audio": ("src", "data-media-src")}.get(tag, ())
            if tag == "a" and "download" in attrs and attrs.get("href"):
                if Path(urlsplit(attrs["href"]).path).suffix.lower() in _MEDIA_TYPES:
                    names = ("href",)
            changed = False
            for name in names:
                value = attrs.get(name)
                if not value:
                    continue
                url = urlsplit(value)
                if (url.scheme and url.scheme != "file") or url.netloc or not url.path:
                    continue
                relative = Path(unquote(url.path))
                if relative.is_absolute() or ".." in relative.parts or url.scheme == "file":
                    raise ValueError(f"media must be relative to the source HTML: {value}")
                path = root / relative
                if path not in cache:
                    cache[path] = media_data_url(path)
                if value in shared and (name == "data-media-src" or "data-media-download" in attrs):
                    attrs[name] = shared[value]
                    payloads[shared[value]] = cache[path]
                else:
                    attrs[name] = cache[path] + ("#" + url.fragment if url.fragment else "")
                changed = True
            if changed:
                line, column = self.getpos()
                start = offsets[line - 1] + column
                original = self.get_starttag_text()
                fields = "".join(f' {key}="{escape(value, quote=True)}"' if value is not None else f" {key}"
                                 for key, value in attrs.items())
                edits.append((start, start + len(original),
                              f"<{tag}{fields}" + (" />" if original.endswith("/>") else ">")))

    parser = Media()
    parser.feed(page)
    parser.close()
    if payloads:
        end = DeliveryShell(page).body_end
        if end is None:
            raise ValueError("page has no closing body tag")
        block = json.dumps(payloads, ensure_ascii=False).replace("<", "\\u003c")
        edits.append((end, end, f'<script id="tk-offline-media" type="application/json">{block}</script>'))
    return apply_edits(page, edits)


def video_download(url, filename, label, attributes=""):
    return (f'<a {attributes} href="{escape(url, quote=True)}" download="{escape(filename, quote=True)}" '
            f'aria-label="{escape(label, quote=True)}" title="{escape(label, quote=True)}">'
            f'{DOWNLOAD_ICON}</a>')


def result_actions(filename, payload=None):
    """Expose one public payload through copy and download controls."""
    data = "" if payload is None else ('<script type="application/json">'
        + json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c") + '</script>')
    return (f'<div data-tk-result-actions="{escape(filename, quote=True)}" data-tk-ui="toolbar">'
            '<button type="button" data-result-copy data-tk-ui="button">결과 복사</button>'
            '<button type="button" data-result-download data-tk-ui="button">결과 다운로드</button>'
            '<p data-result-status role="status"></p>' + data + '</div>')


def result_actions_script():
    script = (WRITING / "assets/result-actions.js").read_text(encoding="utf-8")
    if "</script" in script.lower():
        raise ValueError("invalid result actions script")
    return '<script data-tk-result-script>' + script + '</script>'


def assemble_delivery_shell(page, *, owner=None, source=None, theme=None, extra="", version_source=None, feedback=True):
    """Compose the common controls with a full content document before delivery."""
    parser = DeliveryShell(page)
    if parser.count or parser.studio:
        raise ValueError("page already contains a feedback studio; use the original HTML")
    end = parser.body_end
    if end is None:
        raise ValueError("delivery content requires a closing body tag")
    shared_theme = "" if "<!-- tk-writing:shared-theme -->" in page else theme_assets()
    if not shared_theme and "window.__tigerkitLinks" not in page:
        # Reports built before external links were part of the shared controls.
        shared_theme = theme_assets(links_only=True)
    base = '<style>:where(body){color:CanvasText}</style>\n'
    playback = (WRITING / "assets/media-playback.js").read_text(encoding="utf-8")
    controls = (WRITING / "assets/html-delivery-shell.html").read_text(encoding="utf-8")
    reader_css = (WRITING / "assets/reader-controls.css").read_text(encoding="utf-8")
    reader = (WRITING / "assets/reader-controls.js").read_text(encoding="utf-8")
    if not parser.download:
        reader = re.sub(r"// tk-dock-download:start.*?// tk-dock-download:end", "", reader, flags=re.S)
    def scripts(*sources):
        if any("</script" in script.lower() for script in sources):
            raise ValueError("invalid shared delivery script")
        return "\n<script>\n" + "\n</script>\n<script>\n".join(sources) + "\n</script>\n"

    annotations = ""
    if feedback:
        version = hashlib.sha256((version_source if version_source is not None else page).encode("utf-8")).hexdigest()[:12]
        context = json.dumps({"owner": owner, "source": source}, ensure_ascii=False).replace("<", "\\u003c")
        studio = (WRITING / "scripts/feedback-studio.js").read_text(encoding="utf-8")
        studio = studio.replace("__FS_PAGE_VERSION__", version).replace("__FS_CONTEXT__", context)
        editor = (WRITING / "scripts/feedback-editor.js").read_text(encoding="utf-8")
        annotations = STUDIO_MARK + scripts(editor, studio) + "<!-- /feedback-studio -->"
    else:
        controls = controls.replace("data-tk-delivery-shell>", 'data-tk-delivery-shell="share">')
    shell = base + shared_theme + f"<style>{reader_css}</style>" + controls + extra
    shell += scripts(playback, reader) + annotations
    if "data-tk-result-actions=" in page and "<script data-tk-result-script>" not in page:
        shell += result_actions_script()
    start = parser.head_start or parser.body_start
    if start is None:
        raise ValueError("delivery content requires a head or body tag")
    report_boot = ""
    if parser.report:
        report_boot = """<script>
document.documentElement.setAttribute('data-tk-report-pending', '');
document.addEventListener('DOMContentLoaded', () => {
  // A broken or delayed reader must not leave the original report controls hidden.
  setTimeout(() => document.documentElement.removeAttribute('data-tk-report-pending'), 2500);
}, {once: true});
</script>
"""
    edits = [(begin, page.index(">", close) + 1, "") for begin, close in parser.component_spans]
    edits += parser.link_edits
    edits += [(end, end, shell), (start, start, "\n" + report_boot + component_assets())]
    if theme is not None:
        edits.append(theme_edit(parser, theme))
    return apply_edits(page, edits)


def theme_edit(parser, value):
    if value not in ('system', 'light', 'dark'):
        raise ValueError('invalid default theme')
    if len(parser.html_tags) != 1:
        raise ValueError('an explicit theme requires one html start tag')
    start, original = parser.html_tags[0]
    # Keep unrelated attributes byte-for-byte, including quoted '>' and character references.
    attribute = r"""[ \t\r\n\f]+([^\t\r\n\f />=]+)(?:[ \t\r\n\f]*=[ \t\r\n\f]*(?:"[^"]*"|'[^']*'|[^\t\r\n\f >]+))?"""

    def keep(match):
        return "" if match[1].lower() in ("data-theme", "data-default-theme") else match[0]

    tag = re.sub(attribute, keep, original[:-1])
    initial = '' if value == 'system' else f' data-theme="{value}"'
    return start, start + len(original), f'{tag} data-default-theme="{value}"{initial}>'


def theme_default(page, value):
    if value is None:
        return page
    return apply_edits(page, [theme_edit(DeliveryShell(page), value)])


def download_button():
    return '<button type="button" data-ht-download data-tk-ui="button" data-tk-variant="icon" aria-label="다운로드" hidden>다운로드</button><span data-ht-export-status role="status" hidden></span>'


def export_script():
    script = (WRITING / "assets/html-theme.js").read_text(encoding="utf-8")
    start, end = "// tk-export:start", "// tk-export:end"
    if script.count(start) != 1 or script.count(end) != 1:
        raise ValueError("invalid export script boundaries")
    return script.split(start, 1)[1].split(end, 1)[0]


def component_assets():
    css = (WRITING / "assets/artifact-components.css").read_text(encoding="utf-8")
    return f"<style data-tk-components>{css}</style>\n"


def theme_assets(*, links_only=False):
    assets = Path(__file__).resolve().parent.parent / "assets"
    def section(name, start, end):
        text = (assets / name).read_text(encoding="utf-8")
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"invalid shared theme boundaries: {name}")
        return text.split(start, 1)[1].split(end, 1)[0]
    css = section("html-theme.css", "/* theme-control:start */", "/* theme-control:end */")
    js = section("html-theme.js", "// theme-control:start", "// theme-control:end")
    if links_only:
        js = js.split("// link-policy:start", 1)[1]
        css = css.split("/* link-policy:start */", 1)[1]
    return f"<style>{css}</style>\n<script>{js}</script>\n"


def write_html(path, text, replace=False):
    """Default exclusive creation; --replace only replaces a regular nonsymlink file."""
    path = Path(path).absolute()
    if path.resolve() != path or not path.parent.is_dir():
        raise ValueError("output must have a nonsymlink existing parent")
    if not replace or not path.exists():
        with path.open("x", encoding="utf-8") as stream:
            stream.write(text)
        return
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("replacement requires a regular singly linked owned file")
    before = path.stat()
    fd, temporary = tempfile.mkstemp(prefix=".html-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        current = path.lstat()
        if (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_size) != (current.st_dev, current.st_ino, current.st_mtime_ns, current.st_size):
            raise ValueError("output changed during replacement; preserved")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
