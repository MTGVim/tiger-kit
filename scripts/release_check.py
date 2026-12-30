"""RELEASE_CHECKLIST.md의 기본 명령을 모두 실행합니다. 하나라도 FAIL이면 종료 코드 1입니다.

사용: python3 scripts/release_check.py

검사와 판정 규칙(모두 네트워크를 쓰지 않음):
- 의존성 메타데이터, Codex 표시명(interface.display_name 재정의), Python 구문(skills·scripts),
  JS 구문(skills의 .js·.mjs), git diff --check, 파일명 규칙(ADR 0008), 종결 카드 연결
- Markdown 링크: 무시되지 않은 새 문서까지 상대 링크 대상과 #anchor를 봅니다. 코드 블록과 인라인 코드 안은 건너뜁니다.
  앵커는 제목의 코드 표기와 링크 글자를 살린 GitHub 제목 slug(중복 제목의 -1 접미사 포함), 밑줄로 쓴 제목,
  제목 끝의 {#id}, HTML 태그의 id·name으로 판정합니다. 참조형 링크, 4칸 들여쓴 코드, 밑줄 강조가 든 제목은
  판정하지 않거나 다르게 볼 수 있습니다. 외부 URL, HTML 속성(href·src), 경로가 다음 줄에 있는 링크는 확인하지 않습니다.
- 이전 경로 참조(WARN): origin/main과의 merge-base 대비 이름을 바꾼 파일(커밋했거나 index에 올린 변경)마다,
  지금은 없는 이전 전체 경로를 추적 파일 전체에서, skills/<스킬>/ 뒤의 상대 경로를 같은 스킬 안에서 찾습니다.
  같은 이름의 파일이 더 없으면 파일 이름도 저장소 전체에서 찾되 더 긴 이름의 일부(clear-writing.md의 writing.md),
  URL 안의 일치와 다른 스킬 이름 바로 뒤의 일치(tk-ask-repo/scripts/…)는 건너뜁니다.
  origin/main이 없으면 건너뛴 이유를 WARN으로 출력합니다.
- 외부 도구 장부: 스킬마다 둔 backends.json의 형식과 날짜, 같은 고정값이 코드에 따로 적히지 않았는지,
  pinned_in에 적은 파일의 값이 장부와 같은지 봅니다.
- 외부 도구 점검일(WARN): checked_on이 7일보다 오래된 항목을 알립니다.

PyYAML이 없고 uv가 고른 Python에 맞는 PyYAML이 uv 캐시에 있으면 `uv run --offline --no-project --with PyYAML`로
다시 실행합니다. 내려받거나 설치하지 않으며, 이때 모든 검사는 uv가 고른 Python 버전으로 실행됩니다.
scripts/skill_dependencies.py의 validate·build-catalog·check·plan과 scripts/test_skill_retirement.py도 같은 방식으로
다시 실행하고, 설치 사본을 옮길 수 있는 retire는 다시 실행하지 않습니다.
"""
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'skills/tk-skill-vet/scripts')]
import cached_yaml  # noqa: E402
import check_backends  # noqa: E402

# 질문에 바로 답하거나(tk-ask-repo) 다른 스킬이 읽는 공통 기준이라 종결 카드를 쓰지 않는 스킬.
NO_CLOSURE_CARD = {'tk-ask-repo', 'tk-delegation', 'tk-ledger', 'tk-questioning', 'tk-writing'}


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


def markdown_links():
    # RELEASE_CHECKLIST: Markdown 상대 링크의 대상 파일과 #anchor.
    return run(sys.executable, '-B', 'skills/tk-docs/scripts/check_links.py')


def closure_cards():
    # RELEASE_CHECKLIST: 작업을 끝내는 스킬은 완료 보고에 종결 카드를 연결한다.
    # 스킬에 링크가 하나라도 있는지만 본다. 완료 절이 여러 개면 절마다 사람이 확인한다.
    missing = [skill.name for skill in sorted(ROOT.glob('skills/tk-*')) if (skill / 'SKILL.md').is_file()
               and skill.name not in NO_CLOSURE_CARD
               and not any('delivery.md#closure-card' in path.read_text(encoding='utf-8')
                           for path in skill.rglob('*.md'))]
    return not missing, '\n'.join(f'{name}의 완료 보고에 종결 카드를 연결하세요.' for name in missing)


