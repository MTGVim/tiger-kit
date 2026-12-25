#!/usr/bin/env python3
"""Generate PNGs one at a time with the local MOSS 4-step Metal profile."""

import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

CACHE_FILES = {  # argument: path below models--*/snapshots/* in the Hugging Face cache
    "diffusion_model": ("*", "MOSS-Image-SFT-4step-v2.0-merged-Q4_0.gguf"),
    "llm": ("*", "MOSS-Image-Text-Encoder-Heretic.Q4_K_M.gguf"),
    "vae": ("*", "flux2-vae.safetensors"),
    "tokenizer": ("OpenMOSS-Team--MOSS-Image-SFT", "tokenizer.json"),
}
MODEL_ARGS = ("sd_cli", *CACHE_FILES)


def find_models(args):
    """Fill model paths the caller left out from already installed files; never download."""
    hub = Path(os.environ.get("HF_HUB_CACHE") or
               Path(os.environ.get("HF_HOME") or Path.home() / ".cache/huggingface") / "hub")
    problems = []
    for name in MODEL_ARGS:
        if getattr(args, name):
            continue
        if name == "sd_cli":
            built = Path.home() / ".local/share/tigerkit/stable-diffusion.cpp/build/bin/sd-cli"
            paths = [Path(shutil.which("sd-cli") or built), built]
        else:
            repo, file = CACHE_FILES[name]
            paths = sorted(hub.glob(f"models--{repo}/snapshots/*/**/{file}"))
        found = {path.resolve(): path for path in paths if path.is_file()}  # snapshots may share one file
        if len(found) == 1:
            setattr(args, name, *found.values())
        else:
            option = "--" + name.replace("_", "-")
            problems.append(f"{option}: " + (f"pass one of {', '.join(map(str, found.values()))}" if found else "not found"))
    if problems:
        raise ValueError("; ".join(problems))


def check_files(args, names):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("the verified MOSS profile requires macOS on Apple Silicon")
    for name in names:
        path = getattr(args, name).resolve(strict=True)
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"{name} must be a nonempty file: {path}")
        setattr(args, name, path)
    if not os.access(args.sd_cli, os.X_OK):
        raise ValueError(f"sd-cli is not executable: {args.sd_cli}")


def used(args):
    """Paths as found, before links are resolved, and the runner's own version, to compare with a planned version."""
    version = subprocess.run([str(args.sd_cli.absolute()), "--version"], capture_output=True, text=True, timeout=60)
    return {**{name: str(getattr(args, name).absolute()) for name in MODEL_ARGS},
            "sd_cli_version": (version.stdout + version.stderr).strip().partition("\n")[0]}


