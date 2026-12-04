#!/usr/bin/env python3
"""Build a motion studio from a self-contained explainer HTML with no custom playback UI."""
import argparse
import base64
import html
import io
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

def b64(data):
    return base64.b64encode(data).decode("ascii")

def build(source, engaging=False):
    if not re.search(r'<meta\s+[^>]*charset\s*=\s*["\']?utf-8', source, re.I):
        raise ValueError("source must declare UTF-8")
    if not re.search(r'</body\s*>', source, re.I):
        raise ValueError("source must contain a closing body tag")
    if 'tk-motion-player' in source:
        raise ValueError("source already contains a motion player")
    player = (HERE / "player.js").read_text(encoding="utf-8").replace("__TK_LOOP__", "true" if engaging else "false")
    clean = re.sub(r'</body\s*>', lambda m: '<script>' + player + '</script>' + m[0], source, count=1, flags=re.I)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("scene.html", source)
        z.writestr("standalone.html", clean)
        z.writestr("README.txt", "Self-contained scene and playable standalone HTML. Embedded resources retain their original licenses.")
    template = (HERE / "studio.html").read_text(encoding="utf-8")
    return template.replace("__TK_SHARE_B64__", b64(clean.encode("utf-8"))).replace("__TK_ZIP_B64__", b64(archive.getvalue()))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--format", choices=["explainer-default", "explainer-engaging", "explainer-high-energy", "motion-broll"], required=True)
    a = p.parse_args()
    if a.source.resolve() == a.output.resolve():
        p.error("output must differ from source")
    result = build(a.source.read_text(encoding="utf-8"), a.format == "explainer-engaging")
    with a.output.open("x", encoding="utf-8") as f:
        f.write(result)

if __name__ == "__main__":
    main()
