from random import Random

from comic import actor, box, e, fx, g, item, p, panel, say, save, word


TITLE = "달 세탁소"
NIGHT = "#222342"
TWILIGHT = "#424268"
CREAM = "#fcdfad"
MINT = "#a7d5c3"
GOLD = "#ffe498"
PLUM = "#62445a"


def colored_line(path, color, width):
    return f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def sky(height, seed):
    random = Random(seed)
    return box(0, 0, 600, height, NIGHT, 0) + "".join(
        e(random.randrange(10, 590), random.randrange(8, height), r, r, c)
        for r, c in [(1.3, "#8b86aa"), (1.8, "#d7c5cd"), (2.8, CREAM)] * 22
    )


def skyline(floor, color, seed):
    random = Random(seed)
    buildings = []
    x = -10
    while x < 600:
        width = random.randrange(30, 64)
        y = floor - random.randrange(35, 86)
        buildings.append(box(x, y, width, floor - y, color, 2))
        if random.choice([True, False]):
            buildings.append(box(x + 9, y + 11, 6, 9, "#aa8492", 1))
        x += width - 1
    return "".join(buildings)


def moon(x, y, scale=1, dirty=False, angle=0):
    crescent = p(
        "M25 -59C-27 -69 -62 -25 -48 20C-34 64 25 72 54 33"
        "C15 44 -17 18 -13 -14C-11 -36 6 -53 25 -59Z",
        "#c4a18a" if dirty else GOLD,
        3.5,
    )
    shade = colored_line("M-39 25Q-20 59 20 49", "#9a7180" if dirty else "#edac69", 6)
    shine = colored_line(
        "M-36 -23Q-26 -46 -5 -51", "#e6bf9f" if dirty else "#fff5cb", 4
    )
    pocket = colored_line("M-13 34Q-14 52 9 51Q21 48 23 39", "#aa796b", 3)
    mud = (
        (
            e(-28, 8, 12, 7, "#8e6979")
            + e(11, 39, 14, 8, "#8e6979")
            + e(-36, -7, 5, 4, "#8e6979")
        )
        if dirty
        else ""
    )
    return g(
        f"translate({x} {y}) rotate({angle}) scale({scale})",
        crescent + shade + shine + mud + pocket,
    )


def floorboards(top, bottom):
    return (
        box(0, top, 600, bottom - top, "#c89588", 0)
        + box(0, top, 600, 8, "#896070", 0)
        + "".join(
            colored_line(f"M0 {y}H600", "#ac7d7c", 2)
            for y in range(top + 29, bottom, 34)
        )
        + colored_line(f"M210 {top}L128 {bottom}M405 {top}L486 {bottom}", "#ac7d7c", 2)
    )


def shop_front():
    return (
        p("M116 366L225 147H453L564 366Z", "#30304d", 0)
        + p("M215 155L241 133H460L482 155Z", PLUM, 4)
        + box(215, 155, 267, 191, "#996778", 4, 4)
        + box(225, 169, 247, 46, "#f3c88f", 6, 4)
        + box(231, 226, 119, 92, "#ffd595", 3, 4)
        + colored_line("M289 227V318M232 264H350", "#9c697a", 4)
        + box(364, 222, 99, 124, "#634861", 5, 4)
        + box(375, 233, 77, 83, "#f4be89", 3, 3)
        + colored_line("M383 247L397 236M381 268L411 238", "#ffe8bd", 3)
        + e(450, 326, 4, 4, CREAM)
        + box(204, 340, 284, 13, PLUM, 2, 3)
        + p("M385 353H462L533 396H318Z", "#77576e", 0)
        + e(131, 364, 85, 12, "#474568")
        + colored_line("M72 363H120M129 365H171", "#84718c", 2)
    )


def washer(x, y, scale, loaded=False):
    drum = e(0, 13, 78, 78, "#68989e", 4) + e(0, 13, 61, 61, "#354f62", 3)
    load = (
        (
            moon(-9, 12, 0.66, True, -46)
            + item("star", 32, 8, 0.39, 24)
            + colored_line("M-42 -14Q-31 -41 -7 -42M24 50Q43 41 48 23", "#a6d7cb", 5)
            + e(-39, 29, 7, 7, MINT)
            + e(19, -27, 5, 5, MINT)
        )
        if loaded
        else colored_line("M-45 1Q-33 -38 4 -40", "#799eaa", 5)
    )
    return g(
        f"translate({x} {y}) scale({scale})",
        box(-110, -132, 220, 259, MINT, 16, 5)
        + box(-99, -121, 198, 47, "#ddd5b5", 10, 3)
        + box(-87, -109, 64, 22, "#425568", 4, 3)
        + e(-75, -98, 3, 3, "#fbe7a3")
        + e(-64, -98, 3, 3, "#fbe7a3")
        + e(69, -98, 14, 14, "#ecab85", 3)
        + colored_line("M69 -106V-99", PLUM, 2)
        + drum
        + load
        + box(65, -10, 17, 43, "#dde7bf", 6, 3)
        + colored_line("M-84 112H84", "#6fa59f", 3),
    )


def countertop():
    return (
        box(0, 330, 600, 66, "#ac776c", 0)
        + box(0, 325, 600, 17, "#754d60", 0)
        + box(0, 315, 600, 16, "#dfa584", 0)
        + colored_line("M26 323H574", "#ffd4a7", 2)
    )


