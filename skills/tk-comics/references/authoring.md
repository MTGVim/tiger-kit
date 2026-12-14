# 만화 대본 작성

`$OUT`에서 실행하면 아래 대본은 무손실 `page.webp`, 호환용 `page.png`, 편집용 `page.svg`를 만듭니다. `save`는 전달할 이미지의 경로를 반환합니다. cwebp가 없거나 변환에 실패하면 PNG를 반환합니다. 높이가 16,383px를 넘는 웹툰도 PNG로 저장합니다. 새 경로를 사용합니다. 같은 이름으로 다시 그리면 기존 출력 묶음을 교체하고 PNG로만 저장할 때 이전 WebP를 지웁니다.

```python
from comic import *
save("page", "제목", [
    panel("cream", actor("tobi",300,260,1, "smile","wave"),
          say("안녕!",300,64,(305,166)))
])
```

- `panel(배경, *그릴_것, h=420, gap=22, cut="round")`의 폭은 600입니다. 왼쪽 위가 (0,0)이며 뒤에 쓴 요소가 앞에 보입니다. 컷 밖은 잘립니다. 높이와 다음 여백을 자유롭게 바꾸세요. cut은 round slash bleed oval 중에 고릅니다. save의 마지막 인수로 cols=2를 주면 두 열입니다. 모바일 기본은 한 열입니다. paper="#fffaf1", rough=False, heading=False도 쓸 수 있습니다.
- `actor(이름,x,y,배율,emotion,pose,angle,flip=False,tilt=0,look=0,held="",turn=0,shadow=False,reach=None,wear="")`에서 (x,y)는 얼굴 중심입니다. 기본값은 1, smile, stand, straight입니다. 반폭은 약 100, 발은 y+140, 머리 끝은 y-80입니다. 라미 귀는 y-138, 비트 안테나는 y-102, 치로 발은 y+75입니다. 배율만큼 거리를 곱하세요. flip은 좌우 반전, tilt는 고개 각도, turn은 전신 회전, look은 눈동자 이동(-3~3)입니다. held에 소품을 넣으면 손을 모아 들며 팔 자세를 대신합니다. 뒷모습에서는 소품을 따로 놓으세요.
- 이름은 tobi 토비, rami 라미, monggu 몽구, chiro 치로, bit 비트입니다. angle은 straight side(오른쪽 사선) back입니다. 표정은 smile excited curious wink dozing sad cry angry surprised hmm laugh worried neutral love smug dizzy, 자세는 stand wave yuhoo pointingright thinking shrug run sit hug fly sneak bow입니다. 날개 동작은 치로에 맞춰 단순화했습니다.
- 톰(tom), 보미(bomi), 준(jun), 나리(nari)도 같은 표정과 자세를 씁니다. 사람의 소매와 옷 무늬, 머리 모양은 캐릭터별로 달라집니다. 양손 위치를 직접 지정하면 손끝은 피부색으로, 소매는 옷에 맞춰 그립니다.
- `say("첫 줄|둘째 줄",x,y,(꼬리x,꼬리y),"talk",size=30,width=None)`은 중심과 아래쪽 꼬리 끝을 정합니다. 꼬리를 빼면 None입니다. think whisper도 꼬리를 쓰며 shout caption screen은 꼬리가 없습니다. |로 최대 네 줄까지 나누고 **강조**할 부분을 감쌀 수 있습니다. 좌우와 위쪽에 여백을 두세요. 긴 대사는 직접 줄을 나눕니다. `word("쿵",x,y,42,-12,color="#b34246")`는 효과음의 글자 크기와 회전 각도를 받습니다. y는 글자 밑선입니다.
- 사람과 판타지 배역은 tom 톰, bomi 보미, jun 준, nari 나리, seol 설이, sora 소라, lua 루아입니다. [캐릭터 사전](../../tk-char/references/characters.md)에서 복장과 소품을 찾을 수 있습니다. `fx`에는 spark heart anger sweat idea zz shock rush music drop이 있습니다.
- 배경은 cream studio cafe park night rain sunset burst speed blush dots quiet 또는 색상 코드입니다. 자유 작화는 panel 안에 SVG 문자열이나 `p("M10 20L50 40","#fff",3)`, `e(x,y,rx,ry,색,선굵기)`, `box(x,y,w,h,색,모서리,선굵기)`를 섞으세요. 끼워 넣는 코드와 SVG는 직접 작성한 신뢰할 수 있는 입력만 사용하세요.

전달할 WebP나 PNG를 열어 시선, 글자, 손과 물건, 꼬리와 귀가 겹치는 곳을 확인하세요. 두 열 작품은 같은 패널 목록을 한 열로도 저장할 수 있습니다.

## 작품별 예시

[도서관 앙코르](../examples/encore.py)는 컷 배치와 소품을, [새가 나옵니다](../examples/portrait.py)는 여러 캐릭터와 시점을, [깨워 달랬더니](../examples/breaktime.py)는 표정과 자세를 보여 줍니다. [달 두 개](../examples/four.py)는 네 컷의 반전, [달 세탁소](../examples/scroll.py)는 세로 연출, [등대에 두 번 온 신호](../examples/explain.py)는 개념 설명, [달 앞으로 온 택배](../examples/newcast.py)는 인물 조합 예시입니다.

```sh
cd "$OUT"
PYTHONPATH="$SKILL/scripts" python3 -B "$SKILL/examples/encore.py"
```
