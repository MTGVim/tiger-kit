import ast
import hashlib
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


SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "tk-sync/scripts"))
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
    def test_terminal_install_repair_and_hash_bound_migration(self):
        with tempfile.TemporaryDirectory(dir=Path.home()) as temporary:
            home = Path(temporary).resolve()
            bin_dir = home / ".local/bin"
            launcher = bin_dir / "tk-sync"
            runtime = home / ".config/tiger-kit/terminal"
            script = SKILLS / "tk-sync/scripts/install_terminal.py"
            env = {**os.environ, "HOME": str(home),
                   "PATH": os.pathsep.join((str(bin_dir), str(Path(sys.executable).parent), os.defpath))}

            def setup(*args):
                return subprocess.run([sys.executable, "-B", script, *args], env=env,
                                      text=True, capture_output=True)

            def check_launcher():
                result = subprocess.run(["tk-sync", "--help"], env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--dry-run", result.stdout)

            self.assertIn("설치 예정", setup().stdout)
            self.assertFalse(bin_dir.exists())
            installed = setup("--apply")
            self.assertEqual(installed.returncode, 0, installed.stderr)
            check_launcher()
            self.assertIn("변경 없음", setup("--apply").stdout)
            launcher.chmod(0o600)
            self.assertIn("재설치 완료", setup("--apply").stdout)
            check_launcher()

            previous_wrapper = launcher.read_bytes()
            engine, = runtime.glob("sync-*/scripts/sync.py")
            engine.write_text("broken (")
            self.assertIn("재설치 완료", setup("--apply").stdout)
            self.assertNotEqual(launcher.read_bytes(), previous_wrapper)
            check_launcher()

            old = b"#!/bin/sh\nexit 42\n"
            launcher.write_bytes(old)
            approved = hashlib.sha256(old).hexdigest()
            self.assertNotEqual(setup("--apply").returncode, 0)
            self.assertEqual(launcher.read_bytes(), old)
            self.assertNotEqual(setup("--apply", "--replace-sha256", "0" * 64).returncode, 0)
            migrated = setup("--apply", "--replace-sha256", approved)
            self.assertEqual(migrated.returncode, 0, migrated.stderr)
            self.assertIn(old, [item.read_bytes() for item in runtime.glob("previous-*/tk-sync")])
            check_launcher()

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

    def test_bundled_worktree_state_matches_its_source(self):
        relative = Path("scripts/worktree_state.py")
        self.assertEqual((SKILLS / "tk-retro" / relative).read_bytes(),
                         (SKILLS / "tk-ask-repo" / relative).read_bytes())

    def test_missing_motion_graphics_is_not_an_install_candidate(self):
        entries = {
            "explainer-default": {"source": "Barty-Bart/motion-graphics", "sourceType": "github"},
            "directing-stickman-videos": {
                "source": "kaomei/stickman-video-director", "sourceType": "github",
            },
        }
        with patch.object(sync, "HOSTS", {}):
            registry_only, _ = sync.missing_tracked_skills(entries, set(), {"codex": ["tk-artifacts"]})
            candidates, _ = sync.missing_tracked_skills(entries, set(), {"codex": ["tk-video"]})
        self.assertEqual(registry_only, [])
        self.assertEqual([candidate["name"] for candidate in candidates], ["directing-stickman-videos"])


if __name__ == "__main__":
    unittest.main()
