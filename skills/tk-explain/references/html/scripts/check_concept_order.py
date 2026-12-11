#!/usr/bin/env python3
"""Check explicit concept definitions against the report's reading order."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from build_page import split_blocks


class FigureText(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.parts = []
        self.ignored = []
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in {'style', 'script', 'template'}:
            self.ignored.append(tag)
        if not self.ignored:
            self.parts.extend(value for key, value in attrs if key in {'alt', 'aria-label'} and value)

    def handle_endtag(self, tag):
        if self.ignored and self.ignored[-1] == tag:
            self.ignored.pop()

    def handle_data(self, data):
        if not self.ignored:
            self.parts.append(data)


def reading_blocks(blocks, figures, section='', folded=False):
    inside_fold = folded
    for kind, content in blocks:
        if kind == 'h2':
            label = re.sub(r'\s+\{#[^{}]+\}$', '', content)
            inside_fold = folded or label.endswith(' ~~')
            section = re.sub(r'\s+~~?$', '', label)
        if kind in {'h2', 'h3', 'h4'}:
            yield section, section if kind == 'h2' else content, False
        elif kind in {'details', 'decision', 'note'}:
            if kind == 'details':
                summary, _, content = content.partition('\n')
                yield section, summary, False
            yield from reading_blocks(split_blocks(content), figures, section, inside_fold or kind == 'details')
        elif match := re.fullmatch(r'\[\[figure(?:-wide)?:([\w-]+)\]\]', content):
            markup = (figures / (match[1] + '.html')).read_text(encoding='utf-8')
            yield section, ' '.join(FigureText(markup).parts), not inside_fold
        else:
            yield section, content, not inside_fold


def check(manuscript, figures, concepts):
    if not isinstance(concepts, list) or not concepts:
        raise ValueError("concepts must be a nonempty list")
    blocks = list(reading_blocks(split_blocks(manuscript.partition('\n')[2]), figures))
    problems = []
    for spec in concepts:
        name, use, definition = (spec[key] for key in ('name', 'use', 'definition'))
        if any(not isinstance(value, str) or not value.strip() for value in (name, use, definition)):
            raise ValueError("name, use and definition must be nonempty strings")
        use, definition = re.compile(use), re.compile(definition)
        first_use, first_definition = None, None
        for index, (section, content, can_define) in enumerate(blocks):
            if section != '요약' and first_use is None and (match := use.search(content)):
                first_use = (index, match.start(), section)
            if section != '요약' and can_define and first_definition is None and (match := definition.search(content)):
                first_definition = (index, match.start(), section)
        if first_use and (first_definition is None or first_use[:2] < first_definition[:2]):
            location = first_definition[2] if first_definition else '펼친 본문에 없음'
            problems.append(f'{name}: 첫 사용은 {first_use[2]}, 정의는 {location}')
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manuscript', type=Path)
    parser.add_argument('concepts', type=Path)
    parser.add_argument('--figures', type=Path)
    args = parser.parse_args()
    try:
        problems = check(args.manuscript.read_text(encoding='utf-8'),
                         args.figures or args.manuscript.parent / 'figures',
                         json.loads(args.concepts.read_text(encoding='utf-8')))
    except (OSError, ValueError, TypeError, KeyError, re.error) as error:
        parser.exit(2, str(error) + '\n')
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
