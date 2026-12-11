#!/usr/bin/env python3
"""Build a local UI layout comparison from measured screen regions."""
import argparse
import base64
import json
import math
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
WRITING = PACKAGE.parent / "tk-explain/references/html"


def text(value):
    if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
        raise ValueError("labels must be nonempty single-line strings")


def load(manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    text(data["title"])
    if not isinstance(data["scenes"], list) or not data["scenes"]:
        raise ValueError("at least one scene is required")
    for scene in data["scenes"]:
        text(scene["label"])
        if not isinstance(scene["frames"], list) or not 2 <= len(scene["frames"]) <= 3:
            raise ValueError("each scene must have two or three comparison frames")
        for frame in scene["frames"]:
            text(frame["label"])
            width, height = frame["width"], frame["height"]
            if any(type(n) is not int or n <= 0 for n in (width, height)):
                raise ValueError("frame dimensions must be positive integers")
            if not isinstance(frame["regions"], dict):
                raise ValueError("regions must map labels to rectangles")
            for name, box in frame["regions"].items():
                text(name)
                if not isinstance(box, list) or len(box) != 4 or any(type(n) not in (float, int) or not math.isfinite(n) for n in box):
                    raise ValueError(f"{name}: expected four finite rectangle values")
                x, y, w, h = box
                if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
                    raise ValueError(f"{name}: rectangle lies outside the frame")
            if set(frame.get("estimated", [])) - frame["regions"].keys():
                raise ValueError("estimated region is missing from regions")
            if "image" in frame:
                relative = Path(frame["image"])
                path = (manifest.parent / relative).resolve()
                types = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}
                mime = types.get(path.suffix.lower())
                if relative.is_absolute() or manifest.parent not in path.parents or not mime or not path.is_file():
                    raise ValueError("image must be a PNG, JPEG or WebP file inside the manifest directory")
                frame["image"] = f"data:image/{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return data


def build(manifest, output, owner):
    data = load(manifest.resolve())
    if output.exists() or output.is_symlink():
        raise ValueError("choose a new output path")
    with tempfile.TemporaryDirectory(prefix=".ui-layout-", dir=output.parent) as workspace:
        root = Path(workspace)
        title = data["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        (root / "page.md").write_text(
            f"# {title}\nUI 배치 비교\n\n## 비교 화면\n\n[[figure:ui-layout-comparison]]\n", encoding="utf-8"
        )
        assets = PACKAGE / "references/ui-layout-comparison/assets"
        css = (WRITING / "assets/page.css").read_text() + (assets / "ui-layout-comparison.css").read_text()
        encoded = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
        js = (WRITING / "assets/page.js").read_text() + "\nconst comparison = " + encoded + ";\n"
        (root / "page.css").write_text(css, encoding="utf-8")
        controls = runpy.run_path(str(WRITING / "scripts/html_controls.py"))
        public = {"title": data["title"], "scenes": [
            {"label": scene["label"], "frames": [
                {key: frame[key] for key in ("label", "width", "height", "regions", "estimated") if key in frame}
                for frame in scene["frames"]]}
            for scene in data["scenes"]]}
        actions = controls["result_actions"]("layout-results.json", public)
        (root / "page.js").write_text(js + (assets / "ui-layout-comparison.js").read_text(), encoding="utf-8")
        figure = "ui-layout-comparison.html"
        (root / figure).write_text((assets / figure).read_text(encoding="utf-8").replace(
            "<!-- layout-result-actions -->", actions), encoding="utf-8")
        source = root / "source.html"
        subprocess.run([sys.executable, str(WRITING / "scripts/build_page.py"), str(root / "page.md"), str(source),
                        "--figures", str(root), "--css", str(root / "page.css"), "--js", str(root / "page.js"),
                        "--no-download"], check=True)
        subprocess.run([sys.executable, str(WRITING / "scripts/deliver_page.py"), str(source), str(output.resolve()),
                        "--source-path", str(manifest.resolve()), "--owner-skill", owner], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--owner-skill", choices=("tk-brainstorm", "tk-develop"), required=True)
    args = parser.parse_args()
    try:
        build(args.manifest, args.output, args.owner_skill)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")
