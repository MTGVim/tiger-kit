"""PR 대본을 검증하고 만화 이미지와 검수용 HTML을 만든다."""

import argparse
import base64
import html
import json
import math
import re
import runpy
import sys
from importlib import import_module
from pathlib import Path
from xml.etree import ElementTree as ET

from boards import AMBER, GREEN, RED, render as render_board

# Load the engine from this package even when called through a host symlink.
COMICS = Path(__file__).resolve().parents[2]
manifest = COMICS / "SKILL.md"
engine = COMICS / "scripts/comic.py"
for resource in (manifest, engine):
    if not resource.is_file() or resource.resolve() != resource:
        raise RuntimeError(f"tk-comics 설치 경로를 확인하세요. {resource}")
header = manifest.read_text(encoding="utf-8").split("---", 2)
if (
    len(header) != 3
    or header[0].strip()
    or "name: tk-comics" not in header[1].splitlines()
):
    raise RuntimeError("tk-comics 스킬 식별자가 다릅니다.")
sys.path.insert(0, str(engine.parent))
comic = import_module("comic")
if Path(comic.__file__).resolve() != engine:
    raise ImportError("설치된 tk-comics 모듈을 확인하세요.")
ink = comic.pr
text, group, STAR, INK = ink.text, ink.group, ink.STAR, ink.INK
PLOTS = {
    "추가": ["필요", "제약", "아이디어", "새 기능", "사용 결과"],
    "버그 수정": ["증상", "원인", "아이디어", "수정", "재검증"],
    "기능 개선": ["불편", "원인", "아이디어", "개선", "달라진 점"],
    "리팩터링": ["유지할 동작", "기존 구조", "설계", "구조 변경", "동작 확인"],
}
COLORS = ["#f5c7bc", "#c7d6f8", "#ffdc81", "#d8cdf3", "#a9e6d4"]
ELLIPSE = ET.parse(ink.ASSETS / "comical/speechBubble.svg").find(".//{*}ellipse")


def rect(x, y, w, h, fill, r=12, stroke=0):
    base = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'
    if (fill == INK and w > 300) or stroke:
        d = (
            f"M{x + r} {y} H{x + w - r} q{r} 0 {r} {r} V{y + h - r} q0 {r} {-r} {r} "
            f"H{x + r} q{-r} 0 {-r} {-r} V{y + r} q0 {-r} {r} {-r} Z"
        )
        return base + ink.style.stroke(d, INK, stroke or 2)
    return base


# Earlier story.json files used pose names that also encoded props and seating.
MOOD_MAP = {
    "afraid": "worried",
    "annoyed": "angry",
    "confused": "hmm",
    "cryingloudly": "cry",
    "cunning": "smug",
    "happy": "smile",
    "irritated": "angry",
    "ooh": "surprised",
    "rofl": "laugh",
    "rollingeyes": "dizzy",
    "shocked": "surprised",
    "shout": "excited",
    "smirk": "smug",
    "tired": "dozing",
    "lookingleft": "neutral",
    "lookingright": "neutral",
    "lookingup": "curious",
}
POSE_MAP = {
    "explaining": "wave",
    "handsfolded": "hug",
    "handsheldback": "stand",
    "handsinpocket": "stand",
    "handsonhip": "stand",
    "pointing45degree": "pointingright",
    "pointingup": "wave",
    "ridingbicycle": "sit",
    "ridingbike": "sit",
    "rightturn": "stand",
    "super": "fly",
    "thumbsup": "wave",
    "sittingatdesk": "sit",
    "sittingatdeskhandsspread": "sit",
    "sittingonthefloorexplaining": "sit",
    "sittingonthefloorshrug": "sit",
}
HELD_MAP = {
    "holdingbook": "book",
    "holdingcoffee": "mug",
    "holdinglaptop": "laptop",
    "holdingmobile": "phone",
    "holdingumbrella": "umbrella",
    "readingpaper": "note",
    "sittingatdeskholdingmobile": "phone",
    "sittingonbeanbagholdinglaptop": "laptop",
    "sittingonbeanbagholdingmobile": "phone",
    "sittingonthefloorholdinglaptop": "laptop",
}


