"""같은 컷으로 본편과 선택형 심화 만화를 한 파일에 묶는다."""

from html import escape
from pathlib import Path
from base64 import b64encode

from comic import render, raster, review
from tkchar.studio import deliver_sections
import warnings


def illustration(frames, description, paper, *, viewport=330):
    if not description.strip():
        raise ValueError("그림에서 달라지는 내용을 적어 주세요.")
    for issue in review(frames, viewport=viewport):
        warnings.warn(issue, stacklevel=3)
    svg = render("", frames, heading=False, paper=paper)
    png, webp = raster(svg, paper)
    kind = "webp" if webp else "png"
    data = b64encode(webp or png).decode("ascii")
    return (
        f'<img alt="{escape(description)}" loading="lazy" '
        f'style="display:block;width:100%;max-width:620px;margin:auto;border-radius:12px" '
        f'src="data:image/{kind};base64,{data}">'
    )


def lesson(output, title, chapters, *, paper="#fff9ee", viewport=375):
    """각 장은 (제목, 컷 목록, 그림 설명, [(질문, 추가 컷, 그림 설명), ...])."""
    sections = []
    for i, (heading, frames, description, extras) in enumerate(chapters, 1):
        content = illustration(frames, description, paper, viewport=viewport)
        for question, extra, note in extras:
            content += (
                '<details class="lesson-more"><summary>'
                + escape(question)
                + "</summary>"
                + illustration(extra, note, paper, viewport=viewport)
                + "</details>"
            )
        sections.append((f"part-{i}", heading, content))
    if not sections or any(
        not s.strip() or "\n" in s or "\r" in s
        for s in [title, *(h for _, h, _ in sections)]
    ):
        raise ValueError("한 줄 제목과 한 장 이상의 만화를 넣으세요.")
    deliver_sections(
        output,
        title,
        sections,
        "tk-comics",
        "lesson.html",
        Path(__file__).resolve().parents[1] / "assets/lesson.css",
    )
