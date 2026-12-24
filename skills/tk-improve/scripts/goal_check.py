#!/usr/bin/env python3
"""Say GO, WAIT or STOP for one more round of a repeated goal, from its end time and usage limits. Read-only.

The host's goal judge only sees the conversation, so everything it needs is on the one line this prints.
Whatever cannot be checked is STOP: a limit nobody can read is a limit nobody keeps.
"""
import argparse
import datetime
import json
import math
import subprocess
import time

GUARD = {"secondary": 95, "primary": 85}  # percent used from which an unattended round starts no new agents
NAP = 6900  # seconds; under the two hours a host lets one background command run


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


def usage(provider: str) -> dict:
    """{'primary': 5-hour window, 'secondary': weekly window} as CodexBar reports them."""
    # shortcut: CodexBar is the only source; add another when a host without it needs a repeated goal.
    problem = None
    for attempt in range(2):
        if attempt:
            time.sleep(1)
        try:
            shown = subprocess.run(["codexbar", "usage", "--provider", provider, "--format", "json"],
                                   capture_output=True, text=True, timeout=60)
            found = json.loads(shown.stdout)[0]["usage"]
            for window in ("primary", "secondary"):
                found[window]["usedPercent"] = percent(found[window]["usedPercent"])
            return found
        except (OSError, ValueError, LookupError, TypeError, subprocess.TimeoutExpired) as error:
            problem = error
    raise RuntimeError(f"사용량을 읽지 못함({type(problem).__name__})")


def guard(provider: str):
    """For a run that was never asked for limits: SAVE near a limit, and GO when usage cannot be read."""
    try:
        found = usage(provider)
    except RuntimeError as error:
        return "GO", f"{error}, 한도 보호 없이 진행"
    week, short = found["secondary"]["usedPercent"], found["primary"]["usedPercent"]
    state = f"주간 {week:g}%/{GUARD['secondary']}% · 5시간 {short:g}%/{GUARD['primary']}%"
    if week >= GUARD["secondary"] or short >= GUARD["primary"]:
        return "SAVE", f"하위 에이전트를 새로 띄우지 않음 · {state}"
    return "GO", state


def judge(args, now: datetime.datetime):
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
    except RuntimeError as error:
        return "STOP", str(error)
    short, week = found["primary"], found["secondary"]
    state = (f"주간 {week['usedPercent']:g}%/{args.weekly:g}% · 5시간 {short['usedPercent']:g}%/{args.session:g}%"
             f" · 종료 {until:%m-%d %H:%M}")
    if week["usedPercent"] >= args.weekly:
        return "STOP", f"주간 한도에 닿음 · {state}"
    if short["usedPercent"] >= args.session:
        try:
            reset = moment(short["resetsAt"])
        except (KeyError, TypeError, AttributeError, ValueError):
            return "STOP", f"5시간 한도에 닿았지만 리셋 시각을 읽지 못함 · {state}"
        if reset >= until:
            return "STOP", f"5시간 한도가 종료 일시 전에 리셋되지 않음 · {state}"
        left = max(60, int((reset - now).total_seconds()) + 60)
        return "WAIT", f"5시간 한도에 닿음, {reset:%H:%M} 리셋 · {state} · 다음 확인: sleep {min(left, NAP)}"
    return "GO", state


def main() -> None:
    parser = Parser(description=__doc__.split("\n")[0])
    parser.add_argument("--until", help="종료 일시(예: '2026-12-25 11:30', 시간대가 없으면 현지 시각)")
    parser.add_argument("--weekly", type=percent, help="주간 사용률 상한(%%)")
    parser.add_argument("--session", type=percent, help="5시간 사용률 상한(%%)")
    parser.add_argument("--provider", default="claude", help="codexbar의 제공자 이름(기본 claude)")
    parser.add_argument("--guard", action="store_true", help="한도를 정하지 않은 실행용: 한도에 가까우면 SAVE")
    args = parser.parse_args()
    now = datetime.datetime.now().astimezone()
    verdict, reason = guard(args.provider) if args.guard else judge(args, now)
    print(f"{verdict} · {now:%Y-%m-%d %H:%M} · {reason}")
    raise SystemExit({"GO": 0, "SAVE": 3, "WAIT": 3, "STOP": 1}[verdict])


if __name__ == "__main__":
    main()
