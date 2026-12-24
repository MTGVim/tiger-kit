"""Run mutation_run.py against a disposable file: the original must come back however the run ends."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).with_name("mutation_run.py")
SOURCE = b"def check(x):\r\n    if x < 0:\r\n        return False\r\n    return True\r\n# tail"
# Passes on the original; a mutant containing HANG records its pid and sleeps.
CHECK = """import os, pathlib, sys, time
text = pathlib.Path('code.py').read_text()
if 'HANG' in text:
    pathlib.Path('pid').write_text(str(os.getpid()))
    time.sleep(30)
sys.exit('if x < 0' not in text)
"""


class MutationRun(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.code = self.root / "code.py"
        self.code.write_bytes(SOURCE)
        self.code.chmod(0o754)
        (self.root / "check.py").write_text(CHECK)
        self.copy = self.root / "code.py.mutation-orig"

    def command(self, *rows, options=()):
        listing = [dict(file="code.py", old=old, new=new) for old, new in rows]
        (self.root / "mutations.json").write_text(json.dumps(listing))
        return [sys.executable, "-B", str(SCRIPT), *options, "mutations.json", "--", sys.executable, "check.py"]

    def run_helper(self, *rows, options=()):
        done = subprocess.run(self.command(*rows, options=options), cwd=self.root, capture_output=True,
                              text=True, timeout=60)
        return done.returncode, json.loads(done.stdout)

    def assert_restored(self):
        self.assertEqual(self.code.read_bytes(), SOURCE)
        self.assertEqual(self.code.stat().st_mode & 0o777, 0o754)
        self.assertFalse(self.copy.exists())

    def test_reports_only_survivors(self):
        code, result = self.run_helper(("x < 0", "x < 1"), ("return True", "return None"))
        self.assertEqual((code, result["total"]), (1, 2))
        self.assertEqual([row["new"] for row in result["survived"]], ["return None"])
        self.assert_restored()
        self.assertEqual(self.run_helper(("x < 0", "x < 1"))[0], 0)

    def test_timeout_restores(self):
        code, result = self.run_helper(("return True", "return HANG"), options=("--timeout", "2"))
        self.assertEqual((code, len(result["timed_out"])), (1, 1))
        self.assert_restored()

    def test_blocks_without_changing_anything(self):
        for rows in ((("return", "x"),), (("absent", "x"),), (("x < 0", "x < 1"), ("x", "y"))):
            self.assertEqual(self.run_helper(*rows)[0], 2, rows)
        (self.root / "check.py").write_text("raise SystemExit(1)")
        self.assertEqual(self.run_helper(("x < 0", "x < 1"))[0], 2)
        self.assert_restored()

    def start_hanging(self):
        helper = subprocess.Popen(self.command(("return True", "return HANG")), cwd=self.root,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        marker = self.root / "pid"
        deadline = time.monotonic() + 30
        while not (marker.exists() and marker.read_text()):
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)
        return helper, int(marker.read_text())

    def test_signals_restore_and_stop_the_test_process(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(number=number):
                helper, child = self.start_hanging()
                helper.send_signal(number)
                self.assertEqual(helper.wait(timeout=30), 128 + number)
                self.assert_restored()
                with self.assertRaises(ProcessLookupError):
                    os.kill(child, 0)
                (self.root / "pid").unlink()

    def test_copy_left_by_a_killed_run_is_reported_next_time(self):
        helper, child = self.start_hanging()
        helper.kill()
        helper.wait(timeout=30)
        os.kill(child, signal.SIGKILL)
        self.assertEqual(self.copy.read_bytes(), SOURCE)
        self.assertEqual(self.copy.stat().st_mode & 0o777, 0o754)
        code, result = self.run_helper(("x < 0", "x < 1"))
        self.assertEqual(code, 2)
        self.assertIn(str(self.copy), result["error"])
        self.assertEqual(self.copy.read_bytes(), SOURCE)
        # In a repository a run that lists only other files reports it too.
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / "other.py").write_text("y = 1")
        command = self.command()
        (self.root / "mutations.json").write_text(json.dumps([{"file": "other.py", "old": "y = 1", "new": "y = 2"}]))
        done = subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 2)
        self.assertIn(str(self.copy), json.loads(done.stdout)["error"])


if __name__ == "__main__":
    unittest.main()
