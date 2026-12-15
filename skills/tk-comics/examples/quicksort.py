"""서로 다른 번호표 여섯 장을 정렬하며 비교 횟수를 센다."""

from comic import actor, box, dialogue, fx, panel, save, say, word, scene
from diagrams import (
    Cards,
    MINT,
    CORAL,
    GOLD,
    PAPER,
    arrow,
    bars,
    formula,
    number_line,
    tree,
)
from lesson import lesson

TITLE = "퀵정렬과 사라진 4번"
LILAC = "#ebe1fa"
SKY = "#d9eff9"
PEACH = "#ffe4c8"
tickets = Cards(
    tuple(
        (n, n, MINT if n < 4 else GOLD if n == 4 else CORAL) for n in (6, 3, 4, 1, 5, 2)
    )
)
ordered = tickets.reorder(range(1, 7))


def note(text, y):
    return word(text, 300, y, 29, width=550, rim=PAPER)


def badge(text):
    return say(text, 300, 59, kind="caption", size=30)


def desk(y):
    return box(0, y, 600, 180, "#edba91", 0, 3) + box(0, y, 600, 15, "#ffdeb6", 0, 3)


left, pivot, right = tickets.split([3, 1, 2], [4], [6, 5])
gate = scene(
    PEACH, {"라미": ("rami", 144, 245, 0.77), "토비": ("tobi", 461, 222, 0.82)}, h=470
)
sorting = [
    gate(
        {
            "라미": dict(emotion="worried", pose="shrug", look=3),
            "토비": dict(pose="pointingright", flip=True),
        },
        say("입장 순서가|뒤죽박죽이야!", 147, 74, (144, 149), size=28, speaker="라미"),
        say("4번! 잠깐|앞에 나와 봐.", 452, 74, (461, 144), size=28, speaker="토비"),
        desk(292),
        tickets.row(300, 355, focus=[4]),
        note("번호가 작은 순서대로 입장하세요!", 438),
    ),
    panel(
        SKY,
        badge("4번을 기준으로 두 줄로!"),
        word("작은 수", 134, 166, 30),
        word("큰 수", 486, 166, 30),
        arrow(259, 177, 158, 215),
        arrow(341, 177, 468, 215),
        left.row(138, 263),
        pivot.row(300, 164, focus=[4]),
        right.row(480, 263),
        note("기준으로 고른 4번을 피벗이라고 해.", 358),
        h=398,
    ),
    panel(
        LILAC,
        badge("양쪽에서도 피벗을 골라 보자."),
        word("이번엔 2번", 155, 150, 28),
        word("난 5번!", 448, 150, 28),
        left.row(155, 212, focus=[2]),
        right.row(448, 212, focus=[5]),
        arrow(155, 256, 155, 299),
        arrow(448, 256, 448, 299),
        left.reorder([1, 2, 3]).row(155, 346, focus=[2]),
        right.reorder([5, 6]).row(448, 346, focus=[5]),
        note("빈 줄이나 한 장만 남은 줄은 끝!", 437),
        h=472,
    ),
    gate(
        {
            "토비": dict(emotion="laugh", pose="yuhoo"),
            "라미": dict(emotion="surprised", pose="thinking"),
        },
        say("어? 4번이|사라졌어!", 140, 69, (140, 150), size=28, speaker="라미"),
        say("여기 있지!|딱 제자리에.", 445, 69, (458, 146), size=28, speaker="토비"),
        desk(287),
        ordered.row(300, 355, focus=[4]),
        fx("spark", 76, 283, 0.65),
        note("왼쪽 세 장, 4번, 오른쪽 두 장!", 438),
    ),
]

cost = [
    dialogue(
        "cream",
        ("rami", "4번 뽑는 데|오래 걸려?", "curious", "thinking"),
        ("tobi", "뽑긴 쉬워!|비교를 세 봐.", "wink", "wave"),
    ),
    panel(
        SKY,
        badge("n은 처음 카드 수야. 여기선 6장!"),
        pivot.row(300, 159, focus=[4]),
        *[arrow(300 + (i - 2) * 13, 206, 300 + (i - 2) * 96, 258) for i in range(5)],
        Cards(tuple(t for t in tickets.items if t[0] != 4)).row(300, 310, gap=35),
        note("무작위로 한 장 고르기는 O(1).", 401),
        note("나머지 n−1장과 비교하니 분할은 O(n).", 449),
        h=482,
    ),
    panel(
        "#d5f3e6",
        badge("피벗을 뺀 뒤 줄마다 몇 장일까?"),
        tree(
            [[(None, 6)], [(0, 3), (0, 2)], [(0, 1), (0, 1), (1, 1)]],
            top=154,
            step=101,
            radius=31,
            size=32,
        ),
        note("첫 층은 5번, 다음 층은 2번과 1번.", 449),
        note("한 장씩 남으면 끝! 모두 8번이야.", 491),
        h=526,
    ),
    panel(
        PEACH,
        badge("매번 가장 작은 수를 뽑으면?"),
        bars(
            [
                ("첫 분할", 5),
                ("두 번째", 4),
                ("세 번째", 3),
                ("네 번째", 2),
                ("마지막", 1),
            ],
            159,
            144,
            324,
            step=51,
            fill=CORAL,
        ),
        note("비교가 5 + 4 + 3 + 2 + 1 = 15번!", 427),
        formula("n(n−1) / 2  →  O(n^{2})", 300, 492, 42),
        h=532,
    ),
    panel(
        "cream",
        badge("피벗을 어떻게 고를까?"),
        actor("tobi", 119, 223, 0.75, "hmm", "thinking", look=3),
        word("균형 있게 나누면", 393, 162, 29),
        word("O(n log n)", 393, 213, 36),
        word("계속 한쪽으로 몰리면", 393, 276, 28),
        formula("O(n^{2})", 393, 337, 40),
        desk(369),
        note("무작위로 뽑으면 평균 O(n log n)!", 436),
        h=482,
    ),
]

