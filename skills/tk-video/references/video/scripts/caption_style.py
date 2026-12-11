#!/usr/bin/env python3
"""One caption style for burnt-in libass captions (build_movie/presentation) and the feedback player overlay.

The player draws captions over the captionless MP4 from the JSON this module writes, so both read the same numbers.
Lengths in the JSON are fractions of the video height (the player multiplies them by video.videoHeight).

Usage:
  python3 caption_style.py --receipt <build_movie receipt.json> --output <stem.caption-style.json>
  python3 caption_style.py --selftest
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys

VERSION = 1
FONT_NAME = "Pretendard"                # libass FontName and the player's @font-face family
FONT_DIR = "assets/pretendard"         # video/ relative; build_movie copies it to libass fontsdir
FONT_FILE = "pretendard-regular.otf"   # the only face in FONT_DIR; libass Bold=-1 emboldens it synthetically
DEFAULT_SIZE = .05                     # caption font size / final height
PAD = {"overlay-rounded": .5, "overlay": .35}  # box padding / font size
RADIUS = .22                           # rounded box corner / font size
LINE_GAP = .25                         # gap between wrapped lines / font size
WRAP_WIDTH = .9                        # wrap limit = WRAP_WIDTH * width - 2 * PAD["overlay-rounded"] * size
BOX_BOTTOM = .94                       # box bottom edge / height
BOX_TOP = .06                          # box top edge / height when a caption moves above highlights
INK_THRESHOLD = 32                     # 8-bit luma that counts as ink when libass text is measured


def caption_layout(height: int, evidence: bool, size: float | None, lines: int = 1) -> dict:
    """Keep UI pixels intact and convert output-pixel text geometry to libass's 288 units."""
    height = math.ceil(height / 2) * 2
    if size is not None and (type(size) not in (int, float) or not 0 < size <= height / 2):
        raise ValueError("caption size must be positive and at most half the source height")
    # Reserve the caption block plus one text height of breathing room.
    band_scale = lines + 1
    desired = max(height + 48, height / (1 - DEFAULT_SIZE * band_scale) if size is None else height + band_scale * size)
    final = math.ceil(desired / 2) * 2 if evidence else height
    pixels = final * DEFAULT_SIZE if size is None else size
    band = final - height
    margin = (band - lines * pixels) / 2 if evidence else pixels / 2
    return {"size_px": pixels, "band_px": band, "height": final,
            "font_size": pixels * 288 / final, "margin_v": margin * 288 / final}


def em_per_size(path=None):
    """libass sizes text so ascender+descender (hhea) equal the font size; CSS sizes the em. Return em / libass size."""
    data = Path(path or Path(__file__).resolve().parents[1] / FONT_DIR / FONT_FILE).read_bytes()
    tables = {data[12 + 16 * i:16 + 16 * i]: struct.unpack(">I", data[20 + 16 * i:24 + 16 * i])[0]
              for i in range(struct.unpack(">H", data[4:6])[0])}
    units = struct.unpack(">H", data[tables[b"head"] + 18:tables[b"head"] + 20])[0]
    ascent, descent = struct.unpack(">hh", data[tables[b"hhea"] + 4:tables[b"hhea"] + 8])
    return units / (ascent - descent)


def wrap_limit(width, size):
    return width * WRAP_WIDTH - 2 * size * PAD["overlay-rounded"]


def spec(width, height, style="overlay-rounded", size_px=None, box_color="000000", box_alpha=.5, top_cues_ms=()):
    """Height-relative style for overlay captions on a width x height video (no band)."""
    if style != "overlay-rounded":
        raise ValueError("matching the baked style requires overlay-rounded captions")
    size = caption_layout(height, False, size_px)["size_px"]
    return {"version": VERSION, "style": style, "video": {"width": width, "height": height},
            "font": {"family": FONT_NAME, "file": FONT_FILE, "weight": 400, "em_per_size": em_per_size()},
            "text_color": "FFFFFF", "box_color": box_color, "box_alpha": box_alpha if style == "overlay-rounded" else 0,
            "size": size / height, "pad": size * PAD[style] / height,
            "radius": size * RADIUS / height if style == "overlay-rounded" else 0,
            "line_gap": size * LINE_GAP / height, "wrap_width": wrap_limit(width, size) / height,
            "box_bottom": BOX_BOTTOM, "box_top": BOX_TOP, "align": "center", "box_from": "ink",
            "top_cues_ms": sorted(round(stamp) for stamp in top_cues_ms)}


def from_receipt(receipt):
    """Adapter for bundles built before the builder wrote the style: recompute it from the receipt."""
    if receipt.get("caption_style_spec"):
        return receipt["caption_style_spec"]
    p = receipt.get("presentation") or {}
    if receipt.get("subtitles") != "hard" or p.get("caption_style") != "overlay-rounded":
        raise ValueError("receipt has no burnt-in overlay captions to match")
    tops = [box["start_ms"] for box in p.get("caption_boxes", []) if box.get("position") == "top"]
    return spec(receipt["width"], receipt["height"] - receipt.get("caption_band_px", 0), p["caption_style"],
                receipt.get("caption_size_px"), p.get("caption_box_color") or "000000",
                p.get("caption_box_alpha", .5), tops)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--receipt")
    ap.add_argument("--output")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.receipt or not a.output:
        ap.error("--receipt and --output are required")
    try:
        with open(a.receipt, encoding="utf-8") as f:
            data = from_receipt(json.load(f))
        fd = os.open(a.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except (ValueError, KeyError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(json.dumps({"path": os.path.abspath(a.output), "style": data["style"], "size": data["size"]}))
    return 0


def selftest():
    # Values the installed assembler produced before the move (1080p default and band).
    assert caption_layout(1080, False, None) == {"size_px": 54.0, "band_px": 0, "height": 1080, "font_size": 14.4, "margin_v": 7.2}
    assert caption_layout(1080, True, None, lines=1) == {"size_px": 60.0, "band_px": 120, "height": 1200, "font_size": 14.4, "margin_v": 7.2}
    assert caption_layout(720, True, 40, lines=3)["height"] == 880
    s = spec(1920, 1080)
    assert math.isclose(s["size"] * 1080, 54) and math.isclose(s["pad"] * 1080, 27) and math.isclose(s["radius"] * 1080, 11.88)
    assert math.isclose(s["wrap_width"] * 1080, 1920 * .9 - 54) and s["box_bottom"] == .94 and s["font"]["file"] == FONT_FILE
    receipt = {"subtitles": "hard", "width": 1920, "height": 1080, "caption_band_px": 0, "caption_size_px": 54.0,
               "presentation": {"caption_style": "overlay-rounded", "caption_box_color": "112233", "caption_box_alpha": .6,
                                "caption_boxes": [{"start_ms": 900, "position": "top"}, {"start_ms": 100, "position": "bottom"}]}}
    r = from_receipt(receipt)
    assert r["box_color"] == "112233" and r["box_alpha"] == .6 and r["top_cues_ms"] == [900]
    assert from_receipt({"caption_style_spec": s}) is s
    assert math.isclose(s["font"]["em_per_size"], 2048 / (1950 + 494))  # Pretendard 1.309 hhea
    for bad in ({**receipt, "subtitles": "soft"}, {**receipt, "presentation": {"caption_style": "band"}}):
        try:
            from_receipt(bad)
            raise AssertionError("accepted a receipt without overlay captions")
        except ValueError:
            pass
    print("selftest ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
