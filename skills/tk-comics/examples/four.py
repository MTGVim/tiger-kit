from comic import actor, box, e, fx, g, p, panel, save, say, word


TITLE = "달 두 개"
SKY = "#252746"
WATER = "#465b83"
MOON = "#ffe8a6"
RIPPLE = "#a7bad6"


def line(path, color, width=3):
    return p(path, "none", width).replace('stroke="#332332"', f'stroke="{color}"')


def ridge():
    return p(
        "M0 203L51 172L73 178L136 128L202 182L246 166L320 207"
        "L395 171L463 192L532 151L600 190V234H0Z",
        "#373b62",
        0,
    )


def moon(x, y, radius):
    return (
        e(x, y, radius + 17, radius + 17, "#383957")
        + e(x, y, radius, radius, MOON)
        + e(
            x - radius * 0.22,
            y + radius * 0.22,
            radius * 0.24,
            radius * 0.18,
            "#f8d799",
        )
        + e(
            x + radius * 0.36,
            y - radius * 0.25,
            radius * 0.13,
            radius * 0.15,
            "#f8d799",
        )
    )


def lake():
    return (
        ridge()
        + box(0, 222, 600, 198, WATER, 0)
        + line("M0 222H600", "#8496b6", 2)
        + p(
            "M0 259Q71 264 100 308Q145 352 216 383L251 420H0Z",
            "#31324d",
            0,
        )
        + line("M0 259Q71 264 100 308Q145 352 216 383", "#7182a7", 3)
        + line(
            "M191 252h61m15 0h13M396 257h65m14 0h42"
            "M159 288h35m25 0h21M450 329h41m14 0h47M287 374h57m18 0h19",
            RIPPLE,
            2,
        )
    )


def stars():
    return "".join(
        e(x, y, radius, radius, "#f7e6cd")
        for x, y, radius in (
            (41, 46, 2),
            (187, 100, 2),
            (236, 42, 2.5),
            (273, 151, 2),
            (330, 61, 2),
            (515, 72, 3),
            (548, 133, 2),
            (572, 33, 2),
        )
    )


def reflected_moon():
    return (
        e(383, 315, 52, 38, "#657694")
        + line(
            "M355 289h55M343 299h80M337 311h92M344 323h78M351 335h63M365 346h32",
            MOON,
            6,
        )
        + line("M318 355h33m12 0h53m15 0h30", RIPPLE, 2)
    )


def photo():
    portrait = actor("chiro", 0, 0, 1.85, "smile", "fly", tilt=-4)
    return (
        box(-139, -131, 278, 270, "#fff5db", 8, 4)
        + box(-124, -116, 248, 224, "#3c4268", 3)
        + '<clipPath id="photo-edge"><rect x="-124" y="-116" width="248" height="224" rx="3"/></clipPath>'
        + '<g clip-path="url(#photo-edge)">'
        + e(79, -67, 23, 23, MOON)
        + portrait("photo")
        + "</g>"
    )


panels = [
    panel(
        SKY,
        stars(),
        moon(383, 130, 45),
        lake(),
        reflected_moon(),
        actor("bit", 112, 258, 0.82, "smile", "stand", "side", held="camera", look=3),
        say("달 두 개를|한 장에 담아야지.", 155, 76, (149, 204), size=30),
        gap=20,
    ),
    panel(
        SKY,
        stars(),
        moon(383, 130, 45),
        lake(),
        reflected_moon(),
        actor(
            "bit", 122, 260, 0.72, "surprised", "stand", "side", held="camera", look=3
        ),
        line("M523 123l-56 35m59-11l-29 19m43-12l-16 10", RIPPLE, 3),
        actor("chiro", 339, 223, 1.03, "excited", "fly", "side", flip=True, turn=-18),
        say("잠깐! 나도!", 240, 76, (291, 165), size=31),
        gap=20,
    ),
    panel(
        "#ffeabb",
        p(
            "M247 215L0 132V60ZM259 211L147 0H220ZM351 208L385 0H450Z"
            "M369 217L600 31V112ZM386 232L600 201V255ZM367 268L600 349V420Z"
            "M286 276L185 420H103ZM242 263L0 349V288Z",
            "#ffd583",
            0,
        ),
        e(305, 237, 124, 104, "#fff6db"),
        fx("spark", 73, 249, 0.85),
        fx("spark", 505, 185, 1.2),
        actor("chiro", 310, 241, 1.28, "excited", "fly", tilt=-10, turn=-9),
        word("찰칵!", 307, 120, 67, -8, color="#5c3c58", rim="#fff6db"),
        gap=20,
    ),
    panel(
        "#e8dded",
        e(186, 303, 163, 65, "#d7c9e2"),
        g("translate(180 232) rotate(-8)", photo()),
        actor("chiro", 477, 141, 0.62, "curious", "sit", "side", flip=True, look=2),
        actor("bit", 453, 313, 0.55, "smile", "pointingright", "side", flip=True),
        say("두 개 다 찍혔어?", 428, 55, (461, 96), size=26),
        say("응. 네 볼.", 470, 232, (459, 263), size=25),
        gap=20,
    ),
]


options = dict(cols=2, paper="#faf3e6")
if __name__ == "__main__":
    save("four", TITLE, panels, **options)
