"""goal_check.py against stand-ins for the hosts' command lines."""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "goal_check.py"


def ahead(**span) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(**span)).isoformat(timespec="seconds")


class GoalCheck(unittest.TestCase):
    def check(self, *flags, week=10, short=10, reset=None, output=None, tool="claude",
              week_reset=None):
        with tempfile.TemporaryDirectory() as folder:
            shown = output if output is not None else "배너\n{}\n" + json.dumps({"usage_report": {"rate_limits": {"limits": [
                {"kind": "session", "percent": short, "resets_at": reset or ahead(hours=1)},
                {"kind": "weekly_scoped", "percent": 99, "resets_at": None},
                {"kind": "weekly_all", "percent": week, "resets_at": week_reset or ahead(days=2)}]}}})
            Path(folder, "out").write_text(shown)
            fake = Path(folder, tool)
            fake.write_text(f"#!/bin/sh\ncat '{folder}/out'\n")
            fake.chmod(0o755)
            done = subprocess.run([sys.executable, str(SCRIPT), *flags], capture_output=True, text=True,
                                  env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin", "GOAL_CHECK_RETRY": "0,0"})
        self.assertEqual(done.stderr, "")
        self.assertEqual(len(done.stdout.splitlines()), 1)
        return done.stdout.split(" ")[0], done.returncode, done.stdout

    def limits(self, until=None):
        return "--until", until or ahead(hours=5), "--weekly", "90", "--session", "80"

    def test_go_below_every_limit(self):
        self.assertEqual(self.check(*self.limits())[:2], ("GO", 0))

    def test_stop_without_each_condition(self):
        flags = self.limits()
        for at in range(0, 6, 2):
            verdict, code, line = self.check(*flags[:at], *flags[at + 2:])
            self.assertEqual((verdict, code), ("STOP", 1))
            self.assertIn(flags[at], line)

    def test_stop_at_end_time_and_weekly_limit(self):
        self.assertEqual(self.check(*self.limits(ahead(minutes=-1)))[0], "STOP")
        self.assertEqual(self.check(*self.limits(), week=90)[0], "STOP")
        self.assertEqual(self.check(*self.limits("내일"))[0], "STOP")

    def test_session_limit_waits_only_when_it_resets_in_time(self):
        verdict, code, line = self.check(*self.limits(), short=80)
        self.assertEqual((verdict, code), ("WAIT", 3))
        self.assertRegex(line, r"sleep 3[56]\d\d")
        self.assertIn("sleep 6900", self.check(*self.limits(), short=80, reset=ahead(hours=4))[2])
        self.assertEqual(self.check(*self.limits(), short=80, reset=ahead(hours=6))[0], "STOP")
        self.assertEqual(self.check(*self.limits(), week=95, short=95)[0], "STOP")

    def test_pace_waits_until_the_even_pace_catches_up(self):
        def paced(*flags, until=None, **usage):
            return self.check(*self.limits(until or ahead(days=6)), "--pace", *flags, **usage)
        half = ahead(days=3.5)  # an even pace has 50% left
        self.assertEqual(self.check(*self.limits(ahead(days=6)), week=60, week_reset=half)[0], "GO")  # not asked for
        self.assertEqual(paced(week=54, week_reset=half)[0], "GO")  # inside the default margin of 5
        verdict, code, line = paced(week=57, week_reset=half)
        self.assertEqual((verdict, code), ("WAIT", 3))
        self.assertIn("sleep 6900", line)
        self.assertRegex(line, r"실제 잔여 43% · 기대 잔여 (50|49\.9)%")
        self.assertRegex(paced(week=55.3, week_reset=half)[2], r"sleep (17|18|19)\d\d")  # 0.3% of a week is 30 minutes
        self.assertEqual(paced("20", week=60, week_reset=half)[0], "GO")
        self.assertEqual(paced("0", week=51, week_reset=half)[0], "WAIT")
        self.assertEqual(paced(week=80, week_reset=half, until=ahead(days=1))[0], "STOP")  # never catches up in time
        self.assertEqual(paced("--weekly", "999", week=130, week_reset=half)[0], "WAIT")
        self.assertEqual(paced(week=80, week_reset=ahead(minutes=-1))[0], "GO")  # the week has just turned
        self.assertEqual(paced("--weekly", "999", "--session", "999", output="")[0], "GO")
        for odd in ("nan", "-1"):
            self.assertEqual(paced(odd)[0], "STOP")

    def test_guard_with_pace_leaves_the_round_to_the_next_schedule(self):
        half = ahead(days=3.5)
        verdict, code, line = self.check("--guard", "--pace", week=96, week_reset=half)
        self.assertEqual((verdict, code), ("WAIT", 3))
        self.assertNotIn("sleep", line)
        self.assertEqual(self.check("--guard", "--pace", week=54, week_reset=half)[0], "GO")
        self.assertEqual(self.check("--guard", "--pace", week=54, short=85, week_reset=half)[0], "SAVE")
        self.assertEqual(self.check("--guard", week=60, week_reset=half)[0], "GO")
        self.assertEqual(self.check("--guard", "--pace", output="")[0], "GO")
        self.assertEqual(self.check("--guard", "--rest", "60")[:2], ("STOP", 1))
        no_reset = json.dumps({"usage_report": {"rate_limits": {"limits": [
            {"kind": kind, "percent": 0, "resets_at": None} for kind in ("session", "weekly_all")]}}})
        for flags in (("--guard", "--pace"), (*self.limits(), "--pace")):
            verdict, _, line = self.check(*flags, output=no_reset)
            self.assertEqual(verdict, "GO")
            self.assertIn("속도는 확인하지 못함", line)

    def test_rest_after_a_round(self):
        def rested(minutes, *flags, until=None, **usage):
            return self.check(*self.limits(until), "--rest", minutes, *flags, **usage)
        verdict, code, line = rested("60")
        self.assertEqual((verdict, code), ("WAIT", 3))
        self.assertIn("sleep 3600", line)
        two_hours = rested("120")[2]  # five minutes short, not a second command for them
        self.assertIn("sleep 6900", two_hours)
        self.assertNotIn("--rest", two_hours)
        self.assertRegex(rested("240")[2], r"sleep 6900.*--rest 125")
        self.assertIn("sleep 3600", rested("60", "--weekly", "999", "--session", "999", output="")[2])
        self.assertIn("sleep 3600", rested("60", short=80, reset=ahead(minutes=5))[2])
        self.assertEqual(rested("60", week=90)[0], "STOP")
        self.assertEqual(rested("60", until=ahead(minutes=30))[0], "STOP")
        for odd in ("0", "-5", "nan", "2시간", "1e10"):
            self.assertEqual(rested(odd)[0], "STOP")

    def test_waiting_names_the_next_start_and_the_limits(self):
        def shown(line):
            found = re.search(r"다음 시작 예상 (\d{4}-\d\d-\d\dT\d\d:\d\d)\((.+?) 남음, (.+?)\)", line)
            self.assertIsNotNone(found, line)
            start, left, why = found.groups()
            now = datetime.datetime.strptime(line.split(" · ")[1], "%Y-%m-%d %H:%M")
            at = datetime.datetime.strptime(start, "%Y-%m-%dT%H:%M")
            return round((at - now).total_seconds() / 60), left, why

        def rested(minutes, *flags, until=None, **usage):
            return self.check(*self.limits(until or ahead(days=6)), "--rest", minutes, *flags, **usage)[2]

        # longer than one nap: the end of the whole rest, the same from the first --rest and from the next
        for length, ahead_by, left in (("360", 360, "6시간"), ("245", 245, "4시간 5분")):
            line = rested(length)
            minutes, said, why = shown(line)
            self.assertEqual((said, why), (left, "휴식"))
            self.assertIn(minutes, (ahead_by, ahead_by + 1))
            self.assertIn("sleep 6900, 그다음 --rest", line)
        self.assertEqual(shown(rested("240"))[1], "3시간 50분")  # the last ten minutes are not slept
        for said in ("주간 10%/90%(", "리셋)", "5시간 10%/80%", "종료 "):
            self.assertIn(said, line)
        self.assertNotIn("기대 잔여", line)

        half = ahead(days=3.5)  # an even pace has 50% left, and 57% used with the margin of 5 catches up in about 3 hours
        line = rested("60", "--pace", week=57, week_reset=half)
        self.assertEqual(shown(line)[1:], ("3시간 22분" if "3시간 22분" in line else "3시간 23분", "속도 조절"))
        self.assertRegex(line, r"실제 잔여 43% · 기대 잔여 (50|49\.9)% · 주간 57%/90%")
        self.assertIn("sleep 3600", line)
        line = rested("60", "--pace", week=30, week_reset=half)  # within pace: the rest holds, the pace is still shown
        self.assertEqual(shown(line)[2], "휴식")
        self.assertIn("실제 잔여 70%", line)
        self.assertEqual(shown(self.check(*self.limits(ahead(days=6)), "--pace", week=57, week_reset=half)[2])[2],
                         "속도 조절")

        line = self.check(*self.limits(), short=80, reset=ahead(hours=2))[2]
        self.assertEqual((shown(line)[2], "5시간 80%/80%" in line), ("5시간 한도", True))
        line = rested("60", short=80, reset=ahead(hours=2))
        self.assertEqual(shown(line)[2], "5시간 한도")
        self.assertIn(shown(line)[1], ("2시간", "2시간 1분"))
        line = rested("60", "--pace", short=80, week=57, week_reset=half)  # the later of the two
        self.assertEqual(shown(line)[2], "속도 조절")
        verdict, _, line = self.check(*self.limits(ahead(days=1)), "--pace", short=80, week=80, week_reset=half)
        self.assertEqual(verdict, "WAIT")  # the 5-hour limit opens in time, the pace does not
        self.assertIn("다음 시작 없음(종료 일시 전에 속도 조절에서 풀리지 않음)", line)

        line = rested("60", "--weekly", "999", "--session", "999", output="")
        self.assertEqual(shown(line)[1:], ("1시간", "휴식"))
        self.assertIn("사용량을 읽지 못함", line)

        verdict, code, line = self.check(*self.limits(ahead(minutes=30)), "--rest", "60")
        self.assertEqual((verdict, code), ("STOP", 1))
        self.assertIn("주간 10%/90%", line)
        self.assertNotIn("다음 시작", line)

    def test_mistyped_conditions_stop_on_one_line(self):
        for flags in (("--weekly", "90%"), ("--weekly", "nan"), ("--until", "2026-12-24", "17:43")):
            self.assertEqual(self.check(*self.limits(), *flags)[:2], ("STOP", 1))

    def test_odd_usage_numbers(self):
        self.assertEqual(self.check(*self.limits(), week=float("nan"))[0], "STOP")
        self.assertEqual(self.check(*self.limits(), week="99")[0], "STOP")
        self.assertEqual(self.check("--guard", week="99")[0], "SAVE")

    def test_unreadable_usage_stops(self):
        for output in ("", '{"usage_report": null}', '{"usage_report": {"rate_limits": {"limits": [{"kind": "session", '
                       '"percent": 1, "resets_at": null}]}}}'):
            self.assertEqual(self.check(*self.limits(), output=output)[0], "STOP")
        self.assertEqual(self.check(*self.limits(), "--provider", "hermes")[0], "STOP")
        self.assertEqual(self.check("--guard", "--provider", "hermes")[0], "GO")

    def test_lifted_limits_go_on_without_usage_until_the_end_time(self):
        def lifted(weekly, session, until=None):
            return self.check("--until", until or ahead(hours=5), "--weekly", weekly, "--session", session, output="")
        verdict, code, line = lifted("999", "999")
        self.assertEqual((verdict, code), ("GO", 0))
        self.assertIn("사용량을 읽지 못함", line)
        self.assertEqual(lifted("999", "999", ahead(minutes=-1))[0], "STOP")
        for one_kept in (("999", "80"), ("90", "999"), ("100", "999"), ("999", "100")):
            self.assertEqual(lifted(*one_kept)[0], "STOP")

    def test_a_passing_failure_is_read_again_later_and_a_lasting_one_is_not(self):
        good = json.dumps({"usage_report": {"rate_limits": {"limits": [
            {"kind": kind, "percent": 10, "resets_at": ahead(hours=1)} for kind in ("session", "weekly_all")]}}})
        empty, other_plan = '{"usage_report": {"rate_limits": null}}', '{"usage_report": {"rate_limits": {"limits": []}}}'
        no_report = '{"type": "result", "result": "Estimated cost"}'  # a login the host has no limits for
        lost = '{"id": 2, "error": {"code": -32603, "message": "failed to fetch"}}'
        for tool, answers, verdict, reads, said in (
                ("claude", (empty, empty, good), "GO", 3, "주간 10%"), ("claude", (empty,) * 3, "STOP", 3, "NoneType"),
                ("claude", (other_plan, good, good), "STOP", 1, "KeyError"),
                ("claude", (no_report, good, good), "STOP", 1, "KeyError"),
                ("claude", ('{"type": "result", "is_error": true}', good, good), "GO", 2, "주간 10%"),
                ("codex", (lost,) * 3, "STOP", 3, "failed to fetch")):
            with tempfile.TemporaryDirectory() as folder:
                for at, answer in enumerate(answers, 1):
                    Path(folder, f"out{at}").write_text(answer + "\n")
                Path(folder, tool).write_text(f"#!/bin/sh\necho x >> '{folder}/reads'\n"
                                              "read a; read b; read c\n"  # what the script sends to codex
                                              f"cat '{folder}/out'$(($(wc -l < '{folder}/reads')))\n")
                Path(folder, tool).chmod(0o755)
                start = time.monotonic()
                done = subprocess.run([sys.executable, str(SCRIPT), *self.limits(), "--provider", tool],
                                      capture_output=True, text=True,
                                      env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin", "GOAL_CHECK_RETRY": "1,2"})
                took = time.monotonic() - start
                self.assertEqual((done.stdout.split(" ")[0], done.stderr), (verdict, ""))
                self.assertIn(said, done.stdout)
                self.assertEqual(len(Path(folder, "reads").read_text().splitlines()), reads)
                if reads == 3:
                    self.assertGreaterEqual(took, 2)

    def test_waiting_fits_in_one_command_and_a_missing_command_is_not_waited_for(self):
        shown = subprocess.run([sys.executable, "-c", "import goal_check as g; print(g.PATIENCE, g.RETRY[-1])"],
                               capture_output=True, text=True, cwd=SCRIPT.parent, env={"PYTHONDONTWRITEBYTECODE": "1"})
        patience, last_try = map(float, shown.stdout.split())
        self.assertLessEqual(patience, 100)
        self.assertLess(last_try, patience)
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(SCRIPT), "--guard"], capture_output=True, text=True, timeout=20,
                                  env={"PATH": folder})  # with the real waits
        self.assertIn("FileNotFoundError", done.stdout)

    def test_a_slow_answer_is_waited_for_and_no_answer_holds_the_round_back(self):
        good = json.dumps({"usage_report": {"rate_limits": {"limits": [
            {"kind": kind, "percent": 10, "resets_at": ahead(hours=1)} for kind in ("session", "weekly_all")]}}})

        def asked(body, *flags, until=None, patience="2", retry="0.2,0.4"):
            with tempfile.TemporaryDirectory() as folder:
                Path(folder, "out").write_text(good + "\n")
                Path(folder, "claude").write_text(f"#!/bin/sh\necho x >> '{folder}/reads'\n"
                                                  + body.format(out=f"{folder}/out", reads=f"{folder}/reads"))
                Path(folder, "claude").chmod(0o755)
                done = subprocess.run([sys.executable, str(SCRIPT), *self.limits(until), *flags], text=True,
                                      capture_output=True, env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin",
                                                                "GOAL_CHECK_PATIENCE": patience,
                                                                "GOAL_CHECK_RETRY": retry})
                self.assertEqual((done.stderr, len(done.stdout.splitlines())), ("", 1))
                return done.stdout.split(" ")[0], done.stdout, len(Path(folder, "reads").read_text().split())

        # slower than every retry time, and still one try with all the time there is
        verdict, line, reads = asked("sleep 1.5; cat '{out}'\n", patience="10")
        self.assertEqual((verdict, reads), ("GO", 1), line)
        half_a_line = "printf '{{\"usage_report\"'; sleep 30\n"
        failed_before = "[ $(wc -l < '{reads}') -gt 1 ] || exit 1\nsleep 30\n"
        for silent in ("sleep 30\n", half_a_line, failed_before):
            verdict, line, _ = asked(silent)
            self.assertEqual(verdict, "WAIT", line)
            self.assertIn("시간 초과: 2초", line)
            self.assertRegex(line, r"다음 시작 예상 \S+\(10분 남음, 사용량 재확인\).*sleep 600$")
        start = time.monotonic()  # a late retry gets what is left of the time, not all of it again
        self.assertEqual(asked(failed_before, patience="4", retry="3.6")[0], "WAIT")
        self.assertLess(time.monotonic() - start, 6.5)
        verdict, line, _ = asked("sleep 30\n", "--rest", "60")
        self.assertEqual(verdict, "WAIT")
        self.assertRegex(line, r"휴식 60분.*시간 초과.*sleep 3600$")
        self.assertEqual(asked("sleep 30\n", until=ahead(minutes=8))[0], "STOP")
        self.assertEqual(asked("sleep 30\n", "--weekly", "999", "--session", "999")[0], "GO")  # no limit to keep
        self.assertEqual(asked("sleep 30\n", "--guard")[0], "GO")
        verdict, line, _ = asked("sleep 30\n", "--guard", "--pace")
        self.assertEqual(verdict, "WAIT")
        self.assertNotIn("sleep", line)

    def test_a_silent_wrapper_is_stopped_with_its_child(self):
        with tempfile.TemporaryDirectory() as folder:
            for tool in ("claude", "codex"):
                Path(folder, tool).write_text(f"#!/bin/sh\necho $$ >> '{folder}/pids'\nsleep 30; true\n")
                Path(folder, tool).chmod(0o755)
                start = time.monotonic()
                done = subprocess.run([sys.executable, str(SCRIPT), "--guard", "--provider", tool], text=True,
                                      capture_output=True, env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin",
                                                                "GOAL_CHECK_PATIENCE": "0.5", "GOAL_CHECK_RETRY": "0,0"})
                self.assertEqual((done.stdout[:2], done.stderr), ("GO", ""))
                self.assertLess(time.monotonic() - start, 10)
            for group in Path(folder, "pids").read_text().split():
                with self.assertRaises(OSError):
                    os.killpg(int(group), 0)

    def test_codex_windows_are_told_apart_by_length(self):
        def answer(*windows):
            rows = [{"usedPercent": used, "windowDurationMins": length, "resetsAt": 4102444800}
                    for used, length in windows] + [None]
            return '{"id": 1}\n{"method": "x"}\n' + json.dumps(
                {"id": 2, "result": {"rateLimits": {"primary": rows[0], "secondary": rows[1]}}}) + "\n"
        flags = (*self.limits(), "--provider", "codex")
        self.assertEqual(self.check(*flags, tool="codex", output=answer((10, 300), (20, 10080)))[0], "GO")
        self.assertIn("주간 95%/90%", self.check(*flags, tool="codex", output=answer((95, 10080), (5, 300)))[2])
        self.assertEqual(self.check(*flags, tool="codex", output=answer((8, 43200)))[0], "STOP")  # monthly plan

    def test_guard_saves_near_a_limit_and_goes_on_when_unreadable(self):
        self.assertEqual(self.check("--guard", week=94, short=84)[:2], ("GO", 0))
        self.assertEqual(self.check("--guard", short=85)[:2], ("SAVE", 3))
        self.assertEqual(self.check("--guard", week=95)[:2], ("SAVE", 3))
        self.assertEqual(self.check("--guard", output="")[:2], ("GO", 0))


if __name__ == "__main__":
    unittest.main()
