"""에셋을 한 번 그려 두고, 작업실과 대본에서 같은 부품을 사용한다."""

import re
import sys
import subprocess
from tempfile import TemporaryDirectory
from shutil import copyfileobj
from pathlib import Path
from .drawing import *
from .avatar import IRIS, overlay, ear_layer, tail, identity_marks

ASSETS = Path(__file__).resolve().parents[2] / "assets"

GUESTS = [
    ("로웬", "wolf", "jun", "overshirt", "#485577", "#327d92", "bandage", "none"),
    ("이안", "elf", "tom", "trail", "#885838", "#47743f", "freckles", "none"),
    ("하루", "cat", "sora", "hood", "#a3a3ba", "#9666a2", "none", "moon"),
]


def guests():
    return [
        dict(
            name=n,
            wear=w,
            traits=person(
                n,
                gender="male",
                species=r,
                style=k,
                skin="#ffe0cb",
                hair=h,
                iris=i,
                glasses="none",
                shape="soft",
                detail=d,
                ornament=o,
            ),
        )
        for n, r, k, w, h, i, d, o in GUESTS
    ]


def library():
    return dict(
        defaults=DEFAULTS,
        guests=guests(),
        coats=COATS,
        sleeves=SLEEVES,
        options=OPTIONS,
        people=PEOPLE,
        iris=IRIS,
        plain={
            k + m + v: portrait(k, m, v, 0, True)
            for k in PEOPLE
            for m in MOODS
            for v in VIEWS
        },
        ears={
            k + r + str(a): ear_layer(
                dict(style=k, species=r, skin="#fedccb", hair="#fff1cc"), a
            )
            for k in PEOPLE
            for r in OPTIONS["species"]
            for a in [0, 1]
        },
        tail={r + str(a): tail(r, a) for r in OPTIONS["species"] for a in [0, 1]},
        marks={
            sex + r: identity_marks(sex, r)
            for sex in OPTIONS["gender"]
            for r in OPTIONS["species"]
        },
        ornaments={
            t + n: overlay(t, n)
            for t in ["detail", "glasses", "ornament"]
            for n in OPTIONS[t]
        },
        preset=person(
            "설이",
            style="seol",
            gender="female",
            species="fox",
            hair="#c96037",
            skin="#fff0df",
            iris="#208e8a",
            ornament="none",
            detail="none",
            glasses="none",
            shape="soft",
        ),
    )


from .gesture import arm_parts, paint_arm
from .hair import long_hair
import json
from base64 import b64encode


def enc(data):
    return b64encode(data).decode()


def src(s):
    return "data:image/svg+xml;base64," + enc(s.encode())


def tile(content, v):
    gradients = "".join(
        x
        for x in re.findall("<linearGradient.*?</linearGradient>", defs())
        if "#" + x.split('"')[1] + ")" in content
    )
    return src(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="{v}" stroke-linecap="round" stroke-linejoin="round"><defs>{gradients}</defs>'
        + content
        + "</svg>"
    )


def parts():
    # Split at the actual head, preserving the engine's foreground and background order.
    out = {}
    for k in COATS:
        for pose in POSES + ["free"] + ["held" + q for q in POSES]:
            kw = (
                {"held": "mug"}
                if pose.startswith("held")
                else {"reach": ((100, 40, 0), (100, 40, 0))}
                if pose == "free"
                else {}
            )
            key = pose
            pose = pose.removeprefix("held")
            h = 13 if pose == "sit" else -5 if pose == "fly" else 0
            s = character(k, pose=pose if pose in POSES else "stand", **kw)
            if k in DEFAULTS:
                s = s.replace(clothes(DEFAULTS[k], False), "")
            if k == "sora":
                s = s.replace(long_hair(PEOPLE[k][1], PEOPLE[k][2]), "@lengths@")
            if pose == "free":
                for i in (-1, 1):
                    skin = PEOPLE[k][0] if k in PEOPLE else None
                    fabric = COATS[k][1] if skin else None
                    limb = paint_arm(k, i, (100, 40, 0), skin, fabric)
                    assert limb in s
                    s = s.replace(limb, f"@arm{i}@")
            if key.startswith("held"):
                s = s.replace(prop("mug"), "@prop@")
            needle = g(
                f"translate(0 {h + (13 if pose == 'bow' else 0)}) rotate(0)",
                head(k, "smile", "straight", 0),
            )
            assert needle in s
            out[k + key] = s.replace(needle, "@head@")
        for m in MOODS:
            for a in ["straight", "side"]:
                out[k + m + a] = head(k, m, a, 0)
        for pose in POSES:
            raw = character(k, pose=pose, angle="back")
            if k in DEFAULTS:
                raw = raw.replace(clothes(DEFAULTS[k], True), "")
            out[k + "back" + pose] = (
                raw.replace(head(k, "smile", "back", 0), "@back@")
                if k in PEOPLE
                else raw
            )
        if k in PEOPLE:
            out[k + "rear"] = head(k, "smile", "back", 0)
    return out