panels = [
    panel(
        NIGHT,
        sky(410, 97),
        skyline(340, "#3c3b5d", 10),
        box(0, 340, 600, 70, "#2a2b48", 0),
        shop_front(),
        word("밤 세탁소", 348, 200, 29, color="#794e60", rim="#f3c88f"),
        actor("chiro", 139, 296, 0.55, "worried", "fly", "side", tilt=10),
        moon(166, 329, 0.48, True, -12),
        h=410,
        gap=35,
        cut="bleed",
    ),
    panel(
        "#f5c9a6",
        floorboards(348, 416),
        box(13, 107, 154, 197, "#a57383", 8, 4),
        box(24, 120, 132, 173, TWILIGHT, 5, 3),
        colored_line("M36 153L69 123M37 180L94 123", "#8881a1", 3),
        washer(502, 256, 0.70),
        actor(
            "rami", 204, 250, 0.94, "surprised", "stand", "side", look=2, shadow=True
        ),
        actor(
            "chiro", 421, 302, 0.92, "worried", "stand", "side", flip=True, shadow=True
        ),
        moon(352, 327, 0.78, True, -6),
        say("어쩌다가 이랬어?", 169, 61, (224, 197), size=28),
        say("제가 달을|웅덩이에 빠뜨렸어요.", 425, 123, (401, 229), size=28),
        h=416,
        gap=31,
    ),
    panel(
        "#eac9ad",
        floorboards(346, 395),
        g("rotate(-4 302 199)", washer(302, 203, 1.15, True)),
        actor("rami", 102, 284, 0.72, "surprised", "shrug", "side", look=3),
        actor("chiro", 511, 287, 0.89, "dizzy", "stand", "side", flip=True, tilt=-15),
        fx("shock", 461, 183, 0.72, 8),
        colored_line(
            "M171 83L162 106M160 90L151 114M429 263L445 242M435 278L449 259", PLUM, 4
        ),
        word("덜컹!", 454, 97, 64, 12, color=PLUM, rim="#ffedc9"),
        h=395,
        gap=17,
        cut="slash",
    ),
    panel(
        "#39475e",
        e(306, 176, 234, 139, "#5c7083"),
        e(306, 176, 218, 124, "#f4d6a6"),
        moon(267, 170, 2.23, True, -12),
        item("star", 300, 236, 0.60, 18),
        fx("spark", 350, 209, 0.44),
        fx("spark", 267, 261, 0.37, 15),
        say("잠깐, 주머니에|뭐가 들었는데?", 414, 78, None, "think", size=26),
        h=348,
        gap=32,
    ),
    panel(
        "#f6d3ab",
        box(0, 258, 600, 138, "#e3b390", 0),
        actor("rami", 165, 260, 1.04, "hmm", "pointingright", look=2),
        actor("chiro", 462, 268, 1.11, "surprised", "stand", "side", flip=True),
        countertop(),
        moon(352, 293, 0.63, False, -74),
        item("star", 288, 287, 0.65, 12),
        fx("spark", 316, 260, 0.47),
        say("별이잖아. 다음엔|주머니부터 확인해.", 177, 74, (183, 204), size=29),
        say("별도 넣었었나…?", 438, 139, (446, 208), size=28),
        h=393,
        gap=56,
    ),
    panel(
        NIGHT,
        sky(471, 29),
        e(401, 131, 104, 101, "#34324e"),
        e(401, 131, 87, 85, "#49405c"),
        moon(399, 129, 1.27, False, 9),
        colored_line("M170 341Q189 266 249 228Q293 200 326 192", "#6c6286", 3),
        g(
            "translate(278 202) rotate(-18)",
            p("M-76 14Q-50 -20 -5 -8Q-40 3 -76 14Z", "#a5888b", 0),
        ),
        actor("chiro", 267, 241, 0.72, "excited", "fly", "side", turn=-13),
        item("star", 459, 83, 0.33, 12),
        fx("spark", 337, 166, 0.42, -13),
        skyline(432, "#393958", 12),
        box(0, 430, 600, 41, "#343452", 0),
        p("M45 400H176L174 470H45Z", "#835c76", 0),
        p("M35 402L67 366H155L186 402Z", "#b28291", 0),
        actor("rami", 105, 306, 0.49, "smile", "wave", "back"),
        h=471,
        gap=38,
        cut="bleed",
    ),
    panel(
        "#f5c9a6",
        box(0, 0, 600, 186, "#bd8b8f", 0),
        box(26, 24, 548, 159, TWILIGHT, 6, 4),
        colored_line("M213 25V182M389 25V182", "#7c6e91", 4),
        e(70, 66, 2.1, 2.1, CREAM),
        e(530, 67, 2.1, 2.1, CREAM),
        actor("chiro", 164, 235, 0.88, "smug", "stand", "side", tilt=-7),
        actor("rami", 439, 249, 0.86, "hmm", "thinking", "side", flip=True),
        p("M30 278H570L600 341H0Z", "#dfa584", 0),
        box(0, 341, 600, 40, "#bd8474", 0),
        colored_line("M0 341H600", "#864f60", 4),
        e(238, 314, 22, 5, "#bb8379"),
        e(300, 323, 24, 6, "#bb8379"),
        e(360, 309, 20, 5, "#bb8379"),
        item("star", 238, 296, 0.44, -13),
        item("star", 300, 301, 0.54, 18),
        item("star", 360, 294, 0.39, -8),
        say("다음 날 밤", 300, 42, None, "caption", size=22),
        say("이번엔 별부터|빼 왔어요!", 158, 115, (159, 175), size=28),
        say("그럼 달은?", 451, 105, (432, 165), size=28),
        h=371,
        gap=30,
    ),
]

options = dict(paper="#e9d8df")
if __name__ == "__main__":
    save("scroll", TITLE, panels, **options)
