#!/usr/bin/env python3
"""Check the most common chat question layout regressions (not semantics)."""
import argparse
import re
import sys
from pathlib import Path

QUESTION = re.compile(r'^❓\s+\*\*Q(\d+)\s*·')
OPTION = re.compile(r'(?<!\w)-\s*\([a-z]\)\s+')
CHOICE = re.compile(r'^\s*-\s*\(([a-z])\)\s+\S')
RECOMMEND = re.compile(r'^➡️')
RECOMMEND_FIRST = re.compile(r'^➡️\s+\(a\)(?:\s|$)')
APPROVAL_CHOICES = (
    re.compile(r'^-\s*\(a\)\s+승인(?:\s+·\s+\S.*)?$'),
    re.compile(r'^-\s*\(b\)\s+보류$'),
)
ANSWER = re.compile(r'^\s*답\s*[:：]\s*(.*)$')
QUESTION_MARKER = re.compile(r'^❓')
EXPLICIT_ANSWER_REF = re.compile(r'(?<!\w)Q(\d+)([A-Za-z]?)(?![A-Za-z0-9])')
LEADING_ANSWER_REF = re.compile(r'\s*(?:(\d+)([A-Za-z])(?![A-Za-z0-9])|(\d+)(?!\w))')


def answer_references(text, question_numbers):
    for number, letter in EXPLICIT_ANSWER_REF.findall(text):
        yield int(number), letter, True

    for item in re.split(r'[,;，；]', text.replace('\x60', '')):
        # Read compact numbered items until their prose starts.
        while match := LEADING_ANSWER_REF.match(item):
            number, letter, bare = match.groups()
            if bare:
                if int(bare) not in question_numbers:
                    break
                yield int(bare), '', False
            else:
                yield int(number), letter, False
            item = item[match.end():]


FENCE = re.compile(r'^ {0,3}(\x60{3,}|~{3,})(.*)$')


def visible_lines(text):
    """Mask top-level fenced blocks while preserving line numbers."""
    fence = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip(' \t'):
                fence = None
            yield ''
        elif match and (match[1][0] != '\x60' or '\x60' not in match[2]):
            fence = match[1]
            yield ''
        else:
            yield line


def check_question_block(lines, start):
    options = [line.strip() for line in lines if CHOICE.match(line)]
    approval = any('승인' in line for line in lines
                   if not (CHOICE.match(line) or RECOMMEND.match(line.strip()) or ANSWER.match(line)))
    if approval and (len(options) != len(APPROVAL_CHOICES) or
                     not all(pattern.fullmatch(option) for pattern, option in zip(APPROVAL_CHOICES, options))):
        yield start, '승인 질문에는 (a) 승인과 (b) 보류를 순서대로 제시하세요'
    if options:
        for number, line in enumerate(lines, start):
            line = line.strip()
            if RECOMMEND.match(line) and (CHOICE.match(options[0]).group(1) != 'a' or
                                          not RECOMMEND_FIRST.match(line)):
                yield number, '추천 선택지는 맨 위 (a)에 두고 추천은 ➡️ (a)로 시작하세요'


