"""Small, deterministic authoring palette. No network, no random global state."""

import re
from .cast import PEOPLE, INK, IVORY, g, p, e, box, duo, heart, sleeve

IRIS = {
    "seol": "#208e8a",
    "jun": "#488485",
    "bomi": "#a3544f",
    "nari": "#4e8761",
    "sora": "#319d85",
    "lua": "#905ca7",
    "tom": "#966347",
}
OPTIONS = {
    "style": list(PEOPLE),
    "gender": ["female", "male"],
    "species": ["human", "elf", "horn", "fox", "wolf", "cat"],
    "hair": "#452d3a #f3d899 #bb5c44 #354364 #6d789e #d89495 #7c5075 #463a32 #a9ccd0 #bd9276 #c3b1db #f7efdc".split(),
    "skin": "#ffead9 #ffe0cb #ffefeb #ffdccb #ffd8be #f9ccb1".split(),
    "iris": "#208e8a #3e78b6 #9a4933 #9f68ac #629d58 #b47626 #475589 #c04e78".split(),
    "glasses": ["none", "round", "square", "gold"],
    "detail": ["none", "freckles", "beauty", "heart", "beard", "bandage"],
    "ornament": ["none", "moon", "flower", "crown", "ribbon", "leaf"],
    "shape": ["soft", "long", "wide"],
}


def pick(seed, key):
    value = 2166136261
    for b in (seed + "|" + key).encode("utf8"):
        value = ((value ^ b) * 16777619) & 0xFFFFFFFF
    return OPTIONS[key][(value >> 8) % len(OPTIONS[key])]


def person(seed, **changes):
    if not isinstance(seed, str) or not seed.strip():
        raise ValueError("Supply a seed")
    if changes.get("style") == "doyun":
        changes["style"] = "tom"
    for k, v in changes.items():
        if k not in OPTIONS or (
            v not in OPTIONS[k]
            and not (
                k in ("hair", "iris", "skin") and re.fullmatch("#[a-fA-F0-9]{6}", v)
            )
        ):
            color = " #rrggbb" if k in ("hair", "iris", "skin") else ""
            raise ValueError(
                f"{k}={v!r} 대신 {' '.join(OPTIONS.get(k, OPTIONS))}{color} 중에서 고르세요."
            )
    result = {k: changes.get(k, pick(seed, k)) for k in OPTIONS}
    if result["detail"] == "beard" and "detail" not in changes:
        result["detail"] = "none"
    return result


def overlay(kind, name):
    gold = "#e4a14c"
    if name == "none":
        return ""
    if kind == "glasses":
        s = duo(
            (
                box(7, -6, 41, 32, "none", 7, 3)
                if name == "square"
                else e(27, 10, 20, 18, "none", 3)
            )
            + p("M7 9L0 8", "none", 3)
        )
        return s.replace(INK, "#ad6729" if name == "gold" else INK)
    if kind == "detail":
        return {
            "beauty": e(36, 26, 2.6, 2.6, INK),
            "freckles": duo(
                e(36, 21, 1.7, 1.7, "#ad6950")
                + e(43, 25, 1.6, 1.6, "#ad6950")
                + e(46, 19, 1.5, 1.5, "#ad6950")
            ),
            "beard": p("M-40 36Q0 63 40 36Q28 61 0 61Q-30 60 -40 36", "#6e453e", 2),
            "heart": g("translate(42 23) scale(.48)", heart("#d83566")),
            "bandage": g(
                "translate(-44 23) rotate(18)",
                box(-11, -4, 22, 9, "#ffefcd", 3, 1.5)
                + box(-4, -3, 8, 7, "#e6a369", 1),
            ),
        }[name]
    if name == "crown":
        return g(
            "translate(0 -81) rotate(5)",
            p("M-24 8L-31 -21L-12 -10L0 -30L12 -10L31 -21L24 8Z", "#ffda71", 3)
            + e(0, -6, 5, 5, "#fc7973", 2),
        )
    return g(
        "translate(-49 -34) rotate(-12)",
        {
            "moon": p("M6 -15A16 16 0 1 0 14 9Q-9 7 6 -15Z", "#ffdd73", 2.5),
            "flower": "".join(
                g(f"rotate({a})", e(0, -10, 7, 9, "#ffe6ef", 1.8))
                for a in range(0, 360, 72)
            )
            + e(0, 0, 6, 6, gold, 2),
            "leaf": duo(p("M0 5Q1 -17 19 -12Q18 4 0 5Z", "#85d8a8", 2)),
            "ribbon": duo(p("M0 0L19 -13Q26 0 19 12Z", "#f57789", 3))
            + e(0, 0, 6, 6, "#ffd2cb", 2),
        }[name],
    )