depth = [
    panel(
        LILAC,
        badge("큰 쪽을 따라가 보자."),
        note("6장에서 4번을 빼면 3장과 2장.", 149),
        note("가운데 순위를 고르면 거의 반씩 남아.", 197),
        number_line(range(1, 7), 80, 252, 440, focus=[4]),
        note("반대로 1번을 빼면 0장과 5장이야.", 366),
        h=405,
    ),
    panel(
        "cream",
        actor("rami", 145, 234, 0.7, "curious", "thinking"),
        actor("tobi", 457, 217, 0.83, "hmm", "shrug", flip=True),
        say("항상 가운데|순위를 찾을까?", 151, 75, (145, 151), size=28, speaker="rami"),
        say("찾는 데도|시간이 들어!", 449, 75, (457, 147), size=28, speaker="tobi"),
        desk(305),
        note("중앙값을 찾는 데 O(n)이 걸릴 수 있어.", 364),
        note("무작위로 한 장 뽑으면 O(1)이야.", 409),
        h=449,
    ),
    panel(
        SKY,
        badge("반씩 줄인다고 단순화해 볼게."),
        formula("16  →  8  →  4  →  2  →  1", 300, 169, 38),
        formula("2^{4} = 16     log_{2} 16 = 4", 300, 247, 40),
        note("2로 나누니 밑은 2, 네 번이라 답은 4!", 323),
        note("밑을 바꿔도 고정된 배수만 달라져.", 371),
        note("그래서 빅오에서는 밑을 생략해.", 419),
        h=459,
    ),
    panel(
        "cream",
        actor("tobi", 149, 220, 0.91, "excited", "yuhoo"),
        say(
            "층마다 모든 줄을 합쳐도|카드는 처음 n장 이하여서…",
            286,
            74,
            (154, 137),
            size=28,
            speaker="tobi",
        ),
        word("한 층에 O(n)", 412, 202, 32),
        word("균형이 맞으면", 410, 264, 29),
        word("O(log n)층", 410, 311, 34),
        desk(365),
        formula("O(n) × O(log n) = O(n log n)", 300, 432, 36),
        h=475,
    ),
]

chance = [
    panel(
        "cream",
        badge("카드 여덟 장 중 하나를 뽑자."),
        number_line(range(1, 9), 62, 166, 476, focus=[3, 4, 5, 6]),
        note("3, 4, 5, 6번이 뽑힐 확률은 절반.", 286),
        note("이때 큰 쪽도 다섯 장 이하여서", 334),
        note("중앙값을 찾는 수고를 덜 수 있어!", 382),
        h=425,
    ),
    panel(
        SKY,
        badge("카드 한 장을 따라가 보면…"),
        note("남은 카드마다 뽑힐 확률이 같으면", 152),
        note("적어도 절반의 확률로 남는 줄은", 198),
        note("원래 크기의 4분의 3 이하야.", 244),
        formula("n  →  3n/4  →  9n/16  →  …", 300, 318, 36),
        note("이만큼 줄이는 데 평균 두 번 이내야.", 404),
        h=448,
    ),
    panel(
        LILAC,
        badge("절반씩 줄어야만 로그일까?"),
        bars(
            [("처음", 64), ("한 번", 48), ("두 번", 36), ("세 번", 27)],
            159,
            146,
            312,
            step=58,
        ),
        note("4분의 3을 곱하면 4/3으로 나눈 셈!", 395),
        formula("log_{4/3} n", 300, 463, 43),
        note("나누는 수가 바뀌니 로그의 밑도 바뀌어.", 536),
        h=572,
    ),
    panel(
        "blush",
        actor("rami", 139, 247, 0.77, "excited", "yuhoo"),
        actor("tobi", 449, 235, 0.87, "wink", "wave", flip=True),
        say("계속 줄면|몇 층을 거쳐?", 149, 74, (139, 152), size=28, speaker="rami"),
        say("한 장당 평균|O(log n)층!", 454, 74, (449, 152), size=28, speaker="tobi"),
        desk(329),
        note("n장을 합하면 평균 O(n log n).", 396),
        formula("최악은 여전히 O(n^{2})", 300, 459, 40),
        h=502,
    ),
]

if __name__ == "__main__":
    save("quicksort", TITLE, sorting + cost + depth + chance, paper=PAPER)
    lesson(
        "quicksort.html",
        TITLE,
        [
            (
                "번호표 여섯 장을 순서대로",
                sorting,
                "4를 빼고 3, 1, 2와 6, 5로 나눕니다. 각 줄에서 2와 5를 기준으로 정렬하고 4를 가운데 놓습니다.",
                [],
            ),
            (
                "똑같은 여섯 장인데 8번과 15번",
                cost,
                "피벗과 비교한 횟수는 균형 있게 나누면 5+2+1번, 매번 최솟값을 고르면 5+4+3+2+1번입니다.",
                [
                    (
                        "왜 층 수에 로그가 나올까?",
                        depth,
                        "16을 2로 네 번 나누면 1입니다. 균형 분할에는 로그만큼의 층이 생기고 한 층에서 최대 n장만 처리합니다.",
                    ),
                    (
                        "무작위로 뽑아도 빠른 이유는?",
                        chance,
                        "균등하게 고르면 절반 이상의 확률로 각 줄은 4분의 3 이하로 줄어듭니다. 기대 시간은 O(n log n), 최악은 O(n²)입니다.",
                    ),
                ],
            ),
        ],
        paper=PAPER,
    )