def gesture_data():
    return {
        "library": library(),
        "parts": parts(),
        "defs": defs(),
        "objects": {k: prop(k) for k in PROPS},
        "wear": {
            f"{bird}{rear}{k}": clothes(k, rear, bird)
            for k in WEAR
            for bird in (0, 1)
            for rear in (0, 1)
        },
        "lengths": long_hair("#ffedc2", "#fffdef"),
        "arms": {
            f"{bird}-{x}-{y}-{b}": arm_parts(x, y, b, bird)
            for bird in (0, 1)
            for x in range(72, 133, 10)
            for y in range(-30, 111, 10)
            for b in range(-24, 25, 8)
        },
    }


def button(label, attrs=""):
    return f'<button type="button" data-tk-ui="button" {attrs}>{label}</button>'


def opt(label, id, keys, names, default=None):
    return (
        f'<label>{label}<select id="{id}" data-tk-ui="field">'
        + "".join(
            f'<option value="{k}" {"selected" if k == default else ""}>{n}</option>'
            for k, n in zip(keys, names.split(), strict=True)
        )
        + "</select></label>"
    )


def slider(label, id, low, high, step, start):
    return f'<label>{label}<br><input id="{id}" type="range" min="{low}" max="{high}" step="{step}" value="{start}"><output>{start}</output></label>'


def sprites(keys, names, draw, view, field=None, wide=False):
    out = '<div data-ht-image-ignore class="sprites' + (" wide" if wide else "") + '">'
    for k, n in zip(keys, names.split(), strict=True):
        content = f'<img alt="{n}" src="{tile(draw(k), view)}"><span>{n}<br><code>{k}</code></span>'
        out += (
            button(content, f'data-choose="{field}/{k}"')
            if field
            else f"<figure>{content}</figure>"
        )
    return out + "</div>"


who = "토비 라미 몽구 치로 비트 설이 소라 루아 보미 준 나리 톰 새인물"
emotions = "미소 신남 궁금 윙크 졸음 슬픔 울음 화남 놀람 고민 웃음 걱정 무표정 하트 으쓱 어질어질"
poses = "서기 인사 만세 가리키기 생각하기 어깨쓱 달리기 앉기 안기 날기 살금살금 꾸벅"
objects = "머그잔 노트북 수첩 책 케이크 쿠키 시계 휴대폰 편지 화분 우산 전구 연필 선물 베개 차트 별 카메라"
faces = sprites(
    MOODS,
    emotions,
    lambda m: head("tobi", m, "straight", 0),
    "-106 -95 212 190",
    "mood",
)
bodies = sprites(
    POSES, poses, lambda q: character("rami", "smile", q), "-155 -158 310 316", "pose"
)
props = sprites(PROPS, objects, prop, "-72 -64 144 128", "object")
clothing = "예복 후드 멜빵바지 망토 세일러복 탐험복 니트 우비 목도리 집업 카디건 데님셔츠 줄무늬티 여행망토 잎조끼 별망토"


def picks(keys, names, field, draw, v):
    s = '<div data-ht-image-ignore class="swatches">'
    for k, n in zip(keys, names.split(), strict=True):
        s += button(
            f'<img alt="" src="{tile(draw(k), v)}"><small>{n}</small>',
            f'data-pick="{field}/{k}"',
        )
    return s + "</div>"


