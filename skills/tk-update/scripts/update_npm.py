"""Stage one global npm CLI in its own prefix, retaining the installed entry point."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid


COMMANDS = {
    "@openartifactsai/cli": ("open-artifacts", ("artifact", "runtime status", "home")),
    "@playwright/cli": ("playwright-cli", ("open", "snapshot", "screenshot", "eval")),
    "explainroo": ("explainroo", ("init", "still", "check", "render")),
}


def manifest(folder, source, command):
    data = json.loads((folder / "package.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("name") != source:
        raise ValueError("npm 패키지 이름이 다릅니다.")
    bins = data.get("bin")
    if not isinstance(bins, dict) or set(bins) != {command} or not isinstance(bins[command], str):
        raise ValueError("npm 실행 파일 구성이 바뀌었습니다.")
    target = (folder / bins[command]).resolve(strict=True)
    if folder.is_symlink() or folder not in target.parents or not os.access(target, os.X_OK):
        raise ValueError("패키지 안에서 실행 파일을 확인할 수 없습니다.")
    version = data.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("정식 npm 버전을 확인할 수 없습니다.")
    return version, target.relative_to(folder)


def run(args, work, timeout=20):
    env = {"PATH": os.environ["PATH"], "HOME": str(work), "CI": "1", "NO_COLOR": "1"}
    try:
        result = subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{Path(args[0]).name} {args[1]} 시간 초과") from error
    if result.returncode:
        raise ValueError(f"{Path(args[0]).name} {args[1]} 실패 (종료 코드 {result.returncode})")
    return result.stdout.strip()


def probe(path, version, required, work):
    if run([path, "--version"], work) != version:
        raise ValueError("CLI가 보고한 버전이 패키지와 다릅니다.")
    usage = run([path, "--help"], work)
    for command in required:
        if not re.search(r"(?m)^\s*(?:open-artifacts )?" + re.escape(command) + r"(?:\s|$)", usage):
            raise ValueError(f"도움말에서 필수 명령 {command}을 찾지 못했습니다.")


def update(item, latest):
    source = item["source"]
    if source not in COMMANDS or not re.fullmatch(r"\d+\.\d+\.\d+", latest):
        raise ValueError("지원하는 npm CLI와 정식 버전만 갱신할 수 있습니다.")
    command, required = COMMANDS[source]
    found = shutil.which(command)
    if not found or not Path(found).is_symlink():
        raise ValueError("전역 npm 실행 링크를 찾지 못했습니다.")
    entry = Path(found)
    try:
        prefix = entry.parent.resolve().parent
        package = prefix / "lib" / "node_modules" / source
        if package.resolve() != package:
            raise ValueError("외부 연결된 npm 패키지를 변경하지 않습니다.")
        before, relative = manifest(package, source, command)
        if entry.resolve() != package / relative:
            raise ValueError("실행 링크와 설치 위치가 다릅니다.")
        if tuple(map(int, latest.split("."))) <= tuple(map(int, before.split("."))):
            raise ValueError("설치본보다 새 버전이 아닙니다.")
        original = package.stat()
        with tempfile.TemporaryDirectory(prefix=".tk-npm-", dir=package.parent) as folder:
            work = Path(folder)
            run(["npm", "install", "--global", "--prefix", work, "--ignore-scripts", "--engine-strict",
                 "--no-audit", "--no-fund", "--registry=https://registry.npmjs.org/",
                 f"{source}@{latest}"], work, 180)
            candidate = work / "lib" / "node_modules" / source
            if manifest(candidate, source, command) != (latest, relative):
                raise ValueError("후보 버전이나 실행 파일 경로가 다릅니다.")
            probe(candidate / relative, latest, required, work)
            if (not os.path.samestat(original, package.stat()) or entry.resolve() != package / relative
                    or manifest(package, source, command) != (before, relative)):
                raise ValueError("검사 중 설치본이 바뀌었습니다.")
            # Keep the backup outside the temporary tree even if rollback itself fails.
            backup = package.with_name(f".tk-backup-{uuid.uuid4().hex}")
            swapped = False
            package.rename(backup)
            try:
                candidate.rename(package)
                swapped = True
                probe(entry, latest, required, work)
            except BaseException:
                try:
                    if swapped:
                        package.rename(candidate)
                    backup.rename(package)
                except OSError as error:
                    raise ValueError(f"기존 설치본 복구 실패. 백업 위치 {backup}") from error
                raise
            try:
                shutil.rmtree(backup)
            except OSError:
                print(f"갱신 후 백업 일부가 남았습니다. {backup}")
    except OSError as error:
        raise ValueError(f"npm 갱신 중 파일 또는 실행 오류 ({error.strerror})") from error
    print(f"{item['name']} {before} → {latest}")
