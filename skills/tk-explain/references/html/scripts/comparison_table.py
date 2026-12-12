"""Static comparison table assets and ten-band metric ranking."""

from pathlib import Path


ASSETS = Path(__file__).resolve().parent.parent / "assets"
HUES = (145, 130, 111, 89, 69, 53, 42, 31, 17, 4)
LEGACY_PALETTE = (
    '<style>.tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 82% 24%);font-weight:700}'
    'html[data-theme=dark] .tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 92% 72%)}'
    '@media(prefers-color-scheme:dark){html:not([data-theme=light]) '
    '.tk-ot-rank[data-band]{color:hsl(var(--tk-ot-hue) 92% 72%)}}</style>'
)
TABLE_STYLE = LEGACY_PALETTE + "<style>" + (ASSETS / "comparison-table.css").read_text(encoding="utf-8") + "</style>"


def rank_bands(values, *, higher_is_better=False):
    """Map distinct measurements from best (0) to worst (9)."""
    levels = sorted({value for value in values if value is not None}, reverse=higher_is_better)
    if len(levels) < 2:
        return {}
    return {value: round(index * (len(HUES) - 1) / (len(levels) - 1))
            for index, value in enumerate(levels)}


def colored(tag, label, band):
    """Wrap already escaped or trusted markup in a rank-colored element."""
    attributes = (f' class="tk-ot-rank" data-band="{band}" style="--tk-ot-hue:{HUES[band]}"'
                  if band is not None else "")
    return f"<{tag}{attributes}>{label}</{tag}>"


def sorting_script():
    script = (ASSETS / "comparison-table.js").read_text(encoding="utf-8")
    if "</script" in script.lower():
        raise ValueError("invalid comparison table script")
    return "<script>" + script + "</script>"
