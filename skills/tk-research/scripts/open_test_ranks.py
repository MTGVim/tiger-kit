#!/usr/bin/env python3
"""Render and verify ranking figures for an open-test gallery."""

import argparse
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy


WRITING = Path(__file__).resolve().parents[2] / "tk-explain/references/html"
TABLE = runpy.run_path(str(WRITING / "scripts/comparison_table.py"))
HUES = TABLE["HUES"]
PALETTE = TABLE["TABLE_STYLE"]
LEGACY_PALETTE = TABLE["LEGACY_PALETTE"]
colored = TABLE["colored"]
rank_bands = TABLE["rank_bands"]


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("labels, units and reasons must be nonempty strings")
    return escape(" ".join(value.split()))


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


def ranking_figure(groups, *, shared_table=True):
    if not isinstance(groups, list) or not groups:
        raise ValueError("provide a nonempty list of comparison groups")
    seen = set()
    sections = []
    llm_label = runpy.run_path(str(WRITING / "scripts/html_controls.py"))["llm_label"]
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
        production = group.get("llm_by_label", {})
        if not isinstance(production, dict) or not production.keys() <= values.keys():
            raise ValueError("llm_by_label must map measured labels to LLM metadata")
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
            llm = llm_label({"llm": production[label]}) if label in production else ""
            provenance = f"<div>{llm}</div>" if llm else ""
            rows.append(f'<tr><th scope="row">{text(label)}{provenance}</th>{number}</tr>')
        table = f'<table><caption>{title} ({unit})</caption><tbody>{"".join(rows)}</tbody></table>'
        if shared_table:
            table = f'<div data-tk-comparison-table>{table}</div>'
        sections.append(table + legend)
    palette = PALETTE if shared_table else LEGACY_PALETTE
    return palette + '<div data-tk-open-test-ranks>' + ''.join(sections) + '</div>'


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
    visible = placement.visible_figures
    if page.count(figure) == 1 and visible == [expected]:
        return
    problem = "the final HTML must contain the intact comparison figure in its active body: "
    if not visible:
        raise ValueError(problem + "no visible figure (missing, or inside hidden, template or closed details)")
    if len(visible) > 1:
        lines = ", ".join(str(line) for line, _ in visible)
        raise ValueError(problem + f"{len(visible)} visible figures at lines {lines}; put them in one input JSON")
    if figure in page:
        raise ValueError(problem + f"{page.count(figure)} copies of the figure, or the visible one is not the generated one")
    line, column = visible[0]
    shown = page[sum(len(row) + 1 for row in page.split("\n")[:line - 1]) + column:]
    body = figure[prefix_length:]
    at = next((i for i, (a, b) in enumerate(zip(shown, body)) if a != b), min(len(shown), len(body)))
    if at == len(body):
        raise ValueError(problem + "the style block before the figure was changed")
    value = shown.rfind('"', 0, at) + 1
    if shown.startswith(("data:", "#tk-media-"), value) and not body.startswith("data:", value):
        raise ValueError(problem + "media are already embedded; check the page before deliver_page.py")
    start = max(0, at - 40)
    raise ValueError(problem + f"it differs from the input JSON; expected {body[start:at + 40]!r}, found {shown[start:at + 40]!r}")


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
            try:
                check_figure(page, figure, "data-tk-open-test-ranks", len(PALETTE))
            except ValueError:
                legacy = ranking_figure(groups, shared_table=False)
                if legacy not in page and '<div data-tk-comparison-table>' in page:
                    raise
                check_figure(page, legacy, "data-tk-open-test-ranks", len(LEGACY_PALETTE))
            print("Open-test rank markup: PASS")
        else:
            print(figure)
    except KeyError as error:
        parser.exit(2, f"missing required field: {error}\n")
    except (OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
