"""대사와 주인공을 중심으로 구도, 시선, 여백을 잡는 만화 연출 부품."""

from dataclasses import dataclass, replace
from math import cos, isfinite, pi, sin
from random import Random

from comic import (
    BACKS,
    INK,
    _wrap,
    actor,
    box,
    e,
    fx,
    g,
    item,
    label,
    length,
    p,
    panel,
    say,
    stage,
    word,
)
from comic_layout import Region, marked
from diagrams import arrow, group, GOLD, PAPER, TEAL

NIGHT = "#292641"
SUN = "#ffe3a0"
RED = "#c33841"
BEFORE_INK = "#8c3b2c"
AFTER_INK = "#166251"


def comparison_badge(side, x=37, y=20):
    """한 사건의 변경 전후를 컷 위에 같은 크기의 표지로 붙인다."""
    if side == "before":
        title, fill = "BEFORE · 변경 전", BEFORE_INK
    elif side == "after":
        title, fill = "AFTER · 변경 후", AFTER_INK
    else:
        raise ValueError("비교 배지는 before 또는 after를 지정하세요.")
    return group(
        box(x, y, 218, 47, fill, 12),
        label(title, x + 109, y + 32, color="#ffffff", width=194),
    )


def frame(bg, corners, *layers, border=4):
    """한 장면 안에 여러 볼록 사각형을 겹칠 수 있다. 꼭짓점은 컷 좌표다."""
    points = tuple(corners)
    if len(points) != 4 or not all(isfinite(v) for pt in points for v in pt):
        raise ValueError("테두리의 꼭짓점 네 개를 순서대로 넣으세요.")
    turns = []
    for i, (x, y) in enumerate(points):
        a, b = points[i - 1]
        u, v = points[(i + 1) % 4]
        turns.append((x - a) * (v - y) - (y - b) * (u - x))
    if min(turns) <= 0:
        raise ValueError("왼쪽 위부터 시계 방향으로 볼록한 사각형을 만드세요.")
    path = "M" + "L".join(f"{x} {y}" for x, y in points) + "Z"
    xs, ys = zip(*points)
    left, top = min(xs), min(ys)
    w, h = max(xs) - left, max(ys) - top
    background = (
        stage(bg, max(1, round(w)), max(1, round(h)))
        if bg in BACKS
        else box(0, 0, w, h, bg, 0)
    )
    art = group(g(f"translate({left} {top})", background), *layers)

    def draw(i):
        key = f"window-{i}"
        return (
            f'<clipPath id="{key}"><path d="{path}"/></clipPath>'
            f'<g clip-path="url(#{key})">{art(i)}</g>' + p(path, "none", border)
        )

    draw.regions = art.regions
    draw.windows = (*art.windows, (points, art.regions))
    return draw


def beat(*layers, h, gap=30, bg="none"):
    """한 화면에서 테두리와 그 위에 걸치는 레이어를 순서대로 쌓는다."""
    return panel(bg, *layers, h=h, gap=gap, cut="bleed")


def change_recap(before, after, result, *, speaker="bit", gap=17):
    """기본 배역인 비트가 변경 전, 변경 후, 달라지는 결과를 한 줄씩 정리하는 컷."""
    if any(not line.strip() or line.splitlines() != [line] for line in (before, after, result)):
        raise ValueError("변경 전, 변경 후, 결과를 각각 한 줄로 쓰세요.")
    return beat(
        actor(speaker, 108, 87, 0.55, "smile", "wave", "side", look=2),
        say("세 줄로 정리합니다.", 335, 68, (175, 106), size=30),
        box(24, 176, 552, 161, "white", 18, 2),
        label(before, 300, 216, 25, color=BEFORE_INK, width=515),
        label(after, 300, 261, 25, color=AFTER_INK, width=515),
        label(result, 300, 306, 25, width=515),
        h=352,
        gap=gap,
    )


def rays(x, y, color, *, radius=115, count=42):
    """방사선이 중심을 덮지 않도록 초점 주위를 비운다."""
    return "".join(
        g(
            f"translate({x} {y}) rotate({i * 360 / count})",
            p(f"M{radius + (i * 71) % 97} 0L930 -30L930 30Z", color, 0),
        )
        for i in range(count)
    )


