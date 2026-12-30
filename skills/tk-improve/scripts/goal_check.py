#!/usr/bin/env python3
"""Say GO or SAVE before starting subagents, from the host's own usage limits. Read-only, one line.

SAVE means a limit is near: start no new subagents. A usage nobody could read is GO, and the line says so: a host
that is too slow to answer has not reached a limit.
"""
import argparse
import contextlib
import datetime
import json
import math
import os
import signal
import subprocess
import threading
import time

GUARD = {"week": 95, "short": 85}  # percent used from which no new subagents are started
# Seconds for all tries together, so that a slow answer gets all of it. A busy computer has taken over 45 for one.
# It ends inside the two minutes a host lets one command run.
PATIENCE = float(os.environ.get("GOAL_CHECK_PATIENCE", 100))
# Seconds from the first try to each later one, after a quick failure. Hosts have failed for over a minute and then
# answered.
RETRY = [float(at) for at in os.environ.get("GOAL_CHECK_RETRY", "30,75").split(",")]


def moment(text: str) -> datetime.datetime:
    found = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return found.astimezone()  # a time without a zone is local time


def percent(value) -> float:
    number = float(value)
    if not math.isfinite(number):  # nan compares false with every limit
        raise ValueError(f"not a percentage: {value}")
    return number


class Parser(argparse.ArgumentParser):
    def error(self, message):  # an older loop still passes --until and the like: it has to stop, not go on unlimited
        print(f"STOP · {datetime.datetime.now():%Y-%m-%d %H:%M} · 인자를 읽지 못함: {message}")
        raise SystemExit(1)


def window(used, reset) -> dict:
    return {"used": percent(used), "reset": moment(reset) if isinstance(reset, str) else
            datetime.datetime.fromtimestamp(reset, datetime.timezone.utc).astimezone() if reset else None}


def ask(patience: float, command: list, wanted, *sent) -> dict:
    """The first JSON line the command prints that is wanted. Whatever it started ends with it, or after patience."""
    host = subprocess.Popen(command, stdin=subprocess.PIPE if sent else subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, start_new_session=True)

    late = threading.Event()

    def stop():
        with contextlib.suppress(OSError):  # already gone
            os.killpg(host.pid, signal.SIGKILL)  # a wrapper's child would keep the pipe open

    def give_up():
        late.set()
        stop()

    timer = threading.Timer(patience, give_up)
    timer.start()
    try:
        for message in sent:
            host.stdin.write(json.dumps(message) + "\n")
        if sent:
            host.stdin.flush()
        answers = (json.loads(line) for line in host.stdout if line.startswith("{"))  # a wrapper may print a banner
        return next(found for found in answers if wanted(found))
    except (OSError, ValueError, StopIteration) as error:  # what a killed command leaves: a broken pipe, half a line
        if late.is_set():
            raise TimeoutError from error
        raise
    finally:
        timer.cancel()
        stop()
        with contextlib.suppress(OSError):
            host.communicate()


def claude_usage(patience: float) -> dict:
    """/usage is a local command: it calls no model. Hooks and MCP servers are left out only to save time."""
    answer = ask(patience, ["claude", "-p", "/usage", "--output-format", "stream-json", "--verbose",
                  "--no-session-persistence", "--strict-mcp-config", "--settings", '{"disableAllHooks":true}'],
                 lambda found: "usage_report" in found or found.get("type") == "result" and not found.get("is_error"))
    rows = {row["kind"]: window(row["percent"], row["resets_at"])
            for row in answer["usage_report"]["rate_limits"]["limits"]}
    return {"short": rows["session"], "week": rows["weekly_all"]}


def codex_usage(patience: float) -> dict:
    answer = ask(patience, ["codex", "app-server"], lambda found: found.get("id") == 2,
                 {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "tk-improve", "version": "1"}}},
                 {"method": "initialized"}, {"id": 2, "method": "account/rateLimits/read"})
    if "error" in answer:  # often a lost connection, so not a LookupError
        raise ValueError(answer["error"])
    limits = answer["result"]["rateLimits"]
    # Which window is "primary" depends on the plan, so they are told apart by length.
    rows = {row["windowDurationMins"]: window(row["usedPercent"], row["resetsAt"])
            for row in (limits["primary"], limits["secondary"]) if row}
    return {"short": rows[300], "week": rows[10080]}


READERS = {"claude": claude_usage, "codex": codex_usage}


def usage(provider: str) -> dict:
    """{'short': 5-hour window, 'week': weekly window}, asked of the host's own command line."""
    if provider not in READERS:
        raise RuntimeError(f"사용량을 읽을 수 없는 제공자: {provider}")
    problem, start = None, time.monotonic()
    for at in (0, *RETRY):
        time.sleep(max(0, start + at - time.monotonic()))
        try:
            return READERS[provider](max(0, start + PATIENCE - time.monotonic()))
        except TimeoutError as error:
            raise TimeoutError(f"사용량을 읽지 못함(시간 초과: {PATIENCE:g}초 안에 답이 없음)") from error
        except (FileNotFoundError, LookupError) as error:  # no such command, or a plan without these windows
            problem = error
            break
        except (OSError, ValueError, TypeError, AttributeError, StopIteration, OverflowError) as error:
            problem = error
    detail = " ".join(f"{type(problem).__name__}: {problem}".split())[:120]  # one line, whatever the error says
    raise RuntimeError(f"사용량을 읽지 못함({detail.rstrip(': ')})")


def guard(provider: str):
    try:
        found = usage(provider)
    except (RuntimeError, TimeoutError) as error:
        return "GO", f"{error}, 한도 보호 없이 진행"
    reset = found["week"]["reset"]
    state = (f"주간 {found['week']['used']:g}%/{GUARD['week']}%" + (f"({reset:%m-%d %H:%M} 리셋)" if reset else "")
             + f" · 5시간 {found['short']['used']:g}%/{GUARD['short']}%")
    if any(found[name]["used"] >= limit for name, limit in GUARD.items()):
        return "SAVE", f"하위 에이전트를 새로 띄우지 않음 · {state}"
    return "GO", state


def main() -> None:
    parser = Parser(description=__doc__.split("\n")[0], allow_abbrev=False)
    parser.add_argument("--provider", default="claude", help="사용량을 물을 호스트: claude나 codex(기본 claude)")
    args = parser.parse_args()
    verdict, reason = guard(args.provider)
    print(f"{verdict} · {datetime.datetime.now():%Y-%m-%d %H:%M} · {reason}")
    raise SystemExit({"GO": 0, "SAVE": 3}[verdict])


if __name__ == "__main__":
    main()
