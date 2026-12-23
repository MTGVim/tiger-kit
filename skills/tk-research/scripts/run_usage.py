#!/usr/bin/env python3
"""Read time, cost and token totals of comparison runs from `claude -p` JSON or
stream-json logs and `codex exec --json` logs. Read-only."""

import argparse
import json
import re
from pathlib import Path

EVENT = re.compile(r'"(?:type|subtype)":\s*"(?:init|result|thread\.started|turn\.completed)"|"tool":\s*"spawn_agent"')


def events(path):
    with path.open(encoding="utf-8") as lines:
        for number, line in enumerate(lines, 1):
            if not EVENT.search(line):  # skip megabytes of tool output without parsing it
                continue
            try:
                row = json.loads(line)
            except ValueError:
                raise ValueError(f"{path}:{number}: 잘린 JSON 줄") from None
            for row in row if isinstance(row, list) else [row]:  # --output-format json --verbose is one array
                kind = row.get("type")
                if kind == "system" and row.get("subtype") == "init":
                    yield "start", row["session_id"], None
                elif kind == "thread.started":
                    yield "start", row["thread_id"], None
                elif kind == "result":
                    yield "claude", row["session_id"], row
                elif kind == "turn.completed":
                    yield "codex", None, row["usage"]
                elif kind == "item.completed" and row["item"].get("tool") == "spawn_agent":
                    yield "child", None, None


def claude_total(row):
    models = row["modelUsage"].values()
    total = lambda key: sum(model.get(key, 0) for model in models)
    return {"tokens": total("inputTokens") + total("cacheCreationInputTokens") + total("outputTokens"),
            "cache_read": total("cacheReadInputTokens"), "output": total("outputTokens"),
            "cost": row["total_cost_usd"]}


def codex_total(usage):
    cached = usage["cached_input_tokens"]
    return {"tokens": usage["input_tokens"] - cached + usage["output_tokens"],
            "cache_read": cached, "output": usage["output_tokens"]}


def latest(totals):
    """A resumed session reports running totals, so the last one is the whole run."""
    for before, after in zip(totals, totals[1:]):
        if any(after[key] < before[key] for key in after):
            raise ValueError("뒤 결과의 누적값이 앞보다 작음. 로그를 실행한 순서대로 넘겼는지 확인")
    return totals[-1]


def claude_run(rows):
    totals = [claude_total(row) for row in rows]
    whole = latest(totals)
    for before, after, row in zip(totals, totals[1:], rows[1:]):
        if row["usage"]["output_tokens"] > after["output"] - before["output"]:
            raise ValueError("이어서 실행한 결과가 누적값이 아님. 결과별 값을 직접 확인")
    return {"time": sum(row["duration_ms"] for row in rows) / 1000, **whole}


def codex_run(rows):
    return latest([codex_total(row) for row in rows])


def summary(run):
    if run.get("child"):
        raise ValueError("Codex 하위 에이전트의 사용량이 이 로그에 없음. 자식 세션 기록에서 확인")
    if any(len(results) != 1 for _, results in run["turns"]):
        # Codex releases also differ on whether a second turn repeats the running total.
        raise ValueError("시작마다 결과가 하나씩 있지 않음(중단됐거나 진행 중)")
    kind = run["turns"][0][0]
    rows = [results[0] for _, results in run["turns"]]
    total = (claude_run if kind == "claude" else codex_run)(rows)
    failed = [bool(row.get("is_error")) for row in rows]
    return {"status": "error" if failed[-1] else "completed",
            "measured": {key: total.pop(key) for key in ("time", "cost", "tokens") if key in total},
            "detail": total, "results": len(rows), "failed_results": sum(failed),
            "models": sorted({model for row in rows for model in row.get("modelUsage", ())})}


def collect(paths):
    names = [path.stem for path in paths]
    runs, output = {}, []
    for path in paths:
        name = path.stem if names.count(path.stem) == 1 else str(path)
        current = None
        for kind, session, row in events(path):
            if kind == "start" or (kind == "claude" and current is None):  # --output-format json has no start line
                current = runs.setdefault(session, {"id": name, "turns": []})
                current["turns"].append([None, []])
            if kind != "start":
                if current is None:
                    raise ValueError(f"{path}: 시작 줄 없이 결과가 나옴")
                if kind == "child":
                    current["child"] = True
                else:
                    current["turns"][-1][0] = kind
                    current["turns"][-1][1].append(row)
        if current is None:
            output.append({"id": name, "reason": "claude -p나 codex exec의 JSON 로그가 아님"})
    for run in runs.values():
        try:
            output.append({"id": run["id"], **summary(run)})
        except KeyError as error:
            output.append({"id": run["id"], "reason": f"로그에 {error} 필드가 없음"})
        except ValueError as error:
            output.append({"id": run["id"], "reason": str(error)})
    return output


def text(run):
    if "reason" in run:
        return f"{run['id']}: 미산정 · {run['reason']}"
    value = {**run["measured"], **run["detail"]}
    parts = [run["status"]]
    if "time" in value:
        parts.append(f"{value['time']:.0f}초")
    if "cost" in value:
        parts.append(f"${value['cost']:.4f}")
    parts.append(f"캐시 제외 {value['tokens']} · 캐시 읽기 {value['cache_read']} · 출력 {value['output']}")
    if run["results"] > 1:
        parts.append(f"결과 {run['results']}개 중 오류 {run['failed_results']}개")
    return f"{run['id']}: " + " · ".join(parts + run["models"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path,
                        help="logs in the order they ran; logs of one resumed session become one run")
    parser.add_argument("--json", action="store_true", help="print every run as JSON")
    args = parser.parse_args()
    try:
        runs = collect(args.logs)
    except KeyError as error:
        parser.exit(2, f"로그의 시작·결과 줄에 {error} 필드가 없음\n")
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(runs, ensure_ascii=False, indent=1) if args.json else "\n".join(map(text, runs)))
    return any("reason" in run for run in runs)


if __name__ == "__main__":
    raise SystemExit(main())
