#!/usr/bin/env python3
"""결정용 보고서 빌더: Markdown 원고 하나를 오프라인 HTML 한 장으로 만든다.

    build_page.py manuscript.md out.html [--figures DIR] [--css page.css] [--extra-css figure.css] [--js page.js]
                                           [--lang ko] [--toc-label 목차] [--allow-missing-figures] [--no-download]

원고 문법
  --- … ---                 선택 YAML 속성. 제목 위에 한 줄씩 라벨: 값
  # 제목                      속성 블록 다음 첫 줄. 이어지는 한 줄은 선택 부제
  ## 절 제목                  목차 항목이 된다. 제목 끝에 ` ~` 를 붙이면 조용한 절(한계, 부록)
  ## 절 제목 ~~               목차 항목 하나로 표시하며 본문을 접는 조용한 절(부록)
  ### 소제목                  소제목. 아래가 전부 `- 라벨: 내용` 줄이면 카드가 된다
                              카드 블록에는 `- 라벨: 내용` 줄만 둔다. 일반 문단을 섞으면 소제목이 된다
  #### 세부 제목               본문과 접힘 블록에 쓸 수 있는 제목
  ### [A1] 제목               카드 제목의 [..] 는 번호 배지. `### ~ 제목` 은 조용한 카드
  > 문단                      결론 콜아웃. 제목 바로 다음이 아니라 첫 `##` 절 안에 둔다
  | 표 |                      표. 구분 줄의 `---:` 는 오른쪽 정렬 숫자 열. 첫 칸이 `~ ` 로 시작하면 조용한 행
                              머리글 다음에 | 4rem | * | 8rem |처럼 너비를 지정할 수 있다. 칸 안의 <br>은 줄바꿈
  - 항목 / 1. 항목            목록
  :::tiles                    `- 값 | 설명` 줄마다 숫자 타일
  :::decision                 주제 → A·B·C 순서의 선택지 표 → A 추천 문장
  :::details 제목             본문과 같은 Markdown을 쓰는 접힘 블록
  :::note                     조용한 노트
  :::bars                     caption: 지표와 unit: 단위를 먼저 적고 `- 라벨 | 숫자 | quiet(선택)`을 씁니다.
                              비율처럼 기준이 따로 있으면 max: 100 을 더해 막대 길이를 그 기준에 맞춘다
  [[figure:이름]]             --figures 폴더의 이름.html 조각을 본문 너비에 넣는다
                              넓은 문서는 --page-width wide로 본문과 그림을 함께 넓힌다
  `코드` **굵게** [글](https://..)  인라인
"""
import argparse, html, math, os, re, sys, tempfile
from pathlib import Path
import unicodedata
from html_controls import component_assets, download_button, normalize_links, theme_assets

HERE = Path(__file__).resolve().parent


def asset(name):
    """같은 폴더에 있으면 그것을, 없으면 설치본의 ../assets 를 쓴다."""
    return str(HERE / name if (HERE / name).is_file() else HERE.parent / 'assets' / name)


def esc(s): return html.escape(str(s), quote=True)


INLINE_MARKUP = re.compile(
    r'`(?P<code>[^`]+)`|\*\*(?P<strong>(?:`[^`]+`|[^*`])+)\*\*'
    r'|\[(?P<label>(?:`[^`]+`|[^`\[\]\n])+)\]\((?P<href>https?://[^)<\s]+|#[\w-]+)\)'
)


def inline(s, *, cell_breaks=False):
    def prose(text):
        escaped = esc(text)
        if cell_breaks:
            return re.sub(r'&lt;br\s*/?&gt;', '<br>', escaped, flags=re.I)
        return escaped

    output = []
    end = 0
    for match in INLINE_MARKUP.finditer(s):
        output.append(prose(s[end:match.start()]))
        if match['code'] is not None:
            output.append('<code>' + esc(match['code']) + '</code>')
        elif match['strong'] is not None:
            output.append('<strong>' + inline(match['strong'], cell_breaks=cell_breaks) + '</strong>')
        else:
            label = inline(match['label'], cell_breaks=cell_breaks)
            output.append(f'<a href="{esc(match["href"])}">{label}</a>')
        end = match.end()
    output.append(prose(s[end:]))
    return ''.join(output)


