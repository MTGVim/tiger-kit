"""Update installed TigerKit backends. Never load an updater from a worktree or a model manifest."""
from pathlib import Path
import json
import re
import subprocess
import sys

import update_cli
import update_npm

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "tk-skill-vet/scripts"))
import check_backends as checks

CLI = {"GitHub CLI", "gh-stack", "Cua Driver"}


def update_tools(items):
    failed = False
    remaining = []
    for item in items:
        if item["kind"] == "npm" and item["source"] in update_npm.COMMANDS:
            install = update_npm.update
        elif item["kind"] == "github-release" and item["name"] in CLI:
            install = update_cli.update
        else:
            remaining.append(item)
            continue
        try:
            news = checks.newer_release(item)
        except Exception as exc:
            print(f"{item['name']} 최신판 조회 실패 ({exc}). 기존 버전을 유지합니다.", file=sys.stderr)
            continue
        if news:
            try:
                install(item, news[0])
            except Exception as exc:
                failed = True
                reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
                print(f"{item['name']} {news[0]} 갱신 실패. {reason}", file=sys.stderr)
    return remaining, failed


def main():
    remaining, failed = update_tools(checks.load_items())
    for relative, args in [
        ("tk-pixel/scripts/pixel.py", ["update-installed"]),
        ("tk-video/references/video/scripts/update_cinetic.py", []),
    ]:
        script = SKILLS / relative
        if script.is_file():
            result = subprocess.run([sys.executable, "-B", str(script), *args], stdin=subprocess.DEVNULL)
            failed |= result.returncode != 0
    # A previously activated Cinetic version replaces the fallback pins for version reporting.
    state = Path.home() / ".local/share/tigerkit/cinetic/current.json"
    if state.is_file():
        try:
            active = json.loads(state.read_text(encoding="utf-8"))
            if re.fullmatch("[0-9a-f]{40}", active["revision"]):
                for item in remaining:
                    if item["name"] == "Cinetic Studio":
                        item["revision"] = active["revision"]
                    if item["kind"] == "pypi" and item["skill"] == "tk-video":
                        item["version"] = active["packages"][item["name"]]
        except (KeyError, ValueError, TypeError, OSError):
            print("Cinetic 설치 기록을 확인할 수 없어 기본 버전으로 비교합니다.", file=sys.stderr)
    pixel_root = (Path.home() / ".local/share/tigerkit/tk-pixel").resolve()
    for item in remaining:
        if item.get("skill") != "tk-pixel":
            continue
        current = pixel_root / item["name"] / "current"
        try:
            dest = current.resolve()
            if current.is_symlink() and dest.parent == pixel_root / item["name"] and re.fullmatch("[0-9a-f]{40}", dest.name):
                item["revision"] = dest.name
        except OSError:
            print(f"{item['name']} 설치 기록을 확인할 수 없어 기본 버전으로 비교합니다.", file=sys.stderr)
    checks.scan(remaining)
    if failed:
        print("기존 버전과 실패 원인을 확인하세요. TigerKit 수정으로 지원할 수 있으면 tk-retro 회고를 제안하고 동의한 뒤 작성하세요.", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
