"""goal_check.py against stand-ins for the hosts' command lines."""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "goal_check.py"


def usage_line(week=10, short=10, reset=True) -> str:
    at = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=2)).isoformat(timespec="seconds")
    return json.dumps({"usage_report": {"rate_limits": {"limits": [
        {"kind": "session", "percent": short, "resets_at": at if reset else None},
        {"kind": "weekly_scoped", "percent": 99, "resets_at": None},
        {"kind": "weekly_all", "percent": week, "resets_at": at if reset else None}]}}}) + "\n"


class GoalCheck(unittest.TestCase):
    def check(self, *answers, body=None, tool="claude", flags=(), patience="100", retry="0,0"):
        """Each read of the stand-in prints the next answer, or runs body."""
        with tempfile.TemporaryDirectory() as folder:
            for at, answer in enumerate(answers, 1):
                Path(folder, f"out{at}").write_text(answer)
            Path(folder, tool).write_text(
                f"#!/bin/sh\ncd '{folder}'; echo $$ >> reads\n" + ("read a; read b; read c\n" if tool == "codex" else "")
                + (body or "cat out$(($(wc -l < reads)))\n"))
            Path(folder, tool).chmod(0o755)
            start = time.monotonic()
            done = subprocess.run([sys.executable, str(SCRIPT), "--provider", tool, *flags], text=True,
                                  capture_output=True, env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin",
                                                            "GOAL_CHECK_PATIENCE": patience, "GOAL_CHECK_RETRY": retry})
            self.took = time.monotonic() - start
            reads = Path(folder, "reads")
            self.groups = reads.read_text().split() if reads.exists() else []
        self.assertEqual((done.stderr, len(done.stdout.splitlines())), ("", 1))
        return done.stdout.split(" ")[0], done.returncode, done.stdout

    def test_saves_near_a_limit(self):
        self.assertEqual(self.check("배너\n{}\n" + usage_line(94, 84))[:2], ("GO", 0))
        self.assertEqual(self.check(usage_line(short=85))[:2], ("SAVE", 3))
        verdict, code, line = self.check(usage_line(week="95"))
        self.assertEqual((verdict, code), ("SAVE", 3))
        self.assertRegex(line, r"주간 95%/95%\(\d\d-\d\d \d\d:\d\d 리셋\) · 5시간 10%/85%")
        self.assertNotIn("리셋", self.check(usage_line(reset=False))[2])

    def test_unreadable_usage_goes_on_and_says_so(self):
        for output in ("", '{"usage_report": null}\n', usage_line(week=float("nan"))):
            verdict, code, line = self.check(*[output] * 3)
            self.assertEqual((verdict, code), ("GO", 0))
            self.assertIn("한도 보호 없이 진행", line)

    def test_flags_of_the_retired_loop_stop_it(self):
        for flags in (("--until", "2099-01-01T00:00", "--weekly", "90", "--session", "80", "--pace"),
                      ("--rest", "120"), ("--guard", "--pace")):
            self.assertEqual(self.check(usage_line(), flags=flags)[:2], ("STOP", 1))
            self.assertEqual(self.groups, [])

    def test_a_passing_failure_is_read_again_later_and_a_lasting_one_is_not(self):
        empty, other_plan = '{"usage_report": {"rate_limits": null}}\n', '{"usage_report": {"rate_limits": {"limits": []}}}\n'
        no_report = '{"type": "result", "result": "Estimated cost"}\n'  # a login the host has no limits for
        lost = '{"id": 2, "error": {"code": -32603, "message": "failed to fetch"}}\n'
        good = usage_line()
        for tool, answers, reads, said in (
                ("claude", (empty, empty, good), 3, "주간 10%"), ("claude", (empty,) * 3, 3, "NoneType"),
                ("claude", (other_plan, good, good), 1, "KeyError"), ("claude", (no_report, good, good), 1, "KeyError"),
                ("claude", ('{"type": "result", "is_error": true}\n', good, good), 2, "주간 10%"),
                ("codex", (lost,) * 3, 3, "failed to fetch")):
            line = self.check(*answers, tool=tool, retry="1,2")[2]
            self.assertIn(said, line)
            self.assertEqual(len(self.groups), reads)
            if reads == 3:
                self.assertGreaterEqual(self.took, 2)

    def test_waiting_fits_in_one_command_and_a_missing_command_is_not_waited_for(self):
        shown = subprocess.run([sys.executable, "-c", "import goal_check as g; print(g.PATIENCE, g.RETRY[-1])"],
                               capture_output=True, text=True, cwd=SCRIPT.parent, env={"PYTHONDONTWRITEBYTECODE": "1"})
        patience, last_try = map(float, shown.stdout.split())
        self.assertLessEqual(patience, 100)
        self.assertLess(last_try, patience)
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, timeout=20,
                                  env={"PATH": folder})  # with the real waits
        self.assertIn("FileNotFoundError", done.stdout)

    def test_a_slow_answer_is_waited_for_and_no_answer_is_not_a_limit(self):
        # slower than every retry time, and still one try with all the time there is
        verdict, _, line = self.check(usage_line(week=96), body="sleep 1.5; cat out1\n", patience="10", retry="0.2,0.4")
        self.assertEqual((verdict, len(self.groups)), ("SAVE", 1), line)
        failed_before = "[ $(wc -l < reads) -gt 1 ] || exit 1\nsleep 30\n"
        for silent in ("sleep 30\n", "printf '{\"usage_report\"'; sleep 30\n", failed_before):
            verdict, code, line = self.check(body=silent, patience="2", retry="0.2,0.4")
            self.assertEqual((verdict, code), ("GO", 0))
            self.assertIn("시간 초과: 2초 안에 답이 없음), 한도 보호 없이 진행", line)
        self.check(body=failed_before, patience="4", retry="3.6")  # a late retry gets only what is left of the time
        self.assertLess(self.took, 6.5)

    def test_a_silent_wrapper_is_stopped_with_its_child(self):
        for tool in ("claude", "codex"):
            self.check(body="sleep 30; true\n", tool=tool, patience="0.5")
            self.assertLess(self.took, 10)
            for group in self.groups:
                with self.assertRaises(OSError):
                    os.killpg(int(group), 0)

    def test_codex_windows_are_told_apart_by_length(self):
        def answer(*windows):
            rows = [{"usedPercent": used, "windowDurationMins": length, "resetsAt": 4102444800}
                    for used, length in windows] + [None]
            return '{"id": 1}\n{"method": "x"}\n' + json.dumps(
                {"id": 2, "result": {"rateLimits": {"primary": rows[0], "secondary": rows[1]}}}) + "\n"
        self.assertEqual(self.check(answer((90, 10080), (5, 300)), tool="codex")[0], "GO")
        self.assertEqual(self.check(answer((90, 300), (20, 10080)), tool="codex")[0], "SAVE")
        self.assertIn("KeyError", self.check(answer((8, 43200)), tool="codex")[2])  # monthly plan


if __name__ == "__main__":
    unittest.main()