def _sky(h):
    rng = Random(12)
    points = [
        e(rng.randrange(600), rng.randrange(h), r, r, "#fff2c9")
        for r in [1, 1.5, 2.5] * 23
    ]
    return group(
        box(0, 0, 600, h, "url(#bg-night)", 0),
        *points,
        *[
            fx("spark", x, y, 0.36)
            for x, y in [(80, h * 0.32), (538, h * 0.72), (424, h * 0.13)]
        ],
    )


@dataclass(frozen=True)
class Ticket:
    value: str | int
    color: str = GOLD

    def draw(self, x, y, zoom, tilt):
        face = group(
            box(-34, -40, 74, 92, "#382940", 10),
            box(-37, -46, 74, 92, self.color, 10, 3),
            p("M-26 -35H26 M-26 35H26", "none", 3).replace(INK, "#fff9df"),
            word(str(self.value), 0, 18, 51, rim=self.color, width=63),
        )

        def draw(i):
            return g(f"translate({x} {y}) rotate({tilt}) scale({zoom})", face(i))

        a = tilt * pi / 180
        w = (78 * abs(cos(a)) + 96 * abs(sin(a))) * zoom
        h = (78 * abs(sin(a)) + 96 * abs(cos(a))) * zoom
        return marked(
            draw,
            Region("card", str(self.value), x, y, w, h, face.regions[0].size * zoom),
        )


def star(x, y, zoom=1, tilt=0, *, awake=True):
    """중심이 빛나는 별. 밤하늘에 놓인 별에는 표정을 생략할 수 있다."""
    points = []
    for i in range(10):
        a = (i * 0.2 - 0.5) * pi
        radius = 45 if i % 2 == 0 else 24
        points.append(f"{radius * cos(a):.2f} {radius * sin(a):.2f}")
    halo = "".join(
        f'<g opacity="{opacity}">{e(0, 0, r, r, "#ffdf7e")}</g>'
        for r, opacity in [(76, 0.08), (61, 0.14), (51, 0.18)]
    )
    outline = "M" + "L".join(points) + "Z"
    face = (
        e(-10, -2, 2.6, 4.8, INK)
        + e(10, -2, 2.6, 4.8, INK)
        + e(-16, 5, 5, 2.7, "#ff9964")
        + e(16, 5, 5, 2.7, "#ff9964")
        + p("M-4 4Q0 10 4 4", "none", 2.3)
    )
    art = (
        halo
        + p(outline, "#ffb334", 3.4)
        + g("translate(0 -2) scale(.86)", p(outline, "#ffe675", 0))
    )
    return g(
        f"translate({x} {y}) scale({zoom}) rotate({tilt})",
        art + (face if awake else ""),
    )


def _subject(who, x, y, zoom, tilt=0, reverse=False, angle="straight"):
    if isinstance(who, Ticket):
        return who.draw(x, y, zoom, tilt)
    if isinstance(who, str) and who.startswith("@"):
        art = (
            star(x, y, zoom, tilt)
            if who == "@star"
            else item(who[1:], x, y, zoom, tilt)
        )
        return marked(art, Region("prop", who, x, y, 80 * zoom, 80 * zoom))
    if not isinstance(who, tuple) or len(who) != 3:
        raise ValueError(
            "배역은 (이름, 표정, 자세), 소품은 @이름 또는 Ticket으로 지정하세요."
        )
    name, emotion, pose = who
    return actor(
        name, x, y, zoom, emotion, pose, angle, flip=reverse, tilt=tilt, look=3
    )


def _bubble(text, x, y, tip, width, size=31, *, compact=False):
    wrapped = _wrap(text, width - 60, size)
    if wrapped.count("|") <= 1:
        return say(wrapped, x, y, tip, size=size)
    if compact and "|" not in text:
        # 두 화자의 자리는 그대로 두고 좌우 여백만 21씩 남긴다.
        wrapped = _wrap(text, width - 42, size)
        if wrapped.count("|") == 1:
            bubble = say(wrapped, x, y, tip, size=size, width=width)
            # 파일명 등은 렌더할 때 더 작아질 수 있다. 343px 한 열에서 14px를 지킨다.
            if bubble.regions[0].size >= 27:
                return bubble
    raise ValueError("자동 구도에는 대사를 두 줄까지 넣으세요. " + text)


