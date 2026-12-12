#!/usr/bin/env python3
"""Global synchronization and execution of explicitly approved backend hooks."""
import argparse
from collections import Counter
from contextlib import nullcontext, suppress
from functools import lru_cache
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib import request

import backend_updates

HOME = Path.home()
RUNTIME = Path(__file__).absolute().parent
SOURCE_ROOT = RUNTIME.parent.parent
STATE = HOME / ".config" / "tiger-kit"
SYNC_REMOTE_PROTOCOL = 1
REPO = "MTGVim/tiger-kit"
SOURCE_URL = "https://github.com/" + REPO + ".git"
BOOTSTRAP_SKILL = f"https://raw.githubusercontent.com/{REPO}/main/skills/tk-sync/SKILL.md"
HANDOFF_COLLECTION = "TIGERKIT_SYNC_HANDOFF_COLLECTION"
HOSTS = {"claude-code": HOME/".claude/skills", "codex": HOME/".agents/skills",
         "hermes-agent": HOME/".hermes/skills"}
SKILLS_AGENT_LABELS = {"claude-code": "Claude Code", "codex": "Codex", "hermes-agent": "Hermes Agent"}
RENAMED_SKILLS = {"tk-init": "tk-sync", "tk-image-gen": "tk-image"}

def reparse_point(info):
    return bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def collection_link(path):
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return (stat.S_ISLNK(info.st_mode)
            or (os.name == "nt" and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT))


def collection_link_target(path):
    target = str(path.readlink())
    if os.name == "nt":
        extended = "\\\\?\\"
        unc = extended + "UNC\\"
        if target.startswith(unc):
            target = "\\\\" + target[len(unc):]
        elif target.startswith(extended) and target[len(extended) + 1:].startswith(":\\"):
            target = target[len(extended):]
    return Path(os.path.abspath(path.parent / target))


def trusted_owner(path, info):
    if os.name != "nt":
        return info.st_uid == os.getuid()
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run(
            [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
             "$ErrorActionPreference = 'Stop'; "
             "$owner = (Get-Acl -LiteralPath $env:TIGERKIT_SYNC_OWNER_PATH)"
             ".GetOwner([Security.Principal.SecurityIdentifier]); "
             "$current = [Security.Principal.WindowsIdentity]::GetCurrent().User; "
             "$managedProfile = $env:TIGERKIT_SYNC_PROFILE_ROOT -eq '1' -and "
             "($owner.IsWellKnown([Security.Principal.WellKnownSidType]::BuiltinAdministratorsSid) -or "
             "$owner.IsWellKnown([Security.Principal.WellKnownSidType]::LocalSystemSid)); "
             "[Console]::WriteLine($owner.Equals($current) -or $managedProfile)"],
            env={**os.environ, "TIGERKIT_SYNC_OWNER_PATH": str(path),
                 "TIGERKIT_SYNC_PROFILE_ROOT": "1" if path == HOME and stat.S_ISDIR(info.st_mode) else "0"},
            capture_output=True, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and result.stdout.strip() == b"True"


def safe(p):
    for q in (*reversed(p.parents), p):
        try:
            info = q.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        if (stat.S_ISLNK(info.st_mode) or reparse_point(info)
                or (q == p and not trusted_owner(q, info))):
            raise ValueError("unsafe path: " + str(p))
    return p


def run(argv, capture=False):
    encoding = "utf-8" if os.name == "nt" else None
    env = {**os.environ, "PYTHONIOENCODING": encoding} if encoding else None
    return subprocess.run([str(x) for x in argv], cwd=HOME, text=True, encoding=encoding, env=env,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.DEVNULL if capture else None, check=True).stdout


def git_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0"})
    return env


def bootstrap_sync(argv):
    source = globals().get("_REMOTE_SOURCE")
    if source is not None:
        return source.revision
    launcher = SOURCE_ROOT / "skills/tk-sync/scripts/sync.py"
    if launcher.is_file():
        return subprocess.run([sys.executable, "-B", str(launcher), *argv]).returncode
    print("tk-sync 스킬을 설치한 뒤 /tk-sync를 사용하세요.", file=sys.stderr)
    return 1


def materialize_packages(names):
    source = globals().get("_REMOTE_SOURCE")
    if source is not None:
        source.packages(names)


def pending_dependencies(selections, roots, *, staged_skills=None):
    candidates, unresolved = pending_gh_extensions(selections, staged_skills)
    if not shutil.which("cua-driver"):
        hosts = [host for host, ids in selections.items() if "tk-verify" in ids]
        if hosts:
            helper = (staged_skills / "tk-verify/references/verification/scripts/verify_preferences.py"
                      if staged_skills is not None else None)
            try:
                available = helper is not None and safe(helper).is_file()
            except (OSError, ValueError):
                available = False
            if not available:
                unresolved.append({"name": "cua-driver", "hosts": hosts,
                                   "reason": "검증된 소스의 소유 스킬 tk-verify 또는 선호 설정 도우미 누락"})
            else:
                try:
                    result = json.loads(run([sys.executable, "-B", helper, "show"], True))
                    providers = result["preferences"].get("app", {})
                    preferred = ([providers["provider"], *providers.get("fallbacks", [])] if providers
                                 else (result.get("app-reselect") or [None]))
                except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError):
                    unresolved.append({"name": "cua-driver", "hosts": hosts, "reason": "검증 제공자 설정 확인 실패"})
                else:
                    if preferred == [None] or "cua-driver" in preferred:
                        candidates.append({"name": "cua-driver", "hosts": hosts, "reason": "tk-verify 데스크톱 검증 도구",
                                           "source": "https://cua.ai/docs/cua-driver/quickstart"})
    if not shutil.which("open-artifacts"):
        hosts = [host for host, ids in selections.items() if "tk-artifacts" in ids]
        for host in hosts:
            candidates.append({"name": "open-artifacts", "hosts": [host], "reason": "tk-artifacts CLI",
                               "source": "https://open-artifacts.ai/install/", "method": "host-plugin"})

    hosts = [host for host, ids in selections.items() if "tk-sfx" in ids]
    if hosts:
        skill_root = staged_skills if staged_skills is not None else next(
            (roots[host] for host in hosts if host in roots), None)
        try:
            if skill_root is None:
                raise ValueError("tk-sfx 경로를 확인할 수 없습니다")
            helper = safe(skill_root / "tk-sfx/scripts/generate.py")
            result = subprocess.run([sys.executable, "-B", str(helper), "--check-runtime"], cwd=HOME,
                                    capture_output=True, text=True, timeout=10)
            runtime = json.loads(result.stdout)
            if result.returncode == 1 and runtime["status"] == "failed":
                unresolved.append({"name": "earshot", "hosts": hosts, "reason": runtime["detail"],
                                   "recovery": "#earshot-install"})
            elif result.returncode or runtime["status"] not in ("verified", "missing"):
                raise ValueError("Earshot 설치 기록 확인 실패")
            elif runtime["status"] == "missing":
                candidates.append({"name": "earshot", "hosts": hosts, "reason": "tk-sfx 로컬 CPU 합성",
                                   **{key: runtime[key] for key in ("source", "revision", "archive_sha256",
                                                                   "runtime_env")}})
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            unresolved.append({"name": "earshot", "hosts": hosts, "reason": f"Earshot 설치 확인 실패 ({exc})"})

    for skill, name, owner, script, flags in (
        ("tk-tts", "supertonic3", "tk-tts", "references/tts/scripts/supertonic3.py",
         ("--cache-status", "--voice", "F2")),
        ("tk-music", "ace-step", "tk-music", "scripts/generate.py", ("--check-runtime",)),
    ):
        hosts = [host for host, ids in selections.items() if skill in ids]
        if not hosts:
            continue
        if skill == "tk-music" and sys.platform != "darwin":
            unresolved.append({"name": name, "hosts": hosts, "reason": "이 호스트에서 지원되는 ACE-Step 실행 경로가 없음. macOS Metal이 필요함"})
            continue
        try:
            if staged_skills is None or not any(host in roots and owner in selections[host] for host in hosts):
                raise ValueError("모델 확인 스크립트를 소유한 스킬을 확인할 수 없습니다")
            helper = safe(staged_skills / owner / script)
            result = subprocess.run([sys.executable, "-B", str(helper), *flags], cwd=HOME, text=True,
                                    capture_output=True, timeout=90)
            model = json.loads(result.stdout)
            if not isinstance(model, dict):
                raise ValueError("모델 확인 결과를 해석할 수 없습니다")
            if result.returncode == 1 and model.get("status") == "invalid" and isinstance(model.get("detail"), str):
                anchor = "#ace-step-lab" if name == "ace-step" else "#supertonic-repair"
                path_key = "lab_root" if name == "ace-step" else "model_dir"
                unresolved.append({"name": name, "hosts": hosts, "reason": model["detail"],
                                   "recovery": anchor, path_key: model[path_key]})
                continue
            if result.returncode or model.get("status") not in ("verified", "missing"):
                raise ValueError("모델 확인 결과를 해석할 수 없습니다")
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            unresolved.append({"name": name, "hosts": hosts,
                               "reason": "소유 스킬의 읽기 전용 모델 확인 실패"})
            continue
        if model["status"] == "missing":
            candidates.append({"name": name, "hosts": hosts, "reason": f"{skill} 로컬 모델",
                               **{key: model[key] for key in ("revision", "model_revision", "model_bytes",
                                                              "model_dir", "lab_root", "speaker") if key in model}})
    # The Agents collection can serve several hosts even without Codex settings.
    if roots.get("codex") == HOSTS["codex"]:
        for item in candidates + unresolved:
            if item.get("method") != "host-plugin":
                item["hosts"] = ["agents" if host == "codex" else host for host in item["hosts"]]
    return candidates, unresolved


