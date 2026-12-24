#!/usr/bin/env python3
"""Assemble observed frames, explanatory stills or continuous rendered MP4 media.

No downloads, recorder, browser control or narration-engine imports occur here.
"""
from __future__ import annotations

import argparse
from array import array
from bisect import bisect_right
from fractions import Fraction
import hashlib
import html
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import wave
import unicodedata

_presentation_spec = importlib.util.spec_from_file_location("movie_presentation", Path(__file__).with_name("presentation.py"))
presentation = importlib.util.module_from_spec(_presentation_spec)
_presentation_spec.loader.exec_module(presentation)
style_module = presentation.style_module
_disclosure_spec = importlib.util.spec_from_file_location("movie_disclosure", Path(__file__).with_name("disclosure.py"))
disclosure = importlib.util.module_from_spec(_disclosure_spec)
_disclosure_spec.loader.exec_module(disclosure)


def regular(path: Path, root: Path | None = None) -> Path:
    path = path.absolute()
    reason = (f"not its real path {path.resolve()}" if path.resolve() != path else "not found" if not path.exists()
              else "not a file" if not path.is_file() else "empty" if path.stat().st_size == 0 else None)
    if reason:
        raise ValueError(f"input must be a nonempty regular nonsymlink file: {path} ({reason})")
    if root is not None and not path.is_relative_to(root):
        raise ValueError(f"input must remain inside the manifest's run directory {root}: {path}")
    return path


def number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("timestamps must be finite numbers")
    return float(value)


def frame_rate(data: dict, frames: list, kind: str, override: float | None) -> tuple[float, str]:
    if override is not None:
        rate = number(override)
        if not 0 < rate <= 30:
            raise ValueError("fps must be positive and at most 30")
        return rate, "override"
    if kind == ".gif" or data.get("mode", "evidence") == "explainer":
        return 10.0, "default"
    if "capture_edit" in data:
        edit = data["capture_edit"]
        return edit["rate"], edit["fps_source"]
    if "source_fps" in data:
        rate = number(data["source_fps"])
        if rate <= 0:
            raise ValueError("source_fps must be positive")
        return min(30.0, rate), "source_fps"
    if len(frames) >= 3:
        # CDP may omit stable frames: exclude the final hold and resist isolated idle gaps.
        interval = median(b[1] - a[1] for a, b in zip(frames, frames[1:]))
        return min(30.0, 1000 / interval), "timestamps"
    return 10.0, "fallback"


def cut_capture(source, ranges):
    if source.name != "capture.manifest.json":
        raise ValueError("expected the original capture.manifest.json")
    raw = regular(source).read_bytes()
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get("mode") != "evidence"
            or data.keys() - {"mode", "end_ms", "frames"}
            or not isinstance(data.get("frames"), list)
            or type(data.get("end_ms")) is not int or data["end_ms"] > 2**53 - 1):
        raise ValueError("use the original capture manifest, before captions, audio or effects")
    for row in data["frames"]:
        if (not isinstance(row, dict) or row.keys() != {"timestamp_ms", "path"}
                or type(row["timestamp_ms"]) is not int or not 0 <= row["timestamp_ms"] < data["end_ms"]
                or not isinstance(row["path"], str)
                or not Path(row["path"]).is_absolute()):
            raise ValueError("expected absolute frame paths and integer timestamps in ms")
    frames, end, _ = timeline(data, source.parent)
    metadata = regular(source.with_name("capture.metadata.json")).read_bytes()
    recorded = json.loads(metadata)
    if not isinstance(recorded, dict) or not isinstance(recorded.get("frames"), list) or not recorded["frames"]:
        raise ValueError("invalid capture metadata")
    # capture_motion measures from the first event, even when a later event
    # replaced it at 0 ms. Only retained events have a path and a digest.
    field = recorded["timestamp_field"]
    clock = {"timestamp": "epoch_s", "monotonicTimestamp": "monotonic_s"}[field]
    start_time = number(recorded["frames"][0]["metadata"][field])
    source_end = number(recorded["end"][clock])
    observed, expected = [], {}
    for row in recorded["frames"]:
        if "path" in row:
            elapsed = number(row["metadata"][field]) - start_time
            observed.append({"path": row["path"], "timestamp_ms": round(elapsed * 1000)})
            expected[row["path"]] = row["sha256"]
    if (recorded["end_clock_field"] != clock or round((source_end - start_time) * 1000) != end
            or observed != data["frames"] or len(expected) != len(observed)):
        raise ValueError("capture timeline does not match the original event clock")
    rate, origin = frame_rate(data, frames, ".mp4", None)
    stamps = [row["timestamp_ms"] for row in data["frames"]]
    output, segments, hashes = [], [], {}
    offset = 0
    for start, stop in ranges:
        if (type(start) is not int or type(stop) is not int or not 0 <= start < stop <= end
                or offset + stop - start > 2**53 - 1):
            raise ValueError("invalid range or duration outside the exact millisecond timeline")
        segments.append({"start_ms": start, "end_ms": stop, "output_start_ms": offset})
        # Include the state at the cut, even if the screen has been idle.
        first = bisect_right(stamps, start) - 1
        for i in range(first, len(frames)):
            if stamps[i] >= stop:
                break
            image = frames[i][0]
            if image not in hashes:
                hashes[image] = hashlib.sha256(image.read_bytes()).hexdigest()
                if hashes[image] != expected.get(str(image)):
                    raise ValueError("edited capture frame no longer matches capture metadata")
            output.append({"path": str(image), "timestamp_ms": offset + max(0, stamps[i] - start),
                           "source_timestamp_ms": stamps[i], "source_sha256": hashes[image]})
        offset += stop - start
    edit = {"source": str(source), "sha256": hashlib.sha256(raw).hexdigest(),
            "metadata_sha256": hashlib.sha256(metadata).hexdigest(),
            "rate": rate, "fps_source": origin}
    return {"mode": "evidence", "frames": output, "end_ms": offset,
            "capture_edit": edit, "capture_edit_ranges": segments}


def check_capture_edit(data, root):
    segments = data.get("capture_edit_ranges")
    if not isinstance(data.get("capture_edit"), dict) or not isinstance(segments, list) or not segments:
        raise ValueError("missing capture edit source or ranges")
    ranges = [(item["start_ms"], item["end_ms"]) for item in segments]
    expected = cut_capture(root / "capture.manifest.json", ranges)
    actual = {key: data.get(key) for key in expected}
    if "source_fps" in data or json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("edited capture timing or sources changed; rebuild from the original")


