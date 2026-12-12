"""Install or recover the optional terminal entry point without running sync.py."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from uuid import uuid4

RUNTIME_FILES = ("sync.py", "backend_updates.py")
MARKER = b"# TigerKit managed terminal launcher\n"


def safe(path):
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError(f"절대 경로가 필요합니다. {path}")
    for item in (path, *path.parents):
        if item.is_symlink():
            raise ValueError(f"심볼릭 링크를 건너뜁니다. {item}")
        if item.exists():
            info = item.stat()
            if info.st_uid not in (0, os.getuid()) or info.st_mode & 0o022:
                raise ValueError(f"안전한 소유권과 쓰기 권한을 확인할 수 없습니다. {item}")
    if path.exists() and path.stat().st_uid != os.getuid():
        raise ValueError(f"사용자 소유 경로가 필요합니다. {path}")
    return path


def read(path):
    safe(path)
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"일반 파일이 필요합니다. {path}")
    return path.read_bytes()


def wrapper(entry, python=None):
    target = shlex.quote(str(entry))
    if python is None:
        recovery = "실행 스크립트를 읽을 수 없습니다. /tk-sync terminal로 복구하세요."
        command = "python3"
        guard = ""
    else:
        recovery = "실행 스크립트를 읽을 수 없습니다. TigerKit README의 터미널 설치기로 복구하세요."
        command = shlex.quote(str(python))
        guard = (f"if [ ! -x {command} ]; then\n"
                 "    printf '%s\\n' 'Python을 실행할 수 없습니다. TigerKit README의 터미널 설치기로 복구하세요.' >&2\n"
                 "    exit 1\n"
                 "fi\n")
    return (b"#!/bin/sh\n" + MARKER + (
        f"if [ ! -r {target} ]; then\n"
        f"    printf '%s\\n' '{recovery}' >&2\n"
        "    exit 1\n"
        "fi\n" + guard +
        f'exec {command} -E -s -B {target} --output summary "$@"\n'
    ).encode())


def snapshot_entry(current, state):
    if not current or not current.startswith(b"#!/bin/sh\n" + MARKER):
        return None
    # Reconstruct the complete wrapper before treating it as a managed installation.
    try:
        command = shlex.split(current.decode().splitlines()[-1])
        python = Path(command[1]) if len(command) >= 2 else None
    except (UnicodeError, ValueError):
        return None
    for part in re.findall(rb"sync-[0-9a-f]{32}", current):
        entry = state / part.decode() / "scripts/sync.py"
        if wrapper(entry) == current or (python and python.is_absolute() and wrapper(entry, python) == current):
            return entry
    return None


def atomic_wrapper(path, content, before):
    with tempfile.TemporaryDirectory(prefix=".tk-sync-", dir=path.parent) as folder:
        prepared = Path(folder) / path.name
        prepared.write_bytes(content)
        prepared.chmod(0o700)
        if read(path) != before:
            raise ValueError(f"확인 이후 명령이 바뀌었습니다. 다시 확인하세요. {path}")
        if before is None:
            os.link(prepared, path)
        else:
            os.replace(prepared, path)


def install(path, state, payload, *, apply, replace_sha256):
    current = read(path)
    entry = snapshot_entry(current, state)
    if current is not None and entry is None:
        digest = hashlib.sha256(current).hexdigest()
        if replace_sha256 != digest:
            raise ValueError(f"기존 명령의 출처를 확인해야 합니다. {path} (SHA-256 {digest})")
    elif replace_sha256 is not None:
        raise ValueError("승인한 기존 명령이 현재 대상과 일치하지 않습니다.")

    try:
        healthy = entry is not None and all(
            read(entry.parent / name) == content for name, content in payload.items()
        )
    except (OSError, ValueError):
        healthy = False
    python = Path(sys.executable).absolute()
    if healthy and current == wrapper(entry, python) and stat.S_IMODE(path.stat().st_mode) == 0o700:
        return "해시 일치 · 변경 없음", None
    action = "설치" if current is None else "재설치"
    if not apply:
        return action + " 예정", None

    backup = None
    if not healthy:
        snapshot = state / f"sync-{uuid4().hex}"
        snapshot.mkdir(mode=0o700)
        try:
            scripts = snapshot / "scripts"
            scripts.mkdir(mode=0o700)
            for name, content in payload.items():
                target = scripts / name
                target.write_bytes(content)
                if read(target) != content:
                    raise OSError(f"설치한 스크립트를 검증하지 못했습니다. {target}")
            entry = scripts / "sync.py"
            probe = subprocess.run([sys.executable, "-E", "-s", "-B", entry, "--help"],
                                   capture_output=True, text=True, timeout=15)
            if probe.returncode:
                raise ValueError(f"준비한 실행판의 --help 확인 실패 · {probe.stderr.strip()}")
        except (OSError, ValueError, subprocess.SubprocessError):
            shutil.rmtree(snapshot)
            raise
    if current is not None and wrapper(entry, python) != current:
        backup = Path(tempfile.mkdtemp(prefix="previous-", dir=state)) / "tk-sync"
        backup.write_bytes(current)
        backup.chmod(stat.S_IMODE(path.stat().st_mode) & 0o700)
    new_wrapper = wrapper(entry, python)
    atomic_wrapper(path, new_wrapper, current)
    if read(path) != new_wrapper or stat.S_IMODE(path.stat().st_mode) != 0o700:
        raise ValueError(f"설치 후 명령의 바이트나 실행 권한이 바뀌었습니다. {path}")
    return action + " 완료", backup


def main():
    parser = argparse.ArgumentParser(description="터미널용 tk-sync 명령을 확인하거나 설치·복구합니다.")
    parser.add_argument("--bin-dir", type=Path, default=Path.home() / ".local/bin")
    parser.add_argument("--apply", action="store_true", help="확인한 사용자 경로에 설치하거나 복구합니다.")
    parser.add_argument("--replace-sha256", help="출처를 확인한 기존 명령의 SHA-256")
    args = parser.parse_args()
    path = args.bin_dir / "tk-sync"
    state = Path.home() / ".config/tiger-kit/terminal"
    try:
        safe(args.bin_dir)
        safe(state)
        payload = {}
        for name in RUNTIME_FILES:
            source = Path(__file__).resolve().with_name(name)
            payload[name] = source.read_bytes()
            compile(payload[name], str(source), "exec")
        if args.apply:
            python_check = subprocess.run([sys.executable, "-E", "-s", "-B", "-c", "import yaml"],
                                          capture_output=True, timeout=15)
            if python_check.returncode:
                raise ValueError("이 Python에서 PyYAML을 읽을 수 없습니다. PyYAML이 있는 Python으로 다시 실행하세요.")
            install(path, state, payload, apply=False, replace_sha256=args.replace_sha256)
            state.mkdir(mode=0o700, parents=True, exist_ok=True)
            lock_path = safe(state / "install.lock")
            flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(lock_path, flags, 0o600), "w") as lock:
                lock_info = os.fstat(lock.fileno())
                if (not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid()
                        or not os.path.samestat(lock_info, lock_path.lstat())):
                    raise ValueError(f"안전한 설치 잠금을 확인할 수 없습니다. {lock_path}")
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ValueError("다른 터미널 명령 설치가 진행 중입니다. 끝나면 다시 시도하세요.") from None
                args.bin_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
                action, backup = install(path, state, payload, apply=True, replace_sha256=args.replace_sha256)
        else:
            action, backup = install(path, state, payload, apply=False, replace_sha256=args.replace_sha256)
        print(f"{action} · {path}")
        if backup:
            print(f"이전 명령 보관 · {backup}")
        path_dirs = [Path(part) for part in os.get_exec_path()]
        if args.bin_dir not in path_dirs:
            print(f"현재 PATH에 {args.bin_dir} 경로가 없습니다.")
        elif (found := shutil.which("tk-sync")) and Path(found) != path:
            print(f"PATH에서 먼저 찾은 명령 · {found}")
    except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as error:
        parser.exit(1, f"터미널 명령 준비 실패 · {error}\n")


if __name__ == "__main__":
    main()
