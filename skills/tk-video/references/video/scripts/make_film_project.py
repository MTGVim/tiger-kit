#!/usr/bin/env python3
"""Make a picture-only film project from the place_narration.py timeline, or refresh its times.

A new project uses DEFAULT_BACKEND; --backend picks the other one. A folder this script made keeps its backend.
cinetic: pinned Cinetic Studio tools in vendor/, the Korean font, film.py, timing.py and starter scenes.py.
  A later run rewrites only timing.py.
explainroo: video.json, a Korean look with the bundled font, script.md and timing.js; write scenes.js next.
  A later run changes only the scene lengths in script.md and timing.js.
--check: without making anything, check what a cinetic project needs here (uv with film.py's pinned
  packages offline, ffmpeg and ffprobe on PATH with libx264, and the --cinetic copy if given). Exit 1 if not ready.
"""

import argparse
import hashlib
import io
import json
import keyword
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

from caption_times import load


# To go back to ExplainRoo for every new film, set this to "explainroo" and follow
# references/explainroo-rollback.md for the documents that name the default.
DEFAULT_BACKEND = "cinetic"

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CINETIC = next(item for item in json.loads(
    (Path(__file__).resolve().parents[3] / "backends.json").read_text(encoding="utf-8"))["backends"]
    if item["name"] == "Cinetic Studio")
ACTIVE = Path.home() / ".local/share/tigerkit/cinetic/current.json"
TEMPLATE = ASSETS / "cinetic/film.py"


def active_version():
    if not ACTIVE.exists():
        return CINETIC
    active = json.loads(ACTIVE.read_text(encoding="utf-8"))
    names = set(re.findall(r'"([\w-]+)==', TEMPLATE.read_text(encoding="utf-8")))
    if (not isinstance(active, dict) or not re.fullmatch("[0-9a-f]{40}", str(active.get("revision")))
            or not re.fullmatch("[0-9a-f]{64}", str(active.get("digest")))
            or not isinstance(active.get("packages"), dict) or set(active["packages"]) != names
            or not all(isinstance(v, str) and re.fullmatch(r"\d+(?:\.\d+)+", v) for v in active["packages"].values())):
        raise ValueError(f"invalid Cinetic version in {ACTIVE}")
    return active


def film_source(version):
    source = TEMPLATE.read_text(encoding="utf-8")
    for package, pin in version.get("packages", {}).items():
        source = re.sub(rf'"{re.escape(package)}==[^"]+"', f'"{package}=={pin}"', source)
    return source


def recorded_copy(source):
    """Return the version recorded next to a project's vendor/cinetic-studio copy."""
    meta = Path(source).resolve().parent / "cinetic.json"
    if not meta.is_file() or meta.is_symlink():
        return None
    data = json.loads(meta.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or not re.fullmatch("[0-9a-f]{40}", str(data.get("revision")))
            or not re.fullmatch("[0-9a-f]{64}", str(data.get("digest")))):
        raise ValueError(f"invalid Cinetic version in {meta}")
    return data


def selected_version(source, ref, candidate=None):
    if candidate:
        return candidate
    if ref:
        return CINETIC
    if source:
        recorded = recorded_copy(source)
        if recorded:
            return recorded
    return active_version()


CINETIC_FONT = ASSETS / "pretendard/pretendard-regular.otf"
CINETIC_SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "shorts": (1080, 1920), "1:1": (1080, 1080)}
CINETIC_MARK = "# Made by make_film_project.py from the timeline. Run it again instead of editing.\n"

FONT = ASSETS / "pretendard-regular.woff2"
MARK = "// Made by make_film_project.py from the timeline. Run it again instead of editing.\n"
HEADING = re.compile(r"##\s+([A-Za-z0-9][A-Za-z0-9_-]*)\s*(?:\{([^}]*)\})?")
# The same split as ExplainRoo's parseAttrs: key=value or key:value, between spaces or commas.
ATTRIBUTE = re.compile(r"""[^\s,=:]+[=:](?:"[^"]*"|'[^']*'|[^\s,]+)|[^\s,]+""")
# The narration, effects and captions come from outside, and every scene starts exactly on its time.
SETTINGS = {"language": "en", "pace": 1, "end": 0, "captions": False, "music": False, "sfx": False,
            "watermark": False, "camera": "still", "transition": "cut", "theme": "korean-look.json",
            "fonts": [{"family": "Pretendard", "src": "assets/fonts/" + FONT.name, "weight": 400}]}


