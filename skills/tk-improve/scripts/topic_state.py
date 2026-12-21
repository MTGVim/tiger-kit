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
from datetime import datetime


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


def git_env() -> dict:
    return {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args],
        env=git_env(),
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


SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
SUBJECT_LIMIT = 100  # `git log --oneline` and the session-start commit list print every subject in full


def topic_line(profile: Path) -> str:
    lines = [line[len("- 주제:"):].strip() for line in profile.read_text(encoding="utf-8").splitlines()
             if line.startswith("- 주제:")]
    if len(lines) != 1 or not lines[0]:
        raise ValueError(f"topic.md에 「- 주제:」 줄이 하나 있어야 합니다: {profile}")
    return lines[0]


def registered(repository: Path) -> dict:
    """등록된 주제 폴더 이름(slug) → topic.md의 「- 주제:」 문장."""
    if not check_path(repository, directory=True):
        return {}
    return {entry.name: topic_line(entry / "topic.md") for entry in sorted(repository.iterdir())
            if SLUG.fullmatch(entry.name) and check_path(entry, directory=True)
            and check_path(entry / "topic.md", directory=False)}


def resolve(topic: str) -> dict:
    # An empty topic only lists the registered topics: a call without a topic offers them as choices.
    if topic != topic.strip() or not topic.isprintable():
        return {"path": None, "registered": False, "has_ledger": False}
    git_path("--show-toplevel")
    repo = git_path("--git-common-dir")
    root = Path.home().resolve(strict=True) / ".tigerkit"
    registry = root / "tk-improve"
    # 같은 경로에 다른 저장소가 생기면 아래 repository.commit 대조가 막는다.
    repository = registry / key(json.dumps([str(repo), origin_key()]))
    for parent in (root, registry):
        check_path(parent, directory=True)
    topics = registered(repository)
    names = [name for name, text in topics.items() if topic in (name, text)]
    if len(names) > 1:
        raise ValueError(f"여러 주제와 일치합니다: {', '.join(names)}")
    if not names:
        # 새 등록은 주제 폴더 이름(slug)으로 한다. 요청에 맞는 기존 주제는 topics에서 고른다.
        path = repository / topic if SLUG.fullmatch(topic) else None
        if path is not None and check_path(path, directory=True) and check_path(path / "ledger.md", directory=False):
            raise ValueError(f"장부에 대응하는 주제 설정이 없습니다: {path}")
        return {"path": str(path) if path else None, "registered": False, "has_ledger": False, "topics": topics}
    path = repository / names[0]
    profile = check_path(path / "topic.md", directory=False)
    ledger = check_path(path / "ledger.md", directory=False)
    if profile:
        anchor = repository / "repository.commit"
        if not check_path(anchor, directory=False):
            raise ValueError(f"등록한 저장소의 확인용 커밋이 없습니다: {anchor}")
        commit = anchor.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) or git("cat-file", "-t", commit) != "commit":
            raise ValueError(f"등록 당시 커밋과 현재 저장소를 대조할 수 없습니다: {anchor}")
    return {"path": str(path), "registered": profile, "has_ledger": ledger, "slug": names[0], "topic": topics[names[0]]}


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
                # The same run's delivery lock goes with its topic lock; one it does not hold is left for --inspect.
                delivery_lock = parent.parent / ".delivery.lock"
                delivery_owner = read_lock(delivery_lock)
                if delivery_owner is not None and delivery_owner["topic"] == topic:
                    if delivery_owner["owner"] != release:
                        raise ValueError(f"이 실행이 보유하지 않은 이 주제의 반영 잠금이 있습니다. --delivery --inspect로 확인하세요: {delivery_lock}")
                    delivery_lock.unlink()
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
    reject_owned(body, "최초 기준 SHA")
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


def reject_owned(body: str, *labels: str) -> None:
    # The helper writes these lines itself; a copy in stdin breaks the later exactly-one read or makes the record ambiguous.
    found = [label for label in labels if any(line.startswith(f"- {label}:") for line in body.splitlines())]
    if found:
        raise ValueError("도우미가 쓰는 줄은 표준 입력에서 빼세요: " + ", ".join(f"「- {label}:」" for label in found))


