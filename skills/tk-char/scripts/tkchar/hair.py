"""Short cuts stop at the temples. The long cut frames the face in two layers."""

from .cast import INK, PEOPLE, duo, p, e, g, box


def stroke(d, color, width=2):
    return p(d, "none", width).replace(INK, color)


# Each crown starts at the left temple and ends at the right temple.
CROWN = {
    "tom": "M-75 5C-99 -4 -90 -26 -82 -29C-99 -45 -86 -67 -70 -64C-77 -83 -54 -94 -39 -85C-38 -104 -11 -110 -1 -94C7 -114 40 -102 37 -85C56 -100 78 -82 69 -70C90 -75 99 -49 84 -39Q100 -20 80 0",
    "bomi": "M-81 13C-85 -55 -54 -84 -4 -84C51 -87 85 -52 81 10",
    "jun": "M-73 4Q-86 -20 -75 -35L-83 -33Q-81 -54 -57 -63Q-36 -86 -7 -79Q14 -90 35 -78L43 -86L44 -76Q78 -64 78 -24L85 -28L74 7",
    "nari": "M-72 5C-81 -47 -54 -83 -1 -82Q74 -86 74 4",
    "sora": "M-76 6C-84 -46 -48 -80 -9 -83Q-2 -94 5 -83C50 -81 81 -47 77 6",
    "lua": "M-74 4Q-87 -27 -70 -45C-73 -69 -47 -81 -27 -79Q-8 -90 9 -80Q52 -92 67 -54Q82 -39 74 6",
    "seol": "M-74 8C-93 -21 -72 -63 -39 -69Q-25 -88 -2 -83L-10 -95Q9 -93 18 -79C63 -83 91 -45 75 9",
}
FRINGE = {
    "tom": "Q77 16 66 14L58 -9Q41 0 34 -16C26 -7 9 -9 5 -20Q-6 -5 -20 -16Q-40 -5 -49 -20L-57 -12L-63 14Q-71 11 -75 5Z",
    "bomi": "Q82 32 61 37Q68 16 54 -16Q27 -9 7 -15L1 -32L-4 -15Q-29 -11 -53 -18Q-67 8 -60 35Q-79 31 -81 13Z",
    "jun": "L64 16L56 -12Q40 -17 29 -44Q12 -16 -18 -12L-10 -24Q-25 -15 -49 -13L-62 15L-73 4Z",
    "nari": "Q77 14 63 24Q66 8 55 -10Q41 -26 34 -50C24 -18 -5 -10 -23 -14L-13 -24Q-39 -12 -53 -14Q-64 -2 -62 23Q-74 12 -72 5Z",
    "sora": "C76 20 68 26 57 26Q62 21 62 11C43 7 21 -22 10 -53Q10 -27 18 -13L8 -19L10 -12Q-14 -9 -32 -16Q-39 -24 -41 -38C-54 -21 -60 10 -54 30Q-74 24 -76 6Z",
    "lua": "Q81 27 63 31L53 -15Q26 -10 9 -39Q4 -23 -20 -16L-16 -28Q-38 -10 -54 -15L-61 30Q-76 19 -74 4Z",
    "seol": "Q77 22 61 26L52 -18Q27 -11 11 -35L16 -9Q-9 -14 -28 -44Q-32 -19 -56 -10L-61 20Q-73 19 -74 8Z",
}
STREAK = {
    "bomi": "M-33 -62Q-49 -45 -47 -27M22 -59Q35 -42 34 -25",
    "jun": "M27 -61Q-1 -33 -35 -30M36 -59Q44 -42 60 -33",
    "nari": "M18 -66Q2 -44 -32 -34M36 -68Q56 -57 60 -31",
    "sora": "M-29 -62Q-40 -48 -38 -32M25 -64Q34 -28 65 -11",
    "lua": "M-11 -62Q-18 -43 -41 -31M13 -61Q19 -38 39 -30",
    "seol": "M-23 -65Q-17 -38 1 -29M10 -67Q24 -43 49 -33",
}


def bun(k):
    _, hair, light = PEOPLE[k]
    return g(
        "translate(33 -81) rotate(12)",
        p(
            "M-38 0Q-43 -26 -21 -32Q-7 -45 13 -35C36 -37 47 -14 34 5Q25 24 -16 18Q-34 15 -38 0Z",
            hair,
            4,
        )
        + stroke("M-30 -7Q-23 -28 3 -28M6 -20Q23 -19 25 -5", light, 3)
        + p("M-34 2Q0 -14 33 6L26 17L-28 14Z", "#e99168", 3),
    )


def audio(back):
    band = "M-79 1C-96 -125 90 -130 80 2"
    s = stroke(band, INK, 12) + stroke(band, "#586270", 6)
    s += duo(
        g(
            "translate(77 10) rotate(8)",
            box(-13, -23, 23, 49, "#363449", 10, 4)
            + box(-3, -19, 20, 41, "#f5a443", 9, 3.5)
            + box(3, -13, 7, 27, "#ffdc8a", 4)
            + stroke("M5 -7V5", "#b46636", 2),
        )
    )
    if not back:
        s += (
            stroke("M-79 25Q-77 44 -39 41", INK, 5)
            + box(-44, 36, 20, 10, "#5e6074", 5, 3)
            + e(-30, 41, 1.9, 1.9, "#8aefc9")
        )
    return s