picker = picks(
    list(COATS),
    " ".join(who.split()[:-1]),
    "who",
    lambda k: actor(k, 0, 0)(0),
    "-125 -159 250 308",
)
looks = picks(WEAR, clothing, "wear", lambda w: clothes(w), "-75 33 150 100")
extras = picks(PROPS, objects, "object", prop, "-70 -68 140 136")

knobs = "".join(
    opt(label, "attr-" + k, OPTIONS[k], names)
    for label, k, names in [
        ("종족", "species", "인간 엘프 뿔족 여우수인 늑대수인 고양이수인"),
        ("성별", "gender", "여성 남성"),
        (
            "머리 모양",
            "style",
            "층머리 단발 가르마 올림머리 긴웨이브 둥근단발 곱슬머리",
        ),
        ("얼굴형", "shape", "둥근형 긴형 넓은형"),
        ("안경", "glasses", "없음 동글이 사각 금테"),
        ("얼굴 특징", "detail", "없음 주근깨 점 하트 수염 반창고"),
        ("머리 장식", "ornament", "없음 달 꽃 왕관 리본 잎사귀"),
    ]
)
knobs += "".join(
    f'<label>{n}<input type="color" id="attr-{k}" value="#ffffff"></label>'
    for k, n in [("hair", "머리색"), ("iris", "눈동자"), ("skin", "피부색")]
)
maker = f"""<fieldset id="maker" hidden><legend>새 인물 만들기</legend>
<label>인물 이름이나 별명<input id="seed" type="text" data-tk-ui="field" value="봄바람" maxlength="56"></label>
<div class="flex">{button("이름으로 만들기", 'id="make"')}{button("무작위 조합", 'id="roll"')}</div>
<p class="sub">같은 이름은 같은 모습으로 시작합니다. 바꾼 특징은 아래 코드에 함께 남습니다.</p>
<div class="fields">{knobs}</div></fieldset>"""


def sample(file, desc):
    return f'<img class="sheet" src="{src((ASSETS / (file + ".svg")).read_text())}" alt="{desc}">'


hands = ""
for a, n, x, y, b in [("left", "왼손", 92, 90, 8), ("right", "오른손", 122, -10, 24)]:
    hands += (
        "<fieldset><legend>"
        + n
        + "</legend>"
        + slider("바깥쪽 거리", a + "x", 72, 132, 10, x)
        + slider("높이 좌표", a + "y", -30, 110, 10, y)
        + slider("팔 굽힘", a + "b", -24, 24, 8, b)
        + "</fieldset>"
    )


