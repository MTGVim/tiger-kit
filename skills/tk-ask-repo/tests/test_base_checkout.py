"""base_checkout.py on throwaway repositories: what it links, and what it refuses to delete."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/base_checkout.py"


class BaseCheckout(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve() / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.write("app.txt", "before")
        self.write("package-lock.json", "1")
        self.write(".gitignore", "node_modules/\n.env.local\ndist/\n")
        self.write("node_modules/dep/index.js", "dep")
        self.write("node_modules/.bin/dep", "bin")
        self.write("node_modules/.vite/deps/dep.js", "cache of the current server")
        self.write(".env.local", "KEY=fake")
        self.commit()
        self.before = self.git("rev-parse", "HEAD")
        self.write("app.txt", "after")
        self.commit()
        self.base = self.repo / ".tigerkit/tmp/tk-test/run/baseline-source"

    def git(self, *args, cwd=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd or self.repo,
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, cwd=None):
        self.git("add", "-A", cwd=cwd)
        self.git("commit", "-qm", "x", cwd=cwd)

    def write(self, name, text):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text)

    def run_tool(self, command, *rest, code=0, run="run"):
        done = subprocess.run([sys.executable, str(SCRIPT), command, "--repo", str(self.repo), "--skill", "tk-test",
                               "--run-id", run, *rest], capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stderr)
        return json.loads(done.stdout) if code == 0 else done.stderr

    def create(self, *rest, **kwargs):
        return self.run_tool("create", "--rev", self.before, *rest, **kwargs)

    def test_create_and_remove_leave_the_repository_as_it_was(self):
        state = lambda: (self.git("for-each-ref"), self.git("worktree", "list"), self.git("status", "--porcelain"))
        before = state()
        made = self.create("--copy", ".env.local")
        self.assertEqual((made["linked"].keys(), made["not_linked"]), ({"node_modules": 0}.keys(), {}))
        self.assertEqual((self.base / "app.txt").read_text(), "before")
        self.assertEqual((self.base / "node_modules/dep/index.js").read_text(), "dep")
        self.assertEqual((self.base / "node_modules/.bin/dep").read_text(), "bin")
        self.assertFalse((self.base / "node_modules/.vite").exists())
        (self.base / "node_modules/.vite").mkdir()
        self.assertEqual((self.base / ".env.local").stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD", cwd=self.base), "HEAD")
        (self.base / "dist").mkdir()
        (self.base / "dist/out.js").write_text("built")
        self.run_tool("remove")
        self.assertFalse(self.base.exists())
        self.assertEqual((self.repo / "node_modules/dep/index.js").read_text(), "dep")
        self.assertTrue((self.repo / "node_modules/.vite/deps/dep.js").exists())
        self.assertEqual(state(), before)

    def test_dependencies_that_would_mix_code_are_not_linked(self):
        self.write("package-lock.json", "2")
        self.assertIn(".", self.create()["not_linked"])
        self.assertFalse((self.base / "node_modules").exists())
        self.run_tool("remove")
        self.write("package-lock.json", "1")
        (self.repo / "packages/ui").mkdir(parents=True)
        (self.repo / "node_modules/@org").mkdir()
        (self.repo / "node_modules/@org/ui").symlink_to("../../packages/ui")
        self.assertIn(".", self.create()["not_linked"])

    def test_remove_keeps_user_changes(self):
        edits = {
            "app.txt": lambda: (self.base / "app.txt").write_text("edited"),
            "new.txt": lambda: (self.base / "new.txt").write_text("new"),
            ".env.local": lambda: (self.base / ".env.local").write_text("KEY=mine"),
            ".tigerkit": lambda: (self.base / ".tigerkit").mkdir(),
            "commit": lambda: ((self.base / "app.txt").write_text("edited"), self.commit(cwd=self.base)),
        }
        for name, edit in edits.items():
            with self.subTest(name):
                self.create("--copy", ".env.local")
                edit()
                self.assertIn(name, self.run_tool("remove", code=1))
                self.assertTrue(self.base.exists())
                shutil.rmtree(self.base)

    def test_remove_needs_this_runs_marker(self):
        self.create()
        other = self.base.parent.parent / "other/baseline-source"
        shutil.copytree(self.base, other, symlinks=True)
        other.parent.chmod(0o700)
        self.assertIn("another run", self.run_tool("remove", code=1, run="other"))
        (self.base / ".git/tigerkit-base-checkout.json").unlink()
        self.assertIn("metadata", self.run_tool("remove", code=1))
        self.assertTrue(self.base.exists() and other.exists())

    def test_failed_create_leaves_nothing_and_never_replaces(self):
        self.create("--copy", "missing.env", code=1)
        self.assertFalse(self.base.exists())
        self.create()
        self.create(code=1)
        self.assertTrue((self.base / "app.txt").exists())


if __name__ == "__main__":
    unittest.main()
