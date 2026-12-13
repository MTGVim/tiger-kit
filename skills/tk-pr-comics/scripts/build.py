"""Build a standalone PR comic. Python 3.10+, standard library only."""

import argparse
import base64
import gzip
import html
import json
import math
import re
import shutil
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
INK = "#211f31"
PLOTS = {
    "추가": ["필요", "제약", "아이디어", "새 기능", "사용 결과"],
    "버그 수정": ["증상", "원인", "아이디어", "수정", "재검증"],
    "기능 개선": ["불편", "원인", "아이디어", "개선", "달라진 점"],
    "리팩터링": ["유지할 동작", "기존 구조", "설계", "구조 변경", "동작 확인"],
}
COLORS = ["#f5c7bc", "#c7d6f8", "#ffdc81", "#d8cdf3", "#a9e6d4"]
ELLIPSE = ET.parse(ASSETS / "comical/speechBubble.svg").find(".//{*}ellipse")
# The upstream editor's invisible content-holder has duplicate ids. Only its outline is needed.
STAR = re.search(r'\sd="([^"]+)"', (ASSETS / "comical/shoutBubble.svg").read_text())[1]


def group(transform, content):
    return f'<g transform="{transform}">{content}</g>'


@lru_cache(maxsize=1)
def font():
    with gzip.open(ASSETS / "jua.json.gz", "rt", encoding="utf8") as f:
        return json.load(f)


class Lettering:
    def __init__(self, doc):
        self.rounded = doc.get("font", "jua") == "jua"
        self.outlines = {}
        self.highlights = doc.get("highlights", True)
        self.rough = doc.get("rough", True) and bool(shutil.which("node"))
        self.shapes = []

    def stroke(self, d, color, width):
        if self.rough:
            self.shapes.append((d, width))
            d = f"@rough-{len(self.shapes)}@"
        return f'<path d="{d}" stroke="{color}" fill="none" stroke-width="{width}"/>'

    def finish(self, body):
        if self.shapes:
            result = subprocess.run(
                ["node", str(ROOT / "scripts/rough.cjs")],
                input=json.dumps(self.shapes),
                text=True,
                capture_output=True,
                check=True,
                timeout=30,
            )
            paths = json.loads(result.stdout)
            body = re.sub(
                r'd="@rough-(\d+)@"', lambda m: 'd="' + paths[int(m[1]) - 1] + '"', body
            )
        return "<defs>" + "".join(self.outlines.values()) + "</defs>" + body


def rect(x, y, w, h, fill, r=12, stroke=0):
    base = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
    if (fill == INK and w > 300) or stroke:
        d = (
            f"M{x + r} {y} H{x + w - r} q{r} 0 {r} {r} V{y + h - r} q0 {r} {-r} {r} "
            f"H{x + r} q{-r} 0 {-r} {-r} V{y + r} q0 {-r} {r} {-r} Z"
        )
        return base + style.stroke(d, INK, stroke or 2)
    return base


def text(x, y, value, size, width, color=INK, center=False):
    parts = re.split(r"\*\*(.+?)\*\*", value)
    plain = "".join(parts)
    rounded = (
        style.rounded
        and color == INK
        and not any(v in plain for v in (".md", "--", "/tk-"))
    )
    em, letters = font() if rounded else (1, {})

    def advance(c):
        return (
            letters[c][0] / em
            if c in letters
            else (
                1
                if unicodedata.east_asian_width(c) in "WF"
                else 0.34
                if c == " "
                else 0.65
            )
        )

    units = sum(map(advance, plain))
    size = min(size + (1 if rounded else 0), int(width / max(1, units)))
    if size < 19:
        raise ValueError("한 줄을 나누거나 컷을 추가하세요. " + value)
    if center:
        x -= units * size / 2
    if not rounded:
        spans = "".join(
            f'<tspan fill="{("#ffe17c" if color != INK else "#984018") if j % 2 and style.highlights else color}">{html.escape(part)}</tspan>'
            for j, part in enumerate(parts)
        )
        return (
            f'<text x="{x}" y="{y}" font-weight="700" font-size="{size}">{spans}</text>'
        )
    out = []
    marks = []
    for j, part in enumerate(parts):
        if not part:
            continue
        highlight = j % 2 and style.highlights
        paint = ("#ffe17c" if color != INK else "#ffe170") if highlight else color
        length = sum(map(advance, part)) * size
        if highlight and color == INK:
            marks.append(
                style.stroke(
                    f"M{x:.2f} {y - size * 0.27:.2f} l{length:.2f} -1",
                    paint,
                    size * 0.61,
                )
            )
            paint = INK
        for c in part:
            if c in letters:
                key = f"j{ord(c)}"
                if letters[c][1]:
                    style.outlines[key] = f'<path id="{key}" d="{letters[c][1]}"/>'
                    out.append(
                        f'<use xlink:href="#{key}" fill="{paint}" transform="translate({x:.2f} {y}) scale({size / em} {-size / em})"/>'
                    )
            else:
                out.append(
                    f'<text x="{x}" y="{y}" font-size="{size}" fill="{paint}">{html.escape(c)}</text>'
                )
            x += advance(c) * size
    return (
        '<g aria-label="'
        + html.escape(plain, quote=True)
        + '">'
        + "".join(marks + out)
        + "</g>"
    )