def timeline(data: dict, root: Path, ffprobe: str = "ffprobe") -> tuple[list[tuple[Path, float]], float, list[dict]]:
    if "capture_edit" in data or "capture_edit_ranges" in data:
        check_capture_edit(data, root)
    mode = data.get("mode", "evidence")
    narration_requested = data.get("narration_requested", False)
    if not isinstance(narration_requested, bool):
        raise ValueError("narration_requested must be boolean")
    if mode == "animation":
        source = animation_source(data, root, ffprobe)
        end = source["duration_ms"]
        captions = data.get("captions", [])
        if not isinstance(captions, list):
            raise ValueError("captions must be an ordered list")
        previous = 0.0
        for row in captions:
            start, stop = number(row["start_ms"]), number(row["end_ms"])
            if not previous <= start < stop <= end or not isinstance(row["text"], str):
                raise ValueError("invalid or overlapping animation caption interval/text")
            previous = stop
        return [(Path(source["path"]), 0.0)], end, [] if data.get("caption_style") == "none" else captions
    if mode not in {"evidence", "explainer"}:
        raise ValueError("mode must be evidence or explainer")
    frames = []
    cursor = 0.0
    scene_captions = []
    for row in data["frames"]:
        stamp = number(row["timestamp_ms"]) if mode == "evidence" else cursor
        image = regular(Path(row["path"]), root)
        if image.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise ValueError("frames must be PNG/JPEG")
        if stamp < 0 or (frames and stamp <= frames[-1][1]):
            raise ValueError("frame timestamps must strictly increase")
        frames.append((image, stamp))
        if mode == "explainer":
            voice_duration = 0.0
            if row.get("audio_path") is not None:
                voice = regular(Path(row["audio_path"]), root)
                voice_duration = float(probe(voice, ffprobe)["format"]["duration"]) * 1000
                if not math.isfinite(voice_duration) or voice_duration <= 0:
                    raise ValueError("scene audio must have a finite positive duration")
            source = row.get("source_kind", "capture")
            if source not in {"capture", "rendered"}: raise ValueError("source_kind must be capture or rendered")
            caption = row.get("caption", "")
            if not isinstance(caption, str): raise ValueError("scene caption must be text")
            in_picture = row.get("source_in_picture", False)
            if not isinstance(in_picture, bool): raise ValueError("source_in_picture must be boolean")
            if source == "rendered" and not in_picture:
                label = row.get("source_label", "렌더링 장면")
                if not isinstance(label, str) or not label.strip(): raise ValueError("source_label must be nonempty text")
                caption = "[" + label + "] " + caption
            hold = number(row.get("hold_ms", max(3000, (0 if data.get("caption_style") == "none" else len(caption) * 125), voice_duration + 800)))
            if hold <= 0: raise ValueError("presentation holds must be positive")
            if hold < voice_duration: raise ValueError(f"scene hold {hold:.3f}ms is shorter than accepted narration {voice_duration:.3f}ms")
            if caption: scene_captions.append({"start_ms": cursor, "end_ms": cursor + hold, "text": caption})
            cursor += hold
    end = number(data["end_ms"]) if mode == "evidence" else cursor
    if not frames or frames[0][1] != 0 or end <= frames[-1][1]:
        raise ValueError("timeline must start at zero and end after its final frame")
    captions = data.get("captions", scene_captions)
    for row in captions:
        start, stop = number(row["start_ms"]), number(row["end_ms"])
        if not 0 <= start < stop <= end or not isinstance(row["text"], str):
            raise ValueError("invalid caption interval/text")
    return frames, end, [] if data.get("caption_style") == "none" else captions


def packet_cfr_warning(stream: dict, packets: dict, rate: Fraction, nominal: Fraction) -> str:
    try:
        time_base = Fraction(stream["time_base"])
        rows = packets["packets"]
        if time_base <= 0 or not isinstance(rows, list) or len(rows) < 2:
            raise ValueError("missing packet timing")
        if any(not isinstance(row, dict) or type(row.get("pts")) is not int for row in rows):
            raise ValueError("packet PTS must be integers")
        # Encoded packets may be in decode order when the source has B-frames.
        stamps = sorted(row["pts"] for row in rows)
        intervals = [b - a for a, b in zip(stamps, stamps[1:])]
        expected = 1 / nominal / time_base
        deviations = [abs(interval - expected) for interval in intervals if interval != expected]
        if (any(interval <= 0 for interval in intervals)
                or abs(rate - nominal) >= nominal / 50
                or len(deviations) * 1000 > len(intervals)
                or any(delta >= expected / 50 for delta in deviations)):
            raise ValueError("packet timing exceeds CFR tolerance")
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("animation requires a verified constant frame rate; packet timing is variable or ambiguous") from exc
    return (f"average frame rate {stream['avg_frame_rate']} differs from nominal {stream['r_frame_rate']}; "
            f"{len(deviations)} of {len(intervals)} packet intervals deviate by < 2%; treated as constant")


def fit_audio(label: str, audio_ms: float, video_ms: float, frame_ms: float, warnings: list | None = None,
              outcome: str = "cut to the video end") -> float:
    """Return the audio length inside the movie; accept an overrun of at most one frame, never over 100ms."""
    frame_ms = min(frame_ms, 100)  # sparse captures can run below 1fps, where one frame would hide lost speech
    excess = audio_ms - video_ms
    lengths = f"{label} {audio_ms:.3f}ms, video {video_ms:.3f}ms, difference {excess:+.3f}ms"
    if not audio_ms > 0 or excess > frame_ms + .001:
        raise ValueError(f"{lengths}; audio must be nonempty and exceed the video by at most one frame up to 100ms ({frame_ms:.3f}ms here)")
    if excess > .001 and warnings is not None:
        warnings.append(f"{lengths}; {outcome}")
    return min(audio_ms, video_ms)


def animation_source(data: dict, root: Path, ffprobe: str, warnings: list | None = None) -> dict:
    if "frames" in data or "end_ms" in data:
        raise ValueError("animation uses video_path and measured duration, not frames/end_ms")
    path = regular(Path(data["video_path"]), root)
    if path.suffix.lower() != ".mp4":
        raise ValueError("animation requires a rendered MP4")
    info = probe(path, ffprobe)
    streams = [s for s in info["streams"] if s.get("codec_type") == "video"]
    if len(streams) != 1:
        raise ValueError("animation requires exactly one video stream")
    stream = streams[0]
    try:
        rate = Fraction(stream["avg_frame_rate"])
        nominal = Fraction(stream["r_frame_rate"])
    except (TypeError, ValueError, ZeroDivisionError, KeyError) as exc:
        raise ValueError("animation requires a verified constant frame rate") from exc
    duration = number(float(stream["duration"]))
    width, height = int(stream["width"]), int(stream["height"])
    if rate <= 0 or nominal <= 0 or duration <= 0 or width <= 0 or height <= 0:
        raise ValueError("animation requires positive duration/geometry and a constant frame rate")
    if rate != nominal:
        result = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_packets",
                                 "-show_entries", "packet=pts", "-of", "json", str(path)],
                                capture_output=True, text=True, check=True)
        warning = packet_cfr_warning(stream, json.loads(result.stdout), rate, nominal)
        if warnings is not None:
            warnings.append(warning)
        rate = nominal
    audio = [s for s in info["streams"] if s.get("codec_type") == "audio"]
    if len(audio) > 1:
        raise ValueError("select a rendered source with at most one embedded audio stream")
    audio_duration = number(float(audio[0]["duration"])) if audio else 0.0
    if audio:
        fit_audio("embedded audio", audio_duration * 1000, duration * 1000, 1000 / float(rate))
    return {"path": str(path), "duration_ms": duration * 1000, "fps": float(rate),
            "fps_ratio": str(rate), "width": width, "height": height,
            "audio_codec": audio[0]["codec_name"] if audio else None,
            "audio_channels": audio[0]["channels"] if audio else None,
            "audio_duration_ms": audio_duration * 1000}


def load_manifest(path: Path) -> tuple[list[tuple[Path, float]], float, list[dict]]:
    path = regular(path)
    return timeline(json.loads(path.read_text(encoding="utf-8")), path.parent)


