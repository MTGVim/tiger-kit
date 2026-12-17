#!/usr/bin/env python3
"""Inspect video layout, brief brightness spikes or selected frame times."""
from __future__ import annotations
import argparse
from collections import Counter
import json
import math
import os
import secrets
import sys
from pathlib import Path
import re
import statistics
import subprocess
import tempfile


def cues(path):
    text = Path(path).read_text(encoding='utf-8-sig')
    ts = r'(\d+):(\d{2}):(\d{2})[,.](\d{3})'
    rows = []
    for m in re.finditer(ts + r'\s*-->\s*' + ts, text):
        g = list(map(int, m.groups()))
        a, b = (g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000)
        if not 0 <= a < b or (rows and a < rows[-1][1]):
            raise ValueError('SRT must contain ordered nonoverlapping cues')
        rows.append((a,b))
    if not rows:
        raise ValueError('no valid SRT cues')
    return rows


def runs(flags, fps):
    result, start = [], None
    for index, value in enumerate([*flags, False]):
        if value and start is None:
            start = index / fps
        elif not value and start is not None:
            result.append((start, index/fps)); start = None
    return result


def scan(video, captions, fps=2., top=0., bottom=.80, threshold=.004, min_seconds=1., edge_px=12, ffmpeg='ffmpeg', ffprobe='ffprobe'):
    if not all(math.isfinite(x) for x in (fps,top,bottom,threshold,min_seconds)) or not (0 < fps <= 10 and 0 <= top < bottom <= 1 and 0 <= threshold < 1 and min_seconds > 0):
        raise ValueError('invalid scan sampling or body-band parameters')
    spoken = cues(captions)
    probe = subprocess.run([ffprobe,'-v','error','-show_streams','-show_format','-of','json',str(video)],capture_output=True,text=True,check=True,timeout=30)
    data = json.loads(probe.stdout)
    stream = next(s for s in data['streams'] if s['codec_type']=='video')
    width,height = int(stream['width']),int(stream['height'])
    duration = float(data['format']['duration'])
    if not 0 < duration <= 7200 or width*height > 40_000_000 or not 0 < edge_px <= width/4:
        raise ValueError('scan budget or edge width exceeded')
    y = int(height*top)//2*2
    h = int(height*(bottom-top))//2*2
    if h < 2 or y+h > height:
        raise ValueError('body band must contain at least two rows')
    # Explicit even crop height and output geometry avoid raw-frame stride drift.
    scaled_w = min(width,640)//2*2
    scaled_h = max(2,round(h*scaled_w/width/2)*2)
    size = scaled_w*scaled_h
    edge = max(1,math.ceil(edge_px*scaled_w/width))
    ink, edge_flags, bounds = [], [], []
    with tempfile.TemporaryFile() as errors:
        proc = subprocess.Popen([ffmpeg,'-v','error','-nostdin','-i',str(video),'-an','-vf',
            f'fps={fps},crop={width}:{h}:0:{y},scale={scaled_w}:{scaled_h},format=gray',
            '-f','rawvideo','-'],stdout=subprocess.PIPE,stderr=errors)
        try:
            while True:
                raw = bytearray()
                while len(raw) < size:
                    chunk = proc.stdout.read(size-len(raw))
                    if not chunk: break
                    raw.extend(chunk)
                if not raw: break
                if len(raw) != size:
                    raise ValueError('raw frame byte count is not a frame-size multiple')
                if len(ink) > math.ceil(7200*fps):
                    raise ValueError('decoded sample budget exceeded')
                bg = Counter(raw[::97]).most_common(1)[0][0]
                # Row-major order gives the vertical extent without a list of coordinates.
                mask = b'' if raw.count(bg) == size else raw.translate(
                    bytes(abs(v - bg) > 24 for v in range(256))
                )
                ink.append(mask.count(1) / size)
                first = mask.find(1)
                edge_flags.append(first >= 0 and any(
                    1 in mask[col::scaled_w] or 1 in mask[scaled_w - 1 - col::scaled_w]
                    for col in range(edge)
                ))
                if first >= 0:
                    top_row = first // scaled_w
                    end_row = mask.rfind(1) // scaled_w + 1
                    bounds.append({'time_s': (len(ink) - 1) / fps, 'top_px': y + top_row * h / scaled_h,
                                   'bottom_px': y + end_row * h / scaled_h,
                                   'center_px': y + (top_row + end_row) / 2 * h / scaled_h})
            if proc.wait(timeout=30):
                raise ValueError('FFmpeg sampling failed')
        finally:
            if proc.poll() is None:
                proc.kill();proc.wait()
            proc.stdout.close()
    blanks = []
    for a,b in runs([v<threshold for v in ink],fps):
        overlap=sum(max(0,min(b,e)-max(a,s)) for s,e in spoken)
        if overlap >= min_seconds:
            blanks.append({'start_s':a,'end_s':min(b,duration),'narrated_s':overlap})
    if not ink:
        raise ValueError('video yielded no sampled frames')
    return {'frames':len(ink),'fps':fps,'body_band_px':[y,y+h],
            'blank_narrated_runs':blanks,'edge_ink_runs':[{'start_s':a,'end_s':min(b,duration)} for a,b in runs(edge_flags,fps)],
            'content_bounds':bounds,'median_center_px':statistics.median(r['center_px'] for r in bounds) if bounds else None,
            'limitation':'Background/ink heuristic; inspect candidates and use beat-end samples for layout approval.'}


