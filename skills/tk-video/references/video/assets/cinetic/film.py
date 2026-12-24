#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "numpy==2.5.5",
#   "opencv-python-headless==5.1.0.95",
#   "skia-python==144.1",
#   "uharfbuzz==0.57.0",
# ]
# ///
"""Draw scenes.py on the times in timing.py with the Cinetic Studio tools in vendor/.

  uv run --no-project film.py still intro@2.4 outro@0.5       PNG stills in stills/
  uv run --no-project film.py still intro@2.4 outro@0.5 --sheet   and stills/contact-sheet.png with all of them
  uv run --no-project film.py still --cues intro outro        every sentence start and both ends of these scenes
  uv run --no-project film.py still thumbnail                 a scenes.py function outside the timeline
  uv run --no-project film.py render preview.mp4 --from 1 --to 4 --scale 0.5
  uv run --no-project film.py render picture.mp4              the whole picture, without sound,
                                                              and this project's code in .source/picture.mp4/

Made by make_film_project.py, which writes this file again on every run. Edit scenes.py instead.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import multiprocessing
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "vendor/cinetic-studio/scripts")]
# "from film import paint" in scenes.py must get this module, not a second copy of it.
sys.modules["film"] = sys.modules[__name__]

import cv2
import lettering
import numpy as np
import skia
import stage

import timing

FONT = ROOT / "fonts/pretendard-regular.otf"
CHUNK = 240
OUTSIDE = {"start_s": 0, "duration_s": 0, "at_s": []}  # a still that is not in the film, such as a thumbnail


class _GlyphPaths:
    """skia-python's getPaths leaves out glyphs without an outline, so every letter after a space
    moved one place and the last ones disappeared. Reading glyphs one by one keeps the count."""

    def __init__(self, font):
        self.font = font

    def getPaths(self, glyphs):
        return [self.font.getPath(glyph) or skia.Path() for glyph in glyphs]


_instance = lettering._instance


@lru_cache(maxsize=24)
def _whole_instance(*key):
    shaper, font, em = _instance(*key)
    return shaper, _GlyphPaths(font), em


lettering._instance = _whole_instance
lettering.FontReport.blocked = False  # Cinetic refuses serif and script faces; the film's direction chooses the face


def paint(color="#111111", alpha=1.0, stroke=0.0):
    """An antialiased fill, or a round stroke when stroke is a width."""
    value = color.lstrip("#")
    red, green, blue = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    made = skia.Paint(AntiAlias=True, Color=skia.Color(red, green, blue, round(255 * min(1, max(0, alpha)))))
    if stroke:
        made.setStyle(skia.Paint.kStroke_Style)
        made.setStrokeWidth(stroke)
        made.setStrokeCap(skia.Paint.kRound_Cap)
    return made


class Scene:
    """What a scene function gets: t seconds into the scene, T and frame in the film, and drawing helpers."""

    width, height, fps = timing.WIDTH, timing.HEIGHT, timing.FPS

    def __init__(self, canvas, ident, t, frame):
        row = timing.SCENES.get(ident, OUTSIDE)
        self.canvas, self.id, self.frame, self.T = canvas, ident, frame, t
        self.t = max(0.0, t - row["start_s"])
        self.at, self.duration = row["at_s"], row["duration_s"]

    def text(self, words, x, y, size, color="#111111", *, align=0.5, alpha=1.0, font=FONT, middle=True):
        """One line of text. y is the middle of the visible ink, or the baseline with middle=False."""
        placed = lettering.shape(str(font), words).place(size, x, y, align=align, center_ink=middle)
        if alpha > 0:
            self.canvas.drawPath(placed.path, paint(color, alpha))
        return placed

    def image(self, pixels, x, y, width, height, alpha=1.0):
        """Draw an RGB or straight-alpha RGBA uint8 array, such as a 3D view this film computed."""
        if pixels.shape[2] == 3:
            pixels = np.dstack([pixels, np.full(pixels.shape[:2], 255, np.uint8)])
        picture = skia.Image.fromarray(np.ascontiguousarray(pixels), colorType=skia.kRGBA_8888_ColorType,
                                       alphaType=skia.kUnpremul_AlphaType)
        self.canvas.drawImageRect(picture, skia.Rect.MakeXYWH(x, y, width, height),
                                  skia.SamplingOptions(skia.FilterMode.kLinear), paint(alpha=alpha))


import scenes  # after the names it can import from this file


def first_frames():
    return {ident: round(row["start_s"] * timing.FPS) for ident, row in timing.SCENES.items()}


def drawer(scale, only=None):
    width, height = (round(side * scale / 2) * 2 for side in (timing.WIDTH, timing.HEIGHT))
    starts = sorted(first_frames().items(), key=lambda row: row[1])

    def draw(t, frame):
        # The frame picks the scene, so shutter samples never show a neighbour across a cut.
        ident = only or [name for name, first in starts if first <= frame][-1]
        pixels = np.zeros((height, width, 4), np.uint8)
        with skia.Surface(pixels, colorType=skia.kRGBA_8888_ColorType) as canvas:
            canvas.clear(skia.ColorWHITE)
            canvas.scale(width / timing.WIDTH, height / timing.HEIGHT)
            getattr(scenes, ident)(canvas, Scene(canvas, ident, t, frame))
        return pixels[:, :, :3].copy()

    return draw, width, height


def inputs():
    """Every project file a scene could read. Saved frames are reused only while all of these stay the same."""
    kept = []
    for path in ROOT.rglob("*"):
        parts = path.relative_to(ROOT).parts
        made = (parts[0] in ("work", "stills") or "__pycache__" in parts or any(part.startswith(".") for part in parts)
                or path.suffix == ".mp4" and parts[0] != "assets")
        if not made and path.is_file():
            kept.append(path)
    return sorted(kept)


def samples():
    return getattr(scenes, "SAMPLES", 1)


def still(moment, folder):
    ident, _, second = moment.partition("@")
    offset = float(second or 0)
    if ident in timing.SCENES:
        row = timing.SCENES[ident]
        if not 0 <= offset < row["duration_s"]:
            raise ValueError(f"{ident} lasts {row['duration_s']} s, so {offset} s is outside it")
        frame = min(round((row["start_s"] + offset) * timing.FPS), round((row["start_s"] + row["duration_s"]) * timing.FPS) - 1)
        draw, _, _ = drawer(1)
        count = samples()
        image = stage.expose(draw, frame, timing.FPS, count(frame / timing.FPS) if callable(count) else count,
                             cut=frame in first_frames().values())
        name = f"{ident}-{offset:g}.png"
    elif ident.isidentifier() and getattr(getattr(scenes, ident, None), "__module__", None) == "scenes" and not second:
        draw, _, _ = drawer(1, ident)
        image = draw(0, 0)
        name = f"{ident}.png"
    else:
        raise ValueError(f"no scene {moment!r}; scenes: {', '.join(timing.SCENES)}")
    folder.mkdir(parents=True, exist_ok=True)
    return save(np.dstack([image, np.full(image.shape[:2], 255, np.uint8)]), folder / name), image


def save(pixels, path):
    skia.Image.fromarray(pixels, colorType=skia.kRGBA_8888_ColorType).save(str(path), skia.kPNG)
    return path


def stills(moments, folder, sheet, name="contact-sheet.png"):
    """Save each still. With sheet, also tile them in the given order, each under its own name."""
    columns = min(len(moments), 3 if timing.WIDTH >= timing.HEIGHT else 5)
    width, label = min(1920 // columns, timing.WIDTH), 32
    height = round(width * timing.HEIGHT / timing.WIDTH)
    pixels = np.full((-(-len(moments) // columns) * (height + label), width * columns, 4), 255, np.uint8)
    for index, moment in enumerate(moments):
        path, image = still(moment, folder)
        if not sheet:
            print(path)
            continue
        x, y = index % columns * width, index // columns * (height + label)
        pixels[y + label:y + label + height, x:x + width, :3] = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)
        with skia.Surface(pixels, colorType=skia.kRGBA_8888_ColorType) as canvas:
            Scene(canvas, "", 0, 0).text(moment, x + 8, y + label / 2, 20, align=0)
    if sheet:
        # No still can take this name: scene names have no hyphen.
        print(save(pixels, folder / name))


def cues(idents, folder):
    """Tile each scene just after every sentence starts and at both ends, where an empty screen hides."""
    for ident in idents or timing.SCENES:
        if ident not in timing.SCENES:
            raise ValueError(f"no scene {ident!r}; scenes: {', '.join(timing.SCENES)}")
        row = timing.SCENES[ident]
        end = max(0, row["duration_s"] - 1 / timing.FPS)
        offsets = sorted({round(min(second, end), 3) for second in (0, *(at + .3 for at in row["at_s"]), end)})
        moments = [f"{ident}@{offset:g}" for offset in offsets]
        for index in range(0, len(moments), 12):  # more than 12 tiles are too small to read
            number = f"-{index // 12 + 1}" if len(moments) > 12 else ""
            stills(moments[index:index + 12], folder, True, f"contact-sheet-{ident}{number}.png")


def code():
    """This project's own Python files and their contents."""
    paths = [path.relative_to(ROOT) for path in inputs()]
    return {part: (ROOT / part).read_bytes() for part in paths if part.suffix == ".py" and part.parts[0] != "vendor"}


