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


def said(kind, body):
    return {"type": kind, kind: body}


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
            record("assistant", [use("t3", "Bash", command=first, description=" ")], repo, "m1",
                   (10, 100, 1000, 5)),  # same message; an empty description names nothing
            record("api-request-blob", [use("t3", "Bash", command="cd /somewhere && " + first)]),
            record("user", [failed("t3", "Exit code 1\nsome output\nls: nope: No such file or directory")], repo),
            record("api-request-blob", [failed("t3", "Exit code 1\nls: nope: No such file or directory")]),
            record("assistant", [use("t4", "Read", file_path="/elsewhere/other/README.md"),
                                 use("t5", "Bash", command="cat SKILL.md guide.md", description=(
                                     'look at "SECRETQUOTED" on https://example.invalid/urlsecret for 5ea2b6e --api-token shortpw1'))],
                   repo, "m2", (1, 2, 3, 4)),
            record("user", [failed("t5", [{"type": "text", "text": "Exit code 2\nplain words"}])], repo),
            # What the model wrote counts once per message: the same line logged again, and the copy without
            # a message id that the request log keeps.
            *[record("assistant", [said("thinking", "t" * 12), said("text", "가나다라마바사")], repo, "m2", (1, 2, 3, 4))] * 2,
            record("api-request-blob", [said("thinking", "t" * 12), said("text", "가나다라마바사")]),
            record("user", [{"type": "tool_result", "tool_use_id": "t1", "content": "r" * 40},
                            {"type": "tool_result", "tool_use_id": "t2", "content": [{"type": "text", "text": "r" * 7}]}],
                   repo),
            "not json", json.dumps([1, 2]), json.dumps({"type": "user", "message": "tool_use text only"}),
        )
        fixture.log("-x-probe-repo/s1/subagents", "a", record(
            "assistant", [use("t6", "Read", file_path=f"{repo}/AGENTS.md"), use("t7", "Skill", skill="tk-kid-only")],
            repo, "m9", (7, 70, 700, 3)))
        (fixture.projects / "-x-probe-repo/s1/subagents/a.meta.json").write_text(
            json.dumps({"description": 'review "SECRETQUOTED" part 2'}))
        fixture.log("-x-probe-repo", "s2", record(
            "assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md"), use("t7", "Skill", skill="tk-zeta"),
                          use("t8", "Skill", skill="tk-a"),      # loads skills/tk-a/SKILL.md whole
                          use("t9", "Skill", skill="x:tk-b"),    # another plugin's skill of the same name
                          use("t10", "Skill", skill=["tk-b"])],  # not a name
            repo, "m3", (1, 1, 1, 1)),
            record("api-request-blob", [use("t8", "Skill", skill="tk-a")]))  # the same call again
        os.utime(cls.fixture.projects / "-x-probe-repo" / "s2.jsonl", (time.time() - 3600,) * 2)  # older than the rest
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
        # a relative name only one tracked file has; not the installed copy piped into `head`, another
        # project's or another skill's
        self.assertEqual(self.row("references/guide.md")[:2], ["1", "1"])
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

    def test_skip_leaves_out_a_session_with_its_subagents(self):
        zeta = self.fixture.run("--skip", "tk-zeta", "--top", "100").stdout  # only s2 names it
        self.assertIn("세션 4개와 하위 에이전트 기록 1개", zeta)
        self.assertIn("--skip tk-zeta에 맞는 세션 1개 제외", zeta)
        self.assertNotIn("skills/tk-a/SKILL.md", zeta)  # the one whole read of it was s2's
        # a call of its subagent takes the session along
        self.assertIn("세션 4개와 하위 에이전트 기록 0개", self.fixture.run("--skip", "tk-kid-only").stdout)
        # --skip wins over --match
        self.assertIn("세션 0개와 하위 에이전트 기록 0개", self.fixture.run("--match", "tk-zeta", "--skip", "tk-zeta").stdout)
        self.assertIn("--skip no-such-thing에 맞는 세션 0개 제외", self.fixture.run("--skip", "no-such-thing").stdout)
        self.assertNotIn("--skip", self.out)

    def test_sessions_lists_each_session_once(self):
        result = self.fixture.run("--sessions", "--top", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [line.split() for line in result.stdout.split("## 세션별")[1].splitlines()[1:] if line.strip()]
        self.assertEqual(sorted(row[0] for row in rows), ["s1", "s2", "s3", "s4", "s7"])
        self.assertEqual(rows[-1][0], "s2")  # the oldest log last
        s1 = next(row for row in rows if row[0] == "s1")
        # responses, cache read, cache write, output, tool calls; written characters thinking/text/tool input
        self.assertEqual(s1[1:6], ["2", "1.0k", "102", "9", "5"])
        self.assertEqual(s1[6].split("/")[:2], ["12", "7"])
        self.assertEqual(" ".join(s1[7:]), "1개(응답 1, 캐시 읽기 700, 출력 3)")  # its subagent log
        repo = self.fixture.repo
        typed = sum(len(json.dumps(data, ensure_ascii=False)) for data in (
            {"file_path": f"{repo}/AGENTS.md"}, {"skill": "tk-zeta"}, {"skill": "tk-a"}, {"skill": "x:tk-b"},
            {"skill": ["tk-b"]}))
        self.assertEqual(rows[-1][1:], ["1", "1", "1", "1", "5", f"0/0/{typed}", "-"])
        self.assertNotIn("## 문서 전체 읽기", result.stdout)  # in place of the tables
        self.assertEqual(len(self.fixture.run("--sessions", "--top", "1").stdout.split("## 세션별")[1].splitlines()), 2)

    def test_calls_lists_one_session_in_order(self):
        result = self.fixture.run("--calls", "s1")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [line.split(None, 4)
                for line in result.stdout.split("## 호출 순서 s1")[1].split("\n### ")[0].splitlines()[1:] if line.strip()]
        self.assertEqual([row[:2] for row in rows],
                         [["1", "Read"], ["2", "Read"], ["3", "Bash"], ["4", "Read"], ["5", "Bash"]])
        # result characters: the first logged result of a call, text parts added up, none when there is no result
        self.assertEqual([row[3] for row in rows],
                         ["40", "7", str(len("Exit code 1\nsome output\nls: nope: No such file or directory")), "0",
                          str(len("Exit code 2\nplain words"))])
        self.assertEqual(rows[0][2], str(len(json.dumps({"file_path": f"{self.fixture.repo}/AGENTS.md"}))))
        # a path below a checkout by its path there, a command without a description by its first words, and
        # a description masked like a command
        self.assertEqual([row[4] for row in rows],
                         ["AGENTS.md", "skills/tk-a/SKILL.md", "cat ~/.claude/skills/tk-a/references/guide.md",
                          "/elsewhere/other/README.md", "look at '…' on <url> for <sha> --api-token '…'"])
        self.assertNotIn("## 문서 전체 읽기", result.stdout)
        every = self.fixture.run("--calls", "s").stdout  # every session the prefix names, masked like the tables
        self.assertEqual(every.count("## 호출 순서"), 5)
        for hidden in (*HIDDEN, str(self.fixture.home)):
            self.assertNotIn(hidden, result.stdout + every)

    def test_calls_lists_the_subagent_records_of_the_session(self):
        below = self.fixture.run("--calls", "s1").stdout.split("\n### 하위 에이전트 기록 ")[1:]
        self.assertEqual(len(below), 1)
        # what the session called the record (masked like a command), its responses and tokens, then its calls
        self.assertEqual(below[0].splitlines()[0], "1 review '…' part N: 모델 응답 1번, 캐시 읽기 700, 출력 3")
        self.assertEqual([line.split() for line in below[0].splitlines()[1:]],
                         [["1", "Read", str(len(json.dumps({"file_path": f"{self.fixture.repo}/AGENTS.md"}))), "0",
                           "AGENTS.md"], ["2", "Skill", str(len(json.dumps({"skill": "tk-kid-only"}))), "0", "tk-kid-only"]])
        # --match marks the calls whose input it finds, in the session and in its records
        marked = self.fixture.run("--calls", "s1", "--match", "tk-kid-only|guide").stdout
        self.assertIn("*는 --match에 맞는 호출", marked)
        self.assertEqual([line.split()[0] for line in marked.splitlines() if line.lstrip().startswith("*")],
                         ["*3", "*5", "*2"])
        self.assertNotIn("*", self.fixture.run("--calls", "s1").stdout)

    def test_a_record_without_a_description_goes_by_its_file_name(self):
        fixture = Fixture(self.addCleanup)
        fixture.log("-x-probe-repo", "s1", record("assistant", [use("t1", "Agent", prompt="go")], fixture.repo, "m1",
                                                  (1, 1, 1, 1)))
        for name, note in (("agent-a", None), ("agent-b", "[not json"), ("agent-c", json.dumps({"description": " "})),
                           ("agent-d", json.dumps(["description"]))):
            log = fixture.log("-x-probe-repo/s1/subagents", name, record(
                "assistant", [use(name, "Read", file_path="/x")], fixture.repo, name, (1, 1, 1, 1)))
            if note is not None:
                log.with_suffix(".meta.json").write_text(note)
        heads = [part.split(":")[0] for part in fixture.run("--calls", "s1").stdout.split("### 하위 에이전트 기록 ")[1:]]
        self.assertEqual(heads, ["1 agent-a", "2 agent-b", "3 agent-c", "4 agent-d"])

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
        self.assertEqual(fixture.run("--skip", "tk-zeta").returncode, 1)  # --skip alone does not hide it
        # ... unless --skip left out the sessions that had calls: the calls were read, there is just nothing left
        fixture.log("-x-probe-repo", "s2", record("assistant", [use("t1", "Skill", skill="tk-zeta")], fixture.repo))
        left = fixture.run("--skip", "tk-zeta")
        self.assertEqual(left.returncode, 0, left.stderr)
        self.assertIn("세션 1개와 하위 에이전트 기록 0개", left.stdout)
        self.assertIn("--skip tk-zeta에 맞는 세션 1개 제외", left.stdout)
        fixture.log("-x-probe-repo", "s1", record("assistant", [use("t1", "Read", file_path="/x")], fixture.repo))
        self.assertIn("저장소나 --match를 확인하지 못했습니다", fixture.run("--match", "(").stderr)  # as before --skip
        for failing in (fixture.run(repo=fixture.base), fixture.run("--match", "("), fixture.run("--skip", "("),
                        fixture.run("--calls", "zz"),
                        fixture.run("--calls", ""), fixture.run("--docs", str(fixture.base))):
            self.assertEqual(failing.returncode, 1)
            self.assertTrue(failing.stderr.startswith("tk-improve:"), failing.stderr)


class WholeReadsOnly(unittest.TestCase):
    def test_a_cat_piped_on_or_sent_to_a_file_is_not_a_whole_read(self):
        fixture = Fixture(self.addCleanup)
        repo, guide = fixture.repo, "~/.claude/skills/tk-a/references/guide.md"
        shown = (f"cat {guide}",
                 f"cat {repo}/AGENTS.md {repo}/README.md 2>/dev/null",  # only the errors are moved
                 f"cat {guide} || echo missing",
                 f"cat {guide} && cat {repo}/README.md; echo done")
        kept = (f"cat {guide} | head -5",
                f"cat {guide} 2>/dev/null | wc -l",
                f"cat {guide} {repo}/AGENTS.md >/dev/null",
                f"cat {guide} >> {repo}/copy.md",
                f"cat {guide} &> /dev/null",
                f"cat {guide} 2>&1 | grep -c x",
                f"cat {repo}/README.md 1>/dev/null")
        fixture.log("-x-probe-repo", "s1", record("assistant", [
            use(f"t{at}", "Bash", command=command) for at, command in enumerate(shown + kept)], repo))
        result = fixture.run("--top", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        table = result.stdout.split("## 문서 전체 읽기")[1].split("## 반복 명령")[0]
        self.assertEqual({line.split()[-1]: line.split()[:2] for line in table.splitlines()[1:] if line},
                         {"skills/tk-a/references/guide.md": ["1", "3"], "AGENTS.md": ["1", "1"],
                          "README.md": ["1", "2"]})
        self.assertIn("cat의 출력을 파이프로 넘기거나 파일로 돌린 호출은 전체 읽기로 세지 않습니다", result.stdout)


class DocumentsOfAnotherRepository(unittest.TestCase):
    def test_docs_counts_the_documents_of_the_named_repository(self):
        fixture = Fixture(self.addCleanup)
        home, kit, work = fixture.home, fixture.repo, fixture.base / "work"
        for doc in ("AGENTS.md", "README.md", "skills/tk-a/SKILL.md"):  # the same names as three of kit's documents
            (work / doc).parent.mkdir(parents=True, exist_ok=True)
            (work / doc).write_text("y" * 7)
        fixture.git("-c", "init.defaultBranch=main", "init", "-q", work)
        fixture.git("-C", work, "add", "-A")
        fixture.git("-C", work, "-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "-m", "x")
        fixture.log(re.sub(r"[^A-Za-z0-9]", "-", str(work)), "w1", record("assistant", [
            use("t1", "Read", file_path=f"{work}/AGENTS.md"),
            use("t2", "Read", file_path=f"{work}/skills/tk-a/SKILL.md"),
            use("t3", "Read", file_path=f"{home}/.claude/skills/tk-a/references/guide.md"),
            use("t4", "Bash", command="cat ~/.codex/skills/tk-a/references/guide.md README.md references/guide.md"),
            use("t5", "Skill", skill="tk-b"),
            use("t6", "Read", file_path=f"{kit}/AGENTS.md"),
            use("t7", "Read", file_path="/elsewhere/other/README.md")], work))

        def documents(*args):
            result = fixture.run("--top", "100", *args, repo=work)
            self.assertEqual(result.returncode, 0, result.stderr)
            table = result.stdout.split("## 문서 전체 읽기")[1].split("## 반복 명령")[0]
            return result.stdout, {line.split()[-1]: line.split()[:3] for line in table.splitlines()[1:] if line}

        # Without --docs the documents are the session repository's own: its files, by its sizes.
        out, own = documents()
        self.assertEqual(own, {"AGENTS.md": ["1", "1", "7"], "skills/tk-a/SKILL.md": ["1", "1", "7"],
                               "README.md": ["1", "1", "7"]})
        self.assertNotIn("문서는", out)
        # With --docs: an installed copy (t3, t4), the Skill tool (t5) and a path under a checkout of that
        # repository (t6). Not the session repository's own files, whether under its checkout (t1, t2) or by a
        # relative path (t4), and not another project's (t7).
        out, shown = documents("--docs", str(kit))
        self.assertEqual(shown, {"skills/tk-a/references/guide.md": ["1", "2", "100"],
                                 "skills/tk-b/SKILL.md": ["1", "1", "100"], "AGENTS.md": ["1", "1", "100"]})
        self.assertIn("문서는 'probe-repo' 저장소의 추적 Markdown", out)
        self.assertNotIn(str(fixture.base), out)
        self.assertIn("상대 경로로 읽은 것은 세지 못합니다", out)
        self.assertIn("도구 호출 7건", out)  # the sessions are still --repo's

    def test_docs_naming_a_checkout_of_the_same_repository_changes_nothing(self):
        fixture = Fixture(self.addCleanup)
        away = fixture.base / "away"
        fixture.git("-C", fixture.repo, "worktree", "add", "-q", "-b", "away", away)
        fixture.log("-x-probe-repo", "s1", record("assistant", [
            use("t1", "Read", file_path=f"{fixture.repo}/AGENTS.md"),
            use("t2", "Bash", command="cat README.md")], fixture.repo))
        plain, same = fixture.run(), fixture.run("--docs", str(away))
        self.assertEqual((same.returncode, same.stdout), (0, plain.stdout))
        self.assertIn("  README.md", plain.stdout)


def codex(kind, **payload):
    return json.dumps({"timestamp": "t", "type": kind, "payload": payload}, ensure_ascii=False, separators=(",", ":"))


def script(call, source):
    return codex("response_item", type="custom_tool_call", name="exec", call_id=call, input=source)


def output(call, value):
    text = "Script completed\nWall time 0.1 seconds\nOutput:\n" + json.dumps(value)
    return codex("response_item", type="custom_tool_call_output", call_id=call,
                 output=[{"type": "input_text", "text": text}])


def spent(response, *numbers):
    names = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens")
    return codex("token_usage_record", response_id=response, usage=dict(zip(names, numbers)))


class CodexRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = fixture = Fixture(cls.addClassCleanup)
        repo, days = fixture.repo, fixture.home / ".codex" / "sessions" / "2026" / "12" / "20"
        days.mkdir(parents=True)
        cls.main, kid, away = (f"0{digit}a2834a-ed62-78c3-82ea-06e2cd32dc26" for digit in "123")
        direct = ('text(await Promise.allSettled([tools.exec_command({cmd:"cat skills/tk-a/SKILL.md; '
                  'git status --short"}),tools.exec_command({cmd:"deploy --token hunter2x \\"SECRETQUOTED\\""})]))')
        stored = ("await eval(load('run'))(`cat skills/tk-a/references/guide.md | head -3\n"
                  "python3 - <<'PY'\nprint('heredocbody')\nPY\nprobe-tool --opt=plainsecret1`)")
        (days / f"rollout-2026-12-20T10-00-00-{cls.main}.jsonl").write_text("\n".join((
            codex("session_meta", id=cls.main, session_id=cls.main, cwd=str(repo), source="vscode"),
            script("c1", direct), script("c1", direct),  # the same call again
            output("c1", [{"status": "fulfilled", "value": {"exit_code": 0, "output": "fine"}},
                          {"status": "fulfilled", "value": {"exit_code": 2, "output": "deploy: no such target\n"}}]),
            script("c2", stored), output("c2", {"exit_code": 0, "output": "x" * 40}),
            # not shell text: a quoted list, a stored command, a message, a path, a heredoc body added piece by
            # piece (its closing word is a string of its own)
            script("c3", """store('obs',load('observe').replace('"three four","five six"',`${load('cut')} --flag v`));"""
                         """text("password hunter2zzz");tools.read_file("skills/tk-topic/SKILL.md");"""
                         """tools.exec_command({cmd:"tee f <<'EOF'\\n"+"secret hunter2abc\\nline two\\n"+"EOF"});"""
                         """tools.exec_command({"cmd":`tee g <<'END'\n`+`dashbody line\n`+`END`})"""),
            codex("response_item", type="function_call", name="spawn_agent", call_id="c4",
                  arguments=json.dumps({"task_name": "probe-task", "message": "gAAAAsecretglob"})),
            codex("response_item", type="message", role="assistant", id="msg1",
                  content=[{"type": "output_text", "text": "y" * 30}]),
            spent("r1", 1000, 900, 0, 7), spent("r1", 1000, 900, 0, 7), spent("r2", 50, 0, 20, 3),
            # a copy of earlier calls kept when the thread was compacted is not a call
            codex("compacted", replacement_history=[{"type": "custom_tool_call", "call_id": "c9",
                                                     "input": "tools.exec_command({cmd:\"compacted-only x\"})"}]),
        )) + "\n")
        (days / f"rollout-2026-12-20T10-05-00-{kid}.jsonl").write_text("\n".join((
            codex("session_meta", id=kid, session_id=cls.main, parent_thread_id=cls.main, cwd=str(repo),
                  source={"subagent": {"thread_spawn": {"parent_thread_id": cls.main}}}),
            codex("turn_context", cwd=str(repo / "skills")),
            script("k1", 'text(await tools.exec_command({cmd:"cat ../AGENTS.md"}))'), spent("r3", 9, 4, 0, 1),
        )) + "\n")
        elsewhere = fixture.base / "elsewhere"
        elsewhere.mkdir()
        (days / f"rollout-2026-12-20T10-09-00-{away}.jsonl").write_text("\n".join((
            codex("session_meta", id=away, session_id=away, cwd=str(elsewhere), source="vscode"),
            script("a1", 'text(await tools.exec_command({cmd:"cat AGENTS.md; other-repo-only --flag"}))'),
        )) + "\n")
        # A forked subagent thread starts with a copy of its parent's first line and calls: it is still a
        # subagent's, and the copied call (and its failure) counts once.
        fork, second = "06" + away[2:], "07" + away[2:]
        (days / f"rollout-2026-12-20T10-12-00-{fork}.jsonl").write_text("\n".join((
            codex("session_meta", id=fork, session_id=cls.main, parent_thread_id=cls.main, forked_from_id=cls.main,
                  cwd=str(repo)),
            codex("session_meta", id=cls.main, session_id=cls.main, cwd=str(repo), source="vscode"),
            script("c1", direct),
            output("c1", [{"status": "fulfilled", "value": {"exit_code": 2, "output": "deploy: no such target\n"}}]),
            # a heredoc whose lines are written as `\n` inside a template literal
            script("f1", "tools.exec_command({cmd:`tee h <<'EOF'\\nTOKENLINE hunter2yyy more\\nEOF\\n"
                         "fork-only-command --flag`})"),
        )) + "\n")
        # A second thread of the same session that is nobody's subagent keeps its calls, as a subagent record.
        (days / f"rollout-2026-12-20T10-13-00-{second}.jsonl").write_text("\n".join((
            codex("session_meta", id=second, session_id=cls.main, cwd=str(repo), source="vscode"),
            script("s1", 'tools.exec_command({cmd:"second-thread-command --flag"})'),
        )) + "\n")
        # A subagent thread in this repository whose session is another repository's counts nowhere, also a
        # forked one that repeats its parent's first line.
        (days / f"rollout-2026-12-20T10-10-00-04{away[2:]}.jsonl").write_text("\n".join((
            codex("session_meta", id="04" + away[2:], session_id=away, parent_thread_id=away, cwd=str(repo)),
            codex("session_meta", id=away, session_id=away, cwd=str(elsewhere), source="vscode"),
            script("p1", 'tools.exec_command({cmd:"orphan-only --flag"})'), spent("r9", 77, 0, 0, 77),
        )) + "\n")
        # A thread whose working directory is gone is kept by the folder name in its path, and reported.
        cls.gone = "05" + away[2:]
        (days / f"rollout-2026-12-20T10-11-00-{cls.gone}.jsonl").write_text("\n".join((
            codex("session_meta", id=cls.gone, session_id=cls.gone, cwd="/gone/probe-repo", source="vscode"),
            script("g1", 'tools.exec_command({cmd:"gone-folder-command /gone/probe-repo/README.md"})'),
        )) + "\n")
        old = days / f"rollout-2026-12-01T10-00-00-0{away[1:]}.jsonl"
        old.write_text(codex("session_meta", id="x", session_id="x", cwd=str(repo)) + "\n"
                       + script("o1", 'tools.exec_command({cmd:"too-old-command --flag"})') + "\n")
        os.utime(old, (time.time() - 30 * 86400,) * 2)
        fixture.log("-x-probe-repo", "s1", record("assistant", [use("t1", "Read", file_path=f"{repo}/AGENTS.md")],
                                                  repo, "m1", (10, 100, 1000, 5)))
        cls.result = fixture.run("--top", "100")
        cls.out = cls.result.stdout

    def row(self, needle):
        return next(line.split() for line in self.out.splitlines() if needle in line)

    def test_scope_names_both_hosts(self):
        self.assertEqual(self.result.returncode, 0, self.result.stderr)
        self.assertIn("Claude Code 세션 1개와 하위 에이전트 기록 0개, Codex 세션 2개와 하위 에이전트 기록 3개", self.out)
        # c1 once (not the fork's copy), c2, c3, c4, one each of the subagent, the fork, the second thread and
        # the gone folder, and Claude's
        self.assertIn("도구 호출 9건", self.out)
        self.assertIn("다른 저장소의 Codex 기록 1개 제외", self.out)
        self.assertIn("폴더 이름으로만 고른 세션 1개 포함", self.out)
        self.assertNotIn("세지 않음", self.out)
        for absent in ("other-repo-only", "too-old-command", "compacted-only", "orphan-only"):
            self.assertNotIn(absent, self.out)
        # a session --match leaves out adds neither its folder nor a count
        unmatched = self.fixture.run("--match", "probe-tool").stdout
        self.assertIn("Codex 세션 1개와 하위 에이전트 기록 3개", unmatched)
        self.assertNotIn("폴더 이름으로만", unmatched)

    def test_reads_and_commands_join_the_same_tables(self):
        self.assertEqual(self.row("  AGENTS.md")[:2], ["1", "1"])  # Claude's; the subagent's `../` cannot be placed
        self.assertEqual(self.row("skills/tk-a/SKILL.md")[:2], ["1", "1"])
        self.assertEqual(self.row("references/guide.md")[:2], ["1", "1"])
        self.assertEqual(self.row(" git status --short")[:2], ["1", "1"])
        self.assertEqual(self.row(" probe-tool")[2:], ["probe-tool", "--opt=…"])
        self.assertEqual(self.row(" deploy")[2:], ["deploy", "--token", "'…'", "'…'"])
        for hidden in ("hunter2x", "SECRETQUOTED", "heredocbody", "plainsecret1", "secretglob", "hunter2zzz",
                       "hunter2abc", "line two", "dashbody", "hunter2yyy", "TOKENLINE"):
            self.assertNotIn(hidden, self.out)
        firsts = {line.split()[2] for line in self.out.split("## 반복 명령")[1].split("## 실패")[0].splitlines()[1:]
                  if line.strip()}
        # of c3 only the two commands that open a heredoc
        self.assertEqual(firsts, {"cat", "git", "deploy", "python3", "probe-tool", "tee", "gone-folder-command",
                                  "fork-only-command", "second-thread-command"})

    def test_a_command_that_ended_non_zero_is_a_failure(self):
        self.assertIn("exec: cat skills/tk-a/SKILL.md → deploy: no such target", self.out)
        self.assertEqual(self.out.split("## 실패한 도구 호출")[1].split("## 토큰")[0].count("exec:"), 1)

    def test_tokens_once_per_response(self):
        self.assertIn("세션 1개: 모델 응답 1번(기록당 중앙값 1), 입력 10, 캐시 쓰기 100, 캐시 읽기 1.0k, 출력 5", self.out)
        self.assertIn("Codex 세션 2개: 모델 응답 2번(기록당 중앙값 1), 입력 130, 캐시 쓰기 20, 캐시 읽기 900, 출력 10",
                      self.out)
        self.assertIn("Codex 하위 에이전트 기록 3개: 모델 응답 1번(기록당 중앙값 0), 입력 5, 캐시 쓰기 0, 캐시 읽기 4, 출력 1",
                      self.out)

    def test_sessions_and_calls(self):
        listed = self.fixture.run("--sessions").stdout
        line = next(line.split() for line in listed.splitlines() if line.startswith(self.main[:8]))
        self.assertEqual(line[1:6], ["2", "900", "20", "10", "4"])
        self.assertEqual(line[6].split("/")[:2], ["-", "30"])  # reasoning is stored encrypted: not counted
        self.assertIn("3개(응답 1", " ".join(line[7:]))
        calls = self.fixture.run("--calls", self.main[:8]).stdout
        self.assertIn(f"## 호출 순서 {self.main}", calls)
        rows = [line.split() for line in calls.split("## 호출 순서")[1].split("\n\n### ")[0].splitlines()[1:]]
        self.assertEqual([row[1] for row in rows], ["exec", "exec", "exec", "spawn_agent"])
        # its three subagent threads follow by number: a Codex thread keeps no description
        self.assertEqual(re.findall(r"(?m)^### 하위 에이전트 기록 (\d+): 모델 응답", calls), ["1", "2", "3"])
        self.assertEqual(rows[0][4:], ["cat", "skills/tk-a/SKILL.md"])
        self.assertEqual(rows[2][4:], ["tee", "f", "<<'…'"])  # the first part that starts like a program
        self.assertGreater(int(rows[0][2]), 150)  # the whole script, not only the strings read from it

    def test_match_keeps_a_session_with_its_subagents(self):
        self.assertIn("Codex 세션 1개와 하위 에이전트 기록 3개", self.fixture.run("--match", "probe-tool").stdout)
        # the whole script is searched, also a string that is not read as a command
        self.assertIn("Codex 세션 1개와 하위 에이전트 기록 3개", self.fixture.run("--match", "tk-topic").stdout)
        self.assertNotIn("Codex 세션", self.fixture.run("--match", "no-such-thing-anywhere").stdout)

    def test_skip_leaves_out_a_session_with_its_threads(self):
        skipped = self.fixture.run("--skip", "probe-tool", "--top", "100").stdout
        self.assertIn("Claude Code 세션 1개와 하위 에이전트 기록 0개, Codex 세션 1개와 하위 에이전트 기록 0개", skipped)
        self.assertIn("--skip probe-tool에 맞는 세션 1개 제외", skipped)
        for absent in ("second-thread-command", "fork-only-command"):  # threads of the skipped session
            self.assertNotIn(absent, skipped)
        self.assertIn("gone-folder-command", skipped)
        # a call of a subagent thread takes the session along
        self.assertIn("Codex 세션 1개와 하위 에이전트 기록 0개, ", self.fixture.run("--skip", "second-thread-command").stdout)


if __name__ == "__main__":
    unittest.main()