# ---------- 블록 분해 ----------
FENCES = {'tiles', 'bars', 'decision', 'note', 'details'}
FENCE_OPEN = re.compile(r':::(\w+)(?:[ \t]+(.*))?')
HEADING = re.compile(r'^(#{1,})(?:[ \t]+(.*)|$)')
FIGURE = re.compile(r'\[\[figure(-wide)?:([\w-]+)\]\]')


def split_blocks(text):
    """빈 줄로 나눈 문단 목록. `:::이름` 은 닫는 `:::` 까지 한 덩어리."""
    out, cur, lines = [], [], text.split('\n')
    list_indent = 0
    i = 0
    while i < len(lines):
        ln = lines[i]
        if m := FENCE_OPEN.fullmatch(ln):
            if cur:
                out.append(('p', '\n'.join(cur)))
                cur = []
            name, label = m[1], (m[2] or '').strip()
            if name not in FENCES or bool(label) != (name == 'details'):
                raise ValueError(f'잘못된 블록 시작: {ln}')
            depth = 1
            j = i + 1
            while j < len(lines):
                if lines[j].strip() == ':::':
                    depth -= 1
                    if not depth:
                        break
                elif FENCE_OPEN.fullmatch(lines[j]):
                    depth += 1
                j += 1
            if j == len(lines):
                raise ValueError(f':::{name} 블록을 닫는 :::가 필요합니다.')
            content = lines[i + 1:j]
            if label:
                content = [label, *content]
            out.append((name, '\n'.join(content)))
            i = j + 1
            continue
        if ln.strip() == ':::':
            raise ValueError('여는 블록 없이 :::를 닫을 수 없습니다.')
        if m := HEADING.fullmatch(ln):
            level, title = len(m[1]), (m[2] or '').strip()
            if not (2 <= level <= 4 and title):
                raise ValueError(f'지원하지 않는 제목: {ln}. 본문에는 ##, ###, #### 뒤에 제목을 써 주세요.')
            if cur:
                out.append(('p', '\n'.join(cur)))
                cur = []
            out.append((f'h{level}', title))
            i += 1
            continue
        if ln.strip() == '':
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            first = LIST_ITEM.fullmatch(cur[0]) if cur else None
            following = LIST_ITEM.fullmatch(lines[j]) if j < len(lines) else None
            if first and j < len(lines):
                same_list = following is None or following[1] or (
                    (first[2] == '- ') == (following[2] == '- ')
                )
                if same_list and list_block_continues(lines, j, list_indent):
                    i = j
                    continue
            if cur: out.append(('p', '\n'.join(cur))); cur = []
            i = j
            continue
        else:
            # A list, table or figure written right under a paragraph starts its own block.
            if not cur or not (LIST_ITEM.fullmatch(cur[0]) or cur[0].startswith(('>', '|'))):
                if FIGURE.fullmatch(ln):
                    if cur: out.append(('p', '\n'.join(cur))); cur = []
                    out.append(('p', ln))
                    i += 1
                    continue
                item = LIST_ITEM.fullmatch(ln)
                if cur and (item and item[2] in ('- ', '1. ') or ln.startswith('|') and any(
                        all(TABLE_SEPARATOR.fullmatch(c) for c in row)
                        for row in table_rows('\n'.join(lines[i + 1:i + 3])))):
                    out.append(('p', '\n'.join(cur)))
                    cur = []
            cur.append(ln)
            if item := LIST_ITEM.fullmatch(ln):
                list_indent = list_indent_width(item[1])
        i += 1
    if cur: out.append(('p', '\n'.join(cur)))
    return out


TABLE_WIDTH = re.compile(r'(?:[1-9][0-9]*(?:\.[0-9]+)?|0\.[0-9]*[1-9][0-9]*)(?:px|rem)')
TABLE_SEPARATOR = re.compile(r':?-{3,}:?')


def table_rows(b):
    return [[c.strip() for c in line.strip().removeprefix('|').removesuffix('|').split('|')]
            for line in b.splitlines()]


