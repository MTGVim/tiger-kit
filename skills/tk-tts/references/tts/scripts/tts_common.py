"""File, cache and WAV helpers for local narration."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import tempfile
import urllib.request

try:
    import resource
except ImportError:
    resource = None

SYNTHETIC_SPEECH_NOTICE = "이 음성은 AI로 합성되었습니다."


def disclosure_fields(notice: str = SYNTHETIC_SPEECH_NOTICE) -> dict:
    return {"disclosure_required": True, "disclosure_notice": notice}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            value.update(block)
    return value.hexdigest()


def safe_directory(root: Path) -> Path:
    root = root.absolute()
    if root.resolve() != root or not root.is_dir():
        raise ValueError("model directory must exist at a normalized absolute path without symlinks")
    return root


def verify(root: Path, data: dict, optional_files: tuple[str, ...] = (), *, allow_missing=False) -> dict:
    root = safe_directory(root)
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("snapshot contains a symlink")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    expected = set(data["files"])
    optional = set(optional_files)
    if (not allow_missing and not expected <= actual) or not (actual - expected) <= optional:
        raise ValueError("snapshot contains missing or unpinned files; preserve it and select a clean snapshot")
    for name, expected in data["files"].items():
        if allow_missing and name not in actual and not (root / name).exists():
            continue
        path = root / name
        if path.resolve() != path or not path.is_file() or digest(path) != expected:
            raise ValueError("mismatched pinned model file: " + name)
    return data


def download(root: Path, data: dict, optional_files: tuple[str, ...] = ()) -> None:
    root = root.absolute()
    if root.resolve() != root:
        raise ValueError("unsafe model destination")
    root.mkdir(parents=True, exist_ok=True)
    safe_directory(root)
    cache = local_hub_cache() / ("models--" + data["repository"].replace("/", "--"))
    for name, expected in data["files"].items():
        path = root / name
        if path.resolve() != path:
            raise ValueError("unsafe model path")
        if path.exists():
            if not path.is_file() or digest(path) != expected:
                raise ValueError("existing mismatched model file preserved: " + name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        url = data.get("file_urls", {}).get(name, f"https://huggingface.co/{data['repository']}/resolve/{data['revision']}/{name}")
        # Stream large weights; interrupted downloads never become accepted snapshot files.
        with tempfile.TemporaryDirectory(prefix="narration-download-", dir=root.parent) as directory:
            candidate = Path(directory) / "file"
            cached = cache / "snapshots" / data["revision"] / name
            # HF snapshots may link into blobs. Copy only regular bytes inside this repository's cache.
            resolved = cached.resolve()
            if resolved.is_relative_to(cache.resolve()) and resolved.is_file():
                shutil.copyfile(resolved, candidate)
            if not candidate.is_file() or digest(candidate) != expected:
                with urllib.request.urlopen(url, timeout=60) as response, candidate.open("wb") as target:
                    while block := response.read(1024 * 1024):
                        target.write(block)
            if digest(candidate) != expected:
                raise ValueError("download does not match pinned bytes: " + name)
            os.link(candidate, path)
    verify(root, data, optional_files)


def local_hub_cache() -> Path:
    xdg = Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache")))
    home = Path(os.environ.get("HF_HOME", str(xdg / "huggingface")))
    return Path(os.environ.get("HF_HUB_CACHE", os.environ.get("HUGGINGFACE_HUB_CACHE", str(home / "hub")))).expanduser()


def sentences(text: str) -> list[str]:
    # Prefer authored sentence-per-line scripts; preserve decimal points and punctuation.
    return [row.strip() for row in re.split(r'(?<=[.!?。！？])\s+|\n+', text.strip()) if row.strip()]


def script_inputs(text_file: Path, output: Path) -> tuple[list[str], Path]:
    text_file, output = text_file.absolute(), output.absolute()
    if text_file.resolve() != text_file or not text_file.is_file():
        raise ValueError("script must be a regular nonsymlink UTF-8 file")
    rows = sentences(text_file.read_text(encoding="utf-8"))
    if not rows:
        raise ValueError("script must be nonempty")
    if output.resolve() != output or output.exists() or not output.parent.is_dir() or output.suffix.lower() != ".wav":
        raise ValueError("audio output must be a new run-owned WAV path")
    return rows, output


def runtime_cache(root: Path) -> Path:
    base = root.absolute().parent
    if base.name == "snapshots":
        base = base.parent
    return base / "runtime-cache"


def configure_runtime(root: Path) -> Path:
    cache = runtime_cache(root)
    if cache.resolve() != cache:
        raise ValueError("unsafe runtime cache path")
    cache.mkdir(parents=True, exist_ok=True)
    for key, suffix in {"XDG_CACHE_HOME": "xdg", "HF_HOME": "huggingface",
                        "HF_HUB_CACHE": "huggingface/hub", "HUGGINGFACE_HUB_CACHE": "huggingface/hub",
                        "TRANSFORMERS_CACHE": "huggingface/hub", "TORCH_HOME": "torch",
                        "NUMBA_CACHE_DIR": "numba"}.items():
        os.environ[key] = str(cache / suffix)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    return cache


def cache_inventory() -> tuple[set[str], list[str]]:
    entries, unavailable = set(), []
    for root in [Path.home() / ".cache", Path.home() / "Library/Caches"]:
        try:
            if root.exists():
                entries.update(str(path) for path in root.iterdir())
        except OSError:
            unavailable.append(str(root))
    return entries, unavailable


def cache_report(before: set[str], scan_limits: list[str], owned: Path | None) -> dict:
    after, limits = cache_inventory()
    return {"new_cache_entries": sorted(path for path in after - before if owned is None or not owned.is_relative_to(Path(path))),
            "cache_scan_unavailable": sorted(set(scan_limits + limits))}


def memory_metrics() -> dict:
    darwin = platform.system() == "Darwin"
    result = {"peak_rss_bytes": int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * (1 if darwin else 1024) if resource else None,
              "peak_footprint_bytes": None, "memory_scope": "narration-process"}
    if darwin:
        # Apple rusage_info_v4: UUID[16], 35 uint64 counters; lifetime peak is counter 28.
        import ctypes
        class RUsageV4(ctypes.Structure):
            _fields_ = [("uuid", ctypes.c_uint8 * 16), ("counters", ctypes.c_uint64 * 35)]
        try:
            library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
            call = library.proc_pid_rusage
            call.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
            call.restype = ctypes.c_int
            usage = RUsageV4()
            if call(os.getpid(), 4, ctypes.byref(usage)) != 0:
                raise OSError("proc_pid_rusage unavailable")
            result["peak_footprint_bytes"] = int(usage.counters[28])
        except (AttributeError, OSError):
            result["memory_limitation"] = "peak footprint unavailable; RSS is not a substitute"
    return result


def write_audio(samples, rate: int, output: Path) -> None:
    import numpy as np
    import soundfile as sf
    with tempfile.TemporaryDirectory(prefix="narration-", dir=output.parent) as directory:
        candidate = Path(directory) / "audio.wav"
        sf.write(candidate, samples, rate, subtype="PCM_16")
        decoded, decoded_rate = sf.read(candidate)
        if decoded_rate != rate or not decoded.size or not np.isfinite(decoded).all() or np.max(np.abs(decoded)) < .0001:
            raise ValueError("audio failed decode verification")
        os.link(candidate, output)


def trim_leading_silence(audio, rate: int):
    import numpy as np
    samples = np.asarray(audio, dtype=np.float32)
    if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
        raise ValueError("invalid narration samples")
    window = max(1, round(rate * .01))
    onset = None
    for start in range(0, len(samples), window):
        if float(np.sqrt(np.mean(samples[start:start + window] ** 2))) >= .003:
            onset = max(0, start - round(rate * .04))
            break
    if onset is None:
        raise ValueError("silent narration")
    return samples[onset:], onset / rate
