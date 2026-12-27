import ast
from importlib.machinery import PathFinder
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[3] / "skills"


def imported_modules(script):
    for node in ast.walk(ast.parse(script.read_bytes(), filename=str(script))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


class InstalledScriptTests(unittest.TestCase):
    def test_local_imports_resolve_in_the_skill_or_a_required_skill_it_names(self):
        local_modules = {script.stem for script in SKILLS.glob("tk-*/scripts/*.py")}
        with tempfile.TemporaryDirectory() as temporary:
            installed = Path(temporary).resolve()
            for scripts in SKILLS.glob("tk-*/scripts"):
                shutil.copytree(scripts, installed / scripts.parent.name / "scripts",
                                ignore=shutil.ignore_patterns("__pycache__"))
            for scripts in sorted(SKILLS.glob("tk-*/scripts")):
                target = installed / scripts.parent.name / "scripts"
                listed = scripts.parent / "dependencies.json"
                required = json.loads(listed.read_text())["requires"] if listed.exists() else []
                for script in sorted(target.glob("*.py")):
                    text = script.read_text(encoding="utf-8")
                    folders = [target, *(installed / name / "scripts" for name in required if f"{name}/scripts" in text)]
                    for module in sorted(set(imported_modules(script)) & local_modules):
                        with self.subTest(skill=scripts.parent.name, script=script.name, module=module):
                            self.assertIsNotNone(PathFinder.find_spec(module, list(map(str, folders))))


    def test_installed_retro_prepares_run_with_isolated_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            installed = root / "installed"
            installed.mkdir()
            source, target = SKILLS / "tk-retro", installed / "tk-retro"
            shutil.copytree(source, target)
            home = root / "home"
            home.mkdir()
            for is_git in (False, True):
                with self.subTest(is_git=is_git):
                    project = root / ("git-project" if is_git else "project")
                    project.mkdir()
                    if is_git:
                        subprocess.run(["git", "init", "-q"], cwd=project, check=True)
                    result = subprocess.run(
                        [sys.executable, "-I", "-B", str(target / "scripts/retro_state.py"), "prepare",
                         "--cwd", str(project), "--session", "test", "--upstream", "owner/repo"],
                        env={**os.environ, "HOME": str(home)}, cwd=project, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    prepared = json.loads(result.stdout)
                    run = Path(prepared["run"])
                    self.assertEqual(run.parent, project / ".tigerkit/retro")
                    self.assertEqual(prepared["upstream"], [str(home / ".tigerkit/retro/owner-repo" / f"{run.name}.md")])


    def test_bundled_worktree_state_matches_its_source(self):
        relative = Path("scripts/worktree_state.py")
        self.assertEqual((SKILLS / "tk-retro" / relative).read_bytes(),
                         (SKILLS / "tk-ask-repo" / relative).read_bytes())



if __name__ == "__main__":
    unittest.main()
