#!/usr/bin/env python3
"""List leftovers this TigerKit no longer uses and a missing Claude Code shell setting.

Only --remove-settings changes a file.

Add a row to the tables below in the same commit that retires a setting, file or extension.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

# None retires the field; a tuple retires only those values.
SETTINGS = {
    'evidenceMedia.format': None,
    'evidenceMedia.narration': None,
    'evidenceMedia.captions': None,
    'evidenceMedia.emphasis': None,
    'evidenceMedia.callouts': None,
    'evidenceMedia.slideTheme': None,
    'evidenceMedia.manimTheme': None,
    'evidenceMedia.explainerRenderer': ('motionmaxxing', 'manim', 'explainroo'),
    'evidenceMedia.ttsEngine': ('qwen3-mlx-5bit', 'qwen3-mlx-8bit', 'qwen3-pytorch', 'ppaso-onnx', 'pulip', 'voxcpm2'),
    'evidenceMedia.voice': ('serena', 'sohee', 'baram', 'seori', 'pulip'),
    'html.explain': None,
}
HOME = Path.home()
OLD_STATE = HOME / '.config/tiger-kit'
GH_DATA = Path(os.environ.get('XDG_DATA_HOME') or HOME / '.local/share') / 'gh/extensions'
# (location, removal command or None for rm, note)
PATHS = (
    *((HOME / '.tigeraudio' / part, None, 'tiger-audio에서 뺀 음성 엔진의 파일입니다. 이전 버전을 쓰지 않으면 지워도 됩니다.')
      for part in ('models/voxcpm2', 'runtimes/voxcpm2', 'cache/wheels/voxcpm2',
                   'models/pulip', 'runtimes/pulip', 'cache/wheels/pulip')),
    (HOME / '.local/share/tigerkit/tk-pixel', None, '폐기된 도트 도구의 설치본입니다. 다른 곳에서 쓰면 남겨 두세요.'),
    (HOME / '.local/share/tigerkit/stable-diffusion.cpp', None, 'tk-image는 ComfyUI를 씁니다. 다른 곳에서 쓰면 남겨 두세요.'),
    (GH_DATA / 'gh-attach', 'gh extension remove attach', 'PR 첨부는 gh의 --attach를 씁니다. 다른 곳에서 쓰면 남겨 두세요.'),
    (OLD_STATE / 'backends.d', None, '안의 스크립트는 실행되지 않습니다. 계속 쓸 것은 sync.d로 먼저 옮기세요.'),
    (OLD_STATE / 'backend-approvals.json', None, 'backends.d의 승인 기록입니다.'),
    (OLD_STATE / 'sync-history.jsonl', None, '예전 tk-sync의 실행 기록입니다.'),
    (OLD_STATE / 'last-success.json', None, '예전 tk-sync의 실행 기록입니다.'),
)


def settings_path():
    return Path(os.environ.get('XDG_CONFIG_HOME') or HOME / '.config') / 'tigerkit/settings.json'


def load(path):
    """Return (bytes, object); a missing file is an empty object."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return b'', {}
    data = json.loads(raw.decode('utf-8'))
    if not isinstance(data, dict):
        raise ValueError('JSON 객체가 아닙니다')
    return raw, data


def retired_settings(data):
    found = []
    for key, values in SETTINGS.items():
        group, field = key.split('.')
        section = data.get(group)
        if isinstance(section, dict) and field in section and (values is None or section[field] in values):
            found.append(key)
    # A voice saved with a retired engine is skipped too, so it must not outlive that engine.
    engine, voice = 'evidenceMedia.ttsEngine', 'evidenceMedia.voice'
    if engine in found and voice not in found and 'voice' in data['evidenceMedia']:
        found.append(voice)
    return found


def remove_settings(keys):
    path = settings_path().resolve()  # Write through a dotfiles symlink instead of replacing it.
    raw, data = load(path)
    unknown = sorted(set(keys) - set(retired_settings(data)))
    if unknown:
        raise ValueError('정리 후보가 아닌 키입니다: ' + ', '.join(unknown))
    for key in set(keys):
        group, field = key.split('.')
        del data[group][field]
    fd, temporary = tempfile.mkstemp(prefix='.settings-', dir=path.parent)
    try:
        os.fchmod(fd, path.stat().st_mode & 0o777)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        if path.read_bytes() != raw:
            raise ValueError('그사이 설정 파일이 바뀌었습니다. 다시 실행하세요')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f'제거했습니다: {", ".join(sorted(set(keys)))}  {path}')