def schedule(timeline, ffmpeg, backend):
    data = load(timeline.resolve(), ffmpeg)
    if data.get("scenes") and backend == "explainroo" and data["fps"] not in (24, 25, 30, 50, 60):
        raise ValueError(f"ExplainRoo renders 24, 25, 30, 50 or 60 fps, not {data['fps']}")
    ids = [scene.get("id") for scene in data.get("scenes", [])]
    if not ids:
        raise ValueError("the timeline needs scenes")
    for ident in ids:
        if not isinstance(ident, str) or not HEADING.fullmatch("## " + ident) or ids.count(ident) > 1:
            raise ValueError(f"every scene needs its own id of letters, digits, _ and -: {ident!r}")
        if backend == "cinetic" and (not ident.isidentifier() or keyword.iskeyword(ident)):
            raise ValueError(f"Cinetic scene ids are Python function names, so use letters, digits and _: {ident!r}")
    return data


def cinetic_files(source, ref, version=None):
    """Read cinetic-studio from a folder or from GitHub, and check every byte unless ref asks for another commit."""
    version = version or selected_version(source, ref)
    commit = ref or version["revision"]
    if source:
        root = source.resolve()
        files = {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
    else:
        url = f"https://codeload.github.com/Leonxlnx/cinetic/tar.gz/{commit}"
        with urllib.request.urlopen(url, timeout=60) as response:
            packed = io.BytesIO(response.read())
        with tarfile.open(fileobj=packed, mode="r:gz") as archive:
            prefix = f"cinetic-{commit}/{CINETIC['path']}/"
            files = {item.name[len(prefix):]: archive.extractfile(item).read() for item in archive
                     if item.isfile() and item.name.startswith(prefix)}
    if any(not name or Path(name).is_absolute() or ".." in Path(name).parts for name in files):
        raise ValueError("unsafe Cinetic archive path")
    digest = hashlib.sha256("".join(
        f"{hashlib.sha256(files[name]).hexdigest()}  {name}\n" for name in sorted(files)).encode()).hexdigest()
    if not files or not ref and digest != version["digest"]:
        detail = f"{source or 'the download'} is not cinetic-studio at {commit[:12]} (digest {digest[:12]})"
        if source:
            detail += "; discard this copy and recreate without --cinetic"
        raise ValueError(detail)
    return files, {"revision": commit, "digest": digest}


def check_cinetic(source):
    """One line per need of a cinetic project, without installing or downloading anything."""
    version = selected_version(source, None)
    head = film_source(version).split("# ///")[1]
    pins = re.findall(r'"([^"]+==[^"]+)"', head)
    results = {"uv": shutil.which("uv")}
    if results["uv"]:
        command = ["uv", "run", "--offline", "--no-project", "--python", "3.12",
                   *(arg for pin in pins for arg in ("--with", pin)), "python", "-c", "import cv2, numpy, skia, uharfbuzz"]
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=120)
            last = " ".join(run.stderr.split())[-300:]
            results["packages"] = "ready" if run.returncode == 0 else f"not ready offline ({last}): " + " ".join(pins)
        except subprocess.TimeoutExpired:
            results["packages"] = "timed out: " + " ".join(pins)
    for name in ("ffmpeg", "ffprobe"):
        results[name] = shutil.which(name)
    if results["ffmpeg"]:
        try:
            encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=30).stdout
            results["libx264"] = " libx264 " in encoders
        except (OSError, subprocess.TimeoutExpired) as error:
            results["libx264"] = False
            results["ffmpeg_error"] = str(error)
    if source:
        try:
            if not (source / "SKILL.md").is_file():
                raise ValueError(f"{source} has no SKILL.md, so it is not a cinetic-studio folder")
            results["cinetic"] = "matches " + cinetic_files(source, None)[1]["digest"][:12]
        except (OSError, ValueError) as error:
            results["cinetic"] = None
            results["cinetic_error"] = str(error)
    else:
        results["cinetic"] = "will download " + version["revision"][:12] + " from GitHub"
    ready = results.get("packages") == "ready" and all(
        results.get(key) for key in ("uv", "ffmpeg", "ffprobe", "libx264", "cinetic"))
    return ready, results


