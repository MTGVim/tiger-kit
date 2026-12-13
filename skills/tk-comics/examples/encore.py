from comic import *


def shelves():
    return "".join(
        box(
            7 + 58 * j,
            97 + i * 127,
            48,
            106,
            "#d7b884" if j % 3 == 0 else "#a5bda9" if j % 3 == 1 else "#d89883",
            6,
            2,
        )
        + box(12 + 58 * j, 119 + i * 127, 38, 10, "#fff0c8", 0)
        for i in range(2)
        for j in range(11)
    ) + "".join(box(0, y, 600, 14, "#ad7854", 2, 2) for y in (201, 328))


desk = box(-1, 346, 602, 84, "#e9b681", 2, 3)
panels = [
    panel(
        "cream",
        shelves(),
        actor("jun", 91, 256, 0.8, "hmm", held="book"),
        actor("nari", 506, 258, 0.8, "curious", held="note"),
        actor("tom", 295, 250, 1.13, "excited", "wave", tilt=-8),
        desk,
        item("phone", 300, 362, 0.95, 75),
        say("오후 세 시, 도서관", 300, 53, kind="caption"),
        word("둠칫", 138, 158, 38, -11),
        fx("music", 442, 148, 1.24, 12),
    ),
    panel(
        "quiet",
        actor("jun", 135, 255, 1, "worried", "pointingright", "side"),
        actor("tom", 441, 255, 1, "curious", "stand", "side", flip=True),
        say("저기…", 139, 62, (160, 142), "whisper"),
        say("응?", 458, 89, (453, 147)),
        desk,
        item("phone", 318, 356, 1.07, 74),
    ),
    panel(
        "burst",
        actor("tom", 312, 331, 1.55, "surprised", "shrug"),
        say("헤드셋 연결이|끊겼는데?", 300, 81, (265, 148), "talk", size=34),
        fx("shock", 503, 179, 1.28, -4),
        fx("sweat", 147, 262, 1.24),
        cut="slash",
    ),
    panel(
        "blush",
        actor("bomi", 111, 253, 0.8, "excited", "yuhoo"),
        actor("jun", 485, 240, 0.84, "wink", "wave"),
        actor("nari", 300, 242, 1.05, "smile", "hug"),
        desk,
        item("book", 171, 374, 0.93, -5),
        item("note", 441, 366, 0.96, 9),
        say("한 곡만 더요.", 299, 68, (305, 131), "whisper"),
        fx("heart", 411, 134, 0.9, 10),
        word("짝짝", 111, 155, 34, -10),
        word("짝짝", 516, 130, 34, 10),
    ),
]
options = dict(cols=2)
if __name__ == "__main__":
    save("encore", "도서관 앙코르", panels, **options)
    save("encore-mobile", "도서관 앙코르", panels)
