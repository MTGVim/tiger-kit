#!/usr/bin/env python3
"""Apply each listed mutation, run the test command, restore the file, and report what survived.

mutations.json: [{"file": "src/a.py", "old": "exact text found once", "new": "replacement"}]
Each original is copied to <file>.mutation-orig while mutated; a copy left by a killed run blocks the next one
in the same repository, whatever that one lists.
Exit 0 every mutation failed the tests, 1 some survived or timed out, 2 Blocked, 128+N interrupted by signal N.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
SUFFIX = ".mutation-orig"


class Interrupted(BaseException):
    pass


def interrupt(number, frame):
    for each in SIGNALS:
        signal.signal(each, signal.SIG_IGN)
    raise Interrupted(number)


def backup_of(path):
    return path.with_name(path.name + SUFFIX)


def leftovers(paths):
    """Copies a killed run left beside the listed files or anywhere in this repository."""
    done = subprocess.run(["git", "ls-files", "-z", "--others", "--exclude-standard", "--", f":(top,glob)**/*{SUFFIX}"],
                          capture_output=True)  # fails outside a repository, where only the listed files are known
    found = {Path(os.fsdecode(name)).resolve() for name in done.stdout.split(b"\0") if name}
    return sorted(map(str, found | {backup_of(path) for path in paths if backup_of(path).exists()}))


def load(listing):
    rows = json.loads(Path(listing).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("변이 목록이 비었거나 배열이 아닙니다.")
    mutations = []
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"file", "old", "new"} \
                or not all(isinstance(value, str) for value in row.values()) or not row["old"] or row["old"] == row["new"]:
            raise ValueError(f"{number}번 변이에는 file, old, new 문자열이 필요하고 old와 new가 달라야 합니다.")
        mutations.append((Path(row["file"]).resolve(), row))
    leftover = leftovers(path for path, _ in mutations)
    if leftover:
        raise ValueError("이전 실행이 남긴 원본 사본이 있습니다. 원본과 비교해 되돌리고 사본을 지운 뒤 다시 실행합니다: "
                         + ", ".join(leftover))
    for number, (path, row) in enumerate(mutations, 1):
        data, old = path.read_bytes(), row["old"].encode()
        first = data.find(old)
        if first < 0 or data.find(old, first + 1) >= 0:
            raise ValueError(f"{number}번 변이의 old는 {row['file']}에 정확히 한 번 있어야 합니다.")
    return mutations


def run_tests(command, timeout):
    """Return (exit code or None on timeout, output tail)."""
    with tempfile.TemporaryFile() as log:
        # A stale bytecode cache of an earlier version would hide the mutation.
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            code = None
        finally:
            # Only the group this run started.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            process.wait()
        log.seek(max(log.seek(0, os.SEEK_END) - 2000, 0))
        return code, log.read().decode(errors="replace")


def save_original(path):
    """Copy the original beside itself; the copy appears whole or not at all, and never replaces one."""
    handle, staged = tempfile.mkstemp(prefix=".mutation-", dir=path.parent)
    os.close(handle)
    try:
        shutil.copy2(path, staged)
        os.link(staged, backup_of(path))
    finally:
        os.unlink(staged)


def overwrite(path, data, mode):
    if path.exists():
        path.chmod(mode | stat.S_IWUSR)
    path.write_bytes(data)
    path.chmod(mode)


def run_mutant(path, row, number, command, timeout):
    signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        data, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        save_original(path)
        try:
            signal.pthread_sigmask(signal.SIG_UNBLOCK, SIGNALS)
            overwrite(path, data.replace(row["old"].encode(), row["new"].encode(), 1), mode)
            # A distinct newer time keeps timestamp-based builds from reusing the previous result.
            os.utime(path, (time.time(), time.time() + number))
            return run_tests(command, timeout)[0]
        finally:
            try:
                signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
            finally:  # a signal that was already pending raises from the call above
                overwrite(path, data, mode)
                backup_of(path).unlink()
    finally:
        signal.pthread_sigmask(signal.SIG_UNBLOCK, SIGNALS)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     usage="%(prog)s [--timeout SECONDS] mutations.json -- command [args ...]")
    parser.add_argument("mutations")
    parser.add_argument("--timeout", type=float, default=600, help="seconds for each test run (default 600)")
    argv = sys.argv[1:] if argv is None else argv
    split = argv.index("--") if "--" in argv else len(argv)
    args, command = parser.parse_args(argv[:split]), argv[split + 1:]
    if not command:
        parser.error("테스트 명령을 -- 뒤에 적습니다.")
    for each in SIGNALS:
        signal.signal(each, interrupt)
    survived, timed_out = [], []
    try:
        mutations = load(args.mutations)
        code, output = run_tests(command, args.timeout)
        if code != 0:
            raise ValueError(f"변이 전 테스트가 통과하지 않았습니다 ({'시간 초과' if code is None else f'exit {code}'}).\n{output}")
        for number, (path, row) in enumerate(mutations, 1):
            code = run_mutant(path, row, number, command, args.timeout)
            if code == 0:
                survived.append(row)
            elif code is None:
                timed_out.append(row)
    except Interrupted as stop:
        print(json.dumps({"status": "Interrupted", "signal": stop.args[0]}))
        return 128 + stop.args[0]
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "Blocked", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": "Survived" if survived or timed_out else "Pass", "total": len(mutations),
                      "survived": survived, "timed_out": timed_out}, ensure_ascii=False, indent=2))
    return 1 if survived or timed_out else 0


if __name__ == "__main__":
    sys.exit(main())
