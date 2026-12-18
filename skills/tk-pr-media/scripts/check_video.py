#!/usr/bin/env python3
"""Check one MP4 against the native video attachment rules of references/video-upload.md.

Mechanical part only: MP4 container (not QuickTime), size limit, duration, exactly one H.264
video stream (8-bit yuv420p), no audio or one mono AAC stream, and a full decode without errors.
Use it on the local file before upload and on the fetched upload bytes afterwards.
Exit 0: pass. Exit 1: fail (reasons in JSON). Exit 2: usage error or ffprobe/ffmpeg missing.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

DEFAULT_MAX_BYTES = 10_000_000


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        return None, result.stderr.strip() or "ffprobe failed"
    return json.loads(result.stdout), None


def decode(path):
    """Decode every video and audio frame; return (video frames, error text)."""
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v", "-map", "0:a?",
         "-f", "null", "-", "-progress", "pipe:1"],
        capture_output=True, text=True, check=False,
    )
    frames = [line.split("=", 1)[1] for line in result.stdout.splitlines() if line.startswith("frame=")]
    error = result.stderr.strip() or (f"ffmpeg exited {result.returncode}" if result.returncode else "")
    return int(frames[-1]) if frames and frames[-1].isdigit() else 0, error


def check(path, max_bytes):
    reasons = []
    size = path.stat().st_size
    report = {"file": str(path), "bytes": size, "max_bytes": max_bytes}
    if not 0 < size <= max_bytes:
        reasons.append(f"size {size} bytes is outside 1..{max_bytes}")
    info, error = probe(path)
    if info is None:
        return dict(report, status="fail", reasons=reasons + [f"unreadable: {error}"])
    fmt = info.get("format") or {}
    brand = ((fmt.get("tags") or {}).get("major_brand") or "").strip()
    if "mp4" not in (fmt.get("format_name") or "").split(",") or brand in ("", "qt"):
        reasons.append(f"container is not MP4 (format {fmt.get('format_name')}, brand {brand or 'none'})")
    duration = float(fmt.get("duration") or 0)
    report["duration"] = duration
    if duration <= 0:
        reasons.append("duration is missing or zero")
    streams = info.get("streams") or []
    video = [s for s in streams if s.get("codec_type") == "video"]
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    other = [s.get("codec_type") for s in streams if s not in video and s not in audio and s.get("codec_type") != "data"]
    if len(video) != 1 or video[0].get("codec_name") != "h264" or video[0].get("pix_fmt") != "yuv420p":
        found = [f"{s.get('codec_name')}/{s.get('pix_fmt')}" for s in video]
        reasons.append(f"needs one 8-bit yuv420p H.264 video stream, found {found}")
    if video:
        report["width"], report["height"] = video[0].get("width"), video[0].get("height")
    report["audio"] = [{"codec": s.get("codec_name"), "channels": s.get("channels")} for s in audio]
    if len(audio) > 1 or any(s.get("codec_name") != "aac" or s.get("channels") != 1 for s in audio):
        reasons.append("audio must be absent or one mono AAC stream")
    if other:
        reasons.append(f"unexpected streams: {other}")
    frames, error = decode(path)
    report["decoded_frames"] = frames
    if error:
        reasons.append(f"decode error: {error.splitlines()[0]}")
    if frames <= 0:
        reasons.append("no video frame decoded")
    return dict(report, status="fail" if reasons else "pass", reasons=reasons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES,
                        help="Raise only when the owner's paid plan allowance is proven.")
    args = parser.parse_args()
    if not args.file.is_file():
        parser.error(f"{args.file} is not a file")
    try:
        report = check(args.file, args.max_bytes)
    except FileNotFoundError as error:
        parser.exit(2, f"{error.filename} is required\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
