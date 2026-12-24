#!/usr/bin/env python3
"""저장소의 개발 서버를 띄워 준비될 때까지 기다리고, 기록한 프로세스만 종료합니다.

start는 명령이 남긴 로그의 포트를 이번에 띄운 프로세스가 실제로 열었는지와 그 작업 폴더를 확인하고,
같은 포트에 다른 프로세스가 없고 HTTP 응답이 오면 JSON 한 개를 출력합니다. 확인하지 못하면 이번에 띄운
프로세스를 종료하고 1로 끝납니다. stop은 시작 시각까지 기록과 같은 프로세스와 그 자식만 종료합니다.
페이지 제목이나 bundle로 대상 프로젝트인지 확인하는 일은 호출한 쪽이 합니다.
기록과 로그는 <state-root>/tmp/tk-browser-verify/<run-id>/에 둡니다. 명령과 로그가 파일로 남으므로
명령 인자에 비밀 값을 넣지 않습니다. 다른 사용자가 띄운 프로세스는 lsof에 보이지 않아 대조하지 못합니다.
"""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
import signal
import ssl
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tk-ask-repo/scripts"))
import worktree_state

STOP_SECONDS = 10


class ServerError(Exception):
    pass


def output(*command, locale="C"):
    # A fixed locale and time zone keep the start times of two calls comparable.
    return subprocess.run(command, capture_output=True, text=True, errors="replace",
                          env={**os.environ, "LC_ALL": locale, "TZ": "UTC"}).stdout


def processes():
    """Return {pid: {ppid, pgid, zombie, started}} for every process."""
    table = {}
    for line in output("ps", "-axo", "pid=,ppid=,pgid=,stat=,lstart=").splitlines():
        pid, ppid, pgid, state, started = line.split(None, 4)
        if sys.platform.startswith("linux"):  # procps recomputes lstart and can be one second off
            try:
                started = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19]
            except OSError:
                continue
        table[int(pid)] = {"ppid": int(ppid), "pgid": int(pgid),
                           "zombie": state.startswith("Z"), "started": started.strip()}
    return table


def owned(record, table):
    """Live processes among the recorded ones, their group and descendants."""
    same = {int(pid) for pid, started in record["processes"].items()
            if int(pid) in table and table[int(pid)]["started"] == started}
    # A group ID is not reused while a recorded member keeps the group alive.
    if any(table[pid]["pgid"] == record["pid"] for pid in same):
        same |= {pid for pid, entry in table.items() if entry["pgid"] == record["pid"]}
    while True:
        children = {pid for pid, entry in table.items() if entry["ppid"] in same} - same
        if not children:
            return {pid for pid in same if not table[pid]["zombie"]}
        same |= children


def listeners(port=None):
    """Return {port: {pid, ...}} of the TCP listeners this user can see."""
    found, pid = {}, None
    for line in output("lsof", "-nP", f"-iTCP{f':{port}' if port else ''}", "-sTCP:LISTEN", "-Fpn").splitlines():
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n"):
            found.setdefault(int(line.rpartition(":")[2]), set()).add(pid)
    return found


def working_directory(pid):
    # In the C locale lsof prints a non-ASCII path as \x escapes.
    locale = "en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8"
    lines = output("lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn", locale=locale).splitlines()
    return next((Path(line[1:]) for line in lines if line.startswith("n")), None)


def logged_ports(log):
    """Return {port: scheme} in the order the log mentions them."""
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", log.read_text(encoding="utf-8", errors="replace"))
    text = re.sub(r"wss?://\S+", "", text)  # a debugger or HMR socket, not the page
    ports = {}
    address = r"(?:(https?)://(?:\[[^\]\s]*\]|[^\s/:]+):|:|\bport[\s:=]+)(\d{2,5})(?!\d)"
    for match in re.finditer(address, text, re.IGNORECASE):
        ports.setdefault(int(match[2]), (match[1] or "http").lower())
    return ports


