"""Calculate read-only recommendation candidates from a tk-route research snapshot."""

import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from html import escape
from pathlib import Path
from statistics import median

from route_mode import DEFAULT_STANDARD_MIN_TOP_RATIO, load_config, standard_min_top_ratio


EFFORTS = {"medium", "high"}
PREMIUM_FAMILIES = {"openai": {"astra"}, "anthropic": {"fable"}}


def sort_key(row):
    return row["cost"], -row["score"], row["model"], row["effort"]


def pareto(rows):
    """Keep the best score at each price and resolve identical points by ID."""
    result = []
    best_score = -1
    for row in sorted(rows, key=sort_key):
        if row["score"] > best_score:
            result.append(row)
            best_score = row["score"]
    return result


def measured_rows(data, provider, efforts=EFFORTS):
    return [
        {**row, "model": model["id"], "name": model["name"], "cost": Decimal(str(row["cost"]))}
        for model in data["models"]
        if model["provider"] == provider
        for row in model["rows"]
        if row["effort"] in efforts and row.get("subscription")
        and row["score"] is not None and row["cost"] is not None
    ]


def index_freshness(data, as_of):
    benchmark = data["benchmark"]
    collected = datetime.fromisoformat(data["collected_at"]).date()
    if collected != as_of:
        status = "snapshot_not_collected_today"
    elif benchmark.get("current") is False:
        status = "superseded_index"
    elif benchmark.get("current") is not True or not str(benchmark.get("version") or "").strip():
        status = "unverified_index"
    else:
        status = "current_index"
    return {
        "status": status, "as_of": as_of.isoformat(), "collected_on": collected.isoformat(),
        "version_date": benchmark.get("versionDate"),
        "version_period": benchmark.get("versionPeriod"),
    }


def model_freshness(model, index_status):
    lifecycle = model.get("lifecycle", "unverified")
    if lifecycle != "latest":
        return {"previous": "superseded_model", "deprecated": "deprecated_model",
                "unverified": "unverified_model"}[lifecycle]
    return index_status


def candidate(row):
    if row is None:
        return None
    coding = {key: row[key] for key in (
        "coding", "codingCost", "codingSource", "codingHost", "codingVersion",
        "codingEvidenceDate", "codingMinutes",
    ) if row.get(key) is not None}
    return {
        "model": row["model"], "name": row["name"], "effort": row["effort"],
        "accuracy": row.get("accuracy"),
        "cost": str(row["cost"]), "score": row["score"],
        "minutes": row["minutes"],
        "efficiency_score": str(row["efficiency_score"]) if "efficiency_score" in row else None,
        "coding_evidence": coding or None,
    }


def pair(standard, top, reason):
    return {
        "standard": candidate(standard), "top": candidate(top), "reason": reason,
        "top_delta": {"cost": str(top["cost"] - standard["cost"]),
                      "score": top["score"] - standard["score"]} if top and standard else None,
    }


def select(data, provider, minimum_ratio=DEFAULT_STANDARD_MIN_TOP_RATIO):
    rows = measured_rows(data, provider)
    if not rows:
        return {
            "cost_median": None, "score_median": None,
            "basic": pair(None, None, "no_measured_rows"),
            "session_default_candidate": None,
        }

    cost_median = median(row["cost"] for row in rows)
    score_median = median(row["score"] for row in rows)
    premium = PREMIUM_FAMILIES.get(provider, set())
    frontier = pareto(row for row in rows if not premium.intersection(row["model"].split("-")))

    top = next((row for row in frontier if row["score"] >= score_median), None)
    standard = None
    if top:
        minimum_score = Decimal(str(top["score"])) * Decimal(str(minimum_ratio))
        eligible = []
        for row in rows:
            score = Decimal(str(row["score"]))
            if (score < minimum_score or row["minutes"] is None
                    or premium.intersection(row["model"].split("-"))):
                continue
            efficiency = (score / row["cost"]) * (score / Decimal(str(row["minutes"])))
            eligible.append({**row, "efficiency_score": efficiency})
        standard = min(eligible, key=lambda row: (-row["efficiency_score"], *sort_key(row)), default=None)
    reason = ("no_top_above_median" if top is None else
              "no_standard_with_time_above_floor" if standard is None else "selected")
    return {
        "cost_median": str(cost_median), "score_median": score_median,
        "basic": pair(standard, top, reason),
        "session_default_candidate": candidate(top),
    }


