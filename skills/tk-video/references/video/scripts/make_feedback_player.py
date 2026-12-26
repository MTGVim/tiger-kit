#!/usr/bin/env python3
"""Write a video feedback player HTML next to an MP4, from its SRT captions.

Use already compressed, verified share copies. The HTML embeds playback, download, poster and captions.

Usage:
  python3 make_feedback_player.py --video <out.mp4> --captions <out.srt> [--output <out.player.html>] [--title <text>]
  python3 make_feedback_player.py --video <out.nocap.mp4> --captions <out.srt> --caption-style <assembly-receipt.json> ...
  python3 make_feedback_player.py --selftest

Exit codes: 0 written / selftest passed, 2 bad input (missing file, existing output, unparsable SRT).
The player CLI needs PyYAML to validate its installed writing-resource owner; without it, it reruns
itself under uv's offline cache when that has PyYAML.
"""
import argparse
import importlib.util
from pathlib import Path
import hashlib
from html import unescape
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feedback-player-template.html")
TOKEN = "__FEEDBACK_PLAYER_DATA__"

_style_spec = importlib.util.spec_from_file_location("player_caption_style", Path(__file__).with_name("caption_style.py"))
style_module = importlib.util.module_from_spec(_style_spec)
_style_spec.loader.exec_module(style_module)

_TS = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})")


def _ms(stamp):
    m = _TS.fullmatch(stamp.strip())
    if not m:
        raise ValueError(f"bad SRT timestamp: {stamp!r}")
    h, mi, s, ms = (int(x) for x in m.groups())
    if mi >= 60 or s >= 60:
        raise ValueError("SRT minutes and seconds must be below 60")
    return ((h * 60 + mi) * 60 + s) * 1000 + ms


def parse_srt(text, preserve_lines=False, decode_text=False):
    """Return [{start_ms, end_ms, text}] in file order. Multi-line cue text is joined with a space."""
    separator = "\n" if preserve_lines else " "
    cues = []
    blocks = re.split(r"\r?\n\s*\r?\n", text.lstrip("\ufeff").strip())
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        if "-->" not in lines[0]:  # first line is the cue number
            lines = lines[1:]
        if not lines or "-->" not in lines[0]:
            raise ValueError(f"SRT block without timing line: {block[:40]!r}")
        start, end = lines[0].split("-->", 1)
        if not end.split():
            raise ValueError("SRT cue has no end timestamp")
        start_ms, end_ms = _ms(start), _ms(end.split()[0])
        if end_ms < start_ms:
            raise ValueError(f"SRT cue ends before it starts: {lines[0]!r}")
        text = separator.join(line.strip() for line in lines[1:])
        if decode_text:
            text = re.sub(r"&(amp|lt|gt);", lambda match: unescape(match[0]), text)
        text = re.sub("([<&])\u2060", r"\1", text)
        cues.append({"start_ms": start_ms, "end_ms": end_ms, "text": text})
    if not cues:
        raise ValueError("SRT has no cues")
    return cues


def load_controls(root=None):
    collection = Path(__file__).resolve().parents[4]
    artifacts = collection / 'tk-explain'
    root = Path(root or artifacts / 'references/html').resolve()
    identity = collection / 'tk-artifacts/scripts/check_skill_identity.py'
    controls = root / 'scripts/html_controls.py'
    editor_path = root / 'scripts/feedback-editor.js'
    playback = root / 'assets/media-playback.js'
    assets = root / 'assets'
    resources = (controls, editor_path, playback, assets / 'html-theme.css', assets / 'html-theme.js',
                 assets / 'reader-controls.css', assets / 'reader-controls.js', assets / 'html-delivery-shell.html')
    expected = artifacts / 'references/html'
    if root != expected.resolve():
        raise ValueError(f'root mismatch: {root}; expected {expected}')
    for path in (expected, *resources, identity, artifacts / 'SKILL.md'):
        resolved = path.resolve()
        if resolved != path or not resolved.is_relative_to(collection):
            raise ValueError(f'symlinked path escapes package: {path} -> {resolved}')
        if not (resolved.is_dir() if path == expected else resolved.is_file()):
            raise ValueError(f'missing file or directory: {path}; use tk-explain')
    try:
        runpy.run_path(str(identity))['check_identity'](artifacts / 'SKILL.md', 'tk-explain')
    except (KeyError, OSError, ValueError, RuntimeError, SyntaxError, TypeError, ImportError) as error:
        raise ValueError(f'shared HTML owner validation failed: {error}') from None
    spec = importlib.util.spec_from_file_location('tigerkit_html_controls', controls)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    editor = editor_path.read_text(encoding='utf-8')
    return module, '<script>' + editor + '\n' + playback.read_text(encoding='utf-8') + '</script>'


