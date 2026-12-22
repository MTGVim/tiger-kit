#!/usr/bin/env python3
"""Build or check the compact metrics and media figure for an open comparison."""

import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from html import unescape
import json
from pathlib import Path, PurePosixPath
import re
import runpy

from open_test_ranks import LEGACY_PALETTE, PALETTE, check_figure, colored, rank_bands, text, token_count


MARKER = "data-tk-open-comparison"
METRICS = {"time": "제작 시간", "cost": "모델 비용", "tokens": "캐시 제외 토큰"}
SORT_LABELS = {"time": "빠른 순", "cost": "낮은 비용순", "tokens": "적은 토큰순"}
GALLERY_STYLE = """<style>
html:has([data-tk-gallery]){
  --tk-oc-canvas:var(--tk-canvas);
  --tk-oc-surface:var(--tk-paper);
  --tk-oc-edge:var(--tk-line);
  --tk-oc-quiet:var(--tk-selected);
  --tk-oc-accent:var(--tk-accent);
  background:var(--tk-oc-canvas)
}
html:has([data-tk-gallery]) body{background:var(--tk-oc-canvas)}
[data-tk-open-comparison]>[data-tk-result-actions]{margin-block-end:16px}
.tk-oc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:16px}
.tk-oc-card{min-width:0;border:1px solid var(--tk-oc-edge);border-radius:16px;padding:16px;scroll-margin-top:18px;background:var(--tk-oc-surface);transition:border-color .18s ease,box-shadow .18s ease}
.tk-oc-card:has(mark){border-top:3px solid var(--tk-oc-accent);padding-top:14px}
@media(hover:hover){.tk-oc-card:hover{border-color:var(--tk-oc-accent);box-shadow:0 10px 24px #0f172a14}}
@media(prefers-reduced-motion:reduce){.tk-oc-card{transition:none}}
.tk-oc-card:is(:target,:focus){outline:2px solid var(--tk-accent);outline-offset:3px}
.tk-oc-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px}
.tk-oc-head p,.tk-oc-head h3,.tk-oc-metrics dd,.tk-oc-metrics dt{margin:0}
.tk-oc-head p,.tk-oc-metrics dt{color:var(--muted);font-size:.82rem}
.tk-oc-head mark{margin-inline-start:.5em;padding:2px .55em;border-radius:7px;background:var(--tk-oc-quiet);color:var(--tk-oc-accent);font-weight:730}
.tk-oc-download{display:grid;place-items:center;min-width:44px;min-height:44px;flex:none}
.tk-oc-card img{display:block;max-width:100%;height:auto}
.tk-oc-preview{margin:0}.tk-oc-preview figcaption{font-size:.82rem;color:var(--muted)}
.tk-oc-metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,85px),1fr));gap:8px;margin:12px 0}
.tk-oc-metrics>div{border-inline-start:2px solid var(--tk-oc-edge);padding-inline-start:8px}
.tk-oc-metrics dd{overflow-wrap:anywhere;font-size:.94rem;font-weight:720;font-variant-numeric:tabular-nums}
.tk-oc-card summary{cursor:pointer;min-height:32px}
.tk-oc-card details p,.tk-oc-legend{font-size:.9rem}
.tk-oc-legend{margin-block:0 12px}
.tk-oc-tools{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin:0 0 12px}
.tk-oc-sort{display:flex;gap:4px;flex-wrap:wrap}
.tk-oc-summary{margin:0 0 24px;max-width:100%;overflow-x:auto}
.tk-oc-summary[data-wide] table{min-width:var(--tk-oc-table-width)}
.tk-oc-summary table{width:100%;table-layout:fixed;border:1px solid var(--tk-line);border-radius:14px;border-collapse:separate;border-spacing:0;background:var(--tk-canvas);font-variant-numeric:tabular-nums;font-size:.9rem}
.tk-oc-summary caption{text-align:start;padding-block:4px 12px;color:var(--tk-ink)}
.tk-oc-summary caption strong{display:block;font-size:1.125rem;font-weight:750;line-height:1.3}
.tk-oc-summary caption span{display:block;margin-block-start:3px;color:var(--tk-muted);font-size:.8rem}
.tk-oc-summary :is(th,td){padding:.9rem clamp(.4rem,1.8vw,1.15rem);vertical-align:middle;word-break:keep-all;overflow-wrap:anywhere}
.tk-oc-summary thead th{padding-block:.68rem;background:var(--tk-oc-surface);color:var(--tk-muted);font-size:.78rem;font-weight:650}
.tk-oc-summary thead th:first-child{border-start-start-radius:13px}
.tk-oc-summary thead th:last-child{border-start-end-radius:13px}
.tk-oc-summary tbody tr:last-child > *{border-bottom:0}
.tk-oc-summary tbody tr:last-child > :first-child{border-end-start-radius:13px}
.tk-oc-summary tbody tr:last-child > :last-child{border-end-end-radius:13px}
.tk-oc-summary tbody tr:hover,.tk-oc-summary tbody tr:focus-within{background:var(--tk-oc-surface)}
.tk-oc-summary th:first-child{width:32%;text-align:start}
.tk-oc-summary th.tk-oc-rank-col{width:16%}
.tk-oc-summary :is(.tk-oc-rank-col,.tk-oc-result-rank){text-align:center}
.tk-oc-summary thead th:not(:first-child,.tk-oc-rank-col),.tk-oc-summary td:not(.tk-oc-result-rank){text-align:end}
.tk-oc-summary th[scope="row"] a{display:inline-flex;align-items:center;gap:.35rem;color:var(--tk-ink);text-decoration:none;text-underline-offset:4px}
.tk-oc-summary th[scope="row"] a:hover{color:var(--tk-accent);text-decoration:underline}
.tk-oc-summary th[scope="row"] svg{flex:none;width:12px;height:12px;color:var(--tk-muted)}
.tk-oc-summary td strong{display:block;color:inherit;font-size:1.04em;font-weight:725;line-height:1.35}
.tk-oc-summary td small{display:block;margin-block-start:.25rem;color:var(--tk-muted);font-size:.75rem;line-height:1.2}
.tk-oc-summary td.tk-oc-result-rank{color:var(--tk-muted)}
.tk-oc-summary td.tk-oc-result-rank[data-ranked] span{display:inline-block;padding:.12em .45em;border-radius:6px;background:var(--tk-oc-quiet);color:var(--tk-accent);font-size:.78rem;font-weight:720}
@media(max-width:410px){.tk-oc-summary table{font-size:.8rem}.tk-oc-summary :is(th,td){padding-inline:.35rem}.tk-oc-summary th[scope="row"] svg{width:10px;height:10px}}
</style>"""
CSS = PALETTE + GALLERY_STYLE
LEGACY_CSS = LEGACY_PALETTE + GALLERY_STYLE
WRITING = Path(__file__).resolve().parents[2] / "tk-explain/references/html"