def close(
    who, text="", *, bg="sunset", right=False, effect="", angle="straight", gap=20
):
    """한쪽으로 치우친 근접 숏. 말풍선은 상대편 위쪽에 놓는다."""
    side = -1 if right else 1
    x = 300 - side * 137
    art = [
        e(x, 205, 203, 196, "#fff2bd") if bg == "sunset" else "",
        _subject(who, x, 231, 1.72, -8 * side, right, angle),
    ]
    if effect:
        art.append(fx(effect, x + side * 121, 210, 0.78))
    layers = [frame(bg, ((-4, -4), (604, -4), (604, 291), (-4, 374)), *art)]
    if text:
        layers.append(_bubble(text, 300 + side * 125, 96, (x + side * 136, 164), 333))
    return beat(*layers, h=378, gap=gap)


def exchange(first, second, *, colors=("dots", SUN), stagger=True, gap=52):
    """두 개의 (주체, 대사)를 엇갈린 반응 컷 또는 공통 사선 양쪽에 잡는다."""
    if len(colors) != 2:
        raise ValueError("두 장면에 쓸 배경을 각각 지정하세요.")
    shift = 124 if stagger else 0
    polygons = (
        (
            ((9, 90), (286, 132), (265, 363), (12, 344)),
            ((334, 126), (584, 84), (598, 347), (311, 388)),
        )
        if stagger
        else (
            ((-4, 96), (324, 96), (271, 374), (-4, 374)),
            ((342, 96), (604, 96), (604, 374), (289, 374)),
        )
    )
    layers = []
    for i, ((who, text), points, bg) in enumerate(
        zip((first, second), polygons, colors)
    ):
        x = 144 if not i else 452
        offset = i * shift
        person = isinstance(who, tuple)
        subject = _subject(
            who,
            x,
            offset + (264 if person else 241),
            1.12 if person else 1.51,
            (1 if not i else -1) * 9,
            bool(i),
        )
        points = [(a, b + offset) for a, b in points]
        art = (
            [subject]
            if person
            else [
                rays(x, offset + 241, "#fff2c3", radius=86),
                subject,
                fx("spark", x - 102, offset + 200, 0.62),
            ]
        )
        layers.append(frame(bg, points, *art))
        if text:
            layers.append(
                _bubble(
                    text,
                    x,
                    offset + 75,
                    (x, offset + (169 if person else 155)),
                    282,
                    29,
                )
            )
    return beat(*layers, h=393 + shift, gap=gap)


def drift(who, text="", *, h=420, night=False, up=False, gap=0):
    """여백에 소품과 시선이 지나가는 길을 남긴다."""
    if h < 320:
        raise ValueError("이동 장면 높이는 320 이상으로 잡으세요.")
    x, y = (377, h * 0.46) if up else (223, h * 0.54)
    color = "#ffe899" if night else "#ce9d60"
    trail = (
        f"M380 0C380 {h * 0.24} 223 {h * 0.23} 223 {h * 0.54}S410 {h * 0.76} 410 {h}"
    )
    curve = (
        p(trail, "none", 3)
        .replace(INK, color)
        .replace('stroke-width="3"', 'stroke-width="3" stroke-dasharray="7 14"')
    )
    if up:
        curve = g(f"translate(600 {h}) rotate(180)", curve)
    speed = g(
        f"translate({x} {y}) rotate({197 if up else 17})",
        p("M-18 -98v-49 M1 -103v-84 M18 -98v-40", "none", 3).replace(INK, color),
    )
    layers = [
        _sky(h) if night else "",
        curve,
        speed,
        _subject(who, x, y, 1.57, 17 if not up else -17),
        fx("spark", x + 102, y - 44, 0.73),
        fx("spark", x - 103, y + 43, 0.4),
    ]
    if text:
        layers.append(
            word(
                text,
                115 if up else 450,
                y + 5,
                34,
                -6,
                color="white" if night else INK,
                rim=NIGHT if night else PAPER,
                width=205,
            )
        )
    return beat(*layers, h=h, gap=gap)


