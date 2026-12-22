"""Face origin (0,0), nominal floor y=141. Draw far limbs first."""

INK = "#332332"
IVORY = "#fffaf0"
ROSE = "#ffaaa7"
COATS = {
    "tobi": ("#ffe18b", "#ffb12f"),
    "rami": ("#fffefa", "#ffe6e1"),
    "monggu": ("#fac69a", "#d88d60"),
    "chiro": ("#fff399", "#ffbf36"),
    "bit": ("#ffffff", "#d8e6f7"),
    "seol": ("#86cbc5", "#236568"),
    "sora": ("#b6ebc5", "#49977c"),
    "lua": ("#96b5f6", "#53578f"),
    "bomi": ("#ffb19c", "#ea6568"),
    "jun": ("#86d8d7", "#3193a1"),
    "nari": ("#ddc7fd", "#a783de"),
    "tom": ("#ffdc73", "#f29a43"),
}
MOODS = "smile excited curious wink dozing sad cry angry surprised hmm laugh worried neutral love smug dizzy".split()
POSES = (
    "stand wave yuhoo pointingright thinking shrug run sit hug fly sneak bow".split()
)
VIEWS = "straight side back".split()


def g(t, s):
    return f'<g transform="{t}">{s}</g>'


def pen(c, w):
    return f'fill="{c}" stroke="{INK if w else "none"}" stroke-width="{w}"'


def p(d, c="none", w=4):
    return f'<path d="{d}" {pen(c, w)}/>'


