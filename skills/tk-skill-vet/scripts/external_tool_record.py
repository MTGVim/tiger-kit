"""Record independently verified external tool installations."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.parse import urlsplit


def read(path):
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), encoding="utf-8") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
                raise ValueError(f"기록 파일의 소유권을 확인할 수 없습니다. {path}")
            records = json.load(stream)
    except FileNotFoundError:
        return {}
    if not isinstance(records, dict) or not all(isinstance(row, dict) for row in records.values()):
        raise ValueError(f"기록 파일의 형식을 확인할 수 없습니다. {path}")
    return records


def save(path, tool, data):
    state = path.parent
    if state.resolve() != state:
        raise ValueError(f"실제 기록 디렉터리를 사용하세요. {state}")
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = state.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError(f"기록 디렉터리의 쓰기 권한을 확인할 수 없습니다. {state}")
    lock = path.with_suffix(".lock")
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_NOFOLLOW | os.O_WRONLY, 0o600), "wb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise ValueError(f"잠금 파일의 소유권을 확인할 수 없습니다. {lock}")
        fcntl.flock(handle, fcntl.LOCK_EX)
        records = read(path)
        if records.get(tool) == data:
            return
        records[tool] = data
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=state, delete=False) as stream:
            staged = Path(stream.name)
            try:
                json.dump(records, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
                staged.replace(path)
            finally:
                staged.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", default=Path.home() / ".config/tiger-kit/external-tools.json", type=Path)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    put = actions.add_parser("put")
    put.add_argument("--tool", required=True)
    put.add_argument("--method", required=True)
    put.add_argument("--source", required=True)
    put.add_argument("--version", required=True, help="verified installed version or revision")
    put.add_argument("--sha", help="verified tree or content digest, when available")
    put.add_argument("--path", type=Path, required=True)
    args = parser.parse_args()
    try:
        if not args.record.is_absolute() or args.record.parent.resolve() != args.record.parent:
            raise ValueError("기록 파일에 실제 절대 경로를 사용하세요.")
        if args.action == "list":
            print(json.dumps(read(args.record), ensure_ascii=False, indent=2))
        else:
            url = urlsplit(args.source)
            if (url.scheme != "https" or not url.hostname or url.username or url.password or
                    url.query or url.fragment or not args.path.is_absolute() or
                    not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", args.tool) or
                    (args.sha and not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", args.sha))):
                raise ValueError("인증 정보가 없는 HTTPS 출처, 실제 설치 경로와 검증한 지문을 사용하세요.")
            data = {"method": args.method, "source": args.source, "version": args.version,
                    "path": str(args.path.resolve(strict=True))}
            if args.sha:
                data["sha"] = args.sha
            save(args.record, args.tool, data)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
