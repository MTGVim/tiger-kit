"""Exercise the shell updater with disposable command doubles instead of upgrading packages."""

import json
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
        for variable in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "CODEX_HOME", "CLAUDE_CONFIG_DIR", "HERMES_HOME", "HERMES_DATA_DIR_SUFFIX"):
            self.env.pop(variable, None)
        self.bash = shutil.which('bash')
        (self.bin / 'dirname').symlink_to(shutil.which('dirname'))
        # The backend update looks things up online, so only its place in the update is tested here.
        self.command('python3', 'case "$*" in *update_backends.py*) printf "%s" "$BACKENDS"; exit "${BACKENDS_EXIT:-0}";; esac\n'
                     f'exec "{sys.executable}" "$@"')
        (self.bin / 'mkdir').symlink_to(shutil.which('mkdir'))
        (self.bin / 'grep').symlink_to(shutil.which('grep'))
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
        self.assertEqual(sum('skills@latest add MTGVim/tiger-kit' in line for line in lines), 2)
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

    def test_backend_news_is_shown_and_a_failed_tool_update_is_reported(self):
        self.env.update(BACKENDS='numpy: 새 버전 9\n')
        news = self.update()
        self.assertEqual(news.returncode, 0, news.stderr)
        self.assertIn('▸ 설치된 외부 도구 검증 및 갱신  진행 중…\nnumpy: 새 버전 9\n  ✓ 완료\n', news.stdout)
        self.assertNotIn('numpy', self.update('--dry-run').stdout)
        self.env.update(BACKENDS_EXIT='1')
        failed = self.update('--full')
        self.assertEqual(failed.returncode, 1)
        self.assertIn('설치된 외부 도구 검증 및 갱신 (1)', failed.stderr)
        self.assertIn('brew update', self.events.read_text())  # the later steps still run

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_tigerkit_skill_summary_uses_install_lock_before_step_completion(self):
        (self.bin / 'node').symlink_to(shutil.which('node'))
        lock = self.home / 'state/skills/.skill-lock.json'
        lock.parent.mkdir(parents=True)
        self.env.update(XDG_STATE_HOME=str(lock.parents[1]), SKILL_LOCK=str(lock))
        tigerkit = {'source': 'MTGVim/tiger-kit', 'skillFolderHash': 'a' * 40}
        external = {'source': 'elsewhere/skills', 'skillFolderHash': 'a' * 40}
        before = {'tk-changed': {**tigerkit, 'source': 'mtgvim/tiger-kit'},
                  'tk-same': {**tigerkit, 'source': 'git@github.com:mtgvim/tiger-kit.git'},
                  'tk-same-ssh-port': {**tigerkit, 'sourceType': 'git',
                                       'source': 'ssh://git@github.com:22/mtgvim/tiger-kit.git'},
                  'tk-removed': tigerkit, 'tk-external': external}
        after = {'tk-changed': {**tigerkit, 'skillFolderHash': 'b' * 40}, 'tk-same': tigerkit,
                 'tk-same-ssh-port': tigerkit, 'tk-added': tigerkit,
                 'tk-external': {**external, 'skillFolderHash': 'b' * 40}}
        lock.write_text(json.dumps({'skills': before}))
        self.env['SKILL_LOCK_AFTER'] = json.dumps({'skills': after})
        self.command('npx', """if [[ "$2" == skills@latest ]]; then
    if [[ -n "$SKILL_LOCK_AFTER" ]]; then
        printf '%s' "$SKILL_LOCK_AFTER" > "$SKILL_LOCK"
    fi
    exit "${SKILLS_ADD_EXIT:-0}"
fi""")
        preview = self.update('--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertNotIn('tk-added', preview.stdout)
        self.assertEqual(json.loads(lock.read_text())['skills'], before)

        result = self.update()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('▸ TigerKit 스킬  진행 중…\n  추가 1개  tk-added\n'
                      '  변경 1개  tk-changed\n  ✓ 완료\n', result.stdout)
        for name in {'tk-same', 'tk-removed', 'tk-external'}:
            self.assertNotIn(name, result.stdout)
        self.assertNotIn('추가·변경된 스킬', self.update().stdout)
        self.assertIn('추가·변경된 스킬이 없습니다.', self.update('--force').stdout)

        self.env['SKILL_LOCK_AFTER'] = json.dumps({'skills': {
            **after, 'tk-changed': {**tigerkit, 'skillFolderHash': 'c' * 64},
        }})
        mixed_hashes = self.update('--force')
        self.assertEqual(mixed_hashes.returncode, 0, mixed_hashes.stderr)
        self.assertIn('비교할 수 없는 스킬은 변경 여부를 확인하지 못했습니다.', mixed_hashes.stdout)
        self.assertNotIn('변경 1개', mixed_hashes.stdout)

        self.env['SKILL_LOCK_AFTER'] = ''
        no_write = self.update('--force')
        self.assertEqual(no_write.returncode, 0, no_write.stderr)
        self.assertIn('설치 장부에서 추가·변경된 스킬을 확인하지 못했습니다.\n  ✓ 완료', no_write.stdout)

        lock.write_text('invalid')
        self.env['SKILL_LOCK_AFTER'] = json.dumps({'skills': after})
        repaired = self.update('--force')
        self.assertEqual(repaired.returncode, 0, repaired.stderr)
        self.assertIn('설치 장부에서 추가·변경된 스킬을 확인하지 못했습니다.\n  ✓ 완료', repaired.stdout)
        self.env['SKILLS_ADD_EXIT'] = '8'
        failed = self.update('--force')
        self.assertEqual(failed.returncode, 1)
        self.assertIn('TigerKit 스킬 (8)', failed.stderr)
        self.assertNotIn('추가·변경된 스킬', failed.stdout)

    def test_tiger_audio_updates_in_default_and_full_with_read_only_preview(self):
        self.command('uv', 'case "$*" in '
                     '"tool list") printf "tiger-audio v0.0.2\\n";; '
                     '"tool upgrade tiger-audio") printf "audio upgrade\\n" >> "$EVENTS";; '
                     '*) exit 8;; esac')
        preview = self.update('--dry-run')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('uv tool upgrade tiger-audio', preview.stdout)
        self.assertFalse(self.events.exists())
        self.assertEqual(self.update().returncode, 0)
        self.assertEqual(self.update('--full').returncode, 0)
        self.assertEqual(self.events.read_text().splitlines().count('audio upgrade'), 2)

    def test_tiger_audio_absence_and_update_failure_report_separately(self):
        self.command('uv', 'case "$*" in '
                     '"tool list") printf "other-tiger-audio v1\\n";; '
                     '*) exit 8;; esac')
        missing = self.update()
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertIn('tiger-audio 미설치', missing.stdout)
        self.command('uv', 'case "$*" in '
                     '"tool list") printf "tiger-audio v0.0.2\\n";; '
                     '*) exit 8;; esac')
        self.command('npx.skills', 'printf "audio-deferred %s\\n" '
                     '"$TIGERKIT_DEFER_AUDIO_RETIREMENT" >> "$EVENTS"')
        failed = self.update('--full')
        self.assertEqual(failed.returncode, 1)
        self.assertIn('tiger-audio (8)', failed.stderr)
        self.assertIn('audio-deferred true', self.events.read_text())
        self.assertIn('brew update', self.events.read_text())

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_audio_retirement_waits_for_replacement_in_each_host(self):
        source = 'MTGVim/tiger-kit'
        state = self.home / 'state'
        lock = state / 'skills/.skill-lock.json'
        lock.parent.mkdir(parents=True)
        lock.write_text(json.dumps({'skills': {
            'tk-tts': {'source': source}, 'tk-audio': {'source': source}, 'tk-pr-media': {'source': source},
        }}))
        self.env.update(XDG_STATE_HOME=str(state), SKILL_LOCK=str(lock))
        shared = self.home / '.agents/skills'
        host = self.home / '.claude/skills'
        for root in (shared, host):
            for name in ('tk-tts', 'tk-pr-media'):
                (root / name).mkdir(parents=True)
                (root / name / 'SKILL.md').write_text('previous')
        self.command('skills', """if [[ "$1" == --help ]]; then
    printf '  --source <source>\\n'
else
    printf '%s\\n' 'Warning: The following skills from MTGVim/tiger-kit appear to have been deleted upstream:' '  • tk-tts' '  • tk-pr-media' 'Skipping deletion in non-interactive mode.'
    exit ${SKILLS_UPDATE_EXIT:-0}
fi""")
        fake_package = self.bin / 'node_modules/skills'
        fake_package.mkdir(parents=True)
        (fake_package / 'index.js').write_text("""
const fs = require('node:fs');
const path = require('node:path');
const home = process.env.HOME;
exports.getSupportedAgents = () => [{ globalSkillsDir: path.join(home, '.claude/skills') }];
exports.removeSkills = async ([name]) => {
    const lock = process.env.SKILL_LOCK;
    const data = JSON.parse(fs.readFileSync(lock, 'utf8'));
    delete data.skills[name];
    fs.writeFileSync(lock, JSON.stringify(data));
    for (const root of ['.claude/skills', '.agents/skills']) {
        fs.rmSync(path.join(home, root, name), { recursive: true });
    }
    return { removed: [name] };
};
""")
        command = [shutil.which('node'), str(UPDATE.with_name('update-global-skills.mjs'))]
        link = ROOT / 'skills/tk-audio'
        self.command('tiger-audio', 'printf "tiger-audio 0.0.2\\n"')
        shutil.copytree(link, shared / 'tk-audio')
        shutil.copytree(link, host / 'tk-audio')
        for stage in ('old-cli', 'missing-host', 'incomplete-host', 'failed-update', 'deferred', 'ready'):
            if stage == 'missing-host':
                (host / 'tk-audio').rename(self.home / 'saved-replacement')
                self.command('tiger-audio', 'printf "tiger-audio 0.0.3\\n"')
            if stage == 'incomplete-host':
                (host / 'tk-audio').mkdir()
                (host / 'tk-audio/SKILL.md').write_text('---\nname: tk-audio\n---\n')
            if stage == 'failed-update':
                shutil.copytree(link, host / 'tk-audio', dirs_exist_ok=True)
            with self.subTest(stage=stage):
                env = {**self.env, 'SKILLS_UPDATE_EXIT': '8' if stage == 'failed-update' else '0',
                       'TIGERKIT_DEFER_AUDIO_RETIREMENT': 'true' if stage == 'deferred' else 'false'}
                result = subprocess.run(command, env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 1 if stage == 'failed-update' else 0,
                                 result.stderr)
                self.assertEqual('대신 tk-pr-open을 사용하세요.' in result.stdout, stage == 'old-cli')
                for root in (shared, host):
                    self.assertEqual((root / 'tk-tts').exists(), stage != 'ready', result.stdout)
                    self.assertFalse((root / 'tk-pr-media').exists(), result.stdout)
        backups = (state / 'tiger-kit/retired-skills').glob('*/restore.json')
        self.assertEqual(sorted(json.loads(path.read_text())['name'] for path in backups), ['tk-pr-media', 'tk-tts'])

    @unittest.skipUnless(shutil.which('node') and shutil.which('git'), 'Node and Git required')
    def test_installed_skills_are_compared_with_the_git_tree_in_the_install_lock(self):
        self.command('skills', '[[ "$1" != --help ]] || printf "  --source <source>\\n"')
        shared, host, hermes = (self.home / name / 'skills' for name in ('.agents', '.claude', 'hermes-dev'))
        fake_package = self.bin / 'node_modules/skills'
        fake_package.mkdir(parents=True)
        (fake_package / 'index.js').write_text('exports.getSupportedAgents = () => ' + json.dumps([
            {'id': name, 'globalSkillsDir': str(path)}
            for name, path in (('codex', shared), ('claude-code', host), ('hermes-agent', hermes), ('other', self.home))]))
        shutil.copytree(ROOT / 'skills/tk-update', shared / 'tk-update',
                        ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
        # A directory sorts after "a.txt" in a Git tree even though "a" sorts before it.
        (shared / 'tk-update/a').mkdir()
        (shared / 'tk-update/a/한글.txt').write_text('x')
        (shared / 'tk-update/a.txt').write_text('x')
        git = {**self.env, 'PATH': os.environ['PATH'], 'GIT_DIR': str(self.home / 'tree.git'),
               'GIT_WORK_TREE': str(shared / 'tk-update')}
        for command in (['init', '-q'], ['-c', 'core.autocrlf=false', 'add', '-A'], ['write-tree']):
            tree = subprocess.run(['git', *command], env=git, cwd=shared / 'tk-update',
                                  text=True, capture_output=True, check=True).stdout.strip()
        entry = {'source': 'MTGVim/tiger-kit', 'skillFolderHash': tree, 'commit': 'c' * 40}
        lock = self.home / '.agents/.skill-lock.json'
        lock.write_text(json.dumps({'skills': {'tk-update': entry}}))
        host.mkdir(parents=True)

        def report():
            result = subprocess.run([shutil.which('node'), str(UPDATE.with_name('update-global-skills.mjs'))],
                                    env=self.env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        missing = report()
        self.assertIn(f"{host / 'tk-update'} (없음)", missing)
        self.assertIn(f'{hermes} (없음)', missing)
        self.assertNotIn('원본과 같습니다', missing)
        hermes.mkdir(parents=True)
        for root in (host, hermes):
            (root / 'tk-update').symlink_to(shared / 'tk-update')
        (shared / 'tk-update/__pycache__').mkdir()
        (shared / 'tk-update/__pycache__/x.pyc').write_text('')
        (shared / 'tk-update/empty').mkdir()
        same = report()
        self.assertIn(f"호스트 3곳의 스킬 1개가 원본과 같습니다 ({'c' * 12}).", same)
        for change in (lambda path: path.write_text('y'), lambda path: path.chmod(0o755), lambda path: path.unlink()):
            path = shared / 'tk-update/a.txt'
            change(path)
            different = report()
            self.assertIn(f"원본과 다른 설치본 1개 ({'c' * 12})\n    {shared / 'tk-update'}\n", different)
            self.assertNotIn('원본과 같습니다', different)
            path.write_text('x')
            path.chmod(0o644)
        self.assertEqual(report(), same)
        lock.write_text(json.dumps({'skills': {'tk-update': {**entry, 'skillFolderHash': 'a' * 64}}}))
        self.assertIn('스킬 1개는 원본과 대조하지 못했습니다.', report())
        self.assertNotIn('원본과 같습니다', report())

        # The lock keeps the hash from before a push, so the CLI retries the update and an audit blocks it.
        lock.write_text(json.dumps({'skills': {'tk-update': {**entry, 'skillFolderHash': 'b' * 40}}}))
        blocked_error = ('Error: [SKILLS_AUDIT_BLOCKED] Blocked due to critical security audit findings '
                         'on skills.sh: tk-update')
        self.command('skills', '[[ "$1" != --help ]] || { printf "  --source <source>\\n"; exit 0; }\n'
                               f'printf "%s\\n" "{blocked_error}" >&2; exit 1')
        self.command('git', 'case "$*" in clone*) exit "${CLONE_EXIT:-0}";; '
                            f'*ls-tree*) printf "040000 tree {tree}\\ttk-update\\n";; '
                            f'*rev-parse*) echo {"d" * 40};; esac')

        def blocked(**env):
            return subprocess.run([shutil.which('node'), str(UPDATE.with_name('update-global-skills.mjs'))],
                                  env={**self.env, **env}, text=True, capture_output=True)

        current = blocked()
        self.assertEqual((current.returncode, current.stderr), (0, ''))
        self.assertIn('! 보안 검사 경고  tk-update', current.stdout)
        self.assertIn(f"호스트 3곳의 스킬 1개가 원본과 같습니다 ({'d' * 12}).", current.stdout)
        offline = blocked(CLONE_EXIT='1')
        self.assertEqual(offline.returncode, 1)
        self.assertIn(blocked_error, offline.stderr)
        (shared / 'tk-update/a.txt').write_text('y')
        outdated = blocked()
        self.assertEqual(outdated.returncode, 1)
        self.assertIn(blocked_error, outdated.stderr)
        self.assertNotIn('설치는 끝났습니다', outdated.stdout)

    @unittest.skipUnless(shutil.which('node'), 'Node required')
    def test_global_update_helper_rejects_unknown_arguments_without_updating(self):
        self.command('skills', 'printf "skills %s\\n" "$*" >> "$EVENTS"')
        command = [shutil.which('node'), str(UPDATE.with_name('update-global-skills.mjs'))]
        for args, code in ((('--help',), 0), (('-h',), 1), (('--al',), 1), (('--all', '--dry-run'), 1)):
            with self.subTest(args=args):
                result = subprocess.run([*command, *args], env=self.env, text=True, capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn('사용법:', result.stdout if code == 0 else result.stderr)
                self.assertFalse(self.events.exists())

    def test_global_update_does_not_consume_input_for_retired_packages(self):
        self.command('npx.skills', 'if read -r line; then exit 5; fi')
        result = self.update(input_text='unexpected input\n')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_full_runs_registered_user_scripts_last_and_reports_failure(self):
        extensions = self.home / '.config/tiger-kit/sync.d'
        extensions.mkdir(parents=True)
        self.command('brew', 'printf "brew %s\\n" "$*" >> "$EVENTS"\n'
                     'if [[ "$1" == outdated ]]; then printf "gh\\nwget\\n"; fi')
        self.command('20-later', 'printf "later\\n" >> "$EVENTS"', extensions)
        self.command('10-first', 'printf "first\\n" >> "$EVENTS"; exit 3', extensions)
        (extensions / '30-link').symlink_to(extensions / '20-later')
        self.assertEqual(self.update('--full', '--dry-run').returncode, 0)
        self.assertFalse(self.events.exists())
        result = self.update('--full')
        self.assertEqual(result.returncode, 1)
        self.assertIn('10-first (3)', result.stderr)
        self.assertEqual(self.events.read_text().splitlines()[-5:],
                         ['brew update', 'brew outdated --quiet', 'brew upgrade --no-ask wget', 'first', 'later'])

    def test_full_marks_user_scripts_that_repeat_a_step_it_runs(self):
        extensions = self.home / '.config/tiger-kit/sync.d'
        extensions.mkdir(parents=True)
        self.command('npm', ':')
        self.command('10-brew', '/opt/homebrew/bin/brew upgrade', extensions)
        self.command('20-npm', 'npm update -g && rm -rf "$TMPDIR/x"', extensions)
        self.command('30-codegraph', '# brew upgrade is a base step\ncodegraph upgrade', extensions)
        self.command('40-pnpm', 'pnpm update -g', extensions)
        self.command('50-rust', 'rustup update', extensions)  # rustup is not on PATH, so no base step runs
        lines = self.update('--full', '--dry-run').stdout.splitlines()
        marked = [line.split()[3] for line in lines if '사용자 갱신: ' in line and '(기본 단계와 겹침)' in line]
        self.assertEqual(marked, ['10-brew', '20-npm'])
        self.assertEqual(sum('사용자 갱신: ' in line for line in lines), 5)

    def test_leftovers_are_listed_without_changes_and_only_named_settings_are_removed(self):
        self.assertNotIn('정리 후보', self.update('--dry-run').stdout)
        old = self.home / '.config/tiger-kit'
        (old / 'backends.d').mkdir(parents=True)
        (old / 'backend-approvals.json').write_text('{}')
        (self.home / '.local/share/gh/extensions/gh-attach').mkdir(parents=True)
        settings = self.home / '.config/tigerkit/settings.json'
        settings.parent.mkdir()
        media = {'explainerRenderer': 'manim', 'captions': 'band', 'voice': 'F2', 'enabled': False}
        original = json.dumps({'evidenceMedia': media, 'html': {'theme': 'dark'}})
        settings.write_text(original)
        settings.chmod(0o600)
        for args in (('--dry-run',), ()):
            result = self.update(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.count('정리 후보'), 1)
            self.assertIn('설정 evidenceMedia.captions, evidenceMedia.explainerRenderer\n', result.stdout)
            self.assertIn('gh extension remove attach', result.stdout)
            self.assertIn(f'rm -r {old / "backends.d"}\n', result.stdout)
            self.assertIn(f'rm {old / "backend-approvals.json"}\n', result.stdout)
            self.assertEqual(settings.read_text(), original)
            self.assertTrue((old / 'backends.d').is_dir())

        def remove(*keys):
            return subprocess.run([sys.executable, '-B', str(UPDATE.with_name('retired_items.py')),
                                   '--remove-settings', *keys], env=self.env, text=True, capture_output=True)
        self.assertEqual(remove('evidenceMedia.captions', 'evidenceMedia.voice').returncode, 1)
        self.assertEqual(settings.read_text(), original)
        self.assertEqual(remove('evidenceMedia.explainerRenderer').returncode, 0)
        del media['explainerRenderer']
        self.assertEqual(json.loads(settings.read_text()), {'evidenceMedia': media, 'html': {'theme': 'dark'}})
        self.assertEqual(settings.stat().st_mode & 0o777, 0o600)
        settings.write_text('{broken')
        broken = self.update('--dry-run')
        self.assertEqual(broken.returncode, 0, broken.stderr)
        self.assertIn('읽지 못해 확인하지 않았습니다', broken.stdout)
        self.assertEqual(remove('evidenceMedia.captions').returncode, 1)
        self.assertEqual(settings.read_text(), '{broken')

    @unittest.skipUnless(shutil.which('zsh'), 'zsh required')
    def test_missing_claude_shell_setting_is_suggested_only_for_zsh_logins(self):
        settings = self.home / '.claude/settings.json'
        self.env['SHELL'] = shutil.which('zsh')
        self.env['LANG'] = 'C'
        (settings.parent / 'skills').mkdir(parents=True)  # The installer makes this without Claude Code.
        self.assertNotIn('셸 설정', self.update().stdout)
        (settings.parent / 'projects').mkdir()
        self.command('bash', 'printf 3')
        self.assertNotIn('셸 설정', self.update().stdout)
        self.command('bash', f'if [[ "$1" == --noprofile ]]; then printf 5; else exec "{self.bash}" "$@"; fi')
        (self.home / '.zshenv').write_text('export TIGERKIT_TEST_AUTH=secret-fixture\n: > "$HOME/startup-probe"\n')
        self.env['TIGERKIT_TEST_AUTH'] = 'inherited-fixture'
        self.assertNotIn('셸 설정', self.update('--dry-run').stdout)
        self.assertFalse((self.home / 'startup-probe').exists())
        result = self.update()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('TIGERKIT_TEST_AUTH', result.stdout)
        self.assertNotIn('secret-fixture', result.stdout + result.stderr)
        self.assertNotIn('inherited-fixture', result.stdout + result.stderr)
        self.assertNotIn('CLAUDE_CODE_SHELL', result.stdout)
        (self.home / '.zshenv').write_text('')
        for text, expected in (('{"env": {"A": "1"}}', f'"CLAUDE_CODE_SHELL": "{self.bin}/bash"'), ('{"env": null}', '추가'),
                               ('{', '확인하지 않았습니다'), ('{"env": {"CLAUDE_CODE_SHELL": "/bin/zsh"}}', '')):
            settings.write_text(text)
            result = self.update()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual('Claude Code 셸 설정' in result.stdout, bool(expected), text)
            self.assertIn(expected, result.stdout)
            self.assertEqual(settings.read_text(), text)
        settings.write_text('{}')
        self.env['SHELL'] = '/bin/bash'
        self.assertNotIn('셸 설정', self.update().stdout)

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

    def test_borderless_audit_table_is_compact_and_unknown_table_stays(self):
        table = """'│' '◇  Security Risk Assessments' '│                 Gen   Socket    Snyk' \\
    '│    tk-update  Safe  0 alerts  High' '│' '│    Review before installing:' '│' \\
    '│    tk-update' '│      Snyk · High' '│      https://skills.sh/MTGVim/tiger-kit/tk-update' """
        self.command('npx', f"""
if [[ "$2" == --package=skills ]]; then exit 0; fi
printf '%s\\n' {table} '│' '■  clone failed' '│  try again' >&2
exit 7
""")
        result = self.update()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('Security Risk Assessments', result.stderr)
        self.assertNotIn('Snyk', result.stderr)
        self.assertIn('  ! 스킬 보안 경고  https://skills.sh/MTGVim/tiger-kit\n│\n■  clone failed\n│  try again\n',
                      result.stderr)
        self.command('npx', f"""
if [[ "$2" == --package=skills ]]; then exit 0; fi
printf '%s\\n' {table} '│    new trailing advice' >&2
""")
        self.assertIn('new trailing advice', self.update().stderr)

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


if __name__ == "__main__":
    unittest.main()
