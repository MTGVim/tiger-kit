"""Run the RELEASE_CHECKLIST.md basic commands; exit 1 if any check fails."""
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*command, env=None):
    try:
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
    except FileNotFoundError:
        return False, f'{command[0]}을 찾을 수 없습니다.'
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def dependencies():
    return run(sys.executable, 'scripts/skill_dependencies.py', 'validate',
               '--root', '.', '--catalog', 'scripts/tk_sync/install-catalog.json')


def display_names():
    try:
        import yaml
    except ImportError:
        return False, 'PyYAML이 없습니다. 승인된 Python 환경에서 실행하세요.'
    bad = []
    for path in sorted(ROOT.glob('skills/tk-*/agents/openai.yaml')):
        metadata = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
        if 'display_name' in (metadata.get('interface') or {}):
            bad.append(f'{path.relative_to(ROOT)}에서 interface.display_name을 제거하세요.')
    return not bad, '\n'.join(bad)


def compile_python():
    with tempfile.TemporaryDirectory() as pycache:
        env = {**os.environ, 'PYTHONPYCACHEPREFIX': pycache}
        return run(sys.executable, '-m', 'compileall', '-q', 'skills', 'scripts', env=env)


def node_syntax():
    if not shutil.which('node'):
        return False, 'node를 찾을 수 없습니다.'
    failures = []
    for directory, _, names in sorted(os.walk(ROOT / 'skills')):
        for name in sorted(names):
            path = Path(directory) / name
            if name.endswith(('.js', '.mjs')) and path.is_file() and not path.is_symlink():
                ok, output = run('node', '--check', str(path))
                if not ok:
                    failures.append(output)
    return not failures, '\n'.join(failures)


def diff_whitespace():
    return run('git', 'diff', '--check')


def filenames():
    # ADR 0008: .py는 snake_case, 나머지는 kebab-case.
    ok, listed = run('git', 'ls-files', '-z')
    if not ok:
        return False, listed
    patterns = {
        '.py': re.compile(r'[a-z0-9]+(?:_[a-z0-9]+)*\.py'),
        **{ext: re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*' + re.escape(ext))
           for ext in ('.js', '.mjs', '.css', '.html', '.json')},
    }
    bad = [path for path in listed.split('\0') if path
           and (pattern := patterns.get(PurePosixPath(path).suffix))
           and not pattern.fullmatch(PurePosixPath(path).name)]
    return not bad, '\n'.join(bad)


CHECKS = [
    ('의존성 메타데이터', dependencies),
    ('Codex 표시명', display_names),
    ('Python 구문', compile_python),
    ('JS 구문', node_syntax),
    ('git diff --check', diff_whitespace),
    ('파일명 규칙', filenames),
]


def main():
    failed = 0
    for label, check in CHECKS:
        ok, detail = check()
        print(f'{"PASS" if ok else "FAIL"} {label}')
        if not ok:
            failed += 1
            if detail:
                print('  ' + detail.replace('\n', '\n  '))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
