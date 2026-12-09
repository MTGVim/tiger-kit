#!/usr/bin/env python3
"""Run pinned Earshot make and hand off only verified WAV outputs."""
import argparse
from array import array
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
import wave

REVISION = "7a7f7c5c70d4a763a1eca4b3666af7c77e313f97"
SOURCE = f"https://codeload.github.com/Leonxlnx/earshot/tar.gz/{REVISION}"
SHA256 = "136763a49f1ad0c9d11ee3f4db8cd9afb0d838ce71366cd88e68943cadd31efa"
RUNTIME_ENV = "TIGERKIT_EARSHOT_VENV"
SETS = {"ui": 17, "game": 22, "arcade": 16, "film": 17}


def runtime_python():
    configured = os.environ.get(RUNTIME_ENV)
    if not configured:
        return None
    root = Path(configured)
    if not root.is_absolute():
        raise ValueError(f"{RUNTIME_ENV} requires an absolute virtual environment path")
    python = root / "bin/python"
    installed = list(root.glob("lib/python*/site-packages/earshot-*.dist-info"))
    if not python.is_file() or not (root / "pyvenv.cfg").is_file() or len(installed) != 1:
        raise ValueError(f"Expected one Earshot installation in {root}")
    if not os.access(python, os.X_OK):
        raise ValueError(f"Earshot virtual environment Python is not executable: {python}")
    provenance = json.loads((installed[0] / "direct_url.json").read_text(encoding="utf-8"))
    archive = provenance["archive_info"]
    fragment = urlsplit(provenance["url"]).fragment
    if fragment != f"sha256={SHA256}" and archive.get("hashes", {}).get("sha256") != SHA256:
        raise ValueError(f"Earshot install record does not identify the pinned archive in {root}")
    return python


def inspect_wav(path, loop):
    if path.is_symlink() or not path.is_file() or path.suffix != ".wav":
        raise ValueError(f"Expected a regular WAV file: {path.name}")
    with wave.open(str(path), "rb") as wav:
        rate, channels = wav.getframerate(), wav.getnchannels()
        frames, width = wav.getnframes(), wav.getsampwidth()
        if rate != 48000 or channels not in (1, 2) or width not in (2, 3) or frames <= 0:
            raise ValueError(f"Unexpected WAV format: {path.name}")
        scale = 1 << (8 * width - 1)
        peak, squares = 0, 0
        first = last = None
        remaining = frames
        while remaining:
            count = min(remaining, 16384)
            data = wav.readframes(count)
            if len(data) != count * channels * width:
                raise ValueError(f"Truncated WAV: {path.name}")
            if width == 2:
                samples = array("h")
                samples.frombytes(data)
                if sys.byteorder != "little":
                    samples.byteswap()
            else:
                samples = [int.from_bytes(data[i:i + 3], "little", signed=True)
                           for i in range(0, len(data), 3)]
            if first is None:
                first = samples[:channels]
            last = samples[-channels:]
            peak = max(peak, max(samples), -min(samples))
            squares += sum(sample * sample for sample in samples)
            remaining -= count
    if not 0 < peak < scale - 1:
        raise ValueError(f"Silent or full-scale samples in WAV: {path.name}")
    result = {"duration_s": frames / rate, "sample_rate_hz": rate, "channels": channels,
              "pcm_bits": width * 8, "sample_peak_dbfs": round(20 * math.log10(peak / scale), 2),
              "rms_dbfs": round(10 * math.log10(squares / (frames * channels * scale ** 2)), 2),
              "loop": loop}
    if loop:
        result["loop_boundary_delta"] = max(abs(a - b) for a, b in zip(first, last)) / scale
    return result


