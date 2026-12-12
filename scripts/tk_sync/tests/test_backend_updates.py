import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend_updates as hooks
import sync


class BackendUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name).resolve()
        self.selected = {"claude-code": ["tk-artifacts"]}

    def test_ace_step_preserves_approved_hook(self):
        selected = {"codex": ["tk-music"]}
        self.assertEqual(hooks.plan(self.state, selected), ([], []))

        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "40-ace-step"
        script.write_text("#!/bin/sh\nexit 0\n")
        script.chmod(0o700)
        with patch.object(sync, "STATE", self.state), patch("sys.stdout", new_callable=io.StringIO):
            sync.save_backend_decision("approval", script.name, hooks.digest(script.read_bytes()))
        runnable, issues = hooks.plan(self.state, selected)
        self.assertEqual([item["name"] for item in runnable], ["ace-step"])
        self.assertFalse(issues)
        self.assertEqual(hooks.plan(self.state, selected, only="open-artifacts"), ([], []))

    def test_hook_requires_current_digest_and_selected_skill(self):
        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "65-open-artifacts"
        script.write_text('#!/bin/sh\nprintf "%s" "$TIGERKIT_BACKEND_HOSTS" > marker\n')
        script.chmod(0o700)
        runnable, issues = hooks.plan(self.state, self.selected)
        self.assertFalse(runnable)
        self.assertEqual(len(issues), 1)
        sha = hooks.digest(script.read_bytes())
        with patch.object(sync, "STATE", self.state), patch("sys.stdout", new_callable=io.StringIO):
            sync.save_backend_decision("approval", script.name, sha)
        runnable, issues = hooks.plan(self.state, self.selected)
        self.assertFalse(issues)
        self.assertEqual(hooks.plan(self.state, self.selected, only="open-artifacts"), (runnable, []))
        self.assertFalse((self.state / "marker").exists())
        self.assertFalse(hooks.plan(self.state, {"codex": ["tk-writing"]})[0])
        self.assertEqual(hooks.execute(runnable[0], cwd=self.state), "completed")
        self.assertEqual((self.state / "marker").read_text(), "claude-code")
        approvals = self.state / "backend-approvals.json"
        original = approvals.read_text()
        approvals.write_text("{}")
        with self.assertRaisesRegex(ValueError, "승인이 실행 전에"):
            hooks.execute(runnable[0], cwd=self.state)
        approvals.write_text(original)
        script.write_text("#!/bin/sh\nexit 0\n")
        with self.assertRaisesRegex(ValueError, "승인 뒤"):
            hooks.execute(runnable[0], cwd=self.state)
        self.assertFalse(hooks.plan(self.state, self.selected)[0])

    def test_timed_out_hook_stops_its_child_before_releasing_lock(self):
        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "65-open-artifacts"
        script.write_text("#!/bin/sh\n(sleep 1; touch orphan) &\nwait\n")
        script.chmod(0o700)
        sha = hooks.digest(script.read_bytes())
        (self.state / "backend-approvals.json").write_text(json.dumps({script.name: sha}))
        runnable, _ = hooks.plan(self.state, self.selected)
        with patch.object(hooks, "HOOK_TIMEOUT_SECONDS", 0.2), \
             self.assertRaises(subprocess.TimeoutExpired) as failure:
            hooks.execute(runnable[0], cwd=self.state)
        # An un-killed subprocess keeps the captured output pipe open until it touches the file.
        self.assertFalse((self.state / "orphan").exists(), failure.exception)

    def test_full_sync_preserves_generic_scripts_without_repeating_backend(self):
        folder, legacy = self.state / "backends.d", self.state / "sync.d"
        folder.mkdir()
        legacy.mkdir()
        name = "65-open-artifacts"
        markers = {folder / name: "backend", legacy / name: "duplicate", legacy / "60-general": "generic"}
        for script, marker in markers.items():
            script.write_text(f"#!/bin/sh\ntouch {marker}\n")
            script.chmod(0o700)
        sha = hooks.digest((folder / name).read_bytes())
        (self.state / "backend-approvals.json").write_text(json.dumps({name: sha}))
        with patch.object(sync, "STATE", self.state), patch.object(sync, "HOME", self.state), \
             patch.object(sync, "bootstrap_sync", return_value="a" * 40), \
             patch.object(sync, "global_lock_path", return_value=self.state / "skills-lock.json"), \
             patch.object(sync, "read_global_lock", return_value={"skills": {}}), \
             patch.object(sync, "tigerkit_plan", return_value=(self.selected, {}, {})), \
             patch("skill_dependencies.read_catalog", return_value={}), \
             patch("skill_dependencies.trusted_source", return_value=(None, {}, None, {"source_head": "a" * 40})), \
             patch.object(sync, "install_tigerkit", return_value="verified"), \
             patch.object(sync, "guidance", return_value="verified"), \
             patch.object(sync, "excluded_guidance", return_value=[]), \
             patch.object(sync, "dependency_hosts", return_value=self.selected), \
             patch.object(sync, "pending_dependencies", side_effect=AssertionError("unexpected media probe")), \
             patch.object(sync.shutil, "which", return_value=None):
            for flags, expected in [
                (["--dry-run", "--full"], set()), ([], {"backend"}), (["--full"], {"backend", "generic"}),
            ]:
                with self.subTest(flags=flags), patch.object(sys, "argv", ["sync.py", "--legacy-backends", *flags]), \
                     patch("sys.stdout", new_callable=io.StringIO) as stdout:
                    for marker in markers.values():
                        (self.state / marker).unlink(missing_ok=True)
                    self.assertEqual(sync.main(), 0)
                    self.assertEqual({marker for marker in markers.values() if (self.state / marker).exists()},
                                     expected)
                    if "--dry-run" in flags:
                        report = json.loads(stdout.getvalue().splitlines()[-1])
                        self.assertEqual(report["planned-backend-scripts"][0]["sha256"], sha)
                        self.assertEqual(report["sync-extensions"], [
                            {"path": str(legacy / "60-general"), "run": True, "reason": None},
                            {"path": str(legacy / name), "run": False,
                             "reason": "approved backend already covers this tool"},
                        ])

    def test_shared_copy_reports_configured_consumer_once(self):
        root = self.state
        shared, claude = root / ".agents/skills", root / ".claude/skills"
        shared.mkdir(parents=True)
        claude.mkdir(parents=True)
        (shared / "tk-artifacts").mkdir()
        (claude / "tk-artifacts").symlink_to(shared / "tk-artifacts")
        selection = {"codex": ["tk-artifacts"]}
        with patch.object(sync, "HOSTS", {"codex": shared, "claude-code": claude}), \
             patch.object(sync, "HOME", root), \
             patch.dict(sync.os.environ, {"CLAUDE_CONFIG_DIR": "", "CODEX_HOME": ""}):
            self.assertEqual(sync.dependency_hosts(selection), self.selected)
            self.assertEqual(sync.dependency_hosts(selection, "codex"), {})
            (root / ".codex").mkdir()
            self.assertEqual(sync.dependency_hosts(selection), {**selection, **self.selected})

    def test_entire_claude_collection_can_link_to_shared_collection(self):
        root = self.state
        shared = root / ".agents/skills"
        shared.mkdir(parents=True)
        (root / ".claude").mkdir()
        claude = root / ".claude/skills"
        claude.symlink_to(shared)
        with patch.object(sync, "HOSTS", {"codex": shared, "claude-code": claude}), \
             patch.object(sync, "HOME", root), \
             patch.dict(sync.os.environ, {"CLAUDE_CONFIG_DIR": "", "CODEX_HOME": ""}):
            self.assertEqual(sync.dependency_hosts({"codex": ["tk-artifacts"]}), self.selected)

    def test_missing_open_artifacts_proposes_actual_codex_install_target(self):
        with patch.object(sync.shutil, "which", return_value=None), \
             patch.object(sync, "pending_gh_extensions", return_value=([], [])):
            candidates, _ = sync.pending_dependencies({"codex": ["tk-artifacts"]},
                                                      {"codex": sync.HOSTS["codex"]})
        self.assertEqual(candidates[0]["hosts"], ["codex"])
        self.assertEqual(candidates[0]["source"], "https://open-artifacts.ai/install/")


if __name__ == "__main__":
    unittest.main()
