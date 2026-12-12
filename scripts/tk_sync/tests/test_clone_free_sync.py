"""Exercise direct-download bootstrap, approved install and alias backups."""

from contextlib import redirect_stderr
import hashlib
import io
import json
import os
import runpy
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError


ROOT = Path(__file__).resolve().parents[3]
WRAPPER = ROOT / "skills/tk-sync/scripts/sync.py"
ALIAS = WRAPPER.with_name("shell_alias.py")
REVISION = "a" * 40
TREE = "b" * 40
BOOTSTRAP = "https://raw.githubusercontent.com/MTGVim/tiger-kit/main/skills/tk-sync/SKILL.md"
RUNNER = """
import io, json, runpy, sys
from pathlib import Path
from unittest.mock import patch
import urllib.request

fixture, log, wrapper, *argv = sys.argv[1:]
fixture, log = Path(fixture), Path(log)
def get(request, **kwargs):
    url = request.full_url
    with log.open('a') as out:
        print(url, file=out)
    if '/commits/main' in url:
        return io.BytesIO(json.dumps({'sha': 'a'*40, 'commit': {'tree': {'sha': 'b'*40}}}).encode())
    if '/git/trees/' in url:
        tree = url.split('/git/trees/', 1)[1].split('?', 1)[0]
        package_tree = fixture / (tree + '.json')
        return io.BytesIO((package_tree if package_tree.is_file() else fixture / 'tree.json').read_bytes())
    marker = '/'+ 'a'*40 +'/'
    if marker in url:
        from urllib.parse import unquote
        return io.BytesIO((fixture / unquote(url.split(marker, 1)[1])).read_bytes())
    raise AssertionError(url)
sys.argv = [wrapper, *argv]
with patch.object(urllib.request, 'urlopen', get):
    runpy.run_path(wrapper, run_name='__main__')
"""