def report():
    rows = []
    path = settings_path()
    try:
        data = load(path)[1]
        keys = retired_settings(data)
    except (OSError, ValueError) as error:
        rows.append(('사용자 설정', path, None, f'읽지 못해 확인하지 않았습니다: {error}'))
    else:
        if keys:
            command = shlex.join(['python3', '-B', os.path.abspath(__file__), '--remove-settings', *keys])
            rows.append(('설정 ' + ', '.join(keys), path, command, '저장된 값은 무시하고 기본값을 적용합니다.'))
    for location, command, note in PATHS:
        if os.path.lexists(location):
            remove = 'rm -r' if location.is_dir() and not location.is_symlink() else 'rm'
            rows.append((location.name, location, command or f'{remove} {shlex.quote(str(location))}', note))
    if not rows:
        return
    print('\n▸ 정리 후보  자동으로 지우지 않습니다.')
    for name, location, command, note in rows:
        print(f'  · {name}\n    {note}\n    위치  {location}')
        if command:
            print(f'    제거  {command}')


def shell_output(shell, args, env):
    return subprocess.run([shell, *args], env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=5, check=True).stdout


def exported_names(shell, env):
    marker = b'TIGERKIT_EXPORT_NAMES='
    code = 'import json, os; print("TIGERKIT_EXPORT_NAMES=" + json.dumps(list(os.environ)))'
    command = 'exec ' + shlex.join([sys.executable, '-I', '-c', code])
    lines = shell_output(shell, ['-lc', command], env).splitlines()
    for line in reversed(lines):
        if line.startswith(marker):
            return {name for name in json.loads(line[len(marker):]) if name.isascii() and name.isidentifier()}
    raise ValueError('export probe produced no result')


def suggest_bash():
    """Claude Code runs its Bash tool in the login shell unless the user settings name another one."""
    config = Path(os.environ.get('CLAUDE_CONFIG_DIR') or HOME / '.claude')
    path = config / 'settings.json'
    # The skills installer creates ~/.claude/skills even without Claude Code, so look for its own files.
    used = path.exists() or (config / 'projects').is_dir()
    zsh = os.environ.get('SHELL', '')
    if os.path.basename(zsh) != 'zsh' or not used:
        return
    title = '\n▸ Claude Code 셸 설정  자동으로 바꾸지 않습니다.'
    try:
        env = load(path)[1].get('env')
    except (OSError, ValueError) as error:
        print(f'{title}\n  읽지 못해 확인하지 않았습니다: {error}\n    위치  {path}')
        return
    if isinstance(env, dict) and env.get('CLAUDE_CODE_SHELL'):
        return
    brew = shutil.which('brew')
    # An inherited export could hide a variable that only zsh startup restores.
    baseline = {key: os.environ[key] for key in ('HOME', 'PATH', 'USER', 'LOGNAME', 'TERM', 'TMPDIR', 'ZDOTDIR', 'LANG')
                if key in os.environ}
    brew_bash = Path(brew).with_name('bash') if brew else None
    candidates = dict.fromkeys([str(brew_bash) if brew_bash else None, shutil.which('bash')])
    for bash in candidates:
        if not bash:
            continue
        try:
            major = shell_output(bash, ['--noprofile', '--norc', '-c', 'printf "%s" "${BASH_VERSINFO[0]}"'], baseline)
            if int(major) >= 4:
                break
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    else:
        return
    try:
        shell_state = {'_', 'SHLVL', 'PWD', 'OLDPWD'}
        missing = sorted(exported_names(zsh, baseline) - exported_names(bash, baseline) - shell_state)
    except (OSError, ValueError, subprocess.SubprocessError):
        print(f'{title}\n  셸 시작 파일에서 내보내는 변수 이름을 비교하지 못했습니다. 현재 셸 설정을 유지하세요.')
        return
    if missing:
        print(f'{title}\n  bash에서 사라지는 환경 변수 이름  {", ".join(missing)}'
              '\n  사용하는 변수는 bash 시작 파일에도 먼저 설정한 뒤 다시 확인하세요.')
        return
    value = json.dumps({'CLAUDE_CODE_SHELL': bash})
    print(f'{title}\n  로그인 셸이 zsh라 Bash 도구도 zsh로 실행됩니다. bash로 바꾸면 bash 문법 명령이 zsh에서 실패하는 일을'
          f' 막습니다. bash는 ~/.zshenv와 ~/.zshrc의 환경 변수, 별칭, 함수를 읽지 않습니다.\n    위치  {path}\n    추가  "env": {value}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remove-settings', nargs='+', metavar='KEY', help='delete only these listed setting keys')
    parser.add_argument('--skip-shell-probe', action='store_true', help='list leftovers without starting user shells')
    args = parser.parse_args()
    if not args.remove_settings:
        report()
        if not args.skip_shell_probe:
            suggest_bash()
        return 0
    try:
        remove_settings(args.remove_settings)
    except (OSError, ValueError) as error:
        print(f'설정을 바꾸지 않았습니다. {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