def write_cinetic_times(film, data, size):
    scenes = "".join(
        f"    {json.dumps(scene['id'])}: " + json.dumps({"start_s": scene["start_s"], "duration_s": scene["duration_s"],
                                                        "at_s": [clip["at_s"] for clip in scene.get("clips", [])]}) + ",\n"
        for scene in data["scenes"])
    (film / "timing.py").write_text(
        f"{CINETIC_MARK}WIDTH, HEIGHT, FPS = {size[0]}, {size[1]}, {data['fps']}\n"
        f"DURATION = {data['duration_s']}\nSCENES = {{\n{scenes}}}\n", encoding="utf-8")


def create_cinetic(film, data, title, size, source, ref, *, candidate=None):
    if not title:
        raise ValueError("a new project needs --title")
    if size not in CINETIC_SIZES:
        raise ValueError(f"--size for cinetic is one of {', '.join(CINETIC_SIZES)}, not {size}")
    selected = selected_version(source, ref, candidate)
    files, version = cinetic_files(source, ref, selected)
    if "packages" in selected:
        version["packages"] = selected["packages"]
    with tempfile.TemporaryDirectory(prefix=".film-", dir=film.parent) as tmp:
        made = Path(tmp) / "film"
        for name, content in files.items():
            path = made / "vendor/cinetic-studio" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        (made / "vendor/cinetic.json").write_text(json.dumps(version, indent=2) + "\n", encoding="utf-8")
        (made / "fonts").mkdir()
        shutil.copyfile(CINETIC_FONT, made / "fonts" / CINETIC_FONT.name)
        starters = "".join(
            f"\n\ndef {scene['id']}(c, s):\n    s.text({json.dumps(scene['id'], ensure_ascii=False)}, "
            "s.width / 2, s.height / 2, 80)\n" for scene in data["scenes"])
        (made / "scenes.py").write_text(
            f'"""{title.replace(chr(92), "").replace(chr(34), "")}\n\nOne function per scene. c is the Skia canvas at full size; '
            's has t, T, frame, at, duration, text() and image()."""\n' + starters, encoding="utf-8")
        (made / "film.py").write_text(film_source(selected), encoding="utf-8")
        write_cinetic_times(made, data, CINETIC_SIZES[size])
        made.rename(film)


def refresh_cinetic(film, data):
    head = (film / "timing.py").read_text(encoding="utf-8").splitlines()[1]
    width, height, fps = (json.loads(value) for value in head.partition(" = ")[2].split(", "))
    if fps != data["fps"]:
        raise ValueError(f"timing.py has fps {fps} and the timeline has {data['fps']}; make them equal or use a new folder")
    write_cinetic_times(film, data, (width, height))


def backend_of(film):
    """The backend of a folder this script made; None for a new folder."""
    if not film.exists():
        return None
    for name, mark, backend in (("timing.py", CINETIC_MARK, "cinetic"), ("timing.js", MARK, "explainroo")):
        path = film / name
        if path.is_file() and path.read_text(encoding="utf-8").startswith(mark):
            return backend
    raise ValueError(f"{film} exists and was not made by this script; give a new folder")


def write_times(film, data):
    script, kept = film / "script.md", {}
    title = "# " + json.loads((film / "video.json").read_text(encoding="utf-8"))["title"]
    if script.exists():
        for line in filter(str.strip, script.read_text(encoding="utf-8").splitlines()):
            match = HEADING.fullmatch(line.strip())
            if match:
                kept[match[1]] = [item for item in ATTRIBUTE.findall(match[2] or "") if item[:4] not in ("min=", "min:")]
            elif line.startswith("# "):
                title = line
            else:
                raise ValueError(f"{script} has text besides scene headings, so its lengths were not changed: {line}")
    rows = [title]
    for scene in data["scenes"]:
        attributes = " ".join([f"min={scene['duration_s']}", *kept.get(scene["id"], [])])
        rows.append(f"## {scene['id']} {{{attributes}}}")
    script.write_text("\n\n".join(rows) + "\n", encoding="utf-8")
    scenes = ",\n".join(
        f"  {json.dumps(scene['id'])}: " + json.dumps({"start_s": scene["start_s"], "duration_s": scene["duration_s"],
                                                      "at_s": [clip["at_s"] for clip in scene.get("clips", [])]})
        for scene in data["scenes"])
    (film / "timing.js").write_text(
        f"{MARK}export const duration_s = {data['duration_s']};\nexport const scenes = {{\n{scenes}\n}};\n",
        encoding="utf-8")


