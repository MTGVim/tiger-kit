"""Manage approved pixel tools and worktree-shared art direction."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

MANIFEST = Path(__file__).resolve().parents[1] / "backends.json"
TOOLS = {b["name"]: b for b in json.loads(MANIFEST.read_text(encoding="utf-8"))["backends"]}
ROOT = Path.home().resolve() / ".local/share/tigerkit/tk-pixel"


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, timeout=120).strip()


def dirty(path):
    """Return checkout changes, ignoring bytecode caches created by normal imports."""
    leftover = []
    for line in run("git", "status", "--porcelain", "--untracked-files=all", "--ignored", cwd=path).splitlines():
        name = line[3:] if len(line) > 3 else line
        parts = Path(name).parts
        if "__pycache__" in parts or name.endswith(".pyc"):
            continue
        leftover.append(line)
    return leftover


def verify(path, rev):
    if not (path / ".git").is_dir() or path.is_symlink():
        raise ValueError("독립된 설치 사본이 필요합니다.")
    top = Path(run("git", "rev-parse", "--show-toplevel", cwd=path)).resolve()
    if top != path.resolve() or run("git", "rev-parse", "HEAD", cwd=path) != rev or dirty(path):
        raise ValueError("설치 사본이 검증한 커밋과 다릅니다.")


def check(name, path, revision=None):
    """Run an offline fixture on the requested revision."""
    path = path.absolute()
    revision = revision or TOOLS[name]["revision"]
    verify(path, revision)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if name == "pixelfx":
            if int(run("node", "-p", "process.versions.node.split('.')[0]")) < 18:
                raise ValueError("Node.js 18 이상이 필요합니다.")
            run("node", path / "tools/render.mjs", "melee/sword-slash", "--no-actor",
                "--sheet", "--out", tmp, cwd=folder)
            stem = folder / "melee/sword-slash/sword-slash"
            sheet = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
            frames = sheet.get("frames") if isinstance(sheet, dict) else None
            if not isinstance(frames, (list, dict)) or not frames:
                raise ValueError("효과 프레임이 없습니다.")
            png = stem.with_suffix(".png")
        else:
            python = [sys.executable] if importlib.util.find_spec("PIL") else [
                "uv", "run", "--offline", "--no-project", "--with", "pillow", "python"]
            run(*python, "-B", "-c", "from PIL import Image; Image.new('RGBA',(8,8),'red').save('a.png')", cwd=folder)
            run(*python, "-B", path / "scripts/pixelpipe.py", "a.png", "--out", tmp, "--scale", "1", cwd=folder)
            png = folder / "clean.png"
        if not png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("PNG 생성 실패")
    verify(path, revision)
    return path


def latest(name):
    found = run("git", "ls-remote", TOOLS[name]["source"], "HEAD").split()
    if not found or not re.fullmatch("[0-9a-f]{40}", found[0]):
        raise ValueError("최신 커밋을 확인할 수 없습니다.")
    return found[0]


def install(name, revision=None):
    item = TOOLS[name]
    revision = revision or item["revision"]
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("설치할 커밋을 확인할 수 없습니다.")
    base = ROOT / name
    base.mkdir(parents=True, exist_ok=True)
    dest = base / revision
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        if not dest.exists():
            stage = Path(tmp) / "candidate"
            run("git", "init", "-q", stage)
            run("git", "fetch", "-q", "--depth=1", item["source"], revision, cwd=stage)
            run("git", "checkout", "-q", "--detach", "FETCH_HEAD", cwd=stage)
            check(name, stage, revision)
            stage.rename(dest)
        else:
            check(name, dest, revision)
        link = Path(tmp) / "current"
        link.symlink_to(dest.name)
        current = base / "current"
        if current.exists() and not current.is_symlink():
            raise ValueError("current 경로에 별도 파일이 있습니다.")
        link.replace(current)
    return dest


def status(name):
    base = ROOT / name
    current = base / "current"
    dest = current.resolve()
    if not current.is_symlink() or dest.parent != base or not re.fullmatch("[0-9a-f]{40}", dest.name):
        raise ValueError("설치 경로를 확인하세요.")
    verify(dest, dest.name)
    return dest


def update_installed():
    failed = False
    for name, item in TOOLS.items():
        current = ROOT / name / "current"
        if not current.exists() and not current.is_symlink():
            continue
        try:
            previous = status(name)
            revision = latest(name)
            if previous.name != revision:
                print(f"{name}: {previous.name[:8]} → {install(name, revision).name[:8]}")
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            failed = True
            print(f"{name} 갱신 실패, 기존 버전 유지. {exc}", file=sys.stderr)
            if isinstance(exc, (ValueError, subprocess.CalledProcessError)) and not (
                isinstance(exc, subprocess.CalledProcessError) and exc.cmd[0] == "git"
            ):
                print("설치 환경을 확인한 뒤 TigerKit 코드 수정으로 해결할 수 있으면 tk-retro로 상류 회고를 제안하세요.", file=sys.stderr)
    return int(failed)


def merge(data, changes):
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(data.get(key), dict):
            merge(data[key], value)
        else:
            data[key] = value


def profile(patch):
    try:
        repo = Path(run("git", "rev-parse", "--git-common-dir")).resolve()
        anchor = repo.parent if repo.name == ".git" else repo
    except subprocess.CalledProcessError:
        anchor = Path.cwd().resolve()
    key = hashlib.sha256(os.fsencode(anchor)).hexdigest()[:16]
    slug = re.sub(r'[^\w.-]+', '-', anchor.name)[:48]
    dest = Path.home() / ".tigerkit/tk-pixel" / f"{slug}-{key}" / "profile.json"
    data = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else {"version": 1}
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("지원하지 않는 설정 형식입니다.")
    if patch is not None:
        changes = json.loads(patch)
        if not isinstance(changes, dict) or "version" in changes:
            raise ValueError("version을 제외한 설정 객체가 필요합니다.")
        merge(data, changes)
        dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            stage = Path(tmp) / dest.name
            stage.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            stage.replace(dest)
    return json.dumps({"path": str(dest), "exists": dest.exists(), "profile": data}, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    cmds.add_parser("update-installed")
    cmds.add_parser("profile").add_argument("--set")
    for op in ("status", "install", "check"):
        cmd = cmds.add_parser(op)
        cmd.add_argument("name", choices=TOOLS)
        if op == "check":
            cmd.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "update-installed":
            return update_installed()
        if args.action == "profile":
            print(profile(args.set))
        elif args.action == "install":
            print(install(args.name))
        elif args.action == "check":
            print(check(args.name, args.path))
        else:
            print(status(args.name))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    sys.exit(main())