def open_round(topic: str, state: dict, owner: str, body: str, what: str):
    # Shared checks for writes inside an open round: lock owner, lock worktree is here and clean, one matching 진행 중 회차.
    if not state["registered"]:
        raise ValueError("등록한 주제에서만 회차 기록을 쓸 수 있습니다.")
    if not body.strip():
        raise ValueError(f"표준 입력이 비었습니다(적을 내용: {what}).")
    run = read_lock(Path(state["path"]) / ".run.lock")
    if run is None or run["owner"] != owner or run["topic"] != topic:
        raise ValueError("이 실행 ID가 보유한 주제 잠금이 필요합니다.")
    worktree = run["worktree"]
    if worktree != str(git_path("--show-toplevel")):
        raise ValueError(f"잠금의 실행 worktree에서 실행하세요: {worktree}")
    if git("-C", worktree, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError(f"실행 worktree가 깨끗하지 않아 HEAD를 확정할 수 없습니다: {worktree}")
    ledger = (Path(state["path"]) / "ledger.md").read_text(encoding="utf-8")
    open_rounds = [line for line in ledger.splitlines() if line.startswith("- 진행 중 회차:")]
    match = re.fullmatch(r"- 진행 중 회차: (\d{8}T\d{6}) \(실행 (.+)\), 실행 worktree (.+), 시작 (.+)",
                         open_rounds[0], re.ASCII) if len(open_rounds) == 1 else None
    if not match or match[2] != owner or match[3] != worktree:
        raise ValueError("장부에 이 실행·worktree의 진행 중 회차 줄이 하나 있어야 합니다.")
    round_id, start = match[1], Path(match[4])
    if start != Path(worktree) / ".tigerkit" / "evidence" / "tk-improve" / round_id / "start.md":
        raise ValueError(f"진행 중 회차의 start.md 경로가 이 회차의 기록 위치가 아닙니다: {start}")
    return worktree, ledger, round_id, start


def candidate(topic: str, state: dict, owner: str, body: str, end: bool) -> dict:
    # Per-candidate start.md/result.md: number and base SHA come from the round folder and Git, not hand-typed.
    worktree, _, round_id, start = open_round(topic, state, owner, body, "후보 결과" if end else "기준과 비교 조건")
    reject_owned(body, "기준 SHA", "종료 HEAD")
    folder = start.parent
    numbers = sorted(int(p.name[10:]) for p in folder.glob("candidate-[0-9][0-9]") if p.name[10:].isdigit())
    last = folder / f"candidate-{numbers[-1]:02d}" if numbers else None
    open_last = last is not None and (last / "start.md").exists() and not (last / "result.md").exists()
    head = git("-C", worktree, "rev-parse", "HEAD")
    if end:
        if not open_last:
            raise ValueError("결과를 쓸 후보가 없습니다(마지막 후보에 start.md만 있어야 합니다).")
        base = [line.split(":", 1)[1].strip() for line in (last / "start.md").read_text(encoding="utf-8").splitlines()
                if line.startswith("- 기준 SHA:")]
        if len(base) != 1:
            raise ValueError(f"후보 start.md에서 기준 SHA를 읽을 수 없습니다: {last / 'start.md'}")
        try:
            base_sha = git("-C", worktree, "rev-parse", "--verify", "--end-of-options", f"{base[0]}^{{commit}}")
        except subprocess.CalledProcessError:
            raise ValueError(f"후보 start.md의 기준 SHA가 커밋이 아닙니다: {base[0]}") from None
        try:
            git("-C", worktree, "merge-base", "--is-ancestor", base_sha, head)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
            raise ValueError(f"기준 SHA {base_sha[:8]}가 HEAD의 조상이 아닙니다. 결과를 state-write로 직접 쓰세요.") from None
        commits = git("-C", worktree, "rev-list", "--reverse", f"{base_sha}..{head}").split()
        long = [c[:8] for c in commits if len(git("-C", worktree, "log", "-1", "--format=%s", c)) > SUBJECT_LIMIT]
        if long:
            raise ValueError(f"커밋 제목이 {SUBJECT_LIMIT}자를 넘습니다: {', '.join(long)}. 제목은 한 문장으로 줄이고 "
                             "근거·검증은 빈 줄 뒤 본문으로 옮긴 뒤(HEAD면 git commit --amend, 아니면 rebase의 reword) 다시 실행하세요.")
        text = (f"# {last.name} 결과\n\n- 기준 SHA: {base_sha}\n- 종료 HEAD: {head} "
                f"(기준 뒤 커밋 {len(commits)}건{': ' + ', '.join(c[:8] for c in commits) if commits else ''})\n"
                f"{body.rstrip()}\n")
        target = last / "result.md"
    else:
        if open_last:
            raise ValueError(f"앞 후보의 result.md를 먼저 쓰세요: {last}")
        target = folder / f"candidate-{(numbers[-1] if numbers else 0) + 1:02d}" / "start.md"
        text = f"# {target.parent.name} 시작\n\n- 기준 SHA: {head}\n{body.rstrip()}\n"
    record = json.loads(worktree_state(
        ["state-write", "--repo", worktree, "--path", str(target.relative_to(Path(worktree) / ".tigerkit"))], text))
    return {"round": round_id, "candidate": target.parent.name, "path": record["path"], "sha256": record["sha256"],
            "head": head}


def round_end(topic: str, state: dict, owner: str, body: str) -> dict:
    # Mirror of round_start: write the round result.md and close the ledger's 진행 중 회차 from lock/Git facts.
    worktree, ledger, round_id, start = open_round(topic, state, owner, body, "회차 결과")
    base = [line.split(":", 1)[1].strip() for line in start.read_text(encoding="utf-8").splitlines()
            if line.startswith("- 최초 기준 SHA:")]
    if len(base) != 1:
        raise ValueError(f"start.md에서 최초 기준 SHA를 읽을 수 없습니다: {start}")
    head = git("-C", worktree, "rev-parse", "HEAD")
    branch = git("-C", worktree, "branch", "--show-current") or "(detached)"
    previous = [line.split(":", 1)[1].strip().split(" (", 1)[0] for line in ledger.splitlines()
                if line.startswith("- 결과 파일:")]
    tail = f" (이전: {previous[0]}; 그 이전은 해당 결과 파일과 git log 참조)" if len(previous) == 1 else ""
    # Commits this round added on top of its base are the round's adoptions; list the ones the
    # 「- 유효 채택 SHA」 line (read by --adopted-check) does not name yet. Skipped (adopted: null) when the
    # base is not an ancestor of HEAD or the ledger has no single "- 유효 채택 SHA…:" line to extend.
    hex_token = r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])"
    sha_lines = [line for line in ledger.splitlines() if line.startswith("- 유효 채택 SHA")]
    adopted = None
    commits = None
    if subprocess.run(["git", "-C", worktree, "merge-base", "--is-ancestor", base[0], head],
                      capture_output=True).returncode == 0:
        commits = git("-C", worktree, "rev-list", "--reverse", f"{base[0]}..{head}").split()
    if len(sha_lines) <= 1 and all(":" in line for line in sha_lines) and commits is not None:
        named = re.findall(hex_token, sha_lines[0]) if sha_lines else []
        # SHA only: --adopted-check reads nothing else on this line and `git log` has the subjects,
        # so the line every round reads grows by 10 bytes per adoption instead of about 100.
        adopted = [commit[:8] for commit in commits if not any(commit.startswith(token) for token in named)]
    label = sha_lines[0][2:].split(":", 1)[0] if sha_lines else "유효 채택 SHA"
    additions = "".join(f"{'+' if sha_lines or i else '-'} {label}: {item}\n" for i, item in enumerate(adopted or []))
    # An existing 「- 연속 채택 0건 회차: N …」 line (end-condition counter) follows this round: 0 after any
    # commit on the base, N+1 after none. Left alone (streak: null) without one such line or a readable N.
    streak = None
    streak_lines = [line for line in ledger.splitlines() if line.startswith("- 연속 채택 0건 회차:")]
    count = re.match(r"\s*(\d+)(?:\s|$)", streak_lines[0].split(":", 1)[1]) if len(streak_lines) == 1 else None
    if count and commits is not None:
        streak = 0 if commits else int(count[1]) + 1
        additions += f"- 연속 채택 0건 회차: {streak} (회차 {round_id} 채택 {len(commits)}건)\n"

    def patch(result_path: str) -> str:
        return (
            f"- 마지막 회차: {owner}(회차 {round_id}), 실행 worktree {worktree} "
            f"(브랜치 {branch}, 기준 {base[0][:8]}, HEAD {head})\n"
            f"- 결과 파일: {result_path}{tail}\n! 진행 중 회차\n{additions}"
        )

    patch_ledger(ledger, patch("-"))  # fail before result.md exists if the ledger cannot take the patch
    record = json.loads(worktree_state(
        ["state-write", "--repo", worktree, "--path", f"evidence/tk-improve/{round_id}/result.md"], body.rstrip() + "\n"))
    write_ledger(topic, state, owner, patch_ledger(ledger, patch(record["path"])).encode("utf-8"))
    return {"round": round_id, "result": record["path"], "sha256": record["sha256"], "base": base[0], "head": head,
            "adopted": adopted, "streak": streak}


