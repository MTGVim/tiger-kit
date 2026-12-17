#!/usr/bin/env python3
"""Prepare and verify a single HTML delivery without modifying the source.

Usage: python3 deliver_page.py source.html delivery.html [--profile gallery]
The delivery must be new. A failed delivery is removed, while source is preserved.
"""
import argparse
from html import unescape
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote

from add_feedback_studio import inject, safe_input
from check_page import Document, static_result
from html_controls import WRITING, embed_local_media, write_html
from package_html import package


def share_markup(source, hosted, *, theme=None):
    if hosted and theme is not None:
        raise ValueError("--theme needs a complete HTML document, not a hosted fragment")
    doc = Document()
    doc.feed(source)
    if doc.export:
        raise ValueError("use the unpackaged source for a feedback-free copy")
    if hosted:
        source = re.sub(r'// tk-export:start\n.*?// tk-export:end', '', source, flags=re.S)
        for name in ("page.js", "html-theme.js"):
            script = (WRITING / "assets" / name).read_text(encoding="utf-8")
            export = script.split("// tk-export:start\n", 1)[1].split("\n// tk-export:end", 1)[0]
            source = source.replace(export, "")
        source = re.sub(r'(?m)^[^{}\n]*\[data-ht-(?:download|export-status|share)\][^{}\n]*\{[^}]*\}\n?', '', source)
        source = re.sub(
            r'<(button|span)\b[^>]*\bdata-ht-(?:download|export-status|share)\b[^>]*>.*?</\1>',
            '', source, flags=re.S | re.I,
        )
        if re.search(r'data-ht-(?:download|export|share)', source):
            raise ValueError("hosted copy requires original HTML without an unrecognized export control")
    share = inject(source, feedback=False, theme=theme)
    if hosted:
        document = re.fullmatch(
            r'\s*(?:<!doctype html>\s*)?<html\b[^>]*>\s*<head\b[^>]*>(.*?)</head>'
            r'\s*<body\b([^>]*)>(.*?)</body>\s*</html>\s*', share, flags=re.S | re.I,
        )
        title = re.search(r'<title>[^<]*</title>', document[1], flags=re.I) if document else None
        if not title:
            raise ValueError("hosted copy requires a complete source document with a title")
        head = document[1][:title.start()] + document[1][title.end():]
        share = f"{title[0]}\n{head}<div{document[2]}>{document[3]}</div>"
    decoded = unquote(unescape(share)).replace(r"\/", "/")
    if re.search(r"(?<![\w+.\-])/(?:Users|home|private|var|tmp|Volumes|mnt|etc|opt)/|(?:^|[^\w])[a-z]:[\\/]|file://|<!--\s*feedback-studio\s*-->", decoded, re.I):
        raise ValueError("sharing copy contains a local path or feedback studio; clean the original source")
    return share


def deliver(source: Path, output: Path, owner_skill=None, source_path=None, *,
            no_feedback=False, hosted_fragment=False, profile="report", theme=None) -> None:
    if profile not in ("report", "gallery"):
        raise ValueError("expected report or gallery profile")
    if profile == "gallery":
        if no_feedback:
            raise ValueError("gallery delivery requires the feedback studio")
        source = Path(safe_input(source))
    if hosted_fragment and not no_feedback:
        raise ValueError("--hosted-fragment requires --no-feedback")
    if no_feedback and (owner_skill is not None or source_path is not None):
        raise ValueError("--no-feedback cannot forward an owner or an editable source path")
    source = source.resolve(strict=True)
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise ValueError("delivery already exists; choose a new output path")
    if source == output:
        raise ValueError("delivery must differ from source")
    if not output.parent.is_dir() or output.resolve() != output:
        raise ValueError("delivery parent must be an existing regular directory")
    if output.suffix.lower() != ".html":
        raise ValueError("delivery output must be .html")

    if owner_skill is not None and not re.fullmatch(r'tk-[a-z0-9]+(?:-[a-z0-9]+)*', owner_skill):
        raise ValueError("owner-skill must be an exact tk-* skill name")
    editable_source = safe_input(source_path) if source_path is not None else None
    markup = embed_local_media(source.read_text(encoding="utf-8"), source.parent)
    if no_feedback:
        delivery = share_markup(markup, hosted_fragment, theme=theme)
    else:
        delivery = inject(markup, owner=owner_skill, source=editable_source, theme=theme)
    doc = Document()
    doc.feed(delivery)
    if profile == "gallery" and doc.built_report:
        raise ValueError("use the report profile for build_page.py output")

    # Package and check privately. Publish the checked inode without replacing a competing file.
    with tempfile.TemporaryDirectory(prefix=".delivery-", dir=output.parent) as work:
        staged = Path(work) / output.name
        write_html(staged, delivery)
        if doc.download:
            for check in (False, True):
                package(staged.parent, [output.name], output.name, check=check, link_root=output.parent)
        result = static_result(output, staged.read_bytes(), profile, not no_feedback)
        if not result["static_errors"]:
            os.link(staged, output)
    receipt = json.dumps(result, ensure_ascii=False, indent=2)
    if result["static_errors"]:
        print(receipt)
        raise ValueError("static checks failed")
    try:
        print(receipt, flush=True)
    except OSError as error:
        raise OSError(f"verified delivery saved at {output}, but receipt output failed") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("--profile", choices=("report", "gallery"), default="report",
                        help="report for builder output, gallery for hand-authored single pages")
    parser.add_argument("--theme", choices=("system", "light", "dark"), help="generation default for a complete page")
    parser.add_argument("--owner-skill", help="originating tk-* workflow for feedback")
    parser.add_argument("--source-path", type=Path, help="editable manuscript forwarded to feedback studio")
    parser.add_argument("--no-feedback", action="store_true", help="keep the shared controls without feedback or editable source context")
    parser.add_argument("--hosted-fragment", action="store_true", help="with --no-feedback, emit title-first hosted HTML without export and document wrappers")
    args = parser.parse_args()
    try:
        deliver(args.source, args.delivery, args.owner_skill, args.source_path,
                no_feedback=args.no_feedback, hosted_fragment=args.hosted_fragment, profile=args.profile, theme=args.theme)
    except (OSError, ValueError) as error:
        parser.exit(1, f"delivery failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