def caption(value, position="top", *, size=29):
    """기본 컷에서 바로 쓰거나 row가 정한 폭에 맞춰 설명을 다시 배치한다."""
    if position not in ("top-left", "top", "bottom"):
        raise ValueError("설명 위치는 top-left, top, bottom 중에서 고르세요.")

    def fit(left, top, right, bottom, *, corners=None):
        available = right - left - 16
        if available < 64:
            raise ValueError("설명 상자를 놓을 컷 폭을 늘리세요.")
        lines = _wrap(value, available - 26, size)
        width = min(available, max(length(t, size) for t in lines.split("|")) + 34)
        x = left + 8 + width / 2 if position == "top-left" else (left + right) / 2
        height = (lines.count("|") + 1) * size * 1.19 + 35
        if corners:
            # 사선 위에서 상자 양 끝이 차지하는 구간만큼 여백을 확보한다.
            def edge_y(a, b, at):
                return a[1] + (at - a[0]) * (b[1] - a[1]) / (b[0] - a[0])

            ends = (x - width / 2, x + width / 2)
            top = max(edge_y(corners[0], corners[1], at) for at in ends)
            bottom = min(edge_y(corners[3], corners[2], at) for at in ends)
        if height + 16 > bottom - top:
            raise ValueError("설명 상자에 맞춰 컷 높이를 늘리세요.")
        y = bottom - 8 - height / 2 if position == "bottom" else top + 8 + height / 2
        layer = say(lines, x, y, kind="caption", size=size, width=width)
        if corners:
            layer.windows = ((corners, layer.regions),)
        else:
            layer.fit_caption = fit
        return layer

    return fit(0, 0, 600, 420)


_caption_layer = caption


def row(cells, *, slant=0, gutter=12, gap=22):
    """왼쪽부터 각 컷의 로컬 좌표를 그대로 옮긴다. 글자와 인물은 축소하지 않는다."""
    if len(cells) not in (2, 3) or not isfinite(slant) or not 0 <= gutter < 300:
        raise ValueError("한 행의 컷 두세 개와 사선, 간격을 확인하세요.")
    weights = [weight for weight, _ in cells]
    total = sum(weights)
    if not isfinite(total) or min(weights) <= 0:
        raise ValueError("컷 폭의 비율은 양수여야 합니다.")
    if slant and len({cell[2] for _, cell in cells}) != 1:
        raise ValueError("사선으로 나눈 행은 모든 컷의 높이를 맞추세요.")
    space = 600 - gutter * (len(cells) - 1)
    result = []
    for i, (weight, (bg, layers, h, _, cut)) in enumerate(cells):
        x = round(space * sum(weights[:i]) / total) + i * gutter
        end = round(space * sum(weights[:i+1]) / total) + i * gutter
        w = end - x
        a = slant / 2 if i else 0
        b = slant / 2 if i + 1 < len(cells) else 0
        if w <= abs(a) + abs(b) or h <= 0 or cut not in ("round", "bleed"):
            raise ValueError("행에 넣을 기본 panel의 폭과 높이, 사선 각도를 확인하세요.")
        corners = ((a, 0), (w + b, 0), (w - b, h), (-a, h))
        art = frame(bg, corners, *(
            layer.fit_caption(abs(a), 0, w - abs(b), h)
            if hasattr(layer, "fit_caption") else layer for layer in layers
        ))

        def draw(key, art=art, x=x):
            return g(f"translate({x} 0)", art(key))

        def shift(r):
            return replace(r, x=r.x + x, cell=i,
                           tip=(r.tip[0] + x, r.tip[1]) if r.tip else None)

        draw.regions = tuple(map(shift, art.regions))
        draw.windows = tuple(
            (tuple((u + x, v) for u, v in points), tuple(map(shift, labels)))
            for points, labels in art.windows
        )
        result.append(draw)
    return beat(*result, h=max(cell[2] for _, cell in cells), gap=gap)


def tableau(bg, *layers, h=440, shape="rise", caption="", caption_position="top",
            sound="", gap=42, over=()):
    """한 장면에서 배경과 피사체를 자르고 말풍선과 효과음은 테두리 위에 둔다."""
    if h < 180:
        raise ValueError("장면 높이는 180 이상으로 잡으세요.")
    corners = {
        "rise": ((-4, 105), (604, 9), (604, h - 3), (-4, h - 3)),
        "fall": ((-4, 9), (604, 105), (604, h - 3), (-4, h - 3)),
        "inset": ((66, 65), (604, 7), (604, h - 4), (66, h - 51)),
        "wide": ((-4, 4), (604, 4), (604, h - 4), (-4, h - 4)),
    }[shape]
    result = [frame(bg, corners, *layers), *over]
    if caption:
        left = max(0, corners[0][0], corners[3][0])
        result.append(_caption_layer(caption, caption_position, size=31).fit_caption(
            left, 0, 600, h, corners=corners
        ))
    if sound:
        baseline = 81
        if caption and caption_position != "bottom":
            heading = result[-1].regions[0]
            baseline = heading.y + heading.h / 2 + 74
            if h < baseline + 36:
                raise ValueError("설명과 효과음을 함께 넣으려면 컷 높이를 늘리세요.")
        result.append(word(sound, 315, baseline, 47, -6, color=RED, width=480))
    return beat(*result, h=h, gap=gap)


