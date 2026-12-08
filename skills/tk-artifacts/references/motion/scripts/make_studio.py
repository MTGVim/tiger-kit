#!/usr/bin/env python3
"""Build a motion studio from a self-contained explainer HTML with no custom playback UI."""
import argparse
import base64
import json
import io
import re
import runpy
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
    theme = (HERE.parents[3] / "tk-doctor/references/writing/assets/html-theme.css").read_text(encoding="utf-8")
    # Reuse only the shared token declarations inside the player shadow tree;
    # full document CSS would otherwise interfere with authored scene layout.
    tokens = theme.split("* { box-sizing:", 1)[0].replace(":root", ":host")
    player_css = tokens + """
:host{position:fixed;bottom:0;left:0;right:0;z-index:2147482000}
.controls{display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding:10px;background:var(--panel);color:var(--text);border-top:1px solid var(--line);font:var(--font-small)/1.5 var(--font-family);box-shadow:var(--shadow)}
button,select{min-height:40px;padding:6px 12px;border:1px solid var(--line-strong);border-radius:var(--radius-control);background:var(--panel);color:var(--text);font:inherit}
button:hover,select:hover{background:var(--hover)}button{cursor:pointer}
input{accent-color:var(--accent);min-width:0}input[type=range]{min-width:80px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
"""
    player = (HERE / "player.js").read_text(encoding="utf-8").replace("__TK_LOOP__", "true" if engaging else "false")
    player = player.replace("__TK_PLAYER_CSS__", json.dumps(player_css, ensure_ascii=False))
    clean = re.sub(r'</body\s*>', lambda m: '<script>' + player + '</script>' + m[0], source, count=1, flags=re.I)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("scene.html", source)
        z.writestr("standalone.html", clean)
        z.writestr("README.txt", "Self-contained scene and playable standalone HTML. Embedded resources retain their original licenses.")
    template = (HERE / "studio.html").read_text(encoding="utf-8")
    page = template.replace("__TK_THEME_CSS__", theme).replace("__TK_SHARE_B64__", b64(clean.encode("utf-8"))).replace("__TK_ZIP_B64__", b64(archive.getvalue()))

    controls = runpy.run_path(str(HERE.parents[3] / "tk-doctor/references/writing/scripts/html_controls.py"))
    return controls["assemble_delivery_shell"](page, owner="tk-artifacts")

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
