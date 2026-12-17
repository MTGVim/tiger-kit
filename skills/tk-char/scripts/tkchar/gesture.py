"""An optional arm outline. Coordinates are mirrored for the left side."""

from math import hypot, atan2, degrees


def check_target(target):
    if not isinstance(target, (tuple, list)) or len(target) not in (2, 3, 4):
        raise ValueError("손마다 (x, y, 굽힘) 또는 (x, y, 굽힘, 'point')를 넣으세요.")
    x, y = target[:2]
    bend = target[2] if len(target) >= 3 else 0
    if (
        not all(type(v) in (int, float) for v in (x, y, bend))
        or not (62 <= x <= 132 and -150 <= y <= 116 and -24 <= bend <= 24)
        or (len(target) == 4 and target[3] != "point")
    ):
        raise ValueError(
            "손 위치는 x 62~132, y -150~116, 굽힘 -24~24입니다. 짚기는 'point'입니다."
        )


def check_hands(held, reach, rear=False):
    from .props import PROPS

    side = 0
    if isinstance(held, (list, tuple)):
        if (
            len(held) != 2
            or held[0] not in ("left", "right")
            or held[1] not in PROPS
            or rear
        ):
            raise ValueError("앞모습에서 한 손 소품을 ('left', 'note')처럼 지정하세요.")
        side = -1 if held[0] == "left" else 1
    if reach is not None:
        if rear or (held and not side):
            raise ValueError("앞모습에서 손을 지정하고 양손 소품은 빼세요.")
        if not isinstance(reach, (tuple, list)) or len(reach) != 2:
            raise ValueError("왼손과 오른손을 순서대로 지정하세요.")
        for target in reach:
            if target is not None:
                check_target(target)
    return side


def arm_parts(x, y, bend=0, wing=False):
    """An open shoulder and a rounded mitten share one outline."""
    check_target((x, y, bend))
    if wing:
        a = max(-63, min(58, degrees(atan2(y - 13, x - 49))))
        z = min(1.55, max(0.78, hypot(y - 13, x - 49) / 46))
        return (
            f"translate(49 13) rotate({a}) scale({z} 1)",
            "M-7 -7Q58 -34 40 -8Q55 0 27 10Q33 21 9 16L-8 9",
            "",
            "",
        )
    sx, sy = 43, 58
    dx, dy = x - sx, y - sy
    length = hypot(dx, dy)
    bend = max(-length * 0.31, min(bend, length * 0.31))
    bx, by = (sx + x) / 2 - bend * dy / length, (sy + y) / 2 + bend * dx / length
    r = min(18, 12 + length / 9)

    def sides(sign):
        tx, ty = x - bx, y - by
        l = hypot(tx, ty)
        end = (x - sign * r * ty / l, y + sign * r * tx / l)
        mid = (bx - sign * r * dy / length, by + sign * r * dx / length)
        root = (40, 40) if sign < 0 else (52, 78)
        if dy > 0 and dx < dy:
            root = (43, 41) if sign < 0 else (44, 78)
        return root, mid, end

    upper, lower = sides(-1), sides(1)

    def mix(a, b, t):
        return tuple(u + (v - u) * t for u, v in zip(a, b))

    def trim(points, t):
        a, b, c = points
        q = mix(b, c, t)
        return mix(mix(a, b, t), q, t), q, c

    def xy(point):
        return "%.2f %.2f" % point

    def curve(t):
        u, v = trim(upper, t), trim(lower, t)
        return f"M{xy(u[0])}Q{xy(u[1])} {xy(u[2])}A{r:.2f} {r:.2f} 0 0 1 {xy(v[2])}Q{xy(v[1])} {xy(v[0])}"

    t = max(0.61, 1 - 8 / length)
    return "", curve(0), curve(t - 3.8 / length), curve(t)


def paint_arm(k, d, target, skin=None, fabric=None):
    from .cast import g, p, IVORY

    tr, outline, cuff, hand = arm_parts(*target[:3], wing=k == "chiro")
    pointing = len(target) == 4 and k != "chiro"
    if pointing:
        # 손끝의 반원 대신 검지를 길게 내민 윤곽을 그린다.
        x, y = target[:2]
        angle = degrees(atan2(y - 58, x - 43))
        finger = g(
            f"translate({x} {y}) rotate({angle})",
            p("M10 -14H34A6 6 0 0 1 34 -2H15", skin or f"url(#{k})", 4.5)
            + p("M7 -13H15V-3H7Z", skin or f"url(#{k})", 0),
        )
    fill = fabric or f"url(#{k})"
    if skin:
        layers = (
            p(outline, fill, 0)
            + p(cuff, IVORY, 0)
            + p(hand, skin, 0)
            + p(outline, "none", 4.5)
        )
    else:
        layers = p(outline, fill, 4.5)
    return g(f"scale({d} 1) " + tr, layers + (finger if pointing else ""))