def deliver(topic: str, state: dict, owner: str, push: str, install: bool) -> dict:
    # Fast-forward delivery only: a non-ff remote means the agent runs the 통합 절차 first. Never forces.
    if not state["has_ledger"]:
        raise ValueError("장부가 있는 등록 주제에서만 반영할 수 있습니다.")
    topic_path = Path(state["path"])
    ledger = (topic_path / "ledger.md").read_text(encoding="utf-8")
    patch_ledger(ledger, "- 원격·설치: -\n")  # fail before pushing if the ledger cannot take the line
    run = read_lock(topic_path / ".run.lock")
    held = read_lock(topic_path.parent / ".delivery.lock")
    if run is None or any(lock["owner"] != owner or lock["topic"] != topic for lock in (run, held) if lock):
        raise ValueError("이 실행 ID가 보유한 주제 잠금과 반영 잠금(비어 있으면 이 실행이 잡음)이 필요합니다.")
    worktree = run["worktree"]
    if worktree != str(git_path("--show-toplevel")):
        raise ValueError(f"잠금의 실행 worktree에서 실행하세요: {worktree}")
    if git("-C", worktree, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError(f"실행 worktree가 깨끗하지 않습니다: {worktree}")
    remote, _, branch = push.partition("/")
    if not branch or remote not in git("-C", worktree, "remote").split():
        raise ValueError(f"--push는 <원격>/<브랜치> 형식이어야 합니다: {push}")
    head = git("-C", worktree, "rev-parse", "HEAD")
    if held is None:
        # Claimed under the repository flock; fails if another run took it since the read above.
        change_lock(topic, state, True, owner, None)

    def remote_sha():
        out = subprocess.run(["git", "-C", worktree, "ls-remote", "--exit-code", remote, f"refs/heads/{branch}"],
                             capture_output=True, text=True, timeout=120)
        if out.returncode == 2:
            return None  # branch does not exist yet; the first push creates it
        if out.returncode:
            raise ValueError(f"원격 {remote}을 읽지 못했습니다: {out.stderr.strip()}")
        return out.stdout.split()[0]

    before = remote_sha()
    if before is not None and before != head:
        subprocess.run(["git", "-C", worktree, "fetch", "-q", remote, f"refs/heads/{branch}"],
                       check=True, capture_output=True, timeout=120)
        try:
            git("-C", worktree, "merge-base", "--is-ancestor", before, head)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
            raise ValueError(f"{push}({before[:8]})가 HEAD의 조상이 아닙니다. 통합 절차로 최신 기준 위에 옮기세요.") from None
    result = {"push": push, "before": before, "head": head, "pushed": before != head}
    if before != head:
        done = subprocess.run(["git", "-C", worktree, "push", "--porcelain", remote, f"HEAD:refs/heads/{branch}"],
                              capture_output=True, text=True, timeout=300)
        if done.returncode:
            raise ValueError(f"push가 거절됐습니다(원격을 다시 읽고 통합 절차): {done.stderr.strip()}")
    if remote_sha() != head:
        raise ValueError(f"push 뒤 {push}가 HEAD {head[:8]}와 다릅니다.")
    summary = (f"{push} {before[:8] if before else '(새 브랜치)'}..{head[:8]} push" if before != head
               else f"{push} 이미 {head[:8]}")
    if install:
        skills = Path(__file__).resolve().parents[2]
        check = [sys.executable, str(skills / "tk-improve" / "scripts" / "install_check.py"), "--repo", worktree,
                 "--rev", head]
        first = subprocess.run(check, capture_output=True, text=True, timeout=300)
        result["updated"] = first.returncode != 0
        if result["updated"]:
            update = subprocess.run(["bash", str(skills / "tk-update" / "scripts" / "tk-update.sh")],
                                    capture_output=True, text=True, timeout=1800)
            if update.returncode:
                raise ValueError(f"tk-update 실패(push는 완료): {(update.stderr or update.stdout).strip()[-500:]}")
            first = subprocess.run(check, capture_output=True, text=True, timeout=300)
        if first.returncode:
            raise ValueError(f"설치본이 {head[:8]}와 다릅니다(push는 완료):\n{(first.stdout or first.stderr).strip()}")
        summary += f", {'tk-update 후 ' if result['updated'] else ''}install_check 일치"
    else:
        summary += ", 설치 갱신 없음(--install 없음)"
    write_ledger(topic, state, owner, patch_ledger(ledger, f"- 원격·설치: {summary} ({owner}).\n").encode("utf-8"))
    result["ledger"] = summary
    return result


def adopted_check(state: dict, base: str) -> dict:
    # Mechanical part of 「시작할 때」 2단계와 「직전 채택본 확인」. Exit 1 unless every adoption is live in base.
    if not state["has_ledger"]:
        raise ValueError("장부가 있는 등록 주제에서만 채택 SHA를 대조할 수 있습니다.")
    lines = (Path(state["path"]) / "ledger.md").read_text(encoding="utf-8").splitlines()
    # ASCII boundaries so a Korean particle right after a SHA still ends it.
    tokens = [t for line in lines if line.startswith("- 유효 채택 SHA")
              for t in re.findall(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])", line[len("- 유효 채택 SHA"):])]
    # 「시작할 때」 1단계의 ref 갱신: a stale tracking ref hides new reverts and keeps a stale base.
    remotes = [r for r in git("remote").split() if base.startswith(f"{r}/")]
    remote = max(remotes, key=len, default=None)  # longest, so a remote named a/b wins over a
    branch = base[len(remote) + 1:] if remote else ""
    try:
        tracking = bool(branch) and branch != "HEAD" and git("show-ref", "--verify", f"refs/remotes/{base}") != ""
    except subprocess.CalledProcessError:
        tracking = False
    if tracking:
        out = subprocess.run(["git", "fetch", "-q", remote, f"+refs/heads/{branch}:refs/remotes/{base}"],
                             env=git_env(), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        if out.returncode:
            raise ValueError(f"{base}를 원격에서 갱신하지 못했습니다: {out.stderr.strip()}")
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
    # 「후보 발굴과 시험 순서」: which folders the live adoptions already changed, one count per commit and area.
    # An area is the first two path levels of a deeper file (skills/tk-a), else the top folder or the root file.
    areas = {}
    # A SHA listed twice counts once. A merge commit lists no paths here, so it counts nowhere.
    for sha in dict.fromkeys(i["sha"] for i in checked if "reverted_by" not in i):
        paths = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", sha).split("\0")
        for name in {"/".join(p.split("/")[:2]) if p.count("/") > 1 else p.split("/")[0] for p in paths if p}:
            areas[name] = areas.get(name, 0) + 1
    result["areas"] = dict(sorted(areas.items(), key=lambda kv: (-kv[1], kv[0])))
    # Only adoptions outside base or reverted are listed; problems says why.
    result["attention"] = [i for i in checked if not i["in_base"] or "reverted_by" in i]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", help="등록한 주제의 폴더 이름(slug) 또는 「- 주제:」 문장 전체")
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
                         help="표준 입력의 회차 결과로 result.md를 쓰고 장부의 마지막 회차·결과 파일을 갱신하고 진행 중 회차를 지움, "
                              "회차 기준 뒤 커밋 중 「- 유효 채택 SHA」 줄에 없는 것을 덧붙임, 「- 연속 채택 0건 회차:」 줄이 있으면 그 수를 갱신")
    actions.add_argument("--candidate-start", metavar="RUN_ID",
                         help="진행 중 회차의 다음 candidate-NN/start.md를 현재 HEAD(기준 SHA)와 표준 입력의 비교 조건으로 씀")
    actions.add_argument("--candidate-end", metavar="RUN_ID",
                         help="마지막 후보의 result.md를 기준 SHA·종료 HEAD·커밋 목록과 표준 입력의 결과로 씀")
    actions.add_argument("--adopted-check", metavar="BASE_REF",
                         help="장부의 유효 채택 SHA가 BASE_REF에 남아 있는지(포함·동등 패치·철회) 대조, "
                              "BASE_REF가 <원격>/<브랜치> 추적 ref이면 먼저 fetch")
    actions.add_argument("--deliver", metavar="RUN_ID",
                         help="비어 있는 반영 잠금을 이 실행으로 잡고 HEAD를 --push 대상에 fast-forward push하고 원격을 재확인, --install이면 설치 대조·갱신, "
                              "장부의 「- 원격·설치:」 줄을 씀")
    parser.add_argument("--push", metavar="REMOTE/BRANCH")
    parser.add_argument("--install", action="store_true", help="대상이 설치본의 출처 브랜치일 때만")
    parser.add_argument("--delivery", action="store_true")
    parser.add_argument("--recover", metavar="PREVIOUS_RUN_ID")
    args = parser.parse_args()
    if args.recover is not None and args.claim is None:
        parser.error("--recover에는 새 실행의 --claim이 필요합니다.")
    if (args.deliver is None) != (args.push is None) or (args.install and args.deliver is None):
        parser.error("--deliver에는 --push <원격>/<브랜치>가 필요하고, --push·--install은 --deliver와만 씁니다.")
    try:
        result = resolve(args.topic)
        # 잠금·기록은 slug로 불러도 등록 문장으로 대조한다.
        args.topic = result.get("topic", args.topic)
        if args.write_ledger is not None:
            if args.delivery or args.recover is not None:
                parser.error("--write-ledger는 다른 옵션과 함께 쓰지 않습니다.")
            result = write_ledger(args.topic, result, args.write_ledger, sys.stdin.buffer.read())
        elif args.patch_ledger is not None:
            if args.delivery or args.recover is not None:
                parser.error("--patch-ledger는 다른 옵션과 함께 쓰지 않습니다.")
            if not result["has_ledger"]:
                raise ValueError("장부가 있는 등록 주제에서만 장부를 고칠 수 있습니다.")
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
        elif args.candidate_start is not None or args.candidate_end is not None:
            if args.delivery or args.recover is not None:
                parser.error("--candidate-start·--candidate-end는 다른 옵션과 함께 쓰지 않습니다.")
            result = candidate(args.topic, result, args.candidate_start or args.candidate_end,
                               sys.stdin.buffer.read().decode("utf-8"), args.candidate_end is not None)
        elif args.deliver is not None:
            if args.delivery or args.recover is not None:
                parser.error("--deliver는 --push·--install 밖의 옵션과 함께 쓰지 않습니다.")
            result = deliver(args.topic, result, args.deliver, args.push, args.install)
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
