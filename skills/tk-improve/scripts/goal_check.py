#!/usr/bin/env python3
"""Say GO, WAIT or STOP for one more round of a repeated goal, from its end time and usage limits. Read-only.

Everything the round needs to decide is on the one line this prints.
Whatever cannot be checked is STOP: a limit nobody can read is a limit nobody keeps. With both limits over 100
there is none to keep, so only the end time stops the round. A host too slow to answer is WAIT, not STOP: a busy
computer passes, so the round is held back and usage is asked again later.

--pace also waits while the week is being used up faster than an even pace. --rest is for the end of a round:
it says how long to sleep before the next check, and when the next round is expected.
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

GUARD = {"week": 95, "short": 85}  # percent used from which an unattended round starts no new agents
# Seconds for all tries together, so that a slow answer gets all of it. A busy computer has taken over 45 for one.
# It ends inside the two minutes a host lets one command run.
PATIENCE = float(os.environ.get("GOAL_CHECK_PATIENCE", 100))
# Seconds from the first try to each later one, after a quick failure. Hosts have failed for over a minute and then
# answered.
RETRY = [float(at) for at in os.environ.get("GOAL_CHECK_RETRY", "30,75").split(",")]
RECHECK = 600  # seconds until usage is asked again after nobody answered in time
NAP = 6900  # seconds; under the two hours a host lets one background command run
PACE = 5  # percentage points an even weekly pace may be overrun by. A guess, not a measurement
WEEK = datetime.timedelta(days=7)
UNPACED = " · 주간 리셋 시각이 없어 속도는 확인하지 못함"


def moment(text: str) -> datetime.datetime:
    found = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return found.astimezone()  # a time without a zone is local time


def percent(value) -> float:
    number = float(value)
    if not math.isfinite(number):  # nan compares false with every limit
        raise ValueError(f"not a percentage: {value}")
    return number


class Parser(argparse.ArgumentParser):
    def error(self, message):  # a mistyped condition is a missing condition, on the same one line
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


def shown_state(found: dict, weekly: float, session: float) -> str:
    reset = found["week"]["reset"]
    return (f"주간 {found['week']['used']:g}%/{weekly:g}%" + (f"({reset:%m-%d %H:%M} 리셋)" if reset else "")
            + f" · 5시간 {found['short']['used']:g}%/{session:g}%")


def span(seconds: float) -> str:
    days, minutes = divmod(max(1, math.ceil(seconds / 60)), 1440)
    parts = zip((days, *divmod(minutes, 60)), ("일", "시간", "분"))
    return " ".join(f"{number}{unit}" for number, unit in parts if number)


def next_start(holds: list, until: datetime.datetime, now: datetime.datetime) -> str:
    """When the next round can start: after the longest of (seconds, why) that holds it back."""
    seconds, why = max(holds)
    start = now + datetime.timedelta(seconds=seconds)
    if start >= until:
        return f"다음 시작 없음(종료 일시 전에 {why}에서 풀리지 않음)"
    return f"다음 시작 예상 {start:%Y-%m-%dT%H:%M}({span(seconds)} 남음, {why})"


def seconds_to(at: datetime.datetime, now: datetime.datetime) -> int:
    return max(60, int((at - now).total_seconds()) + 60)  # a minute past it, so that the next check finds it open


def guard(provider: str, spare, now: datetime.datetime):
    """For a run that was never asked for limits: SAVE near a limit, and GO when usage cannot be read.

    --pace asks before a round starts, so there an answer that does not come in time is WAIT.
    With --pace, WAIT means this round is not started, so it names no sleep."""
    try:
        found = usage(provider)
    except (RuntimeError, TimeoutError) as error:
        if spare is not None and isinstance(error, TimeoutError):
            return "WAIT", f"{error}, 속도를 확인할 때까지 시작하지 않음"
        return "GO", f"{error}, 한도 보호 없이 진행"
    state = shown_state(found, GUARD["week"], GUARD["short"])
    shown, even = paced(found["week"], spare, now) if spare is not None and found["week"]["reset"] else (None, None)
    if spare is not None and not found["week"]["reset"]:
        state += UNPACED
    if even:
        return "WAIT", (f"주간 한도를 일정한 속도보다 빨리 씀, {even:%m-%d %H:%M}부터 진행 가능"
                        f"({span((even - now).total_seconds())} 남음) · {shown} · {state}")
    if any(found[name]["used"] >= limit for name, limit in GUARD.items()):
        return "SAVE", f"하위 에이전트를 새로 띄우지 않음 · {state}"
    return "GO", state


def minutes(value) -> float:
    number = percent(value)
    if not 0 < number <= 10080:  # a week; far more overflows a date
        raise ValueError(f"not between zero and a week: {value}")
    return number


def margin(value) -> float:
    number = percent(value)
    if number < 0:
        raise ValueError(f"below zero: {value}")
    return number


def paced(week: dict, spare: float, now: datetime.datetime):
    """What is left against what an even pace would have left, and when that pace catches up (None if within spare)."""
    left, expected = 100 - week["used"], 100 * min(1, max(0, (week["reset"] - now) / WEEK))
    even = week["reset"] - WEEK * max(0, left + spare) / 100 if left + spare < expected else None
    return f"주간 실제 잔여 {left:g}% · 기대 잔여 {expected:.3g}%", even


def judge(args, now: datetime.datetime, seen: dict):
    """The verdict and its line. seen takes what a rest needs: the usage as shown and what holds the next round."""
    missing = [flag for flag, value in (("--until", args.until), ("--weekly", args.weekly),
                                        ("--session", args.session)) if value is None]
    if missing:
        return "STOP", f"종료 조건이 없음: {', '.join(missing)}"
    try:
        until = moment(args.until)
    except ValueError:
        return "STOP", f"종료 일시를 읽지 못함: {args.until}"
    if now >= until:
        return "STOP", f"종료 일시 {until:%m-%d %H:%M}이 지남"
    try:
        found = usage(args.provider)
    except (RuntimeError, TimeoutError) as error:
        if min(args.weekly, args.session) > 100:
            seen["state"] = f"{error}, 한도 없이 진행 · 종료 {until:%m-%d %H:%M}"
            return "GO", seen["state"]
        if not isinstance(error, TimeoutError):
            return "STOP", str(error)
        seen["state"] = f"{error} · 종료 {until:%m-%d %H:%M}"
        if now + datetime.timedelta(seconds=RECHECK) >= until:
            return "STOP", f"종료 일시 전에 다시 확인할 시간이 없음 · {seen['state']}"
        seen["holds"] = [(RECHECK, "사용량 재확인")]
        return "WAIT", f"{next_start(seen['holds'], until, now)} · {seen['state']} · 다음 확인: sleep {RECHECK}"
    state = f"{shown_state(found, args.weekly, args.session)} · 종료 {until:%m-%d %H:%M}"
    holds, even = seen.setdefault("holds", []), None
    if args.pace is not None and found["week"]["reset"]:
        shown, even = paced(found["week"], args.pace, now)
        state = f"{shown} · {state}"
        if even:
            holds.append((seconds_to(even, now), "속도 조절"))
    elif args.pace is not None:
        state += UNPACED
    seen["state"] = state
    if found["week"]["used"] >= args.weekly:
        return "STOP", f"주간 한도에 닿음 · {state}"
    if found["short"]["used"] >= args.session:
        reset = found["short"]["reset"]
        if not reset:
            return "STOP", f"5시간 한도에 닿았지만 리셋 시각을 읽지 못함 · {state}"
        if reset >= until:
            return "STOP", f"5시간 한도가 종료 일시 전에 리셋되지 않음 · {state}"
        left = seconds_to(reset, now)
        holds.append((left, "5시간 한도"))
        return "WAIT", (f"5시간 한도에 닿음, {reset:%H:%M} 리셋 · {next_start(holds, until, now)} · {state}"
                        f" · 다음 확인: sleep {min(left, NAP)}")
    if even:
        if even >= until:
            return "STOP", f"주간 사용 속도가 종료 일시 전에 맞춰지지 않음 · {state}"
        left = seconds_to(even, now)
        return "WAIT", (f"주간 한도를 일정한 속도보다 빨리 씀, {even:%m-%d %H:%M}부터 진행 가능"
                        f" · {next_start(holds, until, now)} · {state} · 다음 확인: sleep {min(left, NAP)}")
    return "GO", state


def rest(length: float, until: datetime.datetime, now: datetime.datetime, seen: dict):
    """The pause after a round. One command cannot sleep past NAP, so a longer pause goes on with another --rest."""
    if now + datetime.timedelta(minutes=length) >= until:
        return "STOP", f"쉬고 나면 종료 일시 {until:%m-%d %H:%M}이 지남 · {seen['state']}"
    step = NAP / 60
    left = length - step
    more = f", 그다음 --rest {left:g}로 다시 확인" if left > 10 else ""  # a few minutes are not worth waking for
    whole = max(0, math.ceil((length - 10) / step) - 1)  # full naps before the last one, which may end early
    slept = whole * step + min(length - whole * step, step)
    holds = [*seen.get("holds", []), (math.ceil(slept * 60), "휴식")]
    return "WAIT", (f"회차 사이 휴식 {length:g}분 · {next_start(holds, until, now)} · {seen['state']}"
                    f" · 다음 확인: sleep {min(math.ceil(length * 60), NAP)}{more}")


def main() -> None:
    parser = Parser(description=__doc__.split("\n")[0])
    parser.add_argument("--until", help="종료 일시(예: '2026-12-25 11:30', 시간대가 없으면 현지 시각)")
    parser.add_argument("--weekly", type=percent, help="주간 사용률 상한(%%)")
    parser.add_argument("--session", type=percent, help="5시간 사용률 상한(%%)")
    parser.add_argument("--provider", default="claude", help="사용량을 물을 호스트: claude나 codex(기본 claude)")
    parser.add_argument("--pace", type=margin, nargs="?", const=PACE, metavar="여유",
                        help=f"주간 한도를 일정한 속도보다 이만큼(%%p, 기본 {PACE}) 넘게 앞서 쓰면 WAIT")
    parser.add_argument("--rest", type=minutes, metavar="분", help="회차를 마친 뒤 쉴 시간. STOP이 아니면 WAIT")
    parser.add_argument("--guard", action="store_true", help="한도를 정하지 않은 실행용: 한도에 가까우면 SAVE")
    args = parser.parse_args()
    if args.guard and args.rest:
        parser.error("--rest는 --guard와 함께 쓰지 않음")
    now = datetime.datetime.now().astimezone()
    seen = {}
    verdict, reason = guard(args.provider, args.pace, now) if args.guard else judge(args, now, seen)
    if args.rest and verdict != "STOP":
        verdict, reason = rest(args.rest, moment(args.until), now, seen)
    print(f"{verdict} · {now:%Y-%m-%d %H:%M} · {reason}")
    raise SystemExit({"GO": 0, "SAVE": 3, "WAIT": 3, "STOP": 1}[verdict])


if __name__ == "__main__":
    main()
