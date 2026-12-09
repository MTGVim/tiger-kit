import argparse
import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "ace-step-files.json"
MANIFEST_SHA256 = "15bac5e2082a459658b9e1934cd5a8ed37d2a9131452e9943befe6e936d1e4e6"
DEFAULT_LAB = Path.home() / ".tigerkit" / "artifacts" / "lab"
LOCAL_LAB = DEFAULT_LAB / "ace-step"
LOCAL_BUILD_RECORD = Path.home() / ".config/tiger-kit/ace-step-build-sha256.json"
MODEL_NAME = "acestep-v15-turbo-Q4_K_M.gguf"
PLANNER_NAME = "acestep-5Hz-lm-0.6B-Q8_0.gguf"
RUNTIME_RELATIVE = {
    "planner": Path("music-gen/runtime/metal/build/ace-lm"),
    "synth": Path("bgm-gen/runtime/sft-src/build/ace-synth"),
    "planner_models": Path("bgm-gen/edm-e3404/plan/models"),
    "synth_models": Path("bgm-gen/edm-e3404/Q4_K_M/models"),
    "sandbox": Path("bgm-gen/edm-e3404/offline.sb"),
}
MODEL_LINKS = {
    RUNTIME_RELATIVE["planner_models"] / PLANNER_NAME: Path("music-gen/runtime/weights") / PLANNER_NAME,
    RUNTIME_RELATIVE["synth_models"] / MODEL_NAME: Path("music-gen/runtime/quant357-weights") / MODEL_NAME,
    RUNTIME_RELATIVE["synth_models"] / "Qwen3-Embedding-0.6B-Q8_0.gguf":
        Path("music-gen/runtime/weights/Qwen3-Embedding-0.6B-Q8_0.gguf"),
    RUNTIME_RELATIVE["synth_models"] / "vae-BF16.gguf": Path("music-gen/runtime/weights/vae-BF16.gguf"),
}