def responds(scheme, port):
    secure = {"context": ssl._create_unverified_context()} if scheme == "https" else {}
    connection = getattr(http.client, f"{scheme.upper()}Connection")("localhost", port, timeout=5, **secure)
    try:
        connection.request("GET", "/")
        return connection.getresponse().status < 500
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def end(record):
    """Terminate the owned processes; return the PIDs that survived."""
    for sign in (signal.SIGTERM, signal.SIGKILL):
        deadline = time.monotonic() + STOP_SECONDS
        signalled = set()
        while time.monotonic() < deadline:
            table = processes()
            remaining = owned(record, table)
            if not remaining:
                return []
            # Remember children before their parent disappears.
            record["processes"].update({str(pid): table[pid]["started"] for pid in remaining})
            for pid in sorted(remaining - signalled, key=lambda pid: pid != record["pid"]):
                try:
                    os.kill(pid, sign)
                except ProcessLookupError:
                    pass
            signalled |= remaining
            time.sleep(0.2)
    return sorted(owned(record, processes()))


def save(root, path, record):
    with worktree_state.exclusive(root / worktree_state.WRITER_LOCK):
        worktree_state.write_json(path, record)


def ready(record, path, port, cwd):
    """Return (listener, None) when one of our listeners answers, or (None, reason)."""
    table = processes()
    ours = owned(record, table)
    known = dict(record["processes"])
    record["processes"].update({str(pid): table[pid]["started"] for pid in ours})
    if record["processes"] != known:  # stop still finds a server whose launcher and start are gone
        worktree_state.write_json(path, record)
    opened = {number: pids & ours for number, pids in listeners().items() if pids & ours}
    logged = logged_ports(Path(record["log"]))
    # Another port of ours may be an API or a debugger, so an expected port is the only candidate.
    if port and port not in opened:
        return None, f"기대한 포트 {port}이 열리지 않았습니다. 띄운 프로세스가 연 포트: {sorted(opened) or '없음'}"
    candidates = [number for number in ([port] if port else logged) if number in opened]
    if not candidates:
        return None, (f"띄운 프로세스가 연 포트: {sorted(opened) or '없음'}, 로그의 포트: {list(logged) or '없음'}. "
                      "로그에 포트가 나오지 않는 서버는 --port로 지정합니다")
    chosen = candidates[0]
    others = listeners(chosen).get(chosen, set()) - ours
    if others:
        return None, f"포트 {chosen}을 다른 프로세스 {sorted(others)}도 열고 있습니다"
    pid = min(opened[chosen])
    actual = working_directory(pid)
    if actual is None or not (actual == cwd or cwd in actual.parents):
        return None, f"포트 {chosen}을 연 프로세스 {pid}의 작업 폴더가 {cwd} 밖입니다: {actual}"
    scheme = logged.get(chosen, "http")
    if not responds(scheme, chosen):
        return None, f"포트 {chosen}에서 HTTP 응답을 받지 못했습니다"
    return {"url": f"{scheme}://localhost:{chosen}", "port": chosen, "listener_pid": pid, "listener_cwd": str(actual),
            "other_ports": sorted(opened.keys() - {chosen})}, None


def start(args, root, directory):
    path, log = directory / "dev-server.json", directory / "dev-server.log"
    command = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    if not command:
        raise ServerError("-- 뒤에 서버 명령이 필요합니다")
    repo = Path(worktree_state.identity(args.repo)["worktree"])
    cwd = (args.cwd or repo).resolve(strict=True)
    if cwd != repo and repo not in cwd.parents:
        raise ServerError(f"--cwd가 worktree 밖입니다: {cwd}")
    with worktree_state.exclusive(root / worktree_state.WRITER_LOCK):
        for part in (root / "tmp", directory.parent, directory):
            worktree_state.checked_directory(part, create=True)
        if worktree_state.info(path) is not None:
            raise ServerError(f"이 실행 ID로 띄운 서버 기록이 있습니다. stop을 먼저 실행합니다: {path}")
        if args.port and listeners(args.port):
            raise ServerError(f"기대한 포트 {args.port}을 다른 프로세스가 쓰고 있습니다. 빈 포트로 띄우고 --port도 맞춥니다")
        read_end, write_end = os.pipe()
        with log.open("wb") as handle:
            # Some servers quit when stdin ends, so the server itself keeps the write end open.
            server = subprocess.Popen(command, cwd=cwd, stdin=read_end, stdout=handle, stderr=subprocess.STDOUT,
                                      start_new_session=True, pass_fds=(write_end,))
        os.close(read_end)
        os.close(write_end)
        try:
            record = {"pid": server.pid, "command": command, "cwd": str(cwd), "log": str(log),
                      "processes": {str(server.pid): processes()[server.pid]["started"]}}
            worktree_state.write_json(path, record)
        except BaseException:  # nothing recorded yet, so stop could not find it
            os.killpg(server.pid, signal.SIGKILL)
            path.unlink(missing_ok=True)
            raise
    try:
        deadline = time.monotonic() + args.timeout
        while True:
            found, reason = ready(record, path, args.port, cwd)
            if found:
                break
            # A launcher may exit after leaving the server in the background.
            if server.poll() is not None and not owned(record, processes()):
                raise ServerError(f"서버 명령이 끝났습니다(종료 코드 {server.returncode}). {reason}")
            if time.monotonic() > deadline:
                raise ServerError(f"{args.timeout}초 안에 준비되지 않았습니다. {reason}")
            time.sleep(0.5)
        record.update(found)
        save(root, path, record)
    except BaseException as error:
        for name in ("SIGTERM", "SIGHUP"):
            signal.signal(getattr(signal, name), signal.SIG_IGN)
        left = end(record)
        if not left:
            path.unlink(missing_ok=True)
        if isinstance(error, ServerError):
            raise ServerError(f"{error}. 로그: {log}" + (f". 종료하지 못한 PID: {left}" if left else "")) from None
        raise
    return {"status": "ready", **{key: value for key, value in record.items() if key != "processes"}}


