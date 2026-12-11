#!/usr/bin/env python3
"""Forward the legacy maintenance command to the installed tk-tts package."""

import os
from pathlib import Path
import sys


def main():
    package = Path(__file__).resolve().parents[4] / "tk-tts"
    manifest = package / "SKILL.md"
    target = package / "references/tts/scripts/supertonic3.py"
    for path in (manifest, target):
        if path.resolve() != path or not path.is_file():
            sys.exit("The matching tk-tts package is required for Supertonic maintenance.")
    frontmatter = manifest.read_text(encoding="utf-8").split("---", 2)
    if len(frontmatter) != 3 or frontmatter[0] or "name: tk-tts" not in frontmatter[1].splitlines():
        sys.exit("The installed Supertonic maintenance owner is not tk-tts.")
    os.execv(sys.executable, [sys.executable, "-B", str(target), *sys.argv[1:]])


if __name__ == "__main__":
    main()
