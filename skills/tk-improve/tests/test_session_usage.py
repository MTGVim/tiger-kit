"""session_usage.py against a hand-made HOME, repository and session logs."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "session_usage.py"
FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
LONG = "abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOP"
# None of these may reach the output: quoted, after =, in a URL, an id, heredoc bodies, comments, escaped
# quotes, $'…', the rest after an unpaired quote, a mixed-case key with slashes, a string inside "$(…)", an
# escaped word, a value after a guarded flag, and the letters of a SHA or session id inside a longer word.
HIDDEN = ("SECRETQUOTED", "abc123secretvalue9999", LONG, "ghp0123456789abcdefghijABCDEFGHIJ", "plainsecret1",
          "heredocbody", "dashbody", "alice", "hunter2x", "ansibody", "commentsecret", "unpairedtail",
          "hiddenafter", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "urlsecret", "nestedsecret", "hyphenbody",
          "firstbody", "secondbody", "secretglob", "shortpw1", "shortid9", "ea2b6e", "ccf6bf1", "B2C3D4E5")


def use(ident, name, **data):
    return {"type": "tool_use", "id": ident, "name": name, "input": data}


def failed(ident, content):
    return {"type": "tool_result", "tool_use_id": ident, "is_error": True, "content": content}


def record(kind, content, cwd=None, ident=None, usage=None):
    message = {"content": content}
    if ident:
        message.update(id=ident, usage=dict(zip(FIELDS, usage)))
    return json.dumps({"type": kind, "message": message, **({"cwd": str(cwd)} if cwd else {})}, ensure_ascii=False)


class Fixture:
    def __init__(self, cleanup):
        temporary = tempfile.TemporaryDirectory(prefix="usage-")
        cleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.home, self.repo = self.base / "home", self.base / "probe-repo"
        self.env = {**{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
                    "HOME": str(self.home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.projects = self.home / ".claude" / "projects"
        for doc in ("AGENTS.md", "README.md", "skills/tk-a/SKILL.md", "skills/tk-a/references/guide.md",
                    "skills/tk-b/SKILL.md"):
            (self.repo / doc).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / doc).write_text("x" * 100)
        self.git("-c", "init.defaultBranch=main", "init", "-q", self.repo)
        self.git("-C", self.repo, "add", "-A")
        self.git("-C", self.repo, "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "-m", "x")

    def git(self, *args):
        subprocess.run(["git", *map(str, args)], env=self.env, check=True, capture_output=True)

    def log(self, project: str, name: str, *lines: str) -> Path:
        path = self.projects / project / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n")
        return path

    def run(self, *args, repo=None):
        # GIT_DIR as a hook would set it must not decide which repository a folder belongs to. The timeout
        # turns a pattern that never finishes into a failure.
        return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--repo", str(repo or self.repo), *args],
                              env={**self.env, "GIT_DIR": str(self.base / "probe-repo-site" / ".git")},
                              capture_output=True, text=True, timeout=60)


class CountsAndMasking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = fixture = Fixture(cls.addClassCleanup)
        repo, home = fixture.repo, fixture.home
        first = ("cd /x && cat ~/.claude/skills/tk-a/references/guide.md | head -5; "
                 f"TOKEN=abc123secretvalue9999 curl -H \"Authorization: Bearer SECRETQUOTED\" "
                 f"https://example.invalid/{LONG} --key ghp0123456789abcdefghijABCDEFGHIJ && "
                 "python3 - <<'EOF'\nprint(\"heredocbody line\")\nrm -rf heredocbody\nEOF\n"
                 f"git log --oneline -5 | cut -c1-80; deploy --opt=plainsecret1 /srv/data.d/{'z' * 50} {home}/notes")
        fixture.log(
            "-x-probe-repo", "s1",
            record("assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md"),
                                 use("t2", "Read", file_path=f"{repo}/skills/tk-a/SKILL.md", offset=10)],
                   repo, "m1", (10, 100, 1000, 5)),
            record("api-request-blob", [use("t1", "Read", file_path=f"{repo}/AGENTS.md")]),  # the same call again
            record("assistant", [use("t3", "Bash", command=first)], repo, "m1", (10, 100, 1000, 5)),  # same message
            record("api-request-blob", [use("t3", "Bash", command="cd /somewhere && " + first)]),
            record("user", [failed("t3", "Exit code 1\nsome output\nls: nope: No such file or directory")], repo),
            record("api-request-blob", [failed("t3", "Exit code 1\nls: nope: No such file or directory")]),
            record("assistant", [use("t4", "Read", file_path="/elsewhere/other/README.md"),
                                 use("t5", "Bash", command="cat SKILL.md guide.md")], repo, "m2", (1, 2, 3, 4)),
            record("user", [failed("t5", [{"type": "text", "text": "Exit code 2\nplain words"}])], repo),
            "not json", json.dumps([1, 2]), json.dumps({"type": "user", "message": "tool_use text only"}),
        )
        fixture.log("-x-probe-repo/s1/subagents", "a", record(
            "assistant", [use("t6", "Read", file_path=f"{repo}/AGENTS.md"), use("t7", "Skill", skill="tk-kid-only")],
            repo, "m9", (7, 70, 700, 3)))
        fixture.log("-x-probe-repo", "s2", record(
            "assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md"), use("t7", "Skill", skill="tk-zeta"),
                          use("t8", "Skill", skill="tk-a"),      # loads skills/tk-a/SKILL.md whole
                          use("t9", "Skill", skill="x:tk-b"),    # another plugin's skill of the same name
                          use("t10", "Skill", skill=["tk-b"])],  # not a name
            repo, "m3", (1, 1, 1, 1)),
            record("api-request-blob", [use("t8", "Skill", skill="tk-a")]))  # the same call again
        old = fixture.log("-x-probe-repo", "old", record(
            "assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md")], repo, "m4", (9, 9, 9, 9)))
        os.utime(old, (time.time() - 10 * 86400,) * 2)
        fixture.log("-x-unrelated", "s9", record(
            "assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md")], repo, "m5", (9, 9, 9, 9)))

        # A subfolder as working directory, spelled through a symlink, and paths that only look like this
        # repository's.
        link = fixture.base / "link-probe-repo"
        link.symlink_to(repo)
        shell = ("cat <<-EOF > /dev/null\n\tdashbody words\n\tEOF\nprintf %s $'ansibody\\'still inside' # commentsecret\n"
                 "grep -c it's unpairedtail; hiddenafter --x")
        more = ('git commit -m "$(printf "%s" "nestedsecret body")"\n'
                "cat <<'END-OF' > /dev/null\nhyphenbody\nEND-OF\n"
                "cat <<A <<B > /dev/null\nfirstbody\nA\nsecondbody\nB\nX=$(inner-cmd --flag)\n"
                "git log 5ea2b6e..HEAD proj/0ccf6bf1-3f3b-4c22-be3d-0a0dc2f81234.jsonl\n"
                "find . -name \\*secretglob\\*\ntool --api-token shortpw1 next\n"
                "vault --secret-id shortid9\ngit show A1B2C3D4E5F6A7B8")
        fixture.log(
            "-x-link-probe-repo", "s3",
            record("assistant", [
                use("t1", "Read", file_path=f"{link}/AGENTS.md"),
                use("t2", "Read", file_path="/elsewhere/other/references/guide.md"),          # another project
                use("t3", "Read", file_path=f"{home}/.claude/skills/tk-zzz/references/guide.md"),  # another skill
                use("t4", "Bash", command="cat ../other/AGENTS.md"),                           # outside the checkout
                use("t5", "Bash", command='curl -d "{\\"user\\":\\"alice\\",\\"password\\":\\"hunter2x\\"}" '
                                          "https://h.example.invalid/p/urlsecret"),
                use("t6", "Bash", command=shell),
                use("t7", "Bash", command="aws configure set key wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"),
                use("t8", "Bash", command=more),
                use("t9", "Read", file_path=f"{link}/vendor/skills/tk-b/SKILL.md"),             # untracked, inside
                use("t10", "Bash", command='slow-pattern "' + "$(a) " * 60),                      # never closed
            ], link / "skills"),
            record("user", [failed("t8", "tk-improve: 기준 SHA 5ea2b6e가 HEAD의 조상이 아닙니다")], link / "skills"))

        # A worktree whose path does not hold the repository's name is found by its own project folder.
        away = fixture.base / "away"
        fixture.git("-C", repo, "worktree", "add", "-q", "-b", "away", away)
        fixture.log(re.sub(r"[^A-Za-z0-9]", "-", str(away)), "s4", record(
            "assistant", [use("t1", "Read", file_path=f"{away}/README.md")], away))
        # A different repository whose folder name holds this one's is left out.
        site = fixture.base / "probe-repo-site"
        fixture.git("-c", "init.defaultBranch=main", "init", "-q", site)
        fixture.log("-x-probe-repo-site", "s8", record(
            "assistant", [use("t1", "Read", file_path=f"{site}/AGENTS.md"),
                          use("t2", "Bash", command="twin-only-command --flag")], site, "m6", (9, 9, 9, 9)))
        # A session whose working directory is gone is kept by folder name and reported.
        fixture.log("-gone-probe-repo", "s7", record(
            "assistant", [use("t1", "Read", file_path="/gone/probe-repo/AGENTS.md")], "/gone/probe-repo",
            "m7", (0, 0, 0, 0)))
        cls.result = fixture.run("--top", "100")  # every row: ties have no fixed order
        cls.out = cls.result.stdout

    def row(self, needle):
        return next(line.split() for line in self.out.splitlines() if needle in line)

    def test_scope_and_ownership(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)
        self.assertIn("세션 5개와 하위 에이전트 기록 1개", self.out)
        self.assertIn("도구 호출 24건", self.out)
        self.assertIn("다른 저장소의 세션 1개 제외", self.out)
        self.assertIn("폴더 이름으로만 고른 세션 1개 포함", self.out)
        self.assertNotIn("twin-only-command", self.out)

    def test_whole_reads_of_tracked_documents_only(self):
        documents = self.out.split("## 문서 전체 읽기")[1].split("## 반복 명령")[0]
        # once per call id, the subagent's read under its session, the symlinked and the vanished directory
        self.assertEqual(self.row("  AGENTS.md")[:4], ["4", "5", "100", "500"])
        # an installed copy and a relative name only one tracked file has; not another project's or skill's
        self.assertEqual(self.row("references/guide.md")[:2], ["1", "2"])
        self.assertEqual(self.row("  README.md")[:2], ["1", "1"])  # the away worktree's, not /elsewhere/other's
        # the Skill tool loads the whole body, once per call id; not a partial read or a bare name two files share
        self.assertEqual(self.row("skills/tk-a/SKILL.md")[:4], ["1", "1", "100", "100"])
        # a skill this repository does not track (tk-zeta, tk-kid-only), another plugin's, an untracked path that
        # ends like a tracked one
        self.assertNotIn("tk-b/SKILL.md", documents)
        self.assertEqual(documents.count("SKILL.md"), 1, documents)

    def test_masking(self):
        for hidden in (*HIDDEN, str(self.fixture.home)):
            self.assertNotIn(hidden, self.out)
        self.assertEqual(self.row("curl -H")[2:], ["curl", "-H", "'…'", "<url>", "--key", "'…'"])
        self.assertEqual(self.row("curl -d")[2:], ["curl", "-d", "'…'", "<url>"])
        self.assertEqual(self.row("deploy")[2:], ["deploy", "--opt=…", "…/<long>", "~/notes"])
        self.assertEqual(self.row("printf")[2:], ["printf", "%s", "'…'"])
        self.assertEqual(self.row("grep -c")[2:], ["grep", "-c", "it'…'"])
        self.assertEqual(self.row("aws configure")[2:], ["aws", "configure", "set", "key", "<id>"])
        self.assertEqual(self.row("git commit -m")[2:], ["git", "commit", "-m", "'…'"])
        self.assertEqual(self.row("git log <sha>")[2:], ["git", "log", "<sha>..HEAD", "proj/<id>.jsonl"])
        self.assertEqual(self.row("find .")[2:], ["find", ".", "-name", "'…'"])
        self.assertEqual(self.row("tool --api-token")[2:], ["tool", "--api-token", "'…'", "next"])
        self.assertEqual(self.row("vault")[2:], ["vault", "--secret-id", "'…'"])
        self.assertEqual(self.row("git show")[2:], ["git", "show", "<sha>"])
        self.assertEqual(self.row("slow-pattern")[2:], ["slow-pattern", "'…'"])
        self.assertIn("기준 SHA <sha>가 HEAD의 조상이 아닙니다", self.out)
        self.assertIn("따옴표 없이 쓴 짧은 인자는 그대로 나오므로", self.out)

    def test_commands_and_failures(self):
        self.assertEqual(self.row("git log --oneline -N")[:2], ["1", "1"])
        self.assertEqual(self.row("python3 - <<")[:2], ["1", "1"])
        firsts = [line.split()[2] for line in self.out.split("## 반복 명령")[1].split("## 실패")[0].splitlines()[1:]
                  if line.strip()]
        self.assertFalse({"cut", "head", "cd", "rm", "EOF", "END-OF", "A", "B", "X="} & set(firsts), firsts)  # trimming
        self.assertEqual(self.row(" inner-cmd")[2:], ["inner-cmd", "--flag"])  # the command inside X=$(…)
        self.assertEqual(self.row("ls: nope")[:2], ["1", "1"])  # once per call
        self.assertIn("Bash: cat ~/.claude/skills/tk-a/references/guide.md → ls: nope: No such file", self.out)
        self.assertIn("Bash: cat SKILL.md guide.md → Exit code N", self.out)  # no error line: the first line

    def test_tokens_once_per_message(self):
        self.assertIn("세션 5개: 모델 응답 4번(기록당 중앙값 1), 입력 12, 캐시 쓰기 103, 캐시 읽기 1.0k, 출력 10", self.out)
        self.assertIn("하위 에이전트 기록 1개: 모델 응답 1번(기록당 중앙값 1), 입력 7, 캐시 쓰기 70, 캐시 읽기 700, 출력 3",
                      self.out)

    def test_match_reads_call_inputs_of_the_session_and_its_subagents(self):
        self.assertIn("세션 1개와 하위 에이전트 기록 0개", self.fixture.run("--match", "tk-zeta").stdout)
        self.assertIn("세션 1개와 하위 에이전트 기록 1개", self.fixture.run("--match", "tk-kid-only").stdout)

    def test_writes_nothing(self):
        def listing():
            return sorted((str(path), path.lstat().st_size, path.lstat().st_mtime_ns)
                          for path in self.fixture.base.rglob("*"))
        before = listing()
        self.fixture.run()
        self.assertEqual(before, listing())


class FailurePaths(unittest.TestCase):
    def test_exit_codes(self):
        fixture = Fixture(self.addCleanup)
        empty = fixture.run()
        self.assertEqual(empty.returncode, 0)
        self.assertIn("세션 0개", empty.stdout)
        self.assertIn("(없음)", empty.stdout)
        # Sessions without a single tool call mean the log format changed: no table, exit 1.
        fixture.log("-x-probe-repo", "s1", json.dumps({"type": "assistant", "cwd": str(fixture.repo), "message": {
            "id": "m1", "usage": {"input_tokens": 1}, "content": [{"type": "text", "text": "x"}]}}))
        silent = fixture.run()
        self.assertEqual((silent.returncode, silent.stdout), (1, ""))
        self.assertIn("도구 호출을 찾지 못했습니다", silent.stderr)
        for failing in (fixture.run(repo=fixture.base), fixture.run("--match", "(")):
            self.assertEqual(failing.returncode, 1)
            self.assertTrue(failing.stderr.startswith("tk-improve:"), failing.stderr)


if __name__ == "__main__":
    unittest.main()
