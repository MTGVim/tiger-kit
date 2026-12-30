"""card_note.py against a stand-in for the Orca command line."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "card_note.py"
FAKE = """#!{python}
import json, sys
from pathlib import Path
here, args = Path({folder!r}), sys.argv[1:]
with open(here / "calls", "a") as calls:
    calls.write(json.dumps(args) + "\\n")
comment = (here / "comment").read_text()
if args[1] == "set":
    (here / "comment").write_text(args[args.index("--comment") + 1])
print(json.dumps({{"result": {{"worktree": {{"id": "repo::/from-cwd", "comment": comment}},
                              "places": [{{"worktreeId": "repo::/from-chat"}}]}}}}))
"""


class CardNote(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name, "with space")  # the real command line lives under "Application Support"
        self.folder.mkdir()
        self.cli = self.folder / "orca"
        self.cli.write_text(FAKE.format(python=sys.executable, folder=str(self.folder)))
        self.cli.chmod(0o755)
        self.card("")

    def card(self, text=None):
        if text is not None:
            (self.folder / "comment").write_text(text)
        return (self.folder / "comment").read_text()

    def note(self, *args, env=None):
        clean = {name: value for name, value in os.environ.items() if not name.startswith("ORCA_")}
        env = {"ORCA_CLI_COMMAND": str(self.cli), "ORCA_AGENT_SESSION_ID": "s1"} if env is None else env
        done = subprocess.run([sys.executable, str(SCRIPT), "/loops/" + args[0] + ".md", *args[1:]],
                              capture_output=True, text=True, env={**clean, **env})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def calls(self):
        log = self.folder / "calls"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def test_outside_orca_nothing_is_run(self):
        self.assertEqual(self.note("quest", "회차 중", env={}), "")
        self.assertEqual(self.calls(), [])

    def test_two_loops_keep_their_own_lines(self):
        self.note("quest", "쉬는 중 · 다음 2026-12-30T14:31")
        self.note("gym", "회차 중")
        self.assertEqual(self.card(), "쉬는 중 · 다음 2026-12-30T14:31 · 반복 quest\n회차 중 · 반복 gym")
        self.note("quest", "회차 중")
        self.assertEqual(self.card(), "회차 중 · 반복 gym\n회차 중 · 반복 quest")
        self.note("quest")
        self.assertEqual(self.card(), "회차 중 · 반복 gym")
        self.note("gym")
        self.assertEqual(self.card(), "")

    def test_a_users_memo_is_left_alone(self):
        for memo in ("내일 리뷰", "회차 중 · 반복 quest\n내일 리뷰", "회차 중 · 반복 quest 다음에 볼 것\n메모"):
            self.card(memo)
            for note in (("회차 중",), ()):
                self.assertIn("사용자가 쓴 메모", self.note("quest", *note))
                self.assertEqual(self.card(), memo)
        self.assertNotIn("set", [call[1] for call in self.calls()])

    def test_the_card_is_the_sessions_own(self):
        def chosen(env):
            (self.folder / "calls").unlink(missing_ok=True)
            self.card("")
            self.note("quest", "회차 중", env={"ORCA_CLI_COMMAND": str(self.cli), **env})
            return next(call for call in self.calls() if call[1] == "set")[3]

        self.assertEqual(chosen({"ORCA_WORKTREE_ID": "repo::/from-terminal", "ORCA_AGENT_SESSION_ID": "s1"}),
                         "id:repo::/from-terminal")
        self.assertEqual(chosen({"ORCA_AGENT_SESSION_ID": "s1"}), "id:repo::/from-chat")
        self.assertEqual(chosen({}), "id:repo::/from-cwd")

    def test_failures_and_odd_words_do_not_stop_the_loop(self):
        self.assertIn("문구 형식", self.note("quest", "끝"))
        self.assertIn("메모를 쓰지 못함", self.note("quest", "회차 중", env={"ORCA_CLI_COMMAND": "/no/such/orca"}))
        self.cli.write_text("#!/bin/sh\nexit 1\n")
        self.assertIn("메모를 쓰지 못함", self.note("quest", "회차 중"))


if __name__ == "__main__":
    unittest.main()