def check(text, require_question=False):
    lines = list(visible_lines(text))
    issues = []
    question_lines = [i for i, line in enumerate(lines) if QUESTION.match(line.strip())]
    if require_question and not question_lines:
        issues.append((1, '코드 블록 밖에 실제 Q 번호 질문이 없습니다'))
    markers = [i for i, line in enumerate(lines) if QUESTION_MARKER.match(line.strip())]
    for start, end in zip(markers, markers[1:] + [len(lines)]):
        if QUESTION.match(lines[start].strip()):
            issues.extend(check_question_block(lines[start:end], start + 1))
    choices = {}
    current_question = None
    for len_seen, line in enumerate(lines, 1):
        question = QUESTION.match(line.strip())
        if question:
            current_question = int(question.group(1))
            if current_question in choices:
                issues.append((len_seen, '질문 번호 Q{}가 중복되었습니다'.format(current_question)))
            choices.setdefault(current_question, set())
        elif QUESTION_MARKER.match(line.strip()):
            issues.append((len_seen, '질문에 Q 번호가 없습니다'))
            current_question = None
        elif current_question is not None:
            option = CHOICE.match(line)
            if option:
                if option.group(1) in choices[current_question]:
                    issues.append((len_seen, 'Q{} 선택지 라벨 ({})가 중복되었습니다'.format(current_question, option.group(1))))
                choices[current_question].add(option.group(1))
    answer_lines = []
    for i, line in enumerate(lines):
        if len(OPTION.findall(line)) > 1:
            issues.append((i + 1, '선택지를 한 줄에 여러 개 배치했습니다'))
        if '❓' in line and '➡️' in line:
            issues.append((i + 1, '질문과 추천이 한 줄에 합쳐졌습니다'))
        if RECOMMEND.match(line.strip()):
            if i and lines[i - 1].strip() and (QUESTION.match(lines[i - 1].strip()) or OPTION.search(lines[i - 1])):
                issues.append((i + 1, '질문·선택지와 추천 사이에 빈 줄이 없습니다'))
        answer = ANSWER.match(line)
        if answer:
            answer_lines.append(i + 1)
            seen = set()
            for question_number, letter, explicit in answer_references(answer.group(1), choices):
                if question_number not in choices:
                    issues.append((i + 1, f'답 안내에 실제 질문과 일치하지 않는 Q{question_number} 번호가 있습니다'))
                elif letter and (explicit or letter not in choices[question_number]):
                    issues.append((i + 1, f'답 안내의 Q{question_number} 선택지 표기가 유효하지 않습니다'))
                elif choices[question_number] and not letter:
                    issues.append((i + 1, f'답 안내의 Q{question_number}에 선택지 라벨이 없습니다'))
                if question_number in seen:
                    issues.append((i + 1, f'답 안내에 Q{question_number} 번호가 중복되었습니다'))
                seen.add(question_number)
            if len(question_lines) > 1:
                for missing in sorted(choices.keys() - seen):
                    issues.append((i + 1, f'답 안내에 Q{missing} 항목이 없습니다'))
    for i in question_lines[1:]:
        before = lines[max(0, i - 3):i]
        if len(before) < 3 or before != ['', '---', '']:
            issues.append((i + 1, '다음 질문 전에 빈 줄·수평선·빈 줄을 넣으세요'))
    if len(question_lines) > 1 and (any(choices.values()) or answer_lines):
        last_line = len(text.rstrip().splitlines())
        if answer_lines != [last_line]:
            issues.append((last_line, '답변 형식은 끝의 답: 한 줄에 안내하세요'))
    return issues