def probe(path: Path, ffprobe: str = "ffprobe") -> dict:
    result = subprocess.run([ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def srt_time(ms: float) -> str:
    value = round(ms)
    return f"{value // 3600000:02}:{value // 60000 % 60:02}:{value // 1000 % 60:02},{value % 1000:03}"


# Motionmaxxing provider checks plus the video assembly and caption paths.
VIDEO_FILTERS = frozenset({
    "drawtext", "subtitles", "loudnorm", "sidechaincompress", "freezedetect", "ebur128", "tile",
    "scale", "fps", "pad", "concat", "overlay", "apad", "palettegen", "paletteuse",
    "split", "bbox", "volumedetect", "color", "format", "zoompan", "aresample", "select", "metadata",
    "silencedetect", "aformat", "asetnsamples", "astats", "ametadata", "atrim", "asetpts", "afade",
    "amix", "adelay", "volume", "alimiter",
})
VIDEO_ENCODERS = frozenset({"libx264", "aac", "gif", "png", "mov_text", "pcm_s16le", "libmp3lame"})


def ffmpeg_names(executable: str, option: str) -> set[str]:
    result = subprocess.run([executable, "-hide_banner", option], capture_output=True, text=True,
                            check=True, timeout=15)
    return {parts[1] for line in result.stdout.splitlines()
            if len(parts := line.split()) > 1 and re.fullmatch(r"[.A-Z]{2,6}", parts[0])}


def subtitle_filter(ffmpeg: str = "ffmpeg") -> bool:
    return "subtitles" in ffmpeg_names(ffmpeg, "-filters")


def ffmpeg_candidates(override: str | None):
    selected = override or os.environ.get("TIGERKIT_FFMPEG")
    if selected:
        if executable := shutil.which(selected):
            yield executable
        return
    seen = set()
    for directory in os.get_exec_path():
        executable = shutil.which("ffmpeg", path=directory)
        if executable and executable not in seen:
            seen.add(executable)
            yield executable
    if brew := shutil.which("brew"):
        try:
            result = subprocess.run([brew, "--prefix", "ffmpeg-full"], capture_output=True, text=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            return
        candidate = Path(result.stdout.strip()) / "bin/ffmpeg"
        if result.returncode == 0 and candidate.is_absolute() and str(candidate) not in seen:
            if executable := shutil.which(str(candidate)):
                yield executable


def paired_ffprobe(ffmpeg: str) -> str | None:
    sibling = Path(ffmpeg).parent / ("ffprobe.exe" if os.name == "nt" else "ffprobe")
    return shutil.which(str(sibling.absolute())) or shutil.which("ffprobe")


def media_tools(override: str | None, captions: bool) -> tuple[str, str, bool]:
    fallback = None
    probe_error = None
    for ffmpeg in ffmpeg_candidates(override):
        ffprobe = paired_ffprobe(ffmpeg)
        if not ffprobe:
            continue
        try:
            burn = captions and subtitle_filter(ffmpeg)
        except (OSError, subprocess.SubprocessError) as error:
            probe_error = error
            continue
        if burn or not captions:
            return ffmpeg, ffprobe, burn
        if fallback is None:
            fallback = ffmpeg, ffprobe, False
    if fallback is not None:
        return fallback
    if probe_error is not None:
        raise probe_error
    raise ValueError("could not locate an executable FFmpeg/FFprobe pair in the configured paths")


def diagnose_media_tools(override: str | None) -> dict:
    candidates = []
    for ffmpeg in ffmpeg_candidates(override):
        ffprobe = paired_ffprobe(ffmpeg)
        try:
            filters = VIDEO_FILTERS - ffmpeg_names(ffmpeg, "-filters")
            encoders = VIDEO_ENCODERS - ffmpeg_names(ffmpeg, "-encoders")
            if ffprobe:
                subprocess.run([ffprobe, "-version"], capture_output=True, check=True, timeout=15)
        except (OSError, subprocess.SubprocessError) as error:
            candidates.append({"ffmpeg_path": ffmpeg, "ffprobe_path": ffprobe,
                               "status": "unverified", "error": type(error).__name__})
            continue
        status = "ready" if ffprobe and not filters and not encoders else "incomplete"
        candidates.append({"ffmpeg_path": ffmpeg, "ffprobe_path": ffprobe,
                           "subtitles_filter": "subtitles" not in filters, "status": status,
                           "missing_filters": sorted(filters), "missing_encoders": sorted(encoders)})
        if status == "ready":
            return {**candidates[-1], "candidates": candidates}
    result = (next((item for item in candidates if item["status"] == "incomplete"), candidates[0])
              if candidates else {"status": "unverified", "reason": "not found in configured paths"})
    return {**result, "candidates": candidates}


def diagnostic(exc: subprocess.CalledProcessError) -> str:
    raw = exc.stderr or b""
    if isinstance(raw, bytes): raw = raw.decode("utf-8", errors="replace")
    tail = "\n".join(raw.splitlines()[-4:])
    # Redact to the line boundary: paths and header values may contain spaces.
    tail = re.sub(r"(?im)(token|password|authorization|cookie|secret|api[_-]?key)\s*[:=][^\r\n]*", r"\1=<redacted>", tail)
    tail = re.sub(r"https?://[^\r\n]*|(?:[A-Za-z]:)?[/\\][^\r\n]*", "<path-or-url>", tail)
    tail = re.sub(r"(['\"])[^'\"\n]*\1", "<quoted-value>", tail)
    return f"ffmpeg/ffprobe exited {exc.returncode}: " + tail[-600:]


def audio_scenes(data: dict, frames: list, end: float, root: Path, ffprobe: str) -> list[tuple[float, float, Path | None, float]]:
    if data.get("mode", "evidence") == "explainer":
        if "scenes" in data:
            raise ValueError("explainer uses frame audio_path, not evidence scenes")
        rows = [{"start_ms": frame[1], "audio_path": row.get("audio_path")} for row, frame in zip(data["frames"], frames)]
    else:
        if any(row.get("audio_path") is not None for row in data.get("frames", [])):
            raise ValueError("evidence audio belongs in scenes with observed start_ms")
        rows = data.get("scenes", [])
        if not isinstance(rows, list):
            raise ValueError("scenes must be an ordered list")
    result = []
    for i, row in enumerate(rows):
        start = number(row["start_ms"])
        stop = number(rows[i + 1]["start_ms"]) if i + 1 < len(rows) else end
        if not 0 <= start < stop <= end:
            raise ValueError("scene starts must strictly increase inside the observed timeline")
        voice = regular(Path(row["audio_path"]), root) if row.get("audio_path") is not None else None
        duration = 0.0
        if voice:
            info = probe(voice, ffprobe)
            duration = number(float(info["format"]["duration"])) * 1000
            if not any(s.get("codec_type") == "audio" for s in info["streams"]) or not 0 < duration <= stop - start:
                raise ValueError(f"scene narration {duration:.3f}ms overlaps the next scene or exceeds the movie ({stop - start:.3f}ms available)")
        result.append((start, stop, voice, duration))
    return result


def compare_narration(ffmpeg, reference, movie, end, stage, env):
    """Compare decoded audio on the approved timeline, including the silent tail."""
    rate = 8000
    for label, source in (("reference", reference), ("encoded", movie)):
        subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-n", "-copyts", "-start_at_zero",
                        "-i", str(source), "-map", "0:a:0", "-ac", "1",
                        "-af", f"aresample={rate}:async=1:first_pts=0,atrim=end={end / 1000}", "-f", "s16le",
                        str(stage / (label + ".pcm"))], env=env, capture_output=True, check=True)
    mismatches = []
    compared = 0
    with (stage / "reference.pcm").open("rb") as original, (stage / "encoded.pcm").open("rb") as encoded:
        for second in range(math.ceil(max(os.fstat(original.fileno()).st_size, os.fstat(encoded.fileno()).st_size) / (2 * rate))):
            left = array("h", original.read(2 * rate).ljust(2 * rate, b"\0"))
            right = array("h", encoded.read(2 * rate).ljust(2 * rate, b"\0"))
            if sys.byteorder != "little":
                left.byteswap()
                right.byteswap()
            left_power = sum(value * value for value in left)
            right_power = sum(value * value for value in right)
            if max(left_power, right_power) <= rate * 180 ** 2:
                continue
            compared += 1
            cross = sum(a * b for a, b in zip(left, right))
            if (not .25 * left_power <= right_power <= 4 * left_power
                    or cross < .8 * math.sqrt(left_power * right_power)):
                mismatches.append(second)
    return {"status": "pass" if compared and not mismatches else "fail",
            "reference": str(reference) if reference.parent != stage else "assembled scene WAV",
            "compared_seconds": compared, "mismatch_seconds": mismatches}


def scene_audio(scenes: list, root: Path, stage: Path, env: dict, ffmpeg: str) -> tuple[Path, float]:
    output = stage / "scene-audio.wav"
    speech_end = 0.0
    with wave.open(str(output), "wb") as joined:
        joined.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        samples_written = 0
        for i, (start, stop, voice, duration) in enumerate(scenes):
            gap = round(start * 22050 / 1000) - samples_written
            while gap > 0:
                count = min(gap, 32768)
                joined.writeframesraw(b"\0" * count * 2)
                samples_written += count
                gap -= count
            cmd = [ffmpeg, "-v", "error", "-nostdin", "-n"]
            if voice is not None:
                speech_end = max(speech_end, start + duration)
                cmd += ["-i", str(voice), "-af", "apad"]
            else:
                cmd += ["-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono"]
            raw = stage / f"scene-{i}.pcm"
            cmd += ["-t", str((stop - start) / 1000), "-ac", "1", "-ar", "22050", "-f", "s16le", str(raw)]
            subprocess.run(cmd, env=env, capture_output=True, check=True)
            with raw.open("rb") as source:
                while block := source.read(65536):
                    joined.writeframesraw(block)
                    samples_written += len(block) // 2
    return output, speech_end


caption_layout = style_module.caption_layout


def caption_srt(captions):
    # FFmpeg never decodes entities in SRT but drops <String> as a tag; U+2060 keeps it literal.
    # The same mark tells a literal &lt; from the escaped < of SRT files made before this.
    return "\n\n".join(f"{i+1}\n{srt_time(c['start_ms'])} --> {srt_time(c['end_ms'])}\n" +
                       re.sub(r"<(?=[^<>]*>)|&(?=(?:amp|lt|gt);)", "\\g<0>\u2060", style_module.caption_body(c["text"]))
                       for i, c in enumerate(captions)) + "\n"


def caption_vtt(captions):
    return "WEBVTT\n\n" + "\n\n".join(
        f"{i + 1}\n{srt_time(c['start_ms']).replace(',', '.')} --> {srt_time(c['end_ms']).replace(',', '.')}\n" +
        html.escape(style_module.caption_body(c["text"]), quote=False) for i, c in enumerate(captions)) + "\n"


def band_caption_boxes(captions, band_filter, width, height, ffmpeg, stage, env):
    # Sample once per change in active cues, including simultaneous captions.
    spans = [(round(c["start_ms"]), round(c["end_ms"]), c["text"]) for c in captions]
    times = {ms: i*1000 for i, ms in enumerate(sorted({ms for a,b,_ in spans for ms in (a,b)}))}
    samples = [{"start_ms": times[a], "end_ms": times[b], "text": body} for a,b,body in spans]
    (stage/"measure-captions.srt").write_text(caption_srt(samples), encoding="utf-8")
    result = subprocess.run([ffmpeg, "-v", "info", "-nostdin", "-f", "lavfi", "-i",
        f"color=c=black:s={width}x{height}:r=1", "-vf",
        band_filter.replace("filename=captions.srt", "filename=measure-captions.srt") + ",bbox=min_val=24",
        "-frames:v", str(len(times)-1), "-f", "null", "-"],
        cwd=stage, env=env, capture_output=True, text=True, check=True)
    guard = math.ceil(height / 144) + 2
    return [[int(x)-guard,int(y)-guard,int(w)+2*guard,int(h)+2*guard]
            for x,y,w,h in re.findall(r" x1:(\d+) x2:\d+ y1:(\d+) y2:\d+ w:(\d+) h:(\d+)", result.stderr)]


def cached_scene_base(frames, end, rate, ffmpeg, ffprobe, stage, root, width, height):
    """Cache lossless, captionless still scenes; quantize boundaries once on the output clock."""
    cache = root / ".movie-cache"
    cache.mkdir(exist_ok=True)
    if cache.resolve() != cache or not cache.is_dir():
        raise ValueError("scene cache must be a run-owned nonsymlink directory")
    binary = Path(ffmpeg).resolve().stat()
    identity = [str(Path(ffmpeg).resolve()), binary.st_size, binary.st_mtime_ns]
    hits = misses = 0
    clips = []
    for i, (image, start) in enumerate(frames):
        stop = frames[i+1][1] if i+1 < len(frames) else end
        count = math.ceil(stop * float(rate) / 1000) - math.ceil(start * float(rate) / 1000)
        if count <= 0:
            continue
        geometry = next(x for x in probe(image, ffprobe)["streams"] if x["codec_type"] == "video")
        if (math.ceil(int(geometry["width"])/2)*2, math.ceil(int(geometry["height"])/2)*2) != (width, height):
            raise ValueError("scene cache requires equal source geometry")
        key = hashlib.sha256(json.dumps([hashlib.sha256(image.read_bytes()).hexdigest(),
            count, str(rate), width, height, identity, "lossless-scene-v1"]).encode()).hexdigest()
        entry = cache / key
        clip, receipt = entry / "scene.mp4", entry / "receipt.json"
        if entry.exists():
            if entry.resolve() != entry or not entry.is_dir():
                raise ValueError("scene cache entry must be a nonsymlink directory")
            regular(clip, root); regular(receipt, root)
            if json.loads(receipt.read_text())["sha256"] != hashlib.sha256(clip.read_bytes()).hexdigest():
                raise ValueError("scene cache content changed; preserve and inspect it")
            hits += 1
        else:
            candidate = stage / (key + ".mp4")
            subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-n", "-loop", "1", "-i", str(image),
                "-vf", f"fps={rate},pad={width}:{height}", "-frames:v", str(count), "-c:v", "libx264",
                "-crf", "0", "-threads", "1", "-pix_fmt", "yuv420p", "-an", str(candidate)],
                capture_output=True, check=True)
            # Publish the complete clip/receipt pair atomically. An interrupted temporary
            # entry is ignored, so a retry can encode it again without deleting any file.
            with tempfile.TemporaryDirectory(prefix="pending-", dir=cache) as pending:
                temporary = Path(pending)
                os.link(candidate, temporary / "scene.mp4")
                (temporary / "receipt.json").write_text(json.dumps(
                    {"sha256":hashlib.sha256(candidate.read_bytes()).hexdigest()}))
                os.rename(temporary, entry)
            misses += 1
        # Paths are generated hexadecimal names; no caller-authored concat syntax.
        local = stage / (key + "-cached.mp4")
        if not local.exists(): os.link(clip, local)
        clips.append("file '" + local.name + "'")
    (stage / "scene-clips.txt").write_text("\n".join(clips) + "\n")
    base = stage / "captionless-base.mp4"
    subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-n", "-f", "concat", "-safe", "1", "-i",
                    "scene-clips.txt", "-c", "copy", str(base)], cwd=stage, capture_output=True, check=True)
    return base, {"hits":hits, "encoded":misses, "path":str(cache), "timing":"output-frame-quantized"}