def studio(output, *, shelf="", effects="", cover=""):
    owner = "tk-comics" if shelf else "tk-char"
    data = json.dumps(
        gesture_data(), ensure_ascii=False, separators=(",", ":")
    ).replace("<", chr(92) + "u003c")
    title = "오늘도 한 컷" if shelf else "캐릭터 작업실"
    logo = (
        cover
        or f'<img style="max-width:92px" alt="토비" src="{src((ASSETS / "logo.svg").read_text())}">'
    )
    cast = f"""<div class="hero" data-ht-image-ignore>{logo}</div>
<p>톰은 곱슬머리에 헤드셋을 쓰고 초록 집업을 입었습니다. 보미는 카디건, 준은 데님 셔츠, 나리는 줄무늬 티에 작은 가방을 멨습니다.</p>
{sample("roster", "왼쪽부터 톰, 보미, 준, 나리입니다.")}
<div class="flex castlinks everyday">{"".join(button(name + " 선택", f'data-choose="who/{k}"') for k, name in [("tom", "톰"), ("bomi", "보미"), ("jun", "준"), ("nari", "나리")])}</div>
<details><summary>톰의 헤드셋과 머리 모양 살펴보기</summary>{sample("tom", "톰의 정면과 사선, 뒷모습")}</details>
<h3>여행을 떠나는 여섯 사람</h3>
<p>설이는 여행 망토를 걸쳤고, 엘프 소라는 앞머리를 한쪽으로 넘기고 긴 금발을 어깨 앞뒤로 나눴습니다. 루아는 별 장식 망토를 입었습니다. 아래 세 명은 작업실에서 만든 조합입니다. 이름을 누르면 옷과 얼굴을 바꿀 수 있습니다.</p>
{sample("quest", "윗줄은 설이, 소라, 루아입니다. 아랫줄은 늑대 수인 로웬, 엘프 이안, 고양이 수인 하루입니다.")}
<details><summary>소라의 긴 머리와 톰의 손 살펴보기</summary>{sample("final", "톰이 양팔을 뻗은 모습과 소라의 정면, 사선, 뒷모습")}</details>
<div class="flex castlinks">{"".join(button(name + " 선택", f'data-choose="who/{k}"') for k, name in [("seol", "설이"), ("sora", "소라"), ("lua", "루아")])}{"".join(button(name + " 선택", f'data-guest="{i}"') for i, name in enumerate(["로웬", "이안", "하루"]))}</div>
<details><summary>일상 인물과 판타지 인물의 앞·옆·뒤 비교</summary>{sample("daily", "일상 캐릭터 네 명의 정면, 사선, 뒷모습")}{sample("fantasy", "기본 판타지 캐릭터 세 명의 정면, 사선, 뒷모습")}</details>"""
    character_lab = f"""
<p>캐릭터를 고르고 양손의 위치를 바꿔 보세요. 아래 코드를 대본의 컷에 넣으면 같은 자세로 등장합니다.</p>
<div class="lab" data-tk-ui="card"><div class="preview" data-ht-image-ignore><img id="sample" alt="토비" src="{tile(character("tobi", "excited", "wave"), "-166 -159 332 318")}">
<pre id="code"></pre><div class="flex">{button("캐릭터 SVG 저장", 'id="char-save"')}{button("처음으로", 'id="reset"')}{button("코드 복사", 'id="copy-code"')}</div><small id="copy-info" role="status"></small></div>
<form data-ht-image-ignore id="controls" onsubmit="return false"><div class="friends">{picker}</div><div class="fields">
{opt("캐릭터", "who", list(COATS) + ["custom"], who, "tom")}{opt("표정", "mood", MOODS, emotions, "smile")}{opt("자세", "pose", POSES + ["free"], poses + " 직접지정", "wave")}{opt("시점", "view", VIEWS, "정면 사선 뒷모습")}
{opt("복장", "wear", ["none"] + WEAR, "기본 " + clothing)}{opt("소품", "object", ["none"] + PROPS, "없음 " + objects)}{slider("고개 기울기", "tilt", -20, 20, 1, 0)}</div>
{button("새 인물 만들기", 'id="new-avatar"')}{maker}
<p id="pose-note" class="sub"></p>{button("양손 위치 직접 정하기", 'id="reach"')}<div id="custom" class="pair" hidden>{hands}</div><h4>옷 갈아입기</h4>{looks}
<details><summary>소품 18개 펼치기</summary>{extras}</details></form></div>
<h3>같은 종족, 다른 인물</h3>{sample("races", "왼쪽부터 인간, 엘프, 뿔족, 여우 수인, 늑대 수인, 고양이 수인입니다. 위는 여성, 아래는 남성입니다.")}
<p class="sub">왼쪽부터 인간, 엘프, 뿔족, 여우·늑대·고양이 수인입니다. 작업실에서 ‘새 인물 만들기’를 누르면 성별과 종족에 관계없이 머리 모양과 옷을 고를 수 있습니다.</p>
<details><summary>옷과 소품을 바꾼 모습 48개</summary>{sample("garments", "열두 캐릭터별로 정면, 소품을 든 사선, 인사, 뒤돌아선 모습 네 가지를 비교합니다.")}</details>
<h3>다섯 친구의 앞모습과 뒷모습</h3><img style="width:100%;border-radius:14px" src="{src((ASSETS / "turn.svg").read_text())}" alt="왼쪽부터 토비, 라미, 몽구, 치로, 비트의 앞면과 뒷면">
<p class="sub">토비의 줄무늬 꼬리, 라미의 솜꼬리, 몽구의 짧은 꼬리와 치로의 꽁지깃을 그렸습니다. 비트 뒤통수에는 나사로 고정한 덮개가 있습니다.</p>
<h3>토비의 이마 무늬</h3><img style="width:100%;border-radius:14px" src="{src((ASSETS / "tobi.svg").read_text())}" alt="왼쪽 사선, 정면, 오른쪽 사선의 토비"><p class="sub">정면의 가운데 줄은 수직입니다. 사선에서는 머리 중앙에서 눈코입 쪽으로 휘고, 고개를 기울이면 머리와 함께 회전합니다.</p><h3>토비의 표정 16가지</h3><p>그림을 누르면 작업실에서 선택한 캐릭터에게 적용됩니다.</p>{faces}
<h3>라미의 자세 12가지</h3>{bodies}
<details><summary>소매와 손끝을 직접 조절한 예시 16개</summary>{sample("reach", "톰, 소라, 토비, 보미가 서로 다른 높이와 각도로 손을 뻗고 있습니다.")}</details><details><summary>양손 위치를 바꾼 예시 20개</summary>{sample("gestures", "다섯 친구가 각자 팔을 흔들고, 벌리고, 모으고, 양손을 듭니다.")}</details>"""
    assets = f"""<h3>손에 들거나 장면에 놓는 소품</h3>{props}
{effects}
<script type="application/json" id="art">{data}</script><script>{(ASSETS / "studio.js").read_text()}</script>"""

    sections = [("cast", "톰과 친구들", cast)]
    if shelf:
        sections.append(("shelf", "만화 읽기", shelf))
    sections.extend(
        [
            ("character", "캐릭터 작업실", character_lab),
            ("assets", "소품과 연출", assets),
        ]
    )
    filename = "gallery.html" if shelf else "studio.html"
    return deliver_sections(
        output, title, sections, owner, filename, ASSETS / "studio.css"
    )


