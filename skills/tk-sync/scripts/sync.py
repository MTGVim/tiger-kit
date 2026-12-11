#!/usr/bin/env python3
"""Global synchronization and execution of explicitly approved backend hooks."""
import argparse
from functools import lru_cache
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib import request

import backend_updates

HOME = Path.home()
ROOT = Path(__file__).absolute().parent.parent
STATE = HOME / ".config" / "tiger-kit"
REPO = "MTGVim/tiger-kit"
SOURCE_URL = "https://github.com/" + REPO + ".git"
HANDOFF_REVISION = "TIGERKIT_SYNC_HANDOFF_REVISION"
HANDOFF_COLLECTION = "TIGERKIT_SYNC_HANDOFF_COLLECTION"
HOSTS = {"claude-code": HOME/".claude/skills", "codex": HOME/".agents/skills",
         "hermes-agent": HOME/".hermes/skills"}
SKILLS_AGENT_LABELS = {"claude-code": "Claude Code", "codex": "Codex", "hermes-agent": "Hermes Agent"}
RETIRED_DOCTOR = "tk-doctor"
PRODUCTION_SOURCES = {"jimliu/baoyu-skills", "kaomei/stickman-video-director"}

def safe(p):
    for q in (p, *p.parents):
        if q.is_symlink() or (q.exists() and q.stat().st_uid != os.getuid() and q == p):
            raise ValueError("unsafe path: " + str(p))
    return p

def run(argv, capture=False):
    return subprocess.run([str(x) for x in argv], cwd=HOME, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.DEVNULL if capture else None, check=True).stdout


def git_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0"})
    return env


def checkout_revision(root, env):
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
                            cwd=HOME, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
    revision = result.stdout.strip()
    if result.returncode or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("could not verify the staged Git revision")
    return revision


def invoked_from_staging():
    source = ROOT.parent.parent
    staging = source.parent
    return (ROOT.parent.name == "skills" and ROOT.name == "tk-sync"
            and source.name == "source" and staging.name.startswith("tk-sync-sync-")
            and staging.parent.resolve() == Path(tempfile.gettempdir()).resolve())


def is_staged_source(revision):
    try:
        if not revision or not re.fullmatch(r"[0-9a-f]{40}", revision):
            return False
        source = safe(ROOT.parent.parent)
        staging = safe(source.parent)
        if staging.stat().st_mode & 0o077 or not safe(Path(__file__).absolute()).is_file():
            return False
        env = git_environment()
        if checkout_revision(ROOT, env) != revision:
            return False
        upstream = subprocess.run(["git", "ls-remote", SOURCE_URL, "HEAD"], cwd=HOME, env=env,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True, timeout=30)
        upstream_revision = upstream.stdout.split(maxsplit=1)[0] if upstream.stdout else ""
        if (upstream.returncode or not re.fullmatch(r"[0-9a-f]{40}", upstream_revision)
                or upstream_revision != revision):
            return False
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-v"], cwd=HOME,
                                 env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, timeout=15)
        if tracked.returncode or any(not line.startswith("H ") for line in tracked.stdout.splitlines()):
            return False
        changes = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(ROOT),
                                  "status", "--porcelain",
                                  "--untracked-files=all", "--ignored=matching"], cwd=HOME, env=env,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, timeout=15)
        return changes.returncode == 0 and not changes.stdout
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        return False


def bootstrap_sync(argv):
    handed_revision = os.environ.pop(HANDOFF_REVISION, None)
    if invoked_from_staging():
        if is_staged_source(handed_revision):
            return handed_revision
        sha = handed_revision if re.fullmatch(r"[0-9a-f]{40}", handed_revision or "") else "unknown"
        print(f"sync bootstrap failed at staged handoff verification (SHA {sha}); current installation unchanged",
              file=sys.stderr)
        return 1

    temporary = None
    status = 1
    stage = "temporary source staging"
    revision = None
    try:
        temporary = tempfile.TemporaryDirectory(prefix="tk-sync-sync-")
        source = Path(temporary.name).resolve(strict=True) / "source"
        cloned = subprocess.run(
            ["git", "clone", "--quiet", "--depth", "1", "--no-tags", SOURCE_URL, str(source)],
            cwd=HOME, env=git_environment(), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=180,
        )
        if cloned.returncode:
            detail = (cloned.stderr or cloned.stdout).strip().splitlines()
            raise ValueError(detail[-1][:300] if detail else f"git clone exited {cloned.returncode}")
        stage = "staged revision verification"
        revision = checkout_revision(source, git_environment())
        entry = source / "skills/tk-sync/scripts/sync.py"
        if (entry.is_symlink() or not entry.is_file()
                or not entry.resolve(strict=True).is_relative_to(source.resolve(strict=True))):
            raise ValueError("staged tk-sync entry is missing or unsafe")
        child_env = os.environ.copy()
        child_env[HANDOFF_REVISION] = revision
        child_env[HANDOFF_COLLECTION] = str(ROOT.parent)
        stage = f"handoff to revision {revision}"
        print(f"sync handoff revision {revision}", file=sys.stderr, flush=True)
        child = subprocess.run([sys.executable, "-B", str(entry), *argv], cwd=HOME, env=child_env)
        status = child.returncode if child.returncode >= 0 else 128 - child.returncode
    except subprocess.TimeoutExpired:
        print(f"sync bootstrap failed at {stage}: operation timed out; current installation unchanged; retry after resolving access", file=sys.stderr)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"sync bootstrap failed at {stage}: {exc}; current installation unchanged; retry after resolving the cause", file=sys.stderr)
    finally:
        if temporary is not None:
            try:
                temporary.cleanup()
            except OSError as exc:
                print(f"sync bootstrap warning: temporary source cleanup failed ({exc})", file=sys.stderr)
    return status


