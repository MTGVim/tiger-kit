"""Exercise the package boundary with disposable Git fixtures, without loading a skill."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'skills/tk-image/scripts/baoyu_cache.py'


class PackageCache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.skill = 'baoyu-example'
        self.source = self.root / 'repo/skills' / self.skill
        self.source.mkdir(parents=True)
        (self.source / 'SKILL.md').write_text('test')
        (self.source / 'refs').mkdir()
        program = self.source / 'refs/tool'
        program.write_text('never executed')
        program.chmod(0o755)
        (self.source / 'refs.md').write_text('sibling')
        self.cache = self.root / 'cache'
        self.cache.mkdir(mode=0o700)
        repo = self.root / 'repo'
        def git(*args):
            return subprocess.check_output(['git', '-C', repo, *args], text=True).strip()
        git('init', '-q')
        git('add', 'skills')
        self.tree = git('rev-parse', git('write-tree') + ':skills/' + self.skill)
        self.key = self.cache / self.skill / self.tree

    def invoke(self, source=True, ok=True, name=None):
        args = [sys.executable, TOOL, '--cache', self.cache, '--skill', name or self.skill,
                '--tree', self.tree]
        if source:
            args.extend(['--source', self.source])
        result = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        if ok:
            self.assertEqual(result.stdout.strip(), str(self.key))
        else:
            self.assertFalse(result.stdout)

    def test_reuse_and_isolation(self):
        self.invoke()
        (self.source / 'SKILL.md').write_text('changed')
        self.invoke(source=False)
        self.assertEqual((self.key / 'SKILL.md').read_text(), 'test')
        self.assertTrue(os.access(self.key / 'refs/tool', os.X_OK))
        self.invoke(source=False, name='baoyu-other', ok=False)
        (self.key / 'refs/tool').chmod(0o644)
        self.invoke(ok=False)

    def test_missing_and_modified(self):
        self.invoke(source=False, ok=False)
        (self.source / 'extra').write_text('unreviewed')
        self.invoke(ok=False)
        self.assertFalse(self.key.exists())
        (self.source / 'extra').unlink()
        self.invoke()
        (self.key / 'SKILL.md').write_text('tampered')
        self.invoke(ok=False)
        self.assertEqual((self.key / 'SKILL.md').read_text(), 'tampered')

    def test_cache_permissions_and_discovery(self):
        self.cache.chmod(0o755)
        self.invoke(ok=False)
        self.cache = self.root / '.agents/skills/hidden'
        self.cache.mkdir(mode=0o700, parents=True)
        self.invoke(ok=False)
        self.assertFalse(list(self.cache.iterdir()))

    def test_changed_private_mode(self):
        self.invoke()
        (self.key / 'SKILL.md').chmod(0o666)
        self.invoke(source=False, ok=False)

    def test_unsafe_paths(self):
        self.invoke(name='../baoyu-example', ok=False)
        (self.cache / self.skill).symlink_to(self.root)
        self.invoke(ok=False)
        (self.cache / self.skill).unlink()
        file = self.source / 'SKILL.md'
        file.rename(self.root / 'outside')
        file.symlink_to(self.root / 'outside')
        self.invoke(ok=False)
        self.assertFalse(self.key.exists())


if __name__ == '__main__':
    unittest.main()
