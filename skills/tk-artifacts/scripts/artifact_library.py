#!/usr/bin/env python3
"""One-shot local artifact library with installed-owner validation for direct media."""
from __future__ import annotations
import argparse
import base64
import contextlib
import hashlib
import hmac
import importlib.util
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import posixpath
import re
import secrets
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone
from urllib.parse import quote, unquote, urlsplit

ROOT = Path.home() / ".tigerkit" / "artifacts"
TEMPLATE = Path(__file__).with_name("library.html")
ARTIFACTS = Path(__file__).resolve().parents[1]
HTML_CONTROLS = ARTIFACTS.parent / "tk-explain/references/html/scripts/html_controls.py"
HTML_TYPES = {".html", ".htm"}
VIDEO_TYPES = {".mp4", ".webm", ".m4v", ".mov"}
KINDS = {"explanations","documents","slides","motions","videos","audio","images","comics","atlases","whiteboards","data","comparisons","lab"}
MANIFEST = "artifact.json"
GC_RECEIPT = ".tigerkit-owner.json"
OA_URL = re.compile(r"open-artifacts://artifact/(art_[a-zA-Z0-9]+)")
GC_ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError)

def safe(path):
    p = Path(os.path.abspath(path))
    if p.resolve() != p:
        raise ValueError("symlink path: " + str(p))
    return p

def within(base, name):
    if not isinstance(name, str) or not name or "\\" in name:
        raise ValueError("invalid relative path")
    parts = name.split("/")
    if any(x in ("", ".", "..") for x in parts) or ":" in name:
        raise ValueError("invalid relative path: " + name)
    return safe(base.joinpath(*parts))

def regular(p):
    if not p.is_file() or p.is_symlink() or p.stat().st_nlink != 1:
        raise ValueError("not a regular unshared file: " + str(p))
    return p

def validate_writing_owner():
    identity = regular(safe(ARTIFACTS / "scripts/check_skill_identity.py"))
    owner = ARTIFACTS.parent / "tk-explain/SKILL.md"
    if importlib.util.find_spec("yaml") is not None:
        runpy.run_path(str(identity))["check_identity"](owner, "tk-explain")
        return
    uv = shutil.which("uv")
    if not uv:
        raise ValueError("tk-explain HTML owner verification requires an existing PyYAML environment; use tk-explain")
    check = (
        "import runpy, sys\n"
        "from pathlib import Path\n"
        "try:\n"
        "    runpy.run_path(sys.argv[1])['check_identity'](Path(sys.argv[2]), 'tk-explain')\n"
        "except ValueError as error:\n"
        "    raise SystemExit(str(error)) from None\n"
    )
    result = subprocess.run(
        [uv, "run", "--offline", "--no-config", "--no-project", "--no-python-downloads",
         "--with", "PyYAML", "python", "-I", "-B", "-c", check, str(identity), str(owner)],
        capture_output=True, text=True, timeout=15,
    )
    if result.returncode:
        raise ValueError(f"tk-explain owner verification failed: {result.stderr.strip()}")

def delivery_components():
    validate_writing_owner()
    return runpy.run_path(str(regular(safe(HTML_CONTROLS))))


def legacy_delivery_components():
    if not HTML_CONTROLS.is_file():
        return None
    try:
        return delivery_components()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        # Registration recovery must still expose the local bundle if the
        # optional legacy shell is unavailable or its owner fails verification.
        return None


def private_dir(p):
    p = safe(p)
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not p.is_dir():
        raise ValueError("not a directory: " + str(p))
    if hasattr(os, "getuid") and p.stat().st_uid != os.getuid():
        raise ValueError("directory ownership mismatch")
    return p

