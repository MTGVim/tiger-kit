"""Preview and back up an optional shell alias before applying it."""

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

BEGIN = b"# BEGIN TigerKit tk-sync alias\n"
END = b"# END TigerKit tk-sync alias\n"


def alias_lines(launcher, command_name):
    argv = ["bash", str(launcher)] if launcher.suffix == ".sh" else [sys.executable, "-B", str(launcher), "--pretty"]
    command = shlex.join(argv)
    names = ("tk-update", "tk-sync") if command_name == "tk-update" else ("tk-sync",)
    return "\n".join(f"alias {name}={shlex.quote(command)}" for name in names)


def user_path(path):
    home = Path.home().resolve()
    if not path.is_absolute() or ".." in path.parts or not path.is_relative_to(home):
        raise ValueError("셸 설정과 실행 파일은 사용자 홈 아래의 절대 경로를 사용하세요.")
    for component in (path, *path.parents):
        if component.is_symlink():
            raise ValueError(f"심볼릭 링크의 실제 대상 경로를 지정하세요. {component}")
        if not component.exists():
            continue
        info = component.stat()
        if info.st_uid not in (0, os.getuid()) or (info.st_mode & 0o022 and component.is_relative_to(home)):
            raise ValueError(f"파일의 소유권 또는 쓰기 권한을 확인할 수 없습니다. {component}")
    return path


def existing(path):
    user_path(path)
    if not path.exists():
        return None, 0o600
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
        raise ValueError(f"사용자 소유 일반 파일을 지정하세요. {path}")
    return path.read_bytes(), stat.S_IMODE(info.st_mode)


def plan(rc, launcher, shell, command_name):
    before, mode = existing(rc)
    runner, _ = existing(launcher)
    if runner is None:
        raise ValueError(f"설치되어 있는 tk-sync 실행 파일을 지정하세요. {launcher}")
    content = BEGIN + (alias_lines(launcher, command_name) + "\n").encode() + END
    data = before or b""
    matches = tuple(re.finditer(rb"(?m)^" + re.escape(BEGIN) + rb".*?^" + re.escape(END), data, re.S))
    if data.count(BEGIN) != len(matches) or data.count(END) != len(matches) or len(matches) > 1:
        raise ValueError("기존 TigerKit alias 관리 구역을 확인할 수 없습니다.")
    if matches:
        region = matches[0]
        proposed = data[:region.start()] + content + data[region.end():]
    else:
        proposed = (data if not data or data.endswith(b"\n") else data + b"\n") + content
    h = hashlib.sha256()
    for value in (os.fsencode(rc), shell.encode(), str(mode).encode(), bytes([before is not None]), data, proposed, hashlib.sha256(runner).digest()):
        h.update(len(value).to_bytes(8, "big"))
        h.update(value)
    return before, mode, proposed, h.hexdigest()


def install(args):
    rc = user_path(args.rc)
    launcher = user_path(args.launcher)
    expected = {"tk-sync": {"sync.py"}, "tk-update": {"tk-update.sh", "update.py"}}[args.command]
    if not launcher.is_file() or launcher.name not in expected:
        raise ValueError(f"설치되어 있는 tk-sync 실행 파일을 지정하세요. {launcher}")
    before, mode, proposed, approval = plan(rc, launcher, args.shell, args.command)
    if not args.apply:
        print(f"대상 {rc}\n{alias_lines(launcher, args.command)}\n"
              f"기존 파일 {'백업 후 변경' if before is not None else '없음'}\n승인 지문 {approval}")
        return
    if args.apply != approval:
        raise ValueError("셸 설정 또는 alias 계획이 바뀌었습니다. 다시 미리보세요.")
    if before == proposed:
        print(f"이미 설정됨 {rc}")
        return
    shell = shutil.which(args.shell)
    if not shell:
        raise ValueError(f"셸 구문 검사 도구를 찾을 수 없습니다. {args.shell}")
    lock_path = user_path(rc.with_name(f".{rc.name}.tigerkit-alias.lock"))
    with os.fdopen(os.open(lock_path, os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_WRONLY, 0o600), "wb") as lock:
        info = os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise ValueError("셸 설정 잠금 파일을 확인할 수 없습니다.")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if plan(rc, launcher, args.shell, args.command) != (before, mode, proposed, approval):
            raise ValueError("셸 설정이 미리보기 이후 바뀌었습니다. 다시 미리보세요.")
        with tempfile.NamedTemporaryFile(dir=rc.parent, prefix=f".{rc.name}.tk-sync-", delete=False) as staged:
            path = Path(staged.name)
            try:
                staged.write(proposed)
                staged.flush()
                os.fsync(staged.fileno())
                args_check = [shell, "-f", "-n"] if args.shell == "zsh" else [shell, "--noprofile", "--norc", "-n"]
                env = {"HOME": str(Path.home()), "PATH": os.defpath}
                if subprocess.run([*args_check, str(path)], env=env, capture_output=True, timeout=15).returncode:
                    raise ValueError("셸 설정 구문 검사를 통과하지 못했습니다.")
                if before is not None:
                    backup_dir = Path(tempfile.mkdtemp(dir=rc.parent, prefix=".tigerkit-alias-backup-"))
                    backup = backup_dir / rc.name
                    with backup.open("xb") as stream:
                        backup.chmod(0o600)
                        stream.write(before)
                        stream.flush()
                        os.fsync(stream.fileno())
                    if backup.read_bytes() != before:
                        raise ValueError("셸 설정 백업이 원본과 다릅니다.")
                    with (backup_dir / "mode").open("x") as stream:
                        print(f"{mode:04o}", file=stream)
                    print(f"백업 {backup}", flush=True)
                if plan(rc, launcher, args.shell, args.command) != (before, mode, proposed, approval):
                    raise ValueError("백업 중 셸 설정 또는 실행 파일이 바뀌었습니다. 다시 미리보세요.")
                path.chmod(mode)
                path.replace(rc)
            finally:
                path.unlink(missing_ok=True)
    print(f"alias 적용 {rc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shell", choices=("bash", "zsh"), required=True)
    parser.add_argument("--rc", type=Path, required=True)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--command", choices=("tk-sync", "tk-update"), default="tk-sync")
    parser.add_argument("--apply", metavar="APPROVAL")
    try:
        install(parser.parse_args())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"alias 설정 실패: {error}\n")


if __name__ == "__main__":
    main()