def check_caption_style(style):
    """Validate the fields used by the browser before generating a player."""
    if not isinstance(style, dict):
        raise ValueError("caption style must be a JSON object")
    font, video = style.get("font"), style.get("video")
    if not isinstance(font, dict) or not isinstance(video, dict):
        raise ValueError("caption style requires font and video objects")

    def valid_number(value, minimum, maximum):
        return (type(value) in (int, float) and minimum <= value <= maximum)

    ratios = ("pad", "radius", "line_gap", "box_bottom", "box_top", "box_alpha")
    if style.get("version") == 2:
        ratios += ("pad_y", "center_x")
        breaks = style.get("breaks")
        if breaks is not None and (not isinstance(breaks, dict) or not all(
                isinstance(key, str) and key.isascii() and key.isdecimal()
                and type(value) is int and 0 < value <= 2000 for key, value in breaks.items())):
            raise ValueError("invalid caption line breaks")
    tops = style.get("top_cues_ms")
    if not (
        type(style.get("version")) is int and style["version"] in (1, style_module.VERSION)
        and style.get("style") == "overlay-rounded"
        and font.get("family") == style_module.FONT_NAME
        and font.get("file") == style_module.FONT_FILE
        and font.get("weight") == 400
        and valid_number(font.get("em_per_size"), .5, 1.5)
        and valid_number(style.get("size"), .0001, .5)
        and all(valid_number(style.get(key), 0, 1) for key in ratios)
        and all(isinstance(style.get(key), str) and re.fullmatch(r"[0-9A-Fa-f]{6}", style[key])
                for key in ("box_color", "text_color"))
        and all(type(video.get(key)) is int and 0 < video[key] <= 16384 for key in ("width", "height"))
        and valid_number(style.get("wrap_width"), .0001, video["width"] / video["height"])
        and isinstance(tops, list) and all(valid_number(value, 0, 24 * 60 * 60 * 1000) for value in tops)
    ):
        raise ValueError("invalid overlay-rounded caption style")
    return style


def render(title, video_rel, cues, video_digest='', controls='', poster_rel=None, download='', native_captions=False,
           overlay_style=None, *, playback_url=None, poster_url=None):
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    if html.count(TOKEN) != 1 or html.count('__SHARED_HTML_CONTROLS__') != 1:
        raise ValueError("template must contain the data token exactly once")
    key_src = video_rel + "\n" + video_digest + "\n" + json.dumps(cues, ensure_ascii=False)
    data = {
        "title": title,
        "video": video_rel,
        "video_url": playback_url if playback_url is not None else quote(video_rel, safe="/"),
        "poster_url": poster_url or (quote(poster_rel, safe="/") if poster_rel else None),
        "storage_key": video_rel + ":" + hashlib.sha256(key_src.encode("utf-8")).hexdigest()[:12],
        "cues": cues,
        "native_captions": native_captions,
        "caption_style": overlay_style,
    }
    # "<" escaped so cue text such as "</script>" cannot close the data block
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    replacements = {'__SHARED_HTML_CONTROLS__': controls, TOKEN: payload, '__VIDEO_DOWNLOAD__': download}
    if any(html.count(token) != 1 for token in replacements):
        raise ValueError('template must contain each replacement token exactly once')
    return re.sub('|'.join(map(re.escape, replacements)), lambda match: replacements[match.group()], html)


