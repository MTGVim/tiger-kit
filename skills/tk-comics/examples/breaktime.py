from comic import *

desk = box(-1, 333, 602, 105, "#e4a570", 0, 4) + box(-1, 334, 602, 11, "#ffda9d", 0)


def scene(mood, pose, bear, propname="mug"):
    return [
        actor(
            "bomi",
            144,
            219,
            1.08,
            mood,
            pose,
            "side",
            tilt=11 if mood == "dozing" else 0,
        ),
        actor("monggu", 444, 272, 1.14, bear, "sit", tilt=7),
        desk,
        item("laptop", 201, 338, 1.48),
        item(propname, 440, 356, 1.04),
        item("plant", 54, 340, 0.86),
    ]


panels = [
    panel(
        "studio",
        *scene("curious", "pointingright", "dozing"),
        say("일하다 잠들면|바로 깨워 줄래?", 177, 64, (147, 126)),
        say("응…", 458, 64, (461, 167), "whisper"),
    ),
    panel(
        "night",
        *scene("dozing", "hug", "surprised", "clock"),
        fx("shock", 547, 172, 0.88),
        word("꾸벅", 262, 224, 40, 13),
        say("어? 진짜 잔다.", 404, 67, (423, 162), "think"),
    ),
    panel(
        "quiet",
        actor("monggu", 315, 288, 1.99, "hmm", "thinking", tilt=6, look=-3),
        fx("idea", 107, 153, 1.37, -18),
        say("일하다 잠들면…", 296, 66, (305, 118), "think"),
        cut="slash",
    ),
    panel(
        "night",
        actor("bomi", 161, 209, 1.17, "dozing", "hug", "side"),
        actor("monggu", 461, 246, 1.08, "smug", "run", held="laptop", turn=8),
        box(0, 363, 268, 76, "#e4a570", 0, 4),
        item("pillow", 178, 327, 1.7, -6),
        fx("spark", 78, 115, 0.7),
        fx("music", 540, 165).replace(INK, "#fff6c7"),
        fx("rush", 326, 345, 0.62),
        say("일을 치우면|그냥 자는 거지.", 411, 72, (431, 147), "whisper"),
    ),
]
options = dict(cols=2)
if __name__ == "__main__":
    save("breaktime", "깨워 달랬더니", panels, **options)
    save("breaktime-mobile", "깨워 달랬더니", panels)
