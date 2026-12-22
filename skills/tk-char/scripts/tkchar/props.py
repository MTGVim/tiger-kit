"""Small reusable drawings, stage sets and reaction marks."""

from .cast import INK, IVORY, p, e, g, box, duo, heart


PROPS = "mug laptop note book cake cookie clock phone letter plant umbrella bulb pencil gift pillow chart star camera".split()


def sparkle(c="#ffe275"):
    return p("M0 -22Q3 -4 17 0Q3 4 0 22Q-4 4 -17 0Q-3 -5 0 -22Z", c, 3)


def prop(name):
    cream = "#fff7e2"
    red = "#fe7571"
    blue = "#7cb9ee"
    mint = "#86d9bc"
    if name == "mug":
        return (
            e(30, 1, 16, 18, cream, 4)
            + e(30, 1, 9, 10, "#d4a692", 2)
            + p("M-33 -20H30V16Q30 34 9 34H-14Q-33 34 -33 14Z", "white", 4)
            + e(-1, -20, 32, 7, cream, 4)
            + e(0, -19, 26, 4, "#864f37")
            + g("translate(0 8)", heart("#ea9983"))
        )
    if name == "laptop":
        return (
            p("M-63 23H60L45 35H-49Z", "#8c8da7", 4)
            + p("M-46 26L-57 -28Q-58 -38 -47 -38H45Q57 -38 55 -26L46 26Z", "#d7d6e5", 4)
            + e(0, -5, 15, 13, "white", 2)
            + duo(e(8, -14, 5, 4, cream, 2) + e(5, -6, 2, 2, INK))
            + e(0, -2, 3, 2, INK)
        )
    if name in ("note", "chart"):
        s = box(-39, -43, 78, 86, cream, 5, 4) + "".join(
            box(i, -49, 5, 15, INK, 3) for i in range(-27, 34, 13)
        )
        return s + (
            "".join(
                box(i, y, 13, 26 - y, blue, 2)
                for i, y in [(-26, 4), (-6, -11), (14, -21)]
            )
            if name == "chart"
            else "".join(box(-23, i, 46, 3, "#d99e75") for i in (-19, -6, 7, 20))
        )
    if name == "book":
        return duo(
            p("M0 -22Q20 -40 50 -27V32Q20 21 0 39Z", mint, 4)
            + p("M3 -20Q23 -31 44 -24V20Q18 16 3 29Z", cream, 2)
            + p("M10 -10L35 -15M10 0L35 -5M10 10L35 5", "none", 2)
        )
    if name == "cake":
        return (
            e(0, 25, 53, 10, "#fffcf2", 3)
            + box(-39, -13, 78, 38, "#f4b570", 5, 4)
            + box(-37, 6, 74, 8, "#fff5ce", 1)
            + p(
                "M-40 -18H40V0Q28 13 23 0Q11 -10 4 3Q-7 13 -16 -1Q-32 12 -40 0Z",
                IVORY,
                3,
            )
            + e(0, -18, 40, 8, IVORY, 3)
            + e(0, -30, 13, 13, red, 3)
            + p("M-7 -43L2 -37L6 -47", mint, 3)
        )
    if name == "cookie":
        return (
            e(0, 0, 37, 37, "#efac54", 4)
            + e(-1, -2, 32, 32, "#ffcf81")
            + "".join(
                e(x, y, 5, 4, "#854933")
                for x, y in [
                    (3, -20),
                    (-19, -9),
                    (-3, 0),
                    (19, -4),
                    (-11, 18),
                    (14, 15),
                ]
            )
        )
    if name == "clock":
        return (
            duo(
                g("rotate(40)", e(0, -38, 16, 9, red, 4)) + p("M21 19l10 19", "none", 6)
            )
            + e(0, 1, 35, 35, red, 4)
            + e(0, 1, 28, 28, cream, 2)
            + p("M0 -19V1L15 9")
            + e(0, 1, 4, 4, INK)
        )
    if name == "phone":
        return (
            box(-24, -43, 48, 86, "#756988", 9, 4)
            + box(-19, -35, 38, 64, "url(#sky)", 5)
            + g("translate(0 -4)", heart("white"))
            + e(0, 36, 3, 3, "white")
        )
    if name == "letter":
        return (
            box(-45, -30, 90, 60, IVORY, 5, 4)
            + p("M-43 -26L0 7L43 -26M-42 27L-15 0M42 27L15 0", "none", 3)
            + heart(red)
        )
    if name == "plant":
        return (
            duo(
                p("M0 7Q-1 -27 38 -32Q41 0 0 7Z", mint, 3) + p("M0 3L26 -21", "none", 2)
            )
            + p("M0 5Q-28 -24 -5 -51Q21 -42 0 5Z", "#a8d266", 3)
            + p("M-26 5H26L20 38H-21Z", "#ef9364", 4)
            + box(-30, 1, 60, 11, cream, 4, 3)
        )
    if name == "umbrella":
        return (
            p("M0 -49V34Q-1 57 15 44", "none", 5)
            + p(
                "M-62 -2C-49 -62 49 -62 62 -2Q36 -14 24 -1Q-3 -16 -23 -1Q-42 -15 -62 -2Z",
                red,
                4,
            )
            + p("M-23 -3Q-18 -42 0 -42Q18 -42 24 -3Q-3 -16 -23 -3Z", cream, 2)
        )
    if name == "bulb":
        return (
            p(
                "M-13 22C-15 5 -32 5 -30 -15C-29 -50 29 -50 30 -15C32 5 15 5 13 22Z",
                "#ffe462",
                4,
            )
            + box(-15, 18, 30, 17, "#b3bdd9", 6, 4)
            + p("M0 17L-10 -7L0 0L10 -7M-10 27H10", "none", 3)
        )
    if name == "pencil":
        return g(
            "rotate(32)",
            box(-9, -46, 18, 76, "#ffbd49", 3, 3)
            + box(-9, -45, 18, 14, red, 3, 3)
            + p("M-9 30L0 47L9 30Z", cream, 3),
        )
    if name == "gift":
        return (
            duo(p("M0 -19Q-5 -55 -24 -39Q-40 -21 0 -19Z", red, 4))
            + box(-37, -15, 74, 52, "#ffdb75", 4, 4)
            + box(-42, -23, 84, 16, cream, 3, 4)
            + box(-8, -22, 16, 59, red, 2, 3)
        )
    if name == "pillow":
        return p(
            "M-59 -16Q-70 -39 -43 -29Q0 -35 43 -29Q70 -39 59 -16Q67 5 58 19Q69 39 42 30Q0 36 -42 30Q-69 39 -58 19Q-67 4 -59 -16Z",
            "#ffe298",
            4,
        ) + p("M-32 -21Q-8 -26 9 -22", "none", 4).replace(INK, "#fff8d3")
    if name == "star":
        return g("scale(2)", sparkle())
    if name == "camera":
        return (
            box(-24, -36, 48, 17, red, 4, 4)
            + box(-45, -25, 90, 58, cream, 6, 4)
            + box(-42, -11, 84, 32, "#777496", 0)
            + e(0, 4, 22, 22, IVORY, 4)
            + e(0, 4, 15, 15, "url(#sky)", 4)
            + e(-6, -1, 5, 5, "white")
            + e(32, -16, 4, 4, red)
        )
    raise ValueError(f"소품 {name!r} 대신 {' '.join(PROPS)} 중에서 고르세요.")