def atomic(p, data):
    safe(p)
    if p.exists():
        regular(p)
    fd, tmp = tempfile.mkstemp(prefix=".tk-write-", dir=p.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()

@contextlib.contextmanager
def locked(root):
    lock = root / ".library-lock"
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError:
        raise ValueError("library busy; inspect lock owner before manual recovery") from None
    try:
        (lock / "owner").write_text(str(os.getpid()), encoding="utf-8")
        yield
    finally:
        (lock / "owner").unlink(missing_ok=True)
        lock.rmdir()

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def bundle(root, ident, trash=False):
    parts = ident.split("/")
    if len(parts) != 2 or parts[0] not in KINDS or not parts[1] or parts[1].startswith(".") or any(ord(c)<32 or c in ':\\\\' for c in parts[1]):
        raise ValueError("invalid artifact ID")
    return within(root / ".trash" if trash else root, ident)

def read_manifest(root, ident, trash=False, *, require_primary=False):
    folder = bundle(root, ident, trash)
    m = json.loads(regular(folder / MANIFEST).read_text(encoding="utf-8"))
    if not isinstance(m, dict) or m.get("id") != ident or m.get("type") != ident.split("/")[0]:
        raise ValueError("manifest identity mismatch")
    for key in ("title", "entry", "created", "updated"):
        if not isinstance(m.get(key), str) or not m[key]:
            raise ValueError("missing " + key)
    primary = m.get("primary", "")
    if not isinstance(primary, str):
        raise ValueError("invalid primary entry")
    missing_primary = ""
    if primary:
        path = within(folder, primary)
        try:
            path.lstat()
        except FileNotFoundError:
            if require_primary:
                raise
            missing_primary = primary
        else:
            regular(path)
    for key in ("entry", "thumbnail", "studio"):
        if m.get(key) and not (key == "studio" and m[key] == missing_primary):
            regular(within(folder, m[key]))
    exports = m.get("exports")
    if not isinstance(exports, list) or not exports or len(set(exports)) != len(exports):
        raise ValueError("explicit unique original export files required")
    for f in exports:
        p = regular(within(folder, f))
        if p == folder / MANIFEST or f == m.get("studio") or any(x.lower() in {"feedback","feedback.json","feedback.md",".feedback"} for x in f.split("/")):
            raise ValueError("feedback or metadata in original exports")
    return folder, m, missing_primary

def inventory(root, trash=False):
    base = root / ".trash" if trash else root
    items, warnings = [], []
    for kind in sorted(KINDS):
        parent = base / kind
        if not parent.exists():
            continue
        safe(parent)
        for p in sorted(parent.iterdir()):
            if not p.is_dir() or p.is_symlink() or not (p / MANIFEST).exists():
                continue
            try:
                folder, m, missing_primary = read_manifest(root, kind + "/" + p.name, trash)
                prefix = folder.relative_to(root).as_posix()
                links = {key + "Url": quote(f"{prefix}/{m[key]}")
                         if m.get(key) and m[key] != missing_primary else ""
                         for key in ("entry", "primary", "thumbnail", "studio")}
                items.append({
                    **m, **links,
                    "downloadUrls": [{"name": f, "url": quote(f"{prefix}/{f}")} for f in m["exports"]],
                    "bytes": sum((folder / f).stat().st_size for f in m["exports"]),
                    "path": str(folder), "trashed": trash,
                })
            except (ValueError, OSError, TypeError, KeyError) as e:
                warnings.append(kind + "/" + p.name + ": " + str(e))
    return items, warnings

def library_page(data):
    page = TEMPLATE.read_text(encoding="utf-8").replace("__LIBRARY_DATA__", data)
    controls = legacy_delivery_components()
    if controls is None:
        return page
    return controls["assemble_delivery_shell"](
        page, owner="tk-artifacts", version_source=TEMPLATE.read_text(encoding="utf-8")
    )


def rebuild(root):
    a, w = inventory(root)
    b, z = inventory(root, True)
    data = json.dumps({"items":a+b,"warnings":w+z}, ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    atomic(root / "index.html", library_page(data).encode())
    return {"index":str(root / "index.html"),"count":len(a),"trash":len(b),"warnings":w+z}

def production_source(start):
    if not start.is_absolute():
        raise ValueError("capture-source requires an absolute directory")
    cwd = start.resolve(strict=True)
    if not cwd.is_dir():
        raise ValueError("capture-source requires an absolute directory")

    def git(*args):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        result = subprocess.run(
            ("git", "-C", str(cwd), *args), env=env, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
        )
        return result.stdout.rstrip("\n") if result.returncode == 0 else ""

    ref = git("symbolic-ref", "--quiet", "HEAD") if shutil.which("git") else ""
    if ref.startswith("refs/heads/"):
        common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
        if common:
            common_dir = Path(common).resolve()
            repository_root = common_dir.parent if common_dir.name == ".git" else common_dir
            origin = git("config", "--get", "remote.origin.url")
            remote = re.fullmatch(r"(?:[^@/]+@)?([^:/]+):(.+)", origin)
            if "://" in origin:
                try:
                    url = urlsplit(origin)
                    host, path = url.hostname or "", url.path
                    if url.scheme == "file" and host in ("", "localhost"):
                        host, path = "", unquote(path)
                    if url.port and (url.scheme, url.port) not in {("ssh", 22), ("https", 443), ("http", 80)}:
                        host += f":{url.port}"
                except ValueError:
                    host, path = "", ""
            elif remote:
                host, path = remote.groups()
            else:
                host, path = "", origin
            if host:
                identity = host.lower() + "/" + path.strip("/").removesuffix(".git")
            elif path:
                top = git("rev-parse", "--show-toplevel")
                identity = str((Path(top) / path).resolve())
            else:
                identity = str(repository_root)
            repository = hashlib.sha256(identity.encode()).hexdigest()
            return {"repository": repository, "name": repository_root.name, "ref": ref}
    return {"cwd": str(cwd)}

def parse_source(snapshot):
    try:
        source = json.loads(snapshot)
        if isinstance(source, dict) and all(isinstance(value, str) for value in source.values()):
            if source.keys() == {"cwd"} and Path(source["cwd"]).is_absolute() and "\0" not in source["cwd"]:
                return source
            if (
                source.keys() == {"repository", "name", "ref"}
                and re.fullmatch(r"[0-9a-f]{64}", source["repository"])
                and source["name"] and "/" not in source["name"] and "\0" not in source["name"]
                and source["ref"].startswith("refs/heads/") and len(source["ref"]) > len("refs/heads/")
                and not any(ord(char) <= 32 or ord(char) == 127 for char in source["ref"])
            ):
                return source
    except ValueError:
        pass
    raise ValueError("--source requires the capture-source output")


class OAResponseError(ValueError):
    def __init__(self, action, error):
        super().__init__(f"{action}: {error}")
        self.code = error.get("code") if isinstance(error, dict) else None


def oa_call(action, **arguments):
    response = subprocess.run(
        ["open-artifacts", "artifact", json.dumps({"action": action, **arguments})],
        capture_output=True, text=True, timeout=30,
    )
    try:
        result = json.loads(response.stdout)
    except ValueError:
        raise ValueError(response.stderr.strip() or f"{action}: invalid CLI response") from None
    if not isinstance(result, dict):
        raise ValueError(f"{action}: expected a CLI response object")
    if response.returncode or "error" in result:
        raise OAResponseError(action, result.get("error") or response.returncode)
    return result


class VideoPoster(HTMLParser):
    def __init__(self, entry, thumbnail):
        super().__init__()
        self.entry = entry
        self.thumbnail = thumbnail
        self.matches = False
        self.in_player_data = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script":
            self.in_player_data = attributes.get("id") == "fp-data" and attributes.get("type") == "application/json"
        if tag == "video":
            self.match_poster(attributes.get("poster"))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_player_data = False

    def handle_data(self, data):
        if self.in_player_data:
            try:
                player = json.loads(data)
            except ValueError:
                return
            if isinstance(player, dict):
                self.match_poster(player.get("poster_url"))

    def match_poster(self, poster):
        if isinstance(poster, str) and poster:
            url = urlsplit(poster)
            if not url.scheme and not url.netloc and not url.path.startswith("/"):
                relative = posixpath.join(posixpath.dirname(self.entry), unquote(url.path))
                self.matches |= posixpath.normpath(relative) == self.thumbnail


def page_link(item, page):
    artifact = re.fullmatch(r"open-artifacts://artifact/(art_[a-zA-Z0-9]+)", item["url"])
    view = urlsplit(item["view_url"])
    if (item["root"] != str(page) or not artifact or view.scheme != "http"
            or view.hostname not in {"localhost", "127.0.0.1", "::1"}
            or view.username is not None or view.port is None
            or view.path != "/a/" + artifact[1] or view.query or view.fragment):
        raise ValueError("Open Artifacts returned an invalid local Page identity or URL")
    return {"url": item["url"], "view_url": item["view_url"]}


def oa_inventory(*, strict=False):
    artifacts, cursors, urls = [], set(), set()
    cursor, total = None, None
    while True:
        page = oa_call("list", scope="all", **({"cursor": cursor} if cursor else {}))
        items = page["artifacts"]
        if total is None:
            total = page.get("total", 0)
        if strict:
            if (type(total) is not int or total < 0 or type(page.get("total")) is not int
                    or page["total"] != total or not isinstance(items, list)):
                raise ValueError("Open Artifacts returned an invalid inventory")
            for item in items:
                url, path = item["url"], Path(item["root"])
                if (not OA_URL.fullmatch(url) or url in urls or not path.is_absolute()
                        or str(path) != item["root"] or ".." in path.parts
                        or not isinstance(item["type"], str) or not isinstance(item.get("updatedAt"), str)):
                    raise ValueError("Open Artifacts returned an invalid or duplicate inventory row")
                urls.add(url)
        artifacts.extend(items)
        cursor = page.get("next_cursor")
        if not cursor:
            if strict and "next_cursor" in page and cursor is not None:
                raise ValueError("Open Artifacts returned an invalid inventory cursor")
            break
        if (not isinstance(cursor, str) or cursor in cursors
                or strict and (not items or len(artifacts) >= total)):
            raise ValueError("Open Artifacts returned an invalid inventory cursor")
        cursors.add(cursor)
    if (len(artifacts) != total if strict else len(artifacts) < total):
        raise ValueError("Open Artifacts returned an incomplete inventory")
    return artifacts


def page_directory(root, ident):
    # The official inventory maps this stable local folder to its OA ID, including on retry.
    key = hashlib.sha256(ident.encode()).hexdigest()
    return safe(root / ".open-artifacts" / key)


def prepare_page_video(path):
    """Make optional fMP4 segments beside a Page copy without modifying its download."""
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        return
    with tempfile.TemporaryDirectory(prefix="media-", dir=path.parent) as temp:
        folder = Path(temp)
        try:
            info = subprocess.run(
                [ffprobe, "-v", "error", "-show_entries", "stream=codec_name,codec_type,profile",
                 "-of", "json", str(path)], capture_output=True, check=True, timeout=10)
            streams = json.loads(info.stdout)["streams"]
            video = next((s for s in streams if s["codec_type"] == "video"), {})
            audio = next((s for s in streams if s["codec_type"] == "audio"), None)
            if video.get("codec_name") != "h264" or (audio and (
                    audio.get("codec_name") != "aac" or audio.get("profile") != "LC")):
                return
            subprocess.run(
                [ffmpeg, "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0?",
                 "-c", "copy", "-f", "hls", "-hls_time", "3", "-hls_playlist_type", "vod",
                 "-hls_segment_type", "fmp4", "-hls_fmp4_init_filename", "init.mp4",
                 "-hls_segment_filename", "part-%03d.m4s", "index.m3u8"],
                cwd=folder, capture_output=True, check=True, timeout=60)
            init = (folder / "init.mp4").read_bytes()
            marker = init.find(b"avcC")
            if marker < 0 or marker + 8 > len(init) or init[marker + 4] != 1:
                return
            codecs = "avc1." + init[marker + 5:marker + 8].hex()
            if audio:
                codecs += ", mp4a.40.2"
            listing = (folder / "index.m3u8").read_text(encoding="utf-8")
            parts = [{"file": name, "seconds": float(seconds)} for seconds, name in
                     re.findall(r"#EXTINF:([\d.]+),\n(part-\d{3,}\.m4s)", listing)]
            if not parts or any(not (folder / part["file"]).stat().st_size for part in parts):
                return
            (folder / "index.json").write_bytes(json_bytes({"codecs": codecs, "parts": parts}))
            target = path.with_name(path.name + ".segments")
            if not target.exists():
                folder.rename(target)
        except (OSError, KeyError, ValueError, subprocess.SubprocessError):
            # Some MP4 codecs and non-video fixtures remain downloadable as regular files.
            return


@contextlib.contextmanager
def registration_stage(parent, prefix):
    temp = tempfile.TemporaryDirectory(prefix=prefix, dir=parent)
    try:
        yield Path(temp.name)
    finally:
        try:
            temp.cleanup()
        except OSError as error:
            print(f"Temporary registration files remain at {temp.name}: {error}", file=sys.stderr)


def register_page(root, folder, manifest, missing_primary, requested_assets, *, before_switch=None, undo=None):
    page_type = "open-artifacts://type/page"
    try:
        source_snapshot, _ = tree_snapshot(folder, exclude={MANIFEST})
    except GC_ERRORS:
        source_snapshot = None
    entry = (None if missing_primary else manifest.get("primary")) or manifest["entry"]
    page = page_directory(root, manifest["id"])
    matches = [item for item in oa_inventory()
               if item.get("root") == str(page)]
    if len(matches) > 1 or (matches and matches[0].get("type") != "page"):
        raise ValueError("conflicting Open Artifacts registration")
    link = page_link(matches[0], page) if matches else None
    if before_switch and (not link or link["url"] != manifest["open_artifacts"]["url"]):
        raise ValueError("Original Open Artifacts Page not found; feedback cannot create a Page")
    owned = link is None
    if link is not None:
        try:
            page_receipt(root, page, link["url"])
            owned = True
        except GC_ERRORS:
            # Reusing a folder and OA ID is not proof that TigerKit registered it.
            pass
    index = safe(page / "index.html")
    assets = requested_assets if requested_assets is not None else manifest.get("page_assets", [])
    if requested_assets is None and link and index.exists():
        active = re.search(
            rb"<!-- tigerkit-page-assets: ([A-Za-z0-9+/=]+) -->",
            regular(index).read_bytes(),
        )
        if active:
            assets = json.loads(base64.b64decode(active[1], validate=True))
    if not isinstance(assets, list) or any(not isinstance(name, str) for name in assets):
        raise ValueError("invalid page asset list")
    names = dict.fromkeys([entry, *manifest["exports"], *assets])
    thumbnail = manifest["thumbnail"]
    suffix = Path(entry).suffix.lower()
    if suffix in HTML_TYPES:
        legacy_gallery = b"<!-- tigerkit-offline-gallery-media -->"
        with regular(within(folder, entry)).open("rb") as stream:
            if stream.read(len(legacy_gallery)) == legacy_gallery:
                raise ValueError("rebuild an inline gallery or use the existing gallery-web.html with its page assets")
    if thumbnail and manifest["type"] in {"motions", "videos"} and suffix in {".html", ".htm"}:
        poster = VideoPoster(entry, thumbnail)
        poster.feed(regular(within(folder, entry)).read_text(encoding="utf-8"))
        if poster.matches:
            names[thumbnail] = None
    for name in names:
        if any(part.startswith(".") or part in {
            MANIFEST, "secret-input", "input.json", "feedback", "feedback.json", "feedback.md",
        } for part in name.lower().split("/")):
            raise ValueError(f"private or reserved page file: {name}")
        regular(within(folder, name))

    private_dir(page.parent)
    version = "files-" + manifest["revision"]
    with registration_stage(page.parent, ".page-") as staging:
        prepared = Path(staging) / version
        for name in names:
            target = within(prepared, name)
            private_dir(target.parent)
            shutil.copyfile(regular(within(folder, name)), target)
            if target.suffix.lower() == ".mp4" and manifest["type"] in {"motions", "videos", "comparisons"}:
                prepare_page_video(target)
        href = version + "/" + quote(entry)
        title = escape(manifest["title"])
        # Commit the selected assets with the active entry even if the local manifest write is interrupted.
        receipt = base64.b64encode(json_bytes(assets)).decode("ascii")
        head = (f'<meta charset="utf-8"><title>{title}</title>'
                f'<!-- tigerkit-page-assets: {receipt} -->')
        tag = None
        if manifest["type"] in {"motions", "videos"}:
            if suffix in VIDEO_TYPES:
                tag = "video"
            elif suffix in {".gif", ".jpg", ".jpeg", ".png", ".webp"}:
                tag = "img"
        elif manifest["type"] == "audio" and suffix in {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}:
            tag = "audio"
        controls = legacy_delivery_components() if tag else None
        if tag:
            style = '<style>video,img{display:block;max-width:100%;max-height:85vh}audio{max-width:100%}.tk-audio-player{margin:24px auto}</style>'
            if tag != "img":
                audio_player = " data-tk-audio-player" if tag == "audio" else ""
                media = f'data-media-src="{href}"' if controls else f'controls src="{href}"'
                body = (f'<{tag}{audio_player} {media} preload="none" playsinline '
                        f'aria-label="{title}"></{tag}>')
            else:
                body = f'<img src="{href}" alt="{title}">'
            if tag == "video" and controls:
                body += '<p>' + controls["video_download"](href, Path(entry).name, "원본 영상 다운로드") + '</p>'
            for original in manifest["exports"]:
                if tag == "video" and controls and original == entry:
                    continue
                body += f'<p><a download href="{version}/{quote(original)}">{escape(original)} 다운로드</a></p>'
        else:
            style = '<style>html,body,iframe{margin:0;width:100%;height:100%;border:0;display:block}</style>'
            body = f'<iframe src="{href}" title="{title}"></iframe>'
        page_html = f'<!doctype html><html lang="ko"><head>{head}{style}</head><body>{body}</body></html>'
        if controls:
            page_html = controls["assemble_delivery_shell"](page_html, owner="tk-artifacts")
        if before_switch:
            before_switch(link, assets)
        if not page.exists() and not undo:
            atomic(Path(staging) / "index.html", page_html.encode())
            Path(staging).rename(page)
            # TemporaryDirectory only owns the old staging name after this move.
        else:
            installed = page / version
            prepared.rename(installed)
            try:
                atomic(index, page_html.encode())
            except (OSError, ValueError):
                installed.rename(prepared)
                raise
            if undo:
                undo.pop_all()
        if link is None:
            link = page_link(oa_call(
                "publish", title=manifest["title"], type_url=page_type,
                capabilities={}, open="never", folder=str(page),
            ), page)
    return link, assets, page, owned, source_snapshot


def remove_old_generations(page, revision):
    # The Page already switched. Cleanup must not turn a committed update into a failed retry.
    version = "files-" + revision
    for old in page.iterdir():
        if old.name != version and re.fullmatch(r"files-[0-9a-f]{32}", old.name):
            shutil.rmtree(safe(old))


def registration_files(manifest):
    return dict.fromkeys(
        filename for filename in (
            manifest["entry"], manifest.get("primary"), manifest["thumbnail"], manifest["studio"],
            *manifest["exports"], *manifest.get("page_assets", []),
        ) if filename
    )


def file_digest(path):
    digest = hashlib.sha256()
    with regular(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.digest()


def copy_for_registration(root, folder, source, manifest, kept={}):
    if not source.is_absolute() or not safe(source).is_dir():
        raise ValueError("--from-dir requires an absolute regular bundle directory")
    if source.is_relative_to(root) or root.is_relative_to(source):
        raise ValueError("--from-dir must be outside the library")
    files = {}
    for name in registration_files(manifest):
        if any(part.startswith(".") or part in {
            MANIFEST, "secret-input", "input.json", "feedback", "feedback.json", "feedback.md",
        } for part in name.lower().split("/")):
            raise ValueError(f"private or reserved registration file: {name}")
        original = within(source, name)
        if name in kept and not os.path.lexists(original):
            original = kept[name]
        files[name] = regular(original)

    if folder.exists():
        # Existing IDs keep their original bytes when a registration is retried.
        for name, original in files.items():
            registered = within(folder, name)
            if not registered.exists() or file_digest(registered) != file_digest(original):
                raise ValueError(f"Registered file differs: {name}; verify the original ID. To apply feedback, match files-REVISION of the Page it was given on with \"revision\" in {MANIFEST}, then pass --update-revision REVISION")
        return False

    with tempfile.TemporaryDirectory(prefix=".register-", dir=root) as temporary:
        stage = Path(temporary)
        prepared = private_dir(bundle(stage, manifest["id"]))
        for name, original in files.items():
            target = within(prepared, name)
            private_dir(target.parent)
            shutil.copyfile(original, target, follow_symlinks=False)
            if file_digest(target) != file_digest(original):
                raise ValueError(f"Registration source changed during copying: {name}")
        atomic(prepared / MANIFEST, json_bytes(manifest))
        read_manifest(stage, manifest["id"], require_primary=True)
        private_dir(folder.parent)
        if os.path.lexists(folder):
            raise ValueError(f"Registration destination already exists: {folder}")
        prepared.rename(folder)
    return True


@contextlib.contextmanager
def install_update(root, folder, source, previous, manifest, revision, kept):
    """Replace only declared files, rolling back until the existing Page switches."""
    if not source or source.is_relative_to(root) or root.is_relative_to(source):
        raise ValueError("Feedback requires a rebuilt --from-dir outside the library")
    if not re.fullmatch(r"[0-9a-f]{32}", revision) or revision != previous.get("revision"):
        raise ValueError("Feedback revision does not match the current artifact; check the latest manuscript")
    if manifest["project"] != previous.get("project", ""):
        raise ValueError("Feedback cannot change the original project")
    ident = manifest["id"]
    read_manifest(root, ident)
    page = page_directory(root, ident)
    active = regular(safe(page / "index.html"))
    if not previous.get("open_artifacts") or f"files-{revision}/" not in active.read_text(encoding="utf-8"):
        raise ValueError("Feedback does not match the active Page")
    known = registration_files(previous)
    with registration_stage(root, ".update-") as stage, contextlib.ExitStack() as undo:
        prepared = bundle(stage, ident)
        copy_for_registration(stage, prepared, source, manifest, kept)
        for name in [*registration_files(manifest), MANIFEST]:
            dest = within(folder, name)
            if dest.exists():
                if name != MANIFEST and name not in known:
                    raise ValueError("Unregistered file already exists: " + name)
                backup = stage / ("backup-" + uuid.uuid4().hex)
                shutil.copy2(regular(dest), backup)
                undo.callback(os.replace, backup, dest)
            else:
                private_dir(dest.parent)
                undo.callback(dest.unlink, missing_ok=True)
            os.replace(within(prepared, name), dest)
        yield undo


def register(root, args):
    review_status = getattr(args, "review_status", None)
    review_reason = (getattr(args, "review_reason", None) or "").strip()
    if args.id.split("/")[0] == "explanations":
        if review_status not in {"pass", "unverifiable"}:
            raise ValueError("explanations require --review-status pass or unverifiable")
        if review_status == "unverifiable" and not review_reason:
            raise ValueError("unverifiable review requires --review-reason")
    folder = bundle(root, args.id)
    safe(folder)
    source_folder = getattr(args, "from_dir", None)
    if source_folder == folder:
        source_folder = None
    if not folder.is_dir() and source_folder is None:
        raise ValueError("artifact folder must exist under the home library; pass --from-dir to register a project bundle")
    path = folder / MANIFEST
    old = regular(safe(path)).read_bytes() if path.exists() or path.is_symlink() else None
    if old is not None:
        regular(path)
        previous = json.loads(old)
        if previous.get("id") != args.id:
            raise ValueError("manifest identity mismatch")
    else:
        previous = {}
    title = args.title if args.title is not None else previous.get("title")
    if not isinstance(title, str) or not title:
        raise ValueError("--title is required for a new artifact or an existing manifest without a title")
    project = args.project if args.project is not None else previous.get("project", "")
    if not isinstance(project, str):
        raise ValueError("existing project is invalid; provide --project explicitly")
    thumbnail = args.thumbnail if args.thumbnail is not None else previous.get("thumbnail", "")
    studio = args.studio if args.studio is not None else previous.get("studio", "")
    tags = previous.get("tags", []) if args.tag is None else [] if args.tag == [""] else args.tag
    m = {"id":args.id,"type":args.id.split("/")[0],"title":title,"project":project,"entry":args.entry,"thumbnail":thumbnail,"studio":studio,"exports":args.export,"tags":tags,"created":previous.get("created",now()),"updated":now(),"revision":uuid.uuid4().hex}
    if m["type"] == "explanations":
        m["review_status"] = review_status
        if review_status == "unverifiable":
            m["review_reason"] = review_reason
    if "source" in previous:
        m["source"] = previous["source"]
    elif old is None and getattr(args, "source", None) is not None:
        m["source"] = parse_source(args.source)
    primary = args.primary if args.primary is not None else previous.get("primary")
    if primary:
        m["primary"] = primary
    if "open_artifacts" in previous:
        m["open_artifacts"] = previous["open_artifacts"]
    if "page_assets" in previous:
        m["page_assets"] = previous["page_assets"]
    requested_assets = [] if args.page_asset == [""] else args.page_asset
    if "open_artifacts" not in m and requested_assets is not None:
        m["page_assets"] = requested_assets
    selected_files = m if requested_assets is None else dict(m, page_assets=requested_assets)
    # An omitted thumbnail or studio may be absent from a rebuilt bundle; its registered copy stands in.
    kept = {name: within(folder, name)
            for option, name in ((args.thumbnail, thumbnail), (args.studio, studio))
            if option is None and name and name not in {args.entry, *args.export}
            and within(folder, name).is_file()}
    revision = getattr(args, "update_revision", None)
    if revision is not None:
        with install_update(root, folder, source_folder, previous, selected_files, revision, kept) as undo:
            return publish_registration(root, args, folder, selected_files, "", requested_assets, undo=undo)
    copied = source_folder is not None and copy_for_registration(root, folder, source_folder, selected_files, kept)
    if copied:
        missing_primary = ""
    else:
        studio = "" if m["studio"] == primary == previous.get("studio") else m["studio"]
        for f in [m["entry"],args.primary,m["thumbnail"],studio,*m["exports"]]:
            if f:
                regular(within(folder,f))
        atomic(path,json_bytes(m))
        try:
            _, _, missing_primary = read_manifest(root, args.id, require_primary=bool(args.primary))
        except Exception:
            if old is None:
                path.unlink()
            else:
                atomic(path,old)
            raise
    return publish_registration(root, args, folder, m, missing_primary, requested_assets)


def publish_registration(root, args, folder, m, missing_primary, requested_assets, *, undo=None):
    path = folder / MANIFEST
    result = {"id": args.id, "entry": str(within(folder, m["entry"])), "manifest": str(path)}
    try:
        entry = (None if missing_primary else m.get("primary")) or m["entry"]
        suffix = Path(entry).suffix.lower()
        video_kind = m["type"] in {"motions", "videos"}
        embedded_video = (video_kind and suffix in HTML_TYPES
                          and bool(page_media(within(folder, entry)).embedded_downloads()))

        def record_link(link, assets):
            m.update(open_artifacts=link, page_assets=assets)
            if video_kind and (suffix in VIDEO_TYPES or embedded_video or (suffix in HTML_TYPES and
                    any(Path(name).suffix.lower() in VIDEO_TYPES for name in [*m["exports"], *assets]))):
                m["page_verification"] = {
                    "status": "pending", "revision": m["revision"], "view_url": link["view_url"],
                }
            atomic(path, json_bytes(m))

        # For updates the link is known. Finish all fallible local writes before switching index.html.
        link, assets, page, owned, source_snapshot = register_page(
            root, folder, m, missing_primary, requested_assets, before_switch=record_link if undo else None, undo=undo)
        if not undo:
            record_link(link, assets)
        result["open_artifacts"] = link
        try:
            remove_old_generations(page, m["revision"])
        except (OSError, ValueError) as error:
            result["cleanup_warning"] = str(error)
        if owned:
            try:
                # Registration replaces the manifest once it has the OA result.
                before, _ = tree_snapshot(folder, exclude={MANIFEST})
                if before != source_snapshot:
                    raise ValueError("TigerKit source changed during registration")
                seal_page(root, page, m, link, before)
            except GC_ERRORS as error:
                result["gc_protection_reason"] = str(error)
        else:
            result["gc_protection_reason"] = "existing OA registration ownership could not be confirmed"
        if "page_verification" in m:
            result["page_verification"] = m["page_verification"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        if undo:
            raise
        result["open_artifacts_error"] = str(error)
        try:
            result.update(rebuild(root))
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as index_error:
            result["local_index_error"] = str(index_error)
    return result

def media_check_result(check, view_url, expect_loop, published, original):
    """Judge check-media.mjs output for the registered Page: every video and every video download it offers."""
    if check.get("url") != view_url:
        raise ValueError("--media-check must come from checking the registered view URL")
    unchecked = [name for name in check["unchecked"]["downloads"] if Path(name).suffix.lower() in VIDEO_TYPES]
    if unchecked:
        raise ValueError("--media-check left video downloads unchecked: " + ", ".join(unchecked))
    if check["unchecked"]["iframes"]:
        raise ValueError("--media-check cannot see inside the Page's inner frames; verify those by hand with --playback")
    rows = [*check["videos"], *check["downloads"]]
    problems = [str(row["problem"]) for row in rows if row.get("problem")] + [str(e) for e in check["page_errors"]]
    ending = "looped" if expect_loop else "stopped"
    problems += [f"unexpected playback ending: {row.get('playback')}" for row in check["videos"]
                 if not row.get("problem") and row.get("playback") != ending]
    if problems or check["status"] != "pass":
        return {"status": "fail", "reason": "; ".join(problems) or "the media check failed"}
    if not check["videos"] or not check["downloads"]:
        raise ValueError("passing Page verification requires a played video and a compared download")
    downloads = [{"original": row["link"] or row["original"], "sha256": row["sha256"]} for row in check["downloads"]]
    if any(row["sha256"] not in published or row["sha256"] not in original for row in downloads):
        return {"status": "fail", "reason": "downloaded video differs from the original or the registered Page copy"}
    return {"status": "pass", "muted_playback": ending, "videos": len(check["videos"]), "downloads": downloads}


def record_page_verification(root, args):
    folder, manifest, missing_primary = read_manifest(root, args.id)
    receipt = manifest.get("page_verification")
    link = manifest.get("open_artifacts", {})
    if (not re.fullmatch(r"[0-9a-f]{32}", args.revision) or receipt is None
            or receipt["revision"] != args.revision or manifest["revision"] != args.revision
            or receipt["view_url"] != args.view_url or link.get("view_url") != args.view_url):
        raise ValueError("video Page verification requires the current registered revision and view URL")

    page = page_directory(root, args.id)
    published_files = page / ("files-" + args.revision)
    if not safe(published_files).is_dir():
        raise ValueError("registered Page files are no longer current")

    result = {"revision": args.revision, "view_url": args.view_url, "checked_at": now()}
    reason = (args.reason or "").strip()
    if args.media_check is not None:
        if reason or args.original or args.downloaded:
            raise ValueError("--media-check already carries the playback and download results")
        entry = (None if missing_primary else manifest.get("primary")) or manifest["entry"]

        def video_digests(base):
            names = {entry, *manifest["exports"], *manifest.get("page_assets", [])}
            digests = [file_digest(within(base, name)) for name in names if Path(name).suffix.lower() in VIDEO_TYPES]
            if Path(entry).suffix.lower() in HTML_TYPES:
                digests += page_media(within(base, entry)).embedded_downloads().values()
            return {digest.hex() for digest in digests}

        result.update(media_check_result(args.media_check, args.view_url, args.expect_loop,
                                         video_digests(published_files), video_digests(folder)))
    elif args.playback == "failed":
        if not reason or args.downloaded or args.original:
            raise ValueError("failed Page verification requires --reason without download evidence")
        result.update(status="fail", reason=reason)
    elif args.expect_loop != (args.playback == "looped"):
        result.update(status="fail", reason=f"unexpected playback ending: {args.playback}")
    else:
        if reason or not args.original or not args.downloaded:
            raise ValueError("passing Page verification requires --original and --downloaded")
        entry = (None if missing_primary else manifest.get("primary")) or manifest["entry"]
        embedded = (page_media(within(published_files, entry)).embedded_downloads()
                    if Path(entry).suffix.lower() in HTML_TYPES else {})
        if args.original in embedded:
            expected = embedded[args.original]
            matches_original = page_media(within(folder, entry)).embedded_downloads().get(args.original) == expected
        else:
            if (args.original not in [entry, *manifest["exports"], *manifest.get("page_assets", [])]
                    or Path(args.original).suffix.lower() not in VIDEO_TYPES):
                raise ValueError("--original must identify a video published with the Page")
            expected = file_digest(within(published_files, args.original))
            matches_original = file_digest(within(folder, args.original)) == expected
        if not matches_original or file_digest(safe(args.downloaded)) != expected:
            result.update(status="fail", reason="downloaded video differs from the original or the registered Page copy")
        else:
            result.update(status="pass", muted_playback=args.playback,
                          download={"original": args.original, "sha256": expected.hex()})
    manifest["page_verification"] = result
    gc_warning = None
    owner = None
    try:
        owner = page_receipt(root, page, link["url"])
    except GC_ERRORS:
        pass
    if owner is not None and owner["revision"] == args.revision:
        if result["status"] == "fail" and owner["ready"]:
            owner["ready"] = False
            write_page_receipt(root, page, owner)
        # Preserve existing verification behavior for an OA Page without trusted provenance.
        atomic(folder / MANIFEST, json_bytes(manifest))
        if result["status"] == "pass" and not owner["ready"]:
            try:
                fingerprint, _ = tree_snapshot(page, exclude={GC_RECEIPT}, content=True)
                if fingerprint != owner["tree"]:
                    raise ValueError("published files changed after registration")
                owner["ready"] = True
                write_page_receipt(root, page, owner)
            except GC_ERRORS as error:
                gc_warning = str(error)
    else:
        atomic(folder / MANIFEST, json_bytes(manifest))
    return {"id": args.id, "manifest": str(folder / MANIFEST), "page_verification": result,
            **({"gc_protection_reason": gc_warning} if gc_warning else {})}


def selected(root, request):
    ids = request.get("items")
    if request.get("version") != 1 or not isinstance(ids,list) or not ids or len(ids)>1000:
        raise ValueError("invalid selection")
    seen=set()
    result=[]
    for i in ids:
        ident=i["id"]
        if ident in seen:
            raise ValueError("duplicate selection")
        seen.add(ident)
        folder,m,_=read_manifest(root,ident,request["action"]=="restore")
        if m.get("revision")!=i.get("revision"):
            raise ValueError("stale selection: "+ident)
        result.append((folder,m))
    return result

def apply(root, request, confirmed):
    action=request.get("action")
    if action not in {"export","trash","restore"}:
        raise ValueError("unsupported action")
    entries=selected(root,request)
    if action=="export":
        outdir=private_dir(root / ".exports")
        target=outdir / ("artifacts-"+uuid.uuid4().hex+".zip")
        try:
            with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
                for folder,m in entries:
                    for f in m["exports"]:
                        z.write(regular(within(folder,f)),m["id"]+"/"+f)
            with zipfile.ZipFile(target) as z:
                if z.testzip() is not None:
                    raise ValueError("ZIP integrity check failed")
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return {"export":str(target),"count":len(entries)}
    if not confirmed:
        raise ValueError("trash or restore requires explicit --confirm after inspecting selection")
    destinations=[]
    for folder,m in entries:
        dest=bundle(root,m["id"],action=="trash")
        if dest.exists() or dest.is_symlink():
            raise ValueError("destination already exists: "+str(dest))
        destinations.append(dest)
    moved=[]
    try:
        for (folder,m),dest in zip(entries,destinations):
            private_dir(dest.parent)
            folder.rename(dest)
            moved.append((folder,dest))
        return rebuild(root)
    except Exception:
        for folder,dest in reversed(moved):
            dest.rename(folder)
        raise

def exists(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def gc_state(root):
    path = private_dir(root / ".gc")
    if path.stat().st_mode & 0o077:
        raise ValueError("GC state must be private")
    return path


def gc_sign(root, value, *, create=False):
    path = (gc_state(root) if create else safe(root / ".gc")) / "key"
    if create and not exists(path):
        atomic(path, secrets.token_bytes(32))
    key = regular(safe(path))
    if key.stat().st_mode & 0o077:
        raise ValueError("GC signing key must be private")
    secret = key.read_bytes()
    if len(secret) != 32:
        raise ValueError("invalid GC signing key")
    return hmac.digest(secret, json_bytes(value), "sha256").hex()


def tree_snapshot(path, *, exclude=(), content=False, entries=None):
    """Fingerprint a private tree without following links or crossing a filesystem."""
    base = safe(path).lstat()
    entries = {} if entries is None else entries
    size = 0

    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    def scan(current):
        nonlocal size
        info = current.lstat()
        rel = current.relative_to(path).as_posix()
        if info.st_dev != base.st_dev or info.st_uid != base.st_uid:
            raise ValueError("foreign filesystem or owner: " + str(current))
        if stat.S_ISDIR(info.st_mode):
            entries[rel] = None if content else [info.st_dev, info.st_ino,
                                                   0 if exclude and current == path else info.st_ctime_ns]
            for child in sorted(current.iterdir()):
                if current != path or child.name not in exclude:
                    scan(child)
            if identity(current.lstat()) != identity(info):
                raise ValueError("directory changed during inspection: " + str(current))
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            size += info.st_size
            entries[rel] = file_digest(current).hex() if content else [
                info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
            ]
            if identity(current.lstat()) != identity(info):
                raise ValueError("file changed during inspection: " + str(current))
        else:
            raise ValueError("linked, shared or non-regular path: " + str(current))

    if (not stat.S_ISDIR(base.st_mode) or base.st_dev != path.parent.stat().st_dev
            or hasattr(os, "getuid") and base.st_uid != os.getuid()):
        raise ValueError("expected a user-owned directory on the library filesystem: " + str(path))
    scan(path)
    return hashlib.sha256(json_bytes(entries)).hexdigest(), size


def ready_for_gc(manifest):
    verification = manifest.get("page_verification", {})
    return (isinstance(verification, dict) and verification.get("status", "pass") == "pass"
            and (manifest["type"] != "explanations" or manifest.get("review_status") == "pass"))


def seal_page(root, page, manifest, link, source_snapshot):
    generation = "files-" + manifest["revision"]
    allowed = {"index.html", generation, ".artifact.json", GC_RECEIPT}
    if any(child.name not in allowed for child in page.iterdir()):
        raise ValueError("Page contains files outside the TigerKit publication: " + ", ".join(sorted(child.name for child in page.iterdir() if child.name not in allowed)))
    fingerprint, _ = tree_snapshot(page, exclude={GC_RECEIPT}, content=True)
    payload = {"version": 1, "id": manifest["id"], "url": link["url"],
               "root": str(page), "revision": manifest["revision"], "tree": fingerprint,
               "source_tree": source_snapshot,
               "ready": ready_for_gc(manifest)}
    write_page_receipt(root, page, payload)


def write_page_receipt(root, page, payload):
    atomic(page / GC_RECEIPT, json_bytes({"payload": payload, "signature": gc_sign(root, payload, create=True)}))


def oa_trash_path():
    result = subprocess.run(["open-artifacts", "home"], capture_output=True, text=True,
                            encoding="utf-8", timeout=30, check=True)
    home = Path(result.stdout.strip())
    if not home.is_absolute() or "\n" in result.stdout.strip() or not safe(home).is_dir():
        raise ValueError("invalid Open Artifacts home")
    return safe(home / "trash")


def deleted_registration(trash, url, page):
    key = OA_URL.fullmatch(url)[1]
    path = safe(trash / (key + ".json"))
    if not exists(path):
        raise ValueError("OA deletion record could not be confirmed")
    raw = regular(path).read_bytes()
    record = json.loads(raw)
    if (not isinstance(record, dict)
            or (record.get("id"), record.get("type"), record.get("root")) != (key, "page", str(page))):
        raise ValueError("OA deletion record does not match this Page")
    return hashlib.sha256(raw).hexdigest()


def page_receipt(root, page, url):
    receipt_path = safe(page / GC_RECEIPT)
    if not exists(receipt_path):
        raise ValueError("TigerKit registration ownership record is missing")
    regular(receipt_path)
    receipt = json.loads(receipt_path.read_bytes())
    body = receipt["payload"]
    if (not isinstance(body, dict) or not hmac.compare_digest(gc_sign(root, body), receipt["signature"])
            or body.get("version") != 1 or body.get("url") != url
            or body.get("root") != str(page) or page_directory(root, body["id"]) != page):
        raise ValueError("TigerKit Page ownership could not be verified")
    return body


class OAInspectionError(RuntimeError):
    """The OA backend did not complete a requested inspection."""


def gc_oa_inventory():
    try:
        return oa_inventory(strict=True)
    except GC_ERRORS as error:
        raise OAInspectionError(f"Open Artifacts inventory failed: {error}") from error


def verified_page(root, page, url):
    body = page_receipt(root, page, url)
    if body.get("ready") is not True:
        raise ValueError("production or registration verification is pending or failed")
    try:
        answer = oa_call("read", url=url, path=GC_RECEIPT)
    except GC_ERRORS as error:
        raise OAInspectionError(f"Open Artifacts ownership lookup failed: {error}") from error
    if answer.get("path") != GC_RECEIPT or answer.get("sha256") != file_digest(page / GC_RECEIPT).hex():
        raise ValueError("OA did not confirm the TigerKit ownership record")
    return body


def path_identity(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return info.st_dev, info.st_ino


def related_oa_root(rows, path, url):
    target = path_identity(path)
    ancestors = {identity for parent in path.parents if (identity := path_identity(parent)) is not None}
    for row in rows:
        if row["url"] == url:
            continue
        other = Path(row["root"]).resolve()
        if path == other or path in other.parents or other in path.parents:
            return True
        other_id = path_identity(other)
        if target == other_id and target is not None or other_id in ancestors:
            return True
        if target is not None and any(path_identity(parent) == target for parent in other.parents):
            return True
    return False


class PageMediaReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.frames = set()
        self.videos = set()
        self.has_base = False
        self.in_player_data = False
        self.in_offline_data = False
        self.offline_data = {}
        self.download_links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base" and "href" in attrs:
            self.has_base = True
        elif tag == "iframe" and attrs.get("src"):
            self.frames.add(attrs["src"])
        elif tag == "script":
            self.in_player_data = attrs.get("id") == "fp-data" and attrs.get("type") == "application/json"
            self.in_offline_data = (attrs.get("id") == "tk-offline-media"
                                    and attrs.get("type") == "application/json")
        elif tag in {"video", "source", "a"}:
            keys = ("href",) if tag == "a" else ("src", "data-src", "data-video-src", "data-media-src")
            self.videos.update(attrs[key] for key in keys if attrs.get(key))
            if tag == "a" and attrs.get("download") and attrs.get("href"):
                self.download_links.append((attrs["download"], attrs["href"]))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_player_data = False
            self.in_offline_data = False

    def handle_data(self, data):
        if self.in_offline_data:
            try:
                payload = json.loads(data)
                if isinstance(payload, dict):
                    self.offline_data.update(payload)
            except ValueError:
                pass
        if self.in_player_data:
            try:
                player = json.loads(data)
            except ValueError:
                return
            if isinstance(player, dict) and isinstance(player.get("video_url"), str):
                self.videos.add(player["video_url"])

    def embedded_downloads(self):
        result = {}
        for filename, href in self.download_links:
            payload = self.offline_data.get(href, href)
            if not isinstance(payload, str) or not payload.startswith("data:video/mp4;base64,"):
                continue
            digest = hashlib.sha256(base64.b64decode(payload.split(",", 1)[1], validate=True)).digest()
            if filename in result and result[filename] != digest:
                raise ValueError("embedded downloads have conflicting filenames")
            result[filename] = digest
        return result


def page_media(html):
    parser = PageMediaReferences()
    parser.feed(regular(safe(html)).read_text(encoding="utf-8"))
    parser.close()
    return parser


def page_reference(page, html, reference):
    try:
        url = urlsplit(reference)
        path = unquote(url.path)
        if url.scheme or url.netloc or not path or path.startswith("/"):
            return None
        relative = posixpath.normpath(posixpath.join(html.parent.relative_to(page).as_posix(), path))
        return within(page, relative)
    except (OSError, ValueError, RuntimeError):
        return None


def missing_page_videos(page):
    pending, seen, missing = [page / "index.html"], set(), set()
    while pending:
        html = pending.pop()
        if html in seen:
            continue
        seen.add(html)
        try:
            parser = page_media(html)
        except (OSError, ValueError, RuntimeError, AssertionError):
            continue
        if parser.has_base:
            continue
        for reference in parser.frames:
            path = page_reference(page, html, reference)
            if path is not None and path.suffix.lower() in HTML_TYPES:
                pending.append(path)
        for reference in parser.videos:
            payload = parser.offline_data.get(reference)
            if isinstance(payload, str) and payload.startswith("data:video/"):
                continue
            path = page_reference(page, html, reference)
            if path is not None and path.suffix.lower() in VIDEO_TYPES | {".ogv", ".m3u8"}:
                try:
                    if not exists(path):
                        missing.add(path.relative_to(page).as_posix())
                except OSError:
                    continue
    return sorted(missing)


def gc_missing_video_pages(copies, rows):
    pages = []
    for row in sorted(rows, key=lambda row: row["url"]):
        page = Path(row["root"])
        if page.parent != copies or row.get("type") != "page":
            continue
        try:
            link = page_link(row, safe(page))
        except GC_ERRORS:
            continue
        missing = missing_page_videos(page)
        if missing:
            pages.append({"title": row.get("title") or row["url"], "view_url": link["view_url"],
                          "missing_files": missing})
    return pages


def gc_inventory(root, trash, *, report_missing_videos=False):
    rows = gc_oa_inventory()
    by_url = {row["url"]: row for row in rows}
    copies = root / ".open-artifacts"
    candidates, protected, known = [], {}, set()
    counts = {"normal": 0, "local_orphans": 0, "oa_orphans": 0, "protected": 0}

    def protect(name, path, reason):
        item = str(path.relative_to(root))
        reason = str(reason).replace(f"{path}/", "").replace(f"{root}/", "")
        protected.setdefault(reason, []).append([item] if name == item else [item, name])

    for kind in sorted(KINDS):
        parent = safe(root / kind)
        if not exists(parent):
            continue
        for folder in sorted(parent.iterdir()):
            if folder.name.startswith("."):
                continue
            ident = f"{kind}/{folder.name}"
            name = ident
            try:
                _, manifest, _ = read_manifest(root, ident, require_primary=True)
                name = manifest["title"]
                page = page_directory(root, ident)
                link = manifest.get("open_artifacts")
                url = link.get("url") if isinstance(link, dict) else None
                if not isinstance(url, str) or not OA_URL.fullmatch(url) or not ready_for_gc(manifest):
                    raise ValueError("production or registration not confirmed")
                if url in by_url:
                    row = by_url[url]
                    if row["type"] != "page" or related_oa_root(rows, page, url):
                        raise ValueError("OA registration has an invalid or shared root")
                    page_link(row, page)
                    counts["normal"] += 1
                    known.add(url)
                    continue
                assets = manifest.get("page_assets", [])
                if not isinstance(assets, list):
                    raise ValueError("invalid Page asset list")
                for asset in assets:
                    regular(within(folder, asset))
                evidence = deleted_registration(trash, url, page)
                owner = page_receipt(root, page, url)
                if owner["revision"] != manifest["revision"] or owner.get("ready") is not True:
                    raise ValueError("current TigerKit revision was not successfully registered")
                destination = bundle(root, ident, True)
                if (related_oa_root(rows, page, url) or related_oa_root(rows, folder, url)
                        or related_oa_root(rows, destination, url) or exists(destination)):
                    raise ValueError("shared Page path or TigerKit trash destination already exists")
                if tree_snapshot(folder, exclude={MANIFEST})[0] != owner.get("source_tree"):
                    raise ValueError("TigerKit source changed after registration")
                snapshot, size = tree_snapshot(folder)
                counts["local_orphans"] += 1
                candidates.append({"id": ident, "url": url, "name": name, "path": str(folder),
                                   "reason": "OA deletion record matched", "action": "trash_local",
                                   "bytes": size, "reclaim_bytes": 0, "snapshot": snapshot,
                                   "revision": manifest["revision"], "deletion": evidence})
            except GC_ERRORS as error:
                protect(name, folder, error)

    for row in sorted(rows, key=lambda row: row["url"]):
        url, page = row["url"], Path(row["root"])
        if url in known or not page.is_relative_to(copies):
            continue
        name = row.get("title", url)
        try:
            if page.parent != copies or row["type"] != "page" or related_oa_root(rows, page, url):
                raise ValueError("Page root is not exclusive to the TigerKit publication")
            page_link(row, safe(page))
            body = page_receipt(root, page, url)
            if body.get("ready") is not True:
                raise ValueError("production or registration verification is pending or failed")
            ident = body["id"]
            if exists(bundle(root, ident)) or exists(bundle(root, ident, True)):
                raise ValueError("TigerKit original exists or is in its trash")
            published, _ = tree_snapshot(page, exclude={GC_RECEIPT}, content=True)
            if published != body["tree"]:
                raise ValueError("published files changed after registration")
            files = {}
            snapshot, size = tree_snapshot(page, entries=files)
            counts["oa_orphans"] += 1
            candidates.append({"id": ident, "url": url, "name": name, "path": str(page),
                               "reason": "verified TigerKit Page without an original",
                               "action": "unregister_and_remove_copy", "bytes": size,
                               "reclaim_bytes": size, "snapshot": snapshot,
                               "oa_updated": row["updatedAt"], "files": files})
        except GC_ERRORS as error:
            protect(name, page, error)

    counts["protected"] = sum(map(len, protected.values()))
    result = {"counts": counts, "root": str(root), "items": candidates,
              "protected": [{"reason": reason, "count": len(items), "items": items}
                            for reason, items in protected.items()],
              "estimated_reclaim_bytes": sum(item["reclaim_bytes"] for item in candidates)}
    if report_missing_videos:
        pages = gc_missing_video_pages(copies, rows)
        result.update(missing_video_page_count=len(pages), missing_video_pages=pages)
    return result


def confirm_inactive_registration(url):
    try:
        oa_call("read", url=url, limit=1)
    except OAResponseError as error:
        if error.code == "not_found":
            return
        raise OAInspectionError(f"Open Artifacts registration lookup failed: {error}") from error
    except GC_ERRORS as error:
        raise OAInspectionError(f"Open Artifacts registration lookup failed: {error}") from error
    raise ValueError("OA registration was restored or is still active")


def gc_apply_item(root, trash, state, plan_id, item, current_items):
    token = OA_URL.fullmatch(item["url"])[1]
    checkpoint = state / f"{plan_id}-{token}.json"
    previous = json.loads(regular(safe(checkpoint)).read_bytes()) if exists(checkpoint) else {}
    if previous.get("done"):
        return {"status": "already_processed", "reclaimed_bytes": 0}

    path, action, url = Path(item["path"]), item["action"], item["url"]
    rows = gc_oa_inventory()
    registration = next((row for row in rows if row["url"] == url), None)
    page = page_directory(root, item["id"])
    if related_oa_root(rows, page, url) or related_oa_root(rows, path, url):
        raise ValueError("path is shared by another OA registration")
    if action == "trash_local":
        destination = bundle(root, item["id"], True)
        if related_oa_root(rows, destination, url):
            raise ValueError("TigerKit trash destination is shared by another OA registration")
        if previous.get("moving") and not exists(path) and exists(destination):
            if read_manifest(root, item["id"], True)[1]["revision"] != item["revision"]:
                raise ValueError("TigerKit trash destination changed")
            rebuild(root)
        else:
            confirm_inactive_registration(url)
            owner = page_receipt(root, page, url)
            if (registration or current_items.get((action, url)) != item
                    or tree_snapshot(path)[0] != item["snapshot"]
                    or deleted_registration(trash, url, page) != item["deletion"]
                    or owner["revision"] != item["revision"] or owner.get("ready") is not True):
                raise ValueError("item changed since approval")
            selection = {"action": "trash", "version": 1,
                         "items": [{"id": item["id"], "revision": item["revision"]}]}
            atomic(checkpoint, json_bytes({"moving": True}))
            apply(root, selection, True)
        atomic(checkpoint, json_bytes({"done": True}))
        return {"status": "processed", "reclaimed_bytes": 0}

    if not shutil.rmtree.avoids_symlink_attacks:
        raise ValueError("safe recursive removal is unavailable")
    if exists(bundle(root, item["id"])) or exists(bundle(root, item["id"], True)):
        raise ValueError("TigerKit original reappeared")
    web_share = previous.get("web_share")
    if registration:
        if (previous.get("unregistered") or current_items.get((action, url)) != item
                or registration["type"] != "page" or registration.get("updatedAt") != item["oa_updated"]
                or tree_snapshot(path)[0] != item["snapshot"]):
            raise ValueError("item changed since approval")
        page_link(registration, page)
        verified_page(root, page, url)
        rows = gc_oa_inventory()
        current = next((row for row in rows if row["url"] == url), {})
        identity_fields = ("root", "type", "updatedAt", "owner")
        if (any(current.get(key) != registration.get(key) for key in identity_fields)
                or related_oa_root(rows, path, url)
                or exists(bundle(root, item["id"])) or exists(bundle(root, item["id"], True))
                or tree_snapshot(path)[0] != item["snapshot"]):
            raise ValueError("item changed before OA unregistration")
        atomic(checkpoint, json_bytes({"attempted": True}))
        try:
            reply = oa_call("delete", url=url)
        except GC_ERRORS as error:
            if isinstance(error, OAResponseError) and error.code in {"not_found", "not_granted"}:
                raise
            raise OAInspectionError(f"Open Artifacts unregistration failed: {error}") from error
        if reply.get("deleted") != url:
            raise OAInspectionError("OA did not confirm unregistration")
        web_share = reply.get("web_share")
        atomic(checkpoint, json_bytes({"unregistered": True, "web_share": web_share}))
    elif not previous.get("unregistered"):
        if not previous.get("attempted"):
            raise ValueError("OA registration changed since approval")
        # Recover a delete whose reply was lost only with a positive deletion record.
        deleted_registration(trash, url, page)
        atomic(checkpoint, json_bytes({"unregistered": True}))
    pending = safe(state / f"{plan_id}-{token}-copy")
    rows = gc_oa_inventory()
    if (any(row["url"] == url for row in rows) or related_oa_root(rows, pending, "")
            or related_oa_root(rows, path, "")):
        raise ValueError("OA registration reappeared or copy is shared")
    confirm_inactive_registration(url)
    if exists(bundle(root, item["id"])) or exists(bundle(root, item["id"], True)):
        raise ValueError("TigerKit original reappeared after OA unregistration")
    if exists(path):
        if exists(pending) or tree_snapshot(path)[0] != item["snapshot"]:
            raise ValueError("published copy changed after approval")
        atomic(checkpoint, json_bytes({"unregistered": True, "web_share": web_share}))
        path.rename(pending)

    reclaimed = 0
    if exists(pending):
        remaining = {}
        _, reclaimed = tree_snapshot(pending, entries=remaining)
        for name, identity in remaining.items():
            approved = item["files"].get(name)
            # Renames and partial removal change directory times, but preserve directory IDs.
            if approved is None or (identity[:2] != approved[:2] if len(identity) == 3
                                    else identity != approved):
                raise ValueError("held copy changed: " + name)
        if exists(bundle(root, item["id"])) or exists(bundle(root, item["id"], True)):
            raise ValueError("TigerKit original reappeared before removing the copy")
        shutil.rmtree(pending)
    atomic(checkpoint, json_bytes({"done": True}))
    return {"status": "processed", "reclaimed_bytes": reclaimed,
            **({"web_share": web_share} if web_share else {})}


def gc_summary(item):
    internal = {"files", "snapshot", "revision", "deletion", "oa_updated"}
    return {key: value for key, value in item.items() if key not in internal}


def gc_command(root, plan_id, confirmed):
    if confirmed != bool(plan_id):
        raise ValueError("GC apply requires both the displayed plan ID and --confirm")
    trash = oa_trash_path()
    current = gc_inventory(root, trash, report_missing_videos=not plan_id)
    candidates = current["items"]
    current["items"] = [gc_summary(item) for item in candidates]
    if not plan_id:
        if candidates:
            plan = {"version": 1, "root": str(root), "oa_trash": str(trash), "items": candidates}
            plan_id = gc_sign(root, plan, create=True)
            target = gc_state(root) / (plan_id + ".json")
            if not exists(target):
                atomic(target, json_bytes(plan))
            current["plan_id"] = plan_id
        return current

    if not re.fullmatch(r"[0-9a-f]{64}", plan_id):
        raise ValueError("invalid GC plan ID")
    state = gc_state(root)
    plan = json.loads(regular(safe(state / (plan_id + ".json"))).read_bytes())
    if (not hmac.compare_digest(gc_sign(root, plan), plan_id) or plan["root"] != str(root)
            or plan["oa_trash"] != str(trash) or plan["version"] != 1):
        raise ValueError("GC plan or environment changed")

    items = {(item["action"], item["url"]): item for item in candidates}
    succeeded, failed = [], []
    blocked = None
    for item in plan["items"]:
        if blocked:
            failed.append({**gc_summary(item), "error": blocked})
            continue
        try:
            result = gc_apply_item(root, trash, state, plan_id, item, items)
            succeeded.append({**gc_summary(item), **result})
        except GC_ERRORS as error:
            if isinstance(error, (OAInspectionError, subprocess.TimeoutExpired)):
                blocked = str(error)
            token = OA_URL.fullmatch(item["url"])[1]
            checkpoint = state / f"{plan_id}-{token}.json"
            unregistered = False
            if exists(checkpoint):
                try:
                    unregistered = bool(json.loads(regular(safe(checkpoint)).read_bytes()).get("unregistered"))
                except GC_ERRORS:
                    pass
            failed.append({**gc_summary(item), "error": str(error), "unregistered": unregistered})
    return {**current, "plan_id": plan_id, "succeeded": succeeded, "failed": failed,
            "reclaimed_bytes": sum(item["reclaimed_bytes"] for item in succeeded)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("rebuild")
    capture = sub.add_parser("capture-source")
    capture.add_argument("--cwd", required=True, type=Path)
    r=sub.add_parser("register")
    r.add_argument("--id", required=True)
    r.add_argument("--title", help="required for new artifacts; defaults to the saved title on re-registration")
    r.add_argument("--project", help="defaults to the saved project on re-registration")
    r.add_argument("--entry", required=True)
    r.add_argument("--thumbnail");r.add_argument("--studio")
    r.add_argument("--primary")
    r.add_argument("--source")
    r.add_argument("--from-dir", type=Path, help="absolute directory containing the files to register")
    r.add_argument("--update-revision", metavar="REVISION", help="replace the revision the feedback was given on (must match \"revision\" in artifact.json), keeping its Page ID")
    r.add_argument("--review-status", choices=("pass", "unverifiable"))
    r.add_argument("--review-reason")
    r.add_argument("--page-asset", action="append")
    r.add_argument("--export",action="append",required=True);r.add_argument("--tag",action="append")
    verify = sub.add_parser("record-page-verification")
    verify.add_argument("--id", required=True)
    verify.add_argument("--revision", required=True)
    verify.add_argument("--view-url", required=True)
    observed = verify.add_mutually_exclusive_group(required=True)
    observed.add_argument("--playback", choices=("stopped", "looped", "failed"),
                          help="observed result of playing the registered Page with sound muted")
    observed.add_argument("--media-check", metavar="FILE",
                          help="JSON that check-media.mjs printed for the view URL, covering every video; - reads stdin")
    verify.add_argument("--expect-loop", action="store_true", help="the user requested looping")
    verify.add_argument("--reason", help="observed failure, including a failed or incorrect download")
    verify.add_argument("--original", help="embedded download filename or registered video path relative to the bundle")
    verify.add_argument("--downloaded", type=Path, help="video actually downloaded from the verified Page")
    for name in ("inspect","apply"):
        q=sub.add_parser(name);q.add_argument("request",type=Path)
        if name=="apply":q.add_argument("--confirm",action="store_true")
    gc = sub.add_parser("gc", help="preview or apply a fixed artifact garbage collection plan")
    gc.add_argument("--apply", metavar="PLAN_ID", help="apply the previously displayed plan")
    gc.add_argument("--confirm", action="store_true", help="confirm the exact previously displayed plan")
    a=p.parse_args()
    try:
        if a.command == "capture-source":
            print(json.dumps(production_source(a.cwd), ensure_ascii=True))
            return
        if getattr(a, "media_check", None) is not None:
            # Read before taking the library lock: a piped check can still be playing videos.
            a.media_check = json.loads(sys.stdin.read() if a.media_check == "-" else Path(a.media_check).read_text(encoding="utf-8"))
            if not isinstance(a.media_check, dict):
                raise ValueError("--media-check must be the JSON object check-media.mjs printed")
        root=private_dir(ROOT)
        with locked(root):
            if a.command=="rebuild":result=rebuild(root)
            elif a.command=="register":result=register(root,a)
            elif a.command == "gc":result=gc_command(root, a.apply, a.confirm)
            elif a.command=="record-page-verification":result=record_page_verification(root,a)
            else:
                req=json.loads(regular(safe(a.request)).read_text(encoding="utf-8"))
                if req.get("action") not in {"export","trash","restore"}:raise ValueError("unsupported action")
                if a.command=="inspect":result={"action":req["action"],"items":[{"path":str(f),"title":m["title"],"type":m["type"]} for f,m in selected(root,req)]}
                else:result=apply(root,req,a.confirm)
        print(json.dumps(result,ensure_ascii=False))
        if a.command == "gc" and result.get("failed"):
            return 1
        if a.command == "record-page-verification" and result["page_verification"]["status"] == "fail":
            return 1
    except GC_ERRORS as e:
        p.exit(1,str(e)+"\n")

if __name__=="__main__":raise SystemExit(main())
