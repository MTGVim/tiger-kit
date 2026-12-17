"""Code-to-Comics. 대본 순서대로 컷과 그림을 합성한다."""

import sys
from math import sin, cos, pi
from pathlib import Path
from tempfile import NamedTemporaryFile
from html import escape
import shutil, subprocess
from xml.etree import ElementTree as ET

if __name__ == "__main__":
    sys.modules["comic"] = sys.modules[__name__]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import lettering as pr
from comic_layout import Region, marked, lettering, protect, review as review_panels
import warnings


def sibling(name, entry):
    root = Path(__file__).resolve().parents[2] / name
    manifest = root / "SKILL.md"
    path = root / entry
    for resource in (manifest, path):
        if not resource.is_file() or resource.resolve() != resource:
            raise RuntimeError(f"{name} 설치 경로를 확인하세요. {resource}")
    header = manifest.read_text(encoding="utf-8").split("---", 2)
    if (
        len(header) != 3
        or header[0].strip()
        or f"name: {name}" not in header[1].splitlines()
    ):
        raise RuntimeError(f"{name} 스킬 식별자가 다릅니다.")
    return path


_char = sibling("tk-char", "scripts/tigerchar.py")
sys.path.insert(0, str(_char.parent))
from importlib import import_module

if Path(import_module("tigerchar").__file__).resolve() != _char:
    raise ImportError("설치된 tk-char 모듈을 확인하세요.")
from tkchar.drawing import *
from tkchar.drawing import actor as draw_actor


def actor(name, x, y, z=1, *args, speaker=None, **kwargs):
    layer = draw_actor(name, x, y, z, *args, **kwargs)
    return marked(layer, Region("face", speaker or str(name), x, y, 122 * z, 100 * z))


BACKS = "cream studio cafe park night rain sunset burst speed blush dots quiet".split()
MARKS = "spark heart anger sweat idea zz shock rush music drop".split()


def mark(name):
    if name == "spark":
        return sparkle() + g("translate(23 -18) scale(.52)", sparkle("white"))
    if name == "heart":
        return g("scale(2)", heart("#fe6883"))
    if name == "anger":
        return "".join(
            g(
                f"rotate({a})",
                p("M-5 -17Q-5 -5 -17 -5", "none", 5).replace(INK, "#e54b44"),
            )
            for a in range(0, 360, 90)
        )
    if name in ("drop", "sweat"):
        return p("M0 -22C-44 31 39 31 0 -22Z", "#8ed5ff", 3) + e(-5, 6, 3, 4, "white")
    if name == "idea":
        return g("scale(.8)", prop("bulb"))
    if name == "zz":
        return p("M-20 1h15l-15 17h15M4 -23h21L4 -2h21")
    if name == "shock":
        return p(
            "M-9 8L-18 -24L-6 -26L0 6ZM8 9L19 -15L30 -9L14 15ZM20 23L35 17L37 26L20 28Z",
            "#ffd653",
            3,
        )
    if name == "rush":
        return p("M-42 -13H12M-24 0H26M-31 13H7")
    if name == "music":
        return (
            p("M-9 10V-14L15 -21V5M-8 -8L15 -15")
            + e(-15, 12, 8, 6, INK)
            + e(9, 7, 8, 6, INK)
        )
    raise ValueError(name)


PALETTE = {
    "night": ("#26325e", "#766698"),
    "sunset": ("#ff998b", "#ffdf93"),
    "rain": ("#95b5d5", "#e1eef7"),
    "park": ("#85d4ee", "#effdfb"),
    "studio": ("#fee3ba", "#fff7e2"),
    "cafe": ("#a4ddd4", "#fff5cd"),
    "burst": ("#ffd04f", "#fff6bc"),
    "blush": ("#ffb8c9", "#fff4ef"),
    "speed": ("#8adae6", "#dcfbfc"),
    "cream": ("#fff3db", "#fffbef"),
    "dots": ("#cfc1f8", "#fcf1fc"),
    "quiet": ("#e3e9ff", "#ffffff"),
}