def visual(data, provider):
    from render_comparison import FAMILIES

    models = [m for m in data["models"] if m["provider"] == provider]
    ranked = [m for m in models if "visualRank" in m]
    families = FAMILIES.get(provider, ("carbon", "neon"))[-2:]
    if not ranked:
        # Compatibility with snapshots collected before explicit Visual ranks.
        ranked = [m for m in models if set(m["id"].split("-")).intersection(families)]
    if len(ranked) > 2 or any(sum(family in m["id"].split("-") for m in ranked) > 1
                              for family in families):
        return {"primary": None, "alternative": None, "reason": "ambiguous_models",
                "models": [], "release_priority": False}
    selected = {m["id"]: m for m in ranked}
    rows = [r for r in measured_rows(data, provider, {"low", "medium", "high"})
            if r["model"] in selected]
    result = {"primary": None, "alternative": None, "reason": "no_measured_rows",
              "models": sorted(selected), "release_priority": False}
    if not rows:
        return result

    # Compare adjacent effort levels within each model, never across providers.
    levels = ("low", "medium", "high")
    series = {mid: {r["effort"]: r for r in rows if r["model"] == mid}
              for mid in sorted(selected)}
    rates = {}
    for mid, points in series.items():
        for start, end in zip(levels, levels[1:]):
            if start not in points or end not in points:
                continue
            a, b = points[start], points[end]
            gain = Decimal(str(b["score"])) - Decimal(str(a["score"]))
            if gain > 0:
                rates[mid, end] = max(Decimal(0), b["cost"] - a["cost"]) / gain
    limit = median(rates.values()) if rates else None
    result["median_cost_per_point"] = str(limit) if limit is not None else None
    def dominates(a, b):
        return (a["cost"] <= b["cost"] and a["score"] >= b["score"]
                and (a["cost"] < b["cost"] or a["score"] > b["score"]))

    winners = []
    for mid, points in series.items():
        if not points:
            continue
        current = next(points[level] for level in levels if level in points)
        previous = None
        for level in levels[levels.index(current["effort"]) + 1:]:
            rate = rates.get((mid, level))
            if rate is None or rate > limit or (previous is not None and rate > 0 and rate >= 2 * previous):
                break
            current, previous = points[level], rate
        improvements = [r for r in points.values() if dominates(r, current)]
        winners.append(min(improvements, key=sort_key, default=current))

    dates = {selected[r["model"]].get("releaseDate") for r in winners}
    result["missing_release_dates"] = sorted(mid for mid, m in selected.items() if not m.get("releaseDate"))
    # Preserve the other model as an alternative even when one choice dominates.
    dominated = any(dominates(a, b) for a in winners for b in winners)
    result["release_priority"] = not dominated and None not in dates and len(dates) > 1
    if dominated:
        winners.sort(key=sort_key)
    elif result["release_priority"]:
        winners.sort(key=lambda r: selected[r["model"]]["releaseDate"], reverse=True)
    else:
        winners.sort(key=lambda r: (-Decimal(str(r["score"])) / r["cost"], *sort_key(r)))
    primary = winners[0]
    alternative = winners[1] if len(winners) > 1 else None
    result["reason"] = "selected" if alternative else "single_model"

    def option(row):
        if row is None:
            return None
        m = selected[row["model"]]
        return {**candidate(row), "release_date": m.get("releaseDate"),
                "release_source": m.get("releaseSource")}

    result.update(primary=option(primary), alternative=option(alternative))
    return result


def recommend(data, providers, *, minimum_ratio=DEFAULT_STANDARD_MIN_TOP_RATIO, as_of=None):
    from render_comparison import validate

    _, available = validate(data, require_plottable=False)
    missing = set(providers) - available.keys()
    if missing:
        raise ValueError("providers not present in snapshot: " + ", ".join(sorted(missing)))
    if data.get("scope") not in ("subscriptions", "recommendation"):
        raise ValueError("expected a subscription or recommendation snapshot")
    as_of = as_of or datetime.now(timezone(timedelta(hours=9))).date()
    freshness = index_freshness(data, as_of)
    models = {
        model["id"]: {
            "status": model_freshness(model, freshness["status"]),
            "unmeasured_efforts": [row["effort"] for row in model["rows"]
                                   if row["score"] is None or row["cost"] is None],
        }
        for model in data["models"] if model["provider"] in providers
    }
    eligible = {**data, "models": [model for model in data["models"]
                                  if models.get(model["id"], {}).get("status") == "current_index"]}
    return {"collected_at": data["collected_at"], "benchmark": data["benchmark"],
            "standard_min_top_ratio": minimum_ratio, "freshness": {**freshness, "models": models},
            "providers": {provider: {**select(eligible, provider, minimum_ratio),
                                     "visual": visual(eligible, provider)}
                          for provider in sorted(set(providers))}}


