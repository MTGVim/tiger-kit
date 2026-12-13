"""Calculate read-only recommendation candidates from a tk-route research snapshot."""

import argparse
from decimal import Decimal
import json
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
        {**row, "model": model["id"], "cost": Decimal(str(row["cost"]))}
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
        "model": row["model"], "effort": row["effort"],
        "cost": str(row["cost"]), "score": row["score"],
        "coding_evidence": coding or None,
    }


def pair(standard, top, reason):
    return {
        "standard": candidate(standard), "top": candidate(top), "reason": reason,
        "top_delta": {"cost": str(top["cost"] - standard["cost"]),
                      "score": top["score"] - standard["score"]} if top else None,
    }


def select(data, provider):
    rows = measured_rows(data, provider)
    if not rows:
        return {
            "cost_median": None, "score_median": None,
            "basic": pair(None, None, "no_measured_rows"),
            "savings": pair(None, None, "no_measured_rows"),
            "session_default_candidate": None,
        }

    cost_median = median(row["cost"] for row in rows)
    score_median = median(row["score"] for row in rows)
    premium = PREMIUM_FAMILIES.get(provider, set())
    frontier = pareto(row for row in rows if not premium.intersection(row["model"].split("-")))

    standard = next((row for row in frontier if row["score"] >= score_median), None)
    top = next_top(frontier, standard)
    savings_standard = savings_top = None
    savings_reason = "no_basic_pair"
    if standard is not None and top is not None:
        eligible = [row for row in frontier if row["cost"] <= cost_median
                    and row["cost"] < standard["cost"]]
        savings_standard = max(eligible, key=lambda row: row["score"], default=None)
        savings_top = next_top(frontier, savings_standard)
        if savings_top is not None and savings_top["cost"] <= top["cost"]:
            savings_reason = "selected"
        else:
            savings_standard = savings_top = None
            savings_reason = "no_cheaper_pair"

    return {
        "cost_median": str(cost_median), "score_median": score_median,
        "basic": pair(standard, top, "selected" if top else
                      "no_higher_candidate" if standard else "no_standard_above_median"),
        "savings": pair(savings_standard, savings_top, savings_reason),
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

    cost = median(r["cost"] for r in rows)
    score = median(Decimal(str(r["score"])) for r in rows)
    result.update(cost_median=str(cost), score_median=float(score))
    # Equal points on different models may have different release dates.
    frontier = [r for r in rows if not any(
        other["cost"] <= r["cost"] and other["score"] >= r["score"]
        and (other["cost"], other["score"]) != (r["cost"], r["score"])
        for other in rows)]

    def span(values):
        return max(values) - min(values) or Decimal(1)

    cost_range = span([r["cost"] for r in rows])
    score_range = span([Decimal(str(r["score"])) for r in rows])

    def distance(r):
        return (max(0, r["cost"] - cost) / cost_range
                + max(0, score - Decimal(str(r["score"]))) / score_range)

    minimum = min(map(distance, frontier))
    pool = [r for r in frontier if distance(r) == minimum]
    result["reason"] = "nearest" if minimum else "within_medians"
    dates = {selected[r["model"]].get("releaseDate") for r in pool}
    result["missing_release_dates"] = sorted(mid for mid, m in selected.items() if not m.get("releaseDate"))
    if None not in dates and len(dates) > 1:
        pool = [r for r in pool if selected[r["model"]]["releaseDate"] == max(dates)]
        result["release_priority"] = True

    def efficiency(r):
        return (-Decimal(str(r["score"])) / r["cost"], *sort_key(r))

    model = min(pool, key=efficiency)["model"]
    eligible = [r for r in pool if r["model"] == model]
    primary = min(eligible, key=lambda r: (-r["score"], sort_key(r)))
    levels = {r["effort"]: r for r in rows if r["model"] == model}
    if (len(levels) == 3 and primary["effort"] == "high" and levels["medium"] in eligible
            and levels["low"]["score"] < levels["medium"]["score"] < levels["high"]["score"]
            and levels["low"]["cost"] < levels["medium"]["cost"] < levels["high"]["cost"]):
        def slope(a, b):
            return (b["cost"] - a["cost"]) / (Decimal(str(b["score"])) - Decimal(str(a["score"])))
        low, medium, high = levels["low"], levels["medium"], levels["high"]
        if slope(medium, high) >= 2 * slope(low, medium):
            primary = medium
    alternative = min((r for r in frontier if r is not primary), key=efficiency, default=None)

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_json", type=Path)
    parser.add_argument("--provider", action="append", required=True,
                        help="설정이 확인된 공급자 ID. 여러 공급자는 옵션을 반복합니다.")
    args = parser.parse_args()
    try:
        result = recommend(json.loads(args.research_json.read_bytes()), args.provider)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
