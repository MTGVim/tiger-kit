#!/usr/bin/env python3
"""앱 로그인 토큰을 보호된 입력으로 저장하고, 남은 시간을 알려 주고, 브라우저 세션에 넣습니다.

  save    호스트가 준 파일의 값을 <state-root>/secret-input/tk-browser-verify-<run-id>/input.json(0600)에
          저장합니다. 다른 필드는 그대로 두고, 만료된 JWT는 저장하지 않습니다.
  status  필드마다 valid(남은 분), expired, unknown(만료를 알 수 없음), missing을 출력합니다.
          expired나 missing이 있으면 1로 끝납니다.
  load    쿠키와 localStorage 상태 파일을 만들어 playwright-cli state-load로 넣고 바로 지웁니다.
          세션을 연 폴더에서 실행합니다. state-load는 그 세션의 기존 쿠키와 localStorage를 비웁니다.
          넣은 뒤 페이지를 열어 로그인된 상태인지 따로 확인합니다.

값은 인자로 받지 않고 출력하지 않습니다. JWT의 만료 시각은 읽기만 하며 서명은 검증하지 않습니다.
"""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit

SKILLS = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(SKILLS / "tk-ask-repo/scripts"), str(SKILLS / "tk-wizard/scripts")]
import input_check
import worktree_state


class AuthError(Exception):
    """Its message is printed, so it never carries a value, a file excerpt or an argument."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # The default message repeats the arguments, which may hold a token pasted by mistake.
        self.exit(2, "app_auth: 인자가 맞지 않습니다. --help를 확인합니다\n")


def pairs(items, option):
    found = {}
    for item in items:
        name, separator, value = item.partition("=")
        if not separator or not value or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:@/-]{0,127}", name) or name in found:
            raise AuthError(f"{option}는 이름=값 형식이며 이름을 한 번씩만 씁니다")
        found[name] = value
    return found


def read_file(path, *, secret, label):
    try:
        raw, problems = input_check.read_checked(path, secret)
    except ValueError:
        problems = ["bad path"]
    if problems or len(raw) > input_check.MAX_BYTES:
        raise AuthError(f"{label}을 안전하게 읽지 못했습니다: {', '.join(problems) or 'larger than 1 MiB'}")
    return raw


def read_input(path):
    try:
        data = json.loads(read_file(path, secret=True, label="저장한 입력").decode("utf-8-sig"),
                          object_pairs_hook=input_check.reject_duplicates)
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        raise AuthError("저장한 입력이 중복 키 없는 JSON 객체가 아닙니다")
    return data


def state(value):
    """Describe a value's lifetime without the value."""
    if not isinstance(value, str) or not value.strip():
        return {"state": "missing"}
    try:
        payload = value.strip().removeprefix("Bearer ").split(".")[1]
        expires = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))["exp"]
        left = math.floor((expires - time.time()) / 60)
    except (ValueError, LookupError, TypeError, OverflowError, RecursionError):
        return {"state": "unknown"}
    return {"state": "valid", "minutes_left": left} if expires > time.time() else {"state": "expired"}


def save(args):
    values = {}
    for name, source in pairs(args.field, "--field").items():
        try:
            values[name] = read_file(source, secret=False, label=f"{name} 파일").decode("utf-8-sig").strip()
        except UnicodeDecodeError:
            raise AuthError(f"{name} 파일이 UTF-8이 아닙니다") from None
    states = {name: state(value) for name, value in values.items()}
    unusable = [name for name, found in states.items() if found["state"] in ("missing", "expired")]
    if unusable:
        raise AuthError(f"비어 있거나 만료되어 저장하지 않았습니다: {', '.join(unusable)}")
    prepared = subprocess.run([sys.executable, worktree_state.__file__, "secret-dir", "--repo", str(args.repo),
                               "--run-id", args.name], capture_output=True, text=True)
    if prepared.returncode:
        raise AuthError(prepared.stderr.strip())
    path = Path(prepared.stdout.removesuffix("\n")) / "input.json"
    with worktree_state.exclusive(path.parents[2] / worktree_state.WRITER_LOCK):
        current = read_input(path) if worktree_state.info(path) is not None else {}
        worktree_state.write_json(path, {**current, **values})
    return {"path": str(path), "fields": states}


