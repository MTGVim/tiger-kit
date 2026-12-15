"""퀵정렬 원리 네 컷. 연출 부품으로 장면을 구성한다."""

from comic import save
from diagrams import Cards
from direction import counter, branch, changes

TITLE = "퀵정렬과 사라진 4번"
cards = Cards.numbered([6, 3, 4, 1, 5, 2], pivot=4)
groups = [("작은 수", [3, 1, 2]), ("피벗", [4]), ("큰 수", [6, 5])]
left, _, right = cards.split(*[keys for _, keys in groups])
panels = [
    counter(
        (("rami", "worried", "shrug"), "입장 순서가|뒤죽박죽이야!"),
        (("tobi", "smile", "pointingright"), "4번! 잠깐|앞에 나와 봐."),
        cards,
        "번호가 작은 순서대로 입장하세요!",
        focus=[4],
    ),
    branch(
        "4번을 기준으로 두 줄로!",
        cards,
        groups,
        "기준으로 고른 4번을 피벗이라고 해.",
        focus=[4],
    ),
    changes(
        "양쪽에서도 피벗을 골라 보자.",
        [("이번엔 2번", left, [1, 2, 3], [2]), ("난 5번!", right, [5, 6], [5])],
        "빈 줄이나 한 장만 남은 줄은 끝!",
    ),
    counter(
        (("rami", "surprised", "thinking"), "어? 4번이|사라졌어!"),
        (("tobi", "laugh", "yuhoo"), "여기 있지!|딱 제자리에."),
        cards.reorder(range(1, 7)),
        "왼쪽 세 장, 4번, 오른쪽 두 장!",
        focus=[4],
        bg="blush",
    ),
]
if __name__ == "__main__":
    save("compact", TITLE, panels)
