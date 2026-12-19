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
from datetime import datetime, timedelta, timezone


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


def patch_ledger(text: str, patch: str) -> str:
    # Line edits for ledger.md so a run need not regenerate the whole file:
    #   "- 라벨: 내용" replaces the one "- 라벨:" line (appends it if absent),
    #   "+ 라벨: 항목" appends ", 항목" to that one line, "! 라벨" deletes it.
    lines = text.splitlines(True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    ops = [raw for raw in patch.splitlines() if raw.strip()]
    if not ops:
        raise ValueError("장부 변경이 비었습니다.")
    for raw in ops:
        op, _, rest = raw.partition(" ")
        label = rest.partition(":")[0].strip() if op != "!" else rest.strip()
        value = rest.partition(":")[2].strip()
        if op not in ("-", "+", "!") or not label or (op != "!" and (":" not in rest or not value)):
            raise ValueError(f"장부 변경 줄을 해석할 수 없습니다: {raw}")
        hits = [i for i, line in enumerate(lines) if line.startswith(f"- {label}:")]
        if len(hits) > 1:
            raise ValueError(f"라벨이 여러 줄에 있습니다: {label}")
        if op == "-":
            if hits and label.startswith("유효 채택 SHA"):
                raise ValueError("채택 SHA 줄은 교체하지 않습니다. `+`로 항목을 더하세요.")
            if hits:
                lines[hits[0]] = f"- {label}: {value}\n"
            else:
                lines.append(f"- {label}: {value}\n")
        elif not hits:
            raise ValueError(f"장부에 라벨이 없습니다: {label}")
        elif op == "!":
            del lines[hits[0]]
        else:
            line = lines[hits[0]].rstrip()
            end = "." if line.endswith(".") and not line.endswith("..") else ""
            line = line.removesuffix(end)
            sep = ", " if not line.endswith(":") else " "
            lines[hits[0]] = f"{line}{sep}{value.removesuffix('.') if end else value}{end}\n"
    return "".join(lines)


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


def round_start(topic: str, state: dict, owner: str, body: str) -> dict:
    # Mechanical part of 「반영과 회차 기록」: fixed round facts come from the lock and Git, not hand-typed.
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 회차를 시작할 수 있습니다.")
    if not body.strip():
        raise ValueError("표준 입력에 시험 순서와 근거를 적으세요.")
    run = read_lock(Path(state["path"]) / ".run.lock")
    if run is None or run["owner"] != owner or run["topic"] != topic:
        raise ValueError("이 실행 ID가 보유한 주제 잠금이 필요합니다.")
    worktree = run["worktree"]
    if worktree != str(git_path("--show-toplevel")):
        raise ValueError(f"잠금의 실행 worktree에서 실행하세요(복구·재개한 잠금은 쓰지 않습니다): {worktree}")
    if git("-C", worktree, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError(f"실행 worktree가 깨끗하지 않아 기준 SHA를 확정할 수 없습니다: {worktree}")
    head = git("-C", worktree, "rev-parse", "HEAD")
    branch = git("-C", worktree, "branch", "--show-current") or "(detached)"
    stamp = owner.rsplit("-", 1)[-1]
    round_id = stamp if re.fullmatch(r"\d{8}T\d{6}", stamp, re.ASCII) else datetime.now().strftime("%Y%m%dT%H%M%S")
    ledger_path = Path(state["path"]) / "ledger.md"
    ledger = ledger_path.read_text(encoding="utf-8") if check_path(ledger_path, directory=False) else ""
    if any(line.startswith("- 진행 중 회차:") for line in ledger.splitlines()):
        raise ValueError("장부에 끝나지 않은 진행 중 회차가 있습니다. 먼저 확인하고 복구하세요.")
    target = "".join(line + "\n" for line in (Path(state["path"]) / "topic.md").read_text(encoding="utf-8")
                     .splitlines() if line.startswith("- 대상:"))
    if not target:
        raise ValueError("topic.md에 「- 대상:」 줄이 없습니다.")
    text = (
        f"# 회차 {round_id} 시작\n\n- 실행 ID: {owner}\n- 주제: {topic}\n{target}"
        f"- 호출·실행 worktree: {worktree} (브랜치 {branch})\n- 최초 기준 SHA: {head}\n"
        f"{body.rstrip()}\n"
    )
    worktree_state(["create", "--repo", worktree, "--scope", "evidence"])
    record = json.loads(worktree_state(
        ["state-write", "--repo", worktree, "--path", f"evidence/tk-improve/{round_id}/start.md"], text))
    patch = f"- 진행 중 회차: {round_id} (실행 {owner}), 실행 worktree {worktree}, 시작 {record['path']}\n"
    write_ledger(topic, state, owner, patch_ledger(ledger, patch).encode("utf-8"))
    return {"round": round_id, "start": record["path"], "sha256": record["sha256"], "base": head,
            "branch": branch, "worktree": worktree}


def worktree_state(args: list, data=None) -> str:
    helper = Path(__file__).resolve().parents[2] / "tk-ask-repo" / "scripts" / "worktree_state.py"
    done = subprocess.run([sys.executable, str(helper), *args], input=data, capture_output=True, text=True,
                          timeout=60)
    if done.returncode:
        raise ValueError(f"worktree_state.py {args[0]} 실패: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def round_end(topic: str, state: dict, owner: str, body: str) -> dict:
    # Mirror of round_start: write the round result.md and close the ledger's 진행 중 회차 from lock/Git facts.
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 회차를 끝낼 수 있습니다.")
    if not body.strip():
        raise ValueError("표준 입력에 회차 결과를 적으세요.")
    run = read_lock(Path(state["path"]) / ".run.lock")
    if run is None or run["owner"] != owner or run["topic"] != topic:
        raise ValueError("이 실행 ID가 보유한 주제 잠금이 필요합니다.")
    worktree = run["worktree"]
    if worktree != str(git_path("--show-toplevel")):
        raise ValueError(f"잠금의 실행 worktree에서 실행하세요: {worktree}")
    if git("-C", worktree, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError(f"실행 worktree가 깨끗하지 않아 마지막 HEAD를 확정할 수 없습니다: {worktree}")
    ledger = (Path(state["path"]) / "ledger.md").read_text(encoding="utf-8")
    open_rounds = [line for line in ledger.splitlines() if line.startswith("- 진행 중 회차:")]
    match = re.fullmatch(r"- 진행 중 회차: (\d{8}T\d{6}) \(실행 (.+)\), 실행 worktree (.+), 시작 (.+)",
                         open_rounds[0], re.ASCII) if len(open_rounds) == 1 else None
    if not match or match[2] != owner or match[3] != worktree:
        raise ValueError("장부에 이 실행·worktree의 진행 중 회차 줄이 하나 있어야 합니다.")
    round_id, start = match[1], Path(match[4])
    if start != Path(worktree) / ".tigerkit" / "evidence" / "tk-improve" / round_id / "start.md":
        raise ValueError(f"진행 중 회차의 start.md 경로가 이 회차의 기록 위치가 아닙니다: {start}")
    base = [line.split(":", 1)[1].strip() for line in start.read_text(encoding="utf-8").splitlines()
            if line.startswith("- 최초 기준 SHA:")]
    if len(base) != 1:
        raise ValueError(f"start.md에서 최초 기준 SHA를 읽을 수 없습니다: {start}")
    head = git("-C", worktree, "rev-parse", "HEAD")
    branch = git("-C", worktree, "branch", "--show-current") or "(detached)"
    previous = [line.split(":", 1)[1].strip().split(" (", 1)[0] for line in ledger.splitlines()
                if line.startswith("- 결과 파일:")]
    tail = f" (이전: {previous[0]}; 그 이전은 해당 결과 파일과 git log 참조)" if len(previous) == 1 else ""

    def patch(result_path: str) -> str:
        return (
            f"- 마지막 회차: {owner}(회차 {round_id}), 실행 worktree {worktree} "
            f"(브랜치 {branch}, 기준 {base[0][:8]}, HEAD {head})\n"
            f"- 결과 파일: {result_path}{tail}\n! 진행 중 회차\n"
        )

    patch_ledger(ledger, patch("-"))  # fail before result.md exists if the ledger cannot take the patch
    record = json.loads(worktree_state(
        ["state-write", "--repo", worktree, "--path", f"evidence/tk-improve/{round_id}/result.md"], body.rstrip() + "\n"))
    write_ledger(topic, state, owner, patch_ledger(ledger, patch(record["path"])).encode("utf-8"))
    return {"round": round_id, "result": record["path"], "sha256": record["sha256"], "base": base[0], "head": head}


def source_check(topic: str, state: dict, data: bytes, tolerance: int, project) -> dict:
    # Mechanical part of 「등록과 조회」 예약 출처 대조. Exit 1 unless every check passes.
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 예약 출처를 대조할 수 있습니다.")
    lines = (Path(state["path"]) / "topic.md").read_text(encoding="utf-8").splitlines()
    ids = [i for line in lines if line.startswith("- 예약:") for i in re.findall(r"scheduled-task:[0-9a-f-]{36}", line)]
    result = {"source": "mismatch", "task_id": ids[0] if len(set(ids)) == 1 else None, "problems": []}
    problems = result["problems"]
    if result["task_id"] is None:
        problems.append("topic.md의 「- 예약:」 줄에 예약 식별자가 정확히 하나 있어야 합니다.")
        return result
    try:
        tasks = json.loads(data or b"null")["tasks"]
        task = next(t for t in tasks if t.get("scheduledTaskId") == result["task_id"])
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        problems.append(f"표준 입력에 {result['task_id']}의 list_scheduled_tasks 결과가 없습니다.")
        return result
    if task.get("prompt") != f"tk-improve {topic}":
        problems.append("예약 프롬프트가 현재 주제 호출과 다릅니다.")
    if not project or task.get("projectId") != project:
        problems.append("예약 프로젝트가 --project-id로 넘긴 현재 프로젝트와 다릅니다.")
    if task.get("enabled") is not True:
        problems.append("예약이 비활성 상태입니다.")
    try:
        schedule = task.get("schedule") or {}
        if task.get("lastRunAt"):
            started = datetime.fromisoformat(task["lastRunAt"].replace("Z", "+00:00"))
        elif schedule.get("type") == "interval" and int(schedule["everyMs"]) > 0:
            started = datetime.fromisoformat(task["nextRunAt"].replace("Z", "+00:00")) - timedelta(
                milliseconds=int(schedule["everyMs"]))
        else:
            raise ValueError
        if started.tzinfo is None:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        problems.append("lastRunAt이나 nextRunAt·everyMs로 이번 실행 시각을 구할 수 없습니다.")
        return result
    created = datetime.fromtimestamp(getattr(git_path("--git-dir").stat(), "st_birthtime", 0), timezone.utc)
    if created.timestamp() == 0:
        problems.append("이 파일시스템에서 worktree 생성 시각을 읽을 수 없습니다.")
        return result
    delta = round((created - started).total_seconds())
    result.update(project_id=task.get("projectId"), expected_start=started.astimezone().isoformat(timespec="seconds"),
                  worktree_created=created.astimezone().isoformat(timespec="seconds"), delta_seconds=delta)
    if abs(delta) > tolerance:
        # A thread-bound schedule reuses its worktree; inside that thread the agent session started by this run
        # is the anchor instead.
        bound = task.get("boundThreadId")
        session = session_start(created) if bound and os.environ.get("T3CODE_THREAD_ID") == bound else None
        if session is not None:
            result.update(session_process=session[1], session_started=session[0].isoformat(timespec="seconds"),
                          session_delta_seconds=round((session[0] - started).total_seconds()))
        if session is None or abs(result["session_delta_seconds"]) > tolerance:
            problems.append(f"worktree 생성 시각이 예약 실행 시각과 {delta}초 차이 납니다(허용 {tolerance}초). "
                            "예약에 묶인 스레드 안에서 이 worktree 생성 뒤 시작한 가장 오래된 상위 프로세스도 맞지 않습니다.")
    if not problems:
        result["source"] = "scheduled"
    return result


def session_start(after: datetime):
    """(start, command) of the oldest ancestor process started at or after `after` (the agent session), or None."""
    try:
        table = subprocess.check_output(["ps", "-A", "-o", "pid=,ppid=,lstart=,comm="], text=True, timeout=15,
                                        env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return None
    procs = {}
    for row in table.splitlines():
        try:
            pid, ppid, *fields = row.split(None, 7)  # lstart is five fields; comm may contain spaces
            start = datetime.strptime(" ".join(fields[:5]), "%a %b %d %H:%M:%S %Y").astimezone()
            procs[int(pid)] = (int(ppid), start, " ".join(fields[5:]))
        except ValueError:
            continue
    found, pid, seen = None, os.getppid(), set()
    while pid in procs and pid not in seen and pid > 1:
        seen.add(pid)
        ppid, start, command = procs[pid]
        if start >= after.replace(microsecond=0):
            found = (start, Path(command).name)
        pid = ppid
    return found


def adopted_check(state: dict, base: str) -> dict:
    # Mechanical part of 「시작할 때」 2단계와 「직전 채택본 확인」. Exit 1 unless every adoption is live in base.
    if not state["has_ledger"]:
        raise ValueError("장부가 있는 등록 주제에서만 채택 SHA를 대조할 수 있습니다.")
    lines = (Path(state["path"]) / "ledger.md").read_text(encoding="utf-8").splitlines()
    # ASCII boundaries so a Korean particle right after a SHA still ends it.
    tokens = [t for line in lines if line.startswith("- 유효 채택 SHA")
              for t in re.findall(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])", line[len("- 유효 채택 SHA"):])]
    base_sha = git("rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}")
    reverted_by = {}
    for entry in git("log", "-z", "--format=%H%n%B", base_sha).split("\0"):
        head, _, body = entry.partition("\n")
        for target in re.findall(r"This reverts commit ([0-9a-f]{40})", body):
            reverted_by.setdefault(target, []).append(head)

    def live_revert(sha, seen=()):
        # A revert that was itself reverted (reapplied) no longer counts.
        for revert in reverted_by.get(sha, []):
            if revert not in seen and not live_revert(revert, (*seen, sha)):
                return revert
        return None
    result = {"base": base_sha, "last_adopted": None, "keep_base": False, "problems": []}
    problems, checked = result["problems"], []
    if not tokens:
        problems.append("ledger.md의 「- 유효 채택 SHA」 줄에서 커밋을 찾지 못했습니다.")
    for token in tokens:
        try:
            sha = git("rev-parse", "--verify", "--end-of-options", f"{token}^{{commit}}")
        except subprocess.CalledProcessError:
            if not token.isdigit():  # an unresolved digit-only token is a date like 20261219, not a SHA
                problems.append(f"{token}: 커밋을 찾을 수 없습니다.")
            continue
        try:
            git("merge-base", "--is-ancestor", sha, base_sha)
            item = {"sha": sha, "in_base": True}
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
            item = {"sha": sha, "in_base": False}
        if not item["in_base"]:
            # "-" means an equivalent patch is already in base.
            limit = [f"{sha}^"] if len(git("rev-list", "--parents", "-n", "1", sha).split()) > 1 else []
            item["equivalent"] = git("cherry", base_sha, sha, *limit).startswith("-")
            if not item["equivalent"]:
                problems.append(f"{token}: 기준에 없습니다(통합 필요).")
        revert = live_revert(sha)
        if revert:
            item["reverted_by"] = revert
            problems.append(f"{token}: {revert[:8]}에서 철회됐습니다.")
        checked.append(item)
    if checked:
        result["last_adopted"] = checked[-1]["sha"]
        result["keep_base"] = checked[-1]["in_base"] or checked[-1].get("equivalent", False)
    result["checked"] = len(checked)
    # Only adoptions outside base or reverted are listed; problems says why.
    result["attention"] = [i for i in checked if not i["in_base"] or "reverted_by" in i]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", help="등록한 주제 전체")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--claim", metavar="RUN_ID")
    actions.add_argument("--release", metavar="RUN_ID")
    actions.add_argument("--inspect", action="store_true")
    actions.add_argument("--write-ledger", metavar="RUN_ID", help="표준 입력의 장부 전체로 ledger.md를 원자적으로 교체")
    actions.add_argument("--patch-ledger", metavar="RUN_ID",
                         help="표준 입력의 줄 변경(- 교체, + 항목 추가, ! 삭제)을 ledger.md에 적용해 원자적으로 교체")
    actions.add_argument("--round-start", metavar="RUN_ID",
                         help="잠금·Git의 고정 사실과 표준 입력의 시험 순서로 회차 start.md를 쓰고 장부에 진행 중 회차를 표시")
    actions.add_argument("--round-end", metavar="RUN_ID",
                         help="표준 입력의 회차 결과로 result.md를 쓰고 장부의 마지막 회차·결과 파일을 갱신하고 진행 중 회차를 지움")
    actions.add_argument("--source-check", action="store_true",
                         help="표준 입력의 list_scheduled_tasks 결과로 이 worktree가 등록 예약의 실행인지 대조")
    actions.add_argument("--adopted-check", metavar="BASE_REF",
                         help="장부의 유효 채택 SHA가 BASE_REF에 남아 있는지(포함·동등 패치·철회) 대조")
    parser.add_argument("--tolerance", type=int, default=300, metavar="SECONDS")
    parser.add_argument("--project-id", help="--source-check에서 대조할 현재 호스트 프로젝트 ID")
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
        elif args.patch_ledger is not None:
            if args.delivery or args.recover is not None:
                parser.error("--patch-ledger는 다른 옵션과 함께 쓰지 않습니다.")
            current = (Path(result["path"]) / "ledger.md").read_text(encoding="utf-8")
            patched = patch_ledger(current, sys.stdin.buffer.read().decode("utf-8"))
            result = write_ledger(args.topic, result, args.patch_ledger, patched.encode("utf-8"))
        elif args.round_start is not None:
            if args.delivery or args.recover is not None:
                parser.error("--round-start는 다른 옵션과 함께 쓰지 않습니다.")
            result = round_start(args.topic, result, args.round_start, sys.stdin.buffer.read().decode("utf-8"))
        elif args.round_end is not None:
            if args.delivery or args.recover is not None:
                parser.error("--round-end는 다른 옵션과 함께 쓰지 않습니다.")
            result = round_end(args.topic, result, args.round_end, sys.stdin.buffer.read().decode("utf-8"))
        elif args.source_check:
            result = source_check(args.topic, result, sys.stdin.buffer.read(), args.tolerance, args.project_id)
            print(json.dumps(result, ensure_ascii=False))
            sys.exit(0 if result["source"] == "scheduled" else 1)
        elif args.adopted_check is not None:
            result = adopted_check(result, args.adopted_check)
            print(json.dumps(result, ensure_ascii=False))
            sys.exit(1 if result["problems"] else 0)
        elif args.claim is not None or args.release is not None or args.inspect:
            result = change_lock(args.topic, result, args.delivery, args.claim, args.release, args.recover)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"tk-improve: {error}\n")


if __name__ == "__main__":
    main()
