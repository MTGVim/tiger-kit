#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow"]
# ///
"""단색 바탕의 픽셀아트 그림을 투명 바탕의 도트로 정리한다. 사용법: references/pixel-art.md

배경 빼기 → 흔들리는 격자 찾기 → 칸마다 한 색 → 색 수 제한.
종료 코드: 0 성공, 1 일부 파일을 처리하지 못함, 2 입력 오류."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

COLORS = 32


def flood(ok):
    """가장자리에서 이어진 ok 자리"""
    out = np.zeros_like(ok); out[0], out[-1], out[:, 0], out[:, -1] = ok[0], ok[-1], ok[:, 0], ok[:, -1]
    while True:
        g = out.copy(); g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]; g &= ok
        if (g == out).all(): return out
        out = g

def cut(rgb, unit=8):
    """바탕색은 테두리의 중앙값. 바탕이 선명하면 몸 안쪽 구멍까지, 회색이나 흰색이면 바깥에서 이어진 곳만 지운다."""
    a = rgb.astype(float); edge = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    b = np.median(edge, 0); far = np.sqrt(((a - b) ** 2).sum(-1)); vivid = np.ptp(b) > 90
    gone = far < 60 if vivid else flood(far < 28)
    if vivid:   # 바탕이 비친 겉 화소를 두 겹까지 벗긴다: 바탕과 색상 방향이 비슷한 것만
        c, d = a - a.mean(-1, keepdims=True), b - b.mean(); like = (c @ d) / (np.linalg.norm(c, axis=-1) * np.linalg.norm(d) + 1e-6) > 0.93
        strong = np.linalg.norm(c, axis=-1) > min(40, 0.4 * np.linalg.norm(d))
        way = (c @ d) / (np.linalg.norm(c, axis=-1) * np.linalg.norm(d) + 1e-6); gone |= (way > 0.96) & strong   # 바탕에 진 그림자: 어둡지만 색 방향이 바탕과 같다
        for _ in range(2):
            n = gone.copy(); n[1:] |= gone[:-1]; n[:-1] |= gone[1:]; n[:, 1:] |= gone[:, :-1]; n[:, :-1] |= gone[:, 1:]; gone = gone | (n & like & strong)
    return tidy(~gone, unit), b, float((np.sqrt(((edge - b) ** 2).sum(-1)) < 60).mean())

def tidy(keep, u=8):
    """몸에서 떨어진 아주 작은 조각(8화소 칸으로 셋 이하)을 지운다. 불꽃이나 고리처럼 큰 조각은 남긴다."""
    h, w = keep.shape; big = np.pad(keep, ((0, -h % u), (0, -w % u))); m = big.reshape(big.shape[0] // u, u, -1, u).any((1, 3)); left = set(zip(*np.where(m)))
    while left:
        todo = [left.pop()]; part = list(todo)
        while todo:
            y, x = todo.pop()
            for q in [(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]:
                if q in left: left.remove(q); todo.append(q); part.append(q)
        if len(part) <= 3:
            for y, x in part: big[y * u:y * u + u, x * u:x * u + u] = False
    return big[:h, :w]

def grid(rgb, lo=3.0, hi=40.0):
    """칸의 크기와 세로·가로 경계. 모델이 그린 칸은 9~10화소처럼 조금씩 흔들려서, 평균 크기를 먼저 잰 뒤 실제 경계를 따라간다."""
    a = rgb.astype(float); step = lambda ax: np.abs(np.diff(a, axis=ax)).sum(-1)
    prof = [np.where(d > 45, d, 0).sum(ax) for ax, d in ((0, step(1)), (1, step(0)))]   # 잡음 같은 작은 색 차이는 세지 않는다
    sizes = np.arange(lo, hi, 0.05); v = np.zeros((2, len(sizes)))
    for i, p in enumerate(prof):   # 창을 나눠 재면 칸이 흔들려도 간격이 드러난다
        x = np.arange(1, len(p) + 1); win = max(96, len(p) // 6); total = p.sum() + 1e-9; wave = np.exp(2j * np.pi * x[None] / sizes[:, None])
        for q in range(0, len(p) - win // 2, win // 2):
            w = np.zeros(len(p)); w[q:q + win] = np.hanning(len(w[q:q + win])); v[i] += np.abs(wave @ (p * w)) / total
    v = v.min(0); top = v.max(); peak = [k for k in range(1, len(v) - 1) if v[k] >= v[k - 1] and v[k] >= v[k + 1] and v[k] >= top * 0.85] or [int(v.argmax())]
    s = float(sizes[peak[-1]])   # s/2, s/3도 높게 나오므로 최고점의 85%를 넘는 것 가운데 가장 큰 간격을 쓴다
    lines = [walk(p, s) for p in prof]; near = []
    for p, c in zip(prof, lines):
        on = np.zeros(len(p) + 1, bool)
        for k in (-1, 0, 1): on[np.clip(np.array(c) + k, 0, len(p))] = True
        near.append((p[on[1:]].sum() / (p.sum() + 1e-9) - on.mean()) / (1 - on.mean()))
    return s, lines, float(min(near))

def walk(p, s):
    """경계의 색 변화가 크고 간격이 s에 가까운 자리들을 동적 계획법으로 고른다."""
    n = len(p) + 1; gain = np.r_[0, p / (np.sort(p)[-max(1, int(n / s)):].mean() + 1e-9)]; gain = np.minimum(gain, 1.5)
    a, b = max(2, round(s * 0.65)), max(3, round(s * 1.4)); best = np.full(n + b, -1e9); back = np.full(n + b, -1); gaps = np.arange(a, b + 1); cost = 2.0 * ((gaps - s) / s) ** 2
    best[:b] = gain[:b] if n >= b else 0
    for x in range(a, n):
        k = gaps <= x; c = best[x - gaps[k]] - cost[k]; j = c.argmax()
        if c[j] + gain[x] > best[x]: best[x] = c[j] + gain[x]; back[x] = x - gaps[k][j]
    x = n - b + int(best[n - b:n].argmax()); out = [x]
    while back[x] >= 0: x = back[x]; out.append(x)
    return [int(q) for q in out[::-1]]

def snap(rgb, keep, lines):
    """칸 가운데 절반에서 다른 화소와 가장 가까운 화소 하나를 그대로 쓴다. 섞은 색을 만들지 않는다."""
    xs, ys = ([0, *[t for t in c if 0 < t < n], n] for c, n in zip(lines, keep.shape[::-1])); out = np.zeros((len(ys) - 1, len(xs) - 1, 4), np.uint8)
    for i, (t, u) in enumerate(zip(ys, ys[1:])):
        for j, (l, r) in enumerate(zip(xs, xs[1:])):
            q, e = (u - t) // 4, (r - l) // 4; k = keep[t + q:u - q, l + e:r - e]
            if k.size == 0 or k.mean() < 0.5: continue
            p = rgb[t + q:u - q, l + e:r - e][k].astype(int); p = p[:: max(1, len(p) // 64)]
            out[i, j, :3] = p[np.abs(p[:, None] - p[None]).sum((1, 2)).argmin()]; out[i, j, 3] = 255
    return out

def limit(rgba, n=COLORS):
    on = rgba[..., 3] > 0
    if not on.any(): return rgba
    strip = Image.fromarray(rgba[on][:, :3][None]); q = strip.quantize(n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE, kmeans=4).convert("RGB")
    out = rgba.copy(); out[on, :3] = np.asarray(q)[0]; return out

def crop(a):
    on = a[..., 3] > 0
    if not on.any(): return a
    y, x = np.where(on.any(1))[0], np.where(on.any(0))[0]; return a[y[0]:y[-1] + 1, x[0]:x[-1] + 1]


def convert(path, out, colors):
    targets = [out / f"{path.stem}-cut.png", out / f"{path.stem}-dot.png"]
    for target in targets:
        if target.exists():
            raise ValueError(f"결과 파일이 이미 있습니다: {target}")
    with Image.open(path) as image:
        if min(image.size) < 256:
            raise ValueError(f"가로와 세로가 256화소 이상인 모델 원본을 넣습니다: {image.size[0]}x{image.size[1]}")
        rgb = np.asarray(image.convert("RGB"))
    keep, back, even = cut(rgb)
    if not keep.any():
        raise ValueError("바탕을 빼고 남은 그림이 없습니다")
    size, lines, strength = grid(rgb)
    found = strength >= 0.35
    if not found:   # 고른 격자가 없으면 가로 128칸으로 줄인다
        size = rgb.shape[1] / 128
        lines = [[round(k * size) for k in range(1, int(n / size))] for n in rgb.shape[1::-1]]
    dot = crop(limit(snap(rgb, keep, lines), colors))
    for target, data in zip(targets, (crop(np.dstack([rgb, keep * np.uint8(255)])), dot)):
        with open(target, "xb") as file:
            Image.fromarray(data).save(file, "PNG")
    edge = keep[:2].any() or keep[-2:].any() or keep[:, :2].any() or keep[:, -2:].any()
    return {"input": str(path), "cut": str(targets[0]), "dot": str(targets[1]), "size": [dot.shape[1], dot.shape[0]],
            "cell": round(size, 2), "grid_found": found, "background": [int(v) for v in back],
            "background_even": round(even, 3), "touches_edge": bool(edge)}


def demo():
    r = np.random.default_rng(1); small = np.zeros((40, 40, 3), np.uint8); small[:] = (255, 0, 255); small[33:36, 8:32] = (150, 0, 150); small[8:32, 10:30] = r.integers(0, 3, (24, 20, 1)) * 60 + np.array([20, 60, 20])
    for s in (8, 12.8, 10):
        w = r.integers(9, 12, 40) if s == 10 else np.diff(np.round(np.arange(41) * s).astype(int)); n = w.sum(); idx = np.repeat(np.arange(40), w); big = np.clip(small[idx][:, idx].astype(int) + r.normal(0, 4, (n, n, 3)), 0, 255).astype(np.uint8)
        keep, _, _ = cut(big); g, ph, c = grid(big); d = crop(snap(big, keep, ph)); assert abs(g - s) < 0.6 and c > 0.5, (s, g, c)
        assert d.shape[:2] == (24, 20), d.shape; assert np.abs(d[..., :3].astype(int) - small[8:32, 10:30]).max() < 25
    noise = Image.fromarray(r.integers(0, 255, (32, 32, 3), np.uint8)).resize((512, 512), Image.BICUBIC); assert len(np.unique(limit(np.dstack([np.asarray(noise), np.full((512, 512), 255, np.uint8)]))[..., :3].reshape(-1, 3), axis=0)) <= COLORS
    print("demo 통과")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("images", nargs="*", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--colors", type=int, default=COLORS, help="그림마다 쓸 최대 색 수 (기본 32)")
    parser.add_argument("--demo", action="store_true", help="스스로 만든 그림으로 검사")
    args = parser.parse_args()
    if args.demo:
        demo()
        return 0
    if not args.images or not args.output_dir or not args.output_dir.is_dir() or not 2 <= args.colors <= 256:
        parser.error("그림과 이미 있는 --output-dir가 필요하고, --colors는 2~256입니다")
    failed = False
    for path in args.images:
        try:
            print(json.dumps(convert(path, args.output_dir, args.colors), ensure_ascii=False), flush=True)
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
            print(f"error: {path}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
