"""Plan and run opt-in maintenance for selected, installed TigerKit backends."""

import hashlib
import fcntl
import json
import os
import platform
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile


# Tool ID, owning skill, and the packaged procedure used to draft or repair its hook.
BACKENDS = {
    "cua-driver": ("tk-verify", "tk-sync/references/sync.md#누락-도구와-모델-선택"),
    "open-artifacts": ("tk-artifacts", "tk-sync/references/sync.md#누락-도구와-모델-선택"),
    "earshot": ("tk-sfx", "tk-sync/references/sync.md#earshot-install"),
    "ace-step": ("tk-music", "tk-sync/references/sync.md#ace-step-lab"),
    "supertonic3": ("tk-tts", "tk-tts/references/tts/references/installation.md"),
    "ffmpeg": ("tk-video", "tk-video/references/external-production.md"),
    "gh-attach": ("tk-pr-media", "tk-pr-media/references/gh-attach.md"),
    "gh-stack": ("tk-pr-open", "tk-pr-open/references/split-to-stack.md#도구-출처"),
    "production-skills": ("tk-image-gen", "tk-sync/references/external-production.md"),
}
SCRIPT_NAME = re.compile(r"[0-9]{2}-([a-z][a-z0-9-]*)")
SHA256 = re.compile(r"[a-f0-9]{64}")
HOOK_TIMEOUT_SECONDS = 600


def tool_id(name):
    match = SCRIPT_NAME.fullmatch(name)
    return match[1] if match and match[1] in BACKENDS else None


def private_path(path, *, directory=False):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise ValueError(f"symlink is not allowed for backend maintenance: {item}")
    if path.exists():
        info = path.stat()
        if (info.st_uid != os.getuid() or info.st_mode & 0o022
                or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))):
            raise ValueError(f"backend maintenance path must be owned and protected against third-party writes: {path}")
    return path


def load_state(path):
    private_path(path.parent, directory=True)
    content = json.loads(private_path(path).read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(content, dict) or any(
        not isinstance(value, str) or not SHA256.fullmatch(value) for value in content.values()
    ):
        raise ValueError(f"invalid backend maintenance records: {path}")
    return content


def scripts_in(path, *, protected=True):
    if protected:
        private_path(path, directory=True)
    if not path.is_dir() or path.is_symlink():
        return {}
    scripts = {}
    for script in sorted(path.iterdir()):
        name = tool_id(script.name)
        if name and not script.is_symlink() and script.is_file():
            scripts.setdefault(name, []).append(script)
    return scripts


def script_content(path):
    private_path(path.parent, directory=True)
    descriptor = os.open(private_path(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError(f"invalid backend maintenance script: {path}")
        if not info.st_mode & stat.S_IXUSR:
            raise ValueError(f"backend maintenance script requires owner execute permission: {path}")
        content = source.read(1024 * 1024 + 1)
    if not content.startswith(b"#!") or len(content) > 1024 * 1024:
        raise ValueError(f"backend maintenance script needs a shebang and may be at most 1 MiB: {path}")
    return content


def digest(content):
    return hashlib.sha256(content).hexdigest()


def installation_fingerprint(identity):
    def stable(value):
        if isinstance(value, list):
            return [stable(item) for item in value]
        if not isinstance(value, dict):
            return value
        fields = {}
        for key, item in value.items():
            if key == "state":
                continue
            if key == "version" and isinstance(item, str):
                series = re.search(r"(?<!\d)(\d+\.\d+)\.\d+", item)
                if series:
                    item = series[1]
            fields[key] = stable(item)
        return fields
    return digest(json.dumps(stable(identity), sort_keys=True, ensure_ascii=False).encode())


def plan(state, selections, observations):
    folder = state / "backends.d"
    scripts = scripts_in(folder)
    legacy = scripts_in(state / "sync.d", protected=False)
    approved = load_state(state / "backend-approvals.json")
    declined = load_state(state / "backend-draft-declines.json")
    runnable, drafts, issues = [], [], []
    for tool, (skill, guide) in BACKENDS.items():
        owners = {skill, "tk-video"} if tool == "production-skills" else {skill}
        hosts = sorted(host for host, ids in selections.items() if owners.intersection(ids))
        if not hosts:
            continue
        if tool == "production-skills" and not any(skill in selections[host] for host in hosts):
            skill = "tk-video"
        observed = observations.get(tool)
        paths = scripts.get(tool, [])
        if len(paths) > 1:
            issues.append({"name": tool, "reason": "같은 도구의 백엔드 스크립트가 여러 개 있습니다.",
                           "paths": [str(path) for path in paths]})
            continue
        if paths:
            path = paths[0]
            try:
                expected = approved.get(path.name)
                if expected is None or digest(script_content(path)) != expected:
                    raise ValueError("백엔드 스크립트의 현재 SHA-256 승인이 필요합니다.")
            except (OSError, ValueError) as exc:
                issues.append({"name": tool, "path": str(path), "reason": str(exc)})
                continue
            runnable.append({"name": tool, "hosts": hosts, "path": str(path), "sha256": expected})
            continue
        if tool == "ace-step" or not observed:
            continue
        # Include platform and install locations; a newer candidate alone should not reopen a declined draft.
        identity = {"platform": platform.system(), "architecture": platform.machine(),
                    "hosts": hosts, **observed}
        fingerprint = installation_fingerprint(identity)
        if declined.get(tool) != fingerprint:
            drafts.append({"name": tool, "owner": skill, "guide": guide, "fingerprint": fingerprint,
                           "installation": identity, "directory": str(folder),
                           "existing-sync-extensions": [str(path) for path in legacy.get(tool, [])]})
    return sorted(runnable, key=lambda hook: hook["path"]), drafts, issues


def execute(hook, *, cwd, details=True):
    path = Path(hook["path"])
    lock = private_path(path.parent / (".running-" + hook["name"]))
    descriptor = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError(f"backend execution lock must be a regular file: {lock}")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return "skip: 같은 백엔드 스크립트가 실행 중입니다."
        approved = load_state(path.parent.parent / "backend-approvals.json")
        if approved.get(path.name) != hook["sha256"]:
            raise ValueError("백엔드 스크립트의 승인이 실행 전에 바뀌었습니다.")
        return execute_approved(hook, path, cwd, details=details)


def execute_approved(hook, path, cwd, *, details=True):
    content = script_content(path)
    if digest(content) != hook["sha256"]:
        raise ValueError("승인 뒤 백엔드 스크립트가 바뀌었습니다.")
    # Execute exactly the bytes that were checked. The script uses measured absolute paths.
    with tempfile.TemporaryDirectory(prefix="tk-sync-backend-") as directory:
        executable = Path(directory) / path.name
        executable.write_bytes(content)
        executable.chmod(0o700)
        env = {**os.environ, "TIGERKIT_BACKEND_HOSTS": ",".join(hook["hosts"])}
        with subprocess.Popen([executable], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              start_new_session=True, text=True, errors="replace") as process:
            try:
                output, _ = process.communicate(timeout=HOOK_TIMEOUT_SECONDS)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
                raise
            result = subprocess.CompletedProcess([executable], process.returncode, output)
    if details and result.stdout:
        print(result.stdout, end="", flush=True)
    result.check_returncode()
    first = result.stdout.splitlines()[:1]
    if first and first[0].startswith("skip:"):
        return "skip: backend hook reported no work"
    if first and first[0].startswith("manual:"):
        if not details:
            print(first[0], file=sys.stderr)
        return "warning: 일반 터미널에서 실행할 명령을 확인하세요."
    return "completed"
