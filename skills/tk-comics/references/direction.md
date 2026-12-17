# 대사와 행동으로 컷 배치하기

컷마다 독자가 먼저 볼 대상을 하나 고릅니다. 첫 장면에서 장소가 중요하면 전신을, 무언가 발견했다면 눈과 표정을 크게 잡습니다. 반응을 한 박자 늦출 때는 두 컷을 엇갈리게 놓습니다. 같은 순간의 행동을 비교할 때는 높이를 맞춥니다.

```python
from comic import save
from direction import Ticket, close, lineup, drift, exchange

rami = ("rami", "surprised", "thinking")
four = Ticket(4)
panels = [
    close(rami, "어디 갔지?", effect="sweat"),
    lineup([Ticket(3), None, Ticket(5)], sound="4번이 없어!"),
    drift(four, "여기."),
    exchange((rami, "거기서 뭐 해?"), (four, "숨바꼭질!")),
]
save("hide", "숨은 번호표", panels, heading=False)
```

배역은 `(이름, 표정, 자세)`, 소품은 `"@star"`처럼 씁니다. 대사는 공백에서 자동으로 나뉩니다. 직접 줄을 나눌 때는 `|`를 씁니다. 대사가 표정이나 행동을 가리면 대사를 줄이거나 다음 컷으로 옮깁니다.

- `wide("night", [tobi, rami], text="저기 봐!", speaker=0)`에 한 명에서 세 명까지 배치합니다. 화자는 0부터 셉니다. `close(rami, "정말?", right=True)`로 얼굴을 오른쪽에 당깁니다.
- `exchange((tobi, "응!"), (rami, "어?"), stagger=False)`는 한 사선 양쪽에 두 반응을 놓습니다. 기본값은 두 번째를 아래로 늦춥니다.
- `drift("@star", "휘익", night=True, up=True, h=450)`로 여백에 소품이 움직인 길을 남깁니다. 다음 장면까지의 간격은 `gap`으로 정합니다. 긴 여백은 독자가 기다릴 이유가 있을 때만 씁니다.
- 순위를 맞히는 장면에서는 `from direction import huddle`로 불러와 `huddle(cards, focus=3, text="난 몇 번째야?")`로 번호표 2~7장을 흩어 놓습니다. 답을 보여 줄 때는 [사라진 4번](../examples/missing.py)처럼 `lineup`으로 1~7장을 한 줄에 놓습니다. 두 함수의 `focus`는 0부터 센 **위치**입니다. `lineup`의 빈자리는 `None`으로 표시합니다.
- [퀵정렬 네 컷](../examples/compact.py)의 `Cards.numbered`는 서로 다른 수를 받습니다. `counter`는 인물과 배열, `branch`는 분할, `changes`는 이동 전후를 그립니다. 여기서 `focus=[4]`는 **값**이 4인 카드를 뜻합니다. 1~3열에 담기 힘들면 컷을 나눕니다. 분할할 때 카드 보존은 자동으로 검사하고, 비교 규칙은 직접 확인합니다.
- 이진 탐색처럼 다음 컷에 남을 범위를 보여 줄 때는 `counter(..., focus=[11], keep="right")`로 11번 오른쪽을 가리킵니다. 기준 카드 왼쪽을 남기려면 `keep="left"`를 씁니다.
- 큐에서 첫 장을 꺼낼 때는 `from direction import take`로 불러와 `take(cards, tobi, "맨 앞부터!")`를 씁니다. 스택에서 맨 위의 표를 꺼낼 때는 `stack=True`를 붙입니다. `cards`에는 넣은 순서대로 2~5장을 담은 `Cards`를 쓰고, 이 컷의 대사는 세 줄까지 넣습니다.

[별똥별의 소원](../examples/wish.py)처럼 특별한 장면에만 좌표를 씁니다. `tableau(bg, *layers, shape="rise", over=[...])`는 안쪽 그림을 자르고 `over`의 효과음이나 말풍선을 경계 위에 남깁니다. 위쪽 사선은 `rise`와 `fall`, 좁은 컷은 `inset`, 전폭은 `wide`입니다. 직접 배치할 때는 `beat(frame(bg, corners, *layers), ..., h=500)`에 폭 600 기준으로 왼쪽 위부터 시계 방향의 볼록 사각형을 넣습니다. 여러 컷을 겹칠 때 가려지는 영역과 꼬리는 최종 그림에서 확인합니다.

## 폭이 다른 컷과 설명 상자

결과가 갈리는 컷을 가장 크게, 준비 컷은 작게 둡니다. 같은 크기의 컷을 표처럼 이어 붙이면 무엇이 달라졌는지 한눈에 들어오는지 확인하고, 차이가 묻히면 그 순간을 한 행 전체로 넓힙니다.

```python
from comic import panel, label
from direction import caption, row, tableau

clocks = row([
    (3, panel("dots", caption("손목시계", "top-left"), label("7:55", 170, 185, 44), h=250)),
    (2, panel("quiet", caption("정류장 시계", "bottom"), label("8:00", 115, 92, 44), h=250)),
], slant=22)
```

