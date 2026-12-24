"""goal_check.py against a stand-in codexbar."""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "goal_check.py"


def ahead(**span) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(**span)).isoformat(timespec="seconds")


class GoalCheck(unittest.TestCase):
    def check(self, *flags, week=10, short=10, reset=None, output=None):
        with tempfile.TemporaryDirectory() as folder:
            shown = output if output is not None else json.dumps([{"usage": {
                "primary": {"usedPercent": short, "resetsAt": reset or ahead(hours=1)},
                "secondary": {"usedPercent": week, "resetsAt": ahead(days=2)}}}])
            Path(folder, "out").write_text(shown)
            fake = Path(folder, "codexbar")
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
        for output in ("", "[]", '[{"usage": {"primary": null, "secondary": {"usedPercent": 1}}}]'):
            self.assertEqual(self.check(*self.limits(), output=output)[0], "STOP")

    def test_guard_saves_near_a_limit_and_goes_on_when_unreadable(self):
        self.assertEqual(self.check("--guard", week=94, short=84)[:2], ("GO", 0))
        self.assertEqual(self.check("--guard", short=85)[:2], ("SAVE", 3))
        self.assertEqual(self.check("--guard", week=95)[:2], ("SAVE", 3))
        self.assertEqual(self.check("--guard", output="")[:2], ("GO", 0))


if __name__ == "__main__":
    unittest.main()
