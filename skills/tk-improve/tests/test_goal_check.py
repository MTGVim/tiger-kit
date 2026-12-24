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


def ahead(**span) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(**span)).isoformat(timespec="seconds")


class GoalCheck(unittest.TestCase):
    def check(self, *flags, week=10, short=10, reset=None, output=None, tool="claude"):
        with tempfile.TemporaryDirectory() as folder:
            shown = output if output is not None else "배너\n{}\n" + json.dumps({"usage_report": {"rate_limits": {"limits": [
                {"kind": "session", "percent": short, "resets_at": reset or ahead(hours=1)},
                {"kind": "weekly_scoped", "percent": 99, "resets_at": None},
                {"kind": "weekly_all", "percent": week, "resets_at": ahead(days=2)}]}}})
            Path(folder, "out").write_text(shown)
            fake = Path(folder, tool)
            fake.write_text(f"#!/bin/sh\ncat '{folder}/out'\n")
            fake.chmod(0o755)
            done = subprocess.run([sys.executable, str(SCRIPT), *flags], capture_output=True, text=True,
                                  env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin"})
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

    def test_a_silent_wrapper_is_stopped_with_its_child(self):
        with tempfile.TemporaryDirectory() as folder:
            for tool in ("claude", "codex"):
                Path(folder, tool).write_text(f"#!/bin/sh\necho $$ >> '{folder}/pids'\nsleep 30; true\n")
                Path(folder, tool).chmod(0o755)
                start = time.monotonic()
                done = subprocess.run([sys.executable, str(SCRIPT), "--guard", "--provider", tool], text=True,
                                      capture_output=True, env={**os.environ, "PATH": f"{folder}:/usr/bin:/bin",
                                                                "GOAL_CHECK_PATIENCE": "0.5"})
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
