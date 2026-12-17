"""컷 좌표로 읽기 순서와 배치를 검사한다. 자유 작화는 중요 영역만 등록한다."""

from dataclasses import dataclass
from itertools import combinations
from math import cos, radians, sin


@dataclass(frozen=True)
class Region:
    kind: str
    label: str
    x: float
    y: float
    w: float
    h: float
    size: float = 0
    tip: tuple | None = None
    speaker: str | None = None
    dotted: bool = False
    cell: int | None = None

    def tail_x(self):
        offset = (self.tip[0] - self.x) * 0.68
        return self.x + max(-self.w / 4, min(self.w / 4, offset))

    def dots(self):
        sx, sy = self.tail_x(), (self.y - self.h / 2) + self.h - 3
        tx, ty = self.tip
        for t, radius in ((0.32, 8), (0.72, 5), (1, 2)):
            yield sx + (tx - sx) * t, sy + (ty - sy) * t, radius

    def tail_crosses(self, other):
        if self.dotted:
            for x, y, radius in self.dots():
                dx = max(0, abs(x - other.x) - other.w / 2)
                dy = max(0, abs(y - other.y) - other.h / 2)
                if dx * dx + dy * dy <= (radius + 1.2) ** 2:
                    return True
            return False
        # SVG의 두 베지어 곡선 사이를 좁은 띠로 나눠 꼬리 폭과 외곽선을 포함한다.
        sx, sy = self.tail_x(), self.y + self.h / 2 - 3
        tx, ty = self.tip
        steps = min(2048, max(1, round(max(abs(tx - sx), abs(ty - sy)))))
        for i in range(steps + 1):
            t = i / steps
            u = 1 - t
            x = sx + t * t * (tx - sx)
            y = sy + t * t * (ty - sy)
            left = x - 12 * u * u - 16 * u * t
            right = x + 12 * u * u + 20 * u * t
            if (
                left <= other.x + other.w / 2 + 1.5
                and right >= other.x - other.w / 2 - 1.5
                and y + 18 * u * t <= other.y + other.h / 2 + 1.5
                and y + 24 * u * t >= other.y - other.h / 2 - 1.5
            ):
                return True
        return False

    def overlaps(self, other):
        return (
            abs(self.x - other.x) * 2 < self.w + other.w
            and abs(self.y - other.y) * 2 < self.h + other.h
        )


def marked(layer, *regions):
    def draw(i):
        return layer(i) if callable(layer) else layer

    draw.regions = (*getattr(layer, "regions", ()), *regions)
    draw.windows = getattr(layer, "windows", ())
    return draw


def protect(layer, label, x, y, w, h):
    """소품이나 그림에서 대사와 겹치면 안 되는 영역의 중심과 크기."""
    return marked(layer, Region("prop", label, x, y, w, h))


def lettering(label, x, y, w, size, turn=0):
    a = radians(turn)
    c, s = cos(a), sin(a)
    return Region(
        "text",
        label,
        x + s * size * 0.35,
        y - c * size * 0.35,
        abs(w * c) + abs(size * s),
        abs(w * s) + abs(size * c),
        size,
    )


def outside_frame(region, points):
    """볼록 사각형의 각 변에서 가장 바깥쪽인 글자 모서리를 검사한다."""
    for i, (x, y) in enumerate(points):
        u, v = points[(i + 1) % 4]
        dx, dy = u - x, v - y
        margin = dx * (region.y - y) - dy * (region.x - x)
        if 2 * margin < abs(dx) * region.h + abs(dy) * region.w:
            return True
    return False


def inspect_panel(layers, height, scale, minimum):
    for layer in layers:
        for corners, labels in getattr(layer, "windows", ()):
            for label in labels:
                if label.size and outside_frame(label, corners):
                    yield f"안쪽 컷 경계에 글자가 걸립니다. {label.label}"
                if label.tip and outside_frame(Region("tip", "", *label.tip, 0, 0), corners):
                    yield f"안쪽 컷 경계를 꼬리가 벗어납니다. {label.label}"
    regions = [r for layer in layers for r in getattr(layer, "regions", ())]
    faces = [r for r in regions if r.kind == "face"]
    for r in regions:
        if (
            min(
                r.x - r.w / 2,
                600 - r.x - r.w / 2,
                r.y - r.h / 2,
                height - r.y - r.h / 2,
            )
            < 0
        ):
            yield f"컷 경계를 벗어납니다. {r.label}"
        if r.size and r.size * scale < minimum:
            yield f"글자가 {r.size * scale:.2f}px입니다. {r.label}"
        if r.tip is None:
            if r.speaker:
                yield f"화자를 가리키는 꼬리가 없습니다. {r.label}"
            continue
        x, y = r.tip
        if not (0 <= x <= 600 and 0 <= y <= height):
            yield f"꼬리가 컷을 벗어납니다. {r.label}"
        if y <= r.y + r.h / 2:
            yield f"꼬리 끝이 말풍선 아래로 나오지 않습니다. {r.label}"
        for other in regions:
            if other is r or other.kind == "face":
                continue
            if r.tail_crosses(other):
                yield f"꼬리가 다른 영역을 가로지릅니다. {r.label} / {other.label}"
        if r.speaker:
            nearest = min(
                (f for f in faces if f.cell == r.cell),
                key=lambda f: (x - f.x) ** 2 + (y - f.y) ** 2, default=None
            )
            if (
                nearest is None
                or nearest.label != r.speaker
                or not (
                    abs(x - nearest.x) <= nearest.w
                    and abs(y - nearest.y) <= nearest.h * 1.65
                )
            ):
                yield f"꼬리와 화자 위치를 확인하세요. {r.speaker} · {r.label}"
    for a, b in combinations(regions, 2):
        if a.overlaps(b) and (a.size or b.size or a.kind != b.kind):
            yield f"영역이 겹칩니다. {a.label} / {b.label}"
        if a.kind == b.kind == "talk" and a.cell == b.cell:
            same_row = abs(a.y - b.y) < min(a.h, b.h) / 2
            reversed_order = a.x > b.x if same_row else a.y > b.y
            if reversed_order:
                yield f"대사 순서와 읽는 순서가 다릅니다. {a.label} / {b.label}"


def review(panels, *, cols=1, viewport=343, minimum=14):
    """모바일 표시 폭에서 예상되는 문제를 컷 번호와 함께 반환한다."""
    if cols < 1 or viewport <= 0 or minimum <= 0:
        raise ValueError("열 수와 표시 폭, 최소 글자 크기는 양수여야 합니다.")
    scale = viewport / (cols * 620 + 20)
    return [
        f"{i}컷 · {issue}"
        for i, (_, layers, h, _, _) in enumerate(panels, 1)
        for issue in inspect_panel(layers, h, scale, minimum)
    ]
