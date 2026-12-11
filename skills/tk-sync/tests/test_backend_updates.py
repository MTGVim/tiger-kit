import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import backend_updates as hooks
import sync


class BackendUpdateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name).resolve()
        self.selected = {"claude-code": ["tk-artifacts"]}
        self.detected = {"open-artifacts": {"path": "/opt/bin/open-artifacts", "method": "npm-prefix",
                                            "version": "0.26.2"}}

    def test_decline_expires_on_version_series_or_location_change(self):
        _, drafts, _ = hooks.plan(self.state, self.selected, self.detected)
        self.assertEqual([item["name"] for item in drafts], ["open-artifacts"])
        with patch.object(sync, "STATE", self.state), patch("sys.stdout", new_callable=io.StringIO):
            sync.save_backend_decision("decline", "open-artifacts", drafts[0]["fingerprint"])
        observed = self.detected["open-artifacts"]
        observed["version"] = "0.26.3"
        self.assertEqual(hooks.plan(self.state, self.selected, self.detected)[1], [])
        observed["version"] = "0.27.0"
        self.assertEqual(len(hooks.plan(self.state, self.selected, self.detected)[1]), 1)
        observed["version"] = "0.26.2"
        observed["path"] = "/new/prefix/open-artifacts"
        self.assertEqual(len(hooks.plan(self.state, self.selected, self.detected)[1]), 1)

    def test_ace_step_has_no_new_draft_but_preserves_approved_hook(self):
        selected = {"codex": ["tk-music"]}
        detected = {"ace-step": {"path": "/models/ace-step", "method": "lab", "version": "model-revision"}}
        self.assertEqual(hooks.plan(self.state, selected, detected), ([], [], []))

        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "40-ace-step"
        script.write_text("#!/bin/sh\nexit 0\n")
        script.chmod(0o700)
        with patch.object(sync, "STATE", self.state), patch("sys.stdout", new_callable=io.StringIO):
            sync.save_backend_decision("approval", script.name, hooks.digest(script.read_bytes()))
        runnable, drafts, issues = hooks.plan(self.state, selected, detected)
        self.assertEqual([item["name"] for item in runnable], ["ace-step"])
        self.assertFalse(drafts or issues)

    def test_hook_requires_current_digest_and_selected_skill(self):
        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "65-open-artifacts"
        script.write_text('#!/bin/sh\nprintf "%s" "$TIGERKIT_BACKEND_HOSTS" > marker\n')
        script.chmod(0o700)
        runnable, _, issues = hooks.plan(self.state, self.selected, self.detected)
        self.assertFalse(runnable)
        self.assertEqual(len(issues), 1)
        sha = hooks.digest(script.read_bytes())
        with patch.object(sync, "STATE", self.state), patch("sys.stdout", new_callable=io.StringIO):
            sync.save_backend_decision("approval", script.name, sha)
        runnable, _, issues = hooks.plan(self.state, self.selected, self.detected)
        self.assertFalse(issues)
        self.assertFalse((self.state / "marker").exists())
        self.assertFalse(hooks.plan(self.state, {"codex": ["tk-writing"]}, self.detected)[0])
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
        self.assertFalse(hooks.plan(self.state, self.selected, self.detected)[0])

    def test_timed_out_hook_stops_its_child_before_releasing_lock(self):
        folder = self.state / "backends.d"
        folder.mkdir()
        script = folder / "65-open-artifacts"
        script.write_text("#!/bin/sh\n(sleep 1; touch orphan) &\nwait\n")
        script.chmod(0o700)
        sha = hooks.digest(script.read_bytes())
        (self.state / "backend-approvals.json").write_text(json.dumps({script.name: sha}))
        runnable, _, _ = hooks.plan(self.state, self.selected, self.detected)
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
             patch.object(sync, "pending_dependencies", return_value=([], [])), \
             patch.object(sync, "observe_backend_commands", return_value=({}, [])), \
             patch.object(sync.shutil, "which", return_value=None):
            for flags, expected in [
                (["--dry-run", "--full"], set()), ([], {"backend"}), (["--full"], {"backend", "generic"}),
            ]:
                with self.subTest(flags=flags), patch.object(sys, "argv", ["sync.py", *flags]), \
                     patch("sys.stdout", new_callable=io.StringIO) as stdout:
                    for marker in markers.values():
                        (self.state / marker).unlink(missing_ok=True)
                    self.assertEqual(sync.main(), 0)
                    self.assertEqual({marker for marker in markers.values() if (self.state / marker).exists()},
                                     expected)
                    if "--dry-run" in flags:
                        report = json.loads(stdout.getvalue().splitlines()[-1])
                        self.assertEqual(report["planned-backend-scripts"][0]["sha256"], sha)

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

    def test_custom_cli_gets_version_comparison_without_global_reinstall(self):
        cli = self.state / "bin/open-artifacts"
        cli.parent.mkdir()
        cli.touch()
        with patch.object(sync.shutil, "which", return_value="/abs/npm"), \
             patch.object(sync.subprocess, "run", side_effect=[
                 subprocess.CompletedProcess([], 0, stdout="/other/global/node_modules"),
                 subprocess.CompletedProcess([], 0, stdout='"0.26.3"'),
             ]):
            candidate, _ = sync.open_artifacts_cli_update(str(cli), "0.25.2", compare_unmanaged=True)
        self.assertEqual((candidate["method"], candidate["npm_root"]), ("custom-or-bundled", None))
        self.assertEqual(candidate["latest"], "0.26.3")

    def test_claude_fallback_checks_installed_plugin_instead_of_reinstalling(self):
        rows = [
            {"id": "open-artifacts@open-artifacts", "scope": "project", "version": "0.99.0"},
            {"id": "open-artifacts@open-artifacts", "scope": "user", "version": "0.25.2",
             "enabled": True, "installPath": str(self.state)},
        ]
        with patch.object(sync, "optional_inventory", return_value=rows) as inventory:
            result = sync.claude_open_artifacts_inventory()
        self.assertEqual(result["version"], "0.25.2")
        self.assertEqual(result["path"], str(self.state))
        inventory.assert_called_once_with(["claude", "plugin", "list", "--json"], identity="id")

    def test_plugin_marked_current_is_compared_against_daemon(self):
        plugins = {"claude-code": {"version": "0.25.2", "state": "current"}}
        report = sync.open_artifacts_comparison("0.25.2", {"daemon": "0.26.3", "selected": "0.26.3"}, plugins)
        self.assertTrue(report.startswith("warning: "))
        for field in ("데몬 0.26.3", "CLI 0.25.2", "플러그인 claude-code 0.25.2", "CLI 기준"):
            self.assertIn(field, report)


if __name__ == "__main__":
    unittest.main()