def flash_candidates(video, ffmpeg, delta, return_frames):
    if not 0 < delta <= 255 or not 1 <= return_frames <= 30:
        raise ValueError("flash delta must be in (0, 255] and return frames in [1, 30]")
    frame_limit = 216_001
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-nostdin", "-i", str(video), "-map", "0:v:0",
         "-vf", "format=yuv420p,signalstats,metadata=mode=print:key=lavfi.signalstats.YAVG:file=-",
         "-frames:v", str(frame_limit), "-an", "-f", "null", "-"],
        capture_output=True, text=True, check=True, timeout=300,
    )
    frames = [
        (float(seconds), float(brightness))
        for seconds, brightness in re.findall(
            r"^frame:[^\n]*?pts_time:(\S+)\n"
            r"lavfi\.signalstats\.YAVG=(\S+)$",
            result.stdout, re.MULTILINE,
        )
    ]
    if not frames or len(frames) >= frame_limit or any(
        not math.isfinite(t) or not math.isfinite(y) for t, y in frames
    ):
        raise ValueError("missing, invalid or over-budget brightness samples")

    candidates = []
    for i in range(1, len(frames) - 1):
        base = frames[i - 1][1]
        time, changed = frames[i]
        jump = changed - base
        if abs(jump) < delta:
            continue
        for end_time, end in frames[i + 1:i + return_frames + 1]:
            recovery = 1 - abs(end - base) / abs(jump)
            if recovery >= 0.8:
                candidates.append({
                    "time_s": time, "return_s": end_time,
                    "luma_delta": jump, "return_fraction": recovery,
                })
                break
    return {"frames": len(frames), "flash_candidates": candidates}


def contact_sheet(video, times_path, output, ffmpeg):
    times = json.loads(times_path.read_text(encoding="utf-8"))
    if not isinstance(times, list) or not 1 <= len(times) <= 120 or any(
        type(t) not in (int, float) or not 0 <= t < 7200 for t in times
    ):
        raise ValueError("supply a JSON array of 1 to 120 times in [0, 7200) seconds")
    if output.suffix.lower() != ".png" or output.exists() or output.is_symlink():
        raise ValueError("sheet must be a new PNG path")

    with tempfile.TemporaryDirectory(prefix=".frames-", dir=output.parent) as tmp:
        stage = Path(tmp)
        for index, time in enumerate(times):
            frame = stage / f"{index:04d}.png"
            subprocess.run(
                [ffmpeg, "-v", "error", "-nostdin", "-ss", f"{time:.6f}", "-i", str(video),
                 "-map", "0:v:0", "-frames:v", "1", "-vf",
                 "scale=320:240:force_original_aspect_ratio=decrease,"
                 "pad=320:240:(ow-iw)/2:(oh-ih)/2,setsar=1",
                 "-update", "1", str(frame)],
                capture_output=True, check=True, timeout=30,
            )
            if not frame.is_file():
                raise ValueError(f"no video frame at {time} seconds")

        columns = min(4, len(times))
        rows = math.ceil(len(times) / columns)
        staged = stage / "sheet.png"
        subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", "-framerate", "1", "-start_number", "0",
             "-i", str(stage / "%04d.png"), "-frames:v", "1", "-vf",
             f"tile={columns}x{rows}:nb_frames={len(times)}:padding=4",
             "-update", "1", str(staged)],
            capture_output=True, check=True, timeout=30,
        )
        os.link(staged, output)
    return {"sheet": str(output), "columns": columns, "times_s": times}