def guidance(agent, *, apply=True, expected=None):
    if os.name == "nt":
        return "skip: Windows에서는 스킬 패키지만 동기화합니다. 사용자 공통 지침은 기존 설정을 사용합니다."
    mode = "--apply" if apply else "--check"
    command = [sys.executable, RUNTIME / "install_user_guidance.py", mode, "--agent", agent]
    if expected is not None:
        command.extend(("--expected-inputs", json.dumps(expected)))
    result = subprocess.run(
        command,
        cwd=HOME, capture_output=True, text=True,
    )
    detail = result.stdout.strip()
    if result.returncode:
        raise ValueError("\n".join(filter(None, (detail, result.stderr.strip())))
                         or f"guidance installer exited {result.returncode}")
    if detail.startswith("unverified ("):
        return "warning: " + detail
    if detail.startswith("skipped ("):
        return "skip: " + detail
    return detail

def guidance_state(agent):
    if os.name == "nt":
        return []
    from install_user_guidance import HOST_CONFIG, guidance_fingerprint, guidance_target, read_target

    if agent not in HOST_CONFIG:
        return []
    target = guidance_target(HOME, agent)
    if target is None:
        return []
    paths = [target, target.with_name("TK.md")] if agent == "claude-code" else [target]
    return guidance_fingerprint([(path, read_target(path)) for path in paths])


def excluded_guidance(selected):
    from install_user_guidance import HOST_CONFIG

    config = {**HOST_CONFIG, "hermes-agent": ("HERMES_HOME", ".hermes")}
    for agent, (variable, default) in config.items():
        if agent in selected or not Path(os.environ.get(variable) or HOME / default).is_dir():
            continue
        yield agent, f"skip: --agent 범위 밖. 별도 적용·확인: tk-sync --agent {agent}"


def eligible_sync_extension(path):
    return (os.name != "nt" and not path.is_symlink() and path.is_file()
            and os.access(path, os.X_OK) and path.stat().st_uid == os.getuid())


def sync_extension_paths():
    folder = safe(STATE / "sync.d")
    return sorted(folder.iterdir()) if folder.is_dir() else []


def duplicate_sync_extension(path, managed_tools):
    return backend_updates.tool_id(path.name) in managed_tools


def run_sync_extension(path, *, details=True, expected=None):
    if not eligible_sync_extension(path):
        return "skip: not an owned executable regular file"
    executable = safe(path)
    with (tempfile.TemporaryDirectory(prefix="tk-sync-extension-") if expected else nullcontext()) as directory:
        if directory is not None:
            with os.fdopen(os.open(executable, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                    raise ValueError(f"승인한 갱신 확장의 소유권을 확인할 수 없습니다. {path}")
                content = stream.read()
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError(f"승인한 갱신 확장이 변경되었습니다. {path}")
            executable = Path(directory) / path.name
            executable.write_bytes(content)
            executable.chmod(0o700)
        result = subprocess.run([executable], cwd=HOME, text=True, stdout=subprocess.PIPE, errors="replace")
    if details and result.stdout:
        print(result.stdout, end="", flush=True)
    result.check_returncode()
    if result.stdout.startswith("skip:"):
        return "skip: sync.d step reported no work"
    return "completed"


def route_helper():
    remote = globals().get("_REMOTE_SOURCE")
    if remote is not None:
        remote.packages(["tk-route"])
    return SOURCE_ROOT / "skills/tk-route/scripts/route_mode.py"


def route_state(selections):
    from install_user_guidance import read_target, safe_directory

    agents = sorted(agent for agent, names in selections.items() if "tk-route" in names)
    if not agents:
        return None
    if os.name == "nt":
        return {"warning": "Windows에서는 기존 위임 규칙과 Codex 프로필을 사용합니다."}
    effective = run([sys.executable, route_helper(), "effective"], True)
    profiles = []
    codex = HOME / ".codex"
    override = os.environ.get("CODEX_HOME")
    if "codex" in agents and codex.is_dir() and (not override or Path(override).expanduser() == codex):
        profiles_exist = safe_directory(codex / "agents")
        for tier in ("light", "standard", "top"):
            path = codex / "agents" / f"tier-{tier}.toml"
            content = read_target(path) if profiles_exist else None
            profiles.append((str(path), hashlib.sha256(content).hexdigest() if content is not None else None))
    return {"hosts": agents, "table": hashlib.sha256(effective.encode()).hexdigest(), "profiles": profiles}



def route(agents):
    from install_user_guidance import guidance_target, managed_spans, read_target

    helper = route_helper()
    if not helper.is_file():
        return "skip: tk-route is not installed"
    safe(helper)
    run([sys.executable, helper, "effective"], True)
    changed = []
    for host in agents:
        path = guidance_target(HOME, host)
        original = read_target(path) if path else None
        rule = original and managed_spans(original.decode("utf-8-sig"))["route-mode"]
        if rule and rule[0] == "current":
            result = run([sys.executable, helper, "rule", "on", "--file", path, "--host", host], True).strip()
            if result == "on":
                changed.append(host)
    if changed:
        return f"위임 규칙 갱신: {', '.join(changed)}"
    return "위임 대응표 확인, 관리 규칙 변경 없음"


def codex_profiles(selected, *, expected=None):
    if not selected:
        return "skip: Codex is outside the TigerKit sync selection"
    helper = route_helper()
    if not helper.is_file():
        return "skip: tk-route is not installed"
    safe(helper)
    try:
        command = [sys.executable, helper, "codex-profiles", "--apply", "--create-missing"]
        if expected is not None:
            command.extend(("--expected-state", json.dumps(expected)))
        detail = run(command, True).strip()
        if not all(row.startswith("skip:") for row in detail.split("; ")):
            return "Codex profiles: " + detail
        return detail
    except subprocess.CalledProcessError as exc:
        raise RuntimeError((exc.stdout or "").strip() or "Codex tier profiles: unverified") from None

def skill_candidates(output, lock):
    """Treat CLI output as hints; only lock-backed GitHub sources are queried."""
    clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
    entries = lock.get("skills", {})
    if not isinstance(entries, dict):
        raise ValueError("unknown global lock schema")
    groups = {}
    for name, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        source = entry.get("source", "")
        if entry.get("sourceType") == "github" and isinstance(source, str) and re.fullmatch(r"[\w.-]+/[\w.-]+", source):
            groups.setdefault(source, {})[name] = entry
    additions, removals, unresolved = [], [], []
    for source, tracked in sorted(groups.items()):
        escaped = re.escape(source)
        new_hint = re.search(r"\b(\d+)\s+new skills?\s+available from\s+" + escaped + r"(?![\w./-])", clean, re.I)
        deleted_hint = re.search(r"(?:skills from\s+" + escaped + r"\s+appear to have been deleted upstream|"+escaped+r"[^\n]*deleted upstream)", clean, re.I)
        if not new_hint and not deleted_hint:
            continue
        # Ask the installer for the complete list, never the truncated update preview.
        refs = {e.get("ref") or "" for e in tracked.values()}
        if len(refs) != 1:
            unresolved.append({"source":source,"reason":"mixed tracked refs; manual comparison required"})
            continue
        ref = next(iter(refs))
        if not isinstance(ref,str) or (ref and not re.fullmatch(r"[\w./-]+",ref)):
            unresolved.append({"source":source,"reason":"unsupported ref"})
            continue
        target = source + ("@" + ref if ref else "")
        try:
            result = subprocess.run(["skills","add",target,"--list","--json"], cwd=HOME,
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL)
            if "The --json flag cannot be combined with --list." in result.stdout:
                raw = run(["skills","add",target,"--list"], True)
                clean_list = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw)
                count = re.findall(r"Found (\d+) skills?", clean_list)
                values = re.findall(r"(?m)^│    ([A-Za-z0-9][A-Za-z0-9._-]*)\s*$", clean_list)
                if len(count) != 1 or "Available Skills" not in clean_list or int(count[0]) != len(values):
                    raise ValueError("unrecognized plain list output")
            else:
                if result.returncode:
                    raise ValueError("upstream list failed")
                data = json.loads(result.stdout)
                values = data if isinstance(data,list) else data.get("skills")
            if not isinstance(values,list):
                raise ValueError("unknown list schema")
            names = set()
            for item in values:
                name = item if isinstance(item,str) else item.get("name") if isinstance(item,dict) else None
                if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]*",name):
                    raise ValueError("unrecognized skill name")
                if name in names:
                    raise ValueError("ambiguous duplicate skill name")
                names.add(name)
            if not names:
                raise ValueError("empty list; cannot prove upstream deletion")
        except (ValueError, OSError, subprocess.CalledProcessError, AttributeError):
            unresolved.append({"source":source,"reason":"complete upstream list unavailable; inspect read-only --list manually"})
            continue
        original = {e.get("skillName") or name for name,e in tracked.items()}
        if new_hint:
            for name in sorted(names-original):
                if name in entries:
                    unresolved.append({"source":source,"name":name,"reason":"installed name collision"})
                else:
                    additions.append({"source":source,"target":target,"name":name})
        if deleted_hint:
            for name,entry in sorted(tracked.items()):
                if (entry.get("skillName") or name) not in names:
                    removals.append({"source":source,"name":name})
    return {"pending-add":additions,"pending-remove":removals,"unresolved":unresolved}


def global_skill_names(name):
    return {name, re.sub(r"[^a-z0-9._]+", "-", name.lower()).strip(".-")[:255]}


def global_skill_directory(path):
    if path.parent not in HOSTS.values():
        raise ValueError("기본 전역 스킬 경로 밖의 설치본")
    shared = shared_skill_root(path.parent, path.name)
    directory = shared / path.name if shared else path
    if not safe(directory / "SKILL.md").is_file():
        raise ValueError("전역 설치 파일 미확인")
    return directory


@lru_cache(maxsize=128)
def github_commit_tree(source, commit):
    url = f"https://api.github.com/repos/{source}/git/commits/{commit}"
    try:
        with request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read(1024 * 1024))
        tree = data["tree"]["sha"]
        if data["sha"] == commit and isinstance(tree, str) and re.fullmatch(r"[0-9a-f]{40}", tree):
            return tree
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        pass
    raise ValueError(f"{source}@{commit[:12]}: GitHub 커밋의 루트 트리를 확인할 수 없어요")


def lock_tree_hash(entry):
    expected = entry.get("skillFolderHash")
    if entry.get("sourceType") != "github" or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{40}", expected):
        return None
    if expected != entry.get("commit"):
        return expected
    source = entry.get("source")
    if (not isinstance(source, str) or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", source)
            or source.split("/")[1] in (".", "..")):
        raise ValueError("GitHub 커밋의 루트 트리를 조회할 저장소가 올바르지 않아요")
    return github_commit_tree(source, expected)


