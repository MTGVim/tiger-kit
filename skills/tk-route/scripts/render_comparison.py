"""Render a validated, offline model comparison from a dated research snapshot."""

import argparse
from datetime import date, datetime, timedelta
from hashlib import sha256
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

from route_mode import DEFAULT_STANDARD_MIN_TOP_RATIO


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


def display_measurement(value, unit=""):
    return None if value is None else format(value, ".2f").rstrip("0").rstrip(".") + unit


# Only the newest public subscription version of each family enters the snapshot.
FAMILIES = {"openai": ("terra", "sol", "astra"), "anthropic": ("sonnet", "opus", "fable")}
MAIN_FAMILIES = {"openai": ("luna", *FAMILIES["openai"]),
                 "anthropic": ("haiku", *FAMILIES["anthropic"]),
                 "google": ("flash-lite", "flash", "carbon", "neon")}


def model_family(model):
    model_id = f'-{model["id"]}-'
    return next((name for name in MAIN_FAMILIES[model["provider"]] if f"-{name}-" in model_id),
                model.get("family"))


def candidates(data, minimum_ratio, as_of):
    """Select the Standard reference before any interactive model filtering."""
    from recommend_models import index_freshness, model_freshness, select

    models = data["models"]
    index_status = index_freshness(data, as_of)["status"]
    current = {**data, "models": [model for model in models
                                 if model_freshness(model, index_status) == "current_index"]}
    rows = []
    for provider, families in {**FAMILIES, "google": ()}.items():
        standard = select(current, provider, minimum_ratio)["basic"]["standard"]
        for model in models:
            if model["provider"] != provider or model.get("lifecycle") in ("previous", "deprecated"):
                continue
            if provider == "google":
                role = model.get("candidateRole")
            else:
                family = model_family(model)
                role = "top" if family == families[-1] else "standard"
            for row in model["rows"]:
                if row["effort"] not in ("medium", "high"):
                    continue
                baseline = standard and (model["id"], row["effort"]) == (standard["model"], standard["effort"])
                if baseline:
                    row["reference"] = {"minimumRatio": minimum_ratio,
                                        "efficiency": standard["efficiency_score"]}
                if role or baseline:
                    row["role"] = role or "standard"
                    rows.append((model, row))
    return rows