def stored(args):
    root = worktree_state.prepared_root(args.repo, "secret-input")
    directory = root / "secret-input" / args.name
    if not all(worktree_state.checked_directory(path) for path in (directory.parent, directory)):
        raise AuthError("이 실행 ID로 저장한 입력이 없습니다")
    return root, directory, read_input(directory / "input.json")


def status(args):
    if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}", name) for name in args.field):
        raise AuthError("--field에는 필드 이름만 씁니다")
    _, _, data = stored(args)
    return {"fields": {name: state(data.get(name)) for name in args.field}}


def load(args):
    origin = urlsplit(args.origin)
    if origin.scheme not in ("http", "https") or not origin.hostname or origin.path or origin.query or "@" in origin.netloc:
        raise AuthError("--origin은 http://localhost:3000처럼 경로 없는 주소여야 합니다")
    cookies, items = pairs(args.cookie, "--cookie"), pairs(args.local_storage, "--local-storage")
    used = [*cookies.values(), *items.values()]
    if not used:
        raise AuthError("--cookie나 --local-storage가 하나 이상 필요합니다")
    root = worktree_state.prepared_root(args.repo, "secret-input")
    with worktree_state.exclusive(root / worktree_state.WRITER_LOCK):
        _, directory, data = stored(args)
        states = {name: state(data.get(name)) for name in used if name in data}
        if len(states) < len(set(used)) or any(found["state"] in ("missing", "expired") for found in states.values()):
            raise AuthError("쓸 필드가 비어 있거나 만료되었습니다. status로 확인합니다")
        document = {
            "cookies": [{"name": name, "value": data[field], "domain": origin.hostname, "path": "/", "expires": -1,
                         "httpOnly": False, "secure": origin.scheme == "https", "sameSite": "Lax"}
                        for name, field in cookies.items()],
            "origins": [{"origin": args.origin, "localStorage": [
                {"name": name, "value": data[field]} for name, field in items.items()]}] if items else [],
        }
        path = directory / "state.json"
        path.unlink(missing_ok=True)  # left by a killed run
        try:
            with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
                json.dump(document, handle)
            done = subprocess.run(["playwright-cli", f"-s={args.session}", "state-load", str(path)],
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        finally:
            path.unlink(missing_ok=True)
    if done.returncode:
        # Its parser errors quote the file, so only a known reason is passed on.
        closed = "is not open" in done.stdout + done.stderr
        raise AuthError("이 폴더에서 연 세션이 없습니다" if closed else f"state-load 실패(종료 코드 {done.returncode})")
    return {"loaded": True, "fields": states}


def main():
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for handler in (save, status, load):
        sub = commands.add_parser(handler.__name__)
        sub.add_argument("--repo", type=Path, required=True, help="worktree 절대 경로")
        sub.add_argument("--run-id", required=True, help="이번 검증 실행 ID")
        sub.set_defaults(handler=handler)
        if handler is save:
            sub.add_argument("--field", action="append", required=True, metavar="필드=파일", help="호스트가 준 파일의 경로. 반복 가능")
        elif handler is status:
            sub.add_argument("--field", action="append", metavar="필드", help="확인할 필드. 기본값 token, 반복 가능")
        else:
            sub.add_argument("--session", required=True, help="playwright-cli 세션 이름")
            sub.add_argument("--origin", required=True, help="앱 주소. 예: http://localhost:3000")
            sub.add_argument("--cookie", action="append", default=[], metavar="쿠키이름=필드", help="반복 가능")
            sub.add_argument("--local-storage", action="append", default=[], metavar="키=필드", help="반복 가능")
    args = parser.parse_args()
    args.name = f"tk-browser-verify-{args.run_id}"
    if args.command == "status":
        args.field = args.field or ["token"]
    # Unwind on these signals too, so that load removes the state file.
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), lambda number, frame: sys.exit(128 + number))
    try:
        result = args.handler(args)
    except (AuthError, worktree_state.StateError) as error:
        parser.exit(1, f"app_auth: {error}\n")
    except Exception as error:  # a traceback or an unexpected message could quote a value
        parser.exit(1, f"app_auth: 예상하지 못한 오류({type(error).__name__})\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(any(found["state"] in ("missing", "expired") for found in result["fields"].values()))


if __name__ == "__main__":
    sys.exit(main())
