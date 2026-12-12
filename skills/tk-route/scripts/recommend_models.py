"""Calculate read-only recommendation candidates from a tk-route research snapshot."""

import argparse
from decimal import Decimal
import json
from pathlib import Path
from statistics import median

from render_comparison import validate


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


def measured_rows(data, provider):
    return [
        {**row, "model": model["id"], "cost": Decimal(str(row["cost"]))}
        for model in data["models"]
        if model["provider"] == provider
        for row in model["rows"]
        if row["effort"] in EFFORTS and row.get("subscription")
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


def recommend(data, providers):
    _, available = validate(data)
    missing = set(providers) - available.keys()
    if missing:
        raise ValueError("providers not present in snapshot: " + ", ".join(sorted(missing)))
    if data.get("scope") not in ("subscriptions", "recommendation"):
        raise ValueError("expected a subscription or recommendation snapshot")
    return {"collected_at": data["collected_at"], "benchmark": data["benchmark"],
            "providers": {provider: select(data, provider) for provider in sorted(set(providers))}}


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