def deliver_sections(output, title, sections, owner, filename, css=None):
    """작업실, 만화 갤러리와 학습 만화에 같은 문서 셸을 사용한다."""
    root = ASSETS.parents[1] / "tk-explain"
    H = root / "references/html"
    for f in [
        root / "SKILL.md",
        H / "scripts/build_page.py",
        H / "scripts/deliver_page.py",
        H / "scripts/check_page.py",
        H / "scripts/package_html.py",
        H / "scripts/add_feedback_studio.py",
        H / "assets/page.css",
        H / "assets/page.js",
        H / "scripts/html_controls.py",
    ]:
        if not f.is_file() or f.resolve() != f:
            raise RuntimeError(f"tk-explain 설치를 확인하세요. {f}")
    header = (root / "SKILL.md").read_text().split("---", 2)
    if (
        len(header) != 3
        or header[0].strip()
        or "name: tk-explain" not in header[1].splitlines()
    ):
        raise RuntimeError("tk-explain 식별자가 다릅니다.")
    if filename not in {"studio.html", "gallery.html", "lesson.html"}:
        raise ValueError("전달할 HTML 파일 이름을 확인하세요.")
    if any(not re.fullmatch(r"[a-z0-9-]+", key) for key, _, _ in sections):
        raise ValueError("문서 구역의 이름을 확인하세요.")
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if output.parent.is_symlink() or output.suffix.lower() != ".html":
        raise ValueError("실제 출력 폴더에 새 HTML 파일을 지정하세요.")
    # macOS의 /var/folders 등 상위 시스템 경로를 정규화하고 파일명은 그대로 둔다.
    output = output.parent.resolve(strict=True) / output.name
    with TemporaryDirectory(dir=output.parent) as folder:
        work = Path(folder)
        # 공용 다운로드의 ASCII 이름과 사용자가 고른 한글 파일명을 분리한다.
        delivery = work / filename
        manuscript = work / "studio.md"
        source = work / "source.html"
        lines = [f"# {title}"]
        for key, heading, fragment in sections:
            (work / f"{key}.html").write_text(fragment, encoding="utf-8")
            lines.extend([f"## {heading} {{#{key}}}", f"[[figure:{key}]]"])
        manuscript.write_text("\n\n".join(lines), encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                "-B",
                H / "scripts/build_page.py",
                manuscript,
                source,
                "--figures",
                work,
                *(["--extra-css", css] if css else []),
                "--page-width",
                "wide",
            ],
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                "-B",
                H / "scripts/deliver_page.py",
                source,
                delivery,
                "--owner-skill",
                owner,
            ],
            check=True,
        )
        with delivery.open("rb") as src_file, output.open("xb") as dest:
            copyfileobj(src_file, dest)
    print(output)