def media_path(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._/-]+", value):
        raise ValueError("media paths must be local, safe relative paths")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {".", "..", ""} for part in value.split("/")):
        raise ValueError("media paths must be local, safe relative paths")
    return value


def make_media(media, name, download):
    if media is None:
        return "", ""
    kind = media["kind"]
    src = media_path(media["src"])
    label = text(name)
    caption = media.get("caption")
    if kind == "image":
        alt = text(media.get("alt", name))
        image = f'<img src="{src}" loading="lazy" alt="{alt}">'
        if caption is not None:
            image = f'<figure class="tk-oc-preview">{image}<figcaption>{text(caption)}</figcaption></figure>'
        return image, ""
    if kind not in {"video", "audio"}:
        raise ValueError("unsupported media kind")
    poster = media.get("poster")
    poster_attr = ""
    if poster is not None:
        if kind != "video":
            raise ValueError("only videos have posters")
        if not re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/]+=*", poster):
            poster = media_path(poster)
        poster_attr = f' poster="{poster}"'
    player = f'<{kind} data-media-src="{src}"{poster_attr} preload="none" playsinline aria-label="{label}"></{kind}>'
    if caption is not None:
        player = f'<figure class="tk-oc-preview">{player}<figcaption>{text(caption)}</figcaption></figure>'
    link = download(src, PurePosixPath(src).name, name + " 다운로드", 'class="tk-oc-download" data-media-download')
    return player, link


