#!/usr/bin/env python3
"""Generate one PNG with the local MOSS 4-step Metal profile."""

import argparse
import os
from pathlib import Path
import platform
import subprocess
import tempfile


def generate(args):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise ValueError("the verified MOSS profile requires macOS on Apple Silicon")
    for name in ("sd_cli", "diffusion_model", "llm", "vae", "tokenizer", "prompt_file"):
        path = getattr(args, name).resolve(strict=True)
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"{name} must be a nonempty file: {path}")
        setattr(args, name, path)
    if not os.access(args.sd_cli, os.X_OK):
        raise ValueError(f"sd-cli is not executable: {args.sd_cli}")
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

    with tempfile.TemporaryDirectory(prefix=".moss-", dir=output.parent) as work:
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
        subprocess.run(command, check=True, timeout=900)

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sd-cli", type=Path, required=True)
    parser.add_argument("--diffusion-model", type=Path, required=True)
    parser.add_argument("--llm", type=Path, required=True)
    parser.add_argument("--vae", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--prompt-file", type=Path, required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    try:
        output = generate(parser.parse_args())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"MOSS generation failed: {error}\n")
    print(output)


if __name__ == "__main__":
    main()