def hair_layer(k, back, plain):
    _, hair, light = PEOPLE[k]
    edge = FRINGE[k] if not back else "Q78 51 21 57Q-20 63 -55 42Q-77 29 -75 5Z"
    if k == "sora" and back:
        s = p(CROWN[k], hair, 4.5) + stroke(
            "M-49 -28Q-60 40 -43 86M9 -45Q25 18 16 84M47 -15Q52 49 45 68", "#9b643e", 2
        ).replace("<path ", '<path opacity=".35" ')
    else:
        s = p(CROWN[k] + edge, hair, 4.5)
    if k == "tom":
        s += stroke(
            "M-68 -31C-75 -50 -46 -55 -47 -40Q-48 -33 -55 -36M-32 -52C-43 -71 -12 -79 -10 -61Q-9 -54 -17 -55M9 -42C4 -59 27 -65 31 -51Q34 -42 24 -42M47 -28Q43 -45 63 -42M31 -75Q46 -81 51 -69",
            light,
            3.8,
        ).replace("<path ", '<path opacity=".72" ')
        s += p("M-25 -32Q-9 -45 -1 -32Q-12 -38 -25 -32Z", light, 0)
        if back:
            s += stroke(
                "M-46 -12Q-52 0 -41 10Q-34 17 -25 9M-7 -8Q11 -17 17 -3Q21 8 10 10M35 2C58 -7 58 21 46 21M-26 26Q-12 19 -6 33",
                light,
                3,
            )
        if not plain:
            s += audio(back)
    else:
        s += p("M-56 -41Q-39 -65 -10 -61Q-32 -53 -38 -46L-40 -50Z", light, 0) + e(
            -53, -35, 4, 2.6, light
        )
        s += stroke(
            STREAK[k] if not back else "M-55 -10Q-48 23 -19 33M62 -11Q56 19 31 34",
            light,
            2.25,
        ).replace("<path ", '<path opacity=".54" ')
    if k == "sora" and not back:
        s += stroke(
            "M-42 -38Q-40 -49 -34 -56M11 -54L9 -64M28 -47Q47 -10 72 -7",
            INK,
            1.7,
        ).replace("<path ", '<path opacity=".52" ')
        s += p(
            "M-29 -42Q-12 -36 2 -42L4 -31Q-5 -26 -14 -29L-16 -34L-18 -30L-28 -33Z",
            light,
            0,
        )
        s += p("M16 -46L20 -47L24 -36L20 -34ZM23 -48L26 -49L30 -40L27 -39Z", light, 0)
    if not plain and not back:
        if k == "bomi":
            s += g(
                "translate(54 -29) rotate(22)",
                box(-12, -4, 24, 7, "#f49387", 3, 1.9)
                + box(-9, 5, 20, 5, "#ffd58b", 3, 1.8),
            )
        if k == "nari":
            s += duo(e(72, 27, 4.5, 4.5, "#fff8df", 2))
        if k == "sora":
            s += g(
                "translate(43 -34) rotate(-20)",
                duo(p("M0 0Q-1 -22 19 -18Q18 -1 0 0Z", "#78c29c", 2))
                + e(0, 0, 4.5, 4.5, "#f8cf66", 2),
            )
        if k == "lua":
            s += g(
                "translate(-47 -26)",
                p("M6 -10A12 12 0 1 0 10 8Q-6 9 6 -10Z", "#ffe095", 2),
            )
    if not plain and k in ("sora", "lua"):
        from .avatar import ears

        s += ears("elf" if k == "sora" else "horn", back).replace(
            "#fedccb", PEOPLE[k][0]
        )
    return s


def sidelocks(color, light):
    """Curl around the cheeks and over the shoulder, below the foreground hands."""
    lock = p(
        "M54 1C83 6 85 38 67 51C45 63 48 70 57 79Q41 78 36 66Q32 69 33 75C21 60 36 48 49 36Q58 26 54 1Z",
        color,
        3.6,
    )
    lock += p(
        "M73 26Q79 42 58 54Q42 62 47 70Q34 64 56 48Q70 39 73 26Z", "#442038", 0
    ).replace("<path ", '<path opacity=".13" ')
    lock += p("M38 51Q28 62 33 66Q34 58 41 55Z", light, 0)
    return lock + g("scale(-1 .93)", lock)


def long_hair(color, light):
    """A loose, flared layer behind the shoulders with tucked and curling ends."""
    lengths = p(
        "M-75 -21C-91 16 -65 37 -89 68Q-105 91 -82 103L-84 94C-74 117 -52 126 -33 113Q-16 124 0 117Q19 126 39 112C51 121 80 114 85 93L84 103Q107 84 87 63C69 44 89 7 75 -21Q0 -108 -75 -21Z",
        color,
        4.3,
    )
    lengths += duo(
        p(
            "M70 6C77 49 62 60 84 79Q95 96 67 105L69 100Q54 116 33 111Q69 97 54 73Q35 36 70 6Z",
            "#4b1c39",
            0,
        ).replace("<path ", '<path opacity=".16" ')
        + stroke("M68 25C50 80 89 75 66 101M37 79Q46 107 29 115", INK, 2.1).replace(
            "<path ", '<path opacity=".48" '
        )
        + p("M81 67Q97 80 88 88Q89 81 81 75Z", light, 0)
    )
    return lengths
