# 캐릭터 사전

`$OUT`에 `cast_sheet.py`를 만들고 그 폴더에서 `PYTHONPATH="$SKILL/scripts" python3 -B cast_sheet.py`로 실행합니다. 작업실에서 복사한 `actor`의 좌표는 만화용입니다. 시트에서는 360×360 칸의 얼굴 중심을 (180,180)으로 맞춥니다.

```python
from pathlib import Path
from tigerchar import actor, person, sheet
a = person("나루", species="wolf", gender="male", style="jun", glasses="none")
b = person("여울", species="fox", gender="female", style="seol", hair="#c96037")
svg = sheet(actor(a,180,180,pose="wave",wear="field"),
            actor(b,180,180,wear="trail",held="book"), cols=2)
with Path("pair.svg").open("x", encoding="utf-8") as out:
    out.write(svg)
```

<a id="actor"></a>
## 배역과 자세

- `actor(이름,x,y,배율,emotion,pose,angle,flip=False,tilt=0,look=0,held="",turn=0,shadow=False,reach=None,wear="")`에서 (x,y)는 얼굴 중심입니다. 기본값은 1, smile, stand, straight입니다. 반폭은 약 100, 발은 y+140, 머리 끝은 y-80입니다. 라미 귀는 y-138, 비트 안테나는 y-102, 치로 발은 y+75입니다. 배율만큼 거리를 곱하세요. flip은 좌우 반전, tilt는 고개 각도, turn은 전신 회전, look은 눈동자 이동(-3~3)입니다. held에 소품을 넣으면 손을 모아 들며 팔 자세를 대신합니다. 뒷모습에서는 소품을 따로 놓으세요.
- 이름은 tobi 토비, rami 라미, monggu 몽구, chiro 치로, bit 비트입니다. angle은 straight side(오른쪽 사선) back입니다. 표정은 smile excited curious wink dozing sad cry angry surprised hmm laugh worried neutral love smug dizzy, 자세는 stand wave yuhoo pointingright thinking shrug run sit hug fly sneak bow입니다. 날개 동작은 치로에 맞춰 단순화했습니다.
- 톰(tom), 보미(bomi), 준(jun), 나리(nari)도 같은 표정과 자세를 씁니다. 사람의 소매와 옷 무늬, 머리 모양은 캐릭터별로 달라집니다. 양손 위치를 직접 지정하면 손끝은 피부색으로, 소매는 옷에 맞춰 그립니다.
- `item(소품,x,y,배율=1,회전=0)`의 원본 폭은 대략 80입니다. mug laptop note book cake cookie clock phone letter plant umbrella bulb pencil gift pillow chart star camera를 씁니다.

## 손끝 지정하기

`reach`는 반전 전 그림의 왼손과 오른손 순서입니다. 얼굴 중심에서 바깥쪽 거리 62~132, 아래쪽 거리 -150~116, 굽힘 -24~24를 씁니다. 음수 높이는 머리 쪽입니다. 기본 자세를 유지할 손은 `None`으로 둡니다. `actor("bomi", 300, 220, held=("left", "note"), reach=(None, (113, -119, 12, "point")))`는 왼손에 쪽지를 들고 오른손 검지로 머리 위를 짚습니다. 소품 쪽은 `"right"`로 바꿀 수 있습니다. `held="note"`는 양손으로 듭니다. 양손 소품과 등진 자세에는 `reach=None`을 씁니다. 치로는 검지 대신 길이와 각도가 제한된 날개로 가리킵니다. 팔이 머리에 가리면 바깥쪽 거리를 늘립니다.

## 옷과 소품 바꾸기

톰은 짙은 곱슬머리에 헤드셋과 집업을, 보미는 단발에 카디건을, 준은 가르마 머리에 데님 셔츠를, 나리는 묶은 머리에 줄무늬 티와 가방을 착용합니다. 설이(seol)는 구리색 여우 수인, 소라(sora)는 긴 금발에 웨이브가 있는 엘프, 루아(lua)는 뿔족입니다. 12명 모두 같은 목록을 씁니다. 예를 들어 `actor("sora",300,235,emotion="wink",wear="cape",held="book")`에서 옷과 소품만 바꿀 수 있습니다.

| 인수 | 선택 |
|---|---|
| wear | royal 예복, hood 후드, denim 멜빵바지, cape 망토, sailor 세일러복, field 탐험복, knit 니트, rain 우비, scarf 목도리, zipup 집업, cardigan 카디건, overshirt 데님 셔츠, stripe 줄무늬 티와 가방, trail 여행 망토, leaf 잎사귀 조끼, mantle 별 망토 |
| held | item과 같은 소품 18종 |

두 인수의 기본값은 빈 문자열입니다. 양손에 소품을 들면 기본 팔 모양을 대신하고, 몸과 다리는 선택한 자세를 유지합니다. 등을 보이면 손에 든 소품을 생략합니다. 치로는 짧은 옷과 날개를 씁니다. 인물의 소매 색은 겉옷에 맞춰 바뀝니다. 동물과 로봇은 몸통 위에 옷을 입습니다. 목도리나 큰 물건이 옷 무늬를 일부 가릴 수 있습니다.

## 이름으로 인물 만들기

`person("별빛")`은 같은 버전에서 같은 이름을 같은 모습으로 그립니다. 지정한 속성만 바뀝니다. 저장한 인물에 같은 이름을 쓰면 옷이나 소품만 바꿔 다른 컷에 다시 등장시킬 수 있습니다. 성격과 역할은 대본에서 정합니다.

| 속성 | 값 |
|---|---|
| species | human 인간, elf 엘프, horn 뿔족, fox 여우, wolf 늑대, cat 고양이 |
| gender | female, male |
| style | seol 짧은 층머리, bomi 단발, jun 가르마, nari 올림머리, sora 긴 웨이브, lua 둥근 단발, tom 곱슬머리 |
| shape | soft, long, wide |
| hair, iris, skin | 머리, 눈동자, 피부에 각각 #rrggbb 색 지정 |
| glasses | none, round, square, gold |
| detail | none, freckles, beauty, heart, beard, bandage |
| ornament | none, moon, flower, crown, ribbon, leaf |

`style`은 머리와 기본 의상, 신발을 함께 정합니다. 옷과 소품은 `actor`에서 바꿉니다. 기본 톰은 `actor("tom",300,245)`로 호출합니다. 새 인물의 `style="tom"`은 곱슬머리만 사용하며 안경과 장식은 별도로 고릅니다. 인물의 귀가 위로 길면 얼굴 중심 위로 165 정도의 공간을 두세요. 큰 소품은 손과 옷의 일부를 가립니다. 고개를 돌리거나 기울일 때는 장식과 눈이 겹치는지 렌더한 그림으로 확인하세요. 직접 그린 SVG는 `actor` 앞에 놓으면 뒤로, 다음에 놓으면 앞으로 갑니다.
