#!/usr/bin/env python3
"""Markdown 인라인 링크의 상대 경로와 #anchor가 실제로 있는지 확인합니다.

사용: check_links.py [문서.md ...]   대상 Git 저장소 안에서 실행합니다. 생략하면 .md 전체(무시된 파일 제외)
확인하는 것: [글](경로)와 ![그림](경로). HTML 주석과 4칸 들여쓴 코드 속 링크도 포함합니다.
확인하지 않는 것: 코드 블록과 인라인 코드, 외부 URL, 참조형 링크([이름]: 경로), HTML 속성(href·src), 경로가 다음 줄에 있는 링크
종료 코드: 0 문제 없음, 1 끊긴 링크, 2 읽을 수 없는 입력
"""
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

# 링크 글자에는 배지나 대괄호가 들어갈 수 있어 닫는 ](부터 읽는다. 경로는 <공백 경로>나 괄호 한 겹까지.
LINK = re.compile(r'''(?<!\\)\]\(\s*(?:<([^<>]+)>|((?:[^\s()<]|\([^\s()]*\))(?:[^\s()]|\([^\s()]*\))*))'''
                  r'''(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*\)''')
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
HEADING = re.compile(r'^(?: {0,3}>)* {0,3}#{1,6}\s+(.*?)\s*#*\s*$')
INLINE_CODE = re.compile(r'(`+)(?:(?!\1).)+?\1')


def markdown_lines(path):
    """코드 블록을 빈 줄로 바꾼 줄 목록. 줄 번호를 보존한다."""
    try:
        text = path.read_text(encoding='utf-8-sig')
    except UnicodeDecodeError as error:
        raise OSError(f'{path}: {error}') from None
    lines, fence = [], None
    for line in text.split('\n'):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) \
                    and not line.strip()[len(match.group(1)):].strip():
                fence = None
            lines.append('')
        elif match:
            fence = match.group(1)
            lines.append('')
        else:
            lines.append(line)
    return lines


@lru_cache(maxsize=None)
def anchors(path):
    # GitHub 제목 slug(중복은 -1, -2), {#id} 속성과 HTML 태그의 id·name.
    found, seen, previous = set(), {}, ''
    for line in markdown_lines(path):
        title = match.group(1) if (match := HEADING.match(line)) else \
            previous.strip() if re.match(r'^ {0,3}(=+|-+)\s*$', line) else ''
        if title:
            title = re.sub(r'!?\[([^\]]*)\]\([^)]*\)', r'\1', title).replace('`', '')
            if explicit := re.search(r'\{#([^}\s]+)\}\s*$', title):
                found.add(explicit.group(1))
                title = title[:explicit.start()]
            slug = re.sub(r'[^\w\- ]', '', re.sub(r'<[^>]+>', '', title).strip().lower()).replace(' ', '-')
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            found.add(slug if count == 0 else f'{slug}-{count}')
        found.update(re.findall(r'<[A-Za-z][^>]*?\s(?:id|name)=["\']([^"\']+)', INLINE_CODE.sub('', line)))
        previous = '' if match else line
    return found


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout


def main(names):
    if set(names) & {'-h', '--help'}:
        print(__doc__.strip())
        return 0
    try:
        root = Path(git('rev-parse', '--show-toplevel').rstrip('\n'))
        # -c와 -o: 아직 추가하지 않은 새 문서도 확인한다.
        documents = [Path(name) for name in names] or [
            Path(os.path.relpath(root / name))
            for name in git('-C', str(root), 'ls-files', '-zco', '--exclude-standard', '--', '*.md').split('\0')
            if name and (root / name).is_file()]
        checked, bad = 0, []
        for source in documents:
            for number, line in enumerate(markdown_lines(source), 1):
                for target in (a or b for a, b in LINK.findall(INLINE_CODE.sub('', line))):
                    if re.match(r'[A-Za-z][\w+.-]*:', target) or target.startswith('//'):
                        continue
                    checked += 1
                    path, _, fragment = target.partition('#')
                    path = unquote(path.partition('?')[0])
                    # GitHub는 /로 시작하는 경로를 저장소 루트 기준으로 읽는다.
                    base = root if path.startswith('/') else source.parent
                    resolved = (base / path.lstrip('/')).resolve() if path else source
                    if not resolved.exists():
                        bad.append(f'{source}:{number}: {target} 대상 없음')
                    elif fragment and resolved.suffix == '.md' and unquote(fragment) not in anchors(resolved):
                        bad.append(f'{source}:{number}: {target} 앵커 없음')
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'check_links: {(getattr(error, "stderr", None) or str(error)).strip()}', file=sys.stderr)
        return 2
    print('\n'.join(bad + [f'문서 {len(documents)}개, 상대 링크 {checked}개, 문제 {len(bad)}개']))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
