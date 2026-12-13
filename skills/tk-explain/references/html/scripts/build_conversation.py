#!/usr/bin/env python3
"""Prepare conversation fragments for the common HTML builder."""
import argparse
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import re


def render_message(message, image):
    role = message["role"]
    speaker = {"ai": "AI", "user": "사용자"}[role]
    when = escape(message["timestamp"], quote=True)
    clock = escape(message["time"])
    body = message["html"]
    alt = message.get("screenshot")
    if alt:
        if image is None:
            raise ValueError("a screenshot message requires --screenshot")
        body += (
            '<details class="chat-preview"><summary>화면 캡처 보기</summary>'
            f'<figure><img src="{image}" alt="{escape(alt, quote=True)}"></figure></details>'
        )
    return (
        f'<li class="message from-{role}">'
        f'<div class="message-meta"><span class="speaker">{speaker}</span>'
        f'<time datetime="{when}">{clock}</time></div>'
        f'<div class="bubble">{body}</div></li>'
    )


def build(data, output, screenshot=None):
    image = None
    if screenshot is not None:
        mime = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
        image = f'data:{mime[screenshot.suffix.lower()]};base64,{b64encode(screenshot.read_bytes()).decode()}'
    manuscript = [f'# {data["title"]}', data["subtitle"], ""]
    fragments = {}
    for section in data["sections"]:
        key = section["id"]
        if not re.fullmatch(r"[a-z][a-z0-9-]*", key) or key in fragments:
            raise ValueError(f"invalid or repeated conversation section id: {key}")
        manuscript.extend([f'## {section["title"]} {{#{key}}}', "", f"[[figure:{key}]]", ""])
        messages = "\n".join(render_message(message, image) for message in section["messages"])
        fragments[key] = f'<div class="chat-log"><ol class="messages">\n{messages}\n</ol></div>\n'
    if not fragments:
        raise ValueError("the conversation needs at least one section")
    output.mkdir()
    figures = output / "figures"
    figures.mkdir()
    (output / "manuscript.md").write_text("\n".join(manuscript), encoding="utf-8")
    for key, fragment in fragments.items():
        (figures / f"{key}.html").write_text(fragment, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="trusted JSON with title, subtitle, sections, and messages")
    parser.add_argument("output", type=Path, help="new directory for the manuscript and fragments")
    parser.add_argument("--screenshot", type=Path, help="local still image to embed in a marked message")
    args = parser.parse_args()
    try:
        build(json.loads(args.input.read_text(encoding="utf-8")), args.output, args.screenshot)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"conversation build failed: {error}\n")


if __name__ == "__main__":
    main()
