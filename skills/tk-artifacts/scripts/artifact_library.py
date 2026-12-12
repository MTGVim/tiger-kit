#!/usr/bin/env python3
"""One-shot local artifact library with installed-owner validation for direct media."""
from __future__ import annotations
import argparse
import base64
import contextlib
import hashlib
import importlib.util
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import posixpath
import re
import runpy
import shutil
import subprocess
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
    if m.get("id") != ident or m.get("type") != ident.split("/")[0]:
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
        raise ValueError(f"{action}: {result.get('error') or response.returncode}")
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


def oa_inventory():
    page = oa_call("list", scope="all")
    artifacts = list(page["artifacts"])
    total = page.get("total", 0)
    seen = set()
    while cursor := page.get("next_cursor"):
        if not isinstance(cursor, str) or cursor in seen:
            raise ValueError("Open Artifacts returned an invalid inventory cursor")
        seen.add(cursor)
        page = oa_call("list", scope="all", cursor=cursor)
        artifacts.extend(page["artifacts"])
    if len(artifacts) < total:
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


def register_page(root, folder, manifest, missing_primary, requested_assets):
    page_type = "open-artifacts://type/page"
    entry = (None if missing_primary else manifest.get("primary")) or manifest["entry"]
    page = page_directory(root, manifest["id"])
    matches = [item for item in oa_inventory()
               if item.get("root") == str(page)]
    if len(matches) > 1 or (matches and matches[0].get("type") != "page"):
        raise ValueError("conflicting Open Artifacts registration")
    link = page_link(matches[0], page) if matches else None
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
    if suffix in {".html", ".htm"}:
        offline_gallery = b"<!-- tigerkit-offline-gallery-media -->\n"
        with regular(within(folder, entry)).open("rb") as stream:
            if stream.read(len(offline_gallery)) == offline_gallery:
                raise ValueError("register gallery-web.html as --primary or use the split gallery; list its media with --page-asset")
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
    with tempfile.TemporaryDirectory(prefix=".page-", dir=page.parent) as staging:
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
        if not page.exists():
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
        if link is None:
            link = page_link(oa_call(
                "publish", title=manifest["title"], type_url=page_type,
                capabilities={}, open="never", folder=str(page),
            ), page)
    # After switching index.html the previous generation is no longer needed.
    for old in page.iterdir():
        if old.name != version and re.fullmatch(r"files-[0-9a-f]{32}", old.name):
            shutil.rmtree(safe(old))
    return link, assets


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