def table(b):
    rows = table_rows(b)
    hdr, n = rows[0], len(rows[0])
    widths = []
    if len(rows) > 2 and not all(TABLE_SEPARATOR.fullmatch(c) for c in rows[1]):
        widths = rows.pop(1)
        if len(widths) != n or not all(c == '*' or TABLE_WIDTH.fullmatch(c) for c in widths):
            raise ValueError('표 너비는 머리글과 같은 열 수로 쓰고 각 칸에는 px, rem 또는 *를 써 주세요.')
    if len(rows) < 3 or len(rows[1]) != n or not all(TABLE_SEPARATOR.fullmatch(c) for c in rows[1]):
        raise ValueError('표에는 머리글 열 수와 같은 구분 줄과 내용 행이 필요합니다.')
    num = [c.endswith(':') for c in rows[1]]
    colgroup = ''
    if widths:
        minimum = ' + '.join('4rem' if width == '*' else width for width in widths)
        attrs = f' class="hinted" style="min-width:calc({minimum})"'
        colgroup = '<colgroup>' + ''.join(
            '<col>' if width == '*' else f'<col style="width:{width}">' for width in widths
        ) + '</colgroup>'
    else:
        attrs = ' class="wide"' if n >= 4 else ''
    label = re.sub(r'<br\s*/?>', ' ', hdr[0], flags=re.I)
    o = [f'<div class="scroll" tabindex="0" role="region" aria-label="{esc(label)} 표"><table{attrs}>{colgroup}<thead><tr>']
    o += [f'<th scope="col"{" class=num" if num[i] else ""}>{inline(h, cell_breaks=True)}</th>' for i, h in enumerate(hdr)]
    o.append('</tr></thead><tbody>')
    for r in rows[2:]:
        if len(r) != n:
            raise ValueError(f'표의 열 수가 다릅니다: {r}')
        quiet = r[0].startswith('~ ')
        if quiet:
            r[0] = r[0][2:]
        o.append('<tr class="quiet">' if quiet else '<tr>')
        for i, c in enumerate(r):
            if i == 0: o.append(f'<th scope="row">{inline(c, cell_breaks=True)}</th>')
            else: o.append(f'<td{" class=num" if num[i] else ""}>{inline(c, cell_breaks=True)}</td>')
        o.append('</tr>')
    return ''.join(o) + '</tbody></table></div>'


def bullets(b):
    lines = b.splitlines()
    if not lines or any(not line.startswith('- ') for line in lines):
        raise ValueError('every list item must start with "- "')
    return [line[2:] for line in lines]



class Ctx:
    figures = None
    missing_ok = False


def figure(name):
    if not re.fullmatch(r'[\w-]+', name):
        raise ValueError('invalid figure name')
    if Ctx.figures:
        source = Ctx.figures / f'{name}.html'
        if source.is_symlink():
            raise ValueError('figure symlinks are not accepted')
        if source.is_file():
            resolved_root = Ctx.figures.resolve(strict=True)
            if source.resolve(strict=True).parent != resolved_root:
                raise ValueError('figure escapes the selected directory')
            return source.read_text(encoding='utf-8')
    if Ctx.missing_ok:
        return f'<div class="slot" role="note">그림 자리: {esc(name)}</div>'
    raise ValueError(f'figure file not found: {name}.html')


def bars(block):
    """Require a named measure and unit; do not infer them from numeric values."""
    lines = block.splitlines()
    metadata = {}
    while lines and not lines[0].startswith('- '):
        key, separator, value = lines.pop(0).partition(':')
        if not separator or key not in ('caption', 'unit', 'max') or key in metadata or not value.strip():
            raise ValueError('bars take one caption:, one unit: and optional max: before the list')
        metadata[key] = value.strip()
    if not {'caption', 'unit'} <= set(metadata):
        raise ValueError('bars require explicit caption: and unit:')
    items = [[x.strip() for x in item.split('|')] for item in bullets('\n'.join(lines))]
    if any(len(item) not in (2, 3) or not item[0] or
           (len(item) == 3 and item[2] != 'quiet') for item in items):
        raise ValueError('bars use label | nonnegative number | quiet(optional)')
    values = [float(item[1].replace(',', '')) for item in items]
    if any(not math.isfinite(value) or value < 0 for value in values):
        raise ValueError('bar values must be finite and nonnegative')
    maximum = max(values)
    if 'max' in metadata:
        scale = float(metadata['max'].replace(',', ''))
        if not math.isfinite(scale) or scale <= 0 or scale < maximum:
            raise ValueError('bars max: must be a positive number no smaller than every value')
        maximum = scale
    rendered = []
    for item, value in zip(items, values):
        width = value / maximum * 100 if maximum else 0
        cls = ' quiet' if len(item) == 3 else ''
        label = f'{item[0]}: {value:g} {metadata["unit"]}'
        rendered.append(f'<div class="bar{cls}"><span>{esc(label)}</span>'
                        f'<b aria-hidden="true" style="width:{width:.1f}%"></b></div>')
    caption = metadata['caption'] + '. 단위: ' + metadata['unit']
    return ('<figure class="fig bars"><figcaption>' + esc(caption) + '</figcaption>' +
            ''.join(rendered) + '</figure>')


