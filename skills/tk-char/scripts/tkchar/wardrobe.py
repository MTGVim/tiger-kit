"""Interchangeable everyday tops and traveling clothes, centered on the torso."""

DEFAULTS = {
    "tom": "zipup",
    "bomi": "cardigan",
    "jun": "overshirt",
    "nari": "stripe",
    "seol": "trail",
    "sora": "leaf",
    "lua": "mantle",
}
FABRICS = {
    "zipup": ("#78bdad", "#347875"),
    "cardigan": ("#ffe7bb", "#dda66a"),
    "overshirt": ("#90bbdf", "#4d78a6"),
    "stripe": ("#fff2df", "#edada1"),
    "trail": ("#86cbc5", "#236568"),
    "leaf": ("#c7e1a1", "#66a171"),
    "mantle": ("#aeb6db", "#545d8e"),
}


def stroke(d, c, w=2):
    from .cast import p, INK

    return p(d, "none", w).replace(INK, c)


def top(name, back):
    from .cast import IVORY, box, p, e, duo

    a, b = FABRICS[name]
    cut = "M-42 47Q-58 79 -54 105Q0 114 54 105Q57 79 42 47Z"
    base = p(
        cut,
        {
            "stripe": IVORY,
            "zipup": "#408985",
            "cardigan": "#f2c289",
            "overshirt": "#6794bd",
            "trail": "#f1d29f",
            "leaf": "#529675",
            "mantle": "#616497",
        }[name],
        3,
    )
    hem = "M-50 99Q0 106 50 99"
    if name == "zipup":
        s = base + stroke(hem, "#265865", 3)
        if back:
            return (
                s
                + p("M-41 54Q-31 89 0 91Q32 89 41 54Z", "#64b3a7", 3)
                + stroke("M0 63V86", "#428484")
            )
        return (
            s
            + p("M-23 53L-13 108H13L23 53", IVORY, 2.7)
            + duo(
                p("M12 75L27 51L47 52Q43 72 12 78Z", "#2c686a", 2.6)
                + stroke("M24 68L25 88", IVORY, 2.5)
                + e(25, 88, 2.3, 3, IVORY, 1.3)
                + stroke("M43 85L33 97", "#265865", 2.8)
            )
            + box(-6, 77, 12, 6, "#efa54f", 2)
        )
    if name == "cardigan":
        s = base + stroke(hem, "#ba7650", 2.3)
        if back:
            return s + stroke("M-30 57Q0 78 30 57", "#fcdfac", 5)
        return (
            s
            + p("M-30 52Q-15 78 0 82Q15 78 30 52Z", IVORY, 2.3)
            + stroke("M0 82V107", "#9b6145")
            + e(0, 87, 3.2, 3.2, "#ab5a35", 1.4)
            + e(0, 98, 3.2, 3.2, "#ab5a35", 1.4)
            + duo(p("M19 83H39V91Q29 101 19 91Z", "#ffdda8", 1.9))
        )
    if name == "overshirt":
        s = base + stroke(hem, "#436d99", 2.7)
        if back:
            return s + stroke("M-41 75Q0 79 41 75", "#355883", 2.4)
        return (
            s
            + p("M-18 53L-15 108H15L19 53", IVORY, 2.3)
            + duo(
                p("M14 61L30 51L41 67L23 77Z", "#a1c6e4", 2.4)
                + p("M22 81H38V92L30 96L22 92Z", "#5080a8", 1.8)
                + e(30, 85, 1.8, 1.8, IVORY)
            )
        )
    if name == "stripe":
        s = base + "".join(
            stroke(f"M-49 {y}Q0 {y + 5} 49 {y}", "#d66c65", 5.5) for y in (70, 82, 94)
        )
        if not back:
            s += (
                stroke("M-37 61L29 106", "#594135", 6)
                + box(-35, 84, 43, 22, "#bd7046", 6, 2.3)
                + p("M-34 89Q-13 99 7 89", "none", 2)
                + e(-13, 94, 3, 3, "#ffdb85", 1.4)
            )
        return s
    if name == "trail":
        s = (
            base
            + box(-51, 91, 102, 12, "#875035", 4, 2.5)
            + box(-13, 90, 26, 14, "#edb654", 3, 2)
            + box(-7, 94, 14, 6, "#7d5037", 1)
        )
        s += p(
            "M-41 45Q-54 61 -62 87Q-31 94 0 80Q31 94 62 87Q54 61 41 45Z", "#237675", 3.2
        )
        s += duo(stroke("M2 75Q28 87 54 83", "#83d5ba", 2.8))
        if not back:
            s += (
                duo(p("M0 74Q25 72 42 50L29 50L0 60Z", "#57ad9b", 2))
                + e(0, 73, 8, 8, "#f8cc6b", 2.3)
                + p("M0 67L3 75L0 78L-3 73Z", "#945534", 0)
            )
        return s
    if name == "leaf":
        s = base + duo(
            p("M0 64Q15 64 44 50Q49 90 28 106Q11 97 0 87Z", "#97c571", 2.4)
            + stroke("M6 83Q22 86 36 65", "#f7ea99", 2.3)
        )
        if not back:
            s += p("M0 67L10 78L0 93L-10 78Z", "#fed66f", 2) + e(
                0, 79, 4, 6, "#358b7d", 1.5
            )
        return s
    s = base + duo(
        p("M0 52L45 45L59 106Q36 119 7 104L0 72Z", "#464472", 3)
        + stroke("M11 99Q38 112 54 101", "#c2b9ed", 2)
        + e(31, 92, 2.5, 2.5, "#ffe8a1")
    )
    s += p("M-47 45Q0 60 47 45L54 70Q0 91 -54 70Z", "#b46c95", 3)
    if not back:
        s += p("M0 66L4 76L14 80L4 83L0 94L-4 83L-14 80L-4 76Z", "#ffda82", 1.9)
    return s
