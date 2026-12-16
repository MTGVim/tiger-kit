"""Draw the structured review boards used by the PR comic builder."""

from html import escape
import re
from unicodedata import east_asian_width


GREEN, RED, AMBER, MUTED = "#0b7a5c", "#c2361f", "#a35a00", "#545267"
LEFT, WIDTH = 36, 848
CODE_COLUMNS = 51  # 22px Menlo로 줄 번호 뒤 690px 안에 들어가는 열 수


def text_width(value):
    return sum(2 if east_asian_width(char) in "WF" else 1 for char in value)


def code_text(x, y, value):
    return (f'<text x="{x}" y="{y}" font-family="Menlo,monospace" font-size="22" '
            f'xml:space="preserve">{escape(value)}</text>')


def code_lines(source, width):
    lines = [""]
    for char in source.expandtabs(4):
        if text_width(lines[-1] + char) > width:
            lines.append("")
        lines[-1] += char
    return lines


def wrap_code(source):
    lines = [""]
    for part in re.findall(r"\s|\S+", source.expandtabs(4)):
        if text_width(part) > 54:
            raise ValueError("코드에서 공백 없는 구절이 보드 폭(54열)을 넘습니다. 줄을 요약하세요.")
        if text_width(lines[-1] + part) > 54:
            lines.append("")
        lines[-1] += part
    return lines


