"""설명 컷용 그림. 좌표는 컷 안에서 지정하며 모든 부품은 한 레이어로 쓴다."""

from collections import Counter
from dataclasses import dataclass
from math import atan2, sin, cos
import re

from comic import INK, box, e, length, p, word, pr
from comic_layout import marked, Region

PAPER = "#fff9ee"
MINT = "#c1efda"
GOLD = "#ffcf60"
CORAL = "#ffc2b7"
TEAL = "#26766b"


def group(*layers):
    def draw(i):
        return "".join(
            layer(f"{i}-{j}") if callable(layer) else layer
            for j, layer in enumerate(layers)
        )

    draw.regions = tuple(r for layer in layers for r in getattr(layer, "regions", ()))
    draw.windows = tuple(w for layer in layers for w in getattr(layer, "windows", ()))
    return draw


def arrow(x1, y1, x2, y2, color=TEAL, stroke=4):
    angle = atan2(y2 - y1, x2 - x1)
    left, right = [
        (x2 - 14 * cos(a), y2 - 14 * sin(a)) for a in (angle - 0.48, angle + 0.48)
    ]
    path = f"M{x1} {y1}L{x2} {y2} M{left[0]} {left[1]}L{x2} {y2}L{right[0]} {right[1]}"
    return p(path, "none", stroke).replace(INK, color)


@dataclass(frozen=True)
class Cards:
    """(고유 키, 표시 값, 색)으로 외형을 고정하고 키의 위치로 이동을 추적한다."""

    items: tuple

    @classmethod
    def numbered(cls, values, *, pivot=None):
        """서로 다른 숫자를 키로 쓰고 기준값 양쪽에 색을 배정한다."""

        def color(n):
            if pivot is None:
                return PAPER
            if n == pivot:
                return GOLD
            return MINT if n < pivot else CORAL

        return cls(tuple((n, n, color(n)) for n in values))

    def __post_init__(self):
        object.__setattr__(self, "items", tuple(tuple(item) for item in self.items))
        if len({key for key, _, _ in self.items}) != len(self.items):
            raise ValueError("카드의 키는 서로 달라야 합니다.")

    @property
    def keys(self):
        return tuple(item[0] for item in self.items)

    def reorder(self, keys):
        keys = tuple(keys)
        if Counter(keys) != Counter(self.keys):
            raise ValueError("이동 전후의 카드가 다릅니다.")
        index = {item[0]: item for item in self.items}
        return Cards(tuple(index[k] for k in keys))

    def moved(self, previous):
        if previous.reorder(self.keys) != self:
            raise ValueError("카드 값이나 색이 바뀌었습니다.")
        return tuple(k for old, k in zip(previous.keys, self.keys) if old != k)

    def split(self, *groups):
        """누락과 중복을 확인하고 각 줄의 카드와 표시 순서를 보존한다."""
        groups = [tuple(g) for g in groups]
        keys = [key for group in groups for key in group]
        ordered = self.reorder(keys)
        offset = 0
        rows = []
        for group in groups:
            rows.append(Cards(ordered.items[offset : offset + len(group)]))
            offset += len(group)
        return tuple(rows)

    def queue(self, x, y, *, size=61):
        """왼쪽에서 꺼내고 오른쪽으로 넣는 줄."""
        return group(
            self.row(x, y, size=size), arrow(x + size, y + size, x - size, y + size)
        )

    def stack(self, x, y, *, size=61):
        """마지막에 넣은 맨 위 카드를 강조한다."""
        return self.row(x, y, size=size, vertical=True, focus=self.keys[-1:])

    def row(self, x, y, *, focus=(), vertical=False, size=61, gap=12):
        """첫 카드를 왼쪽 또는 아래쪽에 놓는다. 스택은 마지막 카드가 맨 위다."""
        focus = set(focus)
        if focus.difference(self.keys):
            raise ValueError("강조할 카드를 확인하세요.")
        layers = []
        for i, (key, value, color) in enumerate(self.items):
            d = (i - (len(self.items) - 1) / 2) * (size + gap)
            cx, cy = (x, y - d) if vertical else (x + d, y)
            left, top = cx - size / 2, cy - size / 2
            if key in focus:
                layers.append(box(left - 5, top - 5, size + 10, size + 10, GOLD, 14, 2))
            layers.append(box(left, top, size, size, color, 9, 2.5))
            label = word(
                str(value), cx, cy + size * 0.21, size * 0.6, rim=color, width=size - 8
            )
            span = size + 10 if key in focus else size
            label.regions = (
                Region("card", str(value), cx, cy, span, span, label.regions[0].size),
            )
            layers.append(label)
        return group(*layers)


def compare(before, after, x=300, y=180, *, size=55):
    moved = after.moved(before)
    return group(
        before.row(x, y - size, size=size),
        arrow(x, y - 17, x, y + 17),
        after.row(x, y + size, size=size, focus=moved),
    )