def elapsed(value):
    value = Decimal(value)
    if 0 < value < 1:
        return f'{format(value.normalize(), "f")}초'
    minutes, seconds = divmod(value.quantize(1, rounding=ROUND_HALF_UP), 60)
    return f'{minutes}분 {seconds}초' if minutes else f'{seconds}초'


def metric_values(candidates, groups, metrics, default_control):
    assignments = {}
    legends = []
    sorts = []
    for group in groups:
        title = text(group["title"])
        metric = group["metric"]
        if metric not in metrics:
            raise ValueError("a group refers to a metric that is not displayed")
        unit = text(group["unit"])
        values = group["values"]
        if not isinstance(values, dict) or not values:
            raise ValueError("a comparison group needs candidate values")
        for identifier, value in values.items():
            if identifier not in candidates or (identifier, metric) in assignments:
                raise ValueError("candidate metrics must belong to only one group")
            if (type(value) not in (int, Decimal) or
                    not Decimal(value).is_finite() or value < 0):
                raise ValueError("comparison values must be finite and nonnegative")
            assignments[identifier, metric] = None
        control = group.get("control", default_control)
        if "control" in group and control is not None and control not in values:
            raise ValueError("a control must have a value in the same comparison group")
        baseline = values.get(control)
        reason = group.get("reason")
        bands = {} if reason else rank_bands(values.values())
        if bands:
            label = SORT_LABELS.get(metric, f"{metrics[metric]} 오름차순")
            sorts.append((metric, f"{label} · {title}", sorted(values, key=values.get)))
        shades = (f' · {colored("span", "낮음", 0)} → {colored("span", "높음", 9)}'
                  if bands else f" · {text(reason)}" if reason else " · 동률")
        legends.append(f'<p class="tk-oc-legend"><strong>{title}</strong> ({unit}){shades}</p>')
        for identifier, value in values.items():
            ratio = Decimal(value) / Decimal(baseline) if baseline and not reason else None
            assignments[identifier, metric] = (bands.get(value), title, unit, value, ratio)
    return assignments, "".join(legends), sorts


