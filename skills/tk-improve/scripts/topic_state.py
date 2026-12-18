"""Locate the user-owned tk-improve topic shared by linked Git worktrees."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


def check_path(path: Path, directory: bool) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected_type(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError(f"안전하지 않은 상태 경로: {path}")
    return True


def key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def git(*args: str) -> str:
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args],
        env=env,
        stderr=subprocess.DEVNULL,
        text=True,
        timeout=15,
    ).rstrip("\n")


def git_path(option: str) -> Path:
    return Path(git("rev-parse", "--path-format=absolute", option)).resolve(strict=True)


def origin_key() -> str:
    try:
        return key(git("config", "--local", "--get-all", "remote.origin.url"))
    except subprocess.CalledProcessError as error:
        if error.returncode != 1:
            raise
        return ""


def resolve(topic: str) -> dict:
    if not topic or topic != topic.strip() or not topic.isprintable():
        return {"path": None, "registered": False, "has_ledger": False}
    git_path("--show-toplevel")
    repo = git_path("--git-common-dir")
    identity = repo.stat()
    root = Path.home().resolve(strict=True) / ".tigerkit"
    registry = root / "tk-improve"
    repository = registry / key(json.dumps([
        str(repo), identity.st_dev, identity.st_ino, getattr(identity, "st_birthtime", None), origin_key(),
    ]))
    path = repository / key(topic)
    for parent in (root, registry, repository, path):
        check_path(parent, directory=True)
    profile = check_path(path / "topic.md", directory=False)
    ledger = check_path(path / "ledger.md", directory=False)
    if ledger and not profile:
        raise ValueError(f"장부에 대응하는 주제 설정이 없습니다: {path}")
    if profile:
        anchor = repository / "repository.commit"
        if not check_path(anchor, directory=False):
            raise ValueError(f"등록한 저장소의 확인용 커밋이 없습니다: {anchor}")
        commit = anchor.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) or git("cat-file", "-t", commit) != "commit":
            raise ValueError(f"등록 당시 커밋과 현재 저장소를 대조할 수 없습니다: {anchor}")
    return {"path": str(path), "registered": profile, "has_ledger": ledger}


def read_lock(path: Path):
    if not check_path(path, directory=False):
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(
        isinstance(data.get(field), str) and data[field] for field in ("owner", "topic", "worktree")
    ):
        raise ValueError(f"잠금 소유 정보를 읽을 수 없습니다: {path}")
    return data


def change_lock(topic: str, state: dict, delivery: bool, claim, release, recover=None) -> dict:
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 잠금을 사용할 수 있습니다.")
    topic_path = Path(state["path"])
    parent = topic_path.parent if delivery else topic_path
    lock = parent / (".delivery.lock" if delivery else ".run.lock")
    folder = os.open(topic_path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX)
        current = read_lock(lock)
        if claim is not None:
            if not claim.strip() or not claim.isprintable():
                raise ValueError("호스트가 확인할 수 있는 실행 ID를 입력하세요.")
            if recover is not None:
                if current is None or current["owner"] != recover or current["topic"] != topic or recover == claim:
                    raise ValueError("복구할 잠금의 주제와 이전 실행 ID를 다시 확인하세요.")
            elif current is not None:
                raise ValueError(f"이미 잠겨 있습니다. --inspect로 실행을 확인하세요: {lock}")
            entry = {
                "owner": claim,
                "topic": topic,
                "worktree": current["worktree"] if current else str(git_path("--show-toplevel")),
            }
            if delivery:
                run = read_lock(topic_path / ".run.lock")
                if run is None or run["owner"] != claim or run["topic"] != topic:
                    raise ValueError("같은 실행이 보유한 주제 잠금이 필요합니다.")
                entry = run
            with tempfile.TemporaryDirectory(dir=parent) as staging:
                pending = Path(staging) / "owner"
                pending.touch(mode=0o600)
                pending.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
                os.replace(pending, lock)
            current = entry
        if release is not None:
            if current is None or current["owner"] != release or current["topic"] != topic:
                raise ValueError("현재 잠금과 해제할 주제·실행 ID가 일치해야 합니다.")
            if not delivery:
                delivery_owner = read_lock(parent.parent / ".delivery.lock")
                if delivery_owner is not None and delivery_owner["topic"] == topic:
                    raise ValueError("반영 잠금을 먼저 해제하세요.")
            lock.unlink()
            current = None
        return {"path": str(lock), "lock": current}
    finally:
        os.close(folder)


def write_ledger(topic: str, state: dict, owner: str, data: bytes) -> dict:
    # Mechanical part of 「반영과 회차 기록」: only the run holding .run.lock replaces ledger.md.
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 장부를 쓸 수 있습니다.")
    if not data.strip():
        raise ValueError("빈 장부는 쓰지 않습니다.")
    data.decode("utf-8")
    topic_path = Path(state["path"])
    ledger = topic_path / "ledger.md"
    folder = os.open(topic_path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX)
        run = read_lock(topic_path / ".run.lock")
        if run is None or run["owner"] != owner or run["topic"] != topic:
            raise ValueError("이 실행 ID가 보유한 주제 잠금이 필요합니다.")
        check_path(ledger, directory=False)
        handle, pending = tempfile.mkstemp(prefix=".ledger-", dir=topic_path)
        try:
            with os.fdopen(handle, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(pending, ledger)
        finally:
            Path(pending).unlink(missing_ok=True)
        if ledger.read_bytes() != data:
            raise ValueError(f"쓴 장부를 다시 읽은 내용이 다릅니다: {ledger}")
        return {"path": str(ledger), "sha256": hashlib.sha256(data).hexdigest()}
    finally:
        os.close(folder)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", help="등록한 주제 전체")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--claim", metavar="RUN_ID")
    actions.add_argument("--release", metavar="RUN_ID")
    actions.add_argument("--inspect", action="store_true")
    actions.add_argument("--write-ledger", metavar="RUN_ID", help="표준 입력의 장부 전체로 ledger.md를 원자적으로 교체")
    parser.add_argument("--delivery", action="store_true")
    parser.add_argument("--recover", metavar="PREVIOUS_RUN_ID")
    args = parser.parse_args()
    if args.recover is not None and args.claim is None:
        parser.error("--recover에는 새 실행의 --claim이 필요합니다.")
    try:
        result = resolve(args.topic)
        if args.write_ledger is not None:
            if args.delivery or args.recover is not None:
                parser.error("--write-ledger는 다른 옵션과 함께 쓰지 않습니다.")
            result = write_ledger(args.topic, result, args.write_ledger, sys.stdin.buffer.read())
        elif args.claim is not None or args.release is not None or args.inspect:
            result = change_lock(args.topic, result, args.delivery, args.claim, args.release, args.recover)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"tk-improve: {error}\n")


if __name__ == "__main__":
    main()
