"""PR Comics lettering and ink helpers. Python 3.10+, standard library only."""

import gzip
import html
import json
import re
import shutil
import subprocess
import unicodedata
from xml.etree import ElementTree as ET
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
INK = "#211f31"
STAR = ET.parse(ASSETS / "comical/shoutBubble.svg").find(".//{*}path").attrib["d"]


def group(transform, content):
    return f'<g transform="{transform}">{content}</g>'


@lru_cache(maxsize=1)
def font():
    with gzip.open(ASSETS / "jua.json.gz", "rt", encoding="utf8") as f:
        return json.load(f)


class Lettering:
    def __init__(self, doc):
        self.rounded = doc.get("font", "jua") == "jua"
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
        # Layers can contain lettering built before the render session began.
        keys = dict.fromkeys(re.findall(r'<use xlink:href="#j([0-9]{1,7})" fill=', body))
        outlines = []
        if keys:
            _, letters = font()
            for key in keys:
                codepoint = int(key)
                if codepoint <= 0x10FFFF:
                    _, path = letters.get(chr(codepoint), (0, ""))
                    if path:
                        outlines.append(f'<path id="j{key}" d="{path}"/>')
        return "<defs>" + "".join(outlines) + "</defs>" + body


style = Lettering({"rough": False})


def measure(value, size, width, color=INK, *, minimum_size=19, use_outlines=False):
    parts = re.split(r"\*\*(.+?)\*\*", value)
    plain = "".join(parts)
    prefers_outlines = color == INK and not any(v in plain for v in (".md", "--", "/tk-"))
    rounded = style.rounded and (use_outlines or prefers_outlines)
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
    if size < minimum_size:
        raise ValueError("한 줄을 나누거나 컷을 추가하세요. " + value)
    return size, units, parts, rounded, em, letters, advance


def text(
    x, y, value, size, width, color=INK, center=False, *,
    minimum_size=19, use_outlines=False,
):
    size, units, parts, rounded, em, letters, advance = measure(
        value, size, width, color, minimum_size=minimum_size, use_outlines=use_outlines
    )
    plain = "".join(parts)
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
