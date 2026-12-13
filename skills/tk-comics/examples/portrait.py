from comic import *

# Lens, tripod and viewfinder are local to this episode.
tripod = p("M93 330L57 435M93 330L133 435M93 330V433", "none", 8) + item(
    "camera", 93, 307, 1.4
)


def finder():
    return "".join(
        g(
            f"translate({x} {y}) scale({a} {b})",
            p("M0 44V0H44", "none", 5).replace(INK, "white"),
        )
        for x, y, a, b in [
            (22, 21, 1, 1),
            (578, 21, -1, 1),
            (22, 399, 1, -1),
            (578, 399, -1, -1),
        ]
    )


def friends(mood):
    return [
        actor("rami", 173, 207, 0.82, mood, "wave", flip=True, tilt=-7),
        actor("bit", 420, 200, 0.88, mood, "yuhoo", tilt=7),
        actor("monggu", 460, 313, 1.07, mood, "sit", tilt=6),
        actor("tobi", 151, 312, 1.1, mood, "wave", tilt=-8),
    ]


panels = [
    panel(
        "park",
        actor("tobi", 467, 276, 0.93, "smile", "wave", "side", flip=True, shadow=True),
        actor("rami", 322, 244, 0.83, "wink", "stand", shadow=True),
        actor("chiro", 88, 207, 0.69, "curious", "stand", "side", tilt=-9),
        tripod,
        say("치로야, 너도 와!", 391, 53, (448, 157)),
        fx("music", 226, 127, 0.85),
    ),
    panel(
        "park",
        *friends("excited"),
        finder(),
        e(45, 47, 9, 9, "#ec4549"),
        say("자, **새**가 나옵니다!", 301, 48, kind="screen", size=29),
        fx("spark", 294, 240),
        fx("spark", 65, 274, 0.68),
    ),
    panel(
        "speed",
        actor("chiro", 300, 258, 1.86, "excited", "fly", tilt=-8, turn=-6),
        fx("rush", 70, 264),
        fx("rush", 475, 130),
        word("퍼덕", 119, 154, 53, -17),
        word("퍼덕", 465, 366, 53, 9),
        say("나 불렀어?", 300, 71, kind="shout", width=337, size=33),
        cut="slash",
    ),
    panel(
        "park",
        *friends("surprised"),
        actor("chiro", 309, 290, 2.78, "wink", "yuhoo", tilt=4),
        finder(),
        word("찰칵!", 505, 88, 49, 13, "#e64846"),
        fx("heart", 94, 122, 1.3, -24),
    ),
]
options = dict(cols=2)
if __name__ == "__main__":
    save("portrait", "새가 나옵니다", panels, **options)
    save("portrait-mobile", "새가 나옵니다", panels)
