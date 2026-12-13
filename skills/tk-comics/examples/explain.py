from comic import INK, actor, box, e, fx, g, p, panel, save, say, word

NAVY = "#222641"
LILAC = "#c5b7ef"
CREAM = "#ffedbc"
AMBER = "#ffd071"
ICE = "#a9eddf"
TITLE = "등대에 두 번 온 신호"


def stars():
    positions = [
        (19, 27),
        (44, 200),
        (80, 107),
        (122, 84),
        (211, 113),
        (255, 96),
        (314, 142),
        (347, 93),
        (428, 111),
        (490, 203),
        (541, 78),
        (568, 175),
        (582, 31),
    ]
    return "".join(
        e(x, y, 2 + i % 2, 2 + i % 2, LILAC) for i, (x, y) in enumerate(positions)
    )


def beacon(x, y, on, scale=1, beam=660):
    glow = ""
    if on:
        glow = (
            '<g opacity=".24">'
            + p(
                f"M0 -93L{beam} -158L{beam} -24Z M0 -93L{-beam} -158L{-beam} -24Z",
                AMBER,
                0,
            )
            + "</g>"
            + e(0, -91, 53, 42, "#ffca6d")
        )
    return g(
        f"translate({x} {y}) scale({scale})",
        glow
        + p("M-47 116L-30 -69H30L47 116Z", CREAM, 4)
        + p("M-38 24L36 2L41 42L-41 65Z", "#c76371", 0)
        + box(-39, -119, 78, 59, "#ffe994" if on else "#697292", 4, 4)
        + p("M-49 -117L0 -154L49 -117Z", "#b85e77", 4)
        + p("M0 -116V-61M-45 -61H45", "none", 4)
        + box(-13, 64, 26, 53, "#535076", 9, 3),
    )


def sea(y):
    return (
        p(f"M0 {y}Q88 {y - 26} 196 {y}T400 {y}T600 {y}V440H0Z", "#485281", 0)
        + p(
            f"M0 {y + 29}Q100 {y + 7} 200 {y + 29}T400 {y + 29}T600 {y + 29}V440H0Z",
            "#343b61",
            0,
        )
        + p(f"M18 {y + 55}h49m26 20h41m312 -14h69m-13 -28h43", "none", 3).replace(
            INK, LILAC
        )
    )


def radio(x, y):
    return g(
        f"translate({x} {y})",
        p("M-39 -21L-53 -89", "none", 6)
        + e(-53, -89, 5, 5, ICE, 2)
        + box(-58, -28, 116, 66, "#6a78b6", 11, 4)
        + box(-43, -14, 39, 28, ICE, 5, 3)
        + p("M11 -10h31m-31 12h31m-31 12h31", "none", 3)
        + e(-25, 26, 4, 4, AMBER),
    )


def bridge(x, on):
    return p(f"M{x} 163v14m-8 -8l8 8 8 -8", "none", 3).replace(
        "#282335", AMBER if on else LILAC
    )


def state_label(state, x, on):
    return word(state, x, 386, 24, color=NAVY, rim=AMBER if on else LILAC)


def signal(x, command, state, on):
    return (
        say(command, x, 135, kind="screen", size=24),
        bridge(x, on),
        beacon(x, 271, on, 0.55, beam=123),
        state_label(state, x, on),
    )


def sequence(command, second_on):
    return (
        box(39, 107, 159, 295, "#30385a", 12),
        box(221, 107, 159, 295, "#30385a", 12),
        box(403, 107, 159, 295, "#30385a", 12),
        word("처음", 118, 144, 24, color=NAVY, rim=LILAC),
        beacon(118, 271, False, 0.55),
        state_label("꺼짐", 118, False),
        *signal(300, command, "켜짐", True),
        *signal(482, command, "켜짐" if second_on else "꺼짐", second_on),
        p(
            "M189 267h39m-12 -11l12 11 -12 11 M371 267h39m-12 -11l12 11 -12 11",
            "none",
            5,
        ).replace(INK, CREAM),
    )


panels = [
    panel(
        NAVY,
        stars(),
        sea(293),
        beacon(430, 255, False, 0.86),
        actor("bit", 154, 229, 0.86, "worried", "thinking", look=3),
        radio(279, 333),
        say("배가 오는데|등대 불이 꺼져 있어!", 198, 66, (184, 205), size=30),
        h=408,
    ),
    panel(
        "#d8d1f2",
        box(0, 351, 600, 57, "#aca5cf", 0),
        actor("bit", 155, 241, 0.85, "curious", "pointingright", look=3),
        radio(369, 266),
        fx("rush", 483, 225, 0.85),
        say(
            "한 번 보냈는데 응답이 없어.|같은 신호를 한 번 더 보내야겠다.",
            300,
            72,
            (180, 207),
            size=29,
        ),
        word("삑", 305, 193, 33, -12),
        word("삑", 460, 167, 33, 8),
        h=408,
    ),
    panel(
        NAVY,
        *sequence("반전", False),
        say("“반전”이 두 번 도착하면?", 300, 53, kind="caption", size=31),
        h=421,
    ),
    panel(
        NAVY,
        *sequence("켜기", True),
        say("“켜기”가 두 번 도착하면?", 300, 53, kind="caption", size=31),
        h=421,
    ),
    panel(
        "#dfd4f6",
        box(0, 307, 600, 101, "#b9acd7", 0),
        actor("bit", 153, 207, 0.74, "excited", "yuhoo", look=3, shadow=True),
        radio(441, 279),
        fx("idea", 423, 189, 0.95),
        say(
            "켜라는 신호는 몇 번 받아도|한 번 받았을 때처럼 켜져 있네!",
            300,
            64,
            (181, 184),
            size=27,
        ),
        say(
            "같은 명령을 한 번 실행하든 여러 번 실행하든|결과가 같으면 그 명령은 멱등이에요.",
            300,
            358,
            kind="caption",
            size=24,
        ),
        h=408,
    ),
    panel(
        NAVY,
        stars(),
        sea(282),
        beacon(405, 238, True, 0.76),
        p("M83 321H255L227 351H113Z", "#bb90bd", 4),
        box(137, 288, 69, 35, "#f6c789", 6, 3),
        box(152, 295, 36, 17, "#ffeed2", 4, 2),
        p("M171 289V260l20 12h-20", "#ffc783", 3),
        p("M49 360q30 11 56 0m96 10q27 11 56 0m-28 -65q23 11 46 0", "none", 3).replace(
            INK, LILAC
        ),
        say("불빛 보인다!|등대 옆으로 들어갈게.", 152, 114, (174, 258), size=29),
        h=408,
    ),
]

options = dict(cols=2, paper="#fff5df")
if __name__ == "__main__":
    save("explain", TITLE, panels, **options)