LIST_ITEM = re.compile(r'^([ \t]*)(- |\d+\. )(.*)$')


def list_indent_width(line):
    return len(line[:len(line) - len(line.lstrip(" \t"))].expandtabs(4))


def list_block_continues(lines, start, indent):
    for index in range(start, len(lines)):
        line = lines[index]
        if not line.strip() or FENCE_OPEN.fullmatch(line) or HEADING.fullmatch(line):
            break
        if item := LIST_ITEM.fullmatch(line):
            indent = list_indent_width(item[1])
        elif list_indent_width(line) <= indent:
            return False
    return True


def render_list(block):
    stack = []
    output = []
    for line in block.splitlines():
        match = LIST_ITEM.fullmatch(line)
        if match is None:
            content = line.lstrip(" \t")
            indent = list_indent_width(line)
            if stack and indent > stack[-1][0]:
                output.append(f" {inline(content)}")
                continue
            if not stack or stack[-1][1] == 'ul':
                raise ValueError('every list item must start with "- "')
            output.append(f'</li><li>{inline(line)}')
            continue
        indent = list_indent_width(match[1])
        tag = 'ul' if match[2] == '- ' else 'ol'
        while stack and (stack[-1][0] > indent or
                         (stack[-1][0] == indent and stack[-1][1] != tag)):
            output.append(f'</li></{stack.pop()[1]}>')
        if not stack or stack[-1][0] < indent:
            stack.append((indent, tag))
            start = int(match[2].split('.')[0]) if tag == 'ol' else 1
            attribute = f' start="{start}"' if start != 1 else ''
            output.append(f'<{tag}{attribute}>')
        else:
            output.append('</li>')
        output.append(f'<li>{inline(match[3])}')
    for _, tag in reversed(stack):
        output.append(f'</li></{tag}>')
    return ''.join(output)


OPTION_LABEL = re.compile(r'([A-Z])(?:[.)·]?\s+(.+)|[.)·])?')


def warn_decision(blocks):
    """Keep rendering old decisions and report the two authoring checks."""
    table_index = next((i for i, (kind, body) in enumerate(blocks)
                        if kind == 'p' and body.startswith('|')), None)
    topic = blocks[0][1].splitlines()[0] if blocks and blocks[0][1] else '(결정 블록)'
    options = []
    if table_index is not None:
        rows = table_rows(blocks[table_index][1])
        separator = 1 if len(rows) > 1 and all(TABLE_SEPARATOR.fullmatch(c) for c in rows[1]) else 2
        options = rows[separator + 1:]
    labels = [OPTION_LABEL.fullmatch(row[0].removeprefix('**').removesuffix('**')) for row in options]
    if not labels or any(not label or label[1] != chr(ord('A') + i) for i, label in enumerate(labels)):
        print(f'경고: 결정 선택지 첫 열을 A부터 순서대로 표기하세요. ({topic})', file=sys.stderr)
    if not labels or not labels[0] or labels[0][1] != 'A':
        return
    name = labels[0][2] or (options[0][1] if len(options[0]) > 1 else '')
    following = blocks[table_index + 1:table_index + 2]
    recommendation = following[0][1].split('\n', 1)[0] if following and following[0][0] == 'p' else ''
    recommendation = recommendation.removeprefix('> ').replace('**', '')
    name = name.replace('**', '')
    if not name or not re.match(
        rf'(?:추천:\s*A[.)·]?\s+{re.escape(name)}(?:\s|[.!?]|$)|{re.escape(name)}(?:을|를)?\s*추천합니다[.!?])',
        recommendation,
    ):
        print(f'경고: 결정 표 아래에 A안의 이름과 추천 문장을 적으세요. ({topic})', file=sys.stderr)


