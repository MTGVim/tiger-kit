#!/usr/bin/env python3
"""Conservative prose checks. Exit 0: no blockers; 1: blockers; 2: input error.

This tool is not a semantic or copyright checker. Code, quoted source, and exact
user headings can be protected. Static UI extraction is intentionally incomplete.
"""
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
from typing import NamedTuple


class Segment(NamedTuple):
    line: int
    scope: str
    text: str


# Only literal UI assignments/properties, not arbitrary script strings.
UI_LITERAL = re.compile(
    r'''(?:\b(?:textContent|innerText)\s*=|\b(?:label|caption|title|ariaLabel)\s*:|'''
    r'''setAttribute\(\s*['"](?:aria-label|title|placeholder)['"]\s*,)\s*'''
    r'''(?P<q>['"])(?P<text>(?:\\.|(?!(?P=q)).)*)(?P=q)'''
)


def script_segments(text: str, start: int = 1):
    for match in UI_LITERAL.finditer(text):
        yield Segment(start + text.count('\n', 0, match.start()), 'ui', match['text'])


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.segments = []
        self.heading = None
        self.heading_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        suppressed = bool(self.stack and self.stack[-1][1]) or tag in {
            'style', 'code', 'pre', 'blockquote', 'template', 'head'
        } or 'data-tk-protected' in attrs
        if tag not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}:
            self.stack.append((tag, suppressed))
        if suppressed:
            return
        if re.fullmatch('h[1-6]|th', tag):
            self.heading = (tag, self.getpos()[0])
            self.heading_parts = []
        for key in ('aria-label', 'alt', 'title', 'placeholder'):
            if attrs.get(key):
                self.segments.append(Segment(self.getpos()[0], 'ui', attrs[key]))

    def handle_endtag(self, tag):
        if self.heading and self.heading[0] == tag:
            self.segments.append(Segment(self.heading[1], 'heading', ''.join(self.heading_parts).strip()))
            self.heading = None
        for index in range(len(self.stack)-1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        # Head scripts are inspected too, without treating source code as prose.
        if self.stack and self.stack[-1][0] == 'script':
            self.segments.extend(script_segments(data, self.getpos()[0]))
            return
        if self.stack and self.stack[-1][1]:
            return
        if self.heading:
            self.heading_parts.append(data)
        elif data.strip():
            self.segments.append(Segment(self.getpos()[0], 'body', data.strip()))


def extract(text: str, suffix: str):
    if suffix in {'.html', '.htm'}:
        parser = VisibleText()
        parser.feed(text)
        return parser.segments
    if suffix in {'.js', '.mjs'}:
        return list(script_segments(text))
    segments = []
    lines = text.splitlines()
    fence = None
    frontmatter = suffix == '.md' and bool(lines) and lines[0].strip() == '---'
    for number, line in enumerate(lines, 1):
        if frontmatter:
            if number > 1 and line.strip() == '---':
                frontmatter = False
            continue
        marker = re.match(r'^\s*(`{3,}|~{3,})(.*)$', line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker and (marker[1][0] == '~' or '`' not in marker[2]):
            fence = marker[1]
            continue
        if line.lstrip().startswith(('>', '<!--')):
            continue
        clean = re.sub(r'`+[^`]*`+', '', line).strip()
        heading = re.match(r'^#{1,6}\s+(.+?)(?:\s+~)?$', clean)
        if heading:
            segments.append(Segment(number, 'heading', heading[1]))
        elif '|' in clean and number < len(lines) and re.fullmatch(r'\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*', lines[number]):
            for cell in clean.strip('|').split('|'):
                if cell.strip():
                    segments.append(Segment(number, 'heading', cell.strip()))
        elif clean:
            neighbors = (lines[number-2] if number > 1 else '', lines[number] if number < len(lines) else '')
            isolated = re.match(r'^[-*]\s', clean) and not any(re.match(r'^\s*[-*]\s', v) for v in neighbors)
            segments.append(Segment(number, 'isolated-list' if isolated else 'body', clean))
    return segments


NEGATIVE_INSTRUCTION = re.compile(r'않습니다|않는다|금지|하지\s+마')
ALTERNATIVE_INSTRUCTION = re.compile(r'대신|한\s+뒤(?:에)?|(?:[가-힣]+(?<!지)(?<!다)|(?<=\s)|^)만(?=\s|[.,;:!?)]|$)')
LIST_PREFIX = re.compile(r'^\s*(?:[-+*]|\d+[.)])\s+')


def normalize_sentence(value):
    value = re.sub(r'`+[^`]*`+', '', value)
    value = LIST_PREFIX.sub('', value)
    return ' '.join(value.replace('**', '').replace('__', '').split())


def without_comments(text):
    return re.sub(r'<!--.*?-->', lambda m: '\n' * m[0].count('\n'), text, flags=re.S)


def skill_sentences(text, suffix):
    # Join wrapped Markdown lines within the same paragraph/list item.
    # Preserve the starting line and never join across a heading, list item,
    # table cell, blank line, or protected block.
    if suffix not in {'.html', '.htm', '.js', '.mjs'}:
        text = without_comments(text)
    lines = text.splitlines()
    groups = []
    for segment in extract(text, suffix):
        if segment.scope == 'heading':
            continue
        if suffix in {'.html', '.htm', '.js', '.mjs'}:
            groups.append([segment])
            continue
        original = lines[segment.line - 1].lstrip()
        if original.startswith('|'):
            for cell in segment.text.strip('|').split('|'):
                if cell.strip():
                    groups.append([Segment(segment.line, segment.scope, cell.strip())])
            continue
        new_block = LIST_PREFIX.match(original) or original.startswith('<')
        previous = groups[-1][-1] if groups else None
        if (previous and previous.line + 1 == segment.line and not new_block
                and not lines[previous.line - 1].lstrip().startswith(('|', '<'))):
            groups[-1].append(segment)
        else:
            groups.append([segment])
    for group in groups:
        paragraph = '\n'.join(segment.text for segment in group)
        start = 0
        for delimiter in list(re.finditer(r'(?<=[.!?。])\s+', paragraph)) + [None]:
            end = delimiter.start() if delimiter else len(paragraph)
            value = normalize_sentence(paragraph[start:end])
            if value:
                line = group[0].line + paragraph[:start].count('\n')
                yield Segment(line, group[0].scope, value)
            if delimiter:
                start = delimiter.end()


COUNT_WORDS = dict(zip(('한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열'), range(1, 11)))
COUNT_CUE = re.compile(r'(?<![\w.,])(' + '|'.join(COUNT_WORDS) + r'|[0-9]+)\s*(?:가지|개|건)(?=$|[\s.,:!?)]|(?:이|가|은|는|을|를|의|으로|로|입니다|이며)(?:\W|$))')
LIST_ROW = re.compile(r'^([ \t]*)(?:[-+*]|\d+[.)])\s+')


def list_count_warnings(text, segments):
    lines = text.splitlines()
    for segment in segments:
        if segment.scope != 'body' or LIST_ROW.match(lines[segment.line - 1]) or lines[segment.line - 1].lstrip().startswith('|'):
            continue
        cues = list(COUNT_CUE.finditer(segment.text))
        if len(cues) != 1:
            continue
        index = segment.line
        while index < len(lines) and not lines[index].strip():
            index += 1
        first = LIST_ROW.match(lines[index]) if index < len(lines) else None
        if not first:
            continue
        indent = len(first[1].expandtabs(4))
        actual = 0
        for line in lines[index:]:
            if match := LIST_ROW.match(line):
                level = len(match[1].expandtabs(4))
                if level < indent:
                    break
                if level == indent:
                    actual += 1
            elif line.strip() and len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip()) <= indent:
                break
        token = cues[0][1]
        expected = COUNT_WORDS[token] if token in COUNT_WORDS else int(token)
        if expected != actual:
            yield {'rule': 'list-count-mismatch', 'severity': 'warning',
                   'line': segment.line, 'scope': 'body', 'text': segment.text,
                   'message': f'도입의 {expected}개와 이어지는 목록의 {actual}개가 다릅니다.'}


def check(text, suffix, rules, profile, allowed_headings=(), allowed_boundaries=()):
    findings = []
    if profile == 'skill':
        boundaries = {normalize_sentence(value) for value in allowed_boundaries}
        for sentence in skill_sentences(text, suffix):
            if sentence.text in boundaries:
                continue
            if NEGATIVE_INSTRUCTION.search(sentence.text) and not ALTERNATIVE_INSTRUCTION.search(sentence.text):
                findings.append({'rule': 'negative-only-instruction', 'severity': 'warning',
                                 'line': sentence.line, 'scope': sentence.scope,
                                 'text': sentence.text, 'message': '대신 할 행동이나 실행 조건을 명시합니다. 순수 경계는 예외로 기록합니다.'})
    segments = extract(text, suffix)
    if suffix in {'.md', '.txt'}:
        findings.extend(list_count_warnings(text, segments))
    for segment in segments:
        if segment.scope == 'heading' and segment.text in allowed_headings:
            continue
        heading = re.sub(r'\s+#+$', '', segment.text).strip('*_ ')
        if segment.scope == 'heading' and re.search(
                r'(?:[?？]|는가|는지|인가|인지|을까|할까|될까|일까|볼까|습니까|나요|까요|(?:았|었|했|됐|났|있|없|는|된)나|보면)$', heading):
            findings.append({'rule': 'question-form-heading', 'severity': 'warning',
                             'line': segment.line, 'scope': segment.scope,
                             'text': segment.text, 'message': '제목과 표 머리글은 내용을 바로 알 수 있는 명사구로 씁니다. 오탐이나 사용자 지정 제목은 예외로 기록합니다.'})
        for rule in rules:
            if rule.get('profile') not in (None, profile):
                continue
            if rule['scope'] not in ('any', segment.scope):
                continue
            if re.search(rule['pattern'], segment.text):
                findings.append({'rule': rule['id'], 'severity': rule['severity'],
                                 'line': segment.line, 'scope': segment.scope,
                                 'text': segment.text, 'message': rule['message']})
    return findings


def warning_keys(findings, text):
    """Pair each warning with its source paragraph: item['text'] has lost inline code and emphasis."""
    lines = [*without_comments(text).splitlines(), '']  # a comment on the last line may vanish
    starts = re.compile(LIST_PREFIX.pattern + r'|^\s*(?:\||$)')
    for item in findings:
        first = last = item['line'] - 1
        while first and lines[first - 1].strip() and not starts.match(lines[first]):
            first -= 1
        while last + 1 < len(lines) and not starts.match(lines[last + 1]):
            last += 1
        paragraph = LIST_PREFIX.sub('', '\n'.join(lines[first:last + 1]))
        yield item['rule'], item['message'], item['text'], ' '.join(paragraph.split())


def text_at(commit, path):
    """Read the same Markdown file at a commit; a file absent there is empty."""
    if path.suffix.lower() != '.md':
        raise ValueError(f'--since는 Markdown 파일만 비교합니다: {path}')
    # A hook's GIT_DIR would resolve ./name against another folder.
    env = {key: value for key, value in os.environ.items() if key not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')}
    git = ['git', '-C', str(path.parent)]
    found = subprocess.run([*git, 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{commit}^{{commit}}'],
                           capture_output=True, text=True, env=env)
    if found.returncode:
        raise ValueError(f'--since: {path.parent}에서 커밋 {commit!r}를 찾지 못했습니다.')
    old = subprocess.run([*git, 'show', f'{found.stdout.strip()}:./{path.name}'], capture_output=True, env=env)
    return '' if old.returncode else old.stdout.decode('utf-8', 'replace')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--profile', choices=('prose', 'report', 'skill'), default='prose')
    parser.add_argument('--rules', type=Path, default=Path(__file__).resolve().parent.parent/'assets/prose-rules.json')
    parser.add_argument('--allow-heading', action='append', default=[], help='exact protected user heading; repeatable')
    parser.add_argument('--allow-boundary', action='append', default=[], help='exact pure boundary sentence; repeatable')
    parser.add_argument('--since', metavar='COMMIT',
                        help='count, without listing, warnings in Markdown paragraphs unchanged since this commit; blockers are always listed')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--json', action='store_true')
    output.add_argument('--group-warnings', action='store_true',
                        help='list all line numbers for each repeated warning per file (default for one file)')
    output.add_argument('--warnings-by-rule', action='store_true',
                        help='show each warning message once with all file and line locations (default for several files)')
    args = parser.parse_args()
    unchanged = 0
    heading_notes = []
    try:
        rules = json.loads(args.rules.read_text(encoding='utf-8'))['rules']
        results = []
        for path in args.files:
            raw = path.read_bytes()
            options = (path.suffix.lower(), rules, args.profile, args.allow_heading, args.allow_boundary)
            text = raw.decode('utf-8')
            found = findings = check(text, *options)
            if args.since is not None:
                before = text_at(args.since, path)
                known, findings = Counter(warning_keys(check(before, *options), before)), []
                for item, key in zip(found, warning_keys(found, text)):
                    if item['severity'] == 'warning' and known[key] > 0:
                        known[key] -= 1
                    else:
                        findings.append(item)
                unchanged += len(found) - len(findings)
            if not any(segment.scope == 'heading' for segment in extract(text, path.suffix.lower())):
                heading_notes.append(f'{path}: 제목을 찾지 못해 제목 규칙을 검사하지 않았습니다. 태그나 # 표시를 뺀 글이면 원본 파일로 다시 검사합니다.')
            elif args.profile == 'prose':
                heading_notes.append(f'{path}: 제목의 문장형 어미는 --profile report에서만 차단합니다.')
            results.append({'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(), 'findings': findings})
    except (OSError, ValueError, KeyError, re.error) as error:
        parser.exit(2, str(error) + '\n')
    report = {'profile': args.profile, 'protected_headings': args.allow_heading, 'protected_boundaries': args.allow_boundary, 'files': results,
              'limits': ['Static extraction does not cover computed UI, translated text, canvas, or semantics.']}
    if args.since is not None:
        report.update(since=args.since, unchanged_warnings=unchanged)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        # Warnings are always grouped: the per-line form repeats one message per line and adds nothing to it.
        group_by_rule = args.warnings_by_rule or (len(results) > 1 and not args.group_warnings)
        by_rule = {}
        for result in results:
            warnings = {}
            for item in result['findings']:
                if item['severity'] == 'warning':
                    key = (item['rule'], item['message'])
                    warnings.setdefault(key, []).append(str(item['line']))
                else:
                    print(f"{result['path']}:{item['line']}: {item['severity']} {item['rule']}: {item['message']}")
            for (rule, message), lines in warnings.items():
                location = f"{result['path']}:{','.join(lines)}"
                if group_by_rule:
                    by_rule.setdefault((rule, message), []).append(location)
                else:
                    print(f"{location}: warning {rule}: {message}")
        for (rule, message), locations in by_rule.items():
            print(f"warning {rule}: {message}")
            for location in locations:
                print(f"  {location}")
        for note in heading_notes:
            print(note)
        print('Blockers:', sum(x['severity']=='error' for r in results for x in r['findings']))
        if args.profile == 'skill':
            print('Negative-only warnings:', sum(x['rule']=='negative-only-instruction' for r in results for x in r['findings']))
        if args.since is not None:
            print(f'Unchanged warnings: {unchanged} (since {args.since})')
    return 1 if any(x['severity']=='error' for r in results for x in r['findings']) else 0


if __name__ == '__main__':
    raise SystemExit(main())