def huddle(cards, *, focus, text, gap=32):
    """번호표 한 장을 앞으로 당기고 나머지는 순위가 보이지 않게 흩어 놓는다."""
    cards = tuple(cards)
    if not 2 <= len(cards) <= 7 or not all(isinstance(c, Ticket) for c in cards):
        raise ValueError("번호표를 2~7장 넣으세요.")
    if type(focus) is not int or not 0 <= focus < len(cards):
        raise ValueError("말하는 번호표의 위치를 0부터 세어 주세요.")
    art = [rays(300, 265, "#4e456b", radius=125)]
    others = cards[:focus] + cards[focus + 1:]
    for i, card in enumerate(others):
        side = -1 if i % 2 == 0 else 1
        dx, y, tilt = ((204, 203, 13), (132, 314, -8), (228, 361, 10))[i // 2]
        art.append(card.draw(300 + side * dx, y, 0.88, side * tilt))
    art.extend([cards[focus].draw(300, 260, 1.55, -5), fx("sweat", 371, 185, 0.65)])
    speech = _bubble(text, 300, 78, (300, 169), 560, 32)
    return tableau(NIGHT, *art, h=430, shape="fall", over=[speech], gap=gap)


def lineup(cards, *, sound="", focus=None, text="", labels=(), footer="", gap=0):
    """빈칸을 찾는 짧은 삽입 컷 또는 한 장이 강조되는 전면 컷."""
    cards = tuple(cards)
    if not 1 <= len(cards) <= 7 or (focus is not None and not 0 <= focus < len(cards)):
        raise ValueError("카드 1~7장과 0부터 세는 강조 위치를 확인하세요.")
    if focus is not None and cards[focus] is None:
        raise ValueError("빈칸은 강조할 수 없습니다.")
    reveal = focus is not None
    if (labels or text) and not reveal:
        raise ValueError("구간 설명과 대사에는 강조 위치가 필요합니다.")
    pitch = min(93, (555 if reveal else 497) / len(cards))
    center = 300 if reveal else 332
    y = 253 if reveal else 166
    xs = [center + (i - (len(cards) - 1) / 2) * pitch for i in range(len(cards))]
    art = [rays(xs[focus] if reveal else center, y, "#fff4bf" if reveal else "#4e456b")]
    overlays = []
    if reveal:
        art.append(e(300, y + 43, 326, 47, "#f1b569"))
    for i, (x, card) in enumerate(zip(xs, cards)):
        zoom = pitch / 104
        if card is None:
            art.append(
                f'<rect x="{x - pitch * 0.39}" y="{y - pitch * 0.49}" width="{pitch * 0.78}" height="{pitch * 0.98}" rx="9" fill="none" stroke="#fff4c9" stroke-dasharray="8 9" stroke-width="3"/>'
            )
        elif i != focus:
            art.append(_subject(card, x, y, zoom, (-6, 3, -3, 5)[i % 4]))
    if reveal:
        x = xs[focus]
        art.extend(
            [
                _subject(cards[focus], x, y - 15, zoom * 1.28),
                fx("spark", x - 53, y - 63, 0.64),
            ]
        )
        if text:
            overlays.append(_bubble(text, 300, 78, (x, 156), 560, 32))
        if sound:
            mark = word(
                sound,
                x + 42 if x < 480 else x - 52,
                y - 87,
                45,
                11,
                color=RED,
                width=132,
            )
            area = mark.regions[0]
            # 강조 카드와 꼬리 사이가 좁으면 대사 반대쪽 빈 공간에 쓴다.
            if any(
                r.overlaps(area) or (r.tip and r.tail_crosses(area))
                for layer in (*art, *overlays)
                for r in getattr(layer, "regions", ())
            ):
                mark = word(
                    sound,
                    440 if x <= 300 else 160,
                    y - 68,
                    39,
                    5,
                    color=RED,
                    width=132,
                )
            overlays.append(mark)
        if labels:
            if len(labels) != 3:
                raise ValueError("왼쪽, 가운데, 오른쪽 설명을 넣으세요.")
            for start, end, label in (
                (0, focus, labels[0]),
                (focus, focus + 1, labels[1]),
                (focus + 1, len(cards), labels[2]),
            ):
                if start == end or not label:
                    continue
                mid = (xs[start] + xs[end - 1]) / 2
                span = pitch * (end - start)
                if start != focus:
                    art.append(
                        p(f"M{mid - span / 2 + 6} 318v13h{span - 12}v-13", "none", 3)
                    )
                art.append(
                    word(
                        label,
                        mid,
                        377,
                        30,
                        rim=SUN,
                        width=span - 3,
                        color=RED if start == focus else INK,
                    )
                )
    if footer:
        art.append(
            word(
                footer,
                300,
                455 if reveal else 259,
                30,
                rim=SUN if reveal else NIGHT,
                color=INK if reveal else "white",
            )
        )
    height = (500 if footer else 410) if reveal else (338 if footer else 286)
    return tableau(
        SUN if reveal else NIGHT,
        *art,
        h=height,
        shape="rise" if reveal else "inset",
        gap=gap,
        sound="" if reveal else sound,
        over=overlays,
    )


def wide(bg, cast, *, text="", speaker=0, foreground=(), gap=40, shape="rise", h=475):
    """같은 공간을 보는 1~3명의 전신과 전경 소품."""
    if not 1 <= len(cast) <= 3 or not 0 <= speaker < len(cast):
        raise ValueError(
            "한 장면에 한 명부터 세 명까지 등장합니다. 화자 번호는 0부터 셉니다."
        )
    if h < 400:
        raise ValueError("전신 장면 높이는 400 이상으로 잡으세요.")
    pitch = 600 / len(cast)
    zoom = min(1.05, pitch / 248)
    y = h - 152 * zoom
    layers = []
    for i, who in enumerate(cast):
        x = (i + 0.5) * pitch
        layers.append(_subject(who, x, y, zoom, reverse=x > 300))
    over = list(foreground)
    if text:
        x = (speaker + 0.5) * pitch
        over.append(_bubble(text, min(367, max(233, x)), 83, (x, y - 97 * zoom), 444))
    return tableau(bg, *layers, h=h, gap=gap, shape=shape, over=over)


def _row(cards, x, y, focus, pitch=600):
    size = min(61, (pitch - 10) / max(len(cards.items), 1) - 12)
    if size < 46:
        raise ValueError("카드를 읽기 어렵습니다. 카드 수나 열 수를 줄이세요.")
    return cards.row(x, y, focus=focus, size=size)


def counter(first, second, cards, footer, *, focus=(), bg="cafe", keep=None):
    """두 화자와 같은 탁자에 배열을 놓고 변화를 보여 준다."""
    focus = tuple(focus)
    if keep is not None:
        if keep not in ("left", "right") or len(focus) != 1:
            raise ValueError("기준 카드 한 장과 남길 방향 left 또는 right를 정하세요.")
    close_up = (keep is not None and 2 <= len(cards.items) <= 4) or (
        len(cards.items) == 1 and bool(focus)
    )
    row = (
        cards.row(300, 443, focus=focus, size=103, gap=18)
        if close_up else _row(cards, 300, 380, focus)
    )
    guides = []
    if keep is not None:
        pivot = cards.keys.index(focus[0])
        left = keep == "left"
        span = row.regions[:pivot] if left else row.regions[pivot + 1:]
        if not span:
            raise ValueError("선택한 방향에 남는 카드가 없습니다.")
        a, b = span[0], span[-1]
        start, end = a.x - a.w / 2 - 4, b.x + b.w / 2 + 4
        top, height, y = (384, 118, 511) if close_up else (342, 76, 427)
        guides.append(box(start, top, end - start, height, TEAL, 12))
        x = row.regions[pivot].x
        guides.append(arrow(x, y, (start + end) / 2, y, TEAL, 4))
    layers = []
    face, zoom, desk = (285, 1.02, 360) if close_up else (245, 0.78, 309)
    extra = 84 if close_up else 0
    for i, (who, text) in enumerate((first, second)):
        x = 150 + i * 300
        reverse = bool(i)
        if keep is not None and isinstance(who, tuple) and who[2:] == ("pointingright",):
            reverse = keep == "left"
        layers.append(_subject(who, x, face, zoom, reverse=reverse))
        if text:
            layers.append(_bubble(text, x, 77, (x, 185 if close_up else 170), 285, 28, compact=True))
    layers.extend(
        [
            box(0, desk, 600, 480 + extra - desk, "#efbd92", 0),
            box(0, desk, 600, 15, "#ffe5ba", 0, 3),
            *guides,
            row,
            word(footer, 300, 462 + extra, 29),
        ]
    )
    return tableau(bg, *layers, h=489 + extra, shape="wide")


def take(cards, who, text, *, stack=False, gap=32):
    """큐의 앞이나 스택의 위에서 한 장이 빠져나오는 순간을 그린다."""
    if not 2 <= len(cards.items) <= 5 or type(stack) is not bool:
        raise ValueError("카드 2~5장과 stack의 참·거짓 값을 확인하세요.")
    index = -1 if stack else 0
    picked, rest = cards.split([cards.keys[index]], cards.keys[:-1] if stack else cards.keys[1:])
    _, value, color = picked.items[0]
    ticket = Ticket(value, color)
    line = _wrap(text, 345 if stack else 450, 28)
    if line.count("|") > 2:
        raise ValueError("표를 꺼내는 컷에는 대사를 세 줄까지 넣으세요.")
    n = len(rest.items)
    if stack:
        top = max(275, 419 - 86 * (n - 1))
        bottom = top + 86 * (n - 1)
        return tableau(
            "#def5f1",
            _subject(who, 418, 317, 1.15, 6, True),
            p(f"M55 {top - 45}V{bottom + 53}H163V{top - 45}", "none", 5),
            rest.row(109, (bottom + top) / 2, size=76, gap=10, vertical=True),
            arrow(109, top - 50, 109, 183, stroke=6),
            ticket.draw(109, 99, 1.36, 10),
            fx("spark", 198, 172, 0.65),
            h=bottom + 78, shape="wide", gap=gap,
            over=[say(line, 382, 82, (418, 177), size=28)],
        )
    pitch = min(90, 238 / n)
    front = 582 - n * pitch
    x = min(281, front - 104)
    return tableau(
        "#fff0df",
        _subject(who, 108, 289, 1, -5),
        rest.row((front + 582) / 2, 257, size=pitch - 9, gap=9),
        p(f"M{front - 5} 311H584", "none", 5),
        arrow(front - 6, 257, x + 64, 257, stroke=6),
        ticket.draw(x, 257, 1.28, -8),
        fx("spark", x + 69, 185, 0.72),
        h=444, shape="rise", gap=gap,
        over=[say(line, 290, 82, (108, 173), size=28)],
    )


def _cells(n):
    if not 1 <= n <= 3:
        raise ValueError("한 화면에 한 열부터 세 열까지 놓으세요.")
    pitch = 600 / n
    return [(pitch * (i + 0.5), pitch) for i in range(n)]


def branch(title, cards, groups, footer, *, focus=(), bg="#dcf5ed"):
    """위쪽 배열을 아래쪽의 1~3개 그룹으로 나누고 누락과 중복을 검사한다."""
    groups = tuple(groups)
    focus = tuple(focus)
    rows = cards.split(*[keys for _, keys in groups])
    layers = [_row(cards, 300, 159, focus)]
    for (x, pitch), (heading, _), row in zip(_cells(len(groups)), groups, rows):
        layers.extend(
            [
                arrow(300, 214, x, 264),
                word(heading, x, 309, 28, width=pitch - 18),
                _row(row, x, 372, set(focus).intersection(row.keys), pitch),
            ]
        )
    return tableau(
        bg, *layers, word(footer, 300, 460, 29), h=493, caption=title, shape="wide"
    )


def changes(title, columns, footer, *, bg="#ebe1fa"):
    """각 열에서 같은 카드를 재배열한다. 별도 강조가 없으면 이동한 카드를 표시한다."""
    layers = []
    for (x, pitch), (heading, before, order, focus) in zip(
        _cells(len(columns)), columns
    ):
        after = before.reorder(order)
        if focus is None:
            focus = after.moved(before)
        focus = tuple(focus)
        layers.extend(
            [
                word(heading, x, 157, 28, width=pitch - 24),
                _row(before, x, 220, focus, pitch),
                arrow(x, 270, x, 317),
                _row(after, x, 370, focus, pitch),
            ]
        )
    return tableau(
        bg, *layers, word(footer, 300, 468, 29), h=505, caption=title, shape="wide"
    )