def actor(i, s, x, y, z, flip):
    body = ""
    for kind in ("emotion", "pose"):
        angle = s.get("angle", "straight")
        if not all(re.fullmatch("[a-z0-9]+", v) for v in (angle, s[kind])):
            raise ValueError("Invalid asset")
        raw = (ASSETS / "dee" / angle / kind / (s[kind] + ".svg")).read_text()
        raw = re.sub(r"^.*?<svg[^>]*>", "", raw, flags=re.S).split("</svg>")[0]
        prefix = f"dee{i}{kind}"
        for token in ('id="', "url(#", 'href="#'):
            raw = raw.replace(token, token + prefix)
        body += raw
    return group(
        f"translate({x} {y}) scale({-z if flip else z} {z}) translate(-250 -170)", body
    )


def balloon(x, y, w, h, lines, tip, shout):
    if not 1 <= len(lines) <= 3:
        raise ValueError("말풍선마다 1~3줄을 사용하세요.")
    style = f'fill="white" stroke="{INK}" stroke-width="3" vector-effect="non-scaling-stroke"'
    if shout:
        shape = f'<path d="{STAR}" {style}/>'
    else:
        attrs = " ".join(f'{a}="{ELLIPSE.get(a)}"' for a in ("cx", "cy", "rx", "ry"))
        shape = f"<ellipse {attrs} {style}/>"
    result = group(
        f"translate({x - w / 2} {y - h / 2}) scale({w / 100} {h / 100}) translate(0 -197)",
        shape,
    )
    if not shout:
        # Curve toward the speaker with a perpendicular midpoint offset, reduced near either axis.
        tx, ty = tip
        sign = 1 if tx > x else -1
        a = x + sign * w * 0.332
        b = y + h * 0.366
        dx, dy = tx - a, ty - b
        bend = 0.2 * min(abs(dx), abs(dy)) / max(1, abs(dx), abs(dy))
        mx, my = a + dx / 2 - dy * bend * sign, b + dy / 2 + dx * bend * sign
        result += f'<path d="M{a - 15} {b - 10} Q{mx - 5} {my} {tx} {ty} Q{mx + 6} {my + 11} {a + 15} {b - 10}" fill="white" stroke="{INK}" stroke-width="3"/>'
    for j, line in enumerate(lines):
        result += text(
            x,
            y + 8 + (j - (len(lines) - 1) / 2) * 32,
            line,
            26,
            w * (0.49 if shout else 0.81),
            center=True,
        )
    return result