def installed_global_skills(entries, agent=None):
    from skill_dependencies import git_tree_hash

    rows = json.loads(run(["skills", "list", "-g", "--json"], True))
    if not isinstance(rows, list):
        raise ValueError("전역 설치 목록 형식 오류")
    installed, listed, unresolved = {}, set(), []
    for row in rows:
        if not isinstance(row, dict) or row.get("scope") != "global" or not isinstance(row.get("name"), str):
            raise ValueError("전역 설치 항목 형식 오류")
        name = row["name"]
        if name not in entries or row.get("status") == "missing":
            continue
        listed.add(name)
        path = row.get("path")
        agents = row.get("agents")
        if not isinstance(agents, list) or not all(isinstance(agent, str) and agent for agent in agents):
            unresolved.append({"name": name, "reason": "전역 설치 에이전트 형식 오류"})
            continue
        hosts = {host for host, label in SKILLS_AGENT_LABELS.items() if host in agents or label in agents}
        if agent is not None and hosts and agent not in hosts:
            continue
        if agent is not None:
            hosts.intersection_update({agent})
        entry = entries[name]
        try:
            if (("status" in row and row["status"] != "tracked")
                    or not isinstance(entry, dict) or not isinstance(entry.get("source"), str)
                    or not entry["source"]
                    or any(key in row and row[key] != entry.get(key) for key in ("source", "sourceType"))):
                raise ValueError("전역 설치 출처 미확인")
            if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]*", name)
                    or not isinstance(path, str) or not Path(path).is_absolute()
                    or Path(path).name not in global_skill_names(name)):
                raise ValueError("전역 설치 파일 또는 출처 미확인")
            path = Path(path)
            directory = global_skill_directory(path)
            expected = lock_tree_hash(entry)
            canonical_hash = None
            if expected is not None:
                canonical_hash = git_tree_hash(directory, ignore_python_cache=True)
                if canonical_hash != expected:
                    raise ValueError("전역 설치본과 lock의 GitHub 트리 해시가 달라요")
        except (OSError, ValueError, RuntimeError) as exc:
            unresolved.append({"name": name, "reason": str(exc)})
            continue
        if not hosts:
            unresolved.append({"name": name, "reason": "전역 설치 에이전트 미확인"})
        for host in sorted(hosts):
            try:
                candidate = global_skill_directory(HOSTS[host] / path.name)
                if candidate != directory:
                    if canonical_hash is None:
                        canonical_hash = git_tree_hash(directory, ignore_python_cache=True)
                    if git_tree_hash(candidate, ignore_python_cache=True) != canonical_hash:
                        raise ValueError("호스트 복사본의 내용이 목록에 표시된 설치본과 달라요")
            except (OSError, ValueError, RuntimeError) as exc:
                unresolved.append({"name": name, "reason": f"{host}: {exc}"})
            else:
                installed.setdefault(name, set()).add(host)
    return installed, listed, unresolved


def check_skill_updates(installed, entries, *, details=True):
    if not installed:
        return {"pending-add": [], "pending-remove": [], "pending-update": [], "unresolved": []}
    result = subprocess.run(["skills","check","-g",*sorted(installed)], cwd=HOME, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if details:
        print(result.stdout, end="", flush=True)
    clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", result.stdout)
    outdated = set(re.findall(r"(?m)^↑ (.+) has an update$", clean))
    counts = re.findall(r"(?m)^(\d+) skill\(s\) can be updated;", clean)
    if outdated - installed.keys() or (result.returncode and (
            result.returncode != 1 or not outdated or counts != [str(len(outdated))]
            or re.search(r"(?m)^Failed to update ", clean))):
        raise subprocess.CalledProcessError(result.returncode,result.args)
    pending = skill_candidates(result.stdout, {"skills": entries})
    pending["pending-update"] = []
    for name in sorted(outdated):
        row = entries.get(name)
        if isinstance(row, dict) and installed[name]:
            pending["pending-update"].append({"name": name, "agents": sorted(installed[name]),
                                              "source": row.get("source"), "ref": row.get("ref")})
        else:
            pending["unresolved"].append({"name": name, "reason": "스킬 갱신 출처 또는 설치 에이전트 미확인"})
    return pending


def missing_tracked_skills(entries, listed):
    candidates, unresolved = [], []
    for name in sorted(entries.keys() - listed):
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]*", name)
                or any(os.path.lexists(root / folder) for root in HOSTS.values()
                       for folder in global_skill_names(name))):
            unresolved.append({"name": name, "reason": "전역 설치 목록과 설치 경로를 대조하지 못했어요"})
            continue
        row = entries[name]
        source = row.get("source") if isinstance(row, dict) else None
        if (isinstance(source, str) and row.get("sourceType") == "github"
                and source == REPO):
            candidates.append({"name": name, "source": source, "ref": row.get("ref"), "scope": "global",
                               "reason": "전역 설치 기록에 있는 스킬의 설치본 누락"})
        else:
            unresolved.append({"name": name, "reason": "전역 설치 기록은 있으나 설치본을 확인할 수 없음"})
    return candidates, unresolved


def global_lock_path():
    fallback = safe(HOME / ".agents/.skill-lock.json")
    state = os.environ.get("XDG_STATE_HOME")
    if not state:
        return fallback
    state = Path(state)
    if not state.is_absolute() or ".." in state.parts:
        raise ValueError("XDG_STATE_HOME must be an absolute, normalized path")
    path = safe(state / "skills/.skill-lock.json")
    if fallback.exists() and not path.exists():
        raise ValueError(f"global Skills lock scope changed; reconcile {fallback} and {path} first")
    return path


def read_global_lock(path):
    from skill_dependencies import read_json

    safe(path)
    if path.exists() and not path.is_file():
        raise ValueError(f"{path}: expected a regular global Skills lock")
    value = read_json(path) if path.exists() else {"version": 3, "skills": {}}
    entries = value.get("skills") if isinstance(value, dict) else None
    if (not isinstance(entries, dict) or type(value.get("version", 3)) is not int
            or value.get("version", 3) not in (1, 2, 3)
            or len({name.casefold() for name in entries}) != len(entries)):
        raise ValueError("invalid global Skills lock")
    return value


def tigerkit_entry(entry):
    return (isinstance(entry, dict) and entry.get("sourceType") == "github"
            and entry.get("source") == REPO)


def bootstrap_skill_entry(name, entry):
    return (name == "tk-sync" and isinstance(entry, dict) and entry.get("sourceType") == "download"
            and entry.get("source") == entry.get("sourceUrl") == BOOTSTRAP_SKILL
            and entry.get("skillPath") == "SKILL.md" and not entry.get("ref")
            and entry.get("skillName") in (None, name))


