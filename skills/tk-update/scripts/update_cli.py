"""Check published binaries off-path before upgrading an existing installation."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import uuid
import zipfile


REPOS = {"GitHub CLI": "cli/cli", "gh-stack": "github/gh-stack", "Cua Driver": "trycua/cua"}
BUNDLE = Path("Contents/MacOS/cua-driver")


def run(*args, work=None):
    env = ({"PATH": os.environ["PATH"], "HOME": str(work), "GH_NO_UPDATE_NOTIFIER": "1"}
           if work else dict(os.environ, HOMEBREW_NO_INSTALL_CLEANUP="1",
                             HOMEBREW_NO_AUTO_UPDATE="1", HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK="1"))
    try:
        p = subprocess.run(args, env=env, cwd=work, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=30 if work else 240)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{Path(args[0]).name} 시간 초과") from exc
    if p.returncode:
        raise ValueError(f"{Path(args[0]).name} {args[1]} 실패 (종료 코드 {p.returncode})")
    return p.stdout


def fetch(repo, tag, name, work):
    def read(url, limit):
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("배포 파일 크기 제한 초과")
            return data
    release = json.loads(read(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", 4 << 20))
    # Cua's _install-rust.sh defines stable by the tag, even on GitHub prereleases.
    stable_cua = repo == "trycua/cua" and re.fullmatch(r"cua-driver-rs-v\d+\.\d+\.\d+", tag)
    if release["tag_name"] != tag or (release["prerelease"] and not stable_cua) or release["draft"]:
        raise ValueError("정식 배포판이 아닙니다.")
    assets = [a for a in release["assets"] if a["name"] == name]
    if len(assets) != 1:
        raise ValueError("호환되는 배포 파일을 확인할 수 없습니다.")
    data = read(f"https://github.com/{repo}/releases/download/{tag}/{name}", 160 << 20)
    if "sha256:" + hashlib.sha256(data).hexdigest() != assets[0].get("digest"):
        raise ValueError("배포 파일의 SHA-256이 일치하지 않습니다.")
    file = work / name
    file.write_bytes(data)
    return file


def version(path, work):
    m = re.search(r"^(?:gh version|cua-driver) v?(\d+\.\d+\.\d+)(?:\s|$)", run(path, "--version", work=work))
    if not m:
        raise ValueError("설치된 정식 버전을 확인할 수 없습니다.")
    return m[1]


def verify_bundle(root, work):
    run("/usr/bin/codesign", "--verify", "--strict", "--deep", "-R",
        '=anchor apple generic and identifier "com.trycua.driver" and certificate leaf[subject.OU] = "YCK386LBJ7"',
        root, work=work)


def probe(name, root, latest, work):
    if name == "gh-stack":
        usage = run(root / "gh-stack", "--help", work=work)
        if not all(re.search(rf"(?m)^\s+{cmd}\s", usage) for cmd in ("init", "submit", "sync")):
            raise ValueError("gh-stack 필수 명령 누락")
        return
    if name == "Cua Driver" and root.is_dir():
        verify_bundle(root, work)
        root = root / BUNDLE
    if version(root, work) != latest:
        raise ValueError("실행 버전이 배포 버전과 다릅니다.")
    if name == "GitHub CLI":
        if "--attach" not in run(root, "pr", "edit", "--help", work=work):
            raise ValueError("gh pr edit --attach 미지원")
    else:
        usage = run(root, "--help", work=work)
        if not all(word in usage for word in ("call", "status", "permissions")):
            raise ValueError("Cua Driver 필수 명령 누락")


def unpack(archive, target, app=False):
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            entries = [n for n in z.namelist() if n.endswith("/bin/gh")]
            if len(entries) != 1:
                raise ValueError("gh 배포 구조가 바뀌었습니다.")
            target.write_bytes(z.read(entries[0]))
    else:
        with tarfile.open(archive) as tar:
            for member in tar:
                if not member.isfile():
                    continue
                parts = Path(member.name).parts
                if app:
                    if len(parts) < 3 or parts[1] != "CuaDriver.app" or ".." in parts:
                        continue
                    file = target.joinpath(*parts[2:])
                elif parts[-1] == target.name:
                    file = target
                else:
                    continue
                file.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, file.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                file.chmod(0o755 if member.mode & 0o111 else 0o644)
    if not app:
        target.chmod(0o755)


def promote(target, candidate, validate):
    backup = target.with_name(".tk-backup-" + uuid.uuid4().hex)
    target.rename(backup)
    try:
        candidate.rename(target)
        validate()
    except BaseException:
        try:
            if target.exists():
                target.rename(candidate)
            backup.rename(target)
        except OSError as exc:
            raise ValueError(f"복구 실패. 기존 설치본 위치 {backup}") from exc
        raise
    if backup.is_dir():
        shutil.rmtree(backup)
    else:
        backup.unlink()


def brew_hold(latest):
    """Why Homebrew cannot install this version now, or None. Its list trails GitHub's releases."""
    for refresh in (False, True):
        if refresh:
            run("brew", "update")
        info = json.loads(run("brew", "info", "--json=v2", "gh"))["formulae"][0]
        if info["pinned"]:
            return "Homebrew에서 버전을 고정해"
        if info["versions"]["stable"] == latest:
            return None
    return f"Homebrew 목록의 버전이 {info['versions']['stable']}이라"


