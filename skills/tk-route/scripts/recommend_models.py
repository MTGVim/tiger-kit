"""Calculate read-only recommendation candidates from a tk-route research snapshot."""

import argparse
from decimal import Decimal
import json
from html import escape
from pathlib import Path
from statistics import median

from render_comparison import FAMILIES, validate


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


def next_top(frontier, standard):
    if standard is None:
        return None
    return next((row for row in frontier if row["cost"] > standard["cost"]
                 and row["score"] > standard["score"]), None)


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
        "coding_evidence": coding or None,
    }


def pair(standard, top, reason):
    return {
        "standard": candidate(standard), "top": candidate(top), "reason": reason,
        "top_delta": {"cost": str(top["cost"] - standard["cost"]),
                      "score": top["score"] - standard["score"]} if top else None,
    }


def performance_pair(rows, standard, top):
    """Compare knowledge gains against the proposed performance Standard."""
    if standard is None:
        return pair(None, None, "no_standard_above_median")
    base = next((r for r in rows if r["model"] == standard["model"]
                 and r["effort"] == "high" and r["score"] > standard["score"]), standard)
    if base.get("accuracy") is None:
        return pair(standard, top, "missing_accuracy")
    better = [r for r in rows if r.get("accuracy") is not None
              and r["accuracy"] > base["accuracy"]]
    if not better:
        return pair(standard, top, "no_knowledge_gain")

    def rank(r):
        gain = Decimal(str(r["accuracy"])) - Decimal(str(base["accuracy"]))
        delta = r["cost"] - base["cost"]
        return (delta > 0, -gain / delta if delta > 0 else 0,
                -gain, r["cost"], r.get("minutes") or float("inf"), r["model"], r["effort"])

    return pair(base, min(better, key=rank), "selected")


def select(data, provider):
    rows = measured_rows(data, provider)
    if not rows:
        return {
            "cost_median": None, "score_median": None,
            "basic": pair(None, None, "no_measured_rows"),
            "performance": pair(None, None, "no_measured_rows"),
            "session_default_candidate": None,
        }

    cost_median = median(row["cost"] for row in rows)
    score_median = median(row["score"] for row in rows)
    premium = PREMIUM_FAMILIES.get(provider, set())
    frontier = pareto(row for row in rows if not premium.intersection(row["model"].split("-")))

    standard = next((row for row in frontier if row["score"] >= score_median), None)
    top = next_top(frontier, standard)
    return {
        "cost_median": str(cost_median), "score_median": score_median,
        "basic": pair(standard, top, "selected" if top else
                      "no_higher_candidate" if standard else "no_standard_above_median"),
        "performance": performance_pair(rows, standard, top),
        "session_default_candidate": candidate(standard),
    }


def visual(data, provider):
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
        winners.append(current)

    dates = {selected[r["model"]].get("releaseDate") for r in winners}
    result["missing_release_dates"] = sorted(mid for mid, m in selected.items() if not m.get("releaseDate"))
    result["release_priority"] = None not in dates and len(dates) > 1
    if result["release_priority"]:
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


def recommend(data, providers):
    _, available = validate(data)
    missing = set(providers) - available.keys()
    if missing:
        raise ValueError("providers not present in snapshot: " + ", ".join(sorted(missing)))
    if data.get("scope") not in ("subscriptions", "recommendation"):
        raise ValueError("expected a subscription or recommendation snapshot")
    return {"collected_at": data["collected_at"], "benchmark": data["benchmark"],
            "providers": {provider: {**select(data, provider), "visual": visual(data, provider)}
                          for provider in sorted(set(providers))}}


def preview(result, connected=()):
    """Render benchmark candidates only. The host checks eligibility before proposing edits."""
    lines = ["| 공급사 | 티어 | 기본 | 고성능 |", "|---|---|---|---|"]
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
            basic = cell(group["basic"][tier])
            high = cell(group["performance"][tier])
            lines.append(f"| {label} | {title} | {basic} | {high} |")
            label = ""
        visual = group["visual"]
        main = cell(visual["primary"])
        lines.append(f"| | 🎨 Visual | {main} | {main} |")
        if visual["alternative"]:
            alt = cell(visual["alternative"])
            lines.append(f"| | ↳ 대안 | {alt} | {alt} |")
    if connected:
        lines.extend(["", "✅ 연결을 확인한 공급사입니다. 표시가 없는 공급사는 공개 자료 기준입니다."])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_json", type=Path)
    parser.add_argument("--provider", action="append",
                        help="비교할 공급자 ID. 생략하면 OpenAI, Anthropic, Google을 모두 비교합니다.")
    parser.add_argument("--connected", action="append", default=[],
                        help="사용을 확인한 공급자에만 미리보기 표시를 추가합니다. 여러 곳이면 반복합니다.")
    parser.add_argument("--preview", action="store_true", help="설정 적용 전 벤치마크 후보를 Markdown 표로 출력합니다.")
    args = parser.parse_args()
    try:
        providers = args.provider or ["openai", "anthropic", "google"]
        if args.connected and (not args.preview or not set(args.connected) <= set(providers)):
            parser.error("--connected는 미리보기에 포함된 공급자에만 사용할 수 있습니다.")
        result = recommend(json.loads(args.research_json.read_bytes()), providers)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(preview(result, args.connected) if args.preview else json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