def sha(kind, data):
    return hashlib.sha1(kind + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()


class GitHubAuthentication(unittest.TestCase):
    def setUp(self):
        self.launcher = runpy.run_path(str(WRAPPER))
        self.api = self.launcher["api"]
        self.namespace = self.api.__globals__
        self.warning = io.StringIO()

    def test_cli_lookup_ignores_relative_path_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            name = "gh.exe" if os.name == "nt" else "gh"
            tool = folder / name
            tool.write_bytes(b"fixture")
            tool.chmod(0o700)
            with patch.object(os, "get_exec_path", return_value=["", ".", "relative"]):
                self.assertIsNone(self.launcher["github_cli"]())
            with patch.object(os, "get_exec_path", return_value=[".", temp]):
                self.assertEqual(self.launcher["github_cli"](), str(tool))

    def test_missing_or_unconfirmed_login_warns_once_and_uses_public_rest(self):
        for tool in (None, "gh-path"):
            with self.subTest(tool=tool):
                self.launcher["authenticated_gh"].cache_clear()
                self.warning = io.StringIO()
                with (patch.dict(self.namespace, {"github_cli": lambda: tool}),
                      patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as gh,
                      patch.dict(self.namespace, {"get": lambda *_: b'{"sha":"public"}'}),
                      redirect_stderr(self.warning)):
                    self.assertEqual(self.api("/commits/main"), {"sha": "public"})
                    self.assertEqual(self.api("/git/trees/tree"), {"sha": "public"})
                self.assertEqual(gh.call_count, int(tool is not None))
                self.assertEqual(self.warning.getvalue().count("gh auth login"), 1)
                self.assertIn("시간당 60회", self.warning.getvalue())

    def test_authenticated_rest_uses_explicit_host_without_logging_status_or_debug(self):
        completed = [subprocess.CompletedProcess([], 0),
                     subprocess.CompletedProcess([], 0, stdout=b'{"sha":"authenticated"}')]
        with (patch.dict(self.namespace, {"github_cli": lambda: "gh-path"}),
              patch.object(subprocess, "run", side_effect=completed) as gh,
              patch.dict(os.environ, {"GH_DEBUG": "api", "GH_FORCE_TTY": "100"}),
              redirect_stderr(self.warning)):
            self.assertEqual(self.api("/commits/main"), {"sha": "authenticated"})
        status, request = gh.call_args_list
        self.assertEqual(status.args[0], [
            "gh-path", "auth", "status", "--active", "--hostname", "github.com", "--no-refresh",
        ])
        self.assertEqual(status.kwargs["stdout"], subprocess.DEVNULL)
        self.assertEqual(request.args[0], [
            "gh-path", "api", "--hostname", "github.com", "--method", "GET",
            "repos/MTGVim/tiger-kit/commits/main",
        ])
        for call in (status, request):
            self.assertEqual(call.kwargs["stderr"], subprocess.DEVNULL)
            self.assertNotIn("GH_DEBUG", call.kwargs["env"])
            self.assertNotIn("GH_FORCE_TTY", call.kwargs["env"])
        self.assertEqual(self.warning.getvalue(), "")

    def test_public_rate_limit_reports_retry_without_hitting_endpoint_again(self):
        def limited(url, _limit):
            raise HTTPError(url, 403, "rate limit exceeded",
                            {"x-ratelimit-remaining": "0", "retry-after": "30"}, None)

        with (patch.dict(self.namespace, {"github_cli": lambda: None}),
              patch.dict(self.namespace, {"get": limited}), redirect_stderr(self.warning)):
            with self.assertRaisesRegex(ValueError, "HTTP 403.*30초"):
                self.api("/commits/main")


class CloneFreeSync(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.events = self.root / "requests"
        launcher_dir = self.home / "launcher"
        launcher_dir.mkdir()
        self.launcher = launcher_dir / "sync.py"
        shutil.copyfile(WRAPPER, self.launcher)
        tools = self.root / "bin"
        tools.mkdir()
        git = tools / "git"
        git.write_text('#!/bin/sh\ntouch "$HOME/git-called"\nexit 98\n')
        git.chmod(0o700)
        self.env = {**os.environ, "HOME": str(self.home), "PATH": str(tools) + os.pathsep + os.defpath}
        if os.name == "nt":
            self.env.update(USERPROFILE=str(self.home), SystemRoot=os.environ["SystemRoot"])
        self.env["PYTHONIOENCODING"] = "utf-8"
        for key in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "HERMES_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME"):
            self.env.pop(key, None)

    def fixture(self):
        source = self.root / "remote"
        (source / "scripts").mkdir(parents=True)
        shutil.copytree(ROOT / "scripts/tk_sync", source / "scripts/tk_sync",
                        ignore=shutil.ignore_patterns("tests", "__pycache__"))
        for name in ("tk-sync", "tk-update", "tk-questioning", "tk-writing", "tk-skill-vet"):
            shutil.copytree(ROOT / "skills" / name, source / "skills" / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        if os.name == "nt":
            skill = source / "skills/tk-sync/SKILL.md"
            skill.write_bytes(skill.read_bytes().replace(b"\r\n", b"\n"))
        records = []
        for path in source.rglob("*"):
            relative = path.relative_to(source).as_posix()
            if path.is_dir():
                records.append({"path": relative, "type": "tree", "sha": "c" * 40})
                continue
            data = path.read_bytes()
            records.append({"path": relative, "type": "blob", "mode": "100644",
                            "sha": sha(b"blob", data), "size": len(data)})
        (source / "tree.json").write_text(json.dumps({"sha": TREE, "truncated": False, "tree": records}))
        return source

    def sync(self, source, *args):
        if self.launcher.name == "sync.py" and "--full" in args and "--legacy-backends" not in args:
            args = ("--legacy-backends", *args)
        return subprocess.run([sys.executable, "-B", "-c", RUNNER, str(source), str(self.events),
                               str(self.launcher), *args], env=self.env, cwd=self.home, text=True,
                              encoding="utf-8", capture_output=True)

    @unittest.skipUnless(os.name == "nt", "native Windows installation")
    def test_windows_sync_installs_and_releases_the_package_lock(self):
        source = self.fixture()
        options = ("--agent", "codex", "--skill", "tk-sync", "--scope", "global", "--output", "details")
        preview = self.sync(source, *options, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        plan = json.loads(preview.stdout)
        collection = self.home / ".agents/skills"
        self.assertFalse(collection.exists())
        apply = self.sync(source, *options, "--apply", "--revision", plan["revision"],
                          "--approval", plan["approval"])
        self.assertEqual(apply.returncode, 0, apply.stderr)
        self.assertTrue((collection / "tk-sync/scripts/sync.py").is_file())
        self.assertFalse((self.home / ".agents/.skill-lock.json.lock").exists())
        self.assertFalse((self.home / ".codex").exists())
        again = self.sync(source, *options, "--dry-run")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(json.loads(again.stdout)["upgrade"], [])
        self.assertEqual(json.loads(again.stdout)["missing"], [])

        package = collection / "tk-sync"
        entries = json.loads((source / "tree.json").read_text())["tree"]
        prefix = "skills/tk-sync/"
        locked = [{**row, "path": row["path"][len(prefix):]} for row in entries
                  if row["path"].startswith(prefix)]
        (source / ("c" * 40 + ".json")).write_text(json.dumps(
            {"sha": "c" * 40, "truncated": False, "tree": locked}))
        skill = package / "SKILL.md"
        original = skill.read_bytes().replace(b"\r\n", b"\n")
        skill.write_bytes(original.replace(b"\n", b"\r\n"))
        preview = self.sync(source, *options, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout)["upgrade"], ["tk-sync"])
        user_edit = original + b"\nLocal edit\n"
        skill.write_bytes(user_edit)
        refused = self.sync(source, *options, "--dry-run")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("installed copy differs", refused.stderr)
        self.assertEqual(skill.read_bytes(), user_edit)

    def test_direct_bootstrap_upgrades_to_complete_skill_and_preserves_modified_copy(self):
        source = self.fixture()
        package = self.home / ".agents/skills/tk-sync"
        package.mkdir(parents=True)
        skill = package / "SKILL.md"
        body = (ROOT / "skills/tk-sync/SKILL.md").read_bytes()
        skill.write_bytes(body)
        lock = self.home / ".agents/.skill-lock.json"
        digest = hashlib.sha256(b"SKILL.md\0" + str(len(body)).encode() + b"\0" + body).hexdigest()
        original = {"source": BOOTSTRAP, "sourceUrl": BOOTSTRAP, "sourceType": "download",
                    "skillPath": "SKILL.md", "skillFolderHash": digest}
        lock.write_text(json.dumps({"version": 3, "skills": {"tk-sync": original}}))
        options = ("--agent", "codex", "--skill", "tk-sync", "--scope", "global", "--output", "details")
        preview = self.sync(source, *options, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        approval = json.loads(preview.stdout)["approval"]
        self.assertFalse((package / "scripts").exists())
        skill.write_bytes(body + b"changed")
        blocked = self.sync(source, *options, "--apply", "--approval", approval)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertEqual(skill.read_bytes(), body + b"changed")
        skill.write_bytes(body)
        applied = self.sync(source, *options, "--apply", "--approval", approval, "--revision", REVISION)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual((package / "scripts/sync.py").read_bytes(), WRAPPER.read_bytes())
        self.assertEqual(json.loads(lock.read_text())["skills"]["tk-sync"]["commit"], REVISION)
        self.assertFalse(any("/skills/tk-groom/" in url for url in self.events.read_text().splitlines()))
        self.assertFalse((self.home / ".local/bin/tk-sync").exists())
        self.assertFalse((self.home / "git-called").exists())

    def test_shared_lock_requires_all_direct_copies_to_be_upgraded_together(self):
        source = self.fixture()
        package_dirs = [self.home / f"{host}/skills/tk-sync" for host in (".agents", ".claude")]
        body = (ROOT / "skills/tk-sync/SKILL.md").read_bytes()
        for directory in package_dirs:
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_bytes(body)
        lock = self.home / ".agents/.skill-lock.json"
        digest = hashlib.sha256(b"SKILL.md\0" + str(len(body)).encode() + b"\0" + body).hexdigest()
        original = {"source": BOOTSTRAP, "sourceUrl": BOOTSTRAP, "sourceType": "download",
                    "skillPath": "SKILL.md", "skillFolderHash": digest}
        lock.write_text(json.dumps({"version": 3, "skills": {"tk-sync": original}}))
        scoped = self.sync(source, "--agent", "codex", "--dry-run")
        self.assertNotEqual(scoped.returncode, 0)
        self.assertIn("sync together", scoped.stderr)
        preview = self.sync(source, "--dry-run", "--output", "details")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        stale = self.sync(source, "--revision", "1" * 40)
        self.assertNotEqual(stale.returncode, 0)
        self.assertTrue(all(not (d / "scripts").exists() for d in package_dirs))
        approval = json.loads(preview.stdout.splitlines()[-1])["approval"]
        changed = self.sync(source, "--revision", REVISION, "--approval", approval, "--force")
        self.assertNotEqual(changed.returncode, 0)
        self.assertTrue(all(not (d / "scripts").exists() for d in package_dirs))
        applied = self.sync(source, "--revision", REVISION, "--approval", approval)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue(all((d / "scripts/sync.py").is_file() for d in package_dirs))
        skills = self.root / "bin/skills"
        skills.write_text('#!/bin/sh\ntouch "$HOME/skills-called"\nexit 98\n')
        skills.chmod(0o700)
        full_preview = self.sync(source, "--full", "--output", "details")
        self.assertEqual(full_preview.returncode, 0, full_preview.stderr)
        full_approval = json.loads(full_preview.stdout.splitlines()[-1])["approval"]
        full = self.sync(source, "--full", "--revision", REVISION, "--approval", full_approval)
        self.assertEqual(full.returncode, 0, full.stderr)
        self.assertFalse((self.home / "skills-called").exists())
        self.assertFalse((self.home / "git-called").exists())

        if os.name == "nt":
            return
        pretty = self.sync(source, "--pretty", "--full")
        self.assertEqual(pretty.returncode, 0, pretty.stderr)
        args = shlex.split(pretty.stdout.splitlines()[-1])[3:]
        self.assertEqual(args[:3], ["--pretty", "--legacy-backends", "--full"])
        (lock.parent / (lock.name + ".lock")).touch()
        blocked = self.sync(source, *args)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("동기화 실패", blocked.stdout)
        self.assertIn(lock.name + ".lock", blocked.stdout)

    def test_approval_refuses_new_guidance_and_an_extension_added_after_preview(self):
        source = self.fixture()
        preview = self.sync(source, "--full", "--output", "details")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        approval = json.loads(preview.stdout.splitlines()[-1])["approval"]
        (self.home / ".claude").mkdir()
        changed = self.sync(source, "--full", "--revision", REVISION, "--approval", approval)
        self.assertNotEqual(changed.returncode, 0)
        self.assertFalse((self.home / ".claude/CLAUDE.md").exists())
        (self.home / ".claude").rmdir()
        extension = self.home / ".config/tiger-kit/sync.d/new-script"
        extension.parent.mkdir(parents=True)
        extension.write_text('#!/bin/sh\ntouch "$HOME/extension-ran"\n')
        extension.chmod(0o700)
        changed = self.sync(source, "--full", "--revision", REVISION, "--approval", approval)
        self.assertNotEqual(changed.returncode, 0)
        self.assertFalse((self.home / "extension-ran").exists())

    def test_rejects_download_mismatch_before_running_engine(self):
        source = self.fixture()
        engine = source / "scripts/tk_sync/sync.py"
        engine.write_bytes(b" " * engine.stat().st_size)
        result = self.sync(source, "--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("지문", result.stderr)
        self.assertFalse((self.home / ".config").exists())

    @unittest.skipIf(os.name == "nt", "POSIX terminal command")
    def test_pretty_preview_prints_an_approved_command_for_the_same_project(self):
        source = self.fixture()
        project = self.home / "project with spaces"
        project.mkdir()
        options = ("--agent", "codex", "--skill", "tk-sync", "--scope", "project",
                   "--target", str(project))
        preview = self.sync(source, "--pretty", *options, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        collection = project / ".agents/skills"
        self.assertFalse(collection.exists())
        python, bytecode_flag, launcher, *args = shlex.split(preview.stdout.splitlines()[-1])
        self.assertEqual((python, bytecode_flag, launcher), (sys.executable, "-B", str(self.launcher)))
        self.assertEqual(args[:len(options) + 2], ["--pretty", *options, "--apply"])
        details = self.sync(source, "--pretty", *options, "--dry-run", "--output", "details")
        self.assertEqual(details.returncode, 0, details.stderr)
        self.assertEqual(args[-1], json.loads(details.stdout)["approval"])
        applied = self.sync(source, *args)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue((collection / "tk-sync/scripts/sync.py").is_file())
        self.assertIn("동기화 확인 완료", applied.stdout)

    def test_update_entry_uses_the_first_party_plan_and_installs_its_dependencies(self):
        source = self.fixture()
        runtime = self.home / "runtime"
        for name in ("tk-sync", "tk-update"):
            shutil.copytree(source / "skills" / name, runtime / name)
        self.launcher = runtime / "tk-update/scripts/update.py"
        project = self.home / "project"
        project.mkdir()
        options = ("--agent", "codex", "--skill", "tk-update", "--scope", "project",
                   "--target", str(project))
        preview = self.sync(source, *options, "--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        plan = json.loads(preview.stdout)
        self.assertIn("tk-sync", plan["closure"])
        self.assertIn("tk-skill-vet", plan["closure"])
        applied = self.sync(source, *options, "--apply", "--revision", plan["revision"],
                            "--approval", plan["approval"])
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue((project / ".agents/skills/tk-update/scripts/update.py").is_file())
        general = self.sync(source, "--dry-run", "--agent", "codex")
        self.assertEqual(general.returncode, 0, general.stderr)
        self.assertIn("pending-retirement", json.loads(general.stdout.splitlines()[-1]))

    @unittest.skipUnless(shutil.which("zsh"), "zsh required")
    def test_alias_backs_up_original_bytes_and_refuses_stale_approval(self):
        rc = self.home / ".zshrc"
        original = b"alias tk-sync='echo previous'\nexport keep=preserved\n"
        rc.write_bytes(original)
        rc.chmod(0o640)
        args = [sys.executable, "-B", str(ALIAS), "--shell", "zsh", "--rc", str(rc),
                "--launcher", str(self.launcher)]
        def alias(*extra):
            return subprocess.run([*args, *extra], env=self.env, text=True, capture_output=True)
        preview = alias()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        approval = preview.stdout.splitlines()[-1].split()[-1]
        self.assertEqual(rc.read_bytes(), original)
        self.assertEqual(list(self.home.glob(".tigerkit-alias-backup-*")), [])
        rc.write_bytes(original + b"# concurrent edit\n")
        self.assertNotEqual(alias("--apply", approval).returncode, 0)
        rc.write_bytes(original)
        self.launcher.write_bytes(b"changed runner")
        self.assertNotEqual(alias("--apply", approval).returncode, 0)
        self.assertEqual(rc.read_bytes(), original)
        shutil.copyfile(WRAPPER, self.launcher)
        result = alias("--apply", approval)
        self.assertEqual(result.returncode, 0, result.stderr)
        backup, = self.home.glob(".tigerkit-alias-backup-*/.zshrc")
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.assertEqual(rc.stat().st_mode & 0o777, 0o640)
        self.assertTrue(rc.read_bytes().startswith(original))
        executed = subprocess.run(["zsh", "-i", "-c", "alias tk-sync && tk-sync --help"],
                                  env={**self.env, "ZDOTDIR": str(self.home)}, text=True, capture_output=True)
        self.assertEqual(executed.returncode, 0, executed.stderr)
        self.assertTrue(executed.stdout.splitlines()[0].endswith("--pretty'"))
        self.assertIn("--dry-run", executed.stdout)


if __name__ == "__main__":
    unittest.main()
