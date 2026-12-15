"""같은 연출 부품을 한 장면씩 엮는 짧은 학습 웹툰."""

from comic import save
from diagrams import MINT, CORAL
from direction import Ticket, close, lineup, drift, exchange

TITLE = "사라진 4번"
four = Ticket(4)
left = [Ticket(n, MINT) for n in (3, 1, 2)]
right = [Ticket(n, CORAL) for n in (6, 5)]
panels = [
    close(("rami", "surprised", "thinking"), "잠깐만.", effect="sweat"),
    lineup([*left, None, *right], sound="4번이 없어!"),
    drift(four, "여기."),
    exchange(
        (("rami", "curious", "thinking"), "왜 혼자|빠져 있어?"),
        (four, "난 벌써|내 자릴 알거든."),
    ),
    lineup(
        [*left, four, *right],
        focus=3,
        text="나보다 작은 수가 셋이니까…",
        sound="딱!",
        labels=("작은 수 3개", "네 번째", "큰 수 2개"),
        footer="양쪽은 아직 뒤죽박죽인데도!",
        gap=42,
    ),
    close(
        ("rami", "hmm", "thinking"),
        "4번이라서|네 번째 아냐?",
        right=True,
        bg="dots",
        gap=62,
    ),
    lineup(
        [Ticket(n, MINT) for n in (30, 2, 18)]
        + [Ticket(40), Ticket(72, CORAL), Ticket(55, CORAL)],
        focus=3,
        text="그럼 40번은 몇 번째일까?",
        sound="짠!",
        labels=("작은 수 3개", "네 번째", "큰 수 2개"),
        footer="나보다 작은 수가 셋이면 난 네 번째!",
    ),
]

if __name__ == "__main__":
    save("missing", TITLE, panels, heading=False)