def save_details(path, payload):
    """Create a private report without following symlinks or replacing a path."""
    path = path.absolute()
    if '..' in path.parts:
        raise ValueError('--details requires a path without parent traversal')
    if os.open not in os.supports_dir_fd or not hasattr(os, 'O_NOFOLLOW'):
        raise ValueError('--details requires safe directory-relative file creation')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(path.anchor, flags)
    try:
        for name in path.parent.parts[1:]:
            child = os.open(name, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        temporary = '.details-' + secrets.token_hex(16)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                     0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as output:
                output.write(payload)
            os.link(temporary, path.name, src_dir_fd=directory, dst_dir_fd=directory,
                    follow_symlinks=False)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except OSError as error:
                if sys.stderr is not None:
                    try:
                        print(f'warning: cannot remove {temporary}: errno {error.errno}', file=sys.stderr)
                    except (OSError, ValueError):
                        pass
    finally:
        os.close(directory)
    return str(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video', type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--captions', type=Path, help="SRT for the layout scan")
    mode.add_argument('--flash', action='store_true', help="Find brief brightness spikes")
    mode.add_argument('--at-times', type=Path, help="JSON array of frame times in seconds")
    p.add_argument('--sheet', type=Path, help="New PNG output for --at-times")
    p.add_argument('--details', type=Path, metavar='NEW_JSON',
                   help="with --captions or --flash, save full JSON to a new file and print a summary")
    p.add_argument('--flash-delta', type=float, default=24)
    p.add_argument('--return-frames', type=int, default=3)
    for name, default in [('fps', 2.), ('top', 0.), ('bottom', .80), ('threshold', .004), ('min-seconds', 1.)]:
        p.add_argument('--' + name, type=float, default=default)
    p.add_argument('--edge-px', type=int, default=12)
    p.add_argument('--ffmpeg', default='ffmpeg')
    p.add_argument('--ffprobe', default='ffprobe')
    a = p.parse_args()
    if bool(a.at_times) != bool(a.sheet):
        p.error("--at-times and --sheet must be used together")
    if a.details is not None and a.at_times is not None:
        p.error("--details requires --captions or --flash")
    try:
        if a.details is not None and os.path.lexists(a.details):
            raise ValueError(f'--details destination already exists: {a.details}')
        if a.flash:
            result = flash_candidates(a.video, a.ffmpeg, a.flash_delta, a.return_frames)
        elif a.at_times:
            result = contact_sheet(a.video, a.at_times, a.sheet, a.ffmpeg)
        else:
            result = scan(a.video, a.captions, a.fps, a.top, a.bottom, a.threshold,
                          a.min_seconds, a.edge_px, a.ffmpeg, a.ffprobe)
        payload = json.dumps(result, allow_nan=False)
        if a.details is not None:
            try:
                details = save_details(a.details, payload + '\n')
            except OSError as error:
                raise ValueError(f'cannot save details: {error}') from error
            if a.flash:
                candidates = result['flash_candidates']
                summary = {
                    'frames': result['frames'],
                    'flash_candidate_count': len(candidates),
                    'flash_intervals_s': [[c['time_s'], c['return_s']] for c in candidates],
                }
            else:
                summary = {key: value for key, value in result.items() if key != 'content_bounds'}
                summary['content_bound_samples'] = len(result['content_bounds'])
            summary['details'] = details
            payload = json.dumps(summary, allow_nan=False)
        print(payload)
        return int(bool(result.get('blank_narrated_runs') or result.get('edge_ink_runs')))
    except (ValueError, KeyError, TypeError, StopIteration, OSError, subprocess.SubprocessError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else 'visual scan failed'
        print(json.dumps({'status': 'failed', 'detail': detail}))
        return 2


if __name__=='__main__':raise SystemExit(main())
