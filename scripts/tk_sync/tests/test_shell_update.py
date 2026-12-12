"""Exercise the shell updater with disposable command doubles instead of upgrading packages."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
UPDATE = ROOT / 'skills/tk-update/scripts/tk-update.sh'
ALIAS = ROOT / 'skills/tk-sync/scripts/shell_alias.py'


@unittest.skipUnless(shutil.which('bash'), 'Bash required')
class ShellUpdate(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.bin = self.home / 'bin'
        self.bin.mkdir()
        self.events = self.home / 'events'
        self.env = {**os.environ, 'HOME': str(self.home), 'ZDOTDIR': str(self.home),
                    'PATH': str(self.bin), 'XDG_CACHE_HOME': str(self.home / 'cache'),
                    'EVENTS': str(self.events)}
        self.bash = shutil.which('bash')
        (self.bin / 'mkdir').symlink_to(shutil.which('mkdir'))
        if locale := shutil.which('locale'):
            (self.bin / 'locale').symlink_to(locale)
        self.command('git', "printf 'revision\\trefs/heads/main\\n'")
        self.command('npx', 'printf "npx %s\\n" "$*" >> "$EVENTS"')
        self.command('brew', 'printf "brew %s\\n" "$*" >> "$EVENTS"')

    def command(self, name, body, directory=None):
        path = (directory or self.bin) / name
        path.write_text(f'#!{self.bash}\n{body}\n')
        path.chmod(0o700)

    def update(self, *args):
        return subprocess.run([self.bash, str(UPDATE), *args], env=self.env, text=True, capture_output=True)

    def test_updates_global_skills_and_only_refreshes_tigerkit_when_needed(self):
        for args in ((), (), ('-f',)):
            result = self.update(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.events.read_text().splitlines()
        self.assertEqual(sum('skills add MTGVim/tiger-kit' in line for line in lines), 2)
        self.assertEqual(sum('skills update -g' in line for line in lines), 3)
        self.assertFalse(any(line.startswith('brew') for line in lines))

    def test_full_runs_registered_user_scripts_last_and_reports_failure(self):
        extensions = self.home / '.config/tiger-kit/sync.d'
        extensions.mkdir(parents=True)
        self.command('20-later', 'printf "later\\n" >> "$EVENTS"', extensions)
        self.command('10-first', 'printf "first\\n" >> "$EVENTS"; exit 3', extensions)
        (extensions / '30-link').symlink_to(extensions / '20-later')
        self.assertEqual(self.update('--full', '--dry-run').returncode, 0)
        self.assertFalse(self.events.exists())
        result = self.update('--full')
        self.assertEqual(result.returncode, 1)
        self.assertIn('10-first (3)', result.stderr)
        self.assertEqual(self.events.read_text().splitlines()[-4:],
                         ['brew update', 'brew upgrade --no-ask', 'first', 'later'])

    @unittest.skipUnless(shutil.which('zsh'), 'zsh required')
    def test_aliases_invoke_the_same_shell_updater(self):
        rc = self.home / '.zshrc'
        rc.write_text('alias tk-update=tk-sync\n')
        launcher = self.home / 'tk-update.sh'
        shutil.copyfile(UPDATE, launcher)
        (self.bin / 'bash').symlink_to(self.bash)
        import sys
        installer = [sys.executable, '-B', str(ALIAS), '--shell', 'zsh', '--rc', str(rc),
                     '--command', 'tk-update', '--launcher', str(launcher)]
        (self.bin / 'zsh').symlink_to(shutil.which('zsh'))
        approval = subprocess.check_output(installer, env=self.env, text=True).splitlines()[-1].split()[-1]
        subprocess.run([*installer, '--apply', approval], env=self.env, check=True, capture_output=True)
        for name in ('tk-update', 'tk-sync'):
            output = subprocess.check_output([shutil.which('zsh'), '-ic', f'{name} --help'],
                                             env=self.env, text=True)
            self.assertIn('사용법: tk-update', output)