def render_callout(block):
    lines = re.sub(r'(?m)^> ?', '', block).splitlines()
    list_start = next((i for i, line in enumerate(lines) if LIST_ITEM.fullmatch(line)), len(lines))
    summary = lines[:list_start]
    heading = [summary.pop(0)] if summary and re.match(r'^(?:\*\*)?추천:', summary[0]) else []
    lead = ''.join(f'<p>{inline(line)}</p>' for line in [*heading, ' '.join(summary).strip()] if line)
    rest = render(split_blocks('\n'.join(lines[list_start:]))) if list_start < len(lines) else ''
    return f'<div class="callout">{lead}{rest}</div>'


def render(blocks):
    o = []
    cards = []
    skip = False
    for index, (kind, b) in enumerate(blocks):
        if skip:
            skip = False
            continue
        if kind == 'h3' and index + 1 < len(blocks):
            next_kind, next_body = blocks[index + 1]
            ends_subsection = index + 2 == len(blocks) or blocks[index + 2][0] == 'h3'
            if next_kind == 'p' and ends_subsection and (values := fields(next_body)):
                cards.append(card(b, values))
                skip = True
                continue
            if re.match(r'^(?:\[[^\]]+\]\s*|~\s*)', b) and re.search(r'(?m)^-\s+[^:]+:', next_body):
                print('경고: 카드처럼 보이는 ### 블록에 필드 이외의 본문이 있어 일반 소제목으로 처리합니다: ' + b, file=sys.stderr)
        if cards:
            o.append('<div class="cards">' + ''.join(cards) + '</div>')
            cards.clear()

        if kind == 'tiles':
            items = [[x.strip() for x in t.split('|')] for t in bullets(b)]
            if any(len(item) != 2 or not all(item) for item in items):
                raise ValueError('tiles use nonempty value | description pairs')
            o.append('<ul class="tiles">' + ''.join(f'<li><span class="cap">{inline(c)}</span><span class="big">{inline(v)}</span></li>' for v, c in items) + '</ul>')
        elif kind == 'bars':
            o.append(bars(b))
        elif kind == 'details':
            label, _, content = b.partition('\n')
            o.append(f'<details class="rp-details"><summary>{inline(label)}</summary>' +
                     render(split_blocks(content)) + '</details>')
        elif kind in ('h2', 'h3', 'h4'):
            o.append(f'<{kind} class="sub">{inline(b)}</{kind}>')
        elif kind in ('decision', 'note'):
            inner = split_blocks(b)
            if kind == 'decision':
                warn_decision(inner)
            o.append(f'<div class="{kind}">' + render(inner) + '</div>')
        elif b.startswith('|'): o.append(table(b))
        elif b.startswith('> '): o.append(render_callout(b))
        elif LIST_ITEM.fullmatch(b.partition("\n")[0]): o.append(render_list(b))
        elif (m := FIGURE.fullmatch(b)): o.append('<div class="tk-figure-spacing' + (' is-wide' if m.group(1) else '') + '">' + figure(m.group(2)) + '</div>')
        else: o.append(f'<p>{inline(" ".join(b.splitlines()))}</p>')
    if cards:
        o.append('<div class="cards">' + ''.join(cards) + '</div>')
    return '\n'.join(o)


def card(h, lines):
    quiet = h.startswith('~ ')
    h = h[2:] if quiet else h
    m = re.match(r'\[([^\]]+)\]\s*(.*)', h)
    badge = f'<span class="badge">{esc(m.group(1))}</span>' if m else ''
    title = m.group(2) if m else h
    dl = ''.join(f'<dt>{esc(a)}</dt><dd>{inline(b)}</dd>' for a, b in lines)
    card_class = "card quiet" if quiet else "card"
    return f'<article class="{card_class}"><h3>{badge}{esc(title)}</h3><dl>{dl}</dl></article>'