`row`는 폭 600에서 사이 간격(`gutter=12`)을 뺀 뒤 양수 비율에 따라 기본 `panel` 두세 개를 나눕니다. 좌표는 각 컷의 왼쪽 위부터 셉니다. 그림과 글자는 원래 크기를 유지합니다. 사선을 그릴 때는 높이를 맞추고 경계 위쪽과 아래쪽의 가로 차이를 `slant`로 줍니다. 부호를 바꾸면 방향이 바뀝니다. `caption`은 남은 폭에 맞춰 공백에서 줄을 바꿉니다. 왼쪽 위는 `top-left`, 위쪽 가운데는 `top`, 아래쪽은 `bottom`입니다. 넓은 컷에도 `tableau(..., shape="wide", caption="보미의 시계가 5분 느렸어요.", caption_position="bottom")`처럼 지정할 수 있습니다.

데스크톱에서 여러 행을 나란히 놓으려면 `save(..., cols=2, viewport=960)`처럼 열 수와 실제 이미지 폭을 줍니다. 휴대전화에서는 같은 대본을 한 열로 다시 그립니다. `review`에도 같은 `cols`와 `viewport`를 주고 사선 경계에 글자나 꼬리가 잘리는지 확인합니다. 제목과 도입은 `title`과 `intro`를 함께 넘기면 검사합니다.

여러 작품은 `from collection import collection`으로 불러와 `collection("book.html", "단편집", [(제목, panels, 그림설명), ...])`에 넣습니다. 그림 설명에는 장면의 변화와 결말을 담습니다. 좁은 화면에서 한 작품씩 끝까지 읽고 다음 작품으로 이동해 봅니다.

## 도식과 대화를 한 컷에 배치

`wide`의 `text` 말풍선은 중심 높이 83에 고정되고 `foreground` 뒤에 그려져 그림 위에 놓입니다. 대사가 장면을 여는 구도에서 사용합니다. 독자가 도식부터 읽어야 하면 도식과 말풍선 좌표를 직접 정합니다. `close`, `exchange`, `drift`에서 도식과 대화를 섞을 때도 `beat`, `frame`, `say`를 조합합니다.

```python
from comic import actor, review, say
from diagrams import number_line
from direction import beat, frame

panels = [
    beat(
        frame(
            "cream", ((4, 4), (596, 4), (596, 446), (4, 446)),
            number_line([1, 2, 3], 115, 75, 370, focus=[2]),
            actor("tobi", 425, 304, 0.75),
            say("2가 가운데네.", 215, 218, (375, 291)),
        ),
        h=450,
    ),
]
print(review(panels))
```

전후를 별도 컷으로 나누면 `comparison_badge("before")`와 `comparison_badge("after")`를 앞뒤 컷의 같은 위치에 둡니다. 사선 밖으로 내보낼 때는 `tableau(..., over=[comparison_badge("before")])`처럼 씁니다. 화면 제목과 수치는 `comic.label(..., color=...)`로 붙이면 색을 바꿔도 번들 주아체가 적용됩니다.

## 세 줄 요약 컷

`change_recap`은 비트가 변경 전과 변경 후, 독자가 확인할 결과를 한 줄씩 읽어 주는 컷입니다. 요약 화자가 지정됐으면 `speaker`에 배역을 넣습니다. PR 만화에서는 코드 소개와 리뷰 순서보다 앞에 둡니다. 문장이 길어서 글자가 작아지면 짧게 다듬고 375px 미리보기에서 확인합니다.

```python
from direction import change_recap

recap = change_recap(
    "기존에는 150% 화면에서도 기본값이 1×였습니다.",
    "이제는 전에 고른 배율이 없으면 화면 배율을 씁니다.",
    "배율을 바꾸면 PNG의 픽셀 크기가 바로 보입니다.",
)
```

## 대본에서 사용한 연출 확인

`comic.py usage page.py`는 대본을 실행하지 않고 `direction` import와 직접 호출, `panel`의 `cut`, 연출 함수의 `shape`, `lesson` 호출을 한 줄로 보여 줍니다. `row`와 `caption` 호출과 설명 위치도 집계합니다. 숫자나 튜플을 직접 쓴 글자 크기와 손 위치가 범위를 벗어나면 줄 번호와 함께 오류를 냅니다. 파일 최상위에서 import한 이름을 기준으로 소스의 호출 위치를 셉니다. 다른 값이나 매개변수에도 쓰인 이름은 직접 대조합니다. 변수나 `**kwargs`로 전달한 컷 모양은 `?`로 표시합니다. 동적 호출이나 다른 파일에 맡긴 컷은 실제 코드에서 대조합니다. `direction` 호출 경고가 나오면 컷 표의 연출이 대본에 들어갔는지 확인합니다. 직접 배치한 컷은 확인한 이유를 대본 검수에 남깁니다.
