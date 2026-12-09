#!/usr/bin/env python3
"""Render and verify ranking figures for an open-test gallery."""

import argparse
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path


HUES = (145, 130, 111, 89, 69, 53, 42, 31, 17, 4)
PALETTE = (
    '<style>.tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 82% 24%);font-weight:700}'
    'html[data-theme=dark] .tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 92% 72%)}'
    '@media(prefers-color-scheme:dark){html:not([data-theme=light]) '
    '.tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 92% 72%)}}</style>'
)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("labels, units and reasons must be nonempty strings")
    return escape(" ".join(value.split()))


def colored(tag, label, band):
    attributes = (f' class="tk-ot-rank" data-band="{band}" style="--tk-ot-hue:{HUES[band]}"'
                  if band is not None else "")
    return f'<{tag}{attributes}>{label}</{tag}>'


def rank_bands(values):
    levels = sorted(set(values))
    if len(levels) < 2:
        return {}
    return {value: round(index * (len(HUES) - 1) / (len(levels) - 1))
            for index, value in enumerate(levels)}


def token_count(number):
    value = Decimal(number)
    for divisor, suffix in ((1_000_000, "M"), (1_000, "k")):
        if value >= divisor:
            rounded = (value / divisor).quantize(Decimal("0.01" if suffix == "M" else "0.1"),
                                                 rounding=ROUND_HALF_UP)
            if suffix == "k" and rounded >= 1000:
                return "1M"
            return f'{format(rounded.normalize(), "f")}{suffix}'
    return format(value.normalize(), "f")


def ranking_figure(groups):
    if not isinstance(groups, list) or not groups:
        raise ValueError("provide a nonempty list of comparison groups")
    seen = set()
    sections = []
    for group in groups:
        title = text(group["title"])
        if title in seen:
            raise ValueError("group titles must be unique")
        seen.add(title)
        reason = group.get("reason")
        if "values" not in group:
            sections.append(f'<p><strong>{title}</strong> · {text(reason)}</p>')
            continue
        unit = text(group["unit"])
        values = group["values"]
        if not isinstance(values, dict) or not values:
            raise ValueError("a group needs values or a reason")
        for label, value in values.items():
            text(label)
            if (type(value) not in (int, Decimal) or
                    not Decimal(value).is_finite() or value < 0):
                raise ValueError("values must be finite and nonnegative; give a reason for an ineligible group")

        bands = rank_bands(values.values()) if reason is None else {}
        legend = (
            f'<p>{colored("span", "낮음", 0)} → {colored("span", "높음", len(HUES) - 1)}</p>'
            if bands else '<p>측정값이 같아 중립색으로 표시합니다.</p>'
        )
        if reason is not None:
            legend = f'<p>{text(reason)}</p>'
        rows = []
        for label, value in sorted(values.items(), key=lambda row: row[1]):
            shown = token_count(value) if unit in {"토큰", "tokens"} else f'{Decimal(value):f} {unit}'
            number = colored('td', shown, bands.get(value))
            rows.append(f'<tr><th scope="row">{text(label)}</th>{number}</tr>')
        sections.append(f'<table><caption>{title} ({unit})</caption><tbody>{"".join(rows)}</tbody></table>{legend}')
    return PALETTE + '<div data-tk-open-test-ranks>' + ''.join(sections) + '</div>'


class RankingPlacement(HTMLParser):
    """Ignore comments and inert HTML when locating the figure in the body."""

    def __init__(self, marker="data-tk-open-test-ranks"):
        super().__init__()
        self.marker = marker
        self.stack = []
        self.visible_figures = []

    def handle_starttag(self, tag, attrs):
        if tag in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
                   "param", "source", "track", "wbr"}:
            return
        fields = dict(attrs)
        hidden = (tag in {"template", "noscript"} or "hidden" in fields or "inert" in fields or
                  (tag == "details" and "open" not in fields))
        if (self.marker in fields and not hidden and
                any(parent == "body" for parent, _ in self.stack) and
                not any(blocked for _, blocked in self.stack)):
            self.visible_figures.append(self.getpos())
        self.stack.append((tag, hidden))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break


def check_figure(page, figure, marker, prefix_length):
    placement = RankingPlacement(marker)
    placement.feed(page)
    placement.close()
    prefix = page[:page.find(figure) + prefix_length]
    expected = (prefix.count('\n') + 1, len(prefix.rsplit('\n', 1)[-1]))
    if page.count(figure) != 1 or placement.visible_figures != [expected]:
        raise ValueError("the final HTML must contain the intact comparison figure in its active body")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="JSON list of reviewed comparison groups")
    parser.add_argument("--check", type=Path, help="verify an assembled final HTML instead of rendering")
    args = parser.parse_args()
    try:
        groups = json.loads(args.groups.read_text(encoding="utf-8"), parse_float=Decimal, parse_constant=Decimal)
        figure = ranking_figure(groups)
        if args.check:
            page = args.check.read_text(encoding="utf-8")
            check_figure(page, figure, "data-tk-open-test-ranks", len(PALETTE))
            print("Open-test rank markup: PASS")
        else:
            print(figure)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
