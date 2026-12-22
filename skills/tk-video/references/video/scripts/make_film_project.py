#!/usr/bin/env python3
"""Make a picture-only ExplainRoo project from the place_narration.py timeline, or refresh its times.

A new folder gets video.json, a Korean look with the bundled font, script.md and timing.js; write scenes.js next.
In a folder this script made, only the scene lengths in script.md and timing.js change.
"""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from caption_times import load


FONT = Path(__file__).resolve().parent.parent / "assets/pretendard-regular.woff2"
MARK = "// Made by make_film_project.py from the timeline. Run it again instead of editing.\n"
HEADING = re.compile(r"##\s+([A-Za-z0-9][A-Za-z0-9_-]*)\s*(?:\{([^}]*)\})?")
# The same split as ExplainRoo's parseAttrs: key=value or key:value, between spaces or commas.
ATTRIBUTE = re.compile(r"""[^\s,=:]+[=:](?:"[^"]*"|'[^']*'|[^\s,]+)|[^\s,]+""")
# The narration, effects and captions come from outside, and every scene starts exactly on its time.
SETTINGS = {"language": "en", "pace": 1, "end": 0, "captions": False, "music": False, "sfx": False,
            "watermark": False, "camera": "still", "transition": "cut", "theme": "korean-look.json",
            "fonts": [{"family": "Pretendard", "src": "assets/fonts/" + FONT.name, "weight": 400}]}


def schedule(timeline, ffmpeg):
    data = load(timeline.resolve(), ffmpeg)
    if data.get("scenes") and data["fps"] not in (24, 25, 30, 50, 60):
        raise ValueError(f"ExplainRoo renders 24, 25, 30, 50 or 60 fps, not {data['fps']}")
    ids = [scene.get("id") for scene in data.get("scenes", [])]
    if not ids:
        raise ValueError("the timeline needs scenes")
    for ident in ids:
        if not isinstance(ident, str) or not HEADING.fullmatch("## " + ident) or ids.count(ident) > 1:
            raise ValueError(f"every scene needs its own id of letters, digits, _ and -: {ident!r}")
    return data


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
    timing = film / "timing.js"
    if not timing.is_file() or not timing.read_text(encoding="utf-8").startswith(MARK):
        raise ValueError(f"{film} exists and was not made by this script; give a new folder")
    fps = json.loads((film / "video.json").read_text(encoding="utf-8")).get("fps", 30)
    if fps != data["fps"]:
        raise ValueError(f"video.json has fps {fps} and the timeline has {data['fps']}; make them equal")
    write_times(film, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("film", type=Path, help="project folder to make, or to refresh when this script made it")
    parser.add_argument("--timeline", type=Path, required=True)
    parser.add_argument("--title", help="used only for a new project")
    parser.add_argument("--size", default="16:9", help="used only for a new project, such as 9:16 or shorts (default 16:9)")
    parser.add_argument("--explainroo", default="explainroo", help="path of the CLI this project uses")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    try:
        data = schedule(args.timeline, args.ffmpeg)
        new = not args.film.exists()
        if new:
            create(args.film, data, args.title, args.size, args.explainroo)
        else:
            refresh(args.film, data)
    except subprocess.CalledProcessError as error:
        stderr = error.stderr if isinstance(error.stderr, str) else error.stderr.decode(errors="replace")
        parser.exit(1, f"{Path(error.cmd[0]).name} failed: {stderr.strip()}\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{type(error).__name__}: {error}\n")
    ids = ", ".join(scene["id"] for scene in data["scenes"])
    print(f"{'made' if new else 'refreshed'} {args.film}: {data['duration_s']} s, scenes {ids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