def matches_bootstrap_skill(path, entry):
    if not safe(path).is_dir() or set(file.name for file in path.iterdir()) != {"SKILL.md"}:
        return False
    content = safe(path / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(b"SKILL.md\0" + str(len(content)).encode() + b"\0" + content).hexdigest()
    return digest == entry.get("skillFolderHash")


def safe_tigerkit_entry(name, entry):
    return (tigerkit_entry(entry) and entry.get("skillName") in (None, name)
            and (entry.get("ref") is None or isinstance(entry["ref"], str))
            and entry.get("skillPath") in (None, f"skills/{name}/SKILL.md")
            and entry.get("sourceUrl") in (None, SOURCE_URL, SOURCE_URL.removesuffix(".git")))


def shared_skill_root(root, name):
    link = root / name
    if not collection_link(link):
        return None
    try:
        target = collection_link_target(link)
        destination = link.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    for other in HOSTS.values():
        if other != root and target == destination == other / name and destination.is_dir():
            safe(root)
            safe(destination)
            return other
    return None


def dependency_hosts(selections, scope=None, *, staged_skills=None, only_skill=None):
    """Map installations to configured consumers without widening the copy plan."""
    from install_user_guidance import HOST_CONFIG

    config = {**HOST_CONFIG, "hermes-agent": ("HERMES_HOME", ".hermes")}
    effective = {}
    for host, root in HOSTS.items():
        if scope and host != scope:
            continue
        variable, default = config[host]
        profile = Path(os.environ.get(variable) or HOME / default)
        if not profile.is_absolute() or not profile.is_dir():
            continue
        try:
            safe(profile)
            # Codex's shared collection is independent of CODEX_HOME.
            host_root = root if host == "codex" else profile / "skills"
            directory_owner = None
            if collection_link(host_root):
                target = collection_link_target(host_root)
                if target not in HOSTS.values() or target == host_root:
                    continue
                directory_owner = safe(target)
                if not directory_owner.is_dir() or host_root.resolve(strict=True) != directory_owner:
                    continue
            else:
                safe(host_root)

            selected = set(selections.get(host, ())) if not directory_owner and host_root == root else set()
            for owner, ids in selections.items():
                owner_root = HOSTS[owner]
                if directory_owner == owner_root:
                    selected.update(ids)
                elif not directory_owner and owner_root != host_root:
                    selected.update(name for name in ids if shared_skill_root(host_root, name) == owner_root)
            # A scoped host can have only shared links and therefore no physical copy plan.
            if scope and staged_skills is not None and host_root.is_dir():
                from skill_dependencies import fingerprint
                skills = (only_skill,) if only_skill else sorted(set(backend_updates.BACKENDS.values()))
                for skill in skills:
                    if skill in selected:
                        continue
                    owner_root = directory_owner or shared_skill_root(host_root, skill)
                    source = staged_skills / skill
                    if not owner_root or not (owner_root / skill).is_dir():
                        continue
                    materialize_packages([skill])
                    if source.is_dir() and fingerprint(
                        owner_root / skill, ignore_python_cache=True
                    ) == fingerprint(source):
                        selected.add(skill)
        except (OSError, RuntimeError, ValueError):
            continue
        if selected:
            effective[host] = sorted(selected)
    return effective


@lru_cache(maxsize=64)
def release_skill_trees(source, revision):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("설치 기록에서 이전 TigerKit revision을 확인할 수 없습니다.")
    return skill_trees(source, revision)


def skill_trees(source, revision):
    remote = globals().get("_REMOTE_SOURCE")
    if remote is not None:
        return remote.skill_trees(revision)
    from skill_dependencies import git_command

    trees = {}
    for line in git_command(source, "ls-tree", f"{revision}:skills").splitlines():
        info, name = line.split("\t", 1)
        _, kind, digest = info.split()
        if kind == "tree":
            trees[name] = digest
    return trees


@lru_cache(maxsize=128)
def github_package_entries(tree):
    if not re.fullmatch(r"[0-9a-f]{40}", tree):
        raise ValueError("설치 기록의 스킬 트리 지문이 잘못되었습니다.")
    path = f"/git/trees/{tree}?recursive=1"
    github_json = getattr(globals().get("_REMOTE_SOURCE"), "github_json", None)
    if github_json is not None:
        data = github_json(path)
    else:
        url = f"https://api.github.com/repos/{REPO}{path}"
        source = request.Request(url, headers={"User-Agent": "TigerKit-tk-sync"})
        with request.urlopen(source, timeout=30) as response:
            limit = 8 * 1024 * 1024
            content = response.read(limit + 1)
        if len(content) > limit:
            raise ValueError("GitHub에서 스킬 파일 목록의 크기를 확인할 수 없습니다.")
        data = json.loads(content)
    if data.get("truncated") is not False or data.get("sha") != tree:
        raise ValueError("GitHub에서 스킬의 전체 파일 목록과 트리 지문을 확인할 수 없습니다.")
    records = {}
    for item in data["tree"]:
        name = item["path"]
        path = PurePosixPath(name)
        if (path.is_absolute() or ".." in path.parts or "\\" in name
                or path.as_posix() != name or name in records or not re.fullmatch(r"[0-9a-f]{40}", item["sha"])):
            raise ValueError("GitHub 스킬 파일 목록의 경로 또는 지문이 잘못되었습니다.")
        records[name] = item
    return records


def matches_locked_package(package, expected):
    from skill_dependencies import generated_python_cache, git_tree_hash, safe_path

    remote = globals().get("_REMOTE_SOURCE")
    if os.name != "nt" or remote is None:
        return git_tree_hash(package, ignore_python_cache=True) == expected

    if expected is None:
        return False
    planned = github_package_entries(expected)
    seen = set()
    text_suffixes = {".md", ".py", ".js", ".mjs", ".css", ".html", ".json", ".txt",
                     ".sh", ".yaml", ".yml", ".svg", ".toml", ".ts", ".ps1", ".cmd"}

    def blob(content):
        return hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()

    for path in package.rglob("*"):
        safe_path(package, path)
        if generated_python_cache(package, path if path.is_dir() else path.parent):
            continue
        relative = path.relative_to(package).as_posix()
        item = planned.get(relative, {})
        seen.add(relative)
        if path.is_dir() and item.get("type") == "tree":
            continue
        if not path.is_file() or item.get("type") != "blob" or item.get("mode") not in {"100644", "100755"}:
            return False
        content = path.read_bytes()
        if blob(content) == item["sha"]:
            continue
        if path.suffix.lower() not in text_suffixes or b"\0" in content:
            return False
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            return False
        if blob(content.replace(b"\r\n", b"\n")) != item["sha"]:
            return False
    return seen == planned.keys()


def tigerkit_plan(graph, entries, staged_skills, force, hosts=None, *, requested=None, project=False):
    from skill_dependencies import closure, fingerprint, previous_release, release_records, safe_path

    legacy = {"tk-route-mode": "tk-route", **RENAMED_SKILLS}
    releases = release_records(previous_release())
    names = {name.casefold(): name for name in entries}

    def observed(root, name):
        path = safe_path(root, root / name)
        if not path.exists():
            return None
        if not safe(path).is_dir():
            raise ValueError(f"{path}: expected a TigerKit package directory")
        return fingerprint(path, ignore_python_cache=True)

    def matches_release(name, digest):
        return digest is not None and any(digest == release["fingerprints"].get(name) for release in releases)

    def matches_legacy_copy(root, name, entry):
        if matches_release(name, observed(root, name)):
            return True
        remote = globals().get("_REMOTE_SOURCE")
        if os.name != "nt" or remote is None:
            return False
        revision = entry.get("commit")
        if not any(release["revision"] == revision and name in release["fingerprints"] for release in releases):
            return False
        tree = lock_tree_hash(entry)
        return (tree is not None and tree == release_skill_trees(staged_skills.parent, revision).get(name)
                and matches_locked_package(root / name, tree))

    hosts = HOSTS if hosts is None else hosts
    outside = {} if project else {agent: root for agent, root in HOSTS.items() if agent not in hosts}
    selections, changes, tracking = {}, {}, {}
    shared_dependencies = []
    for agent, root in hosts.items():
        if requested is None and (not root.is_dir() or collection_link(root)):
            continue
        safe_path(root, safe(root))
        if root.exists() and not root.is_dir():
            raise ValueError(f"{root}: expected a skill collection directory")
        selected = set(requested or ())
        for path in sorted(root.glob("tk-*/SKILL.md")) if requested is None else ():
            name = path.parent.name
            if (name not in graph and name not in legacy) or shared_skill_root(root, name):
                continue
            entry = entries.get(name)
            if bootstrap_skill_entry(name, entry):
                if not matches_bootstrap_skill(root / name, entry):
                    materialize_packages([name])
                    if observed(root, name) != fingerprint(staged_skills / name):
                        raise ValueError(f"{agent}/{name}: 직접 설치본이 바뀌었습니다. 기존 파일을 보존합니다.")
                selected.add(name)
            elif tigerkit_entry(entry) and not entry.get("ref"):
                if not safe_tigerkit_entry(name, entry):
                    raise ValueError(f"{agent}/{name}: the TigerKit lock identity is ambiguous; preserve the copy")
                if name in legacy and not matches_legacy_copy(root, name, entry):
                    raise ValueError(f"{agent}/{name}: legacy copy differs from trusted versions; preserve it")
                selected.add(legacy.get(name, name))
            elif entry is None and not path.is_symlink() and not collection_link(path.parent):
                head = path.read_text(encoding="utf-8").split("---", 2)
                if len(head) != 3:
                    continue
                native = re.search(r"(?m)^\s+origin:\s*tigerkit\s*$", head[1])
                try:
                    digest = observed(root, name)
                except (OSError, ValueError):
                    if native:
                        raise
                    continue
                if name in graph and not matches_release(name, digest):
                    materialize_packages([name])
                if matches_release(name, digest) or (name in graph and digest == fingerprint(staged_skills / name)):
                    selected.add(legacy.get(name, name))
                elif native:
                    raise ValueError(f"{agent}/{name}: untracked copy differs from trusted versions; preserve it")
        if not selected:
            continue
        if requested is None and "tk-sync" in selected and "tk-update" in graph:
            selected.add("tk-update")
        override = {"claude-code": "CLAUDE_CONFIG_DIR", "hermes-agent": "HERMES_HOME"}.get(agent)
        if not project and override and os.environ.get(override) and Path(os.environ[override]) != root.parent:
            raise ValueError(f"{agent}: {override} changes the global collection; reconcile the host separately")
        expected = closure(graph, selected)
        materialize_packages(expected)
        if globals().get("_REMOTE_SOURCE") is not None:
            from skill_dependencies import read_package
            if any(read_package(staged_skills, name) != graph[name] for name in expected):
                raise ValueError("설치 카탈로그와 공식 스킬 의존성 선언이 다릅니다.")
        selections[agent] = expected
        changes[agent] = {}
        sibling_names = {path.name.casefold() for path in root.iterdir() if path.name not in graph} if root.exists() else set()
        for name in expected:
            entry = entries.get(name)
            if names.get(name.casefold(), name) != name or name.casefold() in sibling_names:
                raise ValueError(f"{agent}/{name}: case collision; preserve the existing package and lock")
            after = fingerprint(staged_skills / name)
            bootstrap_entry = bootstrap_skill_entry(name, entry)
            if name in entries and not (bootstrap_entry or safe_tigerkit_entry(name, entry)):
                raise ValueError(f"{agent}/{name}: the installation lock names a different source or package; preserve it")
            shared = None if project else shared_skill_root(root, name)
            if shared is not None:
                shared_dependencies.append((agent, shared, name, after))
                continue
            before = observed(root, name)
            tracking[name] = entry
            if entry and entry.get("ref"):
                if before != after:
                    raise ValueError(f"{agent}/{name}: a required copy is pinned; confirm the compatible installation separately")
                continue
            if (before is not None and before != after and not matches_release(name, before)
                    and not (bootstrap_entry and matches_bootstrap_skill(root / name, entry))):
                locked_tree = lock_tree_hash(entry) if entry else None
                if project and locked_tree:
                    # The project file records a commit, but cannot prove its own tree hash.
                    official_tree = release_skill_trees(staged_skills.parent, entry.get("commit")).get(name)
                    if locked_tree != official_tree:
                        locked_tree = None
                if not locked_tree or not matches_locked_package(root / name, locked_tree):
                    raise ValueError(f"{agent}/{name}: installed copy differs from trusted versions; preserve it")
            if outside and entry and entry.get("skillFolderHash"):
                for other_host, other_root in outside.items():
                    other = other_root / name
                    if collection_link(other) or not other.is_dir():
                        continue
                    other_digest = observed(other_root, name)
                    if (other_digest != after and not matches_release(name, other_digest)
                            and (matches_bootstrap_skill(other, entry) if bootstrap_entry
                                 else matches_locked_package(other, lock_tree_hash(entry)))):
                        raise ValueError(f"{other_host}/{name}: an independent copy relies on the current global lock; sync together")
            if before != after or force:
                changes[agent][name] = (before, after)
    for agent, shared, name, after in shared_dependencies:
        if not any(root == shared and name in changes.get(host, {}) for host, root in hosts.items()):
            if observed(shared, name) != after:
                raise ValueError(f"{agent}/{name}: shared copy requires sync of its owning host")
    return selections, changes, tracking


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            if safe(path).exists():
                if not path.is_file():
                    raise ValueError(f"{path}: expected a regular JSON file")
                temporary.chmod(path.stat().st_mode & 0o777)
            temporary.replace(path)
        except BaseException:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as cleanup:
                with suppress(OSError, ValueError):
                    print(f"{path}: temporary installation record remains at {temporary}: {cleanup}", file=sys.stderr)
            raise


def replace_tigerkit_copy(source, target, before, after, *, record=None, record_committed=None, retained=None):
    from skill_dependencies import fingerprint, safe_path

    safe_path(target.parent, safe(target))
    staging = Path(tempfile.mkdtemp(prefix=".tigerkit-sync-", dir=target.parent.parent))
    backup = staging / "previous"
    keep_staging = False
    try:
        prepared = staging / "new"
        shutil.copytree(source, prepared, symlinks=True)
        if fingerprint(prepared) != after:
            raise ValueError(f"{source}: staged package changed")
        safe_path(target.parent, safe(target))
        if (fingerprint(target, ignore_python_cache=True) if target.exists() else None) != before:
            raise ValueError(f"{target}: installed package changed after preflight")
        if before is not None:
            target.rename(backup)
        placed = False
        try:
            if before is not None and fingerprint(backup, ignore_python_cache=True) != before:
                raise ValueError(f"{target}: previous copy changed during replacement")
            if target.exists() or target.is_symlink():
                raise ValueError(f"{target}: installation path reappeared during replacement")
            prepared.rename(target)
            placed = True
            if record:
                record()
        except BaseException as error:
            try:
                committed = (placed and isinstance(error, KeyboardInterrupt)
                             and record_committed is not None and record_committed())
                if placed and not committed:
                    safe_path(target.parent, target)
                    if fingerprint(target, ignore_python_cache=True) != after:
                        raise ValueError("new copy changed during rollback")
                    target.rename(prepared)
                if not committed and backup.exists() and not target.exists() and not target.is_symlink():
                    backup.rename(target)
            except (OSError, ValueError) as rollback:
                print(f"{target}: installation rollback failed: {rollback}", file=sys.stderr)
            raise
        if retained is not None:
            retained.append((target, before, after, staging))
            keep_staging = True
        elif backup.exists():
            try:
                shutil.rmtree(backup)
            except OSError as exc:
                print(f"{target}: replacement succeeded; backup cleanup failed: {exc}", file=sys.stderr)
    finally:
        if not keep_staging and backup.exists():
            print(f"{target}: previous copy retained at {backup}", file=sys.stderr)
        elif not keep_staging:
            try:
                shutil.rmtree(staging)
            except OSError as exc:
                print(f"{target}: staging cleanup failed at {staging}: {exc}", file=sys.stderr)


def verified_catalog():
    if globals().get("_REMOTE_SOURCE") is None:
        return None
    from skill_dependencies import read_catalog
    return read_catalog(RUNTIME / "install-catalog.json")


def settle_shared_copies(snapshots, *, rollback):
    from skill_dependencies import fingerprint, safe_path

    for target, before, after, staging in reversed(snapshots):
        try:
            if rollback:
                backup = staging / "previous"
                safe_path(target.parent, target)
                if fingerprint(target, ignore_python_cache=True) != after:
                    raise ValueError("new copy changed during rollback")
                if before is not None and fingerprint(backup, ignore_python_cache=True) != before:
                    raise ValueError("previous copy changed during rollback")
                prepared = staging / "new"
                target.rename(prepared)
                if before is not None:
                    try:
                        backup.rename(target)
                    except OSError:
                        if not target.exists() and not target.is_symlink():
                            prepared.rename(target)
                        raise
            shutil.rmtree(staging)
        except (OSError, ValueError) as error:
            print(f"{target}: installation staging retained at {staging}: {error}", file=sys.stderr)


def apply_copies(staged_skills, selections, changes, copied, roots, *, project=False,
                 record=None, record_committed=None):
    from skill_dependencies import check_installed

    groups = Counter(name for copies in changes.values() for name in copies)
    retained = {name: [] for name, count in groups.items() if count > 1}
    completed = {}
    try:
        for agent, copies in changes.items():
            root = roots[agent]
            if copies:
                safe(root).mkdir(parents=True, exist_ok=True)
            for name, (before, after) in sorted(copies.items(), key=lambda item: item[1][0] is not None):
                group = retained.get(name)
                replace_tigerkit_copy(staged_skills / name, root / name, before, after,
                                      record=(lambda: record(name)) if record else None,
                                      record_committed=(lambda: record_committed(name)) if record_committed else None,
                                      retained=group)
                if group is None:
                    copied.setdefault(agent, {})[name] = (before, after)
                else:
                    completed.setdefault(name, []).append((agent, before, after))
                    if len(group) == groups[name]:
                        for host, original, updated in completed.pop(name):
                            copied.setdefault(host, {})[name] = (original, updated)
                        settle_shared_copies(retained.pop(name), rollback=False)
    except BaseException:
        for name, group in retained.items():
            committed = record_committed is not None and record_committed(name)
            settle_shared_copies(group, rollback=not committed)
        raise
    for agent, selected in selections.items():
        root = roots[agent]
        check_installed(root, selected, staged_skills.parent, python_syntax=True,
                        source_graph=verified_catalog(),
                        package_root=None if project else lambda name: shared_skill_root(root, name) or root,
                        ignore_python_cache=True)


def install_tigerkit(revision, staged_skills, lock_path, selections, changes, tracking, copied, *,
                     project_roots=None, preflight=None):
    if not selections:
        return "skip: no existing global TigerKit collection"
    stamp = None if project_roots is not None else safe(STATE / "last-success.json")
    success = {"sha": revision, "hosts": selections}
    trees = skill_trees(staged_skills.parent, revision)
    now = datetime.now(timezone.utc).isoformat()
    updates = {}
    for name, entry in tracking.items():
        previous = entry or {}
        if previous.get("ref"):
            continue
        if name not in trees:
            raise ValueError(f"{name}: missing staged Git tree")
        fields = {"source": REPO, "sourceType": "github", "sourceUrl": SOURCE_URL,
                  "commit": revision, "skillPath": f"skills/{name}/SKILL.md",
                  "skillFolderHash": trees[name], "installMode": "copy"}
        if any(previous.get(key) != value for key, value in fields.items()):
            updates[name] = {**previous, **fields, "installedAt": previous.get("installedAt", now),
                             "updatedAt": now}

    expected_entries = dict(tracking)
    remaining_copies = Counter(name for copies in changes.values() for name in copies)

    def verify_lock(lock):
        entries = {name.casefold(): (name, entry) for name, entry in lock["skills"].items()}
        for name, previous in expected_entries.items():
            if entries.get(name.casefold()) != ((name, previous) if previous is not None else None):
                raise ValueError(f"{name}: the installation lock changed during sync; retry")

    def write_updates(names):
        lock = read_global_lock(lock_path)
        verify_lock(lock)
        applied = {name: updates[name] for name in names if name in updates}
        if applied:
            lock["skills"].update(applied)
            lock.setdefault("version", 3)
            atomic_json(lock_path, lock)
            expected_entries.update(applied)
            for name in applied:
                del updates[name]

    def record_copy(name):
        remaining_copies[name] -= 1
        if remaining_copies[name] <= 0:
            write_updates((name,))

    def record_is_current(name):
        # A signal may arrive after the atomic replacement, before Python returns.
        expected = updates.get(name, expected_entries.get(name))
        return expected is not None and read_global_lock(lock_path)["skills"].get(name) == expected

    # Hold the installation lock across package and metadata writes.
    safe(lock_path.parent).mkdir(parents=True, exist_ok=True)
    mutex = lock_path.with_name(lock_path.name + ".lock")
    with mutex.open("x") as handle:
        identity = os.fstat(handle.fileno())
        try:
            verify_lock(read_global_lock(lock_path))
            if preflight:
                preflight()
            apply_copies(staged_skills, selections, changes, copied,
                         HOSTS if project_roots is None else project_roots,
                         project=project_roots is not None,
                         record=record_copy if preflight else None,
                         record_committed=record_is_current if preflight else None)
            write_updates(tuple(updates))
            if stamp is None:
                return f"TigerKit revision {revision}; {sum(map(len, changes.values()))} packages copied"
            try:
                prior_success = json.loads(stamp.read_text(encoding="utf-8")) if stamp.is_file() else None
            except json.JSONDecodeError:
                prior_success = None
            if prior_success == success and not any(changes.values()):
                return "skip: staged TigerKit revision and verified selection unchanged"
            atomic_json(stamp, success)
        finally:
            if os.name == "nt":
                handle.close()
            if not collection_link(mutex) and mutex.exists() and os.path.samestat(identity, mutex.stat()):
                mutex.unlink()
    return f"TigerKit revision {revision}; {sum(map(len, changes.values()))} packages copied"


def gh_extensions():
    output = run(["gh", "extension", "list"], True)
    rows = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 3 or fields[0] != "gh" or not re.fullmatch(r"[a-zA-Z0-9_-]+", fields[1]):
            raise ValueError("gh extension list 형식을 확인할 수 없습니다")
        name = fields[1]
        if name in rows:
            raise ValueError(f"중복된 gh 확장: {name}")
        rows[name] = fields[2:]
    return rows


def pending_gh_extensions(selections, staged_skills):
    candidates, unresolved = [], []
    tools = (("attach", "tk-pr-media", "references/gh-attach.md"),
             ("stack", "tk-pr-open", "references/split-to-stack.md"))
    extensions = None
    for name, skill, docs in tools:
        hosts = [host for host, ids in selections.items() if skill in ids]
        if not hosts:
            continue
        try:
            if extensions is None:
                if not shutil.which("gh"):
                    raise ValueError("GitHub CLI(gh)가 PATH에 없습니다")
                extensions = gh_extensions()
            installed = extensions.get(name)
            if staged_skills is None:
                raise ValueError("확장 설치 기준을 확인할 수 없습니다")
            reference = safe(staged_skills / skill / docs)
            repo, ref = gh_extension_source(name, reference, installed)
            if installed is None:
                candidates.append({"name": f"gh {name}", "hosts": hosts, "source": repo,
                                   "ref": ref, "reason": f"{skill}에 필요한 GitHub CLI 확장"})
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            unresolved.append({"name": f"gh {name}", "hosts": hosts,
                               "reason": str(exc) if isinstance(exc, ValueError) else "확장 설치 상태 조회 실패"})
    return candidates, unresolved


def gh_extension_source(name, reference, installed):
    if name == "attach":
        if not reference.is_file():
            raise ValueError("gh attach 검토 기준이 없습니다")
        ref = reference.read_text(encoding="utf-8")
        match = re.search(r"reviewed-upstream\s+REPO=([^\s]+)\s+VERSION=(v[^\s]+)\s+COMMIT=([0-9a-f]{40})", ref)
        if not match:
            raise ValueError("gh attach 검토 기준을 읽을 수 없습니다")
        repo, version, commit = match.groups()
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"v[\w.-]+", version):
            raise ValueError("gh attach 출처 또는 태그가 올바르지 않습니다")
        allowed = re.search(r"reviewed-fork \(existing installation only\)\s+REPO=([^\s]+)\s+VERSION=(v[^\s]+)\s+COMMIT=([0-9a-f]{40})", ref)
        if installed is not None and (repo not in installed or version not in installed):
            if not allowed or not all(value in installed for value in allowed.groups()[:2]):
                raise ValueError("gh attach 설치 출처나 버전이 다릅니다")
            repo, version, commit = allowed.groups()
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"v[\w.-]+", version):
            raise ValueError("gh attach 출처 또는 태그가 올바르지 않습니다")
        result = subprocess.run(["git", "ls-remote", f"https://github.com/{repo}.git",
                                 f"refs/tags/{version}", f"refs/tags/{version}^{{}}"],
                                cwd=HOME, env=git_environment(), stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                text=True, timeout=15, check=True)
        tags = {}
        for line in result.stdout.splitlines():
            sha, ref = line.split()
            if ref in tags or not re.fullmatch(r"[0-9a-f]{40}", sha):
                raise ValueError("gh attach 태그가 모호합니다")
            tags[ref] = sha
        if tags.get(f"refs/tags/{version}^{{}}", tags.get(f"refs/tags/{version}")) != commit:
            raise ValueError("gh attach 태그가 검토된 커밋과 다릅니다")
        return repo, version
    repo = "github/gh-stack"
    if not re.search(r"저장소가 정확히 `github/gh-stack`", reference.read_text(encoding="utf-8")):
        raise ValueError("gh stack 출처 기준을 읽을 수 없습니다")
    if installed is not None and repo not in installed:
        raise ValueError("gh stack 설치 출처가 다릅니다")
    return repo, None