def copy_for_registration(root, folder, source, manifest):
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
        files[name] = regular(within(source, name))

    if folder.exists():
        # Existing IDs keep their original bytes when a registration is retried.
        for name, original in files.items():
            registered = within(folder, name)
            if not registered.exists() or file_digest(registered) != file_digest(original):
                raise ValueError(f"Registered file differs: {name}; choose a new artifact ID")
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
        raise ValueError("artifact folder must exist under the home library; pass --from-dir to register a legacy bundle")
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
    m = {"id":args.id,"type":args.id.split("/")[0],"title":title,"project":project,"entry":args.entry,"thumbnail":args.thumbnail,"studio":args.studio,"exports":args.export,"tags":args.tag,"created":previous.get("created",now()),"updated":now(),"revision":uuid.uuid4().hex}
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
    copied = source_folder is not None and copy_for_registration(root, folder, source_folder, selected_files)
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
    result = {"id": args.id, "entry": str(within(folder, m["entry"])), "manifest": str(path)}
    try:
        link, assets = register_page(root, folder, m, missing_primary, requested_assets)
        m.update(open_artifacts=link, page_assets=assets)
        entry = (None if missing_primary else m.get("primary")) or m["entry"]
        suffix = Path(entry).suffix.lower()
        if m["type"] in {"motions", "videos"} and (
            suffix in VIDEO_TYPES or (suffix in HTML_TYPES and
                any(Path(name).suffix.lower() in VIDEO_TYPES for name in [*m["exports"], *assets]))
        ):
            m["page_verification"] = {
                "status": "pending", "revision": m["revision"], "view_url": link["view_url"],
            }
        atomic(path, json_bytes(m))
        result["open_artifacts"] = link
        if "page_verification" in m:
            result["page_verification"] = m["page_verification"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        result["open_artifacts_error"] = str(error)
        try:
            result.update(rebuild(root))
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as index_error:
            result["local_index_error"] = str(index_error)
    return result

def record_page_verification(root, args):
    folder, manifest, missing_primary = read_manifest(root, args.id)
    receipt = manifest.get("page_verification")
    link = manifest.get("open_artifacts", {})
    if (not re.fullmatch(r"[0-9a-f]{32}", args.revision) or receipt is None
            or receipt["revision"] != args.revision or manifest["revision"] != args.revision
            or receipt["view_url"] != args.view_url or link.get("view_url") != args.view_url):
        raise ValueError("video Page verification requires the current registered revision and view URL")

    published_files = page_directory(root, args.id) / ("files-" + args.revision)
    if not safe(published_files).is_dir():
        raise ValueError("registered Page files are no longer current")

    result = {"revision": args.revision, "view_url": args.view_url, "checked_at": now()}
    reason = (args.reason or "").strip()
    if args.playback == "failed":
        if not reason or args.downloaded or args.original:
            raise ValueError("failed Page verification requires --reason without download evidence")
        result.update(status="fail", reason=reason)
    elif args.expect_loop != (args.playback == "looped"):
        result.update(status="fail", reason=f"unexpected playback ending: {args.playback}")
    else:
        if reason or not args.original or not args.downloaded:
            raise ValueError("passing Page verification requires --original and --downloaded")
        entry = (None if missing_primary else manifest.get("primary")) or manifest["entry"]
        if (args.original not in [entry, *manifest["exports"], *manifest.get("page_assets", [])]
                or Path(args.original).suffix.lower() not in VIDEO_TYPES):
            raise ValueError("--original must be a video registered with the Page")
        expected = file_digest(within(published_files, args.original))
        if (file_digest(within(folder, args.original)) != expected
                or file_digest(safe(args.downloaded)) != expected):
            result.update(status="fail", reason="downloaded video differs from the original or the registered Page copy")
        else:
            result.update(status="pass", muted_playback=args.playback,
                          download={"original": args.original, "sha256": expected.hex()})
    manifest["page_verification"] = result
    atomic(folder / MANIFEST, json_bytes(manifest))
    return {"id": args.id, "manifest": str(folder / MANIFEST), "page_verification": result}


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
    r.add_argument("--thumbnail",default="");r.add_argument("--studio",default="")
    r.add_argument("--primary")
    r.add_argument("--source")
    r.add_argument("--from-dir", type=Path, help="absolute directory containing the files to register")
    r.add_argument("--review-status", choices=("pass", "unverifiable"))
    r.add_argument("--review-reason")
    r.add_argument("--page-asset", action="append")
    r.add_argument("--export",action="append",required=True);r.add_argument("--tag",action="append",default=[])
    verify = sub.add_parser("record-page-verification")
    verify.add_argument("--id", required=True)
    verify.add_argument("--revision", required=True)
    verify.add_argument("--view-url", required=True)
    verify.add_argument("--playback", choices=("stopped", "looped", "failed"), required=True,
                        help="observed result of playing the registered Page with sound muted")
    verify.add_argument("--expect-loop", action="store_true", help="the user requested looping")
    verify.add_argument("--reason", help="observed failure, including a failed or incorrect download")
    verify.add_argument("--original", help="expected original video, relative to the bundle")
    verify.add_argument("--downloaded", type=Path, help="video actually downloaded from the verified Page")
    for name in ("inspect","apply"):
        q=sub.add_parser(name);q.add_argument("request",type=Path)
        if name=="apply":q.add_argument("--confirm",action="store_true")
    a=p.parse_args()
    try:
        if a.command == "capture-source":
            print(json.dumps(production_source(a.cwd), ensure_ascii=True))
            return
        root=private_dir(ROOT)
        with locked(root):
            if a.command=="rebuild":result=rebuild(root)
            elif a.command=="register":result=register(root,a)
            elif a.command=="record-page-verification":result=record_page_verification(root,a)
            else:
                req=json.loads(regular(safe(a.request)).read_text(encoding="utf-8"))
                if req.get("action") not in {"export","trash","restore"}:raise ValueError("unsupported action")
                if a.command=="inspect":result={"action":req["action"],"items":[{"path":str(f),"title":m["title"],"type":m["type"]} for f,m in selected(root,req)]}
                else:result=apply(root,req,a.confirm)
        print(json.dumps(result,ensure_ascii=False))
        if a.command == "record-page-verification" and result["page_verification"]["status"] == "fail":
            return 1
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.exit(1,str(e)+"\n")

if __name__=="__main__":raise SystemExit(main())
