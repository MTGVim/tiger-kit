#!/usr/bin/env python3
"""Prepare and verify a one-page report delivery without modifying the source.

Usage: python3 deliver_page.py source.html delivery.html
The delivery must be new. A failed delivery is removed, while source is preserved.
"""
import argparse
from html import unescape
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

from add_feedback_studio import inject
from check_page import Document
from html_controls import WRITING, write_html


def share_markup(source, hosted):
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
    share = inject(source, feedback=False)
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
            no_feedback=False, hosted_fragment=False) -> None:
    if hosted_fragment and not no_feedback:
        raise ValueError("--hosted-fragment requires --no-feedback")
    if no_feedback and (owner_skill is not None or source_path is not None):
        raise ValueError("--no-feedback cannot forward an owner or an editable source path")
    source = source.resolve(strict=True)
    output = output.absolute()
    if output.exists():
        raise ValueError("delivery already exists; choose a new output path")
    if source == output:
        raise ValueError("delivery must differ from source")
    if not output.parent.is_dir() or output.parent.is_symlink():
        raise ValueError("delivery parent must be an existing regular directory")
    if output.suffix.lower() != ".html":
        raise ValueError("delivery output must be .html")
    scripts = Path(__file__).resolve().parent

    def run(script, *args):
        subprocess.run([sys.executable, str(scripts / script), *map(str, args)], check=True)

    created = False
    try:
        context_args = []
        if owner_skill is not None:
            context_args.extend(["--owner-skill", owner_skill])
        if source_path is not None:
            context_args.extend(["--source-path", source_path])
        if no_feedback:
            write_html(output, share_markup(source.read_text(encoding="utf-8"), hosted_fragment))
        else:
            run("add_feedback_studio.py", "--input", source, "--output", output, *context_args)
        created = True
        doc = Document()
        doc.feed(output.read_text(encoding="utf-8"))
        if doc.download:
            run("package_html.py", "--root", output.parent, "--name", output.name, output.name)
            run("package_html.py", "--root", output.parent, "--name", output.name, "--check", output.name)
        studio_check = "--allow-no-feedback-studio" if no_feedback else "--require-feedback-studio"
        run("check_page.py", output, "--profile", "report", studio_check)
    except (subprocess.CalledProcessError, OSError, ValueError):
        if created and output.exists() and output.is_file() and not output.is_symlink():
            output.unlink()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("--owner-skill", help="originating tk-* workflow for feedback")
    parser.add_argument("--source-path", type=Path, help="editable manuscript forwarded to feedback studio")
    parser.add_argument("--no-feedback", action="store_true", help="keep the shared controls without feedback or editable source context")
    parser.add_argument("--hosted-fragment", action="store_true", help="with --no-feedback, emit title-first hosted HTML without export and document wrappers")
    args = parser.parse_args()
    try:
        deliver(args.source, args.delivery, args.owner_skill, args.source_path,
                no_feedback=args.no_feedback, hosted_fragment=args.hosted_fragment)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"delivery failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
