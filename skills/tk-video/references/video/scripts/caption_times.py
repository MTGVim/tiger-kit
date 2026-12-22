#!/usr/bin/env python3
"""Estimate caption times inside synthesized sentence WAVs from separately synthesized phrases.

Reads the place_narration.py timeline; a clip may add "phrases": [{"text": "...", "path": "phrase.wav"}].
Prints JSON with captions[] for build_movie.py and the measured speech span of every clip.
"""

import argparse
from array import array
import json
from pathlib import Path
import subprocess
import sys


RATE = 16_000
WINDOW_MS = 10
MIN_PAUSE_MS = 40


def loud_windows(path, ffmpeg):
    raw = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-ac", "1",
                          "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True, timeout=120, check=True).stdout
    pcm = array("h", raw)
    if sys.byteorder != "little":
        pcm.byteswap()
    size = RATE * WINDOW_MS // 1000
    levels = [sum(v * v for v in pcm[i:i + size]) / size for i in range(0, len(pcm), size)]
    # 35dB below the loudest window separates speech from synthesis silence without a per-voice setting.
    floor = max(levels, default=0) * 10 ** -3.5
    loud = [level > floor for level in levels]
    if True not in loud:
        raise ValueError(f"no speech in {path}")
    return loud, len(pcm) * 1000 / RATE


def speech(path, ffmpeg):
    """Return speech start/end, inner pauses and the file length in milliseconds."""
    loud, length = loud_windows(path, ffmpeg)
    first, last = loud.index(True), len(loud) - loud[::-1].index(True)
    pauses, quiet = [], None
    for i in range(first, last):
        if not loud[i] and quiet is None:
            quiet = i
        elif loud[i] and quiet is not None:
            if (i - quiet) * WINDOW_MS >= MIN_PAUSE_MS:
                pauses.append((quiet * WINDOW_MS, i * WINDOW_MS))
            quiet = None
    return first * WINDOW_MS, min(last * WINDOW_MS, length), pauses, length


def split(start, end, pauses, lengths):
    """Place each boundary by the remaining length ratio, then move it to a pause that explains it.

    Korean stop consonants also leave 40-80ms gaps, so a pause counts only within its own length of the estimate.
    """
    spans, at = [], start
    for i, length in enumerate(lengths[:-1]):
        rest = sum(lengths[i:])
        expected = at + (end - at) * length / rest
        reach = (end - at) * min(length, lengths[i + 1]) / rest / 2
        near = []
        for quiet, loud in pauses:
            distance = max(quiet - expected, expected - loud, 0)
            if quiet > at and distance <= min(reach, loud - quiet):
                near.append((loud - quiet - distance, quiet, loud))
        pause = max(near, default=None)
        stop, following = pause[1:] if pause else (expected, expected)
        spans.append((at, stop, pause is not None))
        at = following
    return spans + [(at, end, True)]


def measure(timeline, ffmpeg):
    timeline = timeline.resolve()
    captions, clips = [], []
    for clip in json.loads(timeline.read_text(encoding="utf-8"))["clips"]:
        offset = clip["start_s"] * 1000
        start, end, pauses, length = speech(timeline.parent / clip["path"], ffmpeg)
        row = {"path": clip["path"], "speech_start_ms": round(offset + start), "speech_end_ms": round(offset + end),
               "speech_ms": round(end - start), "trailing_silence_ms": round(length - end)}
        phrases = clip.get("phrases", [])
        if phrases:
            lengths = []
            for phrase in phrases:
                if len(phrases) == 1:
                    lengths.append(1)
                    continue
                a, b, _, _ = speech(timeline.parent / phrase["path"], ffmpeg)
                lengths.append(b - a)
            spans = split(start, end, pauses, lengths)
            captions += [{"start_ms": round(offset + a), "end_ms": round(offset + b), "text": phrase["text"]}
                         for phrase, (a, b, _) in zip(phrases, spans)]
            row["estimated_ends"] = [p["text"] for p, (_, _, found) in zip(phrases, spans) if not found]
        clips.append(row)
    return {"captions": captions, "clips": clips}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--timeline", type=Path, required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    try:
        result = measure(args.timeline, args.ffmpeg)
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"ffmpeg failed: {error.stderr.decode(errors='replace').strip()}\n")
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{type(error).__name__}: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