def validate(data, *, require_plottable=True):
    timestamp = datetime.fromisoformat(data["collected_at"])
    if timestamp.utcoffset() != timedelta(hours=9):
        raise ValueError("the snapshot must specify a KST acquisition time")
    benchmark = data["benchmark"]
    if any(not isinstance(benchmark[key], str) or benchmark[key].splitlines() != [benchmark[key]]
           or not benchmark[key].strip() for key in ("name", "version")):
        raise ValueError("benchmark name and version must be specified")
    if benchmark["metric"] != "cost_per_task":
        raise ValueError("this template plots benchmark cost per task only")
    url(benchmark["source"])
    if "current" in benchmark and type(benchmark["current"]) is not bool:
        raise ValueError("benchmark.current must be a boolean")
    if "versionDate" in benchmark or "versionDateSource" in benchmark:
        version_date = benchmark.get("versionDate")
        if (not isinstance(version_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", version_date)
                or date.fromisoformat(version_date) > timestamp.date() or not benchmark.get("versionDateSource")):
            raise ValueError("expected a dated index release with a source by the acquisition date")
        url(benchmark["versionDateSource"])
    if "versionPeriod" in benchmark or "versionPeriodSource" in benchmark:
        period = benchmark.get("versionPeriod")
        if (not isinstance(period, str) or not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", period)
                or period > timestamp.strftime("%Y-%m") or not benchmark.get("versionPeriodSource")):
            raise ValueError("expected an index release month with a source by the acquisition month")
        url(benchmark["versionPeriodSource"])
    scope = data.get("scope")
    if "scope" in data and scope not in ("subscriptions", "recommendation"):
        raise ValueError("unknown model comparison scope")
    supported_providers = {"openai", "anthropic", "google"}
    providers = {provider["id"]: provider for provider in data["providers"]}
    if len(data["providers"]) != len(providers):
        raise ValueError("duplicate provider record")
    if scope == "recommendation":
        if not providers or not providers.keys() <= supported_providers:
            raise ValueError("expected at least one configured provider")
    elif providers.keys() != supported_providers:
        raise ValueError("expected one provider record for each of the three providers")
    for provider in providers.values():
        for key in ("bench", "pricing", "hostSource", "effort"):
            url(provider[key])
        if "plansSource" in provider:
            url(provider["plansSource"])
    subscription_scope = scope in ("subscriptions", "recommendation")
    keys = set()
    visual_ranks = set()
    latest_families = set()
    plottable = 0
    for model in data["models"]:
        model_id = model["id"]
        if model_id in keys or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", model_id):
            raise ValueError(f"duplicate or malformed model ID: {model_id}")
        keys.add(model_id)
        if model["provider"] not in providers:
            raise ValueError("unknown model provider")
        if "visualRank" in model:
            rank = model["visualRank"]
            if type(rank) is not int or rank not in (1, 2) or (model["provider"], rank) in visual_ranks:
                raise ValueError("visualRank must be unique per provider and either 1 or 2")
            visual_ranks.add((model["provider"], rank))
        if "releaseDate" in model or "releaseSource" in model:
            released = model.get("releaseDate")
            if (not isinstance(released, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", released)
                    or date.fromisoformat(released) > timestamp.date() or not model.get("releaseSource")):
                raise ValueError("expected a dated release with a source by the acquisition date")
            url(model["releaseSource"])
        if "candidateRole" in model and (
            not subscription_scope or model["provider"] != "google"
            or model["candidateRole"] not in ("standard", "top")
        ):
            raise ValueError("candidateRole must be standard or top for a Google subscription model")
        if model.get("lifecycle", "unverified") not in ("latest", "previous", "deprecated", "unverified"):
            raise ValueError(f"unexpected model lifecycle: {model_id}")
        if "family" in model and (not isinstance(model["family"], str) or not re.fullmatch(r"[a-z0-9-]+", model["family"])):
            raise ValueError(f"unexpected model family: {model_id}")
        family = model_family(model)
        if family and model.get("lifecycle") == "latest":
            key = model["provider"], family
            if key in latest_families:
                raise ValueError(f"provide one current version of {model['provider']}/{family}")
            latest_families.add(key)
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
            if {"reference", "role", "recentKnowledge"}.intersection(row):
                raise ValueError("candidate roles are computed from the snapshot")
            for metric in ("accuracy", "coding"):
                if number(row.get(metric), upper=100) is not None:
                    url(row[metric + "Source"])
            number(row.get("codingCost"), positive=True)
            if "knowledgeDate" in row and date.fromisoformat(row["knowledgeDate"]) > timestamp.date():
                raise ValueError("knowledge date after snapshot date")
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
            if "source" in row:
                url(row["source"])
            if not subscription_scope and "personalUnavailableSource" in row:
                url(row["personalUnavailableSource"])
            subscription = row.get("subscription")
            exclusion = row.get("subscriptionExclusion")
            if subscription is not None:
                plans = subscription["plans"]
                if (not isinstance(plans, list) or not plans
                        or any(not isinstance(plan, str) or not plan.strip() for plan in plans)):
                    raise ValueError(f"expected subscription plans: {model_id}/{effort}")
                url(subscription["source"])
                if "effortSource" in subscription:
                    url(subscription["effortSource"])
            if exclusion is not None:
                if not isinstance(exclusion["reason"], str) or not exclusion["reason"].strip():
                    raise ValueError(f"expected a subscription exclusion reason: {model_id}/{effort}")
                url(exclusion["source"])
            if subscription is not None and exclusion is not None:
                raise ValueError(f"conflicting subscription coverage: {model_id}/{effort}")
            if subscription_scope and subscription is None and exclusion is None:
                raise ValueError(f"subscription coverage is required: {model_id}/{effort}")
    if require_plottable and not plottable:
        raise ValueError("no measured cost and score pairs to plot")
    return timestamp, providers


def prepare(data, template, table_assets, minimum_ratio=DEFAULT_STANDARD_MIN_TOP_RATIO):
    timestamp, providers = validate(data)
    subscription_scope = data.get("scope") in ("subscriptions", "recommendation")
    excluded = []
    visible_models = []
    for model in data["models"]:
        visible_rows = []
        for row in model["rows"]:
            exclusion = row.get("subscriptionExclusion")
            if not subscription_scope and "personalUnavailableSource" in row:
                exclusion = {"reason": "이전 보고서에서 계정 기준으로 제외한 설정입니다.",
                             "source": row["personalUnavailableSource"]}
            if exclusion:
                excluded.append({
                    "text": f'{model["name"]} · {row["effort"]} 제외. {exclusion["reason"]}',
                    "url": exclusion["source"],
                })
            else:
                visible = {key: value for key, value in row.items() if key != "personalUnavailableSource"}
                visible_rows.append(visible)
        if visible_rows:
            visible_models.append({**model, "rows": visible_rows})
    if not any(row["score"] is not None and row["cost"] is not None
               for model in visible_models for row in model["rows"]):
        raise ValueError("no measured cost and score pairs after subscription exclusions")
    data = {**data, "models": visible_models}
    rows = candidates(data, minimum_ratio, timestamp.date())
    rows.sort(key=lambda item: (item[1]["score"] is None, -(item[1]["score"] or 0), item[0]["name"]))
    ranked = table_assets["rank_bands"]
    colored = table_assets["colored"]
    bands = (
        ranked((row.get("accuracy") for _, row in rows), higher_is_better=True),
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
        fields = {"model": model["id"], "name": model["name"] + " " + row["effort"],
                  "accuracy": row.get("accuracy"), "effort": row["effort"], "score": row["score"], "cost": row["cost"],
                  "minutes": row["minutes"], "input": input_rate, "output": output_rate}
        attributes = " ".join(f'data-{key}="{escape(str(value) if value is not None else "", quote=True)}"'
                              for key, value in fields.items())
        label = link(fields["name"], row.get("source", provider["bench"]))
        company = escape(provider["name"])
        if row.get("accuracy") is not None:
            company += " · " + link("지식 " + row.get("knowledgeDate", "날짜 미확인"), row["accuracySource"])
        accuracy = row.get("accuracy")
        values = (accuracy, row["score"], row["cost"], row["minutes"], input_rate, output_rate)
        displayed = (display_measurement(accuracy, "%"), display_measurement(row["score"]), money(row["cost"]),
                     display_measurement(row["minutes"], "분"), money(input_rate), money(output_rate))
        cells = "".join(colored("td", escape("미측정" if label is None else str(label)), levels.get(value))
                        for value, label, levels in zip(values, displayed, bands))
        plans = ""
        if "subscription" in row:
            subscription = row["subscription"]
            links = [link(", ".join(subscription["plans"]), subscription["source"])]
            if "effortSource" in subscription:
                links.append(link("호스트 추론 설정", subscription["effortSource"]))
            plans = f'<small class="model-plans">{" · ".join(links)}</small>'
        table.append(f'<tr {attributes}><th scope="row">{label}<span class="model-company">{company}</span>{plans}</th>{cells}</tr>')
    sources = []
    benchmark = data["benchmark"]
    if benchmark.get("versionDate"):
        sources.append(f'<li>{link("지수 버전 공개일 " + benchmark["versionDate"], benchmark["versionDateSource"])}</li>')
    elif benchmark.get("versionPeriod"):
        sources.append(f'<li>{link("지수 버전 공개월 " + benchmark["versionPeriod"], benchmark["versionPeriodSource"])}</li>')
    for provider in providers.values():
        links = [link("벤치마크", provider["bench"]), link("API 요금", provider["pricing"]),
                 link("API effort", provider["effort"]), link(provider["host"] + " 모델 목록", provider["hostSource"])]
        if "plansSource" in provider:
            links.append(link(provider["host"] + " 구독 요금제", provider["plansSource"]))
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
        "TOP_ROWS": "\n".join(table),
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
    if subscription_scope and "@@SUBSCRIPTION_NOTE@@" not in template:
        raise ValueError("subscription comparison requires the current template")
    if "@@SUBSCRIPTION_NOTE@@" in template:
        replacements["SUBSCRIPTION_NOTE"] = ("공식 요금제에서 제공하는 모델과 추론 설정의 출처를 기록했습니다."
                                             if subscription_scope else "")
    if set(tags) != replacements.keys():
        raise ValueError("the template placeholder set changed")
    content = re.sub(r"@@([A-Z_]+)@@", lambda match: replacements[match[1]], template)
    parts = re.split(r"(?m)^<!-- fragment:([a-z.-]+) -->\n", content)
    files = dict(zip(parts[1::2], parts[2::2]))
    if len(parts) != 9 or parts[0].strip() or set(files) != {"comparison.css", "scatter.html", "top-table.html", "sources.html"}:
        raise ValueError("unexpected comparison template fragments")
    title = "Model Intelligence × Cost — " + timestamp.strftime("%Y-%m-%d %H:%M KST")
    version = data["benchmark"]["name"] + " v" + data["benchmark"]["version"]
    measured_providers = {model["provider"] for model in data["models"]
                          if any(row["score"] is not None and row["cost"] is not None for row in model["rows"])}
    scope_note = ("공식 구독 요금제에서 제공하는 모델과 추론 설정을 비교합니다. "
                  "표시된 작업당 비용은 벤치마크의 API 사용 비용입니다.\n\n"
                  if subscription_scope else "")
    manuscript = (
        f"# {title}\n\n{version} · 공급사 {len(measured_providers)}곳의 공개 모델 측정값\n\n"
        f"## 비용 대비 지능\n\n{scope_note}[[figure-wide:scatter]]\n\n"
        "## Top 후보와 추가 비용 대비 성능\n\n[[figure-wide:top-table]]\n\n"
        "## 출처 및 측정 조건\n\n[[figure-wide:sources]]\n"
    )
    return manuscript, files


def build_inputs(data, template, html_tools, minimum_ratio):
    digest = sha256()
    roots = (Path(__file__).resolve().parent, html_tools, html_tools.parent / "assets")
    for root in roots:
        for path in sorted(root.iterdir()):
            if path.is_file() and path.suffix in (".py", ".js", ".mjs", ".css", ".html"):
                digest.update(path.name.encode() + b"\0" + sha256(path.read_bytes()).digest())
    return {"research": sha256(data).hexdigest(), "template": sha256(template).hexdigest(),
            "builder": digest.hexdigest(), "standard_ratio": float(minimum_ratio)}


def verified_build(path, inputs, template_path):
    try:
        build = json.loads((path / "build-inputs.json").read_bytes())
        if build["inputs"] != inputs or build["template_path"] != str(template_path):
            return False
        receipt = json.loads((path / "check.json").read_bytes())
        browser = receipt["browser"]
        if not isinstance(browser, dict) or browser["blocked_network"] or receipt["static_errors"]:
            return False
        views = browser["views"]
        if any(view["errors"] or view["page_errors"] for view in views):
            return False
        checked = {(view["width"], view["theme"], view["ratio"]) for view in views}
        required = {(width, theme, ratio) for width in (375, 400, 1056, 1100, 1206, 1216, 1440)
                    for theme in ("light", "dark") for ratio in (0, .25, .5, .75, 1)}
        if not required <= checked:
            return False
        return (sha256((path / "source.html").read_bytes()).hexdigest() == build["source"]
                and sha256((path / "studio.html").read_bytes()).hexdigest() == build["studio"] == receipt["sha256"])
    except (OSError, KeyError, TypeError, ValueError):
        return False


def main():
    from route_mode import load_config, standard_min_top_ratio

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("template", type=Path)
    parser.add_argument("html_tools", type=Path)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--config", type=Path, help="추천 정책을 읽을 단일 대응표")
    parser.add_argument("--reuse-from", type=Path, help="check.json이 있는 이전 빌드 경로")
    args = parser.parse_args()
    mapping, _ = load_config(args.config)
    minimum_ratio = standard_min_top_ratio(mapping)
    data = args.data.read_bytes()
    template_path = args.template.resolve(strict=True)
    template = template_path.read_bytes()
    inputs = build_inputs(data, template, args.html_tools, minimum_ratio)
    if args.reuse_from and verified_build(args.reuse_from, inputs, template_path):
        print(json.dumps({"reused": True, "studio": str((args.reuse_from / "studio.html").resolve())}))
        return
    table_assets = runpy.run_path(str(args.html_tools / "comparison_table.py"))
    manuscript, files = prepare(json.loads(data), template.decode("utf-8"), table_assets, minimum_ratio)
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
                    "--source-path", str(template_path)], check=True, env=env)
    build = {"inputs": inputs, "template_path": str(template_path),
             "source": sha256(source.read_bytes()).hexdigest(),
             "studio": sha256(studio.read_bytes()).hexdigest()}
    (args.stage / "build-inputs.json").write_text(json.dumps(build) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