def upgrade_brew(entry, latest, validate):
    old = entry.resolve().parents[1]
    prefix = old.parents[2]
    if (old.parent.name != "gh" or old.parent.parent.name != "Cellar"
            or entry != prefix / "bin/gh" or Path(run("brew", "--prefix", "gh").strip()).resolve() != old):
        raise ValueError("Homebrew gh 설치 경로를 확인할 수 없습니다.")
    links = [entry, prefix / "opt/gh", prefix / "var/homebrew/linked/gh"]
    previous = {p: os.readlink(p) for p in links if p.is_symlink() and old in (p.resolve(), *p.resolve().parents)}
    try:
        run("brew", "upgrade", "gh")
        validate()
    except BaseException:
        for link, dest in previous.items():
            if link.is_symlink() or not link.exists():
                tmp = link.with_name(".tk-link-" + uuid.uuid4().hex)
                tmp.symlink_to(dest)
                tmp.replace(link)
        raise


def update(item, latest):
    try:
        _update(item, latest)
    except (OSError, KeyError, IndexError, TypeError, tarfile.TarError, zipfile.BadZipFile) as exc:
        raise ValueError(f"배포 파일이나 설치 경로를 확인할 수 없습니다 ({type(exc).__name__}).") from exc


def _update(item, latest):
    name = item["name"]
    repo = REPOS[name]
    if item["source"] != f"https://github.com/{repo}.git" or not re.fullmatch(r"\d+\.\d+\.\d+", latest):
        raise ValueError("지원하지 않는 배포 출처 또는 버전입니다.")
    system = {"Darwin": "darwin", "Linux": "linux"}[platform.system()]
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64"}[platform.machine()]
    tag = "v" + latest
    brew = app = False
    if name == "gh-stack":
        target = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share").resolve() / "gh/extensions/gh-stack"
        meta = target / "manifest.yml"
        if (target.resolve() != target or meta.is_symlink() or not shutil.which("gh")
                or set(p.name for p in target.iterdir()) != {"gh-stack", "manifest.yml"}
                or not (target / "gh-stack").is_file() or (target / "gh-stack").is_symlink()):
            raise ValueError("표준 gh-stack 설치본이 아닙니다.")
        text = meta.read_text()
        fields = dict(line.split(": ", 1) for line in text.splitlines())
        before = fields["tag"].removeprefix("v")
        if fields != dict(owner="github", name=name, host="github.com", tag="v" + before,
                          ispinned="false", path=str(target / name)):
            raise ValueError("공식 github/gh-stack 미설치 또는 버전 고정")
        asset = f"{system}-{arch}"
    else:
        cmd = "gh" if name == "GitHub CLI" else "cua-driver"
        entry = Path(shutil.which(cmd) or "")
        if not entry.is_file():
            raise ValueError("미설치 도구는 갱신하지 않습니다.")
        target = entry.resolve()
        if cmd == "gh":
            brew = entry.is_symlink() and "Cellar" in target.parts
            os_name = "macOS" if system == "darwin" else "linux"
            asset = f"gh_{latest}_{os_name}_{arch}." + ("zip" if system == "darwin" else "tar.gz")
        else:
            tag = "cua-driver-rs-" + tag
            app = system == "darwin" and target.parents[2].name == "CuaDriver.app"
            if app:
                if target != target.parents[2] / BUNDLE:
                    raise ValueError("표준 CuaDriver 번들 경로가 아닙니다.")
                target = target.parents[2]
            machine = "x86_64" if arch == "amd64" else arch
            asset = f"cua-driver-rs-{latest}-{system}-{machine}" + ("" if app else "-binary") + ".tar.gz"
        if not (app or brew) and (entry.is_symlink() or target != Path.home() / ".local/bin" / cmd):
            print(f"{name}: {target} 설치본은 자동 교체하지 않습니다. 해당 설치 방식으로 갱신하세요.")
            return
        with tempfile.TemporaryDirectory() as home:
            if app:
                verify_bundle(target, Path(home))
            before = version(entry, Path(home))
    if not re.fullmatch(r"\d+\.\d+\.\d+", before) or tuple(map(int, latest.split("."))) <= tuple(map(int, before.split("."))):
        raise ValueError("설치본보다 새 정식 버전이 아닙니다.")
    if brew and (reason := brew_hold(latest)):
        print(f"{name} {latest}: {reason} 갱신을 보류했습니다. 기존 {before}을 유지합니다.")
        return
    original = target.stat()
    with tempfile.TemporaryDirectory(dir=None if brew else target.parent) as temp:
        work = Path(temp)
        candidate = work / target.name
        archive = fetch(repo, tag, asset, work)
        if name == "gh-stack":
            candidate.mkdir()
            archive.rename(candidate / name)
            (candidate / name).chmod(0o755)
            manifest = candidate / meta.name
            manifest.write_text(text.replace("tag: v" + before, "tag: " + tag))
            manifest.chmod(0o600)
        else:
            unpack(archive, candidate, app)
        probe(name, candidate, latest, work)
        if not os.path.samestat(original, target.stat()):
            raise ValueError("검사 중 설치본이 변경됐습니다.")
        if brew:
            upgrade_brew(entry, latest, lambda: probe(name, entry, latest, work))
        else:
            promote(target, candidate, lambda: probe(name, target, latest, work))
    print(f"{name} {before} → {latest}")