def stop(args, root, directory):
    path = directory / "dev-server.json"
    if worktree_state.info(path) is None:
        raise ServerError(f"이 실행 ID로 띄운 서버 기록이 없습니다: {path}")
    record = worktree_state.read_json(path)
    port = record.get("port")
    table = processes()
    found = owned(record, table)
    # A live leader with another start time means the PID, and so the group, belongs to someone else now.
    strangers = [] if found or record["pid"] in table else sorted(
        pid for pid, entry in table.items() if entry["pgid"] == record["pid"] and not entry["zombie"])
    left = end(record)
    if left:
        raise ServerError(f"종료하지 못한 PID: {left}. 기록을 남겼습니다: {path}")
    if strangers:
        raise ServerError(f"기록한 프로세스는 이미 끝났습니다. 같은 프로세스 그룹의 {strangers}은 띄운 서버인지 확인하지 못해 "
                          f"그대로 두었습니다. 기록을 남겼습니다: {path}")
    with worktree_state.exclusive(root / worktree_state.WRITER_LOCK):
        path.unlink()
    return {"status": "stopped" if found else "already_exited", "port": port,
            "port_now_used_by": sorted(listeners(port).get(port, ())) if port else []}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, handler, text in (("start", start, "서버를 띄우고 준비될 때까지 기다립니다"),
                                ("stop", stop, "기록한 서버만 종료합니다")):
        sub = commands.add_parser(name, help=text, description=text)
        sub.add_argument("--repo", type=Path, required=True, help="worktree 절대 경로")
        sub.add_argument("--run-id", required=True, help="이번 검증 실행 ID")
        sub.set_defaults(handler=handler)
        if name == "start":
            sub.add_argument("--cwd", type=Path, help="명령을 실행할 폴더. 기본값은 worktree 최상위")
            sub.add_argument("--port", type=int, help="화면 서버의 포트. 이 포트가 열릴 때만 준비된 것으로 봅니다. 생략하면 로그에 나온 실제 포트를 씁니다")
            sub.add_argument("--timeout", type=int, default=60, help="준비를 기다릴 초. 기본값 60")
            sub.add_argument("argv", nargs=argparse.REMAINDER, metavar="-- command", help="저장소가 정한 서버 명령")
    args = parser.parse_args()
    # Unwind on these signals too, so that a cancelled start ends its server and releases the lock.
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), lambda number, frame: sys.exit(128 + number))
    try:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", args.run_id):
            raise ServerError("--run-id에는 영문, 숫자, 밑줄, 하이픈만 씁니다")
        resolver = worktree_state.__file__
        created = subprocess.run([sys.executable, resolver, "create" if args.command == "start" else "resolve",
                                  "--repo", str(args.repo), "--scope", "tmp"], capture_output=True, text=True)
        if created.returncode:
            raise ServerError(created.stderr.strip())
        root = Path(created.stdout.removesuffix("\n"))
        result = args.handler(args, root, root / "tmp/tk-browser-verify" / args.run_id)
    except (ServerError, worktree_state.StateError, OSError, ValueError) as error:
        parser.exit(1, f"dev_server: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