def actor(i, s, x, y, z, flip, *, compact=False):
    pose = s.get("pose", "stand")
    emotion = s.get("emotion", "smile")
    angle = s.get("angle", "straight")
    held = s.get("held", HELD_MAP.get(pose, ""))
    if pose in HELD_MAP:
        pose = "sit" if pose.startswith("sitting") else "stand"
    pose = POSE_MAP.get(pose, pose)
    if angle == "sitting":
        angle, pose = "straight", "sit"
    name = s.get("character", "tom")
    if not isinstance(name, str) or name not in comic.COATS:
        raise ValueError("기본 캐릭터 이름을 확인하세요.")
    # Keep the ears below the badge and the head clear of the speech bubble.
    close = s["shot"] == "close"
    if close:
        # Zoom while keeping the eyes below the balloon and above the crop.
        y = (319 if len(s["lines"]) == 3 else 306) if compact else 166
        z = 1.27 if compact else 1.49
        if name == "rami":
            y += 12
            z = 1.02 if compact else 1.2
    elif name == "rami":
        z = 0.76 if compact else 1.0
        y += 22
    elif name in ("tom", "seol", "lua", "bit"):
        z = min(z, 0.96 if compact else 1.14)
    if name == "chiro":
        z *= 1.35
    if compact and s.get("notes") and held:
        y, z = 266, min(z, 0.65)
    if held and held not in comic.PROPS:
        raise ValueError("알 수 없는 소품입니다.")
    look = s.get("look", {"lookingleft": -3, "lookingright": 3}.get(emotion, 0))
    return comic.actor(
        name,
        x,
        y,
        z,
        MOOD_MAP.get(emotion, emotion),
        pose,
        angle,
        flip=flip,
        held=held,
        wear=s.get("wear", ""),
        look=look,
        tilt=s.get("tilt", 0),
    )(i)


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


def board_text(x, y, value, size, width, color=INK, center=False):
    return text(x, y, value, size, width, color, center, minimum_size=22)


def panel_badge(i, s, plot, badges, mid=None):
    if not badges or (badges == "section" and not s["_section_start"]):
        return ""
    stage = s["stage"] - 1
    label = "배경" if s.get("intro") else "기대 결과" if stage == 4 and s.get("expected") else plot[stage]
    title = s["_section"] if badges == "section" else f"{i + 1:02}  {label}"
    if mid is None:
        return rect(15, 13, 170, 40, INK, 20) + text(100, 41, title, 21, 147, "white", True)
    return rect(mid - 84, 12, 168, 39, INK, 20) + text(mid, 39, title, 21, 146, "white", True)