def orders(first, second, labels, y, *, focus=()):
    """같은 카드의 두 순서를 왼쪽부터 읽고 같은 키를 양쪽에서 짚는다."""
    n = len(first.items)
    if not 2 <= n <= 4:
        raise ValueError("순서를 비교할 카드 2~4장을 넣으세요.")
    second.moved(first)
    if not isinstance(labels, (list, tuple)) or len(labels) != 2 or not all(
        isinstance(label, str) and label.strip() for label in labels
    ):
        raise ValueError("각 줄에 붙일 이름을 두 개 넣으세요.")
    focus = tuple(focus)
    gap = 44
    size = min(80, (360 - gap * (n - 1)) / n)
    pitch = size + gap
    layers = []
    for i, cards in enumerate((first, second)):
        cy = y + (i - 0.5) * (size + 26)
        layers.append(word(labels[i], 112, cy + 10, 29, width=174))
        layers.append(cards.row(395, cy, size=size, gap=gap, focus=focus))
        for j in range(n - 1):
            mid = 395 + (j + 1 - n / 2) * pitch
            layers.append(arrow(mid - 13, cy, mid + 13, cy))
    return group(*layers)


def graph(nodes, edges, *, radius=29, size=27):
    """노드 중심과 표시 값을 지정하면 화살표가 원 가장자리까지 이어진다."""
    layers = []
    for start, end in edges:
        x, y, _ = nodes[start]
        u, v, _ = nodes[end]
        angle = atan2(v - y, u - x)
        dx, dy = (radius + 3) * cos(angle), (radius + 3) * sin(angle)
        layers.append(arrow(x + dx, y + dy, u - dx, v - dy))
    for x, y, label in nodes.values():
        layers.extend(
            [
                e(x, y, radius, radius, MINT, 2.5),
                word(str(label), x, y + size * 0.3, size, width=radius * 1.7, rim=MINT),
            ]
        )
    return group(*layers)


def tree(levels, *, top=65, step=100, **kw):
    """각 층의 (부모 인덱스, 표시 값). 빈 가지는 생략한다."""
    nodes = {}
    edges = []
    for depth, level in enumerate(levels):
        if not level or (depth == 0 and len(level) != 1):
            raise ValueError("뿌리는 하나이며 각 층에는 노드가 필요합니다.")
        for i, (parent, label) in enumerate(level):
            key = (depth, i)
            nodes[key] = ((i + 0.5) * 600 / len(level), top + depth * step, label)
            if depth:
                if (depth - 1, parent) not in nodes:
                    raise ValueError("바로 앞 층의 부모 번호를 확인하세요.")
                edges.append(((depth - 1, parent), key))
    return graph(nodes, edges, **kw)


def bars(data, x, y, width, *, step=55, fill=MINT):
    """(이름, 0 이상인 값)을 같은 눈금으로 그린다. x는 막대 시작점이다."""
    data = tuple(data)
    peak = max(v for _, v in data)
    layers = []
    for i, (name, value) in enumerate(data):
        if value < 0:
            raise ValueError("막대 값은 0 이상이어야 합니다.")
        cy = y + i * step
        span = width * value / peak if peak else 0
        layers.append(word(str(name), x - 66, cy + 9, 28, width=116))
        if span:
            layers.append(box(x, cy - 17, span, 34, fill, min(8, span / 2), 2))
        layers.append(word(str(value), x + span + 32, cy + 9, 27, width=54))
    return group(*layers)


def number_line(values, x, y, width, *, focus=()):
    values = tuple(values)
    if len(values) < 2 or any(a >= b for a, b in zip(values, values[1:])):
        raise ValueError("서로 다른 수를 작은 순서로 두 개 이상 넣으세요.")
    layers = [p(f"M{x} {y}h{width}", "none", 4)]
    for value in values:
        cx = x + width * (value - values[0]) / (values[-1] - values[0])
        layers.extend(
            [
                e(cx, y, 10, 10, GOLD if value in focus else PAPER, 3),
                word(str(value), cx, y + 43, 28),
            ]
        )
    return group(*layers)


def formula(value, x, y, size=36, color=INK):
    """log_{2} n, n^{2}처럼 밑과 지수를 중괄호로 표시한다."""
    if size < 28 or not value.strip():
        raise ValueError("빈 수식 또는 28 미만의 글자 크기를 확인하세요.")
    pieces = re.split(r"([_^]\{[^{}]+\})", value)
    runs = []
    for piece in filter(None, pieces):
        script = piece.startswith(("_{", "^{"))
        text = piece[2:-1] if script else piece
        if any(c in text for c in "{}_^"):
            raise ValueError("밑이나 지수는 _{2}, ^{2}처럼 쓰세요.")
        font_size = round(size * 0.72) if script else size
        offset = (0.26 if piece[0] == "_" else -0.5) * size if script else 0
        runs.append((text, font_size, offset, length(text, font_size)))
    w = sum(run[3] for run in runs)

    def draw(i):
        left = x - w / 2
        out = []
        for text, fs, offset, span in runs:
            out.append(
                pr.text(
                    left, y + offset, text, fs - 1, max(fs, span + 1), pr.INK
                ).replace(pr.INK, color)
            )
            left += span
        return "".join(out)

    # 밑과 지수를 포함한 전체 높이로 충돌을 검사한다.
    upper = min(offset - fs * 0.85 for _, fs, offset, _ in runs)
    lower = max(offset + fs * 0.15 for _, fs, offset, _ in runs)
    smallest = min(pr.measure(text, fs - 1, max(fs, span + 1))[0]
                   for text, fs, _, span in runs)
    return marked(
        draw,
        Region("text", value, x, y + (upper + lower) / 2, w, lower - upper, smallest),
    )
