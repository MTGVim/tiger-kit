"""캐릭터 단독 렌더러. 외부 패키지와 만화 엔진 없이 SVG를 만든다."""

from pathlib import Path


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
_dir = Path(__file__).resolve().parent
# Refuse an unrelated installed package shadowing the local namespace.
from importlib.util import find_spec

_package = find_spec("tkchar")
if (
    _package is None
    or _package.origin is not None
    or {Path(d).resolve() for d in _package.submodule_search_locations or ()}
    != {_dir / "tkchar"}
    or any(file.is_symlink() for file in (_dir / "tkchar").glob("*.py"))
):
    raise ImportError(f"tkchar 설치 경로가 없거나 중복됩니다. {_dir}")
from tkchar.drawing import *

if __name__ == "__main__":
    import argparse
    from inspect import signature

    choices = dict(
        name=COATS, emotion=MOODS, pose=POSES, angle=VIEWS, wear=WEAR, held=PROPS
    )
    parser = argparse.ArgumentParser(
        description="캐릭터와 세 방향 시트를 그립니다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(
            [
                "대본에서는 from tigerchar import actor, person, sheet로 씁니다.",
                *(f"{f.__name__}{signature(f)}" for f in (actor, person, sheet)),
                *(f"  {k}: {' '.join(v)}" for k, v in choices.items()),
                "person 속성(hair, skin, iris는 다른 #rrggbb도 됩니다)",
                *(f"  {k}: {' '.join(v)}" for k, v in OPTIONS.items()),
            ]
        ),
    )
    parser.add_argument("action", choices=["check", "sheet", "studio"])
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--name", choices=sorted(COATS), default="tom")
    args = parser.parse_args()
    if args.action == "check":
        sheet(*(actor(k, 180, 180) for k in COATS))
        print(
            "SVG OK",
            len(COATS),
            "characters",
            len(WEAR),
            "outfits",
            len(PROPS),
            "props",
        )
    elif not args.output:
        parser.error("새 출력 파일 경로가 필요합니다.")
    elif args.action == "studio":
        from tkchar.studio import studio

        studio(args.output)
    else:
        with args.output.open("x", encoding="utf-8") as out:
            out.write(sheet(*(actor(args.name, 180, 180, angle=v) for v in VIEWS)))