def other_path(prefix, suffix, skill, name_only):
    # URL(고정 링크 포함)과 다른 스킬 이름(tk-x/) 뒤의 일치는 다른 파일을 가리킨다.
    # 이름만 찾을 때는 더 긴 이름(clear-writing.md, story.mdx)의 일부도 제외한다. 한글 조사는 이름에 넣지 않는다.
    if name_only and (re.search(r'[A-Za-z0-9_.-]$', prefix) or re.match(r'[A-Za-z0-9_]', suffix)):
        return True
    return bool('://' in re.search(r'[^\s(\[<"\'`]*$', prefix).group()
                or (match := re.search(r'(?<![A-Za-z0-9_-])(tk-[\w-]+)/$', prefix)) and match.group(1) != skill)


def renamed_references():
    # RELEASE_CHECKLIST: 이름을 바꾼 파일의 이전 경로가 남았는지. 판정은 사람이 하므로 실패로 세지 않는다.
    ok, base = run('git', 'merge-base', 'HEAD', 'origin/main')
    if not ok:
        return True, f'origin/main과의 merge-base를 찾지 못해 건너뜁니다: {base}'
    ok, renames = run('git', 'diff', '-M', '--diff-filter=R', '--name-status', '-z', base.strip())
    ok_files, files = run('git', 'ls-files', '-z')
    if not ok or not ok_files:
        return False, renames if not ok else files
    basenames = {PurePosixPath(name).name for name in files.split('\0') if name}
    found = []
    # --name-status -z는 이름 변경마다 "R<유사도>\0이전\0새\0"을 낸다.
    for old in renames.split('\0')[1::3]:
        if (ROOT / old).exists():
            continue
        parts = PurePosixPath(old).parts
        skill = parts[1] if len(parts) > 2 and parts[0] == 'skills' else None
        searches = [(old, '.')]
        if skill:
            searches.append(('/'.join(parts[2:]), f'skills/{skill}'))
        if parts[-1] not in basenames:
            # 같은 이름의 파일이 더 없으면 이름만 쓴 참조도 이전 파일을 가리킨다.
            searches.append((parts[-1], '.'))
        for needle, scope in searches:
            ok, hits = run('git', 'grep', '-n', '-F', '-e', needle, '--', scope)
            if not ok and hits:
                return False, hits
            for hit in hits.splitlines() if ok else []:
                path, _, rest = hit.partition(':')
                number, _, line = rest.partition(':')
                if any(not other_path(line[:match.start()], line[match.end():], skill, needle == parts[-1])
                       for match in re.finditer(re.escape(needle), line)):
                    found.append(f'{path}:{number}: {old}')
    return True, '\n'.join(dict.fromkeys(found))


def backend_ledger():
    found = check_backends.problems()
    return not found, '\n'.join(found)


def backend_dates():
    return True, '\n'.join(check_backends.stale())


CHECKS = [
    ('의존성 메타데이터', dependencies),
    ('Codex 표시명', display_names),
    ('Python 구문', compile_python),
    ('JS 구문', node_syntax),
    ('git diff --check', diff_whitespace),
    ('파일명 규칙', filenames),
    ('Markdown 링크', markdown_links),
    ('종결 카드', closure_cards),
    ('이전 경로 참조', renamed_references),
    ('외부 도구 장부', backend_ledger),
    ('외부 도구 점검일', backend_dates),
]

# 결과가 있어도 실패로 세지 않고 WARN과 위치만 보여 주는 검사.
ADVISORY = {renamed_references, backend_dates}


def main():
    if {'-h', '--help'} & set(sys.argv[1:]):
        print(__doc__.strip())
        return 0
    code = cached_yaml.rerun(__file__, log=sys.stdout)
    if code is not None:
        return code
    failed = 0
    for label, check in CHECKS:
        ok, detail = check()
        warn = ok and detail and check in ADVISORY
        print(f'{"WARN" if warn else "PASS" if ok else "FAIL"} {label}')
        if warn or not ok:
            failed += not ok
            if detail:
                print('  ' + detail.replace('\n', '\n  '))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
