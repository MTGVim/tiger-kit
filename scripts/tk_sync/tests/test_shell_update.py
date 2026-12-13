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
        for variable in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "HERMES_HOME", "HERMES_DATA_DIR_SUFFIX"):
            self.env.pop(variable, None)
        self.bash = shutil.which('bash')
        (self.bin / 'dirname').symlink_to(shutil.which('dirname'))
        (self.bin / 'python3').symlink_to(sys.executable)
        (self.bin / 'mkdir').symlink_to(shutil.which('mkdir'))
        if locale := shutil.which('locale'):
            (self.bin / 'locale').symlink_to(locale)
        self.command('git', "printf 'revision\\trefs/heads/main\\n'")
        self.command('npx', 'if [[ "$2" == --package=skills ]]; then '
                     'exec "$0.skills" "$4" </dev/null; fi; '
                     'printf "npx %s\\n" "$*" >> "$EVENTS"')
        self.command('npx.skills', 'printf "npx skills %s\\n" "$*" >> "$EVENTS"')
        self.command('brew', 'printf "brew %s\\n" "$*" >> "$EVENTS"')

    def command(self, name, body, directory=None):
        path = (directory or self.bin) / name
        path.write_text(f'#!{self.bash}\n{body}\n')
        path.chmod(0o700)

    def update(self, *args, input_text=None):
        return subprocess.run([self.bash, str(UPDATE), *args], env=self.env,
                              input=input_text, text=True, capture_output=True)

    def test_only_full_requests_all_global_updates_and_tigerkit_refreshes_when_needed(self):
        for args in ((), (), ('-f',)):
            result = self.update(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.events.read_text().splitlines()
        self.assertEqual(sum('skills add MTGVim/tiger-kit' in line for line in lines), 2)
        checks = [line for line in lines if 'node "$TIGERKIT_UPDATE_SKILLS_SCRIPT"' in line]
        self.assertEqual(len(checks), 3)
        self.assertTrue(all('--all' not in line for line in checks))
        self.assertFalse(any(line.startswith('brew') for line in lines))
        preview = self.update('--full', '--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('--all', preview.stdout)
        self.assertEqual(self.events.read_text().splitlines(), lines)
        self.assertEqual(self.update('--full').returncode, 0)
        self.assertIn('node "$TIGERKIT_UPDATE_SKILLS_SCRIPT" --all', self.events.read_text())

    def test_global_update_does_not_consume_input_for_retired_packages(self):
        self.command('npx.skills', 'if read -r line; then exit 5; fi')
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

    def test_update_previews_then_registers_and_refreshes_guidance(self):
        profile = self.home / '.codex'
        profile.mkdir()
        target = profile / 'AGENTS.md'
        original = b'Personal instruction\n'
        target.write_bytes(original)
        claude = self.home / '.claude'
        claude.mkdir()
        hermes = self.home / '.hermes'
        hermes.mkdir()
        soul = hermes / 'SOUL.md'
        soul.write_bytes(b'Personal identity\n')
        preview = self.update('--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn(f'· Codex  갱신 예정  {target}', preview.stdout)
        self.assertIn(f'· Claude Code  등록 예정  {claude / "CLAUDE.md"}', preview.stdout)
        self.assertIn(f'· Hermes  갱신 예정  {soul}', preview.stdout)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(soul.read_bytes(), b'Personal identity\n')
        self.assertFalse((claude / 'CLAUDE.md').exists())
        self.assertFalse(self.events.exists())
        self.assertEqual(self.update('--setup-guidance').returncode, 2)
        result = self.update()
        self.assertEqual(result.returncode, 0, result.stderr)
        registered = target.read_text()
        self.assertTrue(registered.startswith(original.decode()))
        self.assertIn('TIGERKIT_USER_GUIDANCE_BEGIN', registered)
        self.assertIn('@TK.md', (claude / 'CLAUDE.md').read_text())
        self.assertIn('TIGERKIT_USER_GUIDANCE_BEGIN', (claude / 'TK.md').read_text())
        self.assertTrue(soul.read_bytes().startswith(b'Personal identity\n'))
        self.assertIn('TIGERKIT_USER_GUIDANCE_BEGIN', soul.read_text())
        backup, = profile.glob('AGENTS.md.bak-*')
        self.assertEqual(backup.read_bytes(), original)
        backup, = hermes.glob('SOUL.md.bak-*')
        self.assertEqual(backup.read_bytes(), b'Personal identity\n')
        route = ("\n<!-- TIGERKIT_ROUTE_MODE_BEGIN -->\nCustom rule\n"
                 "<!-- TIGERKIT_ROUTE_MODE_END -->\n")
        agents = profile / 'agents'
        agents.mkdir()
        tier = agents / 'tier-standard.toml'
        tier.write_bytes(b'model = "custom"\n')
        target.write_text(registered.replace('사용자 공통 지침', 'stale guide') + route)
        refresh = self.update('--full')
        self.assertEqual(refresh.returncode, 0, refresh.stderr)
        self.assertEqual(target.read_text(), registered + route)
        self.assertEqual(tier.read_bytes(), b'model = "custom"\n')

    def test_full_registers_guidance_on_the_first_run(self):
        (self.home / '.codex').mkdir()
        result = self.update('--full')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('TIGERKIT_USER_GUIDANCE_BEGIN', (self.home / '.codex/AGENTS.md').read_text())
        self.assertIn('brew update', self.events.read_text())

    def test_guidance_summarizes_unchanged_hosts_and_uninitialized_hermes(self):
        for host in ('.codex', '.claude', '.hermes'):
            (self.home / host).mkdir()
        self.assertEqual(self.update().returncode, 0)
        preview = self.update('--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(preview.stdout.count('· Claude Code  변경 없음'), 1)
        self.assertIn('· Codex  변경 없음', preview.stdout)
        self.assertIn('↷ Hermes  SOUL.md 초기화 필요', preview.stdout)
        self.assertNotIn('unchanged:', preview.stdout)
        self.assertFalse((self.home / '.hermes/SOUL.md').exists())

    def test_audit_table_is_compact_and_install_failure_remains_visible(self):
        self.command('npx', """
if [[ "$2" == --package=skills ]]; then exit 0; fi
printf '%s\\n' '│' '◇  Security Risk Assessments ───╮' \\
    '│  Gen  Socket  Snyk  │' '│  tk-update  Safe  0 alerts  Med Risk  │' \\
    '│  Review before installing:  │' '│  Details: https://skills.sh/MTGVim/tiger-kit  │' \\
    '├──────────────────────────────╯' 'clone failed' >&2
exit 7
""")
        result = self.update()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Security Risk Assessments', result.stderr)
        self.assertIn('! 스킬 보안 경고  https://skills.sh/MTGVim/tiger-kit', result.stderr)
        self.assertIn('clone failed', result.stderr)
        self.assertIn('TigerKit 스킬 (7)', result.stderr)
        self.assertFalse((self.home / 'cache/tk-sync-sha-hermes-agent').exists())

    def test_failed_skill_add_leaves_managed_guidance_untouched(self):
        (self.home / '.codex').mkdir()
        self.assertEqual(self.update().returncode, 0)
        target = self.home / '.codex/AGENTS.md'
        stale = target.read_text().replace('사용자 공통 지침', 'stale guide')
        target.write_text(stale)
        self.command('npx', 'exit 3')
        self.command('git', 'printf "changed\\trefs/heads/main\\n"')
        self.assertEqual(self.update().returncode, 1)
        self.assertEqual(target.read_text(), stale)