def scene(i, s, plot, badges):
    stage = s["stage"] - 1
    lines = s["lines"]
    if stage not in range(5):
        raise ValueError("stage 1–5")
    kind = s["shot"]
    right = kind in ("right", "close")
    w = 920
    h = 308
    content = rect(0, 0, w, h, COLORS[stage], 0)
    if kind == "close":
        content += '<path d="M654 0 H920 V308 H573Z" fill="#ffaf68" stroke="#211f31" stroke-width="4"/>'
    if kind == "idea":
        for j in range(26):
            a = j * math.pi / 13
            content += group(
                f"translate(158 168) rotate({a * 180 / math.pi})",
                '<path d="M140 0 L920 -65 L920 65Z" fill="#fff1b6"/>',
            )
    label = (
        "배경"
        if s.get("intro")
        else "기대 결과"
        if stage == 4 and s.get("expected")
        else plot[stage]
    )
    if badges:
        content += rect(15, 13, 170, 40, INK, 20) + text(
            100, 41, f"{i + 1:02}  {label}", 21, 147, "white", True
        )
    notes = s.get("notes", [])
    if kind == "compare":
        before, after = s["before"], s["after"]
        if len(before) != len(after) or not 1 <= len(before) <= 3 or len(lines) != 1:
            raise ValueError("비교할 입력을 같은 순서로 1~3줄 배치하세요.")
        content += text(204, 43, lines[0], 26, 698)
        for col, values in enumerate((before, after)):
            x = 23 + col * 465
            content += rect(x, 65, 409, 171, INK, 13)
            content += text(
                x + 19,
                100,
                s.get("labels", ["변경 전", "변경 후"])[col],
                22,
                360,
                ["#ffada1", "#a4efd3"][col],
            )
            for j, v in enumerate(values):
                content += text(
                    x + 19, 113 + 112 * (j + 0.5) / len(values) + 7, v, 22, 372, "white"
                )
        content += text(460, 166, "→", 32, 48, center=True)
        content += text(460, 282, s["why"], 24, 864, center=True)
    elif kind == "screen":
        content += text(208, 45, s["lines"][0], 27, 685)
        if len(s["lines"]) != 1 or not 1 <= len(notes) <= 4:
            raise ValueError("화면 컷은 제목 한 줄과 본문 1~4줄")
        content += rect(36, 76, 848, 205, INK)
        for j, v in enumerate(notes):
            content += text(
                65,
                76 + 205 * (j + 0.5) / len(notes) + 8,
                v,
                25,
                790,
                ["#b7eddc", "#fff", "#ffe091", "#fff"][j],
            )
    else:
        if kind not in ("left", "right", "close", "idea"):
            raise ValueError(kind)
        if len(notes) > 2:
            raise ValueError("설명은 두 줄까지")
        x = (
            (798 if s["pose"] == "pointingright" else 764)
            if right
            else (123 if s["pose"] == "pointingright" else 154)
        )
        content += actor(
            i,
            s,
            x,
            176 if kind == "close" else (181 if not right else 158),
            1.96
            if kind == "close"
            else (1.05 if s["pose"] == "pointingright" else 1.26),
            right,
        )
        cx = 300 if right else 596
        shout = s.get("shout", False)
        if shout and len(s["lines"]) > 2:
            raise ValueError("외침은 두 줄까지")
        cy = 132 if right else 100
        height = 137 if right else 160
        if not notes:
            cy = 169
            height = 208
        content += balloon(
            cx,
            cy,
            526 if kind == "close" else 561,
            height,
            s["lines"],
            (x - 115 if right else x + 112, 212),
            shout,
        )
        if notes:
            left = cx - 276
            content += rect(left, 213, 552, 79, INK, 10)
            for j, v in enumerate(notes):
                content += text(
                    left + 17,
                    213 + 79 * (j + 0.5) / len(notes) + 8,
                    v,
                    23,
                    516,
                    "#fff4cc" if j == 0 else "white",
                )
    return (
        f'<clipPath id="frame{i}"><rect width="{w}" height="{h}" rx="15"/></clipPath><g clip-path="url(#frame{i})">{content}</g>'
        + rect(0, 0, w, h, "none", 15, 4)
    )


def compact(i, s, plot, badges, side, slant):
    """A dedicated portrait composition keeps lettering at reading size."""
    stage = s["stage"] - 1
    lines = s["lines"]
    lines = s["lines"]
    notes = s.get("notes", [])
    if len(notes) > 1 or not 1 <= len(lines) <= 3 or s["shot"] in ("screen", "compare"):
        raise OverflowError
    if s.get("shout") and len(lines) > 2:
        raise OverflowError
    mid = 227 + side * 460
    cx = mid + (10 if side else -10) if slant else mid
    content = rect(0, 0, 920, 406, COLORS[stage], 0)
    if s["shot"] == "idea":
        for j in range(20):
            content += group(
                f"translate({mid} 300) rotate({18 * j})",
                '<path d="M70 0 L490 -44 L490 44Z" fill="#fff2bd"/>',
            )
    if badges:
        label = (
            "배경"
            if s.get("intro")
            else "기대 결과"
            if stage == 4 and s.get("expected")
            else plot[stage]
        )
        content += rect(mid - 84, 12, 168, 39, INK, 20) + text(
            mid, 39, f"{i + 1:02}  {label}", 21, 146, "white", True
        )
    is_close = s["shot"] == "close"
    ax = mid + (-35 if side else 27)
    ay = 287
    content += actor(i, s, ax, ay, 1.28 if is_close else 1.00, side == 1)
    h = 143 if len(lines) == 3 else 126
    content += balloon(
        cx,
        62 + h / 2,
        385,
        h,
        lines,
        (ax - 85 if side else ax + 85, 234),
        s.get("shout", False),
    )
    if notes:
        content += rect(mid - 180, 348, 360, 44, INK, 9) + text(
            mid, 378, notes[0], 22, 336, "#fff3c8", True
        )
    top = 454 + slant
    bottom = 454 - slant
    outline = (
        f"M2 2 H{top} L{bottom} 404 H2Z"
        if not side
        else f"M{top + 12} 2 H918 V404 H{bottom + 12}Z"
    )
    return (
        f'<clipPath id="cut{i}"><path d="{outline}"/></clipPath><g clip-path="url(#cut{i})">{content}</g>'
        + style.stroke(outline, INK, 3.4)
    )