def build(manifest: Path, output: Path, audio: Path | None = None, ffmpeg: str | None = None,
          fps: float | None = None, crf: int | None = None, caption_size: float | None = None, check_only: bool = False) -> dict:
    manifest = regular(manifest)
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("movie manifest must be an object")
    animation = data.get("mode") == "animation"
    default_delivery = "soft" if animation else "hard"
    delivery = data.get("caption_delivery", "none" if data.get("caption_style") == "none" else default_delivery)
    if not isinstance(delivery, str) or delivery not in {"none", "soft", "hard"}:
        raise ValueError("caption_delivery must be none, soft or hard")
    if delivery == "none":
        data = {**data, "caption_style": "none"}
    elif data.get("caption_style") == "none":
        raise ValueError("caption_delivery conflicts with caption_style none")
    elif animation and delivery == "hard" and "caption_style" not in data:
        data = {**data, "caption_style": "overlay-rounded"}
    root = manifest.parent
    mode = data.get("mode", "evidence")
    receipt_paths = data.get("tts_receipts", [])
    if not isinstance(receipt_paths, list) or any(not isinstance(p, str) for p in receipt_paths):
        raise ValueError("tts_receipts must be a list of run-owned JSON paths")
    tts_receipts = [json.loads(regular(Path(p), root).read_text(encoding="utf-8")) for p in receipt_paths]
    if any(not isinstance(r, dict) for r in tts_receipts):
        raise ValueError("TTS receipt must be an object")
    notices = disclosure.required_notices(tts_receipts)
    caption_effects = (
        (delivery == "hard" and data.get("caption_style", "band") != "none")
        or bool(data.get("callouts"))
        or any(row.get("outline", True) for row in data.get("highlights", []) if isinstance(row, dict))
        or bool(notices)
    )
    ffmpeg, ffprobe, caption_support = media_tools(ffmpeg, caption_effects)
    frames, end, captions = timeline(data, root, ffprobe)
    disclosure.check(data, [], end)
    if notices and not caption_support:
        return {"media_status": "blocked", "prerequisite": "ffmpeg-subtitles-filter",
                "check_only": check_only, "output_created": False}
    disclosure_receipt = disclosure.check(
        {**data, "disclosure_scene": [
            {"start_ms": 0, "end_ms": end, "text": notice} for notice in notices]},
        tts_receipts, end)
    source_warnings = []
    source_video = animation_source(data, root, ffprobe, source_warnings) if animation else None
    narration_requested = data.get("narration_requested", False)
    scenes = audio_scenes(data, frames, end, root, ffprobe)
    scene_voices = any(row[2] is not None for row in scenes)
    if scene_voices and audio is not None:
        raise ValueError("scene audio cannot be combined with a separate full track")
    output = output.absolute()
    contact = output.with_name(output.name + ".contact.png")
    if output.parent.resolve() != output.parent or not output.parent.is_dir() or not output.parent.is_relative_to(root):
        raise ValueError(f"output must be a new run-owned path inside the manifest directory {root}: {output}")
    sidecar = output.with_suffix(".srt") if captions else None
    vtt_sidecar = output.with_suffix(".vtt") if captions and delivery == "soft" else None
    if sidecar and (sidecar.resolve() != sidecar or (sidecar.exists() and not sidecar.is_file())):
        raise ValueError("caption sidecar must be a regular run-owned file")
    if vtt_sidecar and (vtt_sidecar.resolve() != vtt_sidecar or (vtt_sidecar.exists() and not vtt_sidecar.is_file())):
        raise ValueError("WebVTT sidecar must be a regular run-owned file")
    # Name every file that would stop this build, so one move clears the way.
    leftovers = [path for path in (output, contact) if path.exists() or path.is_symlink()]
    leftovers += [path for path, text in ((sidecar, caption_srt), (vtt_sidecar, caption_vtt))
                  if path and path.exists() and path.read_bytes() != text(captions).encode()]
    if leftovers:
        raise ValueError("output must be a new run-owned path; move these previous outputs to an archive directory "
                         "(do not copy them) before rebuilding: " + ", ".join(map(str, leftovers)))
    kind = output.suffix.lower()
    if kind not in {".mp4", ".gif"}:
        raise ValueError("output must have an .mp4 or .gif suffix")
    if crf is not None and (kind != ".mp4" or isinstance(crf, bool) or not isinstance(crf, int) or not 0 <= crf <= 51):
        raise ValueError("crf must be an integer from 0 to 51 and applies only to MP4")
    selected_crf = (18 if crf is None else crf) if kind == ".mp4" else None
    if animation and kind == ".mp4":
        selected_fps = source_video["fps"] if fps is None else number(fps)
        if selected_fps <= 0:
            raise ValueError("fps must be positive")
        fps_source = "video_stream" if fps is None else "override"
    else:
        selected_fps, fps_source = frame_rate(data, frames, kind, fps)
    rate = Fraction(selected_fps).limit_denominator(100000)
    rate_text = f"{rate.numerator}/{rate.denominator}"
    warnings = source_warnings
    if animation:
        warnings.append("rendered video is re-encoded; it is not observed application evidence")
        if not math.isclose(selected_fps, source_video["fps"], rel_tol=1e-9):
            warnings.append(f"frame rate explicitly converted from {source_video['fps_ratio']} to {rate_text}")
    if "capture_edit" in data:
        warnings.append("edited capture: output timing is not observed latency or acceptance evidence")
    if fps_source == "timestamps":
        warnings.append("source fps estimated from median capture intervals; idle/event-driven captures may not expose the original rate")
    elif fps_source == "fallback":
        warnings.append("source fps unavailable: fewer than three frames; using 10fps")
    errors = []
    burn = bool(captions) and delivery == "hard" and caption_support
    captions_blocked = bool(captions) and delivery == "hard" and not caption_support
    image_stream = next(s for s in probe(frames[0][0], ffprobe)["streams"] if s["codec_type"] == "video")
    source_width, source_height = int(image_stream["width"]), int(image_stream["height"])
    width, height = math.ceil(source_width/2)*2, math.ceil(source_height/2)*2
    if animation and (width, height) != (source_width, source_height):
        warnings.append("odd source dimensions padded to even dimensions for yuv420p")
    caption_style, callouts, highlights = presentation.validate(data, source_width, source_height, end)
    band = caption_style == "band" and (mode == "evidence" or (animation and burn))
    overlay = caption_style in {"overlay", "overlay-rounded"}
    layout = caption_layout(source_height, band, caption_size, lines=3 if animation and burn else 1,
                            width=width if overlay else None)
    band_filter = (f"subtitles=filename=captions.srt:fontsdir=fonts:force_style='FontName={style_module.FONT_NAME},"
                   f"FontSize={layout['font_size']:.6f},MarginV={layout['margin_v']:.6f},"
                   f"Alignment=2,Outline={0 if band else 1},Bold=1'")
    enhanced = (burn and overlay) or bool(callouts) or bool(highlights)
    if enhanced:
        for image, _ in frames[1:]:
            geometry = next(s for s in probe(image, ffprobe)["streams"] if s["codec_type"] == "video")
            if (int(geometry["width"]), int(geometry["height"])) != (source_width, source_height):
                raise ValueError("presentation coordinates require equal-sized source frames")
    presentation_blocked = (bool(callouts) or any(row.get("outline", True) for row in highlights)) and not caption_support
    if captions_blocked or presentation_blocked:
        return {"media_status": "blocked", "prerequisite": "ffmpeg-subtitles-filter",
                "check_only": check_only, "output_created": False}
    presentation_receipt = {"caption_style": caption_style, "caption_boxes": [], "callout_boxes": [], "zoom_plan": []}
    # Conservative estimate only: font metrics and line breaking vary by renderer.
    for index, caption in enumerate(captions, 1):
        if not burn or caption_style != "band":
            continue
        lines = style_module.caption_body(caption["text"]).split("\n")
        units = max(sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in line)
                    for line in lines)
        estimated_lines = max(len(lines), math.ceil(units * layout["size_px"] / 2 / (source_width * .9)))
        if estimated_lines > 1:
            warnings.append(f"caption {index}: caption_lines_estimate > 1 ({estimated_lines}); inspect decoded frames and split or resize it")
    if kind == ".gif" and audio is not None:
        warnings.append("GIF has no audio; narration omitted")
        audio = None
    frame_ms = 1000 / float(rate)
    audio_duration = 0
    if audio is not None:
        try:
            audio = regular(audio, root)
            info = probe(audio, ffprobe)
            duration = float(info["format"]["duration"])
            if not any(s.get("codec_type") == "audio" for s in info["streams"]):
                raise ValueError("no audio stream")
            audio_duration = fit_audio("audio", duration * 1000, end, frame_ms, warnings)
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
            reason = f": {exc}" if isinstance(exc, ValueError) else ""
            if animation:
                raise ValueError("animation audio must be available and fit the rendered video duration" + reason) from None
            warnings.append("audio omitted: invalid, unavailable or longer than movie; captions retained" + reason)
            audio = None
    def reference_wav(key):
        if key not in data or data[key] is None:
            return None, None
        path = regular(Path(data[key]), root)
        if kind != ".mp4" or path.suffix.lower() != ".wav":
            raise ValueError(f"{key} must be a run-owned WAV for MP4")
        info = probe(path, ffprobe)
        duration_ms = float(info["format"]["duration"]) * 1000
        if (info["format"]["format_name"] != "wav"
                or not any(stream["codec_type"] == "audio" for stream in info["streams"])):
            raise ValueError(f"{key} must contain WAV audio")
        return path, fit_audio(key, duration_ms, end, frame_ms, warnings)

    reference, _ = reference_wav("narration_reference_path")
    _, speech_end = reference_wav("speech_reference_path")
    if speech_end is not None and not (animation and narration_requested):
        raise ValueError("speech_reference_path requires animation with narration_requested")
    audio_role = data.get('audio_role')
    if audio_role not in (None, 'narration', 'mixed'):
        raise ValueError('audio_role must be narration or mixed')
    native_audio = bool(animation and source_video["audio_codec"] and kind == ".mp4")
    compact_native_audio = bool(native_audio and (audio_role == 'narration' or
                                (audio_role is None and narration_requested and
                                 (source_video['audio_channels'] == 1 or bool(tts_receipts)))))
    if animation and source_video["audio_codec"]:
        if audio is not None or scene_voices:
            raise ValueError("embedded audio cannot be combined with another narration track; select one source")
        if native_audio:
            audio = frames[0][0]
            audio_duration = fit_audio("embedded audio", source_video["audio_duration_ms"], end, 1000 / source_video["fps"], warnings,
                                       "cut to the video end" if compact_native_audio else "copied up to the packet that crosses the video end")
        else:
            warnings.append("GIF has no audio; embedded source audio omitted")
    with tempfile.TemporaryDirectory(prefix="movie-", dir=output.parent) as directory:
        stage = Path(directory)
        env = dict(os.environ, TMPDIR=directory, XDG_CACHE_HOME=str(stage / "cache"))
        if caption_support:
            shutil.copytree(Path(__file__).resolve().parents[1] / style_module.FONT_DIR, stage / "fonts")
        if scene_voices and kind == ".mp4" and not check_only:
            audio, audio_duration = scene_audio(scenes, root, stage, env, ffmpeg)
        elif scene_voices and kind == ".gif":
            warnings.append("GIF has no audio; scene narration omitted")
        elif scene_voices and check_only:
            # Match scene_audio(): its returned duration is the last audible sample,
            # not the padded video timeline (which can end with silence).
            audio_duration = max((start + duration for start, _, voice, duration in scenes if voice is not None), default=0)
        if narration_requested:
            if audio is None and not (check_only and scene_voices and kind == ".mp4"): errors.append("narration-missing")
            if caption_style != "none" and not captions:
                errors.append("narration-subtitles-short")
        if speech_end is not None and speech_end > audio_duration + frame_ms:
            errors.append("narration-speech-past-audio")
        if caption_style != "none" and captions:
            last_caption_end = max(row["end_ms"] for row in captions)
            if speech_end is None:
                if last_caption_end < audio_duration:
                    errors.append("narration-subtitles-short")
            else:
                if last_caption_end < speech_end - frame_ms:
                    errors.append("narration-subtitles-short")
                if last_caption_end > speech_end + frame_ms:
                    errors.append("narration-subtitles-past-speech")
        prepared_filters = []
        if enhanced:
            prepared_filters, presentation_receipt = presentation.prepare(
                data, captions if burn else [], width, height, end, layout["size_px"],
                float(rate), ffmpeg, stage, env, warnings)
        if notices:
            # Measure glyph coverage in the selected libass font before any encoding.
            metrics = presentation.TextMetrics(ffmpeg, stage, env)
            short_edge = min(width, height)
            notice_size = max(14, round(short_edge / 30))
            outline = max(1, notice_size / 13)
            margin = max(12, round(height * .025))
            if any("\n" in notice or "\r" in notice for notice in notices):
                raise ValueError("TTS disclosure must be a single line")
            notice_line = " · ".join(notices)
            ink = metrics.line(notice_line, notice_size, "Disclosure", outline)
            ink_width, ink_height = ink[:2]
            lines = [{"text": notice_line, "metrics": ink}]
            line_gap = 0
            available_width = width - margin * 2
            if ink_width > available_width:
                wrapped = metrics.wrap("\n".join(notices), notice_size, available_width, "Disclosure", outline)
                lines, ink_width, ink_height, line_gap = (wrapped["lines"], wrapped["width"],
                    wrapped["height"], wrapped["gap"])
            output_height = height + (layout["band_px"] if burn and band else 0)
            bottom_margin = max(4, round(short_edge * .008)) if burn and caption_style == "band" else margin
            if ink_width > available_width or ink_height > output_height - margin - bottom_margin:
                raise ValueError("TTS disclosure does not fit the output; shorten the notice")
            right, bottom = width-margin-ink_width, output_height-bottom_margin-ink_height
            corners = [(right,bottom,"bottom-right"), (margin,bottom,"bottom-left"),
                       (right,margin,"top-right"), (margin,margin,"top-left")]
            if animation and width < height and caption_style in {"overlay", "overlay-rounded", "none"}:
                # Leave the lower subtitle area clear in both the MP4 and its feedback source.
                corners = corners[2:] + corners[:2]
            bounds = [(x-2,y-2,ink_width+4,ink_height+4) for x,y,_ in corners]
            blocked = presentation.disclosure_blocked(presentation_receipt, width, height, float(rate), set(bounds))
            band_boxes = band_caption_boxes(captions, band_filter, width, output_height, ffmpeg, stage, env) if (
                burn and caption_style == "band") else []
            for (x,y,corner), rect in zip(corners, bounds):
                if rect not in blocked and not any(presentation.intersects(rect, box) for box in band_boxes):
                    break
            else:
                raise ValueError("TTS disclosure overlaps captions, callouts or highlights at every corner; reframe the presentation")
            disclosure_receipt["rendering"] = f"fixed-{corner}-overlay"
            events = []
            for line in lines:
                line_width,line_height,dx,dy = line["metrics"]
                left = x + ink_width - line_width if corner.endswith("right") else x
                tags = f"{{\\an7\\pos({left-dx},{y-dy})\\fs{notice_size}\\bord{outline:g}\\q2}}"
                events.append(presentation.event(0, end, 10, tags + presentation.literal(line["text"]), "Disclosure"))
                y += line_height + line_gap
            (stage / "disclosure.ass").write_text(
                presentation.document(width, output_height, events), encoding="utf-8")
        if check_only:
            return {"media_status": "failed" if errors else "ready", "check_only": True, "output_created": False,
                    "media_validation": {"status": "fail" if errors else "pass", "errors": errors},
                    "presentation": presentation_receipt, "disclosure": disclosure_receipt,
                    "warnings": warnings}
        if not animation:
            lines = ["ffconcat version 1.0"]
            hashes = []
            for i, (image, stamp) in enumerate(frames):
                name = f"frame-{i:06}{image.suffix.lower()}"
                shutil.copyfile(image, stage / name)
                hashes.append(hashlib.sha256((stage / name).read_bytes()).digest())
                if "capture_edit" in data and hashes[-1].hex() != data["frames"][i]["source_sha256"]:
                    raise ValueError("edited capture frame changed before encoding")
                stop = frames[i + 1][1] if i + 1 < len(frames) else end
                lines.extend([f"file '{name}'", "option framerate 1000000", f"duration {(stop - stamp) / 1000:.9f}"])
            lines.append(f"file 'frame-{len(frames)-1:06}{frames[-1][0].suffix.lower()}'")
            lines.append("option framerate 1000000")
            if mode == "evidence":
                longest = current = 0.0
                for i, digest in enumerate(hashes):
                    stop = frames[i + 1][1] if i + 1 < len(frames) else end
                    current = current + stop - frames[i][1] if i and digest == hashes[i - 1] else stop - frames[i][1]
                    longest = max(longest, current)
                if len(set(hashes)) == 1 or longest / end >= .8:
                    warnings.append("repeated evidence frames dominate the timeline; inspect stable or missing motion")
            (stage / "frames.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        if captions:
            (stage / "captions.srt").write_text(caption_srt(captions), encoding="utf-8")
            if vtt_sidecar:
                (stage / "captions.vtt").write_text(caption_vtt(captions), encoding="utf-8")
        base_video = None
        cache_receipt = None
        if mode == "explainer" and kind == ".mp4":
            base_video, cache_receipt = cached_scene_base(frames, end, rate, ffmpeg, ffprobe,
                                                          stage, root, width, height)
        # Only generated relative frame names/options enter this private concat file.
        cmd = [ffmpeg, "-v", "error", "-nostdin", "-n", "-threads", "1"]
        cmd += ["-i", str(frames[0][0])] if animation else ["-i", str(base_video)] if base_video else ["-f", "concat", "-safe", "0", "-i", "frames.txt"]
        if audio is not None:
            cmd += ["-i", str(audio)]
        soft = bool(captions) and not burn and kind == ".mp4"
        if soft:
            cmd += ["-i", "captions.srt"]
        filters = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
        if not animation or fps is not None or kind == ".gif":
            filters = f"fps={rate_text}," + filters
        if prepared_filters:
            filters += "," + ",".join(prepared_filters)
        if burn:
            # Keep source pixels intact; visible captions live in an appended band.
            if band:
                filters += f",pad=iw:ih+{layout['band_px']}:0:0:black"
            if caption_style == "band":
                filters += "," + band_filter
            else:
                filters += ",subtitles=filename=overlay-captions.ass:fontsdir=fonts"
        if notices:
            filters += ",subtitles=filename=disclosure.ass:fontsdir=fonts"
        if kind == ".mp4":
            cmd += ["-map", "0:v:0"]
            if audio is not None: cmd += ["-map", "1:a:0"]
            if soft:
                cmd += ["-map", f"{2 if audio is not None else 1}:0", "-c:s", "mov_text"]
                if delivery == "soft":
                    cmd += ["-disposition:s:0", "0"]
            if animation:
                cmd += ["-fps_mode", "passthrough"]
            # Full-range sources (ExplainRoo renders yuvj420p) otherwise stay yuvj420p despite -pix_fmt.
            filters += ",scale=out_range=tv,format=yuv420p"
            cmd += ["-vf", filters, "-t", str(end / 1000), "-c:v", "libx264", "-crf", str(selected_crf),
                    "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
            if native_audio and not compact_native_audio:
                cmd += ["-c:a", "copy"]
            elif audio is not None:
                cmd += ["-af", "apad", "-c:a", "aac", "-ac", "1", "-b:a", "48k"]
            else:
                cmd += ["-an"]
        else:
            cmd += ["-filter_complex", filters + ",split[a][b];[a]palettegen[p];[b][p]paletteuse",
                    "-t", str(end / 1000), "-loop", "0", "-an"]
        cmd.append("movie" + kind)
        subprocess.run(cmd, cwd=stage, env=env, capture_output=True, check=True)
        movie = stage / ("movie" + kind)
        info = probe(movie, ffprobe)
        stream = next(s for s in info["streams"] if s["codec_type"] == "video")
        actual_fps = float(Fraction(stream["avg_frame_rate"]))
        # An encoded final frame is quantized to one output-frame interval.
        duration_tolerance = max(.15, 1 / selected_fps)
        if stream["codec_name"] != ("h264" if kind == ".mp4" else "gif") or abs(float(info["format"]["duration"]) - end / 1000) > duration_tolerance:
            raise ValueError("encoded duration/codec differs from the frame timeline")
        if kind == ".mp4" and not math.isclose(actual_fps, float(rate), rel_tol=.001):
            raise ValueError("encoded fps differs from the selected frame rate")
        subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-i", str(movie), "-f", "null", "-"],
                       env=env, capture_output=True, check=True)
        audio_streams = [s for s in info["streams"] if s["codec_type"] == "audio"]
        subtitle_streams = [s for s in info["streams"] if s["codec_type"] == "subtitle"]
        if audio is not None:
            expected_codec = source_video["audio_codec"] if native_audio and not compact_native_audio else "aac"
            expected_channels = source_video["audio_channels"] if native_audio and not compact_native_audio else 1
            expected_duration = audio_duration / 1000 if native_audio and not compact_native_audio else end / 1000
            if not audio_streams or audio_streams[0].get("codec_name") != expected_codec or audio_streams[0].get("channels") != expected_channels:
                errors.append("audio-stream-mismatch")
            elif abs(float(audio_streams[0].get("duration", 0)) - expected_duration) > .15:
                errors.append("audio-duration-mismatch")
        if narration_requested and audio_streams:
            measured = subprocess.run([ffmpeg, "-v", "info", "-nostdin", "-i", str(movie),
                "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"], env=env,
                capture_output=True, text=True, check=True)
            peak = re.search(r"max_volume:\s*(-?[\d.]+) dB", measured.stderr)
            if peak is None or float(peak.group(1)) <= -80:
                errors.append("narration-silent")
        audio_comparison = None
        reference = reference or (audio if audio and audio.suffix.lower() == ".wav" and narration_requested else None)
        if reference is not None and kind == ".mp4":
            audio_comparison = compare_narration(ffmpeg, reference, movie, end, stage, env) if audio_streams else {"status": "fail"}
            if audio_comparison["status"] == "fail":
                errors.append("narration-reference-mismatch")
        samples = min(12, max(1, math.ceil(end / 1000)))
        subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-n", "-i", str(movie),
            "-vf", f"fps={samples * 1000 / end},scale=320:-1,tile=3x{math.ceil(samples / 3)}",
            "-frames:v", "1", "-threads", "1", "contact.png"], cwd=stage, env=env,
            capture_output=True, check=True)
        os.link(stage / "contact.png", contact)
        if sidecar:
            try:
                os.link(stage / "captions.srt", sidecar)
            except FileExistsError:
                if sidecar.resolve() != sidecar or not sidecar.is_file() or sidecar.read_bytes() != (stage / "captions.srt").read_bytes():
                    raise ValueError("caption sidecar appeared during encoding; it was preserved") from None
        if vtt_sidecar:
            try:
                os.link(stage / "captions.vtt", vtt_sidecar)
            except FileExistsError:
                if vtt_sidecar.resolve() != vtt_sidecar or not vtt_sidecar.is_file() or vtt_sidecar.read_bytes() != (stage / "captions.vtt").read_bytes():
                    raise ValueError("WebVTT sidecar appeared during encoding; it was preserved") from None
        # Exclusive create preserves unrelated files even if output appeared during encoding.
        try:
            os.link(movie, output)
        except FileExistsError:
            raise ValueError("output appeared during encoding; it was preserved") from None
    if kind == ".gif" and output.stat().st_size > 5 * 1024 * 1024:
        warnings.append("GIF exceeds the 5MiB target; retained locally with an oversize warning")
    return {"path": str(output), "media_type": "video/mp4" if kind == ".mp4" else "image/gif", "duration_ms": end,
            "mode": mode, "timing": ("rendered" if animation else "presentation" if mode == "explainer"
                                     else "edited" if "capture_edit" in data else "observed"),
            "fps": actual_fps, "selected_fps": float(rate), "fps_source": fps_source,
            "encoder": "libx264" if kind == ".mp4" else "gif", "crf": selected_crf,
            "width": int(stream["width"]), "height": int(stream["height"]), "pixel_format": stream["pix_fmt"],
            "color_range": stream.get("color_range"), "color_space": stream.get("color_space"),
            "encoded_duration_ms": float(info["format"]["duration"]) * 1000,
            "audio": audio is not None, "audio_comparison": audio_comparison, "warnings": warnings,
            "source_video": source_video, "source_audio_preserved": native_audio and not compact_native_audio, "audio_compacted": compact_native_audio,
            "ffmpeg_path": ffmpeg, "ffprobe_path": ffprobe,
            "media_status": "failed" if errors else "ready",
            "media_validation": {"status": "fail" if errors else "pass", "errors": errors},
            "contact_sheet": str(contact),
            "prerequisite": None,
            "subtitles": "hard" if burn else "soft" if soft else "sidecar" if captions else "none",
            "subtitle_default": bool(subtitle_streams[0].get("disposition", {}).get("default")) if subtitle_streams else None,
            "subtitles_reason": "user-disabled" if caption_style == "none" else None,
            "caption_size_px": layout["size_px"] if burn else None,
            "caption_band_px": layout["band_px"] if burn else 0,
            "captions_path": str(sidecar) if sidecar else None,
            "captions_vtt_path": str(vtt_sidecar) if vtt_sidecar else None,
            "verification_status": "not-assessed", "source_frames_preserved": True,
            "presentation": presentation_receipt, "disclosure": disclosure_receipt, "scene_cache": cache_receipt,
            # The feedback player draws the same captions over the captionless copy from this spec.
            "caption_style_spec": style_module.spec(width, height, caption_style, layout["size_px"],
                presentation_receipt.get("caption_box_color") or "000000", presentation_receipt.get("caption_box_alpha", .5),
                [b["start_ms"] for b in presentation_receipt["caption_boxes"] if b["position"] == "top"],
                boxes=presentation_receipt["caption_boxes"])
                if burn and caption_style == "overlay-rounded" else None,
            "tts_receipts": receipt_paths}