def render(board, rect, text, ink, report=None):
    if not isinstance(board, dict):
        raise ValueError("board는 객체여야 합니다.")
    kind = board.get("type")
    title = board.get("title")
    body = []
    y = 76
    if title:
        body.append(text(56, y + 27, title, 24, 808))
        y += 46
    if kind == "diff":
        path = board["path"]
        body.append(f'<g aria-label="{escape(path, quote=True)}">')
        for line in code_lines(path, 59):
            body.append(code_text(56, y + 25, line))
            y += 32
        body.append("</g>")
        if board.get("stat"):
            body.append(text(56, y + 25, board["stat"], 22, 808, MUTED))
            y += 35
        body.append(rect(40, y, 840, 35, "#ddf4ff", 0))
        body.append(text(56, y + 25, board.get("hunk", "@@"), 22, 808, MUTED))
        y += 35
    if kind in ("diff", "code"):
        code_indices = []
        longest = 0
        for line_number, row in enumerate(board["rows"], 1):
            if kind == "diff":
                sign, number, source, note = row
                fill = {"+": "#e6ffec", "-": "#ffebe9", " ": "#ffffff", "…": "#ddf4ff"}.get(sign)
                if fill is None or (sign == "+" and number is None):
                    raise ValueError("diff 줄의 종류와 추가 줄 번호를 확인하세요.")
                gutter = f'{number if number is not None else ""} {sign}'
            else:
                source, note = row
                fill = "#fff3c8" if note else "#f6f8fa"
                gutter = ""
            number_present = kind == "diff" and number is not None
            if number_present and (type(number) is not int or not 1 <= number <= 999999):
                raise ValueError("diff 줄 번호는 양의 정수여야 합니다.")
            try:
                if not isinstance(source, str):
                    raise ValueError("코드에 문자열을 넣으세요.")
                if "\n" in source or "\r" in source:
                    raise ValueError("코드는 실제 줄마다 하나씩 기록하세요.")
                lines = wrap_code(source or ("…" if kind == "diff" and sign == "…" else ""))
            except ValueError as error:
                if report is None:
                    raise ValueError(f"코드 {line_number}행 · {error}") from None
                report(f"코드 {line_number}행 · {error}")
                lines = [""]
            height = 34 * (len(lines) + bool(note))
            body.append(rect(40, y, 840, height, fill, 0))
            body.append(code_text(56, y + 25, gutter))
            for offset, line in enumerate(lines):
                longest = max(longest, text_width(line.rstrip()))
                code_indices.append(len(body))
                body.append(code_text(170, y + 25 + 34 * offset, line))
            if note:
                body.append(text(170, y + height - 9, note, 22, 690, MUTED))
            y += height
        if longest > CODE_COLUMNS:
            # 같은 보드의 들여쓰기와 열을 맞추고 줄 번호와 메모는 그대로 둔다.
            transform = f"translate(170 0) scale({CODE_COLUMNS / longest} 1) translate(-170 0)"
            for index in code_indices:
                body[index] = f'<g transform="{transform}">{body[index]}</g>'
    elif kind == "review_order":
        for number, path, stat, reason in board["rows"]:
            if number is None:
                body.append(text(56, y + 25, path, 22, 808))
                y += 36
                continue
            body.append(text(56, y + 25, f"{number}.", 22, 40))
            body.append(f'<g aria-label="{escape(path, quote=True)}">')
            for line in code_lines(path, 56):
                body.append(code_text(102, y + 25, line))
                y += 31
            body.append("</g>")
            body.append(text(102, y + 24, f"{stat} · {reason}", 22, 762, MUTED))
            y += 39
    elif kind == "window":
        for item in board["items"]:
            style = item["type"]
            label = item.get("label", item.get("text", ""))
            baseline = y + 32
            if style == "window":
                body.append(text(56, baseline, item["title"], 24, 808))
            elif style == "row":
                chip = item.get("chip") or {"text": item["value"], "tone": item.get("tone")}
                fill, color = {"ok": ("#d8f5e8", GREEN), "warn": ("#ffe9b3", AMBER),
                               "bad": ("#ffe0d9", RED)}.get(chip.get("tone"), ("#eef0f6", ink))
                body.append(text(56, baseline, label, 22, 270))
                body.append(rect(340, y + 5, 524, 37, fill, 18))
                body.append(text(602, baseline, chip["text"], 22, 490, color, True))
            elif style in ("checkbox", "check"):
                if style == "check":
                    if type(item.get("ok")) is not bool:
                        raise ValueError("check의 ok는 true 또는 false여야 합니다.")
                    label = ("✓  " if item["ok"] else "×  ") + label
                    body.append(text(56, baseline, label, 22, 808, GREEN if item["ok"] else RED))
                else:
                    state = item.get("state", "dashed" if item.get("dashed") else "empty")
                    if state not in ("empty", "dashed"):
                        raise ValueError("checkbox의 state는 empty 또는 dashed여야 합니다.")
                    dash = ' stroke-dasharray="4 3"' if state == "dashed" else ""
                    body.append(f'<rect x="57" y="{y + 12}" width="22" height="22" rx="4" '
                                f'fill="#fff" stroke="{ink}" stroke-width="2"{dash}/>')
                    body.append(text(94, baseline, label, 22, 770))
            elif style == "radio":
                options = item["options"]
                if not isinstance(options, list) or not options or item.get("selected") not in options:
                    raise ValueError("radio의 선택값을 options에 넣으세요.")
                width = 808 / len(options)
                for column, option in enumerate(options):
                    x = 56 + width * column
                    dot = "●" if option == item["selected"] else "○"
                    body.append(text(x, baseline, f"{dot}  {option}", 22, width - 12))
            elif style == "input":
                body.append(text(56, baseline, label, 22, 270))
                body.append(rect(340, y + 5, 524, 37, "#f4f2fa", 8, 2))
                body.append(text(356, baseline, item["value"], 22, 492))
            elif style == "button":
                primary = item.get("primary", False)
                body.append(rect(56, y + 5, 250, 37, ink if primary else "#fff", 8, 2))
                body.append(text(181, baseline, label, 22, 224, "white" if primary else ink, True))
            elif style == "arrow":
                body.append(text(56, baseline, f'{label} → {item["to"]}', 22, 808))
            else:
                raise ValueError(f"알 수 없는 위젯입니다. {style}")
            y += 48
    else:
        raise ValueError(f"알 수 없는 보드입니다. {kind}")
    if not board.get("items" if kind == "window" else "rows"):
        raise ValueError("보드에 표시할 항목을 넣으세요.")
    return rect(LEFT, 66, WIDTH, y - 54, "#fff", 12, 3) + "".join(body), y + 24