def check_snapshot(data, providers, as_of):
    from render_comparison import validate

    issues = []
    benchmark = data.get("benchmark") or {}
    timestamp = data.get("collected_at")
    try:
        collected = datetime.fromisoformat(timestamp)
        if collected.utcoffset() != timedelta(hours=9) or collected.date() != as_of:
            issues.append(f"collected_at: {timestamp!r} → {as_of.isoformat()} KST 조회 시각")
    except (ValueError, TypeError):
        issues.append(f"collected_at: {timestamp!r} → KST ISO 8601 시각")
    if benchmark.get("current") is not True:
        issues.append(f"benchmark.current: {benchmark.get('current')!r} → 원본에서 현행이면 true")
    version = benchmark.get("version")
    if not isinstance(version, str) or not version.strip() or version.splitlines() != [version]:
        issues.append(f"benchmark.version: {version!r} → 원본의 지수 버전")
    models = {}
    for model in data.get("models", []):
        if model.get("provider") in providers:
            models[model.get("id", "(ID 누락)")] = model.get("lifecycle", "unverified")
    for provider in providers:
        if not any(model.get("provider") == provider and model.get("lifecycle") == "latest"
                   for model in data.get("models", [])):
            issues.append(f"{provider}: lifecycle이 latest인 모델이 없습니다.")
    for model, status in models.items():
        if status == "unverified":
            issues.append(f"{model}.lifecycle: {status!r} → 공식 목록과 지수에서 확인")
    try:
        _, available = validate(data, require_plottable=False)
        if missing := set(providers) - available.keys():
            issues.append("providers: 누락 " + ", ".join(sorted(missing)))
        if data.get("scope") not in ("subscriptions", "recommendation"):
            issues.append("scope: subscriptions 또는 recommendation 필요")
    except (ValueError, KeyError, TypeError) as exc:
        issues.append(f"스냅샷 형식: {exc}")
    return {"ok": not issues, "issues": issues, "models": models}


def preview(result, connected=()):
    """Render benchmark candidates only. The host checks eligibility before proposing edits."""
    lines = ["| 공급사 | 티어 | ⭐ 추천 |", "|---|---|---|"]
    labels = {"openai": "🔵 OpenAI", "anthropic": "🟠 Anthropic", "google": "🟣 Google"}

    def cell(row):
        if not row:
            return "보류"
        if not isinstance(row["name"], str) or not row["name"].strip():
            raise ValueError("모델 표시명과 버전을 확인하세요.")
        name = escape(" ".join(row["name"].split())).replace("|", "&#124;")
        if not any(char.isdigit() for char in row["name"]):
            name += " (버전 미확인)"
        return f"{name} {row['effort'].title()}"

    for provider, label in labels.items():
        if provider not in result["providers"]:
            continue
        group = result["providers"][provider]
        if provider in connected:
            label += " ✅"
        for tier, title in (("standard", "🛠️ Standard"), ("top", "🧠 Top")):
            lines.append(f"| {label} | {title} | {cell(group['basic'][tier])} |")
            label = ""
        visual = group["visual"]
        main = cell(visual["primary"])
        lines.append(f"| | 🎨 Visual | {main} |")
        if visual["alternative"]:
            alt = cell(visual["alternative"])
            lines.append(f"| | ↳ 대안 모델 | {alt} |")
    if connected:
        lines.extend(["", "✅ 연결을 확인한 공급사입니다. 표시가 없는 공급사는 공개 자료 기준입니다."])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_json", type=Path)
    parser.add_argument("--config", type=Path, help="추천 정책을 읽을 단일 대응표")
    parser.add_argument("--provider", action="append",
                        help="비교할 공급자 ID. 생략하면 OpenAI, Anthropic, Google을 모두 비교합니다.")
    parser.add_argument("--connected", action="append", default=[],
                        help="사용을 확인한 공급자에만 미리보기 표시를 추가합니다. 여러 곳이면 반복합니다.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="설정 적용 전 벤치마크 후보를 Markdown 표로 출력합니다.")
    mode.add_argument("--check", action="store_true", help="계산 전제를 확인하고 미확인 필드와 모델 상태를 출력합니다.")
    args = parser.parse_args()
    try:
        providers = args.provider or ["openai", "anthropic", "google"]
        if args.connected and (not args.preview or not set(args.connected) <= set(providers)):
            parser.error("--connected는 미리보기에 포함된 공급자에만 사용할 수 있습니다.")
        data = json.loads(args.research_json.read_bytes())
        if args.check:
            result = check_snapshot(data, providers, datetime.now(timezone(timedelta(hours=9))).date())
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["ok"] else 1
        mapping, _ = load_config(args.config)
        result = recommend(data, providers,
                           minimum_ratio=standard_min_top_ratio(mapping))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(preview(result, args.connected) if args.preview else json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