def create(film, data, title, size, explainroo):
    if not title:
        raise ValueError("a new project needs --title")
    with tempfile.TemporaryDirectory(prefix=".film-", dir=film.parent) as tmp:
        made = Path(tmp) / "film"
        subprocess.run([explainroo, "init", str(made), "--size", size, "--title", title],
                       capture_output=True, text=True, timeout=120, check=True)
        config = json.loads((made / "video.json").read_text(encoding="utf-8"))
        config.pop("voice", None)
        config.update(SETTINGS, fps=data["fps"])
        (made / "video.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        face = {"family": "Pretendard", "weight": 400}
        (made / "korean-look.json").write_text(
            json.dumps({"extends": "clean", "fonts": {"body": face, "display": face}}, indent=2) + "\n", encoding="utf-8")
        (made / "assets/fonts").mkdir(parents=True)
        shutil.copyfile(FONT, made / "assets/fonts" / FONT.name)
        # init's sample narration and scenes belong to other scene ids.
        (made / "script.md").unlink()
        (made / "scenes.js").unlink()
        write_times(made, data)
        made.rename(film)


def refresh(film, data):
    fps = json.loads((film / "video.json").read_text(encoding="utf-8")).get("fps", 30)
    if fps != data["fps"]:
        raise ValueError(f"video.json has fps {fps} and the timeline has {data['fps']}; make them equal")
    write_times(film, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("film", type=Path, nargs="?", help="project folder to make, or to refresh when this script made it")
    parser.add_argument("--timeline", type=Path)
    parser.add_argument("--check", action="store_true", help="only check this machine for a cinetic project; with --cinetic")
    parser.add_argument("--title", help="used only for a new project")
    parser.add_argument("--size", default="16:9", help="used only for a new project, such as 9:16 or shorts (default 16:9)")
    parser.add_argument("--backend", choices=("cinetic", "explainroo"),
                        help=f"used only for a new project (default {DEFAULT_BACKEND})")
    pick = parser.add_mutually_exclusive_group()
    pick.add_argument("--cinetic", type=Path, metavar="FOLDER",
                      help="copy cinetic-studio from this folder, such as another project's vendor/cinetic-studio, "
                           "instead of downloading the pinned commit from GitHub")
    pick.add_argument("--cinetic-ref", metavar="COMMIT",
                      help="try this full commit of Cinetic Studio in this new project only; vendor/cinetic.json records it")
    parser.add_argument("--explainroo", default="explainroo", help="path of the ExplainRoo CLI this project uses")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    if args.check:
        if args.cinetic_ref:
            parser.error("--check checks the pinned commit; --cinetic-ref is for a new project only")
        ready, results = check_cinetic(args.cinetic)
        print(json.dumps({"ready": ready, **results}, ensure_ascii=False))
        return 0 if ready else 1
    if not args.film or not args.timeline:
        parser.error("give the film folder and --timeline, or --check")
    try:
        found = backend_of(args.film)
        backend = found or args.backend or DEFAULT_BACKEND
        if args.backend and args.backend != backend:
            raise ValueError(f"{args.film} is a {backend} project; give a new folder for {args.backend}")
        data = schedule(args.timeline, args.ffmpeg, backend)
        if args.cinetic_ref and (found or backend != "cinetic" or not re.fullmatch(r"[0-9a-f]{40}", args.cinetic_ref)):
            raise ValueError("--cinetic-ref needs a new cinetic project and a full 40-letter commit")
        if backend == "cinetic" and found:
            refresh_cinetic(args.film, data)
        elif backend == "cinetic":
            create_cinetic(args.film, data, args.title, args.size, args.cinetic, args.cinetic_ref)
        elif found:
            refresh(args.film, data)
        else:
            create(args.film, data, args.title, args.size, args.explainroo)
    except subprocess.CalledProcessError as error:
        stderr = error.stderr if isinstance(error.stderr, str) else error.stderr.decode(errors="replace")
        parser.exit(1, f"{Path(error.cmd[0]).name} failed: {stderr.strip()}\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{type(error).__name__}: {error}\n")
    ids = ", ".join(scene["id"] for scene in data["scenes"])
    print(f"{'refreshed' if found else 'made'} {backend} project {args.film}: {data['duration_s']} s, scenes {ids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