def stage(name, w, h):
    s = box(0, 0, w, h, "url(#bg-" + name + ")", 0)
    if name in ("night", "sunset", "park", "rain"):
        if name != "rain":
            s += e(w * 0.78, h * 0.28, 51, 51, "#fff3ba")
            if name == "night":
                s += e(w * 0.78 - 18, h * 0.28 - 15, 45, 45, "#414070")
                for i in range(31):
                    s += g(
                        f"translate({(i * 187) % w} {(i * i * 57) % (h * 0.7)}) scale({0.13 + i % 4 * 0.07})",
                        sparkle("white"),
                    )
        if name != "night":
            for x, y in [(45, h * 0.28), (w * 0.6, h * 0.39), (w * 0.94, h * 0.23)]:
                s += g(
                    f"translate({x} {y})",
                    p(
                        "M-78 0Q-84 -25 -56 -24Q-41 -65 -10 -32Q19 -45 32 -18Q74 -22 78 0Z",
                        "#fffdf0",
                        0,
                    ),
                )
        if name == "park":
            for j, c in enumerate(("#8ecbad", "#60ac90", "#bedd78")):
                for x in range(-40, w + 120, 90):
                    s += e(x + j * 30, h * 0.74 + j * 40 + sin(x) * 18, 85, 74, c)
            s += box(0, h * 0.82, w, h * 0.2, "#e4ed9f", 0)
            for i in range(25):
                s += e(
                    i * 103 % w,
                    h * 0.82 + (i * 87) % (h * 0.18),
                    5,
                    3,
                    "#fffdee" if i % 2 else "#ffb469",
                )
        else:
            for j, col in enumerate(
                ("#65557a", "#483f64")
                if name == "night"
                else ("#ae8898", "#866c83")
                if name == "sunset"
                else ("#95aec4", "#6c8fa1")
            ):
                for x in range(-10, w + 70, 66):
                    y = h * (0.49 + j * 0.2 + 0.2 * abs(sin(x * 47 + j)))
                    s += box(x, y, 67, h, col, 0)
                    for i in range(3):
                        s += box(
                            x + 10 + 18 * i,
                            y + 11,
                            9,
                            16,
                            "#ffd78b" if i != 1 else "#cbc2d0",
                            1,
                        )
            s += box(
                0, h * 0.84, w, h * 0.16, "#635a77" if name == "night" else "#d4ccce", 0
            )
            if name == "rain":
                for i in range(92):
                    s += p(f"M{i * 83 % w} {i * 167 % h}l-9 22", "none", 2).replace(
                        INK, "#e3f6ff"
                    )
    if name in ("cafe", "studio"):
        s += box(28, 32, w * 0.52, h * 0.6, "#fffdf4", 8, 3) + box(
            41, 45, w * 0.52 - 26, h * 0.6 - 26, "#b4e4ff", 3
        )
        s += p(
            f"M{w * 0.26 + 28} 34v{h * 0.6}M29 {h * 0.3 + 30}h{w * 0.52}", "none", 7
        ).replace(INK, "#fffcf3")
        s += box(w * 0.64, h * 0.39, w * 0.39, 12, "#c07c58", 3, 3) + g(
            f"translate({w * 0.85} {h * 0.39 - 38})", prop("plant")
        )
        for i in range(3):
            s += box(
                w * 0.66 + i * 15,
                h * 0.39 - 50 - i * 6,
                14,
                50 + i * 6,
                ["#fa987e", "#ffe388", "#91a9ec"][i],
                2,
                2,
            )
        s += box(0, h * 0.71, w, h * 0.3, "#e7ae7e", 0) + box(
            0, h * 0.71, w, 10, "#c08360", 0
        )
        for i in range(4):
            s += box(0, h * 0.77 + i * h * 0.075, w, 2, "#d19367", 0)
        if name == "cafe":
            s += "".join(
                box(x, -50, 60, 114, "#ef8776" if x % 120 else IVORY, 25, 2)
                for x in range(0, w + 50, 60)
            )
    if name == "burst":
        for a in range(0, 360, 15):
            s += g(
                f"translate({w / 2} {h * 0.61}) rotate({a})",
                p("M110 0L940 -83L940 83Z", "#ffac49", 0),
            )
    if name == "speed":
        for i in range(32):
            s += p(
                f"M0 {i * h / 32}l{(97 * i) % (w * 0.74)} -18L0 {i * h / 32 + 6}Z",
                "white",
                0,
            )
    if name in ("blush", "dots"):
        s += (
            '<g opacity=".46">'
            + "".join(
                e(x + 20 * (j % 2), j * 40, 6, 6, IVORY)
                for j in range(h // 40 + 2)
                for x in range(0, w + 40, 40)
            )
            + "</g>"
        )
    return s


def fx(name, x, y, z=1, turn=0):
    return g(f"translate({x} {y}) rotate({turn}) scale({z})", mark(name))


def word(value, x, y, size=37, turn=0, color=INK, rim="white", width=530):
    def draw(i):
        t = pr.text(0, 0, value, size, width, pr.INK, True).replace(pr.INK, color)
        halo = "".join(
            g(
                f"translate({3 * cos(j * pi / 4)} {3 * sin(j * pi / 4)})",
                t.replace(color, rim),
            )
            for j in range(8)
        )
        return g(f"translate({x} {y}) rotate({turn})", halo + t)

    actual, units, *_ = pr.measure(value, size, width)
    return marked(draw, lettering(value, x, y, units * actual, actual, turn))


def label(value, x, y, size=27, *, color=INK, width=540):
    """중심 좌표와 기준선을 지정해 화면·소품의 글자를 붙인다."""
    def draw(_):
        return pr.text(x, y, value, size, width, color, True, use_outlines=True)

    actual, units, *_ = pr.measure(value, size, width, color, use_outlines=True)
    return marked(draw, lettering(value, x, y, units * actual, actual))


def length(t, size):
    import unicodedata

    em, letters = pr.font()
    return (
        sum(
            letters[c][0] / em
            if c in letters
            else 1
            if unicodedata.east_asian_width(c) in "WF"
            else 0.65
            for c in t.replace("**", "")
        )
        * size
    )


def _balloon_lines(value):
    lines = value.split("|")
    if not 1 <= len(lines) <= 4 or not all(lines):
        raise ValueError(value)
    return lines


def _balloon(value, kind, size, width):
    lines = _balloon_lines(value)
    if size < 22:
        raise ValueError(value)
    longest = max(length(t, size) for t in lines)
    w = max(94, longest + 57) if width is None else width
    if kind == "shout" and width is None:
        w = max(200, longest * 1.66 + 56)
    h = len(lines) * size * 1.19 + 35 + (32 if kind == "shout" else 0)

    if longest > w - 22:
        raise ValueError("말풍선 폭을 늘리거나 줄을 나누세요. " + value)
    actual = min(pr.measure(t, size - 1, w - 20)[0] for t in lines)
    return lines, w, h, actual


def say(value, x, y, tip=None, kind="talk", *, size=30, width=None, speaker=None):
    """Bubble coordinates refer to the center. tip is a point in panel coordinates."""

    lines, w, h, actual = _balloon(value, kind, size, width)

    def draw(i):
        if x - w / 2 < 0 or x + w / 2 > 600 or y - h / 2 < 0:
            raise ValueError("Balloon exceeds frame: " + value)
        a, b = x - w / 2, y - h / 2
        fill = {
            "talk": "white",
            "think": "#fffdf3",
            "whisper": "white",
            "shout": "white",
            "caption": "#fff2ad",
            "screen": "#cdf6ff",
        }[kind]
        if kind == "shout":
            s = g(
                f"translate({a} {b}) scale({w / 100} {h / 100}) translate(0 -197)",
                f'<path d="{pr.STAR}" fill="white" stroke="{INK}" stroke-width="3" vector-effect="non-scaling-stroke"/>',
            )
        else:
            s = box(
                a,
                b,
                w,
                h,
                fill,
                min(h * 0.48, w * 0.28) if kind not in ("caption", "screen") else 10,
                3.5,
            )
            if kind == "whisper":
                s = s.replace("<rect ", '<rect stroke-dasharray="7 7" ')
        if tip is not None and kind not in ("caption", "screen", "shout"):
            tx, ty = tip
            x0 = region.tail_x()
            y0 = b + h - 3
            if kind == "think":
                for dx, dy, r in region.dots():
                    s += e(dx, dy, r, r, fill, 2.4)
            else:
                s += p(
                    f"M{x0 - 12} {y0}Q{x0 - 8} {y0 + 12} {tx} {ty}Q{x0 + 10} {y0 + 9} {x0 + 12} {y0}",
                    fill,
                    3,
                )
        return s + "".join(
            pr.text(
                x,
                y + size * 0.32 + (j - (len(lines) - 1) / 2) * size * 1.19,
                t,
                size - 1,
                w - 20,
                pr.INK,
                True,
            )
            for j, t in enumerate(lines)
        )

    has_tail = kind in ("talk", "think", "whisper")
    region = Region(
        "talk" if has_tail or kind == "shout" else "caption",
        value,
        x,
        y,
        w,
        h,
        actual,
        tip if has_tail else None,
        speaker,
        dotted=kind == "think",
    )
    return marked(draw, region)


def _wrap(value, width, size):
    lines = []
    for paragraph in value.split("|"):
        while length(paragraph, size) > width:
            split = max(
                (
                    i
                    for i in range(1, len(paragraph))
                    if paragraph[i] == " " and length(paragraph[:i], size) <= width
                ),
                default=0,
            )
            if not split:
                raise ValueError("긴 낱말은 |로 나누세요. " + value)
            lines.append(paragraph[:split])
            paragraph = paragraph[split + 1 :].lstrip()
        lines.append(paragraph)
    return "|".join(lines)


def scene(bg, cast, *, scenery=(), h=420):
    """같은 배경과 배역의 위치를 유지하고 컷마다 연기와 앞쪽 소품을 바꾼다."""

    def frame(acting, *foreground, gap=22):
        actors = []
        for role, directions in acting.items():
            name, x, y, z = cast[role]
            actors.append(actor(name, x, y, z, speaker=role, **directions))
        return panel(bg, *scenery, *actors, *foreground, h=h, gap=gap)

    return frame


def dialogue(bg, *turns, size=28, zoom=1, gap=22):
    """한두 사람의 (이름, 대사, 표정, 자세)를 순서대로 배치한다."""
    if len(turns) not in (1, 2) or not 0.5 <= zoom <= 1.2 or size < 24:
        raise ValueError("한두 명, 배율 0.5~1.2, 글자 크기 24 이상을 사용하세요.")
    slot = 600 / len(turns)
    wrapped = [_wrap(t[1], slot - 76, size) for t in turns]
    rows = max(t.count("|") + 1 for t in wrapped)
    top = 16 + (rows * size * 1.19 + 35) / 2
    scale = (1 if len(turns) == 1 else 0.82) * zoom
    face_y = top * 2 + max(145 if t[0] == "rami" else 109 for t in turns) * scale + 18
    layers = []
    for i, ((name, _, emotion, pose), line) in enumerate(zip(turns, wrapped)):
        x = slot * (i + 0.5)
        who = str(i + 1)
        layers.append(
            actor(name, x, face_y, scale, emotion, pose, flip=bool(i), speaker=who)
        )
        layers.append(
            say(line, x, top, (x, face_y - 86 * scale), size=size, speaker=who)
        )
    return panel(bg, *layers, h=int(face_y + 145 * scale + 15), gap=gap)


def panel(bg, *layers, h=420, gap=22, cut="round"):
    layers = tuple(layer.fit_caption(0, 0, 600, h)
                   if hasattr(layer, "fit_caption") else layer for layer in layers)
    return bg, layers, h, gap, cut


def credits():
    return "Comical-JS balloon outline. " + "".join(
        (pr.ROOT / "licenses" / n).read_text()
        for n in ("comical.txt", "rough.txt", "jua.txt")
    )


def document(title, body, width, height):
    colors = defs() + "".join(gradient("bg-" + k, *v) for k, v in PALETTE.items())
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}" stroke-linecap="round" stroke-linejoin="round"><title>{escape(title)}</title><metadata>{escape(credits())}</metadata><defs>{colors}</defs>{pr.style.finish(body)}</svg>'
    ET.fromstring(svg)
    return svg


