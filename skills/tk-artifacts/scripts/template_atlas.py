"""Resolve a link to the rendered TigerKit template atlas."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import quote


def atlas_location(repo: Path, template_id: str | None) -> dict:
    atlas = (repo / "docs/artifact-template-atlas.html").resolve()
    if not atlas.is_file():
        raise ValueError(f"이 작업본에 템플릿 도감이 없습니다: {atlas}")

    target = {"path": str(atlas), "url": atlas.as_uri(), "title": "TigerKit 템플릿 도감"}
    if template_id is None:
        return target

    data = re.search(
        r'<script type="application/json" id="atlas-data">(.*?)</script>',
        atlas.read_text(encoding="utf-8"),
        re.DOTALL,
    )
    if data is None:
        raise ValueError(f"템플릿 도감에서 항목 데이터를 읽을 수 없습니다: {atlas}")

    for entry in json.loads(data[1]):
        if entry["id"] == template_id:
            target.update(
                id=template_id,
                title=entry["title"],
                url=f"{target['url']}#template-{quote(template_id, safe='')}",
            )
            return target
    raise ValueError(f"템플릿 ID {template_id!r}을(를) 찾을 수 없습니다. 도감: {atlas}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("template_id", nargs="?")
    args = parser.parse_args()
    try:
        result = atlas_location(args.repo, args.template_id)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
