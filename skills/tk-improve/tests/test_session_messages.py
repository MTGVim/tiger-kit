"""session_messages.py against hand-made Claude Code session logs."""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "session_messages.py"
sys.path.insert(0, str(SCRIPT.parent))
import session_messages  # noqa: E402
NOW = datetime.datetime.now(datetime.timezone.utc)
KEY = "Abcdefghij0123456789Abcdefghij0123456789"


def at(minutes):
    return (NOW - datetime.timedelta(minutes=minutes)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def user(ident, text, minutes=30, **more):
    return {"type": "user", "uuid": ident, "timestamp": at(minutes), "cwd": "/w/alpha/wt", "entrypoint": "cli",
            "message": {"content": text}, **more}


def queued(ident, text, minutes=20, **more):
    return {"type": "attachment", "uuid": ident, "timestamp": at(minutes), "cwd": "/w/alpha/wt",
            "attachment": {"type": "queued_command", "commandMode": "prompt", "prompt": text, **more}}


LOG = [
    user("u1", "/wtd"), user("u2", "/wtd", 29),  # the same words twice are two requests
    user("u3", "<command-name>/tk-review</command-name><command-args>PR 7</command-args>본문BODY"),
    user("u4", "숨김1", isMeta=True), user("u5", "숨김2", isCompactSummary=True), user("u6", "숨김3", isSidechain=True),
    user("u7", "숨김4", hookFeedback=True), user("u8", "숨김5", origin={"kind": "task-notification"}),
    user("u9", "<task-notification>숨김6"), user("u10", "지난달", 60 * 24 * 40),
    user("u11", f"키는 {KEY} token=hunter2x"),
    queued("q1", "끼어든 말"), queued("q2", "/wtd", 31),  # stored again as u1
    queued("q4", "/tk-docs 하고 /tmp 와 /tmp/x.log 봐 줘 \ud800"), queued("q3", "숨김7", origin={"kind": "peer"}),
    {**user("a1", [{"type": "tool_result", "tool_use_id": "t"}]), "toolUseResult": {"answers": {"할까요?": "네"}}},
    {"type": "assistant", "timestamp": at(10), "uuid": "s1", "cwd": "/w/alpha/wt",
     "message": {"content": [{"type": "tool_use", "id": "k1", "name": "Skill", "input": {"skill": "wtd"}}]}},
]


class SessionMessages(unittest.TestCase):
    def run_on(self, *flags):
        with tempfile.TemporaryDirectory() as home:
            for age, (name, records) in enumerate((("one", LOG), ("copy", LOG[:2]), ("bot", [{**user("b1", "자동"), "entrypoint": "sdk-cli"}]),
                                  ("fork", [user("f1", "/wtd", forkedFrom={"messageUuid": "u1"})]))):
                path = Path(home, "projects", "p", f"{name}.jsonl")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("not json\n" + "\n".join(json.dumps(item) for item in records))
                os.utime(path, (NOW.timestamp() + age,) * 2)  # logs are read oldest first; one tick would tie them
            done = subprocess.run([sys.executable, str(SCRIPT), *flags], capture_output=True, text=True, check=True,
                                  env={**os.environ, "CLAUDE_CONFIG_DIR": home})
        return done.stdout

    def test_each_message_once_with_queued_words_and_answers(self):
        shown = self.run_on()
        self.assertEqual(shown.count("] /wtd"), 2)
        for text in ("/tk-review PR 7", "끼어듦 [alpha/wt] 끼어든 말", "답 [alpha/wt] 네 ← 할까요?", "# 7건"):
            self.assertIn(text, shown)
        for text in ("숨김", "지난달", "BODY", "자동", KEY, "hunter2x"):
            self.assertNotIn(text, shown)

    def test_host_messages_and_quotes_are_not_the_users_words(self):
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home, "projects", "p")
            folder.mkdir(parents=True)
            Path(folder, "one.jsonl").write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in (
                user("h1", "[T3 Code: 예약] 알림"), user("h2", "봐줘<assistant_citations>인용</assistant_citations>"))))
            Path(folder, "gone.jsonl").symlink_to(Path(home, "deleted"))  # a session deleted while the list is made
            shown = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, check=True,
                                   env={**os.environ, "CLAUDE_CONFIG_DIR": home}).stdout
        self.assertIn("자동 [alpha/wt] [T3 Code: 예약] 알림", shown)
        self.assertIn("말 [alpha/wt] 봐줘\n", shown)
        self.assertNotIn("인용", shown)
        for quoted in ("", "\n<assistant_citations>\nQ\n</assistant_citations>"):
            self.assertEqual(session_messages.spoken("<assistant_citations> 태그를 잘라 줘" + quoted), "<assistant_citations> 태그를 잘라 줘")
        twice = [("2026-01-01T00:00:00Z", "s", "끼어듦", "/w", "[Orca] 알림"), ("2026-01-01T00:01:00Z", "s", "자동", "/w", "[Orca] 알림")]
        self.assertEqual(session_messages.once(twice), twice[1:])
        self.assertEqual(session_messages.once(twice[:1])[0][2], "자동")

    def test_same_words_hours_apart_are_two_messages(self):
        rows = [("2026-01-01T00:00:00Z", "s", "말", "/w", "계속"), ("2026-01-01T05:00:00Z", "s", "끼어듦", "/w", "계속")]
        self.assertEqual(session_messages.once(rows), rows)

    def test_credentials_are_masked_and_words_are_not(self):
        for text, secret in (
                ('{"password": "Fake-pass-1", "accessToken": "fakeopaque123456"}', "Fake-pass-1 fakeopaque123456"),
                ("AWS_SECRET_ACCESS_KEY=fake/abc+def", "fake/abc+def"), ("AKIAFAKEFAKEFAKE1234", "AKIAFAKEFAKEFAKE1234"),
                ("Authorization: Bearer 0123456789abcdef0123", "0123456789abcdef0123"),
                ("Authorization: Basic ZmFrZTpmYWtl", "ZmFrZTpmYWtl"), ("bearer abcdef0123456789", "abcdef0123456789"),
                ("postgres://admin:FakeP4ss@host/x", "FakeP4ss"), ('token="fake one two" 끝', "one"),
                ("https://hooks.slack.com/services/T0/B0/fake", "services"), ("X_API_KEY: fake9", "fake9"),
                ("-----BEGIN RSA PRIVATE KEY-----\nZmFrZQ\n-----END RSA PRIVATE KEY-----", "ZmFrZQ"),
                ('{\\"password\\": \\"fake esc two\\"}', "esc two"), ('token = "a \\"b9\\" c9"', "b9 c9"),
                ("tokens=Fake9abc client_secrets: Fake8 secretkey=Fake7", "Fake9abc Fake8 Fake7"),
                ("Authorization: Token fake0123456789", "fake0123456789"), ("https://u:fake@P4@host", "fake P4"),
                ("ghp_fake0123456789ab sk-fake-0123456789", "ghp_fake0123456789ab sk-fake-0123456789")):
            shown = session_messages.spoken(text)
            self.assertIn("<가림>", shown)
            for part in secret.split():
                self.assertNotIn(part, shown)
        for text in ("skill-evaluation 기준", "skeleton-loading-state 고쳐", "ghost-writer-settings", "https://a.b/c:d 봐",
                     "tokenizer: tiktoken", "secretary: 김"):
            self.assertEqual(session_messages.spoken(text), text)

    def test_long_pasted_lines_do_not_stall(self):
        start = time.monotonic()
        for unit in ("token", "token_", "sk-", "=", "aB1=", "bearer ", "://a:", 'token="'):
            session_messages.spoken(unit * (50000 // len(unit)))
        self.assertLess(time.monotonic() - start, 10)

    def test_filters_and_skill_counts(self):
        self.assertIn("# 0건", self.run_on("--cwd", "beta"))
        self.assertIn("# 1건", self.run_on("--grep", "끼어든"))
        self.assertIn("자동", self.run_on("--headless"))
        self.assertIn("(+", self.run_on("--width", "3"))
        self.assertRegex(self.run_on("--skills"), r"1 세션 +3 번  wtd")
        self.assertRegex(self.run_on("--skills"), r"1 세션 +1 번  tk-docs")
        self.assertNotIn("tmp", self.run_on("--skills"))


if __name__ == "__main__":
    unittest.main()