def backend_plan(selections, only=None):
    if os.name == "nt":
        return [], []
    try:
        return backend_updates.plan(STATE, selections, only=only)
    except (OSError, ValueError) as exc:
        return [], [{"name": "backends.d", "reason": str(exc)}]


def save_backend_decision(kind, name, sha):
    if os.name == "nt":
        raise ValueError("백엔드 셸 스크립트 승인과 실행은 POSIX 환경에서 지원합니다.")
    folder = backend_updates.private_path(STATE, directory=True)
    if not backend_updates.SHA256.fullmatch(sha):
        raise ValueError("백엔드 결정에는 정확한 SHA-256이 필요합니다.")
    if kind == "approval":
        if backend_updates.tool_id(name) is None:
            raise ValueError("백엔드 스크립트 이름은 NN-도구ID 형식이어야 합니다.")
        content = backend_updates.script_content(folder / "backends.d" / name)
        if backend_updates.digest(content) != sha:
            raise ValueError("확인한 스크립트와 승인 SHA-256이 다릅니다.")
        path = folder / "backend-approvals.json"
    else:
        if name not in backend_updates.BACKENDS:
            raise ValueError("알 수 없는 백엔드 도구 ID입니다.")
        path = folder / "backend-draft-declines.json"
    safe(folder).mkdir(parents=True, exist_ok=True, mode=0o700)
    mutex = folder / ".backend-decision.lock"
    with safe(mutex).open("x"):
        try:
            state = backend_updates.load_state(path)
            state[name] = sha
            atomic_json(path, state)
        finally:
            mutex.unlink()
    print(json.dumps({"backend-decision": kind, "name": name, "sha256": sha}, ensure_ascii=False))
    return 0