@contextlib.contextmanager
def turn(runner):
    """Wait while another run uses this runner. Nothing is left to clean up: the lock ends with its processes."""
    with runner.open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("waiting: another image is being generated", file=sys.stderr, flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield lock


@contextlib.contextmanager
def quiet_log(path):
    """Collect the runner's log (about 10,000 characters an image); show its warnings, or all but the progress bars on failure."""
    started, done = time.monotonic(), False
    try:
        with path.open("wb") as stream:
            yield stream
        done = True
    finally:
        text = path.read_text(encoding="utf-8", errors="replace").replace("\x1b[K", "\n").replace("\r", "\n")
        lines = [line for line in text.splitlines() if line.strip() and not line.startswith("  |")]  # "  |" is a progress bar
        print(f"sd-cli: {'done' if done else 'failed'} after {time.monotonic() - started:.0f}s",
              *(line for line in lines if not done or re.search(r"^\[[WE]|error|fail", line, re.I)), sep="\n", file=sys.stderr, flush=True)


def generate(args):
    check_files(args, (*MODEL_ARGS, "prompt_file"))
    if not args.prompt_file.read_text(encoding="utf-8").strip():
        raise ValueError("prompt file must contain text")
    if args.width <= 0 or args.height <= 0:
        raise ValueError("image dimensions must be positive")
    if args.seed < 0 or args.seed >= 2**63:
        raise ValueError("seed must be a nonnegative signed 64-bit integer")

    output = args.output.parent.resolve(strict=True) / args.output.name
    if output.suffix.lower() != ".png":
        raise ValueError("output must have a .png extension")
    if os.path.lexists(output):
        raise FileExistsError(f"output already exists: {output}")

    with (tempfile.TemporaryDirectory(prefix=".moss-", dir=output.parent) as work, turn(args.sd_cli) as lock,
          quiet_log(Path(work) / "sd-cli.log") as log):
        image = Path(work) / "output.png"
        command = [
            str(args.sd_cli), "--diffusion-model", str(args.diffusion_model),
            "--llm", str(args.llm), "--vae", str(args.vae),
            "--tokenizer", str(args.tokenizer),
            "--backend", "diffusion=MTL0,te=CPU,vae=MTL0", "--flash-attn", "diffusion=on",
            "--vae-tiling", "--vae-tile-size", "256x256", "--rng", "cpu",
            "--cfg-scale", "1", "--steps", "4", "--sampling-method", "euler",
            "--scheduler", "discrete", "--batch-count", "1",
            "--prompt-file", str(args.prompt_file), "--seed", str(args.seed),
            "--width", str(args.width), "--height", str(args.height), "-o", str(image),
        ]
        subprocess.run(command, check=True, timeout=900, stdout=log, stderr=subprocess.STDOUT,
                       pass_fds=(lock.fileno(),))  # an orphaned runner keeps its turn

        check = subprocess.run(
            ["/usr/bin/sips", "-g", "format", "-g", "pixelWidth", "-g", "pixelHeight",
             str(image)],
            check=True, capture_output=True, text=True, timeout=60,
        )
        properties = {line.strip() for line in check.stdout.splitlines()}
        required = {"format: png", f"pixelWidth: {args.width}", f"pixelHeight: {args.height}"}
        if not required <= properties:
            raise ValueError("sd-cli output did not decode as a PNG at the requested dimensions")

        subprocess.run(
            ["/usr/bin/sips", "-s", "format", "bmp", str(image),
             "--out", str(Path(work) / "decoded.bmp")],
            check=True, stdout=subprocess.DEVNULL, timeout=60,
        )

        # Publish atomically without clobbering a file created during generation.
        os.link(image, output)
    return output


def read_jobs(path):
    jobs = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("jobs must be a nonempty JSON list")
    for job in jobs:
        if (not isinstance(job, dict) or not {"prompt", "output"} <= job.keys() <= {"prompt", "output", "seed", "width", "height"}
                or not all(isinstance(job[k], str) and job[k].strip() for k in ("prompt", "output"))
                or not all(type(job[k]) is int for k in job.keys() - {"prompt", "output"})):
            raise ValueError(f"each job needs prompt and output text, optional integer seed, width, height: {job}")
        if not job["output"].lower().endswith(".png"):
            raise ValueError(f"output must have a .png extension: {job['output']}")
    outputs = [path.parent.resolve() / job["output"] for job in jobs]
    if len({os.path.normpath(p).lower() for p in outputs}) != len(outputs):  # macOS file names ignore case
        raise ValueError("job outputs must be unique")
    return list(zip(jobs, outputs))


def run_jobs(args):
    """Skip finished outputs and stop at the first failure instead of repeating it."""
    for job, output in read_jobs(args.jobs):
        if output.is_file():
            print(f"skipped (exists): {output}", flush=True)
            continue
        with tempfile.TemporaryDirectory(prefix="moss-prompt-") as work:
            prompt = Path(work) / "prompt.txt"
            prompt.write_text(job["prompt"], encoding="utf-8")
            options = {k: job[k] for k in ("seed", "width", "height") if k in job}
            print(generate(argparse.Namespace(**{**vars(args), **options, "prompt_file": prompt, "output": output})), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in MODEL_ARGS:
        parser.add_argument("--" + name.replace("_", "-"), type=Path, help="found in the standard location when omitted")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="print the model paths and the runner version without generating")
    mode.add_argument("--jobs", type=Path, help='JSON list of {"prompt", "output"[, "seed", "width", "height"]}; outputs are relative to this file')
    mode.add_argument("--prompt-file", type=Path)
    parser.add_argument("--width", type=int, default=768)
    parser.add_argument("--height", type=int, default=768)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, help="new PNG path for --prompt-file")
    args = parser.parse_args()
    if bool(args.prompt_file) != bool(args.output):
        parser.error("--prompt-file and --output go together")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # unwind, so the runner and its temporary folder go too
    try:
        find_models(args)
        report = used(args)
        if args.check:
            check_files(args, MODEL_ARGS)
            print(json.dumps(report, indent=1))
            return
        print("used: " + json.dumps(report), file=sys.stderr, flush=True)
        if args.jobs:
            run_jobs(args)
        else:
            print(generate(args))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"MOSS generation failed: {error}\n")


if __name__ == "__main__":
    main()