def customize(raw, traits, angle):
    k = traits["style"]
    skin, hair, light = PEOPLE[k]
    replacements = {
        skin: traits["skin"],
        hair: traits["hair"],
        IRIS[k]: traits["iris"],
        light: "#ffffff",
    }
    raw = re.sub("#[0-9a-fA-F]{6}", lambda m: replacements.get(m[0], m[0]), raw)
    raw += ear_layer(traits, angle == "back")
    if angle != "back":
        face = overlay("glasses", traits["glasses"]) + overlay(
            "detail", traits["detail"]
        )
        face += identity_marks(traits["gender"], traits["species"])
        raw += g(
            "translate(16 0) scale(.86 1)" if angle == "side" else "translate(0 0)",
            face,
        )
        raw += overlay("ornament", traits["ornament"])
    raw = g("scale(1.04 .96)" if traits["gender"] == "male" else "scale(.97 1.02)", raw)
    return g(
        {"soft": "scale(1)", "long": "scale(.92 1.04)", "wide": "scale(1.06 .96)"}[
            traits["shape"]
        ],
        raw,
    )


def skin_sleeves(body, traits, identity, wear=""):
    k = traits["style"]
    suffix = f"{k}-skin{identity}-"
    table = "".join(
        sleeve(k, kind, wear) for kind in ("lift", "out", "in", "down", "think")
    )
    return (
        "<defs>"
        + table.replace(PEOPLE[k][0], traits["skin"]).replace(
            f'id="{k}-', f'id="{suffix}'
        )
        + "</defs>"
        + body.replace(f"url(#{k}-", f"url(#{suffix}")
    )


def ears(kind, back):
    if kind == "elf":
        return duo(
            p("M61 1Q79 0 111 -27Q109 12 66 26Z", "#fedccb", 3.6)
            + p("M74 11L100 -14Q88 8 74 11", "#f7988e", 0)
            + e(87, 14, 5, 5, "#ffe392", 2)
        )
    if kind == "horn":
        return duo(
            p("M38 -66Q68 -76 61 -102C94 -87 85 -48 60 -39Z", "#e6b47e", 4)
            + p("M61 -78Q70 -68 80 -68M53 -66Q63 -55 73 -55", "none", 2)
        )
    if kind == "human":
        return ""
    outline, tint, inside = {
        "fox": (
            "M29 -69Q36 -97 77 -127Q89 -89 70 -45",
            "#ef9253",
            "M45 -77L72 -111L63 -61Z",
        ),
        "wolf": (
            "M27 -68L52 -121L63 -108L75 -111L70 -94Q85 -77 67 -44",
            "#7a83a6",
            "M42 -76L55 -105L66 -57Z",
        ),
        "cat": (
            "M26 -70Q48 -98 79 -99Q89 -69 68 -40",
            "#594966",
            "M43 -73Q54 -86 71 -89L65 -57Z",
        ),
    }[kind]
    bit = p(outline, tint, 4.5)
    if not back:
        bit += p(inside, "#ffd0bb", 2.5)
    if kind == "fox":
        bit += p("M59 -109L76 -124L78 -101Z", "#553445", 0)
    if kind == "wolf":
        bit += p("M53 -63L67 -72L65 -53L59 -60Z", IVORY, 0)
    if kind == "cat":
        bit += e(74, -59, 4.5, 4.5, "#ffdb68", 2)
    return duo(bit)


def tail(species, back):
    if species == "fox":
        s = p(
            "M3 107Q56 118 60 83Q62 53 113 43Q106 51 106 78C111 121 64 143 5 123Z",
            "#f29957",
            4,
        ) + p("M72 64Q81 52 110 46Q101 59 104 85L94 76L87 82L85 69Z", IVORY, 0)
    elif species == "wolf":
        s = p(
            "M0 104Q51 104 61 81L71 87L89 67L86 80L109 72Q98 121 76 115L82 124Q45 130 0 119Z",
            "#7885ab",
            4,
        ) + p("M76 94L88 89L104 79L93 100L83 112L77 104Z", "#e2edf8", 0)
    elif species == "cat":
        s = p(
            "M0 105Q61 127 74 74Q75 53 95 61Q108 73 91 99Q63 139 0 120Z", "#594966", 4
        ) + p("M77 72Q81 53 97 70L96 81Z", "#ffe4ef", 0)
    else:
        return ""
    return s if back else g("scale(-1 1)", s)


def identity_marks(gender, species):
    s = (
        duo(p("M17 -7Q28 -14 37 -10", "none", 3.2))
        if gender == "male"
        else duo(e(55, 29, 3.5, 4.5, "#ffdd92", 1.5))
    )
    if species in ("wolf", "cat", "fox"):
        s += duo(p("M42 22L55 19M44 27L56 28", "none", 2.2).replace(INK, "#a2585e"))
    return s


def ear_layer(t, back):
    bits = ears(t["species"], back).replace("#fedccb", t["skin"])
    if t["style"] == "seol":
        bits = bits.replace("#ef9253", t["hair"])
    return bits
