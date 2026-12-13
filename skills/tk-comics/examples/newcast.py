from comic import actor, box, e, fx, g, item, p, panel, person, save, say, word


courier = person(
    "단비",
    species="elf",
    gender="female",
    style="bomi",
    shape="soft",
    hair="#a94e37",
    iris="#8b4e3d",
    skin="#ffdccb",
    glasses="none",
    detail="freckles",
    ornament="leaf",
)
keeper = person(
    "밤톨",
    species="cat",
    gender="male",
    style="tom",
    shape="wide",
    hair="#62518b",
    iris="#2b7888",
    skin="#ffead9",
    glasses="gold",
    detail="none",
    ornament="none",
)

CLOUDS = "M-8 241Q35 218 67 240Q105 203 148 230Q220 211 250 254Q316 225 375 249Q430 206 480 235Q545 207 608 230V490H-8Z"
STARFIELD = (
    (40, 44, 2),
    (76, 117, 2),
    (154, 36, 2),
    (264, 155, 3),
    (290, 70, 2),
    (339, 122, 2),
    (372, 36, 3),
    (462, 88, 2),
    (523, 35, 2),
    (568, 114, 3),
    (581, 207, 2),
    (503, 212, 2),
)


def gradient(name, top, bottom):
    return (
        f'<defs><linearGradient id="{name}" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/>'
        "</linearGradient></defs>"
    )


def sky(name, top, bottom, h):
    return (
        gradient(name, top, bottom)
        + box(0, 0, 600, h, f"url(#{name})", 0)
        + "".join(e(x, y, r, r, "#f6e8d1") for x, y, r in STARFIELD)
    )


def stroke(d, color, width):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def roof(level, siding, trim):
    return (
        box(0, level, 600, 100, siding, 0)
        + stroke(f"M0 {level}H600", trim, 5)
        + stroke(f"M0 {level + 18}H600", trim, 1.5)
        + stroke(
            f"M100 {level + 20}L74 {level + 50}M503 {level + 20}L532 {level + 50}",
            trim,
            1.5,
        )
    )


def door():
    return (
        p("M329 342V156Q329 98 389 98H485Q546 98 546 156V342Z", "#364066", 5)
        + p("M352 339V164Q352 121 401 121H471Q520 121 520 164V339Z", "#786985", 3)
        + e(436, 181, 28, 28, "#313655", 3)
        + p("M446 160A23 23 0 1 0 453 191Q426 190 446 160Z", "#ffdd8e", 0)
        + e(494, 270, 7, 7, "#f7cf82", 2)
        + box(321, 333, 234, 10, "#ad8b93", 3, 2)
        + box(326, 201, 11, 24, "#fce4ab", 3, 2)
    )


def moon(x, y, scale, lit):
    fill, line, crater = (
        ("#ffe39b", "#ffeec3", "#f5be6d") if lit else ("#3f486d", "#8290a9", "#323957")
    )
    glow = (
        f'<g opacity=".14">{e(0, 0, 117, 117, fill)}</g>'
        f'<g opacity=".21">{e(0, 0, 103, 103, fill)}</g>'
        if lit
        else ""
    )
    disc = (
        p("M-14 81H14V100H-14Z", crater, 3)
        + e(0, 0, 89, 89, fill, 0)
        + f'<ellipse cx="0" cy="0" rx="89" ry="89" fill="none" stroke="{line}" stroke-width="3"/>'
        + e(-31, -29, 15, 10, crater)
        + e(34, 22, 20, 14, crater)
        + e(17, -50, 8, 6, crater)
        + e(-36, 37, 10, 7, crater)
        + stroke("M-64 -14Q-65 -46 -36 -63", line, 3)
    )
    return g(f"translate({x} {y}) scale({scale})", glow + disc)


def service_rail(level):
    return stroke(
        f"M12 {level}H588M48 {level}V{level + 48}M552 {level}V{level + 48}",
        "#667491",
        6,
    ) + stroke(f"M12 {level - 2}H588", "#9a9fb0", 1.5)


panels = [
    panel(
        "#1e2445",
        sky("arrival", "#1d2549", "#4b5477", 398),
        p(CLOUDS, "#414e71", 0),
        door(),
        roof(344, "#404763", "#a78f9f"),
        actor(
            courier,
            202,
            239,
            0.77,
            "smile",
            "stand",
            "side",
            wear="denim",
            held="gift",
            look=2,
            shadow=True,
        ),
        say("달 앞으로 온|택배예요.", 186, 73, (220, 152), size=34, width=260),
        h=390,
        gap=18,
    ),
    panel(
        "#222a4d",
        sky("outage", "#192241", "#42476b", 394),
        p(CLOUDS, "#4a5377", 0),
        moon(444, 154, 1.18, False),
        service_rail(282),
        roof(331, "#424562", "#9d93a5"),
        actor(
            keeper,
            203,
            219,
            0.81,
            "hmm",
            "pointingright",
            "side",
            wear="field",
            look=3,
            shadow=True,
        ),
        say("마침 달이|나갔어요.", 172, 72, (230, 138), size=34, width=228),
        h=376,
        gap=18,
    ),
    panel(
        "#3e365d",
        sky("spark", "#252445", "#694c67", 344),
        '<defs><radialGradient id="bulb-light">'
        '<stop stop-color="#ffe5aa" stop-opacity=".83"/>'
        '<stop offset="1" stop-color="#eea16e" stop-opacity="0"/>'
        "</radialGradient></defs>",
        e(294, 240, 198, 149, "url(#bulb-light)"),
        actor(
            keeper,
            296,
            141,
            1.20,
            "excited",
            "stand",
            wear="field",
            held="bulb",
            tilt=3,
        ),
        fx("spark", 430, 250, 1.15),
        fx("spark", 174, 274, 0.68),
        word("파앗", 472, 187, 49, 9, color="#713a55", rim="#ffe7ad"),
        h=344,
        gap=18,
    ),
    panel(
        "#403858",
        sky("relight", "#2b2849", "#a66c7a", 514),
        p(
            "M-10 327Q52 286 117 311Q172 270 257 316Q353 282 418 322Q520 280 610 307V520H-10Z",
            "#9e778a",
            0,
        ),
        moon(384, 153, 1.29, True),
        item("star", 211, 95, 0.63),
        item("star", 253, 55, 0.55),
        item("star", 319, 34, 0.55),
        item("star", 505, 48, 0.55),
        item("star", 542, 106, 0.74),
        service_rail(383),
        roof(448, "#4c4763", "#cc9c9f"),
        actor(
            courier,
            164,
            353,
            0.70,
            "wink",
            "wave",
            "side",
            wear="denim",
            look=1,
            shadow=True,
        ),
        actor(
            keeper,
            431,
            348,
            0.73,
            "laugh",
            "stand",
            "side",
            flip=True,
            wear="field",
            tilt=-4,
            shadow=True,
        ),
        say("별 다섯 개|부탁드려요!", 143, 216, (188, 292), size=34, width=228),
        h=493,
        gap=26,
    ),
]

options = dict(paper="#fff2e1")
if __name__ == "__main__":
    save("newcast", "달 앞으로 온 택배", panels, **options)