def _heading(title, intro, width, heading):
    if not heading:
        if intro:
            raise ValueError("도입을 넣으려면 제목을 표시하세요.")
        return []
    lines = [(title, 42, 59)]
    if intro:
        body = (_wrap(intro, width - 80, 31) if width is not None else intro).split("|")
        if (
            not isinstance(title, str)
            or not title.strip()
            or len(body) > 3
            or any(not line.strip() for line in body)
        ):
            raise ValueError("제목과 세 줄 이내의 도입을 넣으세요.")
        lines.extend((line, 30, 102 + 40 * i) for i, line in enumerate(body))
    return lines


def review(panels, *, cols=1, viewport=343, minimum=14, title="", intro="", heading=True):
    issues = review_panels(panels, cols=cols, viewport=viewport, minimum=minimum)
    width = cols * 620 + 20
    if not title and not intro:
        return issues
    for line, size, _ in _heading(title, intro, width, heading):
        px = pr.measure(line, size, width - 80)[0] * viewport / width
        if px < minimum:
            issues.append(f"제목·도입 글자가 {px:.2f}px입니다. {line}")
    return issues


def render(title, panels, *, cols=1, paper="#fffaf1", rough=True, heading=True, intro=""):
    if not panels or cols < 1:
        raise ValueError("Empty page")
    pr.style = pr.Lettering({"rough": rough})
    w = cols * 620 + 20
    lines = _heading(title, intro, w, heading)
    y = lines[-1][2] + 29 if lines else 20
    s = "".join(pr.text(w / 2, baseline, line, size, w - 80, pr.INK, True)
                for line, size, baseline in lines)
    for start in range(0, len(panels), cols):
        row = panels[start : start + cols]
        for j, (bg, layers, h, gap, cut) in enumerate(row):
            n = start + j
            outline = {
                "round": f"M17 0H583Q600 0 600 17V{h - 17}Q600 {h} 583 {h}H17Q0 {h} 0 {h - 17}V17Q0 0 17 0Z",
                "slash": f"M0 23L600 0V{h - 23}L0 {h}Z",
                "bleed": f"M0 0H600V{h}H0Z",
                "oval": f"M300 0A300 {h / 2} 0 1 1 299.99 0Z",
            }[cut]
            paint = stage(bg, 600, h) if bg in BACKS else box(0, 0, 600, h, bg, 0)
            paint += "".join(
                layer(f"{n}a{m}") if callable(layer) else layer
                for m, layer in enumerate(layers)
            )
            clip = f'<clipPath id="panel{n}"><path d="{outline}"/></clipPath>'
            stroke = pr.style.stroke(outline, INK, 4) if cut != "bleed" else ""
            s += g(
                f"translate({20 + j * 620} {y})",
                clip + f'<g clip-path="url(#panel{n})">{paint}</g>' + stroke,
            )
        y += max(t[2] + t[3] for t in row)
    return document(title, box(0, 0, w, y, paper, 0) + s, w, y)


