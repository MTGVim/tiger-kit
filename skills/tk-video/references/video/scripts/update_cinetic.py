#!/usr/bin/env python3
"""Test Cinetic and its wheels together. Only new projects read the activated pins."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import make_film_project as project


def reason(output):
    """Return a short, printable diagnostic from the last stderr line."""
    lines = output.strip().splitlines()
    if not lines:
        return "no error output"
    line = "".join(c for c in lines[-1] if c.isprintable())
    credential_field = (r"(?i)\b(?:authorization|password|passphrase|(?:(?:access|refresh)[_-]?)?token|"
                        r"(?:api[_-]?)?secret|api[_-]?key)\b[\"']?\s*[:=]")
    if re.search(credential_field, line):
        return "error output contains a credential field"
    line = re.sub(r"(https?://)[^/\s@]+@", r"\1[redacted]@", line)
    line = re.sub(r"(https?://[^\s?#]+)[?#][^\s]+", r"\1?[redacted]", line)
    return line[:300] or "no error output"


def command(args, cwd):
    result = subprocess.run(args, cwd=cwd, text=True, errors="replace", capture_output=True, timeout=180)
    if result.returncode:
        raise ValueError(f"{args[0]} {args[1]} failed (exit {result.returncode}): {reason(result.stderr)}")
    return result.stdout.strip()


def sandbox(folder, python):
    """Disable network access and restrict writes to the temporary stills directory."""
    executable = python.resolve()
    runtime = executable.parents[1]
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
        allowed = [executable]
        # Framework Python replaces its launcher with this binary inside the same installation.
        app = runtime / "Resources/Python.app/Contents/MacOS/Python"
        if app.is_file() and app.resolve() == app:
            allowed.append(app)
        exec_rules = " ".join(f"(literal {json.dumps(str(path))})" for path in allowed)
        profile = f"""(version 1)
(allow default)
(deny network* file-write* process-exec process-fork)
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/var/folders") (subpath "/private/tmp"))
(allow process-exec {exec_rules})
(allow sysctl-read mach-lookup file-read-metadata file-map-executable)
(allow file-read-data (subpath "/System") (subpath "/usr") (subpath "/Library/Fonts")
  (subpath "/private/var/db/timezone") (subpath "/dev") (subpath "/opt/homebrew")
  (subpath {json.dumps(str(runtime))}) (subpath {json.dumps(str(folder))}))
(allow file-write* (subpath {json.dumps(str(folder / "film/stills"))}) (literal "/dev/null"))"""
        return ["sandbox-exec", "-p", profile]
    if sys.platform == "linux" and shutil.which("bwrap"):
        args = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--proc", "/proc", "--dev", "/dev"]
        for path in ("/usr", "/lib", "/lib64", "/etc/fonts", "/etc/ld.so.cache", str(runtime), str(folder)):
            if Path(path).exists() and not path.startswith("/usr/"):
                args.extend(["--ro-bind", path, path])
        output = str(folder / "film/stills")
        return [*args, "--bind", output, output, "--chdir", str(folder)]
    raise ValueError("sandbox-exec or bubblewrap required")


def probe(folder, python):
    film = folder / "film"
    output = film / "stills"
    output.mkdir()
    cmd = [*sandbox(folder, python), python, "-IB", film / "film.py", "still", "probe@0"]
    result = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=60,
                            env={"PATH": "/usr/bin:/bin", "HOME": str(folder), "TMPDIR": str(output)})
    if result.returncode:
        raise ValueError(f"isolated Cinetic render failed (exit {result.returncode}): "
                         f"{reason(result.stderr.decode(errors='replace'))}")
    png = output / "probe-0.png"
    if png.is_symlink() or not png.is_file() or png.stat().st_size > 32_000_000 or png.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Cinetic produced no valid still")


def update():
    current = project.active_version()
    if current is project.CINETIC and project.check_cinetic(None)[1].get("packages") != "ready":
        return
    with tempfile.TemporaryDirectory(prefix="cinetic-check-") as temp:
        folder = Path(temp).resolve()
        revision = command(["git", "ls-remote", project.CINETIC["source"], "HEAD"], folder).split()[0]
        if not re.fullmatch("[0-9a-f]{40}", revision):
            raise ValueError("invalid Git revision")
        names = re.findall(r'"([\w-]+)==', project.film_source(current))
        env = folder / "env"
        python = env / "bin/python"
        command(["uv", "venv", "--no-config", "--no-python-downloads", "--python", "3.12", env], folder)
        command(["uv", "pip", "install", "--no-config", "--only-binary", ":all:", "--refresh",
                 "--python", python, *names], folder)
        packages = json.loads(command(["uv", "pip", "list", "--python", python, "--format", "json"], folder))
        pins = {row["name"]: row["version"] for row in packages if row["name"] in names}
        if set(pins) != set(names) or not all(re.fullmatch(r"\d+(?:\.\d+)+", v) for v in pins.values()):
            raise ValueError("incomplete or unsupported wheel set")
        if current["revision"] == revision and current.get("packages") == pins:
            return
        files, version = project.cinetic_files(None, revision)
        version["packages"] = pins
        vendor = folder / "candidate"
        for name, raw in files.items():
            path = vendor / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
        data = {"fps": 30, "duration_s": 1, "scenes": [{"id": "probe", "start_s": 0, "duration_s": 1}]}
        project.create_cinetic(folder / "film", data, "Probe", "16:9", vendor, None, candidate=version)
        probe(folder, python)
        target = project.ACTIVE
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as staging:
            path = Path(staging) / "current.json"
            path.write_text(json.dumps(version, indent=2) + "\n", encoding="utf-8")
            path.replace(target)
        print(f"Cinetic Studio {revision[:12]}: {pins}")


if __name__ == "__main__":
    try:
        update()
    except Exception as error:
        print(f"Cinetic Studio 갱신 실패, 기존 버전을 유지합니다. {error}", file=sys.stderr)
        sys.exit(1)
