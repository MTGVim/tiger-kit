"""Collect Artificial Analysis effort measurements into a reviewed research snapshot."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import urlopen

from render_comparison import validate


SITE = "https://artificialanalysis.ai/models/"
FIELDS = ("score", "cost", "minutes", "accuracy")
INDEX = re.compile(r"\bArtificial Analysis Intelligence Index v([0-9]+(?:\.[0-9]+)+)\b")
FLIGHT = re.compile(r"<script>self\.__next_f\.push\((.*?)\)</script>", re.S)
KST = timezone(timedelta(hours=9))


def download(url):
    with urlopen(url, timeout=12) as response:
        limit = 8 * 1024 * 1024
        page = response.read(limit + 1)
        if len(page) > limit:
            raise ValueError("Artificial Analysis 페이지가 크기 제한을 넘었습니다.")
        return page.decode("utf-8")


def index_version(page):
    versions = set(INDEX.findall(page))
    if len(versions) != 1:
        raise ValueError("Artificial Analysis 페이지에서 현행 지수 버전을 하나로 확인할 수 없습니다.")
    return versions.pop()


def initial_models(node):
    if isinstance(node, dict):
        rows = node.get("initialModels")
        if isinstance(rows, list):
            yield from rows
        for key, value in node.items():
            if key != "initialModels":
                yield from initial_models(value)
    elif isinstance(node, list):
        for value in node:
            yield from initial_models(value)


def model_records(page):
    chunks = [json.loads(match) for match in FLIGHT.findall(page)]
    wire = "".join(chunk[1] for chunk in chunks if len(chunk) == 2 and chunk[0] == 1)
    for line in wire.split("\n"):
        if '"initialModels":' not in line:
            continue
        _, _, payload = line.partition(":")
        try:
            tree = json.loads(payload)
        except json.JSONDecodeError:
            continue
        yield from initial_models(tree)


def measurement(value, *, upper=None, positive=False):
    if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
            or (positive and value == 0) or (upper is not None and value > upper)):
        return None
    return value


def read_model(job):
    slug, provider, current = job
    source = SITE + slug
    try:
        page = download(source)
        if index_version(page) != current:
            raise ValueError("현행 지수와 다른 버전입니다.")
        by_effort = {}
        ambiguous = set()
        for record in model_records(page):
            if ((record.get("release") or {}).get("slug") != slug
                    or (record.get("creator") or {}).get("slug") != provider
                    or record.get("deprecated") is not False):
                continue
            effort = (record.get("effort") or {}).get("slug") or "unspecified"
            first_party_price = (record.get("priceDataSource") or {}).get("type") == "firstParty"
            first_party_speed = (record.get("performanceDataSource") or {}).get("type") == "firstParty"
            cost = ((record.get("intelligenceIndexCostPerTask") or {}).get("cost") or {}).get("total")
            seconds = measurement(record.get("intelligenceIndexTimePerTask"), positive=True)
            accuracy = measurement(record.get("omniscienceAccuracy"), upper=1)
            values = {
                "score": measurement(record.get("intelligenceIndex"), upper=100),
                "cost": measurement(cost, positive=True) if first_party_price else None,
                "minutes": seconds / 60 if first_party_speed and seconds is not None else None,
                "accuracy": accuracy * 100 if accuracy is not None else None,
            }
            if effort in by_effort and by_effort[effort] != values:
                ambiguous.add(effort)
            by_effort[effort] = values
        return {effort: values for effort, values in by_effort.items() if effort not in ambiguous}
    except (URLError, OSError, ValueError, AttributeError, TypeError):
        return {}


def benchmark_slug(model):
    # Artificial Analysis writes gpt-6.3-astra as gpt-6-3-astra. read_model drops a page whose release slug differs.
    return model.get("benchmarkSlug", model["id"].replace(".", "-"))


def inventory(data):
    return {(m["provider"], m["id"], benchmark_slug(m), m.get("lifecycle")):
            {r["effort"]: r for r in m["rows"]} for m in data["models"]}


def candidate_scope(models):
    return {key: {(effort, bool(row.get("subscription"))) for effort, row in rows.items()}
            for key, rows in models.items()}


def prior_measurements(previous):
    return {(note["model"], note["effort"], field): (note["url"], note["observedAt"])
            for note in previous["coverage"] if "observedAt" in note and "model" in note and "effort" in note
            for field in note.get("fields", [])}


def recheck_snapshot(previous, now):
    data = deepcopy(previous)
    data["collected_at"] = now.isoformat()
    data["coverage"] = [entry for entry in data["coverage"] if "fields" not in entry]
    for provider in data["providers"]:
        label = provider["id"]
        for field, source in (("모델·effort", provider["hostSource"]),
                              ("구독", provider.get("plansSource", provider["hostSource"])),
                              ("요금", provider["pricing"])):
            data["coverage"].append({"text": f"호출자가 {now.date()}에 {label} {field} 조건을 재확인했습니다.",
                                     "url": source, "fields": [field], "reused": False, "verifiedBy": "caller"})
    for model in data["models"]:
        for row in model["rows"]:
            for key in FIELDS:
                row[key] = None
            for key in ("accuracySource", "measuredOn", "knowledgeDate", "coding", "codingCost",
                        "codingSource", "codingHost", "codingVersion", "codingEvidenceDate", "codingMinutes"):
                row.pop(key, None)
    return data


def refresh(data, previous=None, *, as_of=None):
    collected, providers = validate(data, require_plottable=False)
    as_of = as_of or datetime.now(KST).date()
    if collected.date() != as_of or data.get("scope") not in ("subscriptions", "recommendation"):
        raise ValueError("오늘 확인한 모델 목록과 구독 범위를 포함한 스냅샷이 필요합니다.")
    benchmark = data["benchmark"]
    current = index_version(download(SITE))
    if current != benchmark["version"]:
        raise ValueError(f"현행 지수는 {current}인데 스냅샷은 {benchmark['version']}입니다. 이번 스냅샷의 지수와 모델 목록을 확인하세요.")
    if benchmark.setdefault("current", True) is not True:
        raise ValueError(f"현행 지수는 스냅샷과 같은 {current}인데 benchmark.current가 false입니다. 이 값을 확인하세요.")
    old_rows = {}
    old_origins = {}
    if previous is not None:
        old_date, old_providers = validate(previous, require_plottable=False)
        old = inventory(previous)
        new = inventory(data)
        if (previous.get("scope") != data["scope"] or old_providers.keys() != providers.keys()
                or old_date > collected or previous["benchmark"].get("current", True) is not True
                or previous["benchmark"]["version"] != current
                or candidate_scope(old) != candidate_scope(new)):
            raise ValueError("이전 자료의 지수, 공급사, 모델·effort 또는 구독 범위가 달라 재사용할 수 없습니다.")
        old_rows = old
        old_origins = prior_measurements(previous)
    data["coverage"].append({"text": f"현행 지수 {current}를 확인했습니다.", "url": SITE,
                             "fields": ["benchmark.version", "benchmark.current"], "reused": False})
    models = data["models"]
    jobs = []
    for model in models:
        slug = benchmark_slug(model)
        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"잘못된 Artificial Analysis 모델 slug: {slug!r}")
        jobs.append((slug, model["provider"], current))
    with ThreadPoolExecutor(max_workers=6) as executor:
        results = list(executor.map(read_model, jobs))
    for model, (slug, provider, _), metrics in zip(models, jobs, results):
        source = SITE + slug
        key = (provider, model["id"], slug, model.get("lifecycle"))
        for row in model["rows"]:
            label = f'{model["id"]}/{row["effort"]}'
            values = metrics.get(row["effort"], {})
            old = old_rows.get(key, {}).get(row["effort"], {})
            core_fields = {"score", "cost", "minutes"}
            had_measurements = any(row.get(field) is not None for field in core_fields)
            rechecked, reused, missing = [], {}, []
            for field in FIELDS:
                value = values.get(field)
                if value is not None:
                    row[field] = value
                    if field == "accuracy":
                        row["accuracySource"] = source
                    rechecked.append(field)
                elif row.get(field) is None and old.get(field) is not None:
                    row[field] = old[field]
                    old_source = (old["accuracySource"] if field == "accuracy"
                                  else old.get("source", old_providers[provider]["bench"]))
                    origin = old_origins.get((model["id"], row["effort"], field),
                                             (old_source, old_date.isoformat()))
                    if field == "accuracy":
                        row["accuracySource"] = origin[0]
                        if "knowledgeDate" in old:
                            row["knowledgeDate"] = old["knowledgeDate"]
                    reused.setdefault(origin, []).append(field)
                    if field == "score":
                        row["source"] = origin[0]
                elif row.get(field) is None:
                    missing.append(field)
            if rechecked:
                if "score" in rechecked:
                    row["source"] = source
                if set(rechecked) & core_fields:
                    row.pop("measuredOn", None)
                data["coverage"].append({"text": f"{label} 원본에서 재확인. {', '.join(rechecked)}",
                                         "url": source, "fields": rechecked, "reused": False,
                                         "model": model["id"], "effort": row["effort"],
                                         "observedAt": collected.isoformat()})
            if reused and not had_measurements and not core_fields.intersection(rechecked) and "measuredOn" in old:
                row["measuredOn"] = old["measuredOn"]
            for (old_source, observed_at), fields in reused.items():
                data["coverage"].append({
                    "text": f"{label} 원본에서 값을 읽지 못해 {observed_at[:10]} 자료를 재사용했습니다. {', '.join(fields)}",
                    "url": old_source, "fields": fields, "reused": True,
                    "model": model["id"], "effort": row["effort"], "observedAt": observed_at,
                })
            if missing:
                data["coverage"].append({"text": f"{label} 원본에서 미확인. {', '.join(missing)}",
                                         "url": source, "fields": missing})
    validate(data, require_plottable=False)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="오늘 조회한 지수와 공식 모델·구독 목록")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reuse", type=Path, help="같은 지수와 모델·effort 목록을 담은 이전 research.json")
    mode.add_argument("--recheck", action="store_true", help="오늘 모델·effort·구독·요금을 다시 확인한 기존 스냅샷을 갱신합니다.")
    parser.add_argument("--confirmed-on", type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="--recheck에 사용할 공식 모델·구독·요금 확인일(KST)")
    args = parser.parse_args()
    now = datetime.now(KST)
    if args.recheck and args.confirmed_on != now.date():
        parser.error("--recheck에는 공식 조건을 다시 확인한 오늘의 KST 날짜를 --confirmed-on으로 지정하세요.")
    if not args.recheck and args.confirmed_on is not None:
        parser.error("--confirmed-on은 --recheck와 함께 사용하세요.")
    try:
        data = json.loads(args.snapshot.read_bytes())
        previous = json.loads(args.reuse.read_bytes()) if args.reuse else None
        if args.recheck:
            previous = data
            data = recheck_snapshot(previous, now)
        print(json.dumps(refresh(data, previous), ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