def sync_parser():
    ap = argparse.ArgumentParser(prog="tk-sync", description="TigerKit 설치와 동기화")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--tigerkit-only", action="store_true", default=True, help=argparse.SUPPRESS)
    ap.add_argument("--legacy-backends", dest="tigerkit_only", action="store_false", help=argparse.SUPPRESS)
    ap.add_argument("-f", "--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--agent", choices=HOSTS)
    ap.add_argument("--skill", nargs="+")
    ap.add_argument("--installed-root", type=Path, help="기존 대상 지정 도구 점검")
    ap.add_argument("--target", type=Path, help="선택 설치 대상 프로젝트 또는 현재 HOME의 절대 경로")
    ap.add_argument("--scope", choices=("global", "project"), help="선택 설치 범위")
    ap.add_argument("--apply", action="store_true", help="선택 설치 계획 적용")
    ap.add_argument("--revision", help="승인한 미리보기의 리비전")
    ap.add_argument("--approval", help="승인한 미리보기의 계획 지문")
    ap.add_argument("--output", choices=("summary", "details"), default="details")
    ap.add_argument("--pretty", dest="output", action="store_const", const="pretty",
                    help="터미널에서 읽기 쉬운 동기화 계획과 적용 명령 표시")
    decisions = ap.add_mutually_exclusive_group()
    decisions.add_argument("--approve-backend-script", nargs=2, metavar=("FILENAME", "SHA256"))
    decisions.add_argument("--decline-backend-draft", nargs=2, metavar=("TOOL", "FINGERPRINT"))
    return ap


def print_summary(revision, package_changes, results, pending, *, dry_run=False, pretty=False):
    failed = [row for row in results if row["status"] == "failed"]
    completed_step = any(row["status"] == "success" and row["stage"].startswith(
        ("tigerkit", "user-guidance:", "route-mode", "backend:", "user:")) for row in results)
    if dry_run:
        title = "동기화 계획"
    elif failed:
        title = "동기화 일부 완료" if completed_step or package_changes else "동기화 실패"
    else:
        title = "동기화 확인 완료"
    print(f"{title} · {revision[:12]}")
    installed = sum(before is None for copies in package_changes.values()
                    for before, _ in copies.values())
    updated = sum(before is not None for copies in package_changes.values()
                  for before, _ in copies.values())
    if installed or updated:
        print(f"TigerKit 스킬 사본 설치 {installed}개, 갱신 {updated}개"
              + (" 예정" if dry_run else ""))
    elif not failed:
        print("TigerKit 스킬 사본 복사 대상 없음" if dry_run else "TigerKit 스킬 사본 변경 없음")
    if dry_run and pending.get("planned-sync-extensions"):
        names = [Path(row["path"]).name for row in pending.get("sync-extensions", []) if row["run"]]
        suffix = f" · {', '.join(names)}" if names else ""
        print(f"실행할 사용자 sync.d 스크립트 {len(names)}개{suffix}")
    if dry_run and pending.get("planned-backend-scripts"):
        hooks = pending["planned-backend-scripts"]
        names = " · " + ", ".join(hook["name"] for hook in hooks) if pretty else ""
        print(f"실행할 승인된 백엔드 스크립트 {len(hooks)}개{names}")
    for row in results:
        name, status, detail = (row[key] for key in ("stage", "status", "detail"))
        relevant_change = status == "success" and (
            name.startswith(("backend:", "user:"))
            or (name.startswith("user-guidance:") and any(
                line.startswith(("created:", "updated:", "would create:", "would update:"))
                for line in detail.splitlines()))
            or detail.startswith("위임 규칙 갱신")
            or (name == "route-mode:codex-profiles" and re.search(r": (created|updated)(?:;|$)", detail)))
        relevant_skip = (name == "skills-update" and status == "skipped" and "Skills CLI" in detail)
        if status in ("failed", "warning") or relevant_change or relevant_skip:
            label = "실패" if status == "failed" else "확인 필요" if status != "success" else "처리"
            line = " ".join(detail.removeprefix("warning: ").removeprefix("skip: ").splitlines())
            if name.startswith("user-guidance:"):
                name = name.removeprefix("user-guidance:") + " 공통 지침"
                for original, translated in (("created:", "생성"), ("updated:", "갱신"),
                                             ("would create:", "생성 예정"), ("would update:", "갱신 예정")):
                    line = line.replace(original, translated + " ·")
            print(f"- {name} {label} · {line}")
    for key, label in (
        ("pending-install", "설치 후보"), ("pending-update", "스킬 갱신 후보"),
        ("pending-add", "추가된 스킬"), ("pending-remove", "삭제된 스킬"),
        ("unresolved", "추가 확인 항목"),
    ):
        items = pending.get(key, [])
        if items:
            names = ", ".join(dict.fromkeys(
                str(item.get("name") or item.get("source") or item.get("package") or "상세 결과 참고")
                for item in items))
            print(f"- {label} {len(items)}건 · {names}")


def print_apply_command(args, revision, approval):
    launcher = globals().get("_SYNC_LAUNCHER")
    command = [sys.executable, "-B", str(launcher)] if launcher else ["tk-sync"]
    options = ["--pretty"]
    if not args.tigerkit_only:
        options.append("--legacy-backends")
    if args.agent:
        options.extend(("--agent", args.agent))
    if args.full:
        options.append("--full")
    if args.force:
        options.append("--force")
    if args.skill:
        options.extend(("--skill", *args.skill, "--scope", args.scope or "global"))
        if args.target is not None:
            options.extend(("--target", str(args.target)))
        options.append("--apply")
    options.extend(("--revision", revision, "--approval", approval))
    if os.name == "nt":
        print("\n이 계획을 적용하려면 PowerShell에서 아래 명령을 실행하세요.")
        quoted = ["'" + value.replace("'", "''") + "'" for value in (*command, *options)]
        print("  & " + " ".join(quoted))
    else:
        print("\n이 계획을 적용하려면 아래 명령을 실행하세요.")
        print("  " + shlex.join([*command, *options]))


