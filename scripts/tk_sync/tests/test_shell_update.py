"""Exercise the shell updater with disposable command doubles instead of upgrading packages."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[3]
UPDATE = ROOT / 'skills/tk-update/scripts/tk-update.sh'
ALIAS = ROOT / 'skills/tk-update/scripts/shell_alias.py'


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
        for variable in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "HERMES_HOME"):
            self.env.pop(variable, None)
        self.bash = shutil.which('bash')
        (self.bin / 'dirname').symlink_to(shutil.which('dirname'))
        (self.bin / 'python3').symlink_to(sys.executable)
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

    def update(self, *args, input_text=None):
        return subprocess.run([self.bash, str(UPDATE), *args], env=self.env,
                              input=input_text, text=True, capture_output=True)

    def test_updates_global_skills_and_only_refreshes_tigerkit_when_needed(self):
        for args in ((), (), ('-f',)):
            result = self.update(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.events.read_text().splitlines()
        self.assertEqual(sum('skills add MTGVim/tiger-kit' in line for line in lines), 2)
        self.assertEqual(sum('skills update -g' in line for line in lines), 3)
        self.assertFalse(any(line.startswith('brew') for line in lines))

    def test_global_update_does_not_consume_input_for_retired_packages(self):
        self.command('npx', 'if [[ "$2 $3" == "skills update" ]] && read -r line; then exit 5; fi')
        result = self.update(input_text='unexpected input\n')
        self.assertEqual(result.returncode, 0, result.stderr)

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
    def test_managed_legacy_alias_is_replaced_by_tk_update(self):
        rc = self.home / '.zshrc'
        rc.write_text('# BEGIN TigerKit tk-sync alias\nalias tk-sync=old\n# END TigerKit tk-sync alias\n')
        launcher = self.home / 'tk-update.sh'
        shutil.copyfile(UPDATE, launcher)
        (self.bin / 'bash').symlink_to(self.bash)
        installer = [sys.executable, '-B', str(ALIAS), '--shell', 'zsh', '--rc', str(rc),
                     '--command', 'tk-update', '--launcher', str(launcher)]
        (self.bin / 'zsh').symlink_to(shutil.which('zsh'))
        approval = subprocess.check_output(installer, env=self.env, text=True).splitlines()[-1].split()[-1]
        subprocess.run([*installer, '--apply', approval], env=self.env, check=True, capture_output=True)
        output = subprocess.check_output([shutil.which('zsh'), '-ic', 'tk-update --help'],
                                         env=self.env, text=True)
        self.assertIn('사용법: tk-update', output)
        self.assertNotIn('alias tk-sync=', rc.read_text())

    def test_guidance_setup_preview_and_cached_updates(self):
        profile = self.home / '.codex'
        profile.mkdir()
        target = profile / 'AGENTS.md'
        target.write_text('Personal instruction\n')
        self.assertEqual(self.update().returncode, 0)
        self.assertEqual(target.read_text(), 'Personal instruction\n')
        self.assertEqual(self.update('--setup-guidance=').returncode, 2)
        preview = self.update('--setup-guidance', '--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        approval = next(line.split()[-1] for line in preview.stdout.splitlines() if line.startswith('승인 지문:'))
        self.assertEqual(target.read_text(), 'Personal instruction\n')
        before = self.events.read_bytes()
        target.write_text('Personal edit after preview\n')
        rejected = self.update(f'--setup-guidance={approval}')
        self.assertEqual(rejected.returncode, 1)
        self.assertEqual(target.read_text(), 'Personal edit after preview\n')
        target.write_text('Personal instruction\n')
        self.assertEqual(self.update(f'--setup-guidance={approval}').returncode, 0)
        self.assertEqual(self.events.read_bytes(), before)
        original = target.read_text()
        self.assertIn('TIGERKIT_USER_GUIDANCE_BEGIN', original)
        route = ("\n<!-- TIGERKIT_ROUTE_MODE_BEGIN -->\nCustom rule\n"
                 "<!-- TIGERKIT_ROUTE_MODE_END -->\n")
        agents = profile / 'agents'
        agents.mkdir()
        tier = agents / 'tier-standard.toml'
        tier.write_bytes(b'model = "custom"\n')
        target.write_text(original.replace('사용자 공통 지침', 'stale guide') + route)
        self.assertEqual(self.update('--dry-run').returncode, 0)
        self.assertIn('stale guide', target.read_text())
        self.assertEqual(self.update().returncode, 0)
        self.assertEqual(target.read_text(), original + route)
        self.assertEqual(tier.read_bytes(), b'model = "custom"\n')

    def test_failed_skill_add_leaves_managed_guidance_untouched(self):
        (self.home / '.codex').mkdir()
        self.assertEqual(self.update('--setup-guidance').returncode, 0)
        target = self.home / '.codex/AGENTS.md'
        stale = target.read_text().replace('사용자 공통 지침', 'stale guide')
        target.write_text(stale)
        self.command('npx', 'exit 3')
        self.assertEqual(self.update().returncode, 1)
        self.assertEqual(target.read_text(), stale)