def raster(svg, paper=None):
    """한 번 그린 PNG에서 무손실 WebP를 만든다. 긴 웹툰은 PNG로 유지한다."""
    if not shutil.which("rsvg-convert"):
        raise RuntimeError("만화 이미지 출력에 rsvg-convert가 필요합니다.")
    command = ["rsvg-convert", "-w", "960"]
    # 비율에 따라 끝 행이 반투명해지면 브라우저의 PNG 변환에서 색이 반올림된다.
    if paper and paper.startswith("#") and len(paper) in (4, 7):
        command.extend(["--background-color", paper])
    if isinstance(svg, Path):
        command.append(str(svg))
    png = subprocess.run(
        command,
        input=None if isinstance(svg, Path) else svg.encode(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    if not png.startswith(b"\x89PNG\r\n\x1a\n") or len(png) < 24:
        raise ValueError("rsvg-convert의 PNG 출력을 확인하세요.")
    if not shutil.which("cwebp") or int.from_bytes(png[20:24], "big") > 16383:
        return png, None
    try:
        result = subprocess.run(
            ["cwebp", "-quiet", "-lossless", "-exact", "-o", "-", "--", "-"],
            input=png,
            stdout=subprocess.PIPE,
        )
    except OSError as error:
        print(f"cwebp를 실행할 수 없어 PNG를 사용합니다. {error}", file=sys.stderr)
        return png, None
    webp = result.stdout
    if result.returncode or webp[:4] != b"RIFF" or webp[8:16] != b"WEBPVP8L":
        print("무손실 WebP 변환에 실패해 PNG를 사용합니다.", file=sys.stderr)
        return png, None
    return png, webp


def export(file, svg, paper=None):
    """편집 원본과 호환용 PNG를 보존하고 전달할 파일을 반환한다."""
    out = Path(file).with_suffix(".svg")
    image = out.with_suffix(".png")
    compressed = out.with_suffix(".webp")
    for target in (out, image, compressed):
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise ValueError(f"출력 경로를 확인하세요. {target}")
    # 원본 옆에서 변환해야 대본의 상대 이미지 경로가 유지된다.
    tmp = NamedTemporaryFile(dir=out.parent, suffix=".svg", delete=False)
    staged = Path(tmp.name)
    try:
        with tmp:
            tmp.write(svg.encode())
        png, webp = raster(staged, paper)
        if not webp and compressed.exists() and not (out.exists() and image.exists()):
            raise FileExistsError(
                f"기존 WebP와 겹치지 않는 새 경로를 지정하세요. {compressed}"
            )
        image.write_bytes(png)
        if webp:
            compressed.write_bytes(webp)
        else:
            # 다시 그릴 때 이전 회차의 기본 전달본이 남지 않게 한다.
            compressed.unlink(missing_ok=True)
        staged.replace(out)
    finally:
        staged.unlink(missing_ok=True)
    primary = compressed if webp else image
    print("만화", primary, "원본", out)
    return primary


def save(file, title, panels, *, viewport=343, minimum=14, **kw):
    for issue in review(
        panels, cols=kw.get("cols", 1), viewport=viewport, minimum=minimum,
        title=title, intro=kw.get("intro", ""), heading=kw.get("heading", True)
    ):
        warnings.warn(issue, stacklevel=2)
    return export(file, render(title, panels, **kw), kw.get("paper", "#fffaf1"))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="만화 렌더링 환경, 대본 사용 현황과 예시 갤러리")
    parser.add_argument("action", choices=("check", "gallery", "samples", "usage"))
    parser.add_argument("path", nargs="?", type=Path)
    args = parser.parse_args()
    if args.action == "check":
        print(
            "Python",
            sys.version.split()[0],
            "rough",
            bool(shutil.which("node")),
            "PNG",
            bool(shutil.which("rsvg-convert")),
            "WebP",
            bool(shutil.which("cwebp")),
        )
        svg = render(
            "한글 확인",
            [
                panel(
                    "cream",
                    actor("bomi", 150, 220),
                    actor("tobi", 420, 210),
                    say("반가워!", 300, 59),
                )
            ],
        )
        print("SVG OK")
        _, webp = raster(svg)
        print("WebP OK" if webp else "PNG OK")
    elif args.action == "usage":
        from comic_usage import report

        if args.path is None:
            parser.error("검사할 Python 대본 경로를 지정하세요.")
        try:
            report(args.path)
        except (OSError, SyntaxError, UnicodeError, ValueError) as error:
            parser.error(str(error))
    else:
        if not args.path:
            parser.error("새 출력 파일 경로가 필요합니다.")
        if args.action == "samples":
            from collection import samples

            samples(args.path)
        else:
            from gallery import gallery

            gallery(args.path)
