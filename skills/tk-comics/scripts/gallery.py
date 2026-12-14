"""동봉한 일곱 대본을 읽고 모바일과 두 열 구성을 한 파일에 담는다."""

from comic import *
from tkchar.studio import studio, sprites, src, tile, button, enc
import runpy

stories = [
    (
        "newcast",
        "달 앞으로 온 택배",
        "4컷 판타지",
        "엘프 단비가 택배를 들고 달의 집을 찾았습니다. 문을 연 고양이 수인 밤톨은 마침 잘 왔다고 말합니다.",
    ),
    (
        "four",
        "달 두 개",
        "4컷 만화",
        "호수에 비친 달까지 한 장에 담으려는 비트. 그 순간 치로가 날아듭니다.",
    ),
    (
        "scroll",
        "달 세탁소",
        "7컷 웹툰",
        "웅덩이에 빠뜨린 달을 들고 밤 세탁소를 찾은 치로. 세탁기 안에서 무언가 반짝입니다.",
    ),
    (
        "explain",
        "등대에 두 번 온 신호",
        "6컷 개념 설명",
        "응답이 없는 등대에 같은 명령을 다시 보내도 될까요? 두 가지 명령으로 멱등성을 살펴봅니다.",
    ),
    (
        "breaktime",
        "깨워 달랬더니",
        "4컷 만화",
        "보미가 잠들자 몽구는 약속을 지킬 묘안을 떠올립니다.",
    ),
    (
        "portrait",
        "새가 나옵니다",
        "4컷 만화",
        "오늘은 다 같이 사진을 찍는 날. 카메라 옆에 치로가 앉아 있습니다.",
    ),
    (
        "encore",
        "도서관 앙코르",
        "4컷 만화",
        "조용한 도서관에서 톰이 혼자 음악을 듣습니다. 맞은편에서 준이 말을 겁니다.",
    ),
]
stories.insert(0, stories.pop())


def image_source(svg, paper):
    png, webp = raster(svg, paper)
    kind = "webp" if webp else "png"
    return f"data:image/{kind};base64,{enc(webp or png)}"


def gallery(output):
    cards = articles = ""
    for i, (key, title, genre, note) in enumerate(stories):
        script = pr.ROOT / "examples" / (key + ".py")
        if not script.is_file() or script.resolve() != script:
            raise ValueError(f"예시 대본을 확인하세요. {script}")
        episode = runpy.run_path(str(script))
        panels = episode["panels"]
        opts = episode["options"]
        svg = render(title, panels, **opts)
        mobile = (
            render(title, panels, **dict(opts, cols=1))
            if opts.get("cols", 1) > 1
            else ""
        )
        hero = render(title, [panels[0]], heading=False, rough=False)
        thumb = src(hero)
        cards += button(
            f'<img alt="" src="{thumb}"><small>{genre}</small><b>{title}</b>',
            f'data-story="{key}" aria-pressed="{str(not i).lower()}"',
        )
        paper = opts.get("paper", "#fffaf1")
        sm = (
            f'<source media="(max-width:760px)" srcset="{image_source(mobile, paper)}">'
            if mobile
            else ""
        )
        image = image_source(svg, paper)
        articles += f'''<article class="story reader" id="{key}" data-feedback-anchor="{title}" {"hidden" if i else ""}>
        <div class="line"><h3>{title}</h3><small>{genre}</small></div><p>{note}</p>
        <picture>{sm}<img src="{image}" alt="{title}. {note}"></picture>
        <div class="flex">{button("만화 저장", f'data-file="{key}"')}{button("PNG 저장", f'data-png="{key}"')}<small role="status"></small></div>
        <details><summary>대사와 화면 문구</summary>'''
        root = ET.fromstring(svg)
        for j, frame in enumerate(
            [
                el
                for el in root.iter()
                if el.get("clip-path", "").startswith("url(#panel")
            ]
        ):
            lines = list(
                dict.fromkeys(
                    a.get("aria-label") for a in frame.iter() if a.get("aria-label")
                )
            )
            articles += (
                f"<p>{j + 1}컷　" + escape(" ".join(lines) or "대사 없는 장면") + "</p>"
            )
        articles += "</details></article>"
    marks = sprites(
        MARKS,
        "반짝 하트 화남 식은땀 발상 잠 놀람 속도 음표 물방울",
        mark,
        "-51 -44 102 88",
    )
    backs = sprites(
        BACKS,
        "크림 작업실 카페 공원 밤거리 빗속 노을 집중선 속도선 두근두근 물방울 고요",
        lambda b: gradient("bg-" + b, *PALETTE[b]) + stage(b, 600, 420),
        "0 0 600 420",
        wide=True,
    )
    balloons = ""
    for k, t in zip(
        ["talk", "think", "shout", "whisper", "caption", "screen"],
        ["그러자!", "어쩌지…", "잠깐!", "살금살금", "그날 저녁", "저장 완료"],
    ):
        pr.style = pr.Lettering({"rough": False})
        raw = say(t, 160, 72, (203, 148), k, size=33)(0)
        balloons += f'<figure><img src="{tile(pr.style.finish(raw), "0 0 320 164")}" alt="{t}"><code>{k}</code></figure>'
    cuts = ""
    for shape, label in [
        ("round", "기본"),
        ("slash", "사선"),
        ("oval", "타원"),
        ("bleed", "테두리 없음"),
    ]:
        framed = render(
            "컷 형태",
            [panel("blush", actor("chiro", 300, 214, 2, "wink", "fly"), cut=shape)],
            heading=False,
        )
        cuts += f'<figure><img src="{src(framed)}" alt="{label}">{label}<code>{shape}</code></figure>'

    cover = f'<img style="max-width:238px;padding:10px;background:#fffaf1;border-radius:12px" src="{src((pr.ASSETS / "logo.svg").read_text())}" alt="TigerKit Comics"><img src="{src((pr.ASSETS / "cover.svg").read_text())}" alt="톰과 친구들이 한자리에 모였습니다.">'
    shelf = f"""<div class="catalog">{cards}</div>{articles}
"""
    effects = f"""<h3>감정과 움직임</h3>{marks}<h3>말풍선과 설명 상자</h3><div data-ht-image-ignore class="sprites wide">{balloons}</div>
<h3>배경과 화면 효과</h3><div data-ht-image-ignore class="sprites wide">{backs[backs.index(">") + 1 :]}<h3>컷 모양 네 가지</h3><div class="sprites wide">{cuts}</div>
"""
    studio(output, cover=cover, shelf=shelf, effects=effects)