def keep_source(name, files):
    """Save the code a finished film was drawn with, so the next version cannot lose this one."""
    base = ROOT / ".source"
    folder, number = base / name, 2
    while folder.exists():
        folder, number = base / f"{name}-{number}", number + 1
    for part, content in files.items():
        (folder / part).parent.mkdir(parents=True, exist_ok=True)
        (folder / part).write_bytes(content)


def part(job):
    first, last, scale, folder = job
    draw, width, height = drawer(scale)
    path = Path(folder) / f"{first:07d}.mp4"
    stage.render(draw, path, timing.DURATION, width, height, timing.FPS, samples(), start=first, stop=last,
                 cuts=first_frames().values(), threads=2, cache=ROOT / "work/parts", chunk=CHUNK, inputs=inputs())
    return path, last - first


def render(out, first, last, scale, jobs):
    total = round(timing.DURATION * timing.FPS)
    first, last = round(first * timing.FPS), total if last is None else round(last * timing.FPS)
    if not 0 <= first < last <= total or not 0 < scale <= 1:
        raise ValueError(f"the film lasts {timing.DURATION} s; give 0 <= --from < --to and 0 < --scale <= 1")
    if out.exists():
        raise ValueError(f"{out} exists; give a new name")
    drawn = code()
    out.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="join-", dir=ROOT / "work") as folder:
        work = [(at, min(at + CHUNK, last), scale, folder) for at in range(first, last, CHUNK)]
        with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
            parts = list(pool.map(part, work))
        if len(parts) == 1:
            shutil.move(parts[0][0], out)
        else:
            stage._assemble(parts, Path(folder), out, timing.FPS, last - first)
    if last - first == total:
        keep_source(out.name, drawn)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("still", help="save single frames")
    one.add_argument("moments", nargs="*", metavar="scene@seconds")
    one.add_argument("--cues", action="store_true",
                     help="take scene names, or none for all, and tile every sentence start and both ends of each scene "
                          "into contact-sheet-<scene>.png")
    one.add_argument("--out", type=Path, default=ROOT / "stills")
    one.add_argument("--sheet", action="store_true", help="also tile the stills into contact-sheet.png and print only its path")
    many = commands.add_parser("render", help="save a silent MP4")
    many.add_argument("out", type=Path)
    many.add_argument("--from", dest="first", type=float, default=0, help="film seconds")
    many.add_argument("--to", dest="last", type=float, help="film seconds")
    many.add_argument("--scale", type=float, default=1)
    many.add_argument("--jobs", type=int, default=4, help="processes drawing at once (default 4)")
    args = parser.parse_args()
    missing = [ident for ident in timing.SCENES if not callable(getattr(scenes, ident, None))]
    try:
        if missing:
            raise ValueError(f"scenes.py needs a function for each scene; missing: {', '.join(missing)}")
        if args.command == "still" and args.cues:
            cues(args.moments, args.out)
        elif args.command == "still":
            if not args.moments:
                raise ValueError("give scene@seconds, or --cues")
            stills(args.moments, args.out, args.sheet)
        else:
            render(args.out, args.first, args.last, args.scale, args.jobs)
            print(args.out)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{type(error).__name__}: {error}\n")


if __name__ == "__main__":
    main()