def compact_check(result):
    """Write caption fields once while preserving every box and its order."""
    presentation = result.get("presentation", {})
    boxes = presentation.get("caption_boxes")
    if not boxes:
        return result
    columns = list(boxes[0])
    if any(list(box) != columns for box in boxes):
        return result
    layout = dict(presentation)
    del layout["caption_boxes"]
    layout["caption_table"] = {"columns": columns, "rows": [list(box.values()) for box in boxes]}
    return {**result, "presentation": layout}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--ffmpeg", help="Use this installed ffmpeg; overrides TIGERKIT_FFMPEG and discovery")
    parser.add_argument("--fps", type=float, help="Override output fps (positive; capture/stills at most 30); scene times stay unchanged")
    parser.add_argument("--crf", type=int, help="MP4 H.264 quality, 0-51 (default 18); lower values retain more detail and may increase size")
    parser.add_argument("--caption-size", type=float, help="Nominal hard-caption size in pixels (overlay: 52 at 1920x1080, 44 at 1080x1920; band: 5%% of final height)")
    parser.add_argument("--check-only", action="store_true", help="Validate media tools, timing, fonts and overlay geometry without movie encoding")
    parser.add_argument("--compact", action="store_true", help="With --check-only, print caption boxes as a JSON table with columns and rows")
    parser.add_argument("--diagnose-ffmpeg", action="store_true", help="Check the installed FFmpeg/FFprobe and video capabilities without installing")
    args = parser.parse_args()
    if args.compact and not args.check_only:
        parser.error("--compact requires --check-only")
    if args.diagnose_ffmpeg:
        if any(value is not None for value in (args.manifest, args.output, args.audio, args.fps, args.crf, args.caption_size)) or args.check_only:
            parser.error("--diagnose-ffmpeg accepts only the optional --ffmpeg override")
    elif args.manifest is None or args.output is None:
        parser.error("--manifest and --output are required for assembly")
    try:
        if args.diagnose_ffmpeg:
            result = diagnose_media_tools(args.ffmpeg)
            print(json.dumps(result))
            return 0 if result["status"] == "ready" else 2
        result = build(args.manifest, args.output, args.audio, args.ffmpeg, args.fps, args.crf, args.caption_size, args.check_only)
        if args.compact:
            print(json.dumps(compact_check(result), ensure_ascii=False, separators=(",", ":")))
        else:
            print(json.dumps(result, ensure_ascii=False))
        return 2 if result["media_status"] == "blocked" else 1 if result["media_status"] == "failed" else 0
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"media_status": "failed", "error": type(exc).__name__,
                          "detail": str(exc) if isinstance(exc, ValueError) else diagnostic(exc) if isinstance(exc, subprocess.CalledProcessError) else "media assembly failed; input frames preserved"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
