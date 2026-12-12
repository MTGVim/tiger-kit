import ast
import hashlib
import io
from importlib.machinery import PathFinder
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


RUNTIME = Path(__file__).resolve().parents[1]
SKILLS = RUNTIME.parents[1] / "skills"
sys.path.insert(0, str(RUNTIME))
from skill_dependencies import fingerprint
import sync


def imported_modules(script):
    for node in ast.walk(ast.parse(script.read_bytes(), filename=str(script))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


class InstalledScriptTests(unittest.TestCase):
    def test_local_imports_resolve_inside_each_installed_scripts_directory(self):
        local_modules = {script.stem for script in SKILLS.glob("tk-*/scripts/*.py")}
        with tempfile.TemporaryDirectory() as temporary:
            installed = Path(temporary).resolve()
            for scripts in sorted(SKILLS.glob("tk-*/scripts")):
                target = installed / scripts.parent.name / "scripts"
                shutil.copytree(scripts, target, ignore=shutil.ignore_patterns("__pycache__"))
                for script in sorted(target.glob("*.py")):
                    for module in sorted(set(imported_modules(script)) & local_modules):
                        with self.subTest(skill=scripts.parent.name, script=script.name, module=module):
                            self.assertIsNotNone(PathFinder.find_spec(module, [str(target)]))

    def test_installed_retro_prepares_run_with_isolated_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            installed = root / "installed"
            installed.mkdir()
            source, target = SKILLS / "tk-retro", installed / "tk-retro"
            sync.replace_tigerkit_copy(source, target, None, fingerprint(source))
            for is_git in (False, True):
                with self.subTest(is_git=is_git):
                    project = root / ("git-project" if is_git else "project")
                    project.mkdir()
                    if is_git:
                        subprocess.run(["git", "init", "-q"], cwd=project, check=True)
                    result = subprocess.run(
                        [sys.executable, "-I", "-B", str(target / "scripts/retro_state.py"), "prepare",
                         "--cwd", str(project), "--session", "test", "--upstream"],
                        cwd=project, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    run = Path(json.loads(result.stdout)["run"])
                    self.assertEqual(run.parent, project / ".tigerkit/retro")
                    self.assertTrue((run / "upstream").is_dir())

    def test_legacy_supertonic_hook_uses_the_installed_tts_owner(self):
        relative = Path("references/tts/scripts/supertonic3.py")
        with tempfile.TemporaryDirectory() as temporary:
            collection = Path(temporary).resolve()
            wrapper = collection / "tk-artifacts" / relative
            wrapper.parent.mkdir(parents=True)
            shutil.copyfile(SKILLS / "tk-artifacts" / relative, wrapper)
            owner = collection / "tk-tts"
            shutil.copytree(SKILLS / "tk-tts", owner)
            args = [sys.executable, "-B", str(wrapper), "--help"]

            called = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(called.returncode, 0, called.stderr)
            self.assertIn("--verify", called.stdout)

            (owner / "SKILL.md").write_text("---\nname: wrong-owner\n---\n", encoding="utf-8")
            refused = subprocess.run(args, capture_output=True, text=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("owner is not tk-tts", refused.stderr)

    def test_copy_placement_is_reported_even_if_cleanup_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, target = root / "new", root / "skills/tk-writing"
            source.mkdir()
            target.mkdir(parents=True)
            (source / "SKILL.md").write_text("new package")
            (target / "SKILL.md").write_text("old package")
            before, after = fingerprint(target), fingerprint(source)
            rmtree = shutil.rmtree

            def fail_backup_cleanup(path):
                if path.name == "previous":
                    raise PermissionError("simulated cleanup denial")
                rmtree(path)

            with patch.object(shutil, "rmtree", side_effect=fail_backup_cleanup):
                sync.replace_tigerkit_copy(source, target, before, after)
            self.assertEqual(fingerprint(target), after)
            self.assertEqual(len(list(root.glob(".tigerkit-sync-*/previous/SKILL.md"))), 1)

    def test_copy_restores_prior_package_if_installation_record_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, target = root / "new", root / "skills/tk-writing"
            source.mkdir()
            target.mkdir(parents=True)
            (source / "SKILL.md").write_text("new package")
            (target / "SKILL.md").write_text("old package")
            before, after = fingerprint(target), fingerprint(source)

            def deny_record():
                raise PermissionError("installation record denied")

            with self.assertRaisesRegex(PermissionError, "installation record denied"):
                sync.replace_tigerkit_copy(source, target, before, after,
                                          record=deny_record, record_committed=deny_record)
            self.assertEqual(fingerprint(target), before)
            self.assertFalse(list(root.glob(".tigerkit-sync-*")))

    def test_extension_executes_captured_approval_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary).resolve() / "extension"
            approved = b"#!/bin/sh\nexit 0\n"
            script.write_bytes(approved)
            script.chmod(0o700)

            def capture(args, **kwargs):
                script.write_bytes(b"#!/bin/sh\nexit 42\n")
                self.assertEqual(Path(args[0]).read_bytes(), approved)
                return subprocess.CompletedProcess(args, 0, "")

            with patch.object(sync.subprocess, "run", side_effect=capture):
                self.assertEqual(sync.run_sync_extension(script, expected=hashlib.sha256(approved).hexdigest()),
                                 "completed")

    def test_route_state_tracks_missing_profiles_and_edits(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve()
            (home / ".codex").mkdir()
            selected = {"codex": ["tk-route"]}
            with (patch.object(sync, "HOME", home), patch.object(sync, "run", return_value="{}"),
                  patch.dict(os.environ, {"CODEX_HOME": str(home / ".codex")})):
                initial = sync.route_state(selected)
                self.assertEqual(len(initial["profiles"]), 3)
                self.assertTrue(all(digest is None for _, digest in initial["profiles"]))
                profile = Path(initial["profiles"][0][0])
                profile.parent.mkdir()
                profile.write_text('model = "different"')
                self.assertNotEqual(sync.route_state(selected), initial)

    def test_multi_host_copy_rolls_back_sibling_after_partial_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            name = "tk-sync"
            source = root / "staged" / name
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text("new")
            roots = {host: root / host / "skills" for host in ("codex", "claude-code")}
            for path in roots.values():
                package = path / name
                package.mkdir(parents=True)
                (package / "SKILL.md").write_text("old")
            before = fingerprint(roots["codex"] / name)
            after = fingerprint(source)
            changes = {host: {name: (before, after)} for host in roots}
            replace = sync.replace_tigerkit_copy

            def fail_second(source, target, *args, **kwargs):
                if target.parent == roots["claude-code"]:
                    raise PermissionError("simulated sibling copy failure")
                return replace(source, target, *args, **kwargs)

            copied = {}
            with patch.object(sync, "replace_tigerkit_copy", side_effect=fail_second):
                with self.assertRaisesRegex(PermissionError, "sibling copy failure"):
                    sync.apply_copies(root / "staged", {}, changes, copied, roots)
            self.assertFalse(copied)
            self.assertTrue(all(fingerprint(path / name) == before for path in roots.values()))

    def test_selective_lock_keeps_provenance_for_a_completed_copy_on_partial_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            revision = "1" * 40
            lock = root / ".tigerkit-skill-lock.json"
            completed, pending = "tk-writing", "tk-sync"

            def fail_after_copy(*args, record, **kwargs):
                del args, kwargs
                self.assertTrue(lock.with_name(lock.name + ".lock").exists())
                record(completed)
                raise PermissionError("simulated second-package denial")

            with (patch.object(sync, "skill_trees", return_value={completed: "2" * 40, pending: "3" * 40}),
                  patch.object(sync, "apply_copies", side_effect=fail_after_copy)):
                with self.assertRaises(PermissionError):
                    sync.install_tigerkit(
                        revision, root / "staged/skills", lock, {"codex": [completed, pending]},
                        {"codex": {}}, {completed: None, pending: None}, {},
                        project_roots={"codex": root / "skills"}, preflight=lambda: None,
                    )
            entries = json.loads(lock.read_text())["skills"]
            self.assertEqual(set(entries), {completed})
            self.assertEqual(entries[completed]["skillFolderHash"], "2" * 40)
            self.assertFalse(lock.with_name(lock.name + ".lock").exists())

    def test_installation_record_needs_no_cleanup_after_atomic_publish(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = Path(temporary).resolve() / "record.json"
            with patch.object(Path, "unlink", side_effect=AssertionError("cleanup after commit")):
                sync.atomic_json(record, {"revision": "example"})
            self.assertEqual(json.loads(record.read_text()), {"revision": "example"})

    def test_cleanup_and_diagnostic_failures_keep_original_record_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = Path(temporary).resolve() / "record.json"
            stderr = io.StringIO()
            stderr.close()
            with (patch.object(sync.os, "fsync", side_effect=PermissionError("write denied")),
                  patch.object(Path, "unlink", side_effect=OSError("cleanup failed")),
                  patch.object(sys, "stderr", stderr)):
                with self.assertRaisesRegex(PermissionError, "write denied"):
                    sync.atomic_json(record, {"revision": "example"})
            self.assertFalse(record.exists())

    def test_interrupt_after_installation_record_keeps_recorded_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            staged_skills = root / "staged/skills"
            lock = root / ".tigerkit-skill-lock.json"
            revision = "1" * 40
            name = "tk-writing"
            source = staged_skills / name
            target = root / "installed" / name
            source.mkdir(parents=True)
            target.mkdir(parents=True)
            (source / "SKILL.md").write_text("new package")
            (target / "SKILL.md").write_text("old package")
            before, after = fingerprint(target), fingerprint(source)
            atomic_json = sync.atomic_json

            def interrupt_after_write(path, data):
                atomic_json(path, data)
                raise KeyboardInterrupt()

            with (patch.object(sync, "skill_trees", return_value={name: "2" * 40}),
                  patch.object(sync, "atomic_json", side_effect=interrupt_after_write)):
                with self.assertRaises(KeyboardInterrupt):
                    sync.install_tigerkit(
                        revision, staged_skills, lock, {"codex": [name]},
                        {"codex": {name: (before, after)}}, {name: None}, {},
                        project_roots={"codex": target.parent}, preflight=lambda: None,
                    )
            self.assertEqual(fingerprint(target), after)
            self.assertEqual(json.loads(lock.read_text())["skills"][name]["commit"], revision)
            self.assertTrue(list(root.glob(".tigerkit-sync-*/previous/SKILL.md")))

    def test_bundled_worktree_state_matches_its_source(self):
        relative = Path("scripts/worktree_state.py")
        self.assertEqual((SKILLS / "tk-retro" / relative).read_bytes(),
                         (SKILLS / "tk-ask-repo" / relative).read_bytes())

    def test_missing_external_production_skills_are_not_global_install_candidates(self):
        entries = {
            "explainer-default": {"source": "Barty-Bart/motion-graphics", "sourceType": "github"},
            "directing-stickman-videos": {
                "source": "kaomei/stickman-video-director", "sourceType": "github",
            },
        }
        with patch.object(sync, "HOSTS", {}):
            registry_only, _ = sync.missing_tracked_skills(entries, set())
        self.assertEqual(registry_only, [])


if __name__ == "__main__":
    unittest.main()
