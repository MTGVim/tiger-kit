"""한 파일에서 여러 작품을 골라 읽고 원본 이미지를 받는다."""

from html import escape
from pathlib import Path
import runpy

from lesson import illustration
from tkchar.studio import deliver_sections

ROOT = Path(__file__).resolve().parents[1]


def collection(output, title, stories):
    """(작품명, 컷 목록, 그림 설명) 순서로 넣는다."""
    if not title.strip() or "\n" in title or "\r" in title:
        raise ValueError("한 줄 제목을 입력하세요.")
    buttons, articles = [], []
    for i, (name, frames, description) in enumerate(stories, 1):
        if not name.strip() or "\n" in name or "\r" in name:
            raise ValueError("작품명을 입력하세요.")
        name = escape(name)
        key = f"strip-{i}"
        buttons.append(
            f'<button type="button" data-tk-ui="button" aria-pressed="{str(i == 1).lower()}" '
            f'aria-controls="{key}">{name}</button>'
        )
        art = illustration(frames, description, "#fffaf1")
        articles.append(f'''<article id="{key}" aria-label="{name}" data-feedback-anchor="{name}" {"" if i == 1 else "hidden"}>
          <div class="strip-tools"><h3>{name}</h3>
          <button type="button" data-tk-ui="button" data-save>원본 저장</button></div>
          {art}
          <button type="button" data-tk-ui="button" data-next hidden></button>
        </article>''')
    if not articles:
        raise ValueError("작품을 한 편 이상 넣으세요.")
    script = (ROOT / "assets/collection.js").read_text(encoding="utf-8")
    content = f"""<div class="strips" data-ht-image-ignore>
      <nav aria-label="작품 선택">{"".join(buttons)}</nav>
      <div class="strip-pages">{"".join(articles)}</div>
    </div><script>{script}</script>"""
    deliver_sections(
        output,
        title,
        [("stories", "작품 선택", content)],
        "tk-comics",
        "lesson.html",
        ROOT / "assets/collection.css",
    )


def samples(output):
    def stories():
        for key, note in [
            (
                "missing",
                "번호표 4가 사라졌습니다. 4보다 작은 수가 세 개라서 4의 자리는 네 번째입니다. 번호가 40으로 바뀌어도 작은 수가 세 개라면 네 번째입니다.",
            ),
            (
                "wish",
                "토비와 라미가 소원을 빌려고 하는데 별똥별이 집에 가고 싶다고 말합니다. 치로가 별을 태우고 하늘로 날아갑니다.",
            ),
            (
                "compact",
                "6, 3, 4, 1, 5, 2에서 피벗 4를 빼고 양쪽에 2와 5를 기준으로 같은 규칙을 적용합니다. 작은 줄, 4, 큰 줄을 이어 정렬합니다.",
            ),
        ]:
            path = ROOT / "examples" / f"{key}.py"
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"예시 대본을 확인하세요. {path}")
            story = runpy.run_path(str(path))
            yield story["TITLE"], story["panels"], note

    collection(output, "토비와 라미의 짧은 만화", stories())