def scene(i, s, plot, badges, light, report=None):
    stage = s["stage"] - 1
    lines = s["lines"]
    if stage not in range(5):
        raise ValueError("stage 1–5")
    kind = s["shot"]
    right = kind in ("right", "close")
    w = 920
    h = 308
    badge = panel_badge(i, s, plot, badges)
    card_fill = "#fff" if light else INK
    card_stroke = 3 if light else 0
    if report is not None:
        def checked(call):
            def measure(*args, **kwargs):
                try:
                    return call(*args, **kwargs)
                except ValueError as error:
                    report(str(error))
                    return ""
            return measure
        body_text = checked(board_text)
        lettering = body_text if light else checked(text)
    else:
        body_text = board_text
        lettering = board_text if light else text
    body_color = INK if light else "white"
    background = s.get("bg", COLORS[stage])
    board = s.get("board")
    if "widgets" in s:
        if board is not None:
            raise ValueError("한 컷에는 board 또는 widgets를 지정하세요.")
        board = {"type": "window", "items": s["widgets"]}
    if board is not None:
        if kind not in ("screen", "compare"):
            raise ValueError("보드는 제목 한 줄이 있는 screen 또는 compare에 넣으세요.")
        if len(lines) != 1 or any("\n" in line or "\r" in line for line in lines):
            message = "보드 컷의 제목은 한 줄이어야 합니다."
            if report is None:
                raise ValueError(message)
            report(message)
        picture, h = render_board(board, rect, body_text, INK, report)
        title_x = 204 if badge else 36
        content = rect(0, 0, w, h, background, 0) + badge
        content += body_text(title_x, 45, lines[0].split("\n", 1)[0] if lines else "", 26, 898 - title_x) + picture
        return panel_frame(i, w, h, content), h
    content = rect(0, 0, w, h, background, 0)
    if kind == "close":
        content += '<path d="M654 0 H920 V308 H573Z" fill="#ffaf68" stroke="#211f31" stroke-width="4"/>'
    if kind == "idea":
        for j in range(26):
            a = j * math.pi / 13
            content += group(
                f"translate(158 168) rotate({a * 180 / math.pi})",
                '<path d="M140 0 L920 -65 L920 65Z" fill="#fff1b6"/>',
            )
    content += badge
    notes = s.get("notes", [])
    if kind == "compare":
        before, after = s["before"], s["after"]
        if len(before) != len(after) or not 1 <= len(before) <= 3 or len(lines) != 1:
            raise ValueError("비교할 입력을 같은 순서로 1~3줄 배치하세요.")
        title_x = 36 if light and not badge else 204
        content += text(title_x, 43, lines[0], 26, 902 - title_x)
        labels = s.get("labels", ["변경 전", "변경 후"])
        changed = [j for j, (a, b) in enumerate(zip(before, after)) if str(a).strip() != str(b).strip()]
        focus = (
            light and ink.style.highlights and len(before) > 1 and len(changed) == 1
            and not any(re.search(r"\*\*.+?\*\*", line)
                        for line in (*lines, *labels, *before, *after, s["why"]))
        )
        arrow_y = 166
        for col, values in enumerate((before, after)):
            x = 23 + col * 465
            content += rect(x, 65, 409, 171, card_fill, 13, card_stroke)
            content += lettering(
                x + 19,
                100,
                labels[col],
                22,
                360,
                [RED, GREEN][col] if light else ["#ffada1", "#a4efd3"][col],
            )
            for j, v in enumerate(values):
                baseline = 113 + 112 * (j + 0.5) / len(values) + 7
                if focus and j == changed[0]:
                    content += rect(x + 9, baseline - 25, 391, 34, "#fff0cf", 7)
                    arrow_y = baseline
                content += lettering(x + 19, baseline, v, 22, 372, body_color)
        content += text(460, arrow_y, "→", 32, 48, center=True)
        content += text(460, 282, s["why"], 24, 864, center=True)
    elif kind == "screen":
        if len(s["lines"]) != 1 or not 1 <= len(notes) <= 4:
            raise ValueError("화면 컷은 제목 한 줄과 본문 1~4줄")
        title_x = 36 if light and not badge else 208
        content += text(title_x, 45, lines[0], 27, 893 - title_x)
        content += rect(36, 76, 848, 205, card_fill, 12, card_stroke)
        for j, v in enumerate(notes):
            content += lettering(
                65,
                76 + 205 * (j + 0.5) / len(notes) + 8,
                v,
                25,
                790,
                [GREEN, INK, AMBER, INK][j] if light else ["#b7eddc", "#fff", "#ffe091", "#fff"][j],
            )
    else:
        if kind not in ("left", "right", "close", "idea"):
            raise ValueError(kind)
        if len(notes) > 2:
            raise ValueError("설명은 두 줄까지")
        x = (
            (798 if s.get("pose") == "pointingright" else 764)
            if right
            else (123 if s.get("pose") == "pointingright" else 154)
        )
        content += actor(
            i,
            s,
            x,
            181 if not right else 158,
            1.05 if s.get("pose") == "pointingright" else 1.26,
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
            content += rect(left, 213, 552, 79, card_fill, 10, card_stroke)
            for j, v in enumerate(notes):
                content += lettering(
                    left + 17,
                    213 + 79 * (j + 0.5) / len(notes) + 8,
                    v,
                    23,
                    516,
                    INK if light else "#fff4cc" if j == 0 else "white",
                )
    return panel_frame(i, w, h, content), h


def panel_frame(i, w, h, content):
    return (
        f'<clipPath id="frame{i}"><rect width="{w}" height="{h}" rx="15"/></clipPath><g clip-path="url(#frame{i})">{content}</g>'
        + rect(0, 0, w, h, "none", 15, 4)
    )


def compact(i, s, plot, badges, side, slant, light):
    """A dedicated portrait composition keeps lettering at reading size."""
    stage = s["stage"] - 1
    lines = s["lines"]
    notes = s.get("notes", [])
    if notes and s["shot"] == "close":
        raise OverflowError
    if (
        notes
        and (s.get("held") or s.get("pose") in HELD_MAP)
        and (len(lines) > 2 or s.get("character") == "rami")
    ):
        raise OverflowError
    if (len(notes) > 1 or not 1 <= len(lines) <= 3 or s["shot"] in ("screen", "compare")
            or "board" in s or "widgets" in s or (light and notes and len(notes[0].replace("**", "")) > 15)):
        raise OverflowError
    if s.get("shout") and len(lines) > 2:
        raise OverflowError
    mid = 227 + side * 460
    cx = mid + (10 if side else -10) if slant else mid
    content = rect(0, 0, 920, 406, s.get("bg", COLORS[stage]), 0)
    if s["shot"] == "idea":
        for j in range(20):
            content += group(
                f"translate({mid} 300) rotate({18 * j})",
                '<path d="M70 0 L490 -44 L490 44Z" fill="#fff2bd"/>',
            )
    content += panel_badge(i, s, plot, badges, mid)
    ax = mid + (-35 if side else 27)
    ay = 287
    content += actor(i, s, ax, ay, 1.0, side == 1, compact=True)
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
        lettering = board_text if light else text
        content += rect(mid - 180, 348, 360, 44, "#fff" if light else INK, 9, 3 if light else 0)
        content += lettering(mid, 378, notes[0], 22, 336, INK if light else "#fff3c8", True)
    top = 454 + slant
    bottom = 454 - slant
    outline = (
        f"M2 2 H{top} L{bottom} 404 H2Z"
        if not side
        else f"M{top + 12} 2 H918 V404 H{bottom + 12}Z"
    )
    return (
        f'<clipPath id="cut{i}"><path d="{outline}"/></clipPath><g clip-path="url(#cut{i})">{content}</g>'
        + ink.style.stroke(outline, INK, 3.4)
    )


def rows(scenes, plot, badges, light, errors=None):
    i = 0
    while i < len(scenes):
        split = scenes[i].get("pair")
        gap = scenes[i].get("gap_before", 70 if i and light and scenes[i]["_section_start"] else 0)
        next_panel = scenes[i + 1] if i + 1 < len(scenes) else None
        if split and next_panel and not (light and (next_panel["_section_start"] or next_panel.get("gap_before"))):
            slant = {"diagonal": 28, "straight": 0, "reverse": -28}[split]
            try:
                row = "".join(
                    compact(i + j, scenes[i + j], plot, badges, j, slant, light)
                    for j in range(2)
                )
            except (OverflowError, ValueError):
                pass
            else:
                yield row, 422, gap
                i += 2
                continue
        def report(message):
            errors.append(f"{i + 1:02} 컷 · {message}")

        try:
            row, height = scene(i, scenes[i], plot, badges, light, report if errors is not None else None)
        except (ValueError, TypeError, KeyError) as error:
            if errors is None:
                raise
            report(str(error))
        else:
            yield row, height + 16, gap
        i += 1


def prepare(d, errors=None):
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
    scenes = [dict({"character": d.get("character", "tom")}, **s) for s in d["scenes"]]
    plot = PLOTS[d["plot"]]
    if [s["stage"] for s in scenes] != sorted(s["stage"] for s in scenes) or set(
        s["stage"] for s in scenes
    ) != set(range(1, 6)):
        raise ValueError(
            "플롯의 다섯 단계를 순서대로 포함하세요. 한 단계에 여러 컷을 쓸 수 있습니다."
        )
    badges = d.get("badges", True)
    if type(badges) is not bool and badges != "section":
        raise ValueError('badges에는 true, false, "section"을 사용하세요.')
    light = (badges == "section" or d.get("board_style") == "light"
             or any({"board", "widgets", "section", "bg", "gap_before"} & s.keys() for s in scenes))
    previous = None
    for index, s in enumerate(scenes, 1):
        if any(line.count("**") % 2 for line in s["lines"]):
            message = "강조 표시 **는 한 줄 안에서 열고 닫으세요."
            if errors is None:
                raise ValueError(message)
            errors.append(f"{index:02} 컷 · {message}")
        previous_stage, previous_section = previous or (None, None)
        section = s.get("section", previous_section if s["stage"] == previous_stage else plot[s["stage"] - 1])
        if not isinstance(section, str) or not section.strip():
            raise ValueError("section에는 구획 이름을 넣으세요.")
        s["_section"] = section
        s["_section_start"] = previous != (s["stage"], section)
        previous = s["stage"], section
        if "bg" in s and (not isinstance(s["bg"], str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", s["bg"])):
            raise ValueError("bg는 #RRGGBB 색상이어야 합니다.")
        gap = s.get("gap_before", 0)
        if type(gap) is not int or not 0 <= gap <= 1000:
            raise ValueError("gap_before는 0~1000 사이의 정수여야 합니다.")
        look, tilt = s.get("look", 0), s.get("tilt", 0)
        if type(look) not in (int, float) or not -3 <= look <= 3:
            raise ValueError("look은 -3~3 사이의 수여야 합니다.")
        if type(tilt) not in (int, float) or not -180 <= tilt <= 180:
            raise ValueError("tilt는 -180~180 사이의 각도여야 합니다.")
    return scenes, plot, badges, light


CUT_NUMBER = r"(?:[0-9]{2,}|[①-⑳](?:-[0-9]+)?)"
CUT_REFERENCE = re.compile(rf"(?<![0-9①-⑳-])({CUT_NUMBER}(?:\s*·\s*{CUT_NUMBER})*)\s+컷")


def reference_errors(scenes, badges):
    errors = []
    displayed = {f"{index:02}" for index in range(1, len(scenes) + 1)} if badges is True else set()
    for index, scene_data in enumerate(scenes, 1):
        board = scene_data.get("board")
        if not isinstance(board, dict) or board.get("type") not in ("review_order", "code", "diff"):
            continue
        rows = board.get("rows")
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, (list, tuple)) or not row or not isinstance(row[-1], str):
                continue
            for reference in CUT_REFERENCE.findall(row[-1]):
                if any(number.strip() not in displayed for number in reference.split("·")):
                    errors.append(f"{index:02} 컷 · {reference} 컷에 해당하는 배지 번호를 확인하세요.")
    return errors


def title_header(d):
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
    return header, y


def check(d):
    errors = []
    scene_data = prepare(d, errors=errors)
    scenes, _, badges, _ = scene_data
    errors.extend(reference_errors(scenes, badges))
    ink.style = ink.Lettering({**d, "rough": False})
    try:
        title_header(d)
    except ValueError as error:
        errors.append(str(error))
    for _ in rows(*scene_data, errors=errors):
        pass
    return errors


def build(d):
    scenes, plot, badges, light = prepare(d)
    errors = reference_errors(scenes, badges)
    if errors:
        raise ValueError("\n".join(errors))
    ink.style = ink.Lettering(d)
    layout = list(rows(scenes, plot, badges, light))
    header, y = title_header(d)
    height = y + 12 + sum(h + gap for _, h, gap in layout)
    body = rect(0, 0, 960, height, "#fffaf0", 0) + header
    for row, h, gap in layout:
        y += gap
        body += group(f"translate(20 {y})", row)
        y += h
    body = "<defs>" + comic.defs() + "</defs>" + ink.style.finish(body)
    credit = comic.credits()
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="{height}" viewBox="0 0 960 {height}" font-family="Apple SD Gothic Neo,Malgun Gothic,Noto Sans CJK KR,sans-serif" stroke-linejoin="round" stroke-linecap="round"><title>{html.escape(d["title"])}</title><metadata>{html.escape(credit)}</metadata>{body}</svg>'
    ET.fromstring(svg)
    return svg


def write_preview(primary, title):
    tools = runpy.run_path(str(comic.sibling("tk-explain", "references/html/scripts/html_controls.py")))
    package = runpy.run_path(str(comic.sibling("tk-explain", "references/html/scripts/package_html.py")))["package"]
    data = base64.b64encode(primary.read_bytes()).decode()
    title = html.escape(title, quote=True)
    page = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>{title}</title>
<style>
body{{margin:0}}
main{{background:var(--tk-stage)}}
/* 좁은 화면에서는 도구 모음 위의 맨 위로 버튼(44px)과 마지막 컷을 8px 띄운다. */
@media screen and (max-width:600px){{main{{margin-bottom:52px}}}}
img{{display:block;margin:auto;width:100%;max-width:480px}}
[data-mobile-preview]{{max-width:480px;margin:auto;padding-block:8px;color:var(--tk-stage-ink)}}
[data-mobile-preview] summary{{padding-inline:8px}}
[data-mobile-preview] img{{max-width:375px}}
</style>
</head>
<body>
{tools["download_button"]()}
<main><h1 class="ht-visually-hidden">{title}</h1>
<details data-mobile-preview><summary>375px 미리보기</summary></details>
<img id="comic-preview" alt="{title}" src="data:image/{primary.suffix[1:]};base64,{data}">
</main>
<script>
{tools["export_script"]()}
const mobile = document.querySelector('[data-mobile-preview]');
mobile.addEventListener('toggle', () => {{
  if (mobile.open && !mobile.querySelector('img')) {{
    const preview = document.querySelector('#comic-preview').cloneNode();
    preview.removeAttribute('id');
    mobile.append(preview);
  }}
}});
</script>
</body>
</html>
"""
    output = primary.parent / "index.html"
    tools["write_html"](output, tools["assemble_delivery_shell"](page, owner="tk-comics"), replace=True)
    for check in (False, True):
        package(primary.parent, [output.name], "comic.html", check=check)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path, nargs="?")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="JSON 대본의 컷 참조와 글 배치를 검사합니다.")
    modes.add_argument("--preview", action="store_true", help="완성한 만화 이미지 옆에 검수용 HTML을 만듭니다.")
    args = p.parse_args()
    if (args.check or args.preview) == (args.output is not None):
        p.error("--check, --preview 또는 출력 경로 중 하나를 지정하세요.")
    try:
        if args.preview:
            if args.source.suffix not in (".webp", ".png"):
                p.error("--preview에는 WebP 또는 PNG를 지정하세요.")
            root = ET.parse(args.source.with_suffix(".svg")).getroot()
            title = root.findtext("{*}title")
            if not title or not title.strip():
                raise ValueError("편집용 SVG에 만화 제목이 필요합니다.")
            write_preview(args.source, title)
        else:
            doc = json.loads(args.source.read_text(encoding="utf-8"))
            if args.check:
                errors = check(doc)
                if errors:
                    p.exit(2, "\n".join(errors) + "\n")
                print("대본 검사 통과")
            else:
                svg = build(doc)
                args.output.mkdir(parents=True, exist_ok=True)
                primary = comic.export(args.output / "comic.svg", svg)
                write_preview(primary, doc["title"])
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as error:
        p.exit(2, str(error) + "\n")