def fields(txt):
    lines = [line.rstrip() for line in txt.splitlines() if line.strip()]
    if len({len(line) - len(line.lstrip()) for line in lines}) > 1:
        return None
    ls = [line.lstrip() for line in lines]
    ms = [re.fullmatch(r'-\s+([^:]+):\s+(.*)', l) for l in ls]
    return [(m.group(1), m.group(2)) for m in ms] if ls and all(ms) else None


FIXED_SECTION_ID = re.compile(r'\s+\{#([^{}]*)\}$')
VALID_SECTION_ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]*|section-\w[\w-]*')


def section(i, title, body, ids):
    fixed = FIXED_SECTION_ID.search(title)
    if fixed:
        title = title[:fixed.start()]
    folded = title.endswith(' ~~')
    quiet = folded or title.endswith(' ~')
    title = title[:-3] if folded else title[:-2] if quiet else title
    legacy = f's{i}'
    if fixed:
        sid = fixed[1]
        if not VALID_SECTION_ID.fullmatch(sid) or sid == 'top' or re.fullmatch(r's\d+(?:-h)?', sid):
            raise ValueError(f'잘못되었거나 예약된 절 ID: {sid}')
    else:
        slug = re.sub(r'[^\w]+', '-', unicodedata.normalize('NFKC', title).casefold()).strip('-')
        sid = 'section-' + (slug or 'untitled')
        base, number = sid, 2
        while sid in ids or f'{sid}-h' in ids:
            sid = f'{base}-{number}'
            number += 1
    if not fixed:
        ids.update((sid, f'{sid}-h'))
    alias = f'<span id="{legacy}" aria-hidden="true"></span>'
    if folded:
        o = [f'<section id="{sid}" class="is-quiet is-folded" aria-labelledby="{sid}-h">{alias}<details class="rp-fold"><summary><h2 id="{sid}-h">{esc(title)}</h2></summary>']
    else:
        o = [f'<section id="{sid}" aria-labelledby="{sid}-h"{" class=is-quiet" if quiet else ""}>{alias}<h2 id="{sid}-h">{esc(title)}</h2>']
    o.append(render(body))
    if folded:
        o.append('</details>')
    o.append('</section>')
    return sid, title, '\n'.join(o)


def frontmatter(md):
    if not md.startswith('---\n'):
        return {}, md
    _, _, content = md.partition('\n')
    end = re.search(r'^---[ \t]*(?:\n|$)', content, re.M)
    if end is None:
        raise ValueError('YAML 속성 블록을 --- 줄로 닫아 주세요.')
    try:
        import yaml
    except ImportError as error:
        raise ValueError('YAML 속성 블록을 사용하려면 실행 환경에 PyYAML이 필요합니다.') from error
    try:
        node = yaml.compose(content[:end.start()], Loader=yaml.SafeLoader)
    except yaml.YAMLError as error:
        raise ValueError(f'잘못된 YAML 속성 블록: {error}') from error
    manuscript = re.sub(r'^(?:[ \t]*\n)+', '', content[end.end():])
    if node is None:
        return {}, manuscript
    if not isinstance(node, yaml.MappingNode) or node.tag != 'tag:yaml.org,2002:map':
        raise ValueError('YAML 속성 블록에는 라벨: 값 쌍을 적어 주세요.')
    metadata = {}
    tags = {'tag:yaml.org,2002:' + tag for tag in ('str', 'int', 'float', 'bool', 'null', 'timestamp')}
    for key, value in node.value:
        if (not isinstance(key, yaml.ScalarNode) or key.tag != 'tag:yaml.org,2002:str'
                or not key.value.strip() or not isinstance(value, yaml.ScalarNode) or value.tag not in tags):
            raise ValueError('YAML 속성 라벨은 비어 있지 않은 문자열이어야 하며 각 값은 단일 값이어야 합니다.')
        label = key.value.strip()
        if label in metadata:
            raise ValueError(f'중복 YAML 속성 라벨: {label}')
        metadata[label] = value.value
    return metadata, manuscript


