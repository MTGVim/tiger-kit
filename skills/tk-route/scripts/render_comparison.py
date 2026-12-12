"""Render a validated, offline model comparison from a dated research snapshot."""

import argparse
from datetime import date, datetime, timedelta
from html import escape
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from urllib.parse import urlsplit


def url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("expected an attributed HTTPS source without credentials")
    return escape(value, quote=True)


def number(value, *, positive=False, upper=None):
    if value is None:
        return value
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("expected a finite nonnegative measurement or null")
    if (positive and value == 0) or (upper is not None and value > upper):
        raise ValueError("measurement is outside its domain")
    return value


def link(title, href):
    return f'<a href="{url(href)}" target="_blank" rel="noopener noreferrer">{escape(title)}</a>'


def money(value):
    return "미측정" if value is None else "$" + format(value, ",.4f").rstrip("0").rstrip(".")


def validate(data):
    timestamp = datetime.fromisoformat(data["collected_at"])
    if timestamp.utcoffset() != timedelta(hours=9):
        raise ValueError("the snapshot must specify a KST acquisition time")
    benchmark = data["benchmark"]
    if any(not isinstance(benchmark[key], str) or benchmark[key].splitlines() != [benchmark[key]]
           or not benchmark[key].strip() for key in ("name", "version")):
        raise ValueError("benchmark name and version must be specified")
    if benchmark["metric"] != "cost_per_task":
        raise ValueError("this template plots benchmark cost per task only")
    providers = {provider["id"]: provider for provider in data["providers"]}
    if set(providers) != {"openai", "anthropic", "google"} or len(data["providers"]) != len(providers):
        raise ValueError("expected one provider record for each of the three providers")
    for provider in providers.values():
        for key in ("bench", "pricing", "hostSource", "effort"):
            url(provider[key])
    keys = set()
    plottable = 0
    for model in data["models"]:
        model_id = model["id"]
        if model_id in keys or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", model_id):
            raise ValueError(f"duplicate or malformed model ID: {model_id}")
        keys.add(model_id)
        if model["provider"] not in providers:
            raise ValueError("unknown model provider")
        if model.get("hostStatus", "unverified") not in {"listed", "not-listed", "unverified"}:
            raise ValueError(f"unexpected host status: {model_id}")
        input_rate, output_rate = model["pricing"]
        number(input_rate)
        number(output_rate)
        efforts = set()
        if not model["rows"]:
            raise ValueError("models with no verified data belong in coverage notes")
        for row in model["rows"]:
            effort = row["effort"]
            if effort in efforts or not re.fullmatch(r"[a-z][a-z0-9-]*", effort):
                raise ValueError(f"duplicate or malformed effort: {model_id}/{effort}")
            efforts.add(effort)
            number(row["score"], upper=100)
            number(row["cost"], positive=True)
            number(row["minutes"], positive=True)
            if row["score"] is not None and row["cost"] is not None:
                plottable += 1
            if "measuredOn" in row:
                measured_on = row["measuredOn"]
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", measured_on):
                    raise ValueError(f"expected an ISO calendar measurement date: {model_id}/{effort}")
                measurement = date.fromisoformat(measured_on)
                if measurement > timestamp.date():
                    raise ValueError(f"measurement after snapshot date: {model_id}/{effort}")
            for field in ("source", "personalUnavailableSource"):
                if field in row:
                    url(row[field])
    if not plottable:
        raise ValueError("no measured cost and score pairs to plot")
    return timestamp, providers