def write_new(path, text):
    """Create path exclusively; never overwrite an existing file."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)


def safe_input(path, argument="input"):
    path = os.path.abspath(path)
    if os.path.realpath(path) != path or not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise ValueError(f"{argument} must be a nonempty regular nonsymlink file: {path}")
    return path


def safe_output(path):
    path = os.path.abspath(path)
    if os.path.realpath(path) != path or not os.path.isdir(os.path.dirname(path)):
        raise ValueError("output must have an existing nonsymlink parent")
    return path


def rerun_with_cached_yaml():
    """Re-exec once under uv's offline PyYAML cache when this Python lacks it; never downloads."""
    try:
        import yaml  # noqa: F401
        return
    except ImportError:
        pass
    uv = shutil.which("uv")
    if not uv or os.environ.get("TIGERKIT_YAML_RERUN"):
        return
    # uv finds .venv from its cwd, so it starts beside this script and the child returns to the caller's cwd.
    here = Path(__file__).resolve()
    cmd = [uv, "run", "--offline", "--no-config", "--no-project", "--no-python-downloads", "--with", "PyYAML", "python", "-B", "-c"]
    start = 'import os, sys; os.chdir(sys.argv[1]); os.execv(sys.executable, [sys.executable, "-B", *sys.argv[2:]])'
    try:
        if subprocess.run([*cmd, "import yaml"], cwd=here.parent, capture_output=True).returncode:
            return
    except OSError:
        return
    print("INFO PyYAML이 없어 로컬 uv 캐시(--offline)의 PyYAML로 다시 실행합니다.", file=sys.stderr, flush=True)
    cwd = os.getcwd()
    os.chdir(here.parent)
    os.execve(uv, [*cmd, start, cwd, str(here), *sys.argv[1:]], {**os.environ, "TIGERKIT_YAML_RERUN": "1"})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--video")
    ap.add_argument("--download-video", help="verified MP4 to download when playback uses a separate captionless copy")
    ap.add_argument("--captions")
    ap.add_argument("--native-captions", action="store_true", help="Show a toggleable native track on a video without burnt-in captions")
    ap.add_argument("--caption-style", help="assembly receipt or overlay-rounded style JSON for captions on a captionless video")
    ap.add_argument("--poster", help="prepared preview image, relative to the video directory or absolute")
    ap.add_argument("--output", help="default: <video stem>.player.html beside the video")
    ap.add_argument("--title", help="default: video file stem")
    ap.add_argument("--writing-root", help="default: tk-explain/references/html installed beside this skill; no other path is accepted")
    ap.add_argument("--theme", choices=['system', 'light', 'dark'], help="resolved generation default")
    ap.add_argument("--max-html-bytes", type=int, help="optional size limit of the delivery host")
    ap.add_argument("--replace", action="store_true", help="replace an owned existing player delivery file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if argv is None:
        rerun_with_cached_yaml()
    if a.selftest:
        return selftest()
    if a.max_html_bytes is not None and a.max_html_bytes <= 0:
        ap.error("--max-html-bytes must be positive")
    if not a.video:
        ap.error("--video is required")
    if (a.native_captions or a.caption_style) and not a.captions:
        ap.error("--native-captions and --caption-style require --captions")
    if a.native_captions and a.caption_style:
        ap.error("choose --native-captions or --caption-style, not both")
    try:
        video = safe_input(a.video, "--video")
        captions = safe_input(a.captions, "--captions") if a.captions else None
        download_video = safe_input(a.download_video, "--download-video") if a.download_video else video
        if a.download_video and Path(download_video).suffix.lower() != ".mp4":
            raise ValueError("--download-video must be an MP4")
        stem = os.path.splitext(os.path.basename(video))[0]
        out = safe_output(a.output or os.path.join(os.path.dirname(video), stem + ".player.html"))
        if Path(out).suffix.lower() not in {".html", ".htm"}:
            raise ValueError("output must be HTML")
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    if os.path.exists(out) and not a.replace:
        print(f"output exists; use --output to choose another name or --replace for an owned player: {out}", file=sys.stderr)
        return 2
    if out in (video, captions, download_video):
        print("player output cannot replace its playback video, download video or captions", file=sys.stderr)
        return 2
    try:
        poster = None
        poster_path = os.path.join(os.path.dirname(video), a.poster) if a.poster else os.path.splitext(video)[0] + '.poster.jpg'
        if a.poster or os.path.isfile(poster_path):
            poster = safe_input(poster_path, "--poster")
            if Path(poster).suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".svg"}:
                raise ValueError("--poster must be a supported image")
            if poster == out:
                raise ValueError("player output cannot replace its poster")
        if Path(video).suffix.lower() != ".mp4":
            raise ValueError("--video must be an MP4")
        cues = []
        if captions:
            with open(captions, encoding="utf-8") as f:
                cues = parse_srt(f.read(), preserve_lines=a.native_captions or bool(a.caption_style),
                                 decode_text=bool(a.caption_style))
        overlay_style = None
        if a.caption_style:
            with open(safe_input(a.caption_style, "--caption-style"), encoding="utf-8") as f:
                style_data = json.load(f)
            if isinstance(style_data, dict) and "caption_style_spec" in style_data:
                style_data = style_data["caption_style_spec"]
            elif isinstance(style_data, dict) and "presentation" in style_data:
                try:
                    style_data = style_module.from_receipt(style_data)
                except (KeyError, TypeError, AttributeError) as exc:
                    raise ValueError("invalid legacy caption receipt") from exc
            overlay_style = check_caption_style(style_data)
        digest = hashlib.sha256()
        with open(video, 'rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''): digest.update(block)
        shared, controls = load_controls(a.writing_root)
        video_name = Path(video).name
        download_name = Path(download_video).name
        download_url = shared.media_data_url(download_video)
        # Omit the playback payload when it is already present in the download.
        playback_url = "" if download_video == video else shared.media_data_url(video)
        download = shared.video_download(download_url, download_name, "공유용 MP4 내려받기",
                                         'id="downloadVideo" class="download" data-tk-floating-download data-media-download')
        html = render(a.title or stem, video_name, cues, digest.hexdigest()[:12], controls, None, download,
                      a.native_captions, overlay_style,
                      playback_url=playback_url, poster_url=shared.media_data_url(poster) if poster else None)
        html = shared.assemble_delivery_shell(html, owner="tk-video", theme=a.theme)
        size = len(html.encode("utf-8"))
        if a.max_html_bytes is not None and size > a.max_html_bytes:
            raise ValueError(f"HTML is {size} bytes; compress the share copies for the {a.max_html_bytes}-byte limit")
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    try:
        shared.write_html(out, html, a.replace)
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    print(json.dumps({"path": out, "video": video_name, "download_video": download_name, "cues": len(cues), "bytes": size}, ensure_ascii=False))
    return 0


def selftest():
    srt = "\ufeff1\n00:00:00,000 --> 00:00:02,500\n첫 줄\n둘째 줄\n\n2\n00:00:03,000 --> 00:01:02,010\n</script> 포함\n"
    cues = parse_srt(srt)
    assert cues == [
        {"start_ms": 0, "end_ms": 2500, "text": "첫 줄 둘째 줄"},
        {"start_ms": 3000, "end_ms": 62010, "text": "</script> 포함"},
    ], cues
    shared, controls = load_controls()
    def render_example(name):
        download = shared.video_download(quote(name, safe="/"), name.rsplit("/", 1)[-1],
                                         "MP4 내려받기", 'id="downloadVideo" class="download" data-tk-floating-download data-media-download')
        return shared.assemble_delivery_shell(render("시험", name, cues, controls=controls, download=download))
    html = render_example("a.mp4")
    assert shared.has_delivery_shell(html)
    native = render("시험", "clean.mp4", parse_srt(srt, preserve_lines=True), native_captions=True)
    assert '"native_captions": true' in native and '첫 줄\\n둘째 줄' in native
    decoded = parse_srt("1\n00:00:00,000 --> 00:00:01,000\nA &amp; B &lt; C &amp;lt; D", decode_text=True)
    assert decoded[0]["text"] == "A & B < C &lt; D"
    assert parse_srt("1\n00:00:00,000 --> 00:00:01,000\nList<\u2060String>")[0]["text"] == "List<String>"
    assert parse_srt("1\n00:00:00,000 --> 00:00:01,000\n&\u2060lt; R&D", decode_text=True)[0]["text"] == "&lt; R&D"
    style = check_caption_style(style_module.spec(1920, 1080))
    overlay = render("시험", "clean.mp4", parse_srt(srt, preserve_lines=True), overlay_style=style)
    data = json.loads(re.search(r'<script id="fp-data" type="application/json">(.*?)</script>', overlay, re.S).group(1))
    assert data["caption_style"]["size"] == style["size"] and not data["native_captions"]
    assert "video::cue" in native and "capOverlay" in overlay
    for result in (html, native, overlay):
        assert "@font-face" not in result and "data:font/" not in result and "SIL OPEN FONT LICENSE" not in result
    check_caption_style(style_module.spec(1080, 1920, legacy=True))
    for bad in ({**style, "pad_y": -1}, {**style, "center_x": None}, {**style, "version": 3},
                {**style, "box_color": "red;x"}, {**style, "font": {**style["font"], "family": "x\"}"}}, {**style, "size": float("nan")}):
        try:
            check_caption_style(bad)
            raise AssertionError(f"accepted bad caption style: {bad}")
        except ValueError:
            pass
    assert TOKEN not in html and "</script> 포함" not in html and "\\u003c/script> 포함" in html
    data = json.loads(re.search(r'<script id="fp-data" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert data["cues"][1]["text"] == "</script> 포함" and data["video"] == "a.mp4"
    assert 'href="a.mp4" download="a.mp4"' in html
    special = render_example('folder/한 글 & "인용".mp4')
    assert 'href="folder/%ED%95%9C%20%EA%B8%80%20%26%20%22%EC%9D%B8%EC%9A%A9%22.mp4"' in special
    assert 'download="한 글 &amp; &quot;인용&quot;.mp4"' in special
    assert "video-feedback:rate" not in html and "setRate(1);" in html
    assert 'aria-controls="shortcutHelp"' in html and 'id="shortcutHelp" hidden' in html
    assert html.index('id="regionToggle"') < html.index('id="save"') and html.index('id="regionToggle"') > html.index('class="card composer"')
    for bad in ("1\n00:00:01,000 --> 00:00:00,500\nx\n", "", "1\nno timing\n"):
        try:
            parse_srt(bad)
            raise AssertionError(f"accepted bad SRT: {bad!r}")
        except ValueError:
            pass
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "x.html")
        write_new(p, "a")
        try:
            write_new(p, "b")
            raise AssertionError("overwrote an existing file")
        except FileExistsError:
            pass
    # Exercise the actual resource loader from a symlinked skill installation.
    with tempfile.TemporaryDirectory() as d:
        alias = Path(d).resolve() / 'tk-video'
        collection = Path(__file__).resolve().parents[4]
        alias.symlink_to(collection / 'tk-video', target_is_directory=True)
        linked_script = alias / Path(__file__).resolve().relative_to(collection / 'tk-video')
        linked_loader = runpy.run_path(str(linked_script))['load_controls']
        linked_loader(collection / 'tk-explain/references/html')
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