def build(md, a):
    metadata, md = frontmatter(md)
    first, _, content = md.partition('\n')
    m = re.fullmatch(r'# (.+)', first)
    if not m or not m[1].strip():
        raise ValueError('원고 첫 줄에 # 제목이 필요합니다.')
    title = m[1].strip()
    intro, sections = [], []
    for kind, block in split_blocks(content):
        if kind == 'h2':
            sections.append((block, []))
        elif sections:
            sections[-1][1].append((kind, block))
        else:
            intro.append((kind, block))
    if not sections:
        raise ValueError('보고서에 ## 절이 하나 이상 필요합니다. 결론 콜아웃은 첫 ## 절 안에 두세요.')
    if intro and (len(intro) != 1 or intro[0][0] != 'p' or '\n' in intro[0][1]):
        raise ValueError('제목 다음에는 부제 한 줄만 둘 수 있습니다. 결론 콜아웃(> 문단)과 본문은 첫 ## 절 안에 작성하세요.')
    meta = f'<p class="meta">{esc(intro[0][1].strip())}</p>' if intro else ''
    properties = ''.join(f'<dt>{esc(label)}</dt><dd>{inline(value)}</dd>' for label, value in metadata.items())
    if properties:
        meta += f'<dl class="rp-properties">{properties}</dl>'
    ids = set()
    for label, _ in sections:
        if fixed := FIXED_SECTION_ID.search(label):
            sid = fixed[1]
            if sid in ids or f'{sid}-h' in ids:
                raise ValueError(f'중복 절 ID: {sid}')
            ids.update((sid, f'{sid}-h'))
    secs = [section(i, label, body, ids) for i, (label, body) in enumerate(sections, 1)]
    toc = ''.join(f'<li><a href="#{s}">{esc(t)}</a></li>' for s, t, _ in secs)
    css = Path(a.css).read_text(encoding='utf-8')
    if extra_css := getattr(a, 'extra_css', None):
        css += '\n' + Path(extra_css).read_text(encoding='utf-8')
    js = Path(a.js).read_text(encoding='utf-8')
    wide = ' class="page is-wide"' if getattr(a, 'page_width', 'text') == 'wide' else ' class="page"'
    download_controls = '' if a.no_download else download_button()
    return normalize_links(f'''<!doctype html>
<html lang="{esc(a.lang)}" data-tk-report>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
{component_assets()}
<style>
{css}
</style>
</head>
<body>
<div{wide}>
<div class="rp-bar">
<div class="rp-tools" data-tk-report-controls><fieldset class="ht-theme-control" data-ht-theme-control hidden><legend class="ht-visually-hidden">테마</legend><div class="ht-theme-buttons"></div></fieldset>{download_controls}<nav class="toc" aria-label="{esc(a.toc_label)}"><details><summary data-tk-ui="button" data-tk-variant="icon" aria-label="{esc(a.toc_label)}"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" focusable="false"><path d="M1 3h12M1 7h12M1 11h12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg></summary><ol>{toc}</ol></details></nav>
</div>
</div>
<header id="top"><h1>{esc(title)}</h1>{meta}</header>
<main>
{chr(10).join(h for _, _, h in secs)}
</main>
</div>
<script>
{js}
</script>
<!-- tk-writing:shared-theme -->
{theme_assets()}</body>
</html>
''')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('manuscript'); ap.add_argument('output')
    ap.add_argument('--figures')
    ap.add_argument('--css', default=asset('page.css'), help='replace the default page.css')
    ap.add_argument('--extra-css', help='append CSS after the base stylesheet')
    ap.add_argument('--js', default=asset('page.js')); ap.add_argument('--lang', default='ko')
    ap.add_argument('--page-width', choices=('text', 'wide'), default='text')
    ap.add_argument('--toc-label', default='목차'); ap.add_argument('--allow-missing-figures', action='store_true')
    ap.add_argument('--no-download', action='store_true', help='omit download button/status and export payload in report delivery')
    a = ap.parse_args()
    Ctx.figures = Path(a.figures) if a.figures else None
    Ctx.missing_ok = a.allow_missing_figures
    try:
        out = build(Path(a.manuscript).read_text(encoding='utf-8'), a)
        destination = Path(a.output)
        if destination.is_symlink():
            raise ValueError('output must not be a symlink')
        # All parsing finishes before replacing an existing output.
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=destination.parent,
                                         prefix='.report-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(out)
        try:
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
    except (ValueError, OSError) as error:
        ap.exit(1, str(error) + '\n')
    print('wrote', a.output, len(out.encode('utf-8')), 'bytes')


if __name__ == '__main__':
    main()