def cua_daemon_status(driver):
    try:
        result = subprocess.run([driver, "status"], cwd=HOME, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return None
    lines = result.stdout.strip().splitlines()
    if not lines:
        return None
    first = lines[0]
    if result.returncode == 0 and first == "Cua Driver daemon is running":
        if any(line.strip().startswith("tool calls: waiting for permissions") for line in lines[1:]):
            return "permissions-pending"
        return "running"
    if result.returncode != 1:
        return None
    return {
        "Cua Driver daemon is not running": "stopped",
        "Cua Driver daemon is starting": "starting",
        "Cua Driver daemon endpoint exists but is not reachable": "unreachable",
        "Cua Driver daemon endpoint exists but is not answering": "unreachable",
    }.get(first)


def cua_cli_version(driver):
    try:
        version = subprocess.run([driver, "--version"], cwd=HOME, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    return version if re.fullmatch(r"cua-driver [0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?", version) else None


def check_cua_driver():
    driver = shutil.which("cua-driver")
    if not driver:
        return "skip: cua-driver 미설치. pending-install을 확인하세요."
    version = cua_cli_version(driver)
    status = cua_daemon_status(driver)
    state = {
        "running": "데몬 실행 중",
        "permissions-pending": "데몬 실행 중, 권한 대기",
        "stopped": "데몬 정지",
        "starting": "데몬 시작 중",
        "unreachable": "데몬 응답 없음",
    }.get(status, "데몬 상태 확인 불가")
    detail = f"설치된 CLI {version or '버전 확인 불가'}, {state}, 앱 검증 준비 미확인"
    if status in {"running", "stopped"} and version:
        return detail
    return (f"warning: {detail}. 앱 검증이 필요하면 기존 시작 옵션과 권한을 확인한 뒤 "
            "cua-driver status로 다시 확인하세요.")


def pending_dependencies(selections, roots, *, staged_skills=None, artifact_hosts=None, detected=None):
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
        hosts = open_artifacts_hosts(selections) if artifact_hosts is None else artifact_hosts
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
            elif runtime["status"] == "verified" and detected is not None:
                runtime_env = runtime.get("runtime_env")
                location = os.environ.get(runtime_env) if isinstance(runtime_env, str) else None
                if location and Path(location).is_absolute():
                    detected["earshot"] = {"path": location, "method": "venv",
                                           "version": runtime.get("revision") or runtime.get("archive_sha256")}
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
        if model["status"] == "verified" and detected is not None:
            location = model.get("lab_root") if name == "ace-step" else model.get("model_dir")
            if isinstance(location, str) and Path(location).is_absolute():
                detected[name] = {"path": location, "method": "lab" if name == "ace-step" else "model-cache",
                                  "version": model.get("model_revision") or model.get("revision")}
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


def guidance(agent, *, apply=True):
    mode = "--apply" if apply else "--check"
    result = subprocess.run(
        [sys.executable, ROOT / "scripts/install_user_guidance.py", mode, "--agent", agent],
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

def excluded_guidance(selected, caller_collection):
    from install_user_guidance import HOST_CONFIG

    config = {**HOST_CONFIG, "hermes-agent": ("HERMES_HOME", ".hermes")}
    for agent, (variable, default) in config.items():
        if agent in selected or not Path(os.environ.get(variable) or HOME / default).is_dir():
            continue
        collection = Path(caller_collection) if caller_collection else HOSTS["codex"]
        helper = collection / "tk-sync/scripts/install_user_guidance.py"
        location = shlex.quote(str(helper)) if helper.is_file() else '"<설치된-tk-sync>/scripts/install_user_guidance.py"'
        yield agent, f"skip: --agent 범위 밖. 별도 적용·확인: python3 -B {location} --apply --agent {agent}"


def run_sync_extension(path, *, details=True):
    if path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK) or path.stat().st_uid != os.getuid():
        return "skip: not an owned executable regular file"
    result = subprocess.run([safe(path)], cwd=HOME, text=True, stdout=subprocess.PIPE, errors="replace")
    if details and result.stdout:
        print(result.stdout, end="", flush=True)
    result.check_returncode()
    if result.stdout.startswith("skip:"):
        return "skip: sync.d step reported no work"
    return "completed"


def route_helper():
    return ROOT.parent/"tk-route/scripts/route_mode.py"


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


def codex_profiles(selected):
    if not selected:
        return "skip: Codex is outside the TigerKit sync selection"
    helper = route_helper()
    if not helper.is_file():
        return "skip: tk-route is not installed"
    safe(helper)
    try:
        detail = run([sys.executable, helper, "codex-profiles", "--apply", "--create-missing"], True).strip()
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


def missing_tracked_skills(entries, listed, selections):
    production_hosts = [host for host, ids in selections.items() if {"tk-video", "tk-image-gen"} & set(ids)]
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
                and (source == REPO or (production_hosts and source.lower() in PRODUCTION_SOURCES))):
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


def safe_tigerkit_entry(name, entry):
    return (tigerkit_entry(entry) and entry.get("skillName") in (None, name)
            and (entry.get("ref") is None or isinstance(entry["ref"], str))
            and entry.get("skillPath") in (None, f"skills/{name}/SKILL.md")
            and entry.get("sourceUrl") in (None, SOURCE_URL, SOURCE_URL.removesuffix(".git")))


def shared_skill_root(root, name):
    link = root / name
    if not link.is_symlink():
        return None
    destination = Path(os.path.abspath(root / link.readlink()))
    for other in HOSTS.values():
        if other != root and destination == other / name and destination.is_dir():
            safe(root)
            safe(destination)
            try:
                if link.resolve(strict=True) == destination:
                    return other
            except (OSError, RuntimeError):
                return None
    return None


def dependency_hosts(selections, scope=None, *, staged_skills=None):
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
            if host_root.is_symlink():
                target = Path(os.path.abspath(host_root.parent / host_root.readlink()))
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
                for skill in sorted({skill for skill, _ in backend_updates.BACKENDS.values()}):
                    if skill in selected:
                        continue
                    owner_root = directory_owner or shared_skill_root(host_root, skill)
                    source = staged_skills / skill
                    if owner_root and source.is_dir() and (owner_root / skill).is_dir() and fingerprint(
                        owner_root / skill, ignore_python_cache=True
                    ) == fingerprint(source):
                        selected.add(skill)
        except (OSError, RuntimeError, ValueError):
            continue
        if selected:
            effective[host] = sorted(selected)
    return effective


def open_artifacts_hosts(selections):
    return [host for host, ids in selections.items() if "tk-artifacts" in ids]


def tigerkit_plan(graph, entries, staged_skills, force, hosts=None):
    from skill_dependencies import closure, fingerprint, git_tree_hash, previous_release, release_records, safe_path

    # Only this retired entry point unambiguously selects the new route capability.
    legacy = {"tk-route-mode": "tk-route"}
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

    hosts = HOSTS if hosts is None else hosts
    outside = {agent: root for agent, root in HOSTS.items() if agent not in hosts}
    selections, changes, tracking = {}, {}, {}
    shared_dependencies = []
    for agent, root in hosts.items():
        if not root.is_dir() or root.is_symlink():
            continue
        safe_path(root, safe(root))
        selected = set()
        for path in sorted(root.glob("tk-*/SKILL.md")):
            name = path.parent.name
            if (name not in graph and name not in legacy) or shared_skill_root(root, name):
                continue
            entry = entries.get(name)
            if tigerkit_entry(entry) and not entry.get("ref"):
                if not safe_tigerkit_entry(name, entry):
                    raise ValueError(f"{agent}/{name}: the TigerKit lock identity is ambiguous; preserve the copy")
                if name in legacy and not matches_release(name, observed(root, name)):
                    raise ValueError(f"{agent}/{name}: legacy copy differs from trusted versions; preserve it")
                selected.add(legacy.get(name, name))
            elif entry is None and not path.is_symlink() and not path.parent.is_symlink():
                head = path.read_text(encoding="utf-8").split("---", 2)
                if len(head) == 3 and re.search(r"(?m)^\s+origin:\s*tigerkit\s*$", head[1]):
                    digest = observed(root, name)
                    if not matches_release(name, digest) and (name not in graph or digest != fingerprint(staged_skills / name)):
                        raise ValueError(f"{agent}/{name}: untracked copy differs from trusted versions; preserve it")
                    selected.add(legacy.get(name, name))
        if not selected:
            continue
        override = {"claude-code": "CLAUDE_CONFIG_DIR", "hermes-agent": "HERMES_HOME"}.get(agent)
        if override and os.environ.get(override) and Path(os.environ[override]) != root.parent:
            raise ValueError(f"{agent}: {override} changes the global collection; reconcile the host separately")
        expected = closure(graph, selected)
        selections[agent] = expected
        changes[agent] = {}
        sibling_names = {path.name.casefold() for path in root.iterdir() if path.name not in graph}
        for name in expected:
            entry = entries.get(name)
            if names.get(name.casefold(), name) != name or name.casefold() in sibling_names:
                raise ValueError(f"{agent}/{name}: case collision; preserve the existing package and lock")
            after = fingerprint(staged_skills / name)
            if name in entries and not safe_tigerkit_entry(name, entry):
                raise ValueError(f"{agent}/{name}: the global lock names a different source or package; preserve it")
            shared = shared_skill_root(root, name)
            if shared is not None:
                shared_dependencies.append((agent, shared, name, after))
                continue
            before = observed(root, name)
            tracking[name] = entry
            if entry and entry.get("ref"):
                if before != after:
                    raise ValueError(f"{agent}/{name}: a required copy is pinned; confirm the compatible installation separately")
                continue
            if before != after:
                if before is not None and not (matches_release(name, before) or (
                        entry and lock_tree_hash(entry) == git_tree_hash(root / name, ignore_python_cache=True))):
                    raise ValueError(f"{agent}/{name}: installed copy differs from trusted versions; preserve it")
            if outside and entry and entry.get("skillFolderHash"):
                for other_host, other_root in outside.items():
                    other = other_root / name
                    if other.is_symlink() or not other.is_dir():
                        continue
                    other_digest = observed(other_root, name)
                    if (other_digest != after and not matches_release(name, other_digest)
                            and git_tree_hash(other, ignore_python_cache=True) == lock_tree_hash(entry)):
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
        finally:
            temporary.unlink(missing_ok=True)


def replace_tigerkit_copy(source, target, before, after):
    from skill_dependencies import fingerprint, safe_path

    safe_path(target.parent, target)
    staging = Path(tempfile.mkdtemp(prefix=".tigerkit-sync-", dir=target.parent.parent))
    backup = staging / "previous"
    try:
        prepared = staging / "new"
        shutil.copytree(source, prepared, symlinks=True)
        if fingerprint(prepared) != after:
            raise ValueError(f"{source}: staged package changed")
        safe_path(target.parent, target)
        if (fingerprint(target, ignore_python_cache=True) if target.exists() else None) != before:
            raise ValueError(f"{target}: installed package changed after preflight")
        if before is not None:
            target.rename(backup)
        try:
            if before is not None and fingerprint(backup, ignore_python_cache=True) != before:
                raise ValueError(f"{target}: previous copy changed during replacement")
            if target.exists() or target.is_symlink():
                raise ValueError(f"{target}: installation path reappeared during replacement")
            prepared.rename(target)
        except BaseException:
            if backup.exists() and not target.exists() and not target.is_symlink():
                backup.rename(target)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    finally:
        if backup.exists():
            print(f"{target}: previous copy retained at {backup}", file=sys.stderr)
        else:
            shutil.rmtree(staging)


def install_tigerkit(revision, staged_skills, lock_path, selections, changes, tracking, copied):
    from skill_dependencies import check_installed, git_command

    if not selections:
        return "skip: no existing global TigerKit collection"
    stamp = safe(STATE / "last-success.json")
    success = {"sha": revision, "hosts": selections}
    trees = {}
    for line in git_command(staged_skills.parent, "ls-tree", f"{revision}:skills").splitlines():
        info, name = line.split("\t", 1)
        _, kind, digest = info.split()
        if kind == "tree":
            trees[name] = digest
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

    def verify_lock(lock):
        entries = {name.casefold(): (name, entry) for name, entry in lock["skills"].items()}
        for name, previous in tracking.items():
            if entries.get(name.casefold()) != ((name, previous) if previous is not None else None):
                raise ValueError(f"{name}: the global Skills lock changed during sync; retry")

    # Hold the Vercel Skills companion lock across package and metadata writes.
    safe(lock_path.parent).mkdir(parents=True, exist_ok=True)
    mutex = lock_path.with_name(lock_path.name + ".lock")
    with mutex.open("x") as handle:
        try:
            verify_lock(read_global_lock(lock_path))
            for agent, copies in changes.items():
                for name, (before, after) in sorted(copies.items(), key=lambda item: item[1][0] is not None):
                    replace_tigerkit_copy(staged_skills / name, HOSTS[agent] / name, before, after)
                    copied.setdefault(agent, {})[name] = (before, after)
            for agent, selected in selections.items():
                root = HOSTS[agent]
                check_installed(root, selected, staged_skills.parent, python_syntax=True,
                                package_root=lambda name: shared_skill_root(root, name) or root,
                                ignore_python_cache=True)
            lock = read_global_lock(lock_path)
            verify_lock(lock)
            if updates:
                lock["skills"].update(updates)
                lock.setdefault("version", 3)
                atomic_json(lock_path, lock)
            try:
                prior_success = json.loads(stamp.read_text(encoding="utf-8")) if stamp.is_file() else None
            except json.JSONDecodeError:
                prior_success = None
            if prior_success == success and not any(changes.values()):
                return "skip: staged TigerKit revision and verified selection unchanged"
            atomic_json(stamp, success)
        finally:
            if not mutex.is_symlink() and mutex.exists() and os.path.samestat(os.fstat(handle.fileno()), mutex.stat()):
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


def public_version(value):
    if isinstance(value, str) and re.fullmatch(r"v?[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}(?:[-+][a-zA-Z0-9.+-]{1,32})?", value):
        return value
    return None


def open_artifacts_version(cli):
    if cli is None:
        raise ValueError("PATH에 open-artifacts가 없어요. 호스트의 공식 Open Artifacts 설치 경로를 확인하세요.")
    try:
        result = subprocess.run([cli, "--version"], cwd=HOME, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("open-artifacts --version이 5초 안에 끝나지 않았어요. CLI 실행 환경을 확인하세요.") from exc
    except OSError as exc:
        raise ValueError("open-artifacts를 실행할 수 없어요. PATH의 CLI와 Node.js 설치를 확인하세요.") from exc
    if result.returncode:
        raise ValueError(f"open-artifacts --version 종료 코드 {result.returncode}. CLI와 Node.js 설치를 확인하세요.")
    version = public_version(result.stdout.decode("ascii", errors="replace").strip())
    if version is None:
        raise ValueError("open-artifacts --version 출력에서 버전을 확인할 수 없어요. PATH의 CLI를 확인하세요.")
    return version


def open_artifacts_daemon_check(cli, cli_version, versions=None):
    try:
        result = subprocess.run([cli, "daemon", "status"], cwd=HOME,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("데몬 상태 조회 오류. open-artifacts daemon status를 확인하세요.") from exc
    if result.returncode:
        raise ValueError(f"데몬 상태 조회 오류 (종료 코드 {result.returncode}).")
    try:
        status = json.loads(result.stdout)
    except (ValueError, RecursionError) as exc:
        raise ValueError("데몬 상태 조회 오류. JSON 응답을 읽을 수 없어요.") from exc
    if not isinstance(status, dict) or type(status.get("running")) is not bool:
        raise ValueError("데몬 상태 조회 오류. 응답에서 running 값을 확인할 수 없어요.")
    version = public_version(status.get("version"))
    next_version = None
    try:
        runtime = subprocess.run([cli, "runtime", "status", "--json"], cwd=HOME,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=5, check=True)
        selected = json.loads(runtime.stdout).get("selected")
        if isinstance(selected, dict):
            next_version = public_version(selected.get("version"))
    except (OSError, ValueError, AttributeError, RecursionError, subprocess.SubprocessError):
        pass
    if versions is not None:
        versions.update(daemon=version if status["running"] else None, selected=next_version)
    if not status["running"]:
        return f"데몬 정지, CLI {cli_version}, 다음 시작 {next_version or '미확인'}. 산출물 등록 시 시작합니다."
    activity = []
    for key, label in (("sessions", "등록 세션"), ("adapters", "연결 어댑터")):
        entries = status.get(key)
        if isinstance(entries, list):
            activity.append(f"{label} {len(entries)}개")
    availability = "".join(f", {item}" for item in activity)
    if version is None:
        return f"warning: 데몬이 실행 중이지만 버전을 확인할 수 없습니다{availability}"
    return f"데몬 {version} 실행 중, CLI {cli_version}, 다음 시작 {next_version or '미확인'}{availability}"


def open_artifacts_cli_update(cli, current, *, compare_unmanaged=False, installation=None):
    package = "@openartifactsai/cli"
    npm = shutil.which("npm")
    if not npm:
        return None, "PATH에서 npm을 찾지 못해 조회를 건너뛰었습니다."

    def query(*args):
        try:
            return subprocess.run([npm, *args], cwd=HOME, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, timeout=8, check=True).stdout.strip()
        except subprocess.TimeoutExpired:
            raise ValueError(f'npm {args[0]} 명령이 8초 안에 응답하지 않았습니다.') from None
        except subprocess.CalledProcessError as exc:
            raise ValueError(f'npm {args[0]} 명령이 종료 코드 {exc.returncode}를 반환했습니다.') from None
        except UnicodeDecodeError:
            raise ValueError(f'npm {args[0]} 명령의 출력을 텍스트로 읽을 수 없었습니다.') from None
        except OSError:
            raise ValueError(f'npm {args[0]} 명령을 실행할 수 없었습니다.') from None

    root = Path(query("root", "-g"))
    if not root.is_absolute():
        raise ValueError("npm이 전역 설치 위치를 절대 경로로 반환하지 않았습니다.")
    installed_cli = Path(cli).resolve()
    manifest_path = root / package / "package.json"
    current = current.removeprefix("v")
    method = "npm-global"
    if installed_cli != (manifest_path.parent / "scripts/open-artifacts.mjs").resolve():
        if not compare_unmanaged:
            return None, "실행 중인 CLI가 전역 npm 패키지의 실행 파일과 달라 조회를 건너뛰었습니다."
        candidate = installed_cli.parents[1] / "package.json" if len(installed_cli.parents) > 1 else None
        method = "custom-or-bundled"
        if (candidate and candidate.parent.name == "cli" and candidate.parent.parent.name == "@openartifactsai"
                and installed_cli == candidate.parent / "scripts/open-artifacts.mjs"):
            manifest_path = candidate
            method = "npm-prefix"
    if method != "custom-or-bundled":
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            raise ValueError("설치된 npm 패키지의 정보를 읽을 수 없었습니다.") from None
        if not isinstance(manifest, dict):
            raise ValueError("설치된 npm 패키지 정보가 JSON 객체 형식이 아니었습니다.")
        if manifest.get("name") != package or manifest.get("version") != current:
            return None, "npm 패키지의 이름이나 버전이 실행 파일과 달라 출처를 확인하지 못했습니다."
    if installation is not None:
        installation["method"] = method
        if method != "custom-or-bundled":
            installation["npm_root"] = str(manifest_path.parents[2])
    response = query("view", package, "dist-tags.latest", "--json", "--fetch-retries=0")
    try:
        latest = json.loads(response)
    except (ValueError, RecursionError):
        raise ValueError("npm이 최신 버전을 JSON으로 반환하지 않았습니다.") from None
    if isinstance(latest, list) and len(latest) == 1:
        latest = latest[0]
    stable = r"[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}"
    if not isinstance(latest, str) or not re.fullmatch(stable, latest):
        raise ValueError("npm 응답에서 최신 안정판 버전 하나를 확인할 수 없었습니다.")
    installed_release = tuple(map(int, re.split(r"[-+]", current, maxsplit=1)[0].split(".")))
    if installed_release >= tuple(map(int, latest.split("."))):
        return None, f"설치 버전 {current}입니다. npm에 더 새 안정판이 없습니다."
    return {"package": package, "current": current, "latest": latest, "cli": cli,
            "npm": npm, "method": method,
            "npm_root": str(manifest_path.parents[2]) if method != "custom-or-bundled" else None}, ""


def open_artifacts_agents(cli, version, hosts, plugins=None):
    release = tuple(map(int, re.match(r"v?(\d+)\.(\d+)\.(\d+)", version).groups()))
    if release < (0, 25, 1):
        return "skip: 이 CLI 버전의 agents list JSON 계약 미지원"
    try:
        result = subprocess.run([cli, "agents", "list", "--json"], cwd=HOME, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5, check=True)
        rows = json.loads(result.stdout)["apps"]
        if not isinstance(rows, list):
            raise ValueError
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
        raise ValueError("agents list 조회 실패 또는 JSON 응답 오류") from None

    states = {"absent", "current", "outdated", "newer", "legacy", "broken", "dev"}
    known_sources = {"managed", "directory", "git", "npm", "copy"}
    details, sources = [], set()
    warning = False
    for host in hosts:
        app_id = "hermes" if host == "hermes-agent" else host
        matches = [row for row in rows if isinstance(row, dict) and row.get("id") == app_id]
        plugin = matches[0].get("plugin") if len(matches) == 1 else None
        if not isinstance(plugin, dict):
            warning = True
            details.append(f"{host}: 플러그인 정보 미확인")
            continue
        state, source = plugin.get("state"), plugin.get("source")
        state = state if isinstance(state, str) and state in states else "미확인"
        source = source if isinstance(source, str) and source in known_sources and state != "absent" else None
        if source is not None:
            sources.add(source)
        plugin_version = public_version(plugin.get("version"))
        if plugins is not None:
            plugins[host] = {"version": plugin_version, "state": state, "source": source}
        fields = [state]
        version_required = state in {"current", "outdated", "newer"}
        if plugin_version:
            fields.append(plugin_version)
        elif version_required:
            fields.append("버전 미확인")
            warning = True
        if state != "absent":
            fields.append(f"출처 {source or '미확인'}")
        warning |= state not in {"current", "absent", "newer"} or (state != "absent" and not source)
        if state == "absent":
            fields.append("공식 호스트 설치: https://open-artifacts.ai/install/")
        if state == "outdated" and isinstance(matches[0].get("actions"), list) and "update" in matches[0]["actions"]:
            fields.append(f"일반 터미널에서 open-artifacts agents update {app_id}")
        details.append(f"{host}: " + ", ".join(fields))
    if len(sources) > 1:
        details.append("확인된 플러그인 출처가 서로 다름")
        warning = True
    return ("warning: " if warning else "") + " / ".join(details)


def open_artifacts_comparison(cli_version, runtime, plugins):
    selected = runtime.get("selected")
    daemon = runtime.get("daemon")
    known = [v for v in (selected, daemon, *(row["version"] for row in plugins.values())) if v]
    if not known:
        return "skip: CLI와 비교할 데몬 또는 플러그인 버전을 확인하지 못했습니다."
    if all(v.removeprefix("v") == cli_version.removeprefix("v") for v in known):
        return "skip: 확인한 Open Artifacts 구성 요소의 버전이 같습니다."
    details = ", ".join(f"{host} {row['version'] or '미확인'}" for host, row in plugins.items())
    runtime_label = f"데몬 {daemon or '정지 또는 미확인'}"
    if selected:
        runtime_label += f" (선택 런타임 {selected})"
    return (f"warning: {runtime_label} · CLI {cli_version} · 플러그인 {details or '미확인'}"
            " (agents list의 플러그인 상태는 CLI 기준)")


def optional_inventory(argv, *keys, identity):
    if shutil.which(argv[0]) is None:
        raise ValueError("도구 미설치 또는 PATH에서 조회 불가")
    try:
        result = subprocess.run(argv, cwd=HOME, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=5, check=True)
        data = json.loads(result.stdout)
        if argv[0] == "orca" and data["ok"] is not True:
            raise ValueError
        for key in keys:
            data = data[key]
        if not isinstance(data, list) or any(
            not isinstance(row, dict) or not isinstance(row.get(identity), str) for row in data
        ):
            raise ValueError
        return data
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
        raise ValueError("호스트 명령 미지원 또는 조회 실패") from None


def optional_component(argv, keys, identity, matches, describe, absent):
    try:
        rows = optional_inventory(argv, *keys, identity=identity)
        found = [row for row in rows if matches(row)]
        if len(found) > 1:
            return "동일 식별자 중복, 상태 조회 불가"
        return describe(found[0]) if found else absent
    except ValueError as exc:
        return str(exc)


def claude_open_artifacts_inventory():
    rows = optional_inventory(["claude", "plugin", "list", "--json"], identity="id")
    matches = [item for item in rows if item["id"] == "open-artifacts@open-artifacts" and item.get("scope") == "user"]
    if not matches:
        return {"state": "absent", "version": None, "source": "claude-marketplace"}
    if len(matches) != 1:
        raise ValueError("Claude Code의 사용자 범위 Open Artifacts 설치 기록이 여러 개 있습니다.")
    plugin = matches[0]
    location = plugin.get("installPath")
    if not isinstance(location, str) or not Path(location).is_absolute() or not Path(location).is_dir():
        raise ValueError("Claude Code의 Open Artifacts 설치 경로를 확인하지 못했습니다.")
    return {"state": "installed" if plugin.get("enabled") is True else "disabled",
            "version": public_version(plugin.get("version")), "source": "claude-marketplace", "path": location}


def mcp_configuration(row):
    enabled = row.get("enabled")
    if enabled is False:
        return "등록됨, 비활성"
    if enabled is True:
        return "등록됨, 설정에서 활성, 실제 연결 근거 없음"
    return "등록됨, 활성 및 실제 연결 조회 불가"


def component_version(row):
    return "버전 " + (public_version(row.get("version")) or "조회 불가")


def codex_plugin(row):
    enabled = row.get("enabled")
    state = {True: "활성", False: "비활성"}.get(enabled, "조회 불가") if type(enabled) is bool else "조회 불가"
    return f"설치됨, 설정 {state}, {component_version(row)}"


def codex_bundle(row, filename, key, required):
    version = public_version(row.get("version"))
    if version is None:
        return "설치본 선언 조회 불가"
    codex_home = Path(os.environ.get("CODEX_HOME") or HOME / ".codex").expanduser()
    path = codex_home / "plugins/cache/open-artifacts/open-artifacts" / version / filename
    try:
        entries = json.loads(safe(path).read_text(encoding="utf-8"))[key]
        if not isinstance(entries, dict):
            raise ValueError
    except FileNotFoundError:
        return "설치본 선언 파일 없음"
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return "설치본 선언 조회 불가"
    if not required.issubset(entries):
        return "설치본에서 공식 선언 미확인"
    if row.get("enabled") is False:
        return f"설치본에 선언됨 ({version}), 플러그인 비활성"
    return f"설치본에 선언됨 ({version}), 실제 활성 또는 연결 근거 없음"


def orca_plugin(row):
    states = {"running": "실행 중", "idle": "대기 중", "pending": "승인 대기",
              "disabled": "비활성", "errored": "오류", "invalid": "유효하지 않음"}
    status = row.get("status")
    state = states.get(status, "조회 불가") if isinstance(status, str) else "조회 불가"
    return f"설치됨, {state}, {component_version(row)}"


def integration_result(detail):
    if any(reason in detail for reason in ("조회 실패", "PATH에서 조회 불가", "동일 식별자 중복")):
        return "warning: " + detail
    return detail


def open_artifacts_integrations(host):
    if host in ("codex", "orca") and shutil.which(host) is None:
        return f"warning: {host} CLI를 PATH에서 찾지 못해 플러그인과 MCP 목록 조회를 건너뛰었습니다."
    if host == "codex":
        bundle = []

        def describe(row):
            bundle.extend([
                codex_bundle(row, "hooks/hooks.json", "hooks", {"SessionStart", "UserPromptSubmit", "Stop"}),
                codex_bundle(row, "mcp.json", "mcpServers", {"open-artifacts"}),
            ])
            return codex_plugin(row)

        plugin = optional_component(
            ["codex", "plugin", "list", "--marketplace", "open-artifacts", "--json"],
            ("installed",), "pluginId", lambda row: row["pluginId"] == "open-artifacts@open-artifacts",
            describe, "미설치")
        mcp = optional_component(
            ["codex", "mcp", "list", "--json"], (), "name",
            lambda row: row["name"] == "open-artifacts", mcp_configuration, "미등록")
        if bundle:
            hook, bundled_mcp = bundle
            hook += " (/hooks에서 승인 확인)"
        elif plugin == "미설치":
            hook = bundled_mcp = "공식 플러그인 미설치"
        else:
            hook = bundled_mcp = plugin
        return integration_result(
            f"플러그인 {plugin} / 독립 MCP {mcp} / 플러그인 MCP {bundled_mcp} / 플러그인 훅 {hook}")
    if host == "orca":
        plugin = optional_component(
            ["orca", "plugin", "list", "--environment", "local", "--json"], ("result", "plugins"),
            "pluginKey", lambda row: row.get("repository") in (
                "https://github.com/openartifactsai/open-artifacts-orca",
                "https://github.com/openartifactsai/open-artifacts-orca.git"),
            orca_plugin, "미설치")
        mcp = optional_component(
            ["orca", "mcp", "list", "--environment", "local", "--json"], ("result", "servers"),
            "name", lambda row: row["name"] == "open-artifacts", mcp_configuration, "미등록")
        return integration_result(f"플러그인 {plugin} / MCP {mcp} / 훅은 에이전트 호스트에서 확인")
    return "플러그인, MCP, 훅 자동 조회 미지원. 해당 호스트의 공식 Open Artifacts README를 확인하세요."


def observe_backend_commands(selections, entries=None, installed=None):
    selected = {skill for ids in selections.values() for skill in ids}
    observed, issues = {}, []
    path = shutil.which("cua-driver") if "tk-verify" in selected else None
    if path:
        version = cua_cli_version(path)
        if version:
            observed["cua-driver"] = {"path": path, "resolved": str(Path(path).resolve()),
                                      "method": "PATH executable", "version": version}
    if "tk-video" in selected:
        try:
            resolver = safe(ROOT.parent / "tk-video/references/video/scripts/build_movie.py")
            info = json.loads(subprocess.run(
                [sys.executable, "-B", resolver, "--diagnose-ffmpeg"], cwd=HOME,
                stdin=subprocess.DEVNULL, capture_output=True, timeout=10, text=True,
            ).stdout)
            ffmpeg = info["ffmpeg_path"]
            version = subprocess.run([ffmpeg, "-version"], cwd=HOME, stdin=subprocess.DEVNULL,
                                     capture_output=True, timeout=5, text=True, check=True).stdout.splitlines()[0]
            observed["ffmpeg"] = {"path": ffmpeg, "resolved": str(Path(ffmpeg).resolve()),
                                  "method": "explicit override" if os.environ.get("TIGERKIT_FFMPEG") else "assembler selection",
                                  "version": version, "subtitles_filter": info["subtitles_filter"]}
        except (OSError, ValueError, IndexError, KeyError, TypeError, subprocess.SubprocessError):
            if shutil.which("ffmpeg") or os.environ.get("TIGERKIT_FFMPEG"):
                issues.append({"name": "ffmpeg", "reason": "조립기가 선택한 FFmpeg의 경로와 버전을 확인하지 못했습니다."})
    if {"tk-video", "tk-image-gen"} & selected:
        production = []
        for name, hosts in sorted((installed or {}).items()):
            entry = (entries or {}).get(name, {})
            source = entry.get("source")
            if not isinstance(source, str) or source.lower() not in PRODUCTION_SOURCES:
                continue
            for host in sorted(hosts & selections.keys()):
                root = HOSTS[host]
                paths = [str(root / folder) for folder in global_skill_names(name) if (root / folder).is_dir()]
                if len(paths) == 1:
                    production.append({"name": name, "path": paths[0], "host": host, "source": source,
                                       "method": entry.get("installMode"), "version": entry.get("ref") or entry.get("commit")})
        if production:
            observed["production-skills"] = {"method": "Skills CLI", "installations": production}
    owned = {"attach": "tk-pr-media", "stack": "tk-pr-open"}
    gh = shutil.which("gh") if selected.intersection(owned.values()) else None
    if gh:
        try:
            extensions = gh_extensions()
        except (OSError, ValueError, subprocess.SubprocessError):
            issues.append({"name": "gh", "reason": "GitHub CLI 확장의 설치 기록을 확인하지 못했습니다."})
        else:
            for name, owner in owned.items():
                if owner in selected and name in extensions:
                    observed["gh-" + name] = {"path": gh, "method": "gh extension", "version": extensions[name]}
    return observed, issues


def backend_plan(selections, detected):
    try:
        return backend_updates.plan(STATE, selections, detected)
    except (OSError, ValueError) as exc:
        return [], [], [{"name": "backends.d", "reason": str(exc)}]


def save_backend_decision(kind, name, sha):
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
    ap = argparse.ArgumentParser(prog="tk-sync", description="TigerKit 설치 동기화 및 외부 도구 점검")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("-f", "--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--agent", choices=HOSTS)
    ap.add_argument("--skill", nargs="+")
    ap.add_argument("--installed-root", type=Path)
    ap.add_argument("--output", choices=("summary", "details"), default="details")
    decisions = ap.add_mutually_exclusive_group()
    decisions.add_argument("--approve-backend-script", nargs=2, metavar=("FILENAME", "SHA256"))
    decisions.add_argument("--decline-backend-draft", nargs=2, metavar=("TOOL", "FINGERPRINT"))
    return ap


def print_summary(revision, package_changes, results, pending, *, dry_run=False):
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
        print("실제 실행에는 사용자 sync.d 스크립트가 포함됩니다.")
    if dry_run and pending.get("planned-backend-scripts"):
        print(f"실행할 승인된 백엔드 스크립트 {len(pending['planned-backend-scripts'])}개")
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
            elif name.startswith("open-artifacts-integrations:"):
                name = "Open Artifacts " + name.removeprefix("open-artifacts-integrations:") + " 연동"
            print(f"- {name} {label} · {line}")
    for key, label in (
        ("pending-install", "설치 후보"), ("pending-update", "스킬 갱신 후보"),
        ("pending-cli-update", "CLI 갱신 후보"), ("pending-add", "추가된 스킬"),
        ("pending-remove", "삭제된 스킬"), ("pending-backend-drafts", "반복 갱신 설정 후보"),
        ("unresolved", "추가 확인 항목"),
    ):
        items = pending.get(key, [])
        if items:
            names = ", ".join(dict.fromkeys(
                str(item.get("name") or item.get("source") or item.get("package") or "상세 결과 참고")
                for item in items))
            print(f"- {label} {len(items)}건 · {names}")


def main():
    ap = sync_parser()
    if any(flag in sys.argv[1:] for flag in ("--help", "-h")):
        ap.parse_args()
    revision = bootstrap_sync(sys.argv[1:])
    if isinstance(revision, int):
        return revision
    caller_collection = os.environ.pop(HANDOFF_COLLECTION, None)
    # Only the verified source checkout can supply the verification helper.
    from skill_dependencies import closure, read_catalog, trusted_source

    staged_skills = ROOT.parent.resolve(strict=True)
    args = ap.parse_args()
    details = args.output == "details"

    def report(*values):
        if details:
            print(*values)

    if args.approve_backend_script or args.decline_backend_draft:
        if any((args.agent, args.full, args.dry_run, args.force, args.skill, args.installed_root)):
            ap.error("a backend decision must be recorded separately from sync")
        kind = "approval" if args.approve_backend_script else "decline"
        try:
            return save_backend_decision(kind, *(args.approve_backend_script or args.decline_backend_draft))
        except (OSError, ValueError) as exc:
            ap.error(str(exc))
    graph = read_catalog(ROOT / "references/install-catalog.json")
    if args.skill or args.installed_root:
        if not (args.agent and args.skill and args.installed_root and args.dry_run) or args.full or args.force:
            ap.error("--agent, --skill and --installed-root require a targeted --dry-run")
        if set(args.skill) - graph.keys():
            ap.error("--skill must contain TigerKit IDs from the install catalog")
        target = args.installed_root
        if not target.is_absolute():
            ap.error("--installed-root must be an absolute path")
        safe(target)
        roots = {args.agent: target} if str(target) == caller_collection else {}
        candidates, unresolved = pending_dependencies({args.agent: closure(graph, args.skill)}, roots,
                                                       staged_skills=staged_skills)
        print(json.dumps({"pending-install": candidates, "unresolved": unresolved}, ensure_ascii=False))
        return 0
    if args.agent and args.full:
        ap.error("--full requires all-host sync; use --agent without --full")
    hosts = {args.agent: HOSTS[args.agent]} if args.agent else HOSTS

    def plan():
        lock_path = global_lock_path()
        entries = read_global_lock(lock_path)["skills"]
        selections, changes, tracking = tigerkit_plan(graph, entries, staged_skills, args.force, hosts)
        if selections:
            _, source_graph, _, provenance = trusted_source(staged_skills.parent)
            if source_graph != graph or provenance["source_head"] != revision:
                raise ValueError("TigerKit source identity changed after the handoff")
        return lock_path, selections, changes, tracking

    if args.dry_run:
        try:
            _, selections, changes, _ = plan()
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"tigerkit failed: {exc}", file=sys.stderr)
            return 1
        effective = dependency_hosts(selections, args.agent, staged_skills=staged_skills)
        selected = {item for ids in selections.values() for item in ids}
        dry_results = []
        for agent in hosts:
            try:
                detail = guidance(agent, apply=False)
                status = "warning" if detail.startswith("warning:") else "success"
            except (OSError, ValueError) as exc:
                detail, status = str(exc), "failed"
            dry_results.append({"stage": f"user-guidance:{agent}", "status": status, "detail": detail})
        artifact_targets = open_artifacts_hosts(effective)
        versions = {}
        if details:
            print("선택된 호스트와 TigerKit 스킬:", json.dumps(selections, ensure_ascii=False))
            print("TigerKit revision과 복사 대상:", revision, json.dumps({a: sorted(v) for a, v in changes.items()}))
            for row in dry_results:
                print(row["stage"], row["status"], row["detail"])
            for agent, detail in excluded_guidance(hosts, caller_collection):
                print(f"user-guidance:{agent}", detail)
            print("Codex 프로필: " + ("기존 설정을 확인하고 누락된 티어를 설치합니다" if "codex" in selections else "Codex 선택 없음"))
        if artifact_targets:
            cli = shutil.which("open-artifacts")
            if cli:
                try:
                    versions["cli"] = open_artifacts_version(cli)
                    report("Open Artifacts:", open_artifacts_daemon_check(cli, versions["cli"], versions))
                    plugins = versions["plugins"] = {}
                    report("Open Artifacts 플러그인:", open_artifacts_agents(cli, versions["cli"], artifact_targets, plugins))
                    report(open_artifacts_comparison(versions["cli"], versions, plugins))
                except ValueError as exc:
                    report("Open Artifacts 점검 미완료:", exc)
                    dry_results.append({"stage": "open-artifacts", "status": "warning", "detail": str(exc)})
            else:
                report("Open Artifacts CLI: PATH에서 확인하지 못했습니다.")
        if "tk-verify" in selected:
            report("Cua Driver:", check_cua_driver())
        report("sync.d:", "실행 대상 확인 필요" if args.full else "선택하지 않음")
        candidates, unresolved = pending_dependencies(selections, hosts, staged_skills=staged_skills,
                                                       artifact_hosts=open_artifacts_hosts(effective))
        hooks, _, hook_issues = backend_plan(effective, {})
        pending = {"pending-install": candidates, "planned-backend-scripts": hooks,
                   "unresolved": unresolved + hook_issues, "open-artifacts-versions": versions}
        print_summary(revision, changes, dry_results, {**pending, "planned-sync-extensions": args.full},
                      dry_run=True)
        if details:
            print(json.dumps(pending, ensure_ascii=False))
        return int(any(row["status"] == "failed" for row in dry_results))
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
        lock_path, planned, changes, tracking = plan()
        detail = install_tigerkit(revision, staged_skills, lock_path, planned, changes, tracking, package_changes)
        selections = planned
        return detail
    tigerkit_status = stage("tigerkit", reinstall)

    pending = {"pending-add": [], "pending-remove": [], "pending-update": [], "unresolved": []}
    missing_skills, unresolved_skills = [], []
    entries, installed = {}, {}
    def update_stage():
        nonlocal missing_skills, unresolved_skills, entries, installed
        entries = read_global_lock(global_lock_path())["skills"]
        if tigerkit_entry(entries.get(RETIRED_DOCTOR)):
            entries.pop(RETIRED_DOCTOR)
        installed, listed, lookup_unresolved = installed_global_skills(entries, args.agent)
        unresolved_skills = lookup_unresolved
        if args.agent is None:
            missing_skills, missing_unresolved = missing_tracked_skills(entries, listed, selections)
            unresolved_skills.extend(missing_unresolved)
        pending.update(check_skill_updates(installed, entries, details=details))
        if args.agent:
            pending["pending-remove"] = [row for row in pending["pending-remove"] if row["name"] in installed]
        pending["pending-update"] = [row for row in pending["pending-update"]
                                     if row["source"] != REPO or row["ref"] or row["name"] not in graph]
        if unresolved_skills:
            return f"warning: 전역 설치 확인이 필요한 스킬 {len({row['name'] for row in unresolved_skills})}개"
        return json.dumps(pending, ensure_ascii=False) if installed else "skip: 갱신할 전역 설치본이 없습니다"
    if tigerkit_status == "failed":
        stage("skills-update", lambda: "skip: TigerKit 설치 검증 실패로 스킬 갱신 후보를 계산하지 않았어요")
    else:
        stage("skills-update", update_stage if shutil.which("skills")
              else lambda: "skip: 설치된 Skills CLI가 없어 외부 스킬의 갱신 후보를 확인하지 못했어요")
    stage("cua-driver", check_cua_driver if any("tk-verify" in ids for ids in selections.values())
          else lambda: "skip: tk-verify가 동기화 대상에 없어요")
    guidance_status = {agent: stage("user-guidance:" + agent,
                                    lambda agent=agent: guidance(agent) if tigerkit_status != "failed"
                                    else "skip: TigerKit package verification failed")
                       for agent in hosts}
    for agent, detail in excluded_guidance(hosts, caller_collection):
        stage("user-guidance:" + agent, lambda: detail)
    route_hosts = [agent for agent, ids in selections.items() if "tk-route" in ids]
    stage("route-mode", lambda: route([agent for agent in route_hosts if guidance_status[agent] == "success"])
          if route_hosts else "skip: no verified tk-route selection")
    stage("route-mode:codex-profiles",
          lambda: codex_profiles("codex" in route_hosts and guidance_status.get("codex") == "success"))
    effective = dependency_hosts(selections, args.agent, staged_skills=staged_skills)
    artifact_hosts = open_artifacts_hosts(effective)
    cli = cli_version = cli_update = None
    runtime, plugins, cli_installation = {}, {}, {}

    def check_cli():
        nonlocal cli, cli_version
        if not artifact_hosts:
            return "skip: tk-artifacts가 동기화 대상에 없어요"
        cli = shutil.which("open-artifacts")
        if cli is None:
            return "skip: Open Artifacts CLI 미설치. 설치 후보는 pending-install을 확인하세요."
        cli_version = open_artifacts_version(cli)
        cli_installation.update(path=cli, resolved=str(Path(cli).resolve()),
                                method="custom-or-bundled", version=cli_version)
        return f"open-artifacts {cli_version}; 확인 대상 호스트 {', '.join(artifact_hosts)}"

    def check_cli_update():
        nonlocal cli_update
        try:
            cli_update, reason = open_artifacts_cli_update(cli, cli_version, compare_unmanaged=True,
                                                           installation=cli_installation)
        except ValueError as exc:
            return f"warning: Open Artifacts npm CLI 갱신 조회를 마치지 못했습니다. {exc}"
        except (OSError, RuntimeError):
            return "warning: Open Artifacts npm CLI 갱신 조회 중 설치 경로를 확인할 수 없었습니다."
        if cli_update:
            return f"CLI 버전 비교 {cli_update['current']} → {cli_update['latest']} (npm 안정판 기준)"
        return f"skip: {reason}"

    stage("open-artifacts-check", check_cli)
    if cli_version:
        stage("open-artifacts-cli-update", check_cli_update)
    stage("open-artifacts-daemon", lambda: open_artifacts_daemon_check(cli, cli_version, runtime) if cli_version
          else "skip: Open Artifacts CLI 확인을 완료한 동기화 대상이 없어요")
    if artifact_hosts:
        integration_hosts = [*artifact_hosts]
        if args.agent is None and shutil.which("orca"):
            integration_hosts.append("orca")
        stage("open-artifacts-agents", lambda: open_artifacts_agents(cli, cli_version, integration_hosts, plugins) if cli_version
              else "skip: Open Artifacts CLI 확인을 완료하지 못했어요")
        if cli_version:
            stage("open-artifacts-versions", lambda: open_artifacts_comparison(cli_version, runtime, plugins))
        for host in integration_hosts:
            if host in {"claude-code", "hermes-agent"} and host in plugins:
                stage("open-artifacts-integrations:" + host,
                      lambda host=host: f"agents list: {plugins[host]['state']}, 버전 {plugins[host]['version'] or '미확인'}")
            else:
                stage("open-artifacts-integrations:" + host, lambda host=host: open_artifacts_integrations(host))
    detected, issues = observe_backend_commands(effective, entries, installed)
    if "claude-code" in artifact_hosts and "claude-code" not in plugins and shutil.which("claude"):
        def claude_fallback():
            plugin = claude_open_artifacts_inventory()
            plugins["claude-code"] = plugin
            return f"Claude Code 플러그인 {plugin['state']}, 버전 {plugin['version'] or '미확인'} (호스트 목록)"
        stage("open-artifacts-claude-inventory", claude_fallback)
    if cli_installation:
        detected["open-artifacts"] = {**cli_installation, "plugins": plugins}
    elif plugins.get("claude-code", {}).get("path"):
        detected["open-artifacts"] = {"method": "claude-marketplace", "plugins": plugins}
    candidates, unresolved = pending_dependencies(selections, hosts, staged_skills=staged_skills,
                                                   artifact_hosts=artifact_hosts, detected=detected)
    hooks, drafts, hook_issues = backend_plan(effective, detected)
    managed_tools = {hook["name"] for hook in hooks}
    for hook in hooks:
        stage("backend:" + hook["name"], lambda hook=hook: backend_updates.execute(hook, cwd=HOME, details=details))
    if args.full:
        folder = safe(STATE/"sync.d")
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            if backend_updates.tool_id(path.name) in managed_tools:
                stage("user:" + path.name, lambda: "skip: 승인된 backends.d 스크립트로 처리했습니다.")
            else:
                stage("user:" + path.name, lambda path=path: run_sync_extension(path, details=details))
    if "production-skills" in managed_tools:
        pending["backend-managed-skill-updates"] = [row for row in pending["pending-update"]
                                                    if (row.get("source") or "").lower() in PRODUCTION_SOURCES]
        pending["pending-update"] = [row for row in pending["pending-update"]
                                     if row not in pending["backend-managed-skill-updates"]]
    pending["pending-cli-update"] = [cli_update] if cli_update else []
    if cli_update:
        cli_update["backend-managed"] = "open-artifacts" in managed_tools
    if cli_version or plugins:
        pending["open-artifacts-versions"] = {"cli": cli_version, **runtime, "plugins": plugins}
        for host, plugin in plugins.items():
            if not cli_version:
                if plugin["state"] != "absent":
                    candidates = [row for row in candidates
                                  if row["name"] != "open-artifacts" or row["hosts"] != [host]]
            elif plugin["state"] == "absent":
                candidates.append({"name": "open-artifacts-plugin", "hosts": [host],
                                   "source": "https://open-artifacts.ai/install/", "method": "host-plugin"})
    pending["pending-backend-drafts"] = drafts
    pending["pending-install"] = candidates + missing_skills
    unresolved.extend(issues + hook_issues)
    pending["unresolved"].extend(unresolved + unresolved_skills)
    print_summary(revision, package_changes, rows, pending)
    if details:
        counts = {status: sum(row["status"] == status for row in rows)
                  for status in ("success", "failed", "skipped", "warning")}
        print(json.dumps({"revision": revision, **counts, **pending}, ensure_ascii=False))
    return int(any(r["status"]=="failed" for r in rows))

if __name__ == "__main__":
    sys.exit(main())
