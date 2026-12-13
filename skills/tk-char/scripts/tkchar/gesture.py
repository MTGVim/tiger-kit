"""An optional arm outline. Coordinates are mirrored for the left side."""

from math import hypot, atan2, degrees


def arm_parts(x, y, bend=0, wing=False):
    """An open shoulder and a rounded mitten share one outline."""
    if not (62 <= x <= 132 and -35 <= y <= 116 and -24 <= bend <= 24):
        raise ValueError("Use local hand targets x 62..132, y -35..116, bend -24..24")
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

    tr, outline, cuff, hand = arm_parts(*target, wing=k == "chiro")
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
    return g(f"scale({d} 1) " + tr, layers)
