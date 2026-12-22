#!/usr/bin/env python3
"""Place WAV clips at absolute times and export a bounded mono narration track.

A timeline with "scenes" instead of "clips" gets its times from the WAVs and prints the scene schedule."""

import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import wave

from caption_times import load, measure


SAMPLE_RATE = 48_000
TIMEOUT_SECONDS = 120


def samples(seconds):
    if type(seconds) not in (int, float) or not 0 <= seconds <= 7200:
        raise ValueError("timeline times must be numbers from 0 to 7200 seconds")
    return round(seconds * SAMPLE_RATE)


def place(timeline, output, ffmpeg, ffprobe, speech_reference=False):
    timeline = timeline.resolve()
    data = load(timeline, ffmpeg)
    total = samples(data["duration_s"])
    clips = data["clips"]
    if not total or not isinstance(clips, list) or not clips:
        raise ValueError("timeline needs a positive duration and at least one clip")
    outputs = [output, output.with_stem(output.stem + "-speech")][:1 + speech_reference]
    if output.suffix.lower() != ".wav" or any(path.exists() or path.is_symlink() for path in outputs):
        raise ValueError("output must be a new WAV path")

    inputs, filters, labels = [], [], []
    for index, clip in enumerate(clips):
        start = samples(clip["start_s"])
        path = timeline.parent / clip["path"]
        if path.suffix.lower() != ".wav" or not path.is_file():
            raise ValueError(f"clip {index + 1} must be an existing WAV: {path}")
        probe = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries",
             "stream=duration_ts,time_base:format=format_name", "-of", "json", str(path)],
            capture_output=True, text=True, timeout=15, check=True,
        )
        info = json.loads(probe.stdout)
        if info["format"]["format_name"] != "wav" or not info["streams"]:
            raise ValueError(f"clip {index + 1} must contain WAV audio")
        stream = info["streams"][0]
        length = math.ceil(int(stream["duration_ts"]) * Fraction(stream["time_base"]) * SAMPLE_RATE)
        if length <= 0 or start + length > total:
            raise ValueError(f"clip {index + 1} does not fit inside the timeline")

        label = f"[voice{index}]"
        inputs.extend(["-i", str(path)])
        filters.append(
            f"[{index}:a:0]aresample={SAMPLE_RATE},aformat=channel_layouts=mono,"
            f"asetpts=PTS-STARTPTS,adelay={start}S{label}"
        )
        labels.append(label)

    # Bound the pad in samples so a fractional-second timeline has an exact WAV length.
    filters.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,"
        f"apad=whole_len={total}[out]"
    )
    max_bytes = 2 * (total * 2 + 4096)
    with tempfile.TemporaryDirectory(prefix=".narration-", dir=output.parent) as tmp:
        staged = Path(tmp) / "narration.wav"
        subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", *inputs, "-filter_complex", ";".join(filters),
             "-map", "[out]", "-t", f"{total / SAMPLE_RATE:.9f}", "-fs", str(max_bytes),
             "-c:a", "pcm_s16le", str(staged)],
            capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=True,
        )
        with wave.open(str(staged), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) != (
                1, 2, SAMPLE_RATE, total
            ):
                raise ValueError("output WAV does not match the requested timeline")
            if speech_reference:
                end = max(row["speech_end_ms"] for row in measure(timeline, ffmpeg)["clips"])
                with wave.open(str(Path(tmp) / "speech.wav"), "wb") as cut:
                    cut.setparams(wav.getparams())
                    cut.writeframes(wav.readframes(end * SAMPLE_RATE // 1000))
        # Publishing a new name atomically also preserves a concurrent writer's output.
        # The longer name goes first, so a name the filesystem rejects leaves neither file.
        if speech_reference:
            os.link(Path(tmp) / "speech.wav", outputs[1])
        os.link(staged, output)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeline", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--speech-reference", action="store_true",
                        help="also write <out>-speech.wav, cut where the last speech ends")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    try:
        data = place(args.timeline, args.out, args.ffmpeg, args.ffprobe, args.speech_reference)
    except subprocess.CalledProcessError as error:
        stderr = error.stderr if isinstance(error.stderr, str) else error.stderr.decode(errors="replace")
        parser.exit(1, f"{Path(error.cmd[0]).name} failed: {stderr.strip()}\n")
    except (OSError, EOFError, ValueError, TypeError, KeyError, wave.Error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    if "scenes" in data:
        rows = [{"id": scene.get("id"), "start_s": scene["start_s"], "duration_s": scene["duration_s"],
                 "at_s": [clip["at_s"] for clip in scene.get("clips", [])]} for scene in data["scenes"]]
        print(f'{{"duration_s": {data["duration_s"]}, "scenes": [\n'
              + ",\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