def figure(data, *, shared_table=True):
    rows = data["candidates"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("at least one candidate is required")
    identifiers = [row["id"] for row in rows]
    if (any(not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", value) for value in identifiers)
            or len(set(identifiers)) != len(rows)):
        raise ValueError("candidate IDs must be unique slugs")
    baseline = data.get("baseline")
    if baseline is not None and baseline not in identifiers:
        raise ValueError("baseline must identify a candidate")
    ranks = {row["id"]: row["rank"] for row in rows if row.get("rank") is not None}
    if any(type(rank) is not int or rank < 1 for rank in ranks.values()):
        raise ValueError("custom ranks must be positive integers")
    selected = data.get("metrics", list(METRICS))
    if isinstance(selected, dict) and selected and all(re.fullmatch(r"[a-z][a-z0-9-]*", key) for key in selected):
        metrics = {metric: text(label) for metric, label in selected.items()}
    elif (isinstance(selected, list) and selected and
          all(isinstance(metric, str) and metric in METRICS for metric in selected)
          and len(set(selected)) == len(selected)):
        metrics = {metric: METRICS[metric] for metric in selected}
    else:
        raise ValueError("metrics must be a list of built-in IDs or an ID-to-label object")
    rank_counts = Counter(ranks.values())
    assignments, legend, sorts = metric_values(set(identifiers), data.get("groups", []), metrics, baseline)
    grouped_metrics = {metric for _, metric in assignments}
    measures = {metric: {} for metric in metrics}
    measured_bands = {}
    for row in rows:
        for metric, number in row.get("measured", {}).items():
            if (metric not in metrics or type(number) not in (int, Decimal)
                    or not Decimal(number).is_finite() or number < 0):
                raise ValueError("measured values must be finite nonnegative numbers for a known metric")
            measures[metric][row["id"]] = Decimal(number)
    for metric, numbers in measures.items():
        measured_bands[metric] = {} if metric in grouped_metrics else rank_bands(numbers.values())
        if measured_bands[metric]:
            label = SORT_LABELS.get(metric, f"{metrics[metric]} 오름차순")
            sorts = [(key, title, order) for key, title, order in sorts if key != metric]
            sorts.append((metric, label, sorted(numbers, key=numbers.get)))
    if any(measured_bands.values()) and not legend:
        legend = ('<p class="tk-oc-legend">값별 색상 · '
                  f'{colored("span", "낮음", 0)} → {colored("span", "높음", 9)}</p>')
    if ranks:
        sorts.insert(0, ("rank", "결과 순위", sorted(ranks, key=ranks.get)))
    html_controls = runpy.run_path(str(WRITING/"scripts/html_controls.py"))
    download = html_controls["video_download"]
    cards = []
    summary = []
    results = []
    has_joint_video = False
    jump_icon = ('<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" '
                 'stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3v10m-4-4 4 4 4-4"/></svg>')
    for row in rows:
        identifier = row["id"]
        media = row.get("media")
        display_name = row["name"]
        if media and "competed_in" in media:
            divisions = media["competed_in"]
            if (media.get("kind") != "video" or not isinstance(divisions, list)
                    or any(d not in ("2D", "3D") for d in divisions)):
                raise ValueError("video competed_in must list successful 2D or 3D entries")
            if set(divisions) == {"2D", "3D"}:
                has_joint_video = True
                if "🔁" not in display_name:
                    display_name = "🔁 " + display_name
        name = text(display_name)
        rank = ranks.get(identifier)
        rank_text = (f"공동 {rank}위" if rank_counts[rank] > 1 else f"{rank}위") if rank is not None else None
        badge_text = row.get("badge") or rank_text
        badge = f'<mark>{text(badge_text)}</mark>' if badge_text else ""
        player, link = make_media(media, display_name, download)
        caption = text(row.get("label", identifier))
        llm = html_controls["llm_label"](row)
        provenance = f'<p>{llm}</p>' if llm else ""
        values = row.get("metrics", {})
        cells = []
        result_metrics = {}
        table_cells = []
        for metric, title in metrics.items():
            value = values.get(metric)
            grouped = assignments.get((identifier, metric))
            band = ratio = None
            if grouped:
                band, group_label, unit, number, ratio = grouped
                if metric == "time" and unit == "초":
                    shown = elapsed(number)
                    if isinstance(value, str) and value.startswith("약"):
                        shown = "약 " + shown
                elif unit in {"토큰", "개", "tokens"} and metric.endswith("tokens"):
                    shown = token_count(number)
                else:
                    amount = format(number, "f") if isinstance(number, Decimal) else str(number)
                    shown = f'{amount} {unit}'
                datum = f'<dd title="{group_label}">{colored("span", shown, band)}</dd>'
            else:
                shown = text(value) if value is not None else "미산정"
                number = measures[metric].get(identifier)
                if metric == "time" and value is None and number is not None:
                    shown = elapsed(number)
                elif metric == "time":
                    shown = re.sub(r'(\d+(?:\.\d+)?)\s*초', lambda m: elapsed(m[1]), shown, count=1)
                if metric.endswith("tokens") and number is not None:
                    shown = token_count(number)
                elif metric.endswith("tokens") and value is not None:
                    match = re.fullmatch(r"([\d,]+)\s*(?:개|토큰)?", value.strip())
                    if match:
                        shown = token_count(match[1].replace(",", ""))
                elif metric != "time" and value is None and number is not None:
                    shown = format(number, "f")
                band = measured_bands[metric].get(number)
                datum = f'<dd>{colored("span", shown, band)}</dd>'
            result_metrics[metric] = unescape(shown)
            cells.append(f'<div><dt>{title}</dt>{datum}</div>')
            if metric not in grouped_metrics:
                numbers = measures[metric]
                control_value = numbers.get(baseline)
                if control_value and identifier in numbers:
                    ratio = numbers[identifier] / control_value
            ratio_html = f'<small aria-label="대조군 대비 {ratio:.1f}배">×{ratio:.1f}</small>' if ratio is not None else ""
            table_cells.append(colored("td", f"<strong>{shown}</strong>" + ratio_html, band))
        result = {"id": identifier, "name": row["name"], "rank": rank, "metrics": result_metrics}
        if llm:
            result["llm"] = row["llm"]
        results.append(result)
        rank_cell = ""
        if ranks:
            if rank is None:
                rank_cell = '<td class="tk-oc-result-rank" aria-label="순위 없음">—</td>'
            else:
                rank_cell = f'<td class="tk-oc-result-rank" data-ranked><span>{rank_text}</span></td>'
        summary.append(f'<tr data-candidate="{identifier}"><th scope="row"><a href="#{identifier}">{name}{jump_icon}</a>{provenance}</th>{rank_cell}{"".join(table_cells)}</tr>')
        notes = row.get("notes", [])
        detail = ("<details><summary>제작 기록</summary>" +
                  "".join(f'<p>{text(note)}</p>' for note in notes) + "</details>") if notes else ""
        cards.append(f'''<article id="{identifier}" data-candidate="{identifier}" class="tk-oc-card" data-tk-ui="card"><header class="tk-oc-head"><div>
<p>{caption}{badge}</p><h3>{name}</h3>{provenance}</div>{link}</header>
<dl class="tk-oc-metrics">{"".join(cells)}</dl>{player}{detail}</article>''')
    headers = '<th scope="col" class="tk-oc-rank-col">순위</th>' if ranks else ""
    headers += "".join(f'<th scope="col">{title}</th>' for title in metrics.values())
    ratio_note = f'<span>{text(data["ratio_note"])}</span>' if data.get("ratio_note") else ""
    columns = len(metrics) + bool(ranks)
    wide = (f' data-wide tabindex="0" role="region" aria-label="기법별 지표 비교" style="--tk-oc-table-width:{8 + 5 * columns}rem"'
            if columns > 4 else "")
    shared = " data-tk-comparison-table" if shared_table else ""
    table = (f'<div class="tk-oc-summary"{shared}{wide}><table><caption><strong>기법별 요약</strong>{ratio_note}</caption>'
             f'<thead><tr><th scope="col">기법</th>{headers}</tr></thead>'
             f'<tbody>{"".join(summary)}</tbody></table></div>')
    controls = ""
    behavior = ""
    if sorts:
        buttons = ''.join(f'<button type="button" data-tk-ui="button" data-sort="{index}" aria-pressed="false">{label}</button>'
                          for index, (_, label, _) in enumerate(sorts))
        ranked_filter = ('<button type="button" data-tk-ui="button" data-ranked-only aria-pressed="false">순위 있는 후보만</button>'
                         if ranks else "")
        controls = (f'<div class="tk-oc-tools" data-tk-ui="toolbar"><div class="tk-oc-sort" role="group" aria-label="정렬">'
                    f'<button type="button" data-tk-ui="button" data-sort="" aria-pressed="true">기본 순서</button>'
                    f'{buttons}</div>{ranked_filter}</div>')
        state = {"sorts": [order for _, _, order in sorts], "ranks": list(ranks)}
        script = Path(__file__).with_name("open-comparison.js").read_text(encoding="utf-8")
        behavior = f'<script type="application/json">{json.dumps(state)}</script><script>{script}</script>'
    result = {"metrics": {key: unescape(label) for key, label in metrics.items()},
              "candidates": results, "baseline": baseline}
    actions = html_controls["result_actions"]("comparison-results.json", result)
    if has_joint_video:
        legend += '<p>🔁 표시가 있는 참가자는 2D와 3D 두 부문에 모두 영상을 출품했습니다.</p>'
    style = CSS if shared_table else LEGACY_CSS
    return (style + f'<div {MARKER} data-tk-gallery>{actions}{controls}{legend}{table}'
            f'<div class="tk-oc-grid">{"".join(cards)}</div>{behavior}</div>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--check", type=Path, help="check that final HTML contains the intact gallery")
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"), parse_float=Decimal, parse_constant=Decimal)
        fragment = figure(manifest)
        if args.check:
            page = args.check.read_text(encoding="utf-8")
            try:
                check_figure(page, fragment, MARKER, len(CSS))
            except ValueError:
                legacy = figure(manifest, shared_table=False)
                if legacy not in page and '"tk-oc-summary" data-tk-comparison-table' in page:
                    raise
                check_figure(page, legacy, MARKER, len(LEGACY_CSS))
            print("Open comparison gallery markup: PASS")
        else:
            print(fragment)
    except KeyError as error:
        parser.exit(2, f"missing required field: {error}\n")
    except (OSError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