def prepare(data, template, table_assets):
    timestamp, providers = validate(data)
    excluded = []
    visible_models = []
    for model in data["models"]:
        visible_rows = []
        for row in model["rows"]:
            if "personalUnavailableSource" not in row:
                visible_rows.append(row)
                continue
            excluded.append({
                "text": f'확인한 {providers[model["provider"]]["host"]} 구독 선택 목록에서 제외 · {model["name"]} · {row["effort"]}',
                "url": row["personalUnavailableSource"],
            })
        if visible_rows:
            visible_models.append({**model, "rows": visible_rows})
    if not any(row["score"] is not None and row["cost"] is not None
               for model in visible_models for row in model["rows"]):
        raise ValueError("no measured cost and score pairs after personal subscription exclusions")
    data = {**data, "models": visible_models}
    rows = [(model, row) for model in data["models"] for row in model["rows"] if row["effort"] == "high"]
    rows.sort(key=lambda item: (item[1]["score"] is None, -(item[1]["score"] or 0), item[0]["name"]))
    ranked = table_assets["rank_bands"]
    colored = table_assets["colored"]
    bands = (
        ranked((row["score"] for _, row in rows), higher_is_better=True),
        ranked(row["cost"] for _, row in rows),
        ranked(row["minutes"] for _, row in rows),
        ranked(model["pricing"][0] for model, _ in rows),
        ranked(model["pricing"][1] for model, _ in rows),
    )
    table = []
    for model, row in rows:
        provider = providers[model["provider"]]
        input_rate, output_rate = model["pricing"]
        fields = {"model": model["id"], "name": model["name"], "score": row["score"], "cost": row["cost"],
                  "minutes": row["minutes"], "input": input_rate, "output": output_rate}
        attributes = " ".join(f'data-{key}="{escape(str(value) if value is not None else "", quote=True)}"'
                              for key, value in fields.items())
        label = link(model["name"], row.get("source", provider["bench"]))
        company = escape(provider["name"])
        values = (row["score"], row["cost"], row["minutes"], input_rate, output_rate)
        displayed = (row["score"], money(row["cost"]), None if row["minutes"] is None else f'{row["minutes"]}분',
                     money(input_rate), money(output_rate))
        cells = "".join(colored("td", escape("미측정" if label is None else str(label)), levels.get(value))
                        for value, label, levels in zip(values, displayed, bands))
        table.append(f'<tr {attributes}><th scope="row">{label}<span class="model-company">{company}</span></th>{cells}</tr>')
    sources = []
    for provider in providers.values():
        links = [link("벤치마크", provider["bench"]), link("API 요금", provider["pricing"]),
                 link("API effort", provider["effort"]), link(provider["host"] + " 모델 목록", provider["hostSource"])]
        sources.append(f'<li><strong>{escape(provider["name"])}</strong> · {" · ".join(links)}</li>')

    encoded_data = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    for character in "<>&\u2028\u2029":
        encoded_data = encoded_data.replace(character, f"\\u{ord(character):04x}")
    unplotted_dates = [
        {"text": f'{model["name"]} · {row["effort"]} · 측정일 {row["measuredOn"]}',
         "url": row.get("source", providers[model["provider"]]["bench"])}
        for model in data["models"] for row in model["rows"]
        if "measuredOn" in row and (row["score"] is None or row["cost"] is None)
    ]
    host_statuses = {"listed": "공식 목록에서 확인", "not-listed": "공식 목록에 없음"}
    host_notes = []
    for model in data["models"]:
        status = host_statuses.get(model.get("hostStatus"))
        if status:
            provider = providers[model["provider"]]
            host_notes.append({
                "text": f'{model["name"]} · {provider["host"]} {status}',
                "url": provider["hostSource"],
            })
    date_note = ("좌표가 있는 행의 측정일은 점 상세에, 좌표가 없는 행의 측정일은 위 목록에 표시합니다."
                 if unplotted_dates else "확인한 행별 측정일은 점 상세에 표시합니다.")
    replacements = {
        "VERSION": escape(data["benchmark"]["name"] + " v" + data["benchmark"]["version"]),
        "BENCH_URL": url(data["benchmark"]["source"]),
        "HIGH_ROWS": "\n".join(table),
        "TABLE_STYLE": table_assets["TABLE_STYLE"],
        "TABLE_SCRIPT": table_assets["sorting_script"](),
        "TABLE_SCALE": colored("span", "좋음", 0) + " → " + colored("span", "나쁨", 9),
        "SOURCES": "\n".join(sources),
        "COVERAGE": "\n".join(f'<li>{link(item["text"], item["url"])}</li>'
                              for item in data["coverage"] + excluded + host_notes + unplotted_dates),
        "DATE_NOTE": date_note,
        "DATA": encoded_data,
    }
    tags = re.findall(r"@@([A-Z_]+)@@", template)
    if set(tags) != replacements.keys():
        raise ValueError("the template placeholder set changed")
    content = re.sub(r"@@([A-Z_]+)@@", lambda match: replacements[match[1]], template)
    parts = re.split(r"(?m)^<!-- fragment:([a-z.-]+) -->\n", content)
    files = dict(zip(parts[1::2], parts[2::2]))
    if len(parts) != 9 or parts[0].strip() or set(files) != {"comparison.css", "scatter.html", "high-table.html", "sources.html"}:
        raise ValueError("unexpected comparison template fragments")
    title = "Model Intelligence × Cost — " + timestamp.strftime("%Y-%m-%d %H:%M KST")
    version = data["benchmark"]["name"] + " v" + data["benchmark"]["version"]
    measured_providers = {model["provider"] for model in data["models"]
                          if any(row["score"] is not None and row["cost"] is not None for row in model["rows"])}
    manuscript = (
        f"# {title}\n\n{version} · 공급사 {len(measured_providers)}곳의 공개 모델 측정값\n\n"
        "## 비용 대비 지능\n\n[[figure-wide:scatter]]\n\n"
        "## High effort 비교\n\n[[figure-wide:high-table]]\n\n"
        "## 출처 및 측정 조건\n\n[[figure-wide:sources]]\n"
    )
    return manuscript, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("template", type=Path)
    parser.add_argument("html_tools", type=Path)
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    table_assets = runpy.run_path(str(args.html_tools / "comparison_table.py"))
    manuscript, files = prepare(json.loads(args.data.read_bytes()), args.template.read_text(encoding="utf-8"), table_assets)
    args.stage.mkdir(mode=0o700)
    figures = args.stage / "figures"
    figures.mkdir()
    for name, text in files.items():
        (figures / name).write_text(text, encoding="utf-8")
    manuscript_path = args.stage / "manuscript.md"
    manuscript_path.write_text(manuscript, encoding="utf-8")
    source = args.stage / "source.html"
    studio = args.stage / "studio.html"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run([sys.executable, str(args.html_tools / "build_page.py"),
                    str(manuscript_path), str(source), "--figures", str(figures),
                    "--extra-css", str(figures / "comparison.css"), "--page-width", "wide"], check=True, env=env)
    subprocess.run([sys.executable, str(args.html_tools / "deliver_page.py"),
                    str(source), str(studio), "--owner-skill", "tk-route",
                    "--source-path", str(args.template.resolve(strict=True))], check=True, env=env)


if __name__ == "__main__":
    main()
