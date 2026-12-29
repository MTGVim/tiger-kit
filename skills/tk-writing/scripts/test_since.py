import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

LINT = Path(__file__).with_name("prose_lint.py")
OLD = "파일을 지우지 않습니다."
NEW = "로그를 남기지 않습니다."


class SinceTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.file = self.repo / "docs" / "문서.md"
        self.file.parent.mkdir()
        self.file.write_text(f"# 제목\n\n{OLD}\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", "-f", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t")

    def git(self, *args):
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def lint(self, *args, text=None, path=None, profile="skill"):
        if text is not None:
            self.file.write_text(text, encoding="utf-8")
        return subprocess.run([sys.executable, "-B", LINT, "--profile", profile, *args, path or self.file],
                              capture_output=True, text=True)

    def test_only_new_warnings_are_listed(self):
        cases = {
            "moved": (f"# 제목\n\n앞 문단입니다.\n\n{OLD}\n", None, 1),
            "added": (f"# 제목\n\n{OLD}\n\n{NEW}\n", ":5: warning", 1),
            "swapped": (f"# 제목\n\n{NEW}\n", ":3: warning", 0),
            "repeated": (f"# 제목\n\n{OLD}\n\n{OLD}\n", ":5: warning", 1),
        }
        for name, (text, location, unchanged) in cases.items():
            with self.subTest(name):
                done = self.lint("--since", "HEAD", text=text)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn(f"Negative-only warnings: {int(bool(location))}\n", done.stdout)
                self.assertIn(f"Unchanged warnings: {unchanged} (since HEAD)", done.stdout)
                self.assertEqual("warning negative-only" in done.stdout, bool(location))
                self.assertIn(location or "", done.stdout)

    def test_any_change_in_the_paragraph_lists_its_warning(self):
        same = "`a`를 지우지 않습니다. `b`를 지우지 않습니다."
        cases = {
            "`.env`를 지우지 않습니다.": ("`a.log`를 지우지 않습니다.", 1),
            "앞 문장입니다.\n`c`를\n지우지 않습니다.": ("앞 문장입니다.\n`a`를\n지우지 않습니다.", 1),
            same.replace("`b`", "`c`"): (same, 2),
            "`git add . new`를 쓰지 않습니다.": ("`git add . old`를 쓰지 않습니다.", 1),
            "앞에서\n#620 `c`를 지우지 않습니다.": ("앞에서\n#620 `a`를 지우지 않습니다.", 1),
            "`**/*.env`를 지우지 않습니다.": ("`/*.env`를 지우지 않습니다.", 1),
            "앞에서\n`c`\n지우지 않습니다.": ("앞에서\n`a`\n지우지 않습니다.", 1),
            "| 칸 |\n| --- |\n| `y` 앞입니다. `c`를 지우지 않습니다. |": ("| 칸 |\n| --- |\n| `y` 앞입니다. `a`를 지우지 않습니다. |", 1),
            "로그를 남기거나\n<!-- 메모 --> `c`를 지우지 않습니다.": ("로그를 남기거나\n<!-- 메모 --> `a`를 지우지 않습니다.", 1),
            "앞에서 <!--\n- 메모 --> `c`를 지우지 않습니다.": ("앞에서 <!--\n- 메모 --> `a`를 지우지 않습니다.", 1),
            "__init__.py를 지우지 않습니다.": ("init.py를 지우지 않습니다.", 1),
            "2. `a`를 지우지 않습니다.\n3. `y`입니다.": ("1. `a`를 지우지 않습니다.\n2. `x`입니다.", 0),
        }
        for after, (before, new) in cases.items():
            with self.subTest(after):
                self.file.write_text(before, encoding="utf-8")
                self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "t")
                self.assertIn(f"Negative-only warnings: {new}\n", self.lint("--since", "HEAD", text=after).stdout)

    def test_warning_on_the_last_line_of_a_trailing_comment(self):
        rules = self.repo / "rules.json"
        rules.write_text('{"rules":[{"id":"x","severity":"warning","scope":"any","pattern":"메모","message":"m"}]}', encoding="utf-8")
        done = self.lint("--since", "HEAD", "--rules", rules, text="앞 <!--\n메모 -->")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn(":2: warning x", done.stdout)

    def test_hook_git_dir_does_not_change_the_compared_file(self):
        root = self.repo / self.file.name
        root.write_text(f"{NEW}\n", encoding="utf-8")
        self.git("add", "-f", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t")
        with unittest.mock.patch.dict(os.environ, GIT_DIR=str(self.repo / ".git")):
            done = self.lint("--since", "HEAD", text=f"{OLD}\n\n{NEW}\n")
        self.assertIn(":3: warning", done.stdout)

    def test_file_absent_at_commit_reports_everything(self):
        new = self.file.with_name("새 문서.md")
        new.write_text(f"{OLD}\n", encoding="utf-8")
        done = self.lint("--since", "HEAD", path=new)
        self.assertIn(":1: warning negative-only-instruction", done.stdout)
        self.assertIn("Unchanged warnings: 0", done.stdout)

    def test_existing_blocker_still_fails(self):
        text = '{"rules":[{"id":"x","severity":"error","scope":"any","pattern":"제목","message":"m"}]}'
        rules = self.repo / "rules.json"
        rules.write_text(text, encoding="utf-8")
        done = self.lint("--since", "HEAD", "--rules", rules)
        self.assertEqual(done.returncode, 1)
        self.assertIn(":1: error x: m", done.stdout)

    def test_unknown_commit_is_an_input_error(self):
        for commit in ("no-such-ref", ""):
            with self.subTest(commit):
                done = self.lint("--since", commit)
                self.assertEqual((done.returncode, done.stdout), (2, ""))
                self.assertIn(repr(commit), done.stderr)

    def test_html_is_an_input_error(self):
        page = self.file.with_suffix(".html")
        page.write_text("<p>글</p>", encoding="utf-8")
        self.assertEqual(self.lint("--since", "HEAD", path=page).returncode, 2)

    def test_heading_note_precedes_blockers_without_changing_the_exit_code(self):
        missing, prose_only = "제목 규칙을 검사하지 않았습니다", "--profile report에서만 차단합니다"
        cases = (
            ("어떻게 정하나\n", "prose", missing, 0),
            ("어떻게 정하나\n", "report", missing, 0),
            ("# 어떻게 정하나\n", "prose", prose_only, 0),
            ("# 어떻게 정하나\n", "report", None, 1),
        )
        for text, profile, note, code in cases:
            with self.subTest(text=text, profile=profile):
                done = self.lint(text=text, profile=profile)
                self.assertEqual(done.returncode, code, done.stderr)
                lines = done.stdout.splitlines()
                before = lines[next(i for i, line in enumerate(lines) if line.startswith("Blockers:")) - 1]
                for message in (missing, prose_only):
                    self.assertEqual(message in done.stdout, message == note)
                if note:
                    self.assertIn(f"{self.file}: ", before)
                    self.assertIn(note, before)

    def test_contrast_frame_warns_only_in_reports(self):
        flagged = (
            "확인됨은 승인했다는 뜻이 아니라 근거를 찾았다는 뜻입니다.",
            "'승인'이 아니라, 확인을 적습니다.",
            "회의를 여는 대신 문서로 묻습니다.",
            "이 문서는 승인 문서가 아닙니다.",
            "API가 아니라 문서를 봅니다.",
            "3이 아니라 4입니다.",
            "50%가 아니라 절반 이하입니다.",
            "승인(확인)이 아니라 조회입니다.",
            "[문서](guide.md)가 아니라 코드를 봅니다.",
            "`report`가 아니라 `prose`입니다.",
            "프로필은 `report`가 아니라 `prose`입니다.",
            "프로필(`report`가 아니라 `prose`)을 씁니다.",
            "**`report`**가 아니라 `prose`입니다.",
            "**API**가 아니라 문서입니다.",
            "|x|`report`가 아니라 `prose`|",
        )
        clean = (
            "근거를 찾으면 확인됨으로 적습니다.",
            "아니라고 답하면 중단합니다.",
            "대신 써 주는 메시지입니다.",
            "담당자가 아닙니다.",
            "`report`가 아닌 프로필은 건너뜁니다.",
            "API가 아니면 중단합니다.",
            "```\nAPI가 아니라 문서입니다.\n```",
            "> API가 아니라 문서입니다.",
            "`API가 아니라 문서`라는 문구를 씁니다.",
        )
        for text, expected in [(t, True) for t in flagged] + [(t, False) for t in clean]:
            with self.subTest(text):
                done = self.lint(text=text, profile="report")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual("warning contrast-frame" in done.stdout, expected)
                self.assertNotIn("contrast-frame", self.lint(profile="prose").stdout)


if __name__ == "__main__":
    unittest.main()