def selftest():
    good = ('❓ **Q1 · 첫 질문**\n질문\n- (a) 선택\n- (b) 다른 선택\n\n➡️ (a) 추천\n'
            '\n---\n\n❓ **Q2 · 다음 결정**\n어떤 연도인가요?\n'
            '\n답: 1a 2 또는 연도로 답해 주세요.\n')
    approval = ('❓ **Q1 · 로컬 작업 승인**\n이 범위로 진행할까요?\n'
                '- (a) 승인 · 문서와 검사기 수정\n- (b) 보류\n\n➡️ (a) 추천\n')
    assert not check(good)
    assert not check(approval)
    assert not check(approval.replace(' · 문서와 검사기 수정', ''))
    assert check(approval.replace('- (a) 승인 · 문서와 검사기 수정\n- (b) 보류\n', ''))
    assert check(approval.replace('- (b) 보류', '- (b) 취소'))
    assert check(approval.replace('- (b) 보류', '- (b) 보류\n- (c) 기타'))
    assert check(approval.replace('- (a) 승인 · 문서와 검사기 수정\n- (b) 보류', '- (b) 승인\n- (a) 보류'))
    assert check('❓ **Q1 · 진행 여부**\n이 변경을 승인하시겠습니까?\n')
    assert check(good.replace('➡️ (a) 추천', '➡️ (b) 추천'))
    assert check(good.replace('➡️ (a) 추천', '➡️ 추천'))
    assert check(good.replace('- (a) 선택\n- (b) 다른 선택', '- (b) 다른 선택\n- (a) 선택'))
    assert check(good.replace('- (a) 선택', '- (c) 선택'))
    assert check(good.replace('- (a) 선택', '- (a)    '))
    assert not check(good.replace('\n➡️ (a) 추천\n', ''))
    assert check(good.replace('답: 1a 2 또는 연도로 답해 주세요.', '답: 연도'))
    assert not check(good.replace('답: 1a 2 또는 연도로 답해 주세요.', '답: 1b 2'))
    assert check(good.replace('\n\n---\n\n', '\n\n'))
    assert check(good.split('\n답:')[0])
    assert check(good + '\n질문 뒤에 덧붙인 문장\n')
    assert not check(good.split('\n---\n')[0])
    assert check(good.replace('- (a) 선택\n- (b) 다른 선택', '- (a) 선택 - (b) 다른 선택'))
    assert check(good.replace('- (b) 다른 선택\n\n➡️', '- (b) 다른 선택\n➡️'))
    assert check(good.replace('❓ **Q1 · 첫 질문**', '❓ **Q1 · 첫 질문** ➡️ 추천'))
    assert check(good.replace('답: 1a 2 또는 연도로 답해 주세요.', '답: 1a 2a처럼 주세요.'))
    assert check(good.replace('답: 1a 2 또는 연도로 답해 주세요.', '답: 1c 2'))
    assert check(good.replace('답: 1a 2 또는 연도로 답해 주세요.', '답: 1a 3a'))
    assert not check(good.replace('1a 2 또는 연도로 답해 주세요.', '1a, Q2는 의견을 적어 주세요.'))
    for reply in ('1a, Q2는 2026 출시 여부를 적어 주세요.',
                  '1a, Q2는 비교할 연도 2026, 2027 중 하나를 적어 주세요.',
                  '1b; 2 2026 기획 여부를 적어 주세요.',
                  '1a 2 2026 기획 여부를 적어 주세요.'):
        assert not check(good.replace('1a 2 또는 연도로 답해 주세요.', reply)), reply
    for reply in ('Q99', '1a Q99', '1a Q2 Q2', '1a 1b Q2', '1a 2 2', '1a Q2a', 'Q1 Q2', '1a',
                  '1a, Q2는 2026 출시 여부와 Q99의 답을 적어 주세요.'):
        assert check(good.replace('1a 2 또는 연도로 답해 주세요.', reply)), reply
    year_question = (good.split('\n답:')[0] + '\n\n---\n\n❓ **Q2026 · 출시 연도**\n'
                     '몇 년인가요?\n\n답: 1a, Q2는 비교할 연도 2026, 2027 중 하나를 적어 주세요.\n')
    assert any('Q2026 항목이 없습니다' in message for _, message in check(year_question))
    assert not check(year_question.replace(
        '1a, Q2는 비교할 연도 2026, 2027 중 하나를 적어 주세요.', '1a 2 2026'))
    free = '❓ **Q1 · 주제**\n무엇을 다룰까요?\n\n---\n\n❓ **Q2 · 독자**\n누가 읽을까요?\n'
    assert not check(free)
    assert not check(free + '\n답: Q1은 주제, Q2는 독자를 알려 주세요.\n')
    with_two_choices = good.split('\n---\n')[0] + '\n---\n\n' + approval.replace('Q1', 'Q2') + '\n답: 1a, 2a\n'
    assert not check(with_two_choices)
    assert not check(with_two_choices.replace('1a, 2a', '1a, 2b'))
    assert check(with_two_choices.replace('1a, 2a', '1a, Q2 승인'))
    assert check(good.replace('❓ **Q2 · 다음 결정**', '❓ 다음 결정'))
    assert check(good.replace('❓ **Q2 · 다음 결정**', '❓ **Q1 · 다음 결정**'))
    assert check(good.replace('- (b) 다른 선택', '- (a) 다른 선택'))
    single = good.split('\n---\n')[0]
    for fence in ('\x60\x60\x60', '~~~', '\x60\x60\x60\x60'):
        quoted = fence + 'text\n' + single + '\n' + fence + '\n\n'
        assert not check(quoted + good, require_question=True)
        assert not check(quoted)
        assert check(quoted, require_question=True)
        assert check(fence + '\n' + good, require_question=True)
        assert check(quoted + good.replace('- (b) 다른 선택', '- (a) 다른 선택'), require_question=True)
    assert not check('\x60\x60\x60\x60\n\x60\x60\x60\n~~~\n' + single + '\n\x60\x60\x60\x60\n' + good, require_question=True)
    assert not check('설명만 있는 문장')
    assert check('설명만 있는 문장', require_question=True)
    assert check(good + '\n~~~\nexample\n~~~\n', require_question=True)
    return 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', nargs='?', type=Path, help='UTF-8 chat question draft, or - for stdin')
    parser.add_argument('--selftest', action='store_true')
    parser.add_argument('--require-question', action='store_true', help='require a visible numbered question')
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if args.input is None:
        parser.error('input file required unless --selftest is set')
    issues = check(sys.stdin.read() if args.input == Path('-') else args.input.read_text(encoding='utf-8'), require_question=args.require_question)
    for line, message in issues:
        print('line {}: {}'.format(line, message))
    return 1 if issues else 0

if __name__ == '__main__':
    raise SystemExit(main())