def rows(scenes, plot, badges):
    i = 0
    while i < len(scenes):
        split = scenes[i].get("pair")
        if split and i + 1 < len(scenes):
            slant = {"diagonal": 28, "straight": 0, "reverse": -28}[split]
            try:
                row = "".join(
                    compact(i + j, scenes[i + j], plot, badges, j, slant)
                    for j in range(2)
                )
            except (OverflowError, ValueError):
                pass
            else:
                yield row, 422
                i += 2
                continue
        yield scene(i, scenes[i], plot, badges), 324
        i += 1


def build(d):
    basis = d.get("basis")
    if (
        not isinstance(basis, dict)
        or basis.get("kind") not in ("user", "issue", "pr", "code", "test")
        or not all(
            isinstance(basis.get(k), str) and basis[k].strip()
            for k in ("source", "purpose")
        )
    ):
        raise ValueError(
            "변경 목적과 근거가 필요합니다. 자료로 파악할 수 없다면 사용자에게 변경 목적을 먼저 물어보세요."
        )
    global style
    style = Lettering(d)
    scenes = d["scenes"]
    plot = PLOTS[d["plot"]]
    if [s["stage"] for s in scenes] != sorted(s["stage"] for s in scenes) or set(
        s["stage"] for s in scenes
    ) != set(range(1, 6)):
        raise ValueError(
            "플롯의 다섯 단계를 순서대로 포함하세요. 한 단계에 여러 컷을 쓸 수 있습니다."
        )
    layout = list(rows(scenes, plot, d.get("badges", True)))
    try:
        header = text(21, 56, d["title"], 37, 665) + text(710, 53, d["pr"], 22, 225)
        y = 84
    except ValueError:
        import textwrap

        labels = textwrap.wrap(d["pr"], width=45)
        header = text(21, 56, d["title"], 37, 915)
        for idx, label in enumerate(labels):
            header += text(22, 90 + idx * 30, label, 22, 915)
        y = 84 + len(labels) * 30
    height = y + 12 + sum(h for _, h in layout)
    body = rect(0, 0, 960, height, "#fffaf0", 0) + header
    for row, h in layout:
        body += group(f"translate(20 {y})", row)
        y += h
    body = style.finish(body)
    credit = "Dee by Ramya Mylavarapu (CC0), Comicgen. Comical-JS balloon outlines adapted for static SVG.\n"
    credit += "\n".join(
        (ROOT / "licenses" / name).read_text()
        for name in ["comical.txt", "comic.txt", "jua.txt", "rough.txt"]
    )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="{height}" viewBox="0 0 960 {height}" font-family="Apple SD Gothic Neo,Malgun Gothic,Noto Sans CJK KR,sans-serif" stroke-linejoin="round" stroke-linecap="round"><title>{html.escape(d["title"])}</title><metadata>{html.escape(credit)}</metadata>{body}</svg>'
    ET.fromstring(svg)
    return svg


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("story", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    doc = json.loads(args.story.read_text())
    css = (
        ROOT.parent / "tk-explain/references/html/assets/artifact-components.css"
    ).read_text()
    svg = build(doc)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "comic.svg").write_text(svg)
    data = base64.b64encode(svg.encode()).decode()
    title = html.escape(doc["title"], quote=True)
    (args.output / "index.html").write_text(
        f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>{css}body{{margin:0;background:var(--tk-stage)}}img{{display:block;margin:auto;width:100%;max-width:960px}}</style><img alt="{title}" src="data:image/svg+xml;base64,{data}"></html>'
    )