def e(x, y, a, b, c, w=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" {pen(c, w)}/>'


def box(x, y, w, h, c, r=8, s=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {pen(c, s)}/>'


def duo(s):
    return s + g("scale(-1 1)", s)


def gradient(k, a, b):
    return f'<linearGradient id="{k}" x2="0.22" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'


def defs():
    return (
        "".join(gradient(k, *v) for k, v in COATS.items())
        + "".join(
            sleeve(k, kind)
            for k in PEOPLE
            for kind in ("lift", "out", "in", "down", "think")
        )
        + gradient("sky", "#c4f4ff", "#64aaf9")
        + gradient("led", "#4d415a", "#211d36")
        + gradient("pink", "#ff9a9e", "#ffcfce")
    )


def heart(c):
    return p("M0 10C-22 -3 -7 -16 0 -7C7 -16 22 -3 0 10", c, 0)


def eye(m, k, side, look):
    robot = k == "bit"
    color = "#a0ebff" if robot else INK
    if m == "laugh":
        return g(
            f"scale({side} 1)",
            f'<path d="M6 -8L-6 0L6 7" fill="none" stroke="{color}" stroke-width="4.5"/>',
        )
    if m == "surprised" and robot:
        return e(0, 0, 10, 12, color) + e(0, 0, 5, 7, "#312c45")
    if m in ["excited"] or (m == "wink" and side == 1) or (robot and m == "smile"):
        return f'<path d="M-9 3 Q0 -15 9 3" fill="none" stroke="{color}" stroke-width="5"/>'
    if m == "love":
        return heart("#ff547b" if not robot else "#ffafdc")
    if m == "dizzy":
        return (
            p("M-7 -7L7 7M7 -7L-7 7", "none", 4) if not robot else e(0, 0, 9, 9, color)
        )
    if m in ("dozing", "cry", "smug"):
        return f'<path d="M-10 0 Q-1 {7 if m != "smug" else 1} 10 -2" fill="none" stroke="{color}" stroke-width="4.8"/>'
    if m == "surprised" and not robot:
        return e(0, 0, 11, 13, "white", 3) + e(look, 1, 4, 6, INK)
    if k in PEOPLE and m not in ("hmm", "neutral"):
        iris = {
            "jun": "#488485",
            "bomi": "#a3544f",
            "nari": "#4e8761",
            "sora": "#319d85",
            "lua": "#905ca7",
            "tom": "#966347",
            "seol": "#208e8a",
        }[k]
        a = 9.9 if k not in ("jun", "tom") else 9.1
        b = 12.3 if k not in ("jun", "tom") else 10.2
        lid = (
            "M-10 -4Q-3 -14 8 -8L12 -11"
            if k not in ("jun", "tom")
            else "M-9 -7Q2 -10 10 -7"
        )
        return (
            e(look, 0, a + 2, b + 0.4, "#fffcfa")
            + e(look, 0, a, b, INK)
            + e(look, 2, a - 1.6, b - 2, iris)
            + e(look, -0.6, 4.6, 7, INK)
            + p(f"M{look - 4} 6q4 4 8 0q-4 7 -8 0", "#fff0b2", 0)
            + e(look - 2.8, -4.8, 3.5, 3.5, "white")
            + e(look + 3, 4, 1.65, 1.65, "white")
            + g(f"scale({side} 1)", p(lid, "none", 2.6))
        )
    a, b = (7.8, 11.5) if k == "tobi" else (6.6, 9)
    if m in ("neutral", "hmm"):
        b = 5
    bits = e(look, 0, a, b, color) + e(look - 2, -b * 0.42, 2.6, 2.6, "white")
    if k == "tobi":
        bits += e(look + 2, b * 0.52, 2, 1.4, "#ffce7a")
    return bits


def features(k, m, look):
    robot = k == "bit"
    bird = k == "chiro"
    x = 31 if k == "rami" else 27 if not bird else 24
    s = ""
    if robot:
        s += box(-68, -31, 136, 67, "url(#led)", 29, 3) + p(
            "M-53 -13Q-44 -25 -25 -23", "#89798b", 0
        )
    if k == "monggu":
        s += e(0, 19, 34, 23, "#ffe7cf")
    for d in [-1, 1]:
        s += e(
            d * (x + 18),
            15,
            11 if robot else 15,
            6 if robot else 8,
            "#ff9c9f" if robot else ROSE,
        )
        s += g(f"translate({d * x} 0)", eye(m, k, d, look))
        if m in ("cry", "sad"):
            s += p(f"M{d * x - 4} 8q-6 20 3 21q11 1 4 -21Z", "#90d9fa", 1.5)
        if m in ("angry", "worried", "sad", "curious", "hmm") and not robot:
            s += g(
                f"translate({d * x} -17) scale({d} 1)",
                p("M-7 3L6 -3" if m == "angry" else "M-6 -4Q1 2 6 1"),
            )
    if k == "rami":
        s += duo(
            e(31, 0, 24, 24, "none", 3.7) + p("M15 -11Q19 -17 24 -17", "#d0ecf9", 0)
        ) + p("M-7 -3Q0 -8 7 -3")
    if robot and m in ("excited", "laugh", "wink", "love", "cry", "angry"):
        s += p("M-9 15Q0 18 9 15Q7 28 0 28Q-7 28 -9 15Z", "#ffb1bf", 2.5).replace(
            INK, "#a0ebff"
        )
    elif m in ("excited", "laugh", "wink", "love", "cry", "angry"):
        s += p("M-12 15Q-1 19 12 15Q11 38 0 38Q-10 37 -12 15", "#8e3747", 3.5) + p(
            "M-7 27Q-1 22 7 27Q5 36 0 36Q-5 36 -7 27", "#ffafb1", 0
        )
    elif m in ("surprised", "curious", "dozing", "dizzy"):
        s += e(0, 20, 5, 6, "#f79491", 3)
    elif m in ("sad", "worried", "hmm", "neutral"):
        s += p("M-7 21Q0 14 7 21" if m != "neutral" else "M-5 19h10", "none", 3)
    elif robot:
        s += (
            '<path d="M-9 14q9 11 18 0" fill="none" stroke="#9feaff" stroke-width="4"/>'
        )
    if robot:
        s = s.replace(
            'stroke="#332332" stroke-width="3"', 'stroke="#a0ebff" stroke-width="3"'
        )
    if bird:
        s += p("M-10 11Q0 -1 10 11L0 17Z", "#ff954a", 3)
    elif not robot:
        s += p("M-5 8Q-4 5 5 7Q6 10 0 12Q-6 11 -5 8Z", INK, 1.5)
        if m in ("smile", "smug", "excited", "laugh", "wink", "love"):
            s += p("M-14 14Q-10 21 0 13Q10 21 14 14", "none", 3.5)
    return s


def head(k, m, angle, look):
    if k in PEOPLE:
        return portrait(k, m, angle, look)
    c = f"url(#{k})"
    back = angle == "back"
    s = ""
    if k == "rami":
        for d in [-1, 1]:
            s += g(
                f"translate({d * 39} -47) rotate({d * (32 if d < 0 else 13)})",
                e(0, -32, 23, 56, c, 5) + e(0, -39, 11, 35, "url(#pink)"),
            )
    if k in ("tobi", "monggu"):
        s += duo(
            e(54, -48, 27, 27, c, 5)
            + e(54, -47, 15, 15, "#ffdfc2" if k == "monggu" else IVORY)
        )
    if k == "bit":
        s += (
            p("M0 -50L5 -81", "none", 6)
            + e(6, -86, 13, 13, "url(#sky)", 4.5)
            + e(2, -91, 4, 3, "white")
        )
        s += box(-83, -60, 166, 122, c, 53, 5) + duo(
            e(82, 9, 13, 24, "url(#sky)", 5) + e(86, 8, 5, 15, "#5589d6")
        )
        if back:
            s += (
                box(3, 2, 54, 40, "#e5eef8", 9, 2.6)
                + box(20, 3, 20, 6, "#928da2", 2)
                + e(12, 32, 2, 2, INK)
                + e(48, 32, 2, 2, INK)
            )
            s += p("M-61 -15Q-55 -37 -32 -41", "none", 2).replace(INK, "white")
    elif k == "chiro":
        s += p(
            "M-12 -54C-23 -71 -9 -80 -2 -66C5 -82 21 -70 11 -55C60 -45 82 12 49 45C26 70 -31 69 -52 42C-80 7 -58 -46 -12 -54Z",
            c,
            5,
        )
        if not back:
            s += p(
                "M-52 36Q-49 3 -11 12Q3 13 20 10Q57 8 51 38C31 69 -29 70 -52 36",
                IVORY,
                0,
            )
    else:
        shape = "M-87 10C-87 -30 -55 -65 0 -65C57 -65 88 -28 88 10C88 48 52 64 0 64C-55 64 -87 46 -87 10Z"
        s += p(shape, c, 5)
        if k == "rami":
            s += duo(p("M18 -54Q41 -49 58 -43L48 -58L22 -65Z", "#fffbf6", 0))
        if k in ("tobi", "monggu"):
            s += duo(p("M31 -55Q51 -51 69 -34L53 -52L38 -59Z", COATS[k][0], 0))
        if k == "tobi":
            brown = "#77402c"
            s += duo(
                p(
                    "M85 -9Q60 -9 59 -2Q60 4 85 2ZM84 14Q51 6 55 16Q56 20 80 27Z",
                    brown,
                    0,
                )
            )
            if not back:
                stripe = p(
                    "M-4.6 -62Q0 -62.8 4.6 -62C4 -51 4.2 -38 2 -33"
                    "Q0 -29 -2 -33C-4.2 -38 -4 -51 -4.6 -62Z"
                    "M-17 -54Q-1 -58 17 -54Q22 -52 18 -49"
                    "Q1 -51 -18 -49Q-22 -51 -17 -54Z"
                    "M-13 -44Q0 -47 13 -44Q18 -42 14 -39"
                    "Q0 -41 -14 -39Q-18 -42 -13 -44Z",
                    brown,
                    0,
                )
                s += (
                    p(
                        "M-5 -62Q0 -63 5 -62C17 -56 23 -43 21 -32Q20 -28 17 -32C14 -44 9 -54 -5 -62Z"
                        "M-7 -54Q8 -57 23 -54Q28 -52 24 -49Q11 -51 -6 -49Q-11 -51 -7 -54Z"
                        "M3 -44Q16 -47 28 -44Q32 -41 28 -39Q16 -41 4 -39Q-1 -41 3 -44Z",
                        brown,
                        0,
                    )
                    if angle == "side"
                    else stripe
                )
                s += p(
                    "M-73 39C-23 44 -20 7 16 7C51 2 55 37 74 39Q59 61 0 61Q-55 62 -73 39Z"
                    if angle == "side"
                    else "M-73 39C-43 38 -34 6 -6 7C29 2 39 37 73 39Q59 61 0 61Q-55 62 -73 39Z",
                    IVORY,
                    0,
                )
        s += p("M-59 -33Q-52 -45 -34 -49Q-46 -47 -59 -33Z", "#ffffff", 0)
    if not back:
        t = "translate(20 3) scale(.84 1)" if angle == "side" else "translate(0 3)"
        s += g(t, features(k, m, look))
    return s


def character(
    k,
    emotion="smile",
    pose="stand",
    angle="straight",
    look=0,
    tilt=0,
    held="",
    reach=None,
    wear="",
    traits=None,
):
    for key, value, allowed in (
        ("name", k, COATS),
        ("emotion", emotion, MOODS),
        ("pose", pose, POSES),
        ("angle", angle, VIEWS),
        ("wear", wear or WEAR[0], WEAR),
    ):
        if value not in allowed:
            raise ValueError(f"{key}={value!r} 대신 {' '.join(allowed)} 중에서 고르세요.")
    c = f"url(#{k})"
    bird = k == "chiro"
    bit = k == "bit"
    rear = angle == "back"
    sitting = pose == "sit"
    running = pose in ("run", "sneak")
    h = 13 if sitting else -5 if pose == "fly" else 0
    s = ""
    if k == "tobi" and not rear:
        s += g(
            "translate(-4 0)",
            p("M-29 108Q-77 130 -85 78C-89 57 -65 54 -64 74Q-62 98 -31 86Z", c, 4.5)
            + p(
                "M-86 75Q-83 57 -70 65L-65 73ZM-80 92L-60 83L-56 90L-73 101ZM-61 110L-47 90L-39 90L-48 113Z",
                "#77402c",
                0,
            ),
        )
    if k == "rami" and not rear:
        s += e(-48, 98, 16, 16, "white", 4)
    if not bird:
        if pose == "sneak":
            body = "M-36 34Q-59 65 -55 112Q-64 140 -23 131L-15 121Q3 124 23 119Q44 136 67 125C79 115 57 102 55 99Q55 66 36 34Z"
        elif running:
            body = "M-39 38Q-48 53 -51 76C-62 79 -78 68 -84 85Q-89 108 -47 111Q-28 124 11 121C27 121 43 151 61 133Q75 113 51 101Q58 62 38 38Z"
        elif sitting:
            body = "M-40 38C-68 70 -69 124 -36 124Q0 132 36 124C69 124 68 70 40 38Z"
        else:
            body = "M-38 34C-52 59 -57 91 -54 112C-56 141 -31 145 -19 132L-14 125Q0 128 14 125C25 146 53 144 54 120Q59 76 37 34Z"
        s += p(body, c, 5)
        if k in PEOPLE:
            s += (
                outfit(k, rear, sitting, pose == "run")
                if pose != "sneak"
                else p("M-32 90Q0 97 32 90", "none", 3)
            )
        elif not rear:
            s += e(0, 89, 31, 31, IVORY if not bit else "#b7dfff")
        if bit and not rear:
            s += p("M4 73L-9 94H0L-3 108L11 86H2Z", "#578edc", 0)
        if k == "tobi":
            s += duo(p("M49 82Q21 84 51 94Z", "#79412c", 0))
        if sitting and bit:
            s += duo(e(38, 118, 22, 18, c, 4) + e(38, 119, 15, 10, "#8ecbff", 2))
        if sitting and k not in PEOPLE and not bit:
            s += duo(
                p("M18 113C22 92 41 87 54 96C72 110 63 139 41 137Q20 136 18 120", c, 4)
                + e(41, 118, 11, 8, "#f6a797")
                + e(38, 105, 3, 3, ROSE)
                + e(47, 106, 3, 3, ROSE)
            )
    else:
        s += duo(
            g(
                f"translate(14 {70 + h})",
                p("M-5 -9Q-14 13 0 7Q14 13 5 -9Z", "#f49e41", 3.5),
            )
        )
    if not bird:
        under = DEFAULTS.get(k, "") if wear in ("", "scarf") else ""
        suit = clothes(under, rear) if under else ""
        if wear:
            suit += clothes(wear, rear)
        s += '<g data-costume="body">' + suit + "</g>"
    # Open contours keep the shoulder attached to the torso.
    paths = {
        "down": "M40 46C62 55 83 94 61 100Q43 104 39 79",
        "in": "M50 60C56 89 28 102 14 85C3 66 22 56 33 64",
        "up": "M42 47Q79 36 86 7C93 -23 129 -15 124 12Q117 55 50 75",
        "out": "M43 44Q60 52 76 36C94 19 118 44 98 62Q82 77 51 77",
        "point": "M43 40Q67 43 86 34C98 27 124 29 127 38Q131 46 110 47Q110 67 91 69Q69 76 51 72",
        "think": "M52 64Q45 28 23 31C-1 33 0 57 17 69Q36 83 45 78",
        "reach": "M43 49C69 63 76 58 93 62C119 69 107 96 88 95Q65 94 49 82",
        "wing": "M47 41Q76 17 104 18C132 20 126 54 103 54Q78 55 49 72",
        "grip": "M50 58C59 71 52 104 29 98C10 93 16 66 30 67",
        "low": "M52 69Q52 108 24 104C6 101 8 79 26 78",
    }
    arms = {
        "stand": ("down", "down"),
        "wave": ("in", "up"),
        "yuhoo": ("up", "up"),
        "pointingright": ("in", "point"),
        "thinking": ("low", "think"),
        "shrug": ("out", "out"),
        "run": ("reach", "out"),
        "sit": ("in", "in"),
        "hug": ("in", "in"),
        "fly": ("wing", "wing"),
        "sneak": ("down", "reach"),
        "bow": ("low", "low"),
    }
    front = ""
    from .gesture import check_hands

    side = check_hands(held, reach, rear)
    if rear:
        held = ""
    both = held and not side
    for d, shape in zip((-1, 1), ("grip", "grip") if both else arms[pose]):
        target = reach[(d + 1) // 2] if reach else None
        if side == d:
            target = target or (94, 62, 0)
            from .props import prop

            front += g(f"translate({d * target[0]} {target[1]}) scale(.72)", prop(held[1]))
        if target:
            from .gesture import paint_arm

            skin = (traits["skin"] if traits else PEOPLE[k][0]) if k in PEOPLE else None
            fabric = SLEEVES.get(wear, COATS[k])[1] if skin else None
            s += paint_arm(k, d, target, skin, fabric)
            continue
        if bird and both:
            continue
        if bird:
            a = {
                "yuhoo": -40,
                "fly": -12,
                "run": -33 * d,
                "wave": -42 if d == 1 else 37,
                "shrug": 0,
                "pointingright": -8 if d == 1 else 40,
            }.get(pose, 43)
            s += g(
                f"scale({d} 1) translate(51 11) rotate({a})",
                p("M-7 -7Q58 -34 40 -8Q55 0 27 10Q33 21 9 16L-8 9", c, 4),
            )
            continue
        fabric = c
        if k in PEOPLE:
            kind = {
                "up": "lift",
                "down": "down",
                "think": "think",
                "in": "in",
                "grip": "in",
                "low": "in",
            }.get(shape, "out")
            fabric = f"url(#{k}-{kind})"
        limb = p(paths[shape], fabric, 4.5)
        if shape == "up" and not bit and k not in PEOPLE:
            limb += e(105, 11, 9, 7, "#ff927a") + "".join(
                e(x, y, 2.7, 3.2, "#ff927a") for x, y in [(97, 3), (106, 0), (114, 5)]
            )
        if shape in ("in", "low", "grip", "think") and not rear:
            front += g(f"scale({d} 1)", limb)
        else:
            s += g(f"scale({d} 1)", limb)
    if traits:
        from .avatar import customize

        face_layer = customize(portrait(k, emotion, angle, look, True), traits, angle)
    else:
        face_layer = head(k, emotion, angle, look)
    s += g(
        f"translate(0 {h + (13 if pose == 'bow' else 0)}) rotate({tilt})",
        face_layer,
    )
    if rear:
        if k == "tobi":
            s += p(
                "M-6 98C16 87 51 113 68 78C78 51 104 68 90 94Q71 129 0 117Q-18 114 -6 98",
                c,
                4.5,
            )
            s += p(
                "M69 80Q76 57 91 72L91 82ZM60 91L82 98L74 105L50 95ZM33 98L46 113L33 116L21 98Z",
                "#77402c",
                0,
            )
        if k == "monggu":
            s += e(0, 103, 16, 14, c, 4) + e(-4, 98, 5, 2, "#ffe4c6")
        if k == "rami":
            s += p(
                "M-17 90C-16 80 -4 77 4 81Q19 77 21 92Q31 101 20 111Q16 123 4 120Q-10 126 -17 115Q-32 110 -24 99Q-26 91 -17 90Z",
                "white",
                4,
            ) + p("M-13 111Q0 118 10 111", "#f9dfe4", 0)
    if bird:
        s += (
            '<g data-costume="bird">'
            + (clothes(wear, rear, True) if wear else "")
            + "</g>"
        )
        if rear:
            s += p("M-17 35C-35 54 -16 62 -10 55Q-1 74 9 55C22 62 27 48 15 35", c, 4)
    if both and not rear:
        from .props import prop

        s += g(
            "translate(0 86) scale(.72)"
            if bird or held in ("plant", "umbrella", "note", "chart")
            else "translate(0 80) scale(.78)",
            prop(held),
        )
        if bird:
            front = duo(p("M53 32Q60 67 33 81Q14 81 24 62Q21 53 40 47", c, 3.7))
    if traits:
        from .avatar import tail

        brush = tail(traits["species"], rear)
        if k == "seol":
            brush = brush.replace("#f29957", traits["hair"])
        s = (s + brush) if rear else (brush + s)
    if k == "sora" and not rear:
        from .hair import long_hair

        color = traits["hair"] if traits else PEOPLE[k][1]
        light = "#ffffff" if traits else PEOPLE[k][2]
        s = long_hair(color, light) + s
    return s + front


# Hair and face variants share the expression keys and the hand contours.
PEOPLE = {
    "seol": ("#fff0df", "#c96037", "#ffa771"),
    "bomi": ("#ffebdf", "#50363a", "#97605a"),
    "jun": ("#ffe0d1", "#513b33", "#956850"),
    "nari": ("#ffdfd5", "#824536", "#c58057"),
    "sora": ("#ffead5", "#ffedc2", "#fffdef"),
    "lua": ("#fff0e6", "#63557c", "#ac85bd"),
    "tom": ("#ffe5d8", "#392e37", "#765454"),
}


SLEEVES = {
    "royal": ("#fffdf5", "#dac7f3"),
    "hood": ("#94e2d5", "#46ae9f"),
    "denim": ("#fff4c7", "#f6c681"),
    "cape": ("#b07fb8", "#69437e"),
    "sailor": ("#fffdf5", "#acc6ed"),
    "field": ("#b5cc83", "#75985d"),
    "knit": ("#ffa782", "#d5665c"),
    "rain": ("#ffdf67", "#f4a62d"),
}


def sleeve(k, kind, wear=""):
    x, y, end = {
        "lift": (0.23, -1, 0.64),
        "out": (1, 0, 0.64),
        "in": (-1, 0.23, 0.65),
        "down": (0.5, 1, 0.68),
        "think": (-0.8, -0.7, 0.62),
    }[kind]
    a, b = SLEEVES.get(wear, COATS[k])
    x1, y1 = max(0, -x), max(0, -y)
    return (
        f'<linearGradient id="{k}-{kind}" x1="{x1}" y1="{y1}" x2="{x1 + x}" y2="{y1 + y}">'
        f'<stop stop-color="{a}"/><stop offset="{end - 0.05}" stop-color="{b}"/>'
        f'<stop offset="{end - 0.05}" stop-color="{IVORY}"/><stop offset="{end}" stop-color="{IVORY}"/>'
        f'<stop offset="{end}" stop-color="{PEOPLE[k][0]}"/></linearGradient>'
    )


def outfit(k, rear, sitting, running):
    s = ""
    if running:
        s += p(
            "M-47 97Q0 105 51 98Q73 113 61 133Q45 150 11 121Q-28 124 -47 111Z",
            "#535b82",
            3,
        )
        s += p("M31 132Q40 113 59 112Q72 119 62 133Q49 146 31 132Z", IVORY, 3)
    if not running and not sitting:
        s += p(
            "M-54 105Q-2 110 54 105L53 120Q52 140 37 139Q21 142 14 125Q0 128 -14 125L-19 132Q-31 145 -47 134Q-55 131 -54 105Z",
            {
                "tom": "#3a4a64",
                "jun": "#a58566",
                "bomi": "#557ba1",
                "nari": "#425970",
                "seol": "#724635",
                "sora": "#425c52",
                "lua": "#393755",
            }[k],
            4,
        )
        s += duo(p("M18 127Q41 117 53 124Q56 141 36 141Q22 142 18 127Z", IVORY, 3))
    if sitting:
        s += duo(
            p("M16 116Q20 87 49 96C70 103 66 140 39 137Q20 138 16 116Z", IVORY, 4)
            + p("M31 103L47 109M28 112L44 118", "none", 3)
        )
    if not sitting and not running and k != "seol":
        trim = {
            "sora": "#327867",
            "lua": "#613869",
            "nari": "#964561",
            "jun": "#49648c",
            "tom": "#337471",
            "bomi": "#a63e5b",
        }[k]
        if k in ("lua", "sora"):
            s += duo(
                p("M15 113L54 111Q59 135 46 139L26 139Z", trim, 3)
                + p("M20 120L51 117", "none", 3).replace(INK, "#ffd877")
                + e(34, 124, 2.8, 2.8, "#ffd877")
            )
        elif k == "bomi":
            s += duo(
                p("M18 127Q28 135 53 124Q56 141 36 141Q22 142 18 127Z", trim, 2.5)
                + e(34, 129, 3, 3, "#ffcf65", 1)
            )
        else:
            s += duo(
                p("M19 132Q35 138 53 130", "none", 3).replace(INK, trim)
                + p("M31 127l8 -3M34 130l9 -4", "none", 1.8)
            )
    if k == "seol" and not sitting and not running:
        s += duo(
            p("M14 112L54 109Q59 135 48 141L22 142Z", "#6d4332", 3)
            + p("M20 124L53 120", "none", 3).replace(INK, "#f5c472")
        )
    return s


def portrait(k, m, angle, look, plain=False):
    from .hair import bun, hair_layer, sidelocks

    skin, hair, light = PEOPLE[k]
    back = angle == "back"
    side = angle == "side"
    s = bun(k) if k == "nari" else ""
    if not back:
        if k == "sora":
            s += sidelocks(hair, light)
        if not plain and k not in ("sora", "bomi"):
            s += duo(e(68, 12, 12, 15, skin, 4) + e(71, 14, 5, 6, "#f5aa9d"))
        s += p(
            "M-69 -12Q-59 -66 0 -59Q61 -62 69 -12C78 34 43 61 0 61C-43 61 -77 34 -69 -12Z",
            skin,
            4.5,
        )
        face = ""
        if m not in (
            "angry",
            "sad",
            "curious",
            "hmm",
            "surprised",
            "worried",
            "dozing",
            "cry",
        ):
            face += duo(
                p("M19 -8Q26 -12 34 -10", "none", 2.2).replace(
                    INK, hair if k != "sora" else "#b47d4f"
                )
            )
        for d in [-1, 1]:
            face += e(d * 43, 24, 12, 6, "#ffabab")
            face += g(f"translate({d * 27} 10)", eye(m, k, d, look))
            if m in ("cry", "sad"):
                face += e(d * 29, 28, 4, 10, "#85dbfc")
            if m in ("angry", "sad", "worried", "curious", "hmm", "surprised"):
                face += g(
                    f"translate({d * 28} -8) scale({d} 1)",
                    p("M-7 3L7 -3" if m == "angry" else "M-7 -3Q1 2 7 1", "none", 3),
                )
        if m in ("wink", "excited", "laugh", "love", "cry", "angry"):
            face += p("M-12 25Q0 28 12 25Q11 44 0 44Q-10 44 -12 25Z", "#943947", 3) + p(
                "M-7 36Q0 31 7 36Q0 48 -7 36", "#ff9e9c", 0
            )
        elif m in ("surprised", "curious", "dozing", "dizzy"):
            face += e(0, 29, 5, 6, "#f99091", 3)
        else:
            face += p(
                "M-8 28Q0 38 8 28"
                if m in ("smile", "smug")
                else "M-7 29L7 29"
                if m == "neutral"
                else "M-7 31Q-1 25 7 31",
                "none",
                3.2,
            )
        if k == "sora" and not plain:
            face += duo(
                e(39, 21, 1.8, 1.8, "#9c5543")
                + e(46, 25, 1.8, 1.8, "#9c5543")
                + e(46, 18, 1.5, 1.5, "#9c5543")
            )
        s += g("translate(16 0) scale(.86 1)" if side else "translate(0 0)", face)
    if back and k == "sora":
        from .hair import long_hair

        s = long_hair(hair, light)
    return s + hair_layer(k, back, plain)


from .wardrobe import DEFAULTS, FABRICS

SLEEVES.update(FABRICS)
COATS.update({k: FABRICS[w] for k, w in DEFAULTS.items()})
WEAR = "royal hood denim cape sailor field knit rain scarf".split() + list(FABRICS)


def clothes(name, back=False, bird=False):
    if name in FABRICS:
        from .wardrobe import top

        part = top(name, back)
        return g("translate(0 21) scale(.8 .46)", part) if bird else part
    if name == "royal":
        from .silk import royal

        return g("translate(0 22) scale(.72 .41)", royal(back)) if bird else royal(back)
    colors = {
        "hood": "#69cbbc",
        "denim": "#5885c6",
        "cape": "#864f97",
        "sailor": "#fffcef",
        "field": "#94b068",
        "knit": "#ee8770",
        "rain": "#ffca44",
        "scarf": "#d64756",
    }
    c = colors[name]
    base = "M-43 46Q-56 70 -54 104Q0 114 54 104Q56 70 43 46Z"
    s = p(base, c, 3)
    if name == "cape":
        s = p("M-37 45Q-47 86 -69 109Q-26 128 0 111Q29 126 69 109Q46 80 37 45Z", c, 3.6)
        s += p("M-51 105Q-16 118 0 103Q18 118 51 105", "none", 3).replace(
            INK, "#ffda7d"
        )
        if not back:
            s += (
                p("M0 72L-17 109H17Z", "#44325b", 2)
                + duo(p("M0 74Q31 72 44 48L33 51L0 55", "#ae7fc5", 2))
                + e(0, 74, 9, 9, "#ffd86b", 3)
                + e(0, 74, 4, 4, "#60bfac")
            )
    elif name == "scarf":
        s = (
            p("M-13 68L-49 106L-27 116L1 76Z", c, 3)
            + p("M-42 100l20 10", "none", 4).replace(INK, IVORY)
            + p("M-51 50Q0 63 51 49L48 69Q0 84 -47 68Z", c, 3)
            + p("M-30 63Q-7 69 26 65", "none", 3).replace(INK, "#ffab92")
        )
    elif name == "hood":
        s += p("M-43 49Q0 110 43 49", "#439b9c", 3) + p(
            "M-41 100Q0 110 41 100", "none", 3
        ).replace(INK, "#288683")
        if not back:
            s += duo(p("M12 64L15 85", "none", 2.5) + e(15, 85, 3, 3, IVORY, 1)) + p(
                "M-29 102L-21 91H21L29 102", "#5ab4ac", 2
            )
    elif name == "denim":
        s = (
            p(base, "#fff0c0", 3)
            + duo(p("M-38 53L-27 90H-12L-25 52Z", c, 2))
            + p("M-34 79H34L50 105Q0 114 -50 105Z", c, 2.5)
            + duo(e(23, 84, 4, 4, "#ffdc71", 2))
            + box(-12, 88, 24, 14, "#88abe1", 4, 2)
        )
    elif name == "sailor":
        s += p("M-44 48Q0 109 44 48L35 54L0 64L-33 52Z", "#394f87", 4)
        s += p("M-53 98Q0 109 53 98", "none", 4).replace(INK, "#394f87")
        if not back:
            s += g(
                "translate(0 82)",
                duo(p("M0 0L17 -9Q22 0 17 9Z", "#ee696b", 2))
                + e(0, 0, 5, 5, "#ffa784", 2),
            )
    elif name == "field":
        s += (
            p("M-36 54L33 107", "none", 9).replace(INK, "#69473b")
            + box(2, 76, 43, 30, "#cd8756", 6, 3)
            + p("M4 82Q24 96 44 82", "none", 2)
            + e(24, 90, 3, 3, "#ffda76")
        )
    elif name == "knit":
        s += p("M-48 75L-33 88L-17 75L0 88L17 75L33 88L48 75", "none", 6).replace(
            INK, IVORY
        )
        s += p("M-49 96Q0 104 49 96", "none", 3).replace(INK, IVORY) + duo(
            e(17, 86, 2.6, 2.6, "#923f56") + e(33, 77, 2.4, 2.4, "#923f56")
        )
    else:
        s += (
            p("M0 60V106M-40 84H-18M18 84H40", "none", 2.6)
            + duo(p("M19 86Q29 105 39 86", "#ffac34", 2))
            + p("M-43 100Q0 109 43 100", "none", 3).replace(INK, IVORY)
        )
        if not back:
            s += "".join(e(0, y, 3, 3, IVORY, 1.5) for y in (72, 84, 96))
        else:
            s += p("M-38 50Q0 112 38 50", "#ffb237", 3)
    return g("translate(0 21) scale(.83 .47)", s) if bird else s