def generate(args, python, staging):
    command = [str(python), "-IB", "-m", "earshot", "make", "--json"]
    if args.set:
        command += ["--set", args.set, "--format", "wav", "-o", "."]
    else:
        command += ["-o", "effect.wav", "--n", str(args.n)]
        if args.duration is not None:
            command += ["--dur", str(args.duration)]
        if args.no_loop:
            command.append("--no-loop")
        if args.sound:
            command += ["--sound", args.sound]
        else:
            command += ["--", args.want + (" loop" if args.loop else "")]
    run = subprocess.run(command, cwd=staging, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=300,
                         env={**os.environ, "NUMBA_CACHE_DIR": str(staging.parent / "numba")})
    if run.returncode:
        detail = run.stderr.strip() or f"Earshot exited with code {run.returncode}"
        if detail.startswith(("earshot make: error: ValueError: no sound in the catalogue",
                              "earshot make: error: ValueError: unknown sound")):
            return {"status": "unsupported", "detail": detail}
        raise ValueError(detail)

    response = json.loads(run.stdout)
    summary = response["summary"]
    if (response.get("not_in_sound") or response.get("unknown") or response.get("source") == "recipe"
            or "earshot makes no " in summary or "not followed:" in summary
            or "not in this catalogue, left out:" in summary):
        return {"status": "unsupported", "detail": summary, "alternatives": response.get("also")}
    if "Name one with sound=<id>" in summary:
        return {"status": "needs_review", "detail": summary, "alternatives": response.get("also")}

    rows = response["sounds" if args.set else "takes"]
    names = [row["file"] for row in rows]
    count = SETS[args.set] if args.set else args.n
    if (len(set(names)) != count or len(names) != count
            or set(names) != {Path(name).name for name in response["files"]}
            or any(Path(name).name != name for name in names)):
        raise ValueError(f"Earshot returned an unexpected file list, expected {count} WAV file(s)")
    expected = set(names)
    if args.set:
        manifest = staging / "manifest.json"
        if manifest.is_symlink() or json.loads(manifest.read_text(encoding="utf-8"))["sounds"] != rows:
            raise ValueError("Earshot set manifest does not match the rendered sounds")
        expected.add(manifest.name)
    if {path.name for path in staging.iterdir()} != expected:
        raise ValueError("Earshot output directory does not match its file list")
    files = []
    for name, row in zip(names, rows):
        loop = row.get("loop", False)
        if (args.loop and not loop) or (args.no_loop and loop):
            return {"status": "unsupported", "detail": f"Earshot could not honor the loop request: {name}"}
        measured = inspect_wav(staging / name, loop)
        if args.duration is not None and abs(measured["duration_s"] - args.duration) > 0.1:
            return {"status": "unsupported", "detail": f"Earshot could not honor the requested duration: {name}",
                    "duration_s": measured["duration_s"]}
        files.append({"path": str(args.output / name), "sound": row["sound"] if args.set else response["sound"],
                      "earshot_lufs_max": row["lufs_max"],
                      "earshot_checks_ok": row["ok"] if args.set else row["checks"]["ok"], **measured})
    return {"status": "verified", "files": files, "human_listening": "unverified",
            **({"manifest": str(args.output / "manifest.json")} if args.set else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    request = parser.add_mutually_exclusive_group(required=True)
    request.add_argument("--want", help="English catalogue request")
    request.add_argument("--sound", help="Explicit catalogue design ID")
    request.add_argument("--set", choices=SETS)
    request.add_argument("--check-runtime", action="store_true")
    parser.add_argument("--output", type=Path, help="New absolute output directory")
    parser.add_argument("--n", type=int, default=1)
    parser.add_argument("--duration", type=float)
    loop = parser.add_mutually_exclusive_group()
    loop.add_argument("--loop", action="store_true")
    loop.add_argument("--no-loop", action="store_true")
    args = parser.parse_args()
    try:
        python = runtime_python()
        if args.check_runtime or python is None:
            result = {"status": "verified" if python else "missing", "runtime_env": RUNTIME_ENV, "source": SOURCE,
                      "archive_sha256": SHA256}
        else:
            if args.output is None or not args.output.is_absolute():
                raise ValueError("--output requires a new absolute directory")
            if args.want is not None and not args.want.strip():
                raise ValueError("--want must contain a sound request")
            if (args.loop and not args.want) or (args.set and
                    (args.n != 1 or args.duration is not None or args.no_loop)):
                raise ValueError("--loop needs --want, and take, duration and loop options apply to single sounds")
            args.output.mkdir()
            try:
                with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
                    staging = Path(work) / "output"
                    staging.mkdir()
                    result = generate(args, python, staging)
                    if result["status"] == "verified":
                        staging.replace(args.output)
            finally:
                if not any(args.output.iterdir()):
                    args.output.rmdir()
        result["revision"] = REVISION
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError, wave.Error,
            subprocess.SubprocessError) as exc:
        result = {"status": "failed", "detail": str(exc)}
    print(json.dumps(result, ensure_ascii=False))
    if result["status"] == "verified" or (args.check_runtime and result["status"] == "missing"):
        return 0
    return 1 if result["status"] == "failed" else 2


if __name__ == "__main__":
    sys.exit(main())