def build_request(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    allowed = {"kind", "caption", "lyrics", "duration", "seed", "bpm", "vocal_language", "vocal_description"}
    if set(data) - allowed:
        raise ValueError("input contains unsupported fields")

    kind = data.get("kind", "song")
    caption = data.get("caption")
    duration = data.get("duration")
    if kind not in ("bgm", "song"):
        raise ValueError("kind must be bgm or song")
    if not isinstance(caption, str) or not caption.strip():
        raise ValueError("caption must be non-empty text")
    if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= 600:
        raise ValueError("duration must be an integer from 1 to 600 seconds")

    seed = data.get("seed", 3493404)
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    request = {
        "task_type": "text2music",
        "duration": duration,
        "seed": seed,
        "inference_steps": 8,
        "guidance_scale": 1.0,
        "shift": 3.0,
        "solver": "euler",
        "synth_batch_size": 1,
        "output_format": "wav16",
        "synth_model": MODEL_NAME,
    }
    if "bpm" in data:
        bpm = data["bpm"]
        if isinstance(bpm, bool) or not isinstance(bpm, int) or not 20 <= bpm <= 300:
            raise ValueError("bpm must be an integer from 20 to 300")
        request["bpm"] = bpm

    caption = caption.strip()
    lyrics = data.get("lyrics")
    if isinstance(lyrics, str):
        lyrics = lyrics.strip()
    vocal_fields = {"vocal_language", "vocal_description"} & data.keys()
    instrumental_caption = re.search(
        r"\b(?:(?:no|without) vocals?(?![\w-]|\s+chops?\b)|instrumental only)\b|무보컬|보컬\s*없(?:이|음)",
        caption, re.IGNORECASE,
    )
    positive_caption = re.sub(
        r"\b(?:no|without|avoid)\s+(?:(?:male|female|lead)\s+)*(?:vocals?|singers?|lead)\b"
        r"|무보컬|(?:(?:남성|여성)\s*)?(?:보컬|리드|가수)\s*(?:없이|없음|제외|금지)",
        "", caption, flags=re.IGNORECASE,
    )
    vocal_caption = re.search(
        r"\b(?:male|female|vocals?|singers?)\b|(?:남성|여성)\s*(?:리드|보컬|가수)|보컬",
        positive_caption, re.IGNORECASE,
    )
    if lyrics == "[Instrumental]" or ("lyrics" not in data and not vocal_fields and (
        instrumental_caption or (kind == "bgm" and not vocal_caption)
    )):
        if vocal_fields:
            raise ValueError("remove vocal_language and vocal_description for instrumental music")
        if vocal_caption:
            raise ValueError("remove the vocal direction from caption for instrumental music, or provide lyrics for vocals")
        request.update(caption=caption + " Instrumental only. No vocals, vocal chops, spoken words or samples.", lyrics="[Instrumental]")
    else:
        if instrumental_caption:
            raise ValueError("remove the instrumental direction from caption for vocals, or use lyrics='[Instrumental]' and omit vocal fields")
        if not isinstance(lyrics, str) or not lyrics.strip():
            raise ValueError("provide non-empty lyrics for vocals, or set lyrics to '[Instrumental]' for no vocals")
        language = data.get("vocal_language", "ko")
        voice = data.get("vocal_description", "" if vocal_caption else "Solo female lead")
        if not isinstance(language, str) or not language.strip():
            raise ValueError("set vocal_language to a non-empty language code")
        if not isinstance(voice, str) or ("vocal_description" in data and not voice.strip()):
            raise ValueError("set vocal_description to non-empty text, or omit it to use the default")
        if voice:
            caption = f"{caption} {voice.strip()} sings the supplied lyrics clearly."
        request.update(
            caption=caption,
            lyrics=lyrics,
            vocal_language=language.strip(),
            timesignature="4",
            lm_seed=seed,
            lm_model=PLANNER_NAME,
            lm_batch_size=1,
            use_cot_caption=False,
            lm_mode="generate",
            lm_temperature=0.85,
            lm_cfg_scale=2,
            lm_top_p=0.9,
            lm_top_k=0,
        )
    return request


def inspect_audio(probe):
    streams = probe.get("streams") if isinstance(probe, dict) else None
    container = probe.get("format") if isinstance(probe, dict) else None
    if not isinstance(streams, list) or not streams or not isinstance(container, dict):
        raise ValueError("WAV has no readable audio stream")
    if container.get("format_name") != "wav":
        raise ValueError("audio container must be WAV")
    stream = streams[0]
    try:
        rate = int(stream["sample_rate"])
        channels = int(stream["channels"])
        duration = float(container["duration"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("WAV metadata is incomplete") from None
    codec = stream.get("codec_name")
    if codec != "pcm_s16le" or rate < 1 or channels < 1 or not math.isfinite(duration) or duration <= 0:
        raise ValueError("WAV must decode as non-empty PCM16 audio")
    return {"codec": codec, "sample_rate": rate, "channels": channels, "duration_seconds": duration}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inside(path, root):
    return path == root or root in path.parents


def load_manifest(raw=None):
    raw = MANIFEST.read_bytes() if raw is None else raw
    if not isinstance(raw, bytes) or hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("ACE-Step file manifest verification failed")
    manifest = json.loads(raw)
    if (
        not isinstance(manifest, dict)
        or manifest.get("version") != 1
        or manifest.get("model") != "ACE-Step 1.5 2B Turbo Q4_K_M"
        or not isinstance(manifest.get("files"), dict)
    ):
        raise ValueError("unsupported ACE-Step file manifest")
    return manifest


def default_lab():
    return LOCAL_LAB if os.path.lexists(LOCAL_BUILD_RECORD) else DEFAULT_LAB


def sandbox_profile(root):
    weights = json.dumps(str(root / "bgm-gen/runtime/weights"), ensure_ascii=False)
    music = json.dumps(str(root / "music-gen"), ensure_ascii=False)
    return (
        "(version 1)\n(allow default)\n(deny network*)\n"
        f"(deny file-write* (subpath {weights}) (subpath {music}))\n"
    )


def runtime_paths(lab_root, local_build_record=None):
    lab_root = Path(lab_root).expanduser().absolute()
    root = lab_root.resolve(strict=True)
    manifest = load_manifest()
    paths = {name: root / relative for name, relative in RUNTIME_RELATIVE.items()}
    files = manifest["files"].copy()
    receipt = local_build_record
    if receipt is None and lab_root == LOCAL_LAB and os.path.lexists(LOCAL_BUILD_RECORD):
        receipt = LOCAL_BUILD_RECORD
    if receipt is not None:
        receipt = Path(receipt).expanduser().absolute()
        try:
            info = receipt.lstat()
        except FileNotFoundError:
            raise ValueError("ACE-Step local build record is missing") from None
        owner = os.getuid()
        root_info = root.stat()
        parent = receipt.parent.stat()
        if (root != lab_root or receipt.parent.resolve() != receipt.parent or inside(receipt, root)
                or not stat.S_ISREG(info.st_mode) or info.st_uid != owner or info.st_mode & 0o022
                or root_info.st_uid != owner or root_info.st_mode & 0o022
                or parent.st_uid != owner or parent.st_mode & 0o022):
            raise ValueError("unsafe ACE-Step local build record or Lab path")
        local = json.loads(receipt.read_text(encoding="utf-8"))
        executables = {str(RUNTIME_RELATIVE[name]) for name in ("planner", "synth")}
        if not isinstance(local, dict) or local.keys() != executables or any(
            not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            for digest in local.values()
        ):
            raise ValueError("invalid ACE-Step local build record")
        files.update(local)
    if paths["sandbox"].read_text(encoding="utf-8") != sandbox_profile(root):
        raise ValueError("ACE-Step Lab offline sandbox profile differs from the verified profile")
    for relative, expected in files.items():
        path = (root / relative).resolve(strict=True)
        if not inside(path, root) or not path.is_file() or sha256(path) != expected:
            raise ValueError(f"ACE-Step runtime or model verification failed: {relative}")

    for name in ("planner", "synth"):
        if not os.access(paths[name], os.X_OK):
            raise ValueError(f"ACE-Step runtime is not executable: {RUNTIME_RELATIVE[name]}")

    planner_models = paths["planner_models"].resolve(strict=True)
    synth_models = paths["synth_models"].resolve(strict=True)
    if not planner_models.is_dir() or not synth_models.is_dir():
        raise ValueError("ACE-Step model directories are unavailable")
    for relative, target in MODEL_LINKS.items():
        link = root / relative
        if link.resolve(strict=True) != (root / target).resolve(strict=True):
            raise ValueError(f"ACE-Step model link differs from the verified Lab: {link.name}")
    return paths, manifest


def run_checked(command, timeout=1800):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail[-4000:] or f"command failed with status {result.returncode}")
    return result


def generate(input_path, output_path, lab_root=None, *, local_build_record=None):
    if sys.platform != "darwin":
        raise ValueError("the verified ACE-Step runtime requires macOS Metal")
    sandbox_exec = shutil.which("sandbox-exec")
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not sandbox_exec or not ffmpeg or not ffprobe:
        raise ValueError("sandbox-exec, ffmpeg and ffprobe are required")

    source = Path(input_path).expanduser()
    data = json.loads(source.read_text(encoding="utf-8"))
    request = build_request(data)
    root = default_lab() if lab_root is None else lab_root
    paths, manifest = runtime_paths(root, local_build_record)

    requested_output = Path(output_path).expanduser()
    parent = requested_output.parent.resolve(strict=True)
    output = parent / requested_output.name
    if output.exists() or output.is_symlink() or output.suffix.lower() != ".wav":
        raise ValueError("output must be a new .wav file in an existing directory")

    with tempfile.TemporaryDirectory(prefix="tk-music-", dir=parent) as temporary:
        work = Path(temporary)
        request_path = work / "request.json"
        request_path.write_text(json.dumps(request, ensure_ascii=False) + "\n", encoding="utf-8")
        synth_request = request_path
        prefix = [sandbox_exec, "-f", str(paths["sandbox"])]
        if request["lyrics"] != "[Instrumental]":
            run_checked([
                *prefix, str(paths["planner"]), "--device", "MTL0",
                "--models", str(paths["planner_models"]), "--request", str(request_path),
            ])
            synth_request = request_path.with_name("request0.json")
            planned = json.loads(synth_request.read_text(encoding="utf-8"))
            if any(planned.get(key) != request[key] for key in ("caption", "lyrics", "duration")):
                raise ValueError("ACE-Step planner changed the supplied song input")

        run_checked([
            *prefix, str(paths["synth"]), "--device", "MTL0",
            "--models", str(paths["synth_models"]), "--request", str(synth_request),
        ])
        generated = synth_request.with_name(synth_request.stem + "0.wav")
        if not generated.is_file() or generated.is_symlink() or generated.stat().st_size == 0:
            raise ValueError("ACE-Step did not produce a regular WAV file")
        run_checked([ffmpeg, "-v", "error", "-xerror", "-i", str(generated), "-f", "null", "-"], timeout=600)
        probe = run_checked([
            ffprobe, "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,sample_rate,channels",
            "-show_entries", "format=format_name,duration", "-of", "json", str(generated),
        ], timeout=120)
        audio = inspect_audio(json.loads(probe.stdout))
        os.link(generated, output)

    return {
        "path": str(output),
        "model": manifest["model"],
        "runtime_revision": manifest["runtime_revision"],
        "ggml_revision": manifest["ggml_revision"],
        "model_revision": manifest["model_revision"],
        "wav": audio,
        "human_action": "listen",
    }


def main():
    parser = argparse.ArgumentParser(description="Generate and verify ACE-Step 1.5 Turbo Q4_K_M audio.")
    parser.add_argument("--input", type=Path, help="UTF-8 JSON music request")
    parser.add_argument("--output", type=Path, help="new WAV output path")
    parser.add_argument("--check-runtime", action="store_true", help="Verify the local Lab without generating audio")
    parser.add_argument("--lab-root", type=Path, help="existing Lab artifacts root")
    parser.add_argument("--local-build-record", type=Path, help="trusted local binary hashes outside the Lab")
    args = parser.parse_args()
    if args.local_build_record is not None and args.lab_root is None:
        parser.error("--local-build-record requires --lab-root")
    root = args.lab_root if args.lab_root is not None else default_lab()
    if args.check_runtime and (args.input or args.output):
        parser.error("--check-runtime cannot be combined with an input or output")
    if not args.check_runtime and (args.input is None or args.output is None):
        parser.error("--input and --output are required for synthesis")
    try:
        if args.check_runtime:
            manifest = load_manifest()
            root = root.expanduser().absolute()
            if sys.platform != "darwin":
                raise ValueError("the verified ACE-Step runtime requires macOS Metal")
            inventory = {"status": "verified", "revision": manifest["runtime_revision"],
                         "model_revision": manifest["model_revision"], "lab_root": str(root)}
            try:
                runtime_paths(root, args.local_build_record)
            except (OSError, ValueError, RuntimeError) as exc:
                has_install = (args.local_build_record is not None or root == LOCAL_LAB
                               or any(os.path.lexists(root / path) for path in
                                      (*manifest["files"], *RUNTIME_RELATIVE.values())))
                if isinstance(exc, FileNotFoundError) and not has_install:
                    inventory["status"] = "missing"
                else:
                    inventory.update(status="invalid", detail=str(exc))
                    print(f"tk-music: {exc}", file=sys.stderr)
            print(json.dumps(inventory, ensure_ascii=False))
            return int(inventory["status"] == "invalid")
        print(json.dumps(generate(args.input, args.output, root, local_build_record=args.local_build_record),
                         ensure_ascii=False))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"tk-music: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
