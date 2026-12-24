"""Rerun a repository script under uv's offline cache when this Python lacks PyYAML."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UV = ('uv', 'run', '--offline', '--no-project', '--with', 'PyYAML', 'python', '-B', '-c')
GUARD = 'TIGERKIT_YAML_RERUN'
# uv picks up .venv and uv.toml from its cwd, so it starts in ROOT and only then returns to the caller's cwd.
START = 'import os, sys; os.chdir(sys.argv[1]); os.execv(sys.executable, [sys.executable, "-B", *sys.argv[2:]])'


def rerun(script, args=(), *, log=sys.stderr):
    """Return the rerun's exit code, or None to continue here. Never downloads or installs."""
    try:
        import yaml  # noqa: F401
        return None
    except ImportError:
        pass
    if os.environ.get(GUARD) or not shutil.which('uv'):
        return None
    if subprocess.run([*UV, 'import yaml'], cwd=ROOT, capture_output=True).returncode:
        return None
    print('INFO PyYAML이 없어 로컬 uv 캐시(--offline)의 PyYAML로 다시 실행합니다.', file=log, flush=True)
    # Keep a symlinked entry path as given: trusted_source rejects it.
    return subprocess.run([*UV, START, os.getcwd(), os.fspath(script), *args], cwd=ROOT,
                          env={**os.environ, GUARD: '1'}).returncode