def selective_sync(args, graph, revision, staged_skills):
    from skill_dependencies import install_location

    scope = args.scope or "global"
    target = args.target if args.target is not None else HOME
    root = install_location(target, args.agent, scope)
    project = scope == "project"
    lock_path = safe(root.parent / ".tigerkit-skill-lock.json") if project else global_lock_path()
    roots = {args.agent: root}

    def current_plan():
        entries = read_global_lock(lock_path)["skills"]
        return tigerkit_plan(graph, entries, staged_skills, False, roots, requested=args.skill, project=project)

    selections, changes, tracking = current_plan()
    selected_changes = changes[args.agent]
    data = {
        "revision": revision,
        "agent": args.agent,
        "scope": scope,
        "installed_root": str(root),
        "selected": sorted(set(args.skill)),
        "closure": selections[args.agent],
        "missing": sorted(name for name, (before, _) in selected_changes.items() if before is None),
        "upgrade": sorted(name for name, (before, _) in selected_changes.items() if before is not None),
        "present": sorted(set(selections[args.agent]) - selected_changes.keys()),
    }
    target_stat = target.stat()
    evidence = [data, changes, tracking, str(lock_path), target_stat.st_dev, target_stat.st_ino]
    approval = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
    if args.apply:
        if args.approval != approval:
            raise ValueError("선택 설치 계획이 승인한 미리보기와 다릅니다. 다시 미리보세요.")
        copied = {}
        if not project:
            safe(STATE).mkdir(parents=True, exist_ok=True, mode=0o700)
        def recheck():
            if not os.path.samestat(target_stat, safe(target).stat()) or current_plan() != (selections, changes, tracking):
                raise ValueError("선택 설치 대상이나 계획이 잠금을 기다리는 동안 바뀌었습니다. 다시 미리보세요.")

        try:
            install_tigerkit(revision, staged_skills, lock_path, selections, changes, tracking, copied,
                             project_roots=roots if project else None, preflight=recheck)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            completed = copied.get(args.agent, {})
            if completed:
                remaining = sorted(selected_changes.keys() - completed.keys())
                print(json.dumps({"copied": sorted(completed), "remaining": remaining, "revision": revision,
                                  "recovery": "적용된 사본을 유지합니다. 원인을 해결한 뒤 같은 범위를 다시 미리보세요."},
                                 ensure_ascii=False), file=sys.stderr)
            raise
        data["copied"] = sorted(copied.get(args.agent, {}))
    data.update(approval=approval, executed=args.apply)
    if args.output == "pretty":
        print_summary(revision, changes, [], {}, dry_run=not args.apply)
        print(f"대상 · {SKILLS_AGENT_LABELS[args.agent]} · {root}")
        for key, label in (("missing", "설치"), ("upgrade", "갱신")):
            if data[key]:
                print(f"- {label} · {', '.join(data[key])}")
        if args.dry_run:
            print_apply_command(args, revision, approval)
    elif args.output == "summary":
        print_summary(revision, changes, [], {}, dry_run=not args.apply)
        print(f"- {scope} · {args.agent} · {root}")
        if args.dry_run:
            print(f"- 계획 지문 · {approval}")
    else:
        print(json.dumps(data, ensure_ascii=False))
    return 0


