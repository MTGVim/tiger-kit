"""Shared actor, prop and character sheet API."""

from xml.etree import ElementTree as ET
from .cast import *
from .props import prop, sparkle as sparkle, PROPS as PROPS
from .avatar import person, skin_sleeves, OPTIONS


def actor(
    name,
    x,
    y,
    z=1,
    emotion="smile",
    pose="stand",
    angle="straight",
    *,
    flip=False,
    tilt=0,
    look=0,
    held="",
    turn=0,
    shadow=False,
    reach=None,
    wear="",
):
    def draw(i):
        traits = None
        if isinstance(name, dict):
            if name.keys() != OPTIONS.keys():
                raise ValueError("Use person(seed, ...) for an avatar")
            traits = person("fixed", **name)
        if name == "seol":
            traits = person(
                "설이",
                style="seol",
                gender="female",
                species="fox",
                hair="#c96037",
                skin="#fff0df",
                iris="#208e8a",
                ornament="none",
                detail="none",
                glasses="none",
                shape="soft",
            )
        key = traits["style"] if traits else name
        body = character(
            key, emotion, pose, angle, look, tilt, held, reach, wear, traits
        )
        if traits or (key in PEOPLE and wear in SLEEVES):
            body = skin_sleeves(
                body, traits or dict(style=key, skin=PEOPLE[key][0]), i, wear
            )
        floor = 74 if name == "chiro" else 138
        shade = (
            f'<g opacity=".16">{e(x, y + floor * z, 65 * z, 10 * z, INK)}</g>'
            if shadow
            else ""
        )
        return shade + g(
            f"translate({x} {y}) rotate({turn}) scale({-z if flip else z} {z})", body
        )

    return draw


def item(name, x, y, z=1, turn=0):
    return g(f"translate({x} {y}) rotate({turn}) scale({z})", prop(name))


def sheet(*actors, cols=3):
    """얼굴 중심을 기준으로 360×360 칸에 한 인물씩 배치한다."""
    if not actors or cols < 1:
        raise ValueError("인물과 열 수를 확인하세요.")
    w = min(cols, len(actors)) * 360
    h = ((len(actors) + cols - 1) // cols) * 360
    body = "".join(
        g(f"translate({(i % cols) * 360} {(i // cols) * 360})", draw(i))
        for i, draw in enumerate(actors)
    )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" stroke-linecap="round" stroke-linejoin="round"><defs>{defs()}</defs>{body}</svg>'
    ET.fromstring(svg)
    return svg