def main():
    ap = sync_parser()
    if any(flag in sys.argv[1:] for flag in ("--help", "-h")):
        ap.parse_args()
    revision = bootstrap_sync(sys.argv[1:])
    if isinstance(revision, int):
        return revision
    caller_collection = os.environ.pop(HANDOFF_COLLECTION, None)
    from skill_dependencies import AGENTS, closure, read_catalog

    staged_skills = SOURCE_ROOT / "skills"
    args = ap.parse_args()
    if args.revision is not None and not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        ap.error("--revision requires a full SHA-1")
    if args.approve_backend_script or args.decline_backend_draft:
        if args.tigerkit_only and (args.decline_backend_draft or
                backend_updates.tool_id(args.approve_backend_script[0]) != "open-artifacts"):
            ap.error("외부 도구는 해당 도구를 맡은 스킬에서 갱신합니다.")
        if any((args.agent, args.full, args.dry_run, args.force, args.skill, args.installed_root,
                args.apply, args.scope, args.target, args.revision, args.approval)):
            ap.error("a backend decision must be recorded separately from sync")
    elif args.installed_root is not None:
        if not (args.agent and args.skill and args.dry_run) or any(
                (args.full, args.force, args.apply, args.scope, args.target, args.revision, args.approval)):
            ap.error("--agent, --skill and --installed-root require a targeted --dry-run")
    elif args.skill:
        if not args.agent or args.dry_run == args.apply or args.full or args.force:
            ap.error("--skill requires --agent and exactly one of --dry-run or --apply")
        if args.scope == "project" and args.target is None:
            ap.error("--scope project requires an absolute --target")
        if args.apply and not backend_updates.SHA256.fullmatch(args.approval or ""):
            ap.error("--apply requires --approval with the plan SHA-256 printed by --dry-run")
        if args.dry_run and args.approval is not None:
            ap.error("--dry-run does not accept --approval")
    elif args.apply or args.scope or args.target:
        ap.error("--apply, --scope and --target require --skill")
    elif args.approval is not None and (args.dry_run or args.revision is None
                                        or not backend_updates.SHA256.fullmatch(args.approval)):
        ap.error("general --approval requires a plan SHA-256 and --revision without --dry-run")
    elif args.agent and args.full and not args.tigerkit_only:
        ap.error("--full requires all-host sync; use --agent without --full")
    if args.revision is not None and args.revision != revision:
        print(f"tigerkit failed: preview revision {args.revision} differs from current {revision}; preview again",
              file=sys.stderr)
        return 1
    details = args.output == "details"
    pretty = args.output == "pretty"

    if args.approve_backend_script or args.decline_backend_draft:
        kind = "approval" if args.approve_backend_script else "decline"
        try:
            return save_backend_decision(kind, *(args.approve_backend_script or args.decline_backend_draft))
        except (OSError, ValueError) as exc:
            ap.error(str(exc))
    graph = read_catalog(RUNTIME / "install-catalog.json")
    if args.installed_root is not None:
        args.skill = [RENAMED_SKILLS.get(name, name) for name in args.skill]
    if args.skill and set(args.skill) - graph.keys():
        ap.error("--skill must contain TigerKit IDs from the install catalog")
    if args.installed_root is not None:
        target = args.installed_root
        if not target.is_absolute():
            ap.error("--installed-root must be an absolute path")
        try:
            safe(target)
            # New launchers have no sibling skill collection. Accept the host's actual
            # collection, or the exact caller directory for old package entrypoints.
            host_path = Path(AGENTS[args.agent]).parts
            matches = target.parts[-len(host_path):] == host_path or str(target) == caller_collection
            roots = {args.agent: target} if matches and target.is_dir() else {}
            selected = closure(graph, args.skill)
            materialize_packages(selected)
            candidates, unresolved = pending_dependencies({args.agent: selected}, roots,
                                                           staged_skills=staged_skills)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"tigerkit failed: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"pending-install": candidates, "unresolved": unresolved}, ensure_ascii=False))
        return 0
    if args.skill:
        try:
            return selective_sync(args, graph, revision, staged_skills)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            print(f"tigerkit failed: {exc}", file=sys.stderr)
            return 1
    hosts = {args.agent: HOSTS[args.agent]} if args.agent else HOSTS

    def plan():
        lock_path = global_lock_path()
        entries = read_global_lock(lock_path)["skills"]
        requested = graph.keys() if args.tigerkit_only and args.full else None
        selections, changes, tracking = tigerkit_plan(graph, entries, staged_skills, args.force, hosts,
                                                      requested=requested)
        return lock_path, selections, changes, tracking

    def approved_actions(selected):
        hooks, issues = planned_backends(selected)
        extensions = []
        if args.full and not args.tigerkit_only:
            managed_tools = {hook["name"] for hook in hooks}
            for path in sync_extension_paths():
                reason = None
                if duplicate_sync_extension(path, managed_tools):
                    reason = "approved backend already covers this tool"
                elif not eligible_sync_extension(path):
                    reason = "not an owned executable regular file"
                row = {"path": str(path), "run": reason is None, "reason": reason}
                if reason is None:
                    row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                extensions.append(row)
        try:
            routes = route_state(selected)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            routes = {"warning": "위임 설정을 검증할 수 없어 이 미리보기에서 적용하지 않습니다."}
        return {"guidance": {agent: guidance_state(agent) for agent in hosts},
                "hooks": hooks, "issues": issues, "extensions": extensions, "route": routes}

    def planned_backends(selected):
        only = "open-artifacts" if args.tigerkit_only else None
        effective = dependency_hosts(selected, args.agent, staged_skills=staged_skills,
                                     only_skill=backend_updates.BACKENDS[only] if only else None)
        return backend_plan(effective, only=only)

    def plan_approval(planned, actions):
        path, selected, changes, tracking = planned
        evidence = [revision, args.agent, args.force, args.full, args.tigerkit_only,
                    str(path), selected, changes, tracking, actions]
        return hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()

    def verify_approval(planned):
        if args.approval is None:
            return None
        actions = approved_actions(planned[1])
        if plan_approval(planned, actions) != args.approval:
            raise ValueError("동기화 계획이 승인한 미리보기와 다릅니다. 다시 미리보세요.")
        return actions

    if args.dry_run:
        try:
            planned = plan()
            _, selections, changes, _ = planned
            actions = approved_actions(selections)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"tigerkit failed: {exc}", file=sys.stderr)
            return 1
        dry_results = []
        for agent in hosts:
            try:
                detail = guidance(agent, apply=False)
                status = ("skipped" if detail.startswith("skip:") else
                          "warning" if detail.startswith("warning:") else "success")
            except (OSError, ValueError) as exc:
                detail, status = str(exc), "failed"
            dry_results.append({"stage": f"user-guidance:{agent}", "status": status, "detail": detail})
        if details:
            print("선택된 호스트와 TigerKit 스킬:", json.dumps(selections, ensure_ascii=False))
            print("TigerKit revision과 복사 대상:", revision, json.dumps({a: sorted(v) for a, v in changes.items()}))
            for row in dry_results:
                print(row["stage"], row["status"], row["detail"])
            for agent, detail in excluded_guidance(hosts):
                print(f"user-guidance:{agent}", detail)
        routes = actions["route"]
        if routes and not pretty:
            if "warning" in routes:
                print(routes["warning"])
            else:
                print("위임 규칙 적용 후보:", ", ".join(routes["hosts"]))
                for path, digest in routes["profiles"]:
                    print("Codex 프로필", "생성 후보" if digest is None else "갱신 후보", path)
        hooks, issues = actions["hooks"], actions["issues"]
        dry_results.extend({"stage": "backend:" + issue["name"], "status": "warning", "detail": issue["reason"]}
                           for issue in issues)
        if args.tigerkit_only and args.agent:
            root = hosts[args.agent]
            linked = {shared_skill_root(root, path.parent.name) for path in root.glob("tk-*/SKILL.md")}
            owners = [agent for agent, candidate in HOSTS.items() if candidate in linked]
            if owners:
                commands = ", ".join(f"tk-update --agent {agent}" for agent in owners)
                dry_results.append({"stage": "공유 스킬", "status": "warning",
                                    "detail": f"연결된 스킬은 사본을 소유한 호스트에서 갱신합니다. {commands}"})
        pending = {"planned-backend-scripts": hooks, "unresolved": issues}
        if args.tigerkit_only:
            from skill_dependencies import previous_release
            retired = previous_release()["replacements"]
            entries = read_global_lock(planned[0])["skills"]
            pending["pending-retirement"] = [
                {"name": name, "agents": [agent for agent, root in hosts.items()
                                           if (root / name / "SKILL.md").is_file()]}
                for name in sorted(retired.keys() & entries.keys())
                if tigerkit_entry(entries[name]) and any(
                    (root / name / "SKILL.md").is_file() for root in hosts.values())
            ]
        if args.full and not args.tigerkit_only:
            pending["sync-extensions"] = [{key: value for key, value in row.items() if key != "sha256"}
                                          for row in actions["extensions"]]
        print_summary(revision, changes, dry_results,
                      {**pending, "planned-sync-extensions": args.full and not args.tigerkit_only},
                      dry_run=True, pretty=pretty)
        approval = plan_approval(planned, actions)
        failed = any(row["status"] == "failed" for row in dry_results)
        if pretty:
            print("대상 · " + ", ".join(SKILLS_AGENT_LABELS[agent] for agent in hosts))
            for agent, copies in changes.items():
                if copies:
                    print(f"- {SKILLS_AGENT_LABELS[agent]} 스킬 · {', '.join(sorted(copies))}")
            if routes and "warning" in routes:
                print(f"- 확인 필요 · {routes['warning']}")
            elif routes:
                print("- 위임 설정 확인 · " + ", ".join(SKILLS_AGENT_LABELS[agent] for agent in routes["hosts"]))
                for exists, label in ((False, "생성"), (True, "갱신")):
                    profiles = [Path(path).stem for path, digest in routes["profiles"]
                                if (digest is not None) == exists]
                    if profiles:
                        print(f"- Codex 프로필 {label} 후보 · {', '.join(profiles)}")
            if args.tigerkit_only:
                for candidate in pending["pending-retirement"]:
                    print(f"- 폐기 스킬 보관 후보 · {candidate['name']} ({', '.join(candidate['agents'])})")
                print("외부 도구의 갱신 후보는 /tk-update third-party로 요청할 수 있습니다.")
            if not failed:
                print_apply_command(args, revision, approval)
        elif details:
            print(json.dumps({**pending, "revision": revision, "approval": approval}, ensure_ascii=False))
        else:
            print(f"- 계획 지문 · {approval}")
        if args.tigerkit_only and args.output == "summary":
            print("외부 스킬과 실행 도구는 사용할 때 담당 스킬에서 확인합니다.")
        return int(failed)
    approved = None
    if args.approval is not None:
        try:
            approved = verify_approval(plan())
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"tigerkit failed: {exc}", file=sys.stderr)
            return 1
    safe(STATE).mkdir(parents=True, exist_ok=True, mode=0o700)
    history = safe(STATE/"sync-history.jsonl")
    rows = []
    def stage(name, fn):
        try:
            detail = fn()
            status = "skipped" if detail and detail.startswith("skip:") else (
                "warning" if detail and detail.startswith("warning:") else "success")
        except subprocess.TimeoutExpired:
            status, detail = "failed", "제한 시간 안에 동기화 단계를 마치지 못했습니다."
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            status, detail = "failed", str(exc) if not isinstance(exc, subprocess.CalledProcessError) else "exit " + str(exc.returncode)
        row = {"at": datetime.now(timezone.utc).isoformat(), "stage": name, "status": status, "detail": detail or ""}
        rows.append(row)
        with safe(history).open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False)+"\n")
        if details:
            print(name, status, detail or "", flush=True)
        return status
    selections, package_changes = {}, {}

    def reinstall():
        nonlocal selections
        current = plan()
        verify_approval(current)
        lock_path, selected, changes, tracking = current
        preflight = (lambda: verify_approval(plan())) if args.approval is not None else None
        detail = install_tigerkit(revision, staged_skills, lock_path, selected, changes, tracking,
                                  package_changes, preflight=preflight)
        selections = selected
        return detail
    tigerkit_status = stage("tigerkit", reinstall)
    if tigerkit_status == "failed" and args.approval is not None:
        if pretty:
            print_summary(revision, package_changes, rows, {}, pretty=True)
        return 1

    pending = {"pending-add": [], "pending-remove": [], "pending-update": [], "unresolved": []}

    def update_stage():
        entries = read_global_lock(global_lock_path())["skills"]
        entries = {name: entry for name, entry in entries.items()
                   if not (tigerkit_entry(entry) or bootstrap_skill_entry(name, entry))}
        if not entries:
            return "skip: 확인할 외부 스킬 설치 기록이 없습니다"
        installed, listed, issues = installed_global_skills(entries)
        missing, missing_issues = missing_tracked_skills(entries, listed)
        pending.update(check_skill_updates(installed, entries, details=details))
        pending["pending-update"] = [row for row in pending["pending-update"]
                                     if row["source"] != REPO or row["ref"] or row["name"] not in graph]
        pending["pending-install"] = missing
        pending["unresolved"].extend(issues + missing_issues)
        if pending["unresolved"]:
            return "warning: 전역 설치 확인이 필요한 스킬이 있습니다"
        return "전역 설치 기록 확인" if installed else "skip: 갱신할 전역 설치본이 없습니다"

    if args.full and not args.tigerkit_only:
        if tigerkit_status == "failed":
            stage("skills-update", lambda: "skip: TigerKit 설치 검증 실패로 갱신 후보를 계산하지 않았어요")
        else:
            stage("skills-update", update_stage if shutil.which("skills")
                  else lambda: "skip: 설치된 Skills CLI가 없어 외부 스킬의 갱신 후보를 확인하지 못했어요")
    def apply_guidance(agent):
        if tigerkit_status == "failed":
            return "skip: TigerKit package verification failed"
        if approved is not None and guidance_state(agent) != approved["guidance"][agent]:
            raise ValueError("승인한 사용자 지침 대상이 변경되었습니다. 다시 미리보세요.")
        return guidance(agent, expected=approved["guidance"][agent]) if approved is not None else guidance(agent)

    guidance_status = {agent: stage("user-guidance:" + agent, lambda agent=agent: apply_guidance(agent))
                       for agent in hosts}
    for agent, detail in excluded_guidance(hosts):
        stage("user-guidance:" + agent, lambda: detail)
    route_hosts = [agent for agent, ids in selections.items() if "tk-route" in ids]

    def apply_route(action):
        if os.name == "nt":
            return "skip: Windows에서는 기존 위임 규칙과 Codex 프로필을 사용합니다."
        if not route_hosts:
            return "skip: no verified tk-route selection"
        if approved is not None:
            expected = approved["route"]
            if expected and "warning" in expected:
                return "warning: " + expected["warning"]
            if route_state(selections) != expected:
                raise ValueError("승인한 위임 규칙 또는 Codex 프로필 상태가 바뀌었습니다. 다시 미리보세요.")
        return action()

    stage("route-mode", lambda: apply_route(
        lambda: route([agent for agent in route_hosts if guidance_status[agent] == "success"])))
    stage("route-mode:codex-profiles", lambda: apply_route(
        lambda: codex_profiles("codex" in route_hosts and guidance_status.get("codex") == "success",
                              expected=approved["route"] if approved is not None else None)))
    if approved is not None:
        hooks, hook_issues = approved["hooks"], approved["issues"]
    else:
        hooks, hook_issues = planned_backends(selections)
    managed_tools = {hook["name"] for hook in hooks}
    for hook in hooks:
        stage("backend:" + hook["name"], lambda hook=hook: backend_updates.execute(hook, cwd=HOME, details=details))
    for issue in hook_issues:
        stage("backend:" + issue["name"], lambda issue=issue: "warning: " + issue["reason"])
    if args.full and not args.tigerkit_only and approved is not None:
        for row in approved["extensions"]:
            path = Path(row["path"])
            if row["run"]:
                stage("user:" + path.name,
                      lambda: run_sync_extension(path, details=details, expected=row["sha256"]))
            else:
                stage("user:" + path.name, lambda: "skip: " + row["reason"])
    elif args.full and not args.tigerkit_only:
        for path in sync_extension_paths():
            if duplicate_sync_extension(path, managed_tools):
                stage("user:" + path.name, lambda: "skip: 승인된 backends.d 스크립트로 처리했습니다.")
            else:
                stage("user:" + path.name, lambda path=path: run_sync_extension(path, details=details))
    pending["unresolved"].extend(hook_issues)
    print_summary(revision, package_changes, rows, pending)
    if pretty and args.tigerkit_only:
        print("외부 도구의 갱신 후보는 /tk-update third-party로 요청할 수 있습니다.")
    if details:
        counts = {status: sum(row["status"] == status for row in rows)
                  for status in ("success", "failed", "skipped", "warning")}
        print(json.dumps({"revision": revision, **counts, **pending}, ensure_ascii=False))
    return int(any(r["status"]=="failed" for r in rows))

if __name__ == "__main__":
    sys.exit(main())
