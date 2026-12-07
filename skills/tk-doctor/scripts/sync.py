#!/usr/bin/env python3
"""Explicit global synchronization; never execute user extensions without --full."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

HOME = Path.home()
ROOT = Path(__file__).absolute().parent.parent
STATE = HOME / ".config" / "tiger-kit"
REPO = "MTGVim/tiger-kit"
HOSTS = {"claude-code": HOME/".claude/skills", "codex": HOME/".agents/skills",
         "hermes-agent": HOME/".hermes/skills"}

def safe(p):
    for q in (p, *p.parents):
        if q.is_symlink() or (q.exists() and q.stat().st_uid != os.getuid() and q == p):
            raise ValueError("unsafe path: " + str(p))
    return p

def run(argv, capture=False):
    return subprocess.run([str(x) for x in argv], cwd=HOME, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.DEVNULL if capture else None, check=True).stdout

def guidance(agent):
    p = ROOT/"scripts/install_user_guidance.py"
    try:
        run([sys.executable,p,"--apply","--agent",agent])
    except subprocess.CalledProcessError:
        return "skip: guidance helper refused target; see diagnostic"

def route():
    helper = ROOT/"references/route-mode/scripts/route_mode.py"
    run([sys.executable,helper,"effective"], True)
    for host, path in (("claude-code",HOME/".claude/CLAUDE.md"),("codex",HOME/".codex/AGENTS.md"),("hermes-agent",HOME/".hermes/SOUL.md")):
        if path.is_file() and "TIGERKIT_ROUTE_MODE_BEGIN" in safe(path).read_text():
            run([sys.executable,helper,"rule","on","--file",path,"--host",host])
    return "effective map checked and existing managed rules reapplied"


def codex_profiles(selected):
    if not selected:
        return "skip: Codex is outside the TigerKit sync selection"
    helper = ROOT/"references/route-mode/scripts/route_mode.py"
    try:
        detail = run([sys.executable, helper, "codex-profiles", "--apply"], True).strip()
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
            raw = run(["npx","skills","add",target,"--list","--json"], True)
            data = json.loads(raw)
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


def update_skills():
    result = subprocess.run(["npx","skills","update","-g"], cwd=HOME, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    print(result.stdout, end="", flush=True)
    if result.returncode:
        raise subprocess.CalledProcessError(result.returncode,result.args)
    lock_path = safe(HOME/".agents/.skill-lock.json")
    if not lock_path.is_file():
        return {"pending-add":[],"pending-remove":[],"unresolved":[{"reason":"global lock absent"}]}
    return skill_candidates(result.stdout,json.loads(lock_path.read_text(encoding="utf-8")))


def public_version(value):
    if isinstance(value, str) and re.fullmatch(r"v?[0-9]{1,8}\.[0-9]{1,8}\.[0-9]{1,8}(?:[-+][a-zA-Z0-9.+-]{1,32})?", value):
        return value
    return None


def open_artifacts_version(cli):
    if cli is None:
        raise ValueError("PATH에 open-artifacts가 없어요. 공식 @openartifactsai/cli를 설치하고 sync를 다시 실행하세요.")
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


def open_artifacts_daemon_check(cli, cli_version):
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
    if not status["running"]:
        return "데몬 정지"
    version = public_version(status.get("version"))
    activity = []
    for key, label in (("sessions", "등록 세션"), ("adapters", "연결 어댑터")):
        entries = status.get(key)
        if isinstance(entries, list):
            activity.append(f"{label} {len(entries)}개")
    availability = "".join(f", {item}" for item in activity)
    if version is None:
        return f"데몬 실행 중, 실제 버전 조회 불가{availability}"
    comparison = "CLI와 일치" if version.removeprefix("v") == cli_version.removeprefix("v") else "CLI와 다름"
    return f"데몬 실행 중, {version} ({comparison}){availability}"


def open_artifacts_agents(cli, version, hosts):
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
        if state == "outdated" and isinstance(matches[0].get("actions"), list) and "update" in matches[0]["actions"]:
            fields.append(f"일반 터미널에서 open-artifacts agents update {app_id}")
        details.append(f"{host}: " + ", ".join(fields))
    if len(sources) > 1:
        details.append("확인된 플러그인 출처가 서로 다름")
        warning = True
    return ("warning: " if warning else "") + " / ".join(details)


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


def open_artifacts_integrations(host):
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
        return f"플러그인 {plugin} / 독립 MCP {mcp} / 플러그인 MCP {bundled_mcp} / 플러그인 훅 {hook}"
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
        return f"플러그인 {plugin} / MCP {mcp} / 훅은 에이전트 호스트에서 확인"
    return "플러그인, MCP, 훅 자동 조회 미지원. 해당 호스트의 공식 Open Artifacts README를 확인하세요."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("-f", "--force", action="store_true")
    args = ap.parse_args()
    safe(STATE).mkdir(parents=True, exist_ok=True, mode=0o700)
    history = safe(STATE/"sync-history.jsonl")
    rows = []
    def stage(name, fn):
        try:
            detail = fn()
            status = "skipped" if detail and detail.startswith("skip:") else (
                "warning" if detail and detail.startswith("warning:") else "success")
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            status, detail = "failed", str(exc) if not isinstance(exc, subprocess.CalledProcessError) else "exit " + str(exc.returncode)
        row = {"at": datetime.now(timezone.utc).isoformat(), "stage": name, "status": status, "detail": detail or ""}
        rows.append(row)
        with safe(history).open("a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False)+"\n")
        print(name, status, detail or "", flush=True)
        return status

    selections = {}
    for agent, root in HOSTS.items():
        if root.is_dir() and not root.is_symlink():
            ids = []
            for p in sorted(root.glob("tk-*/SKILL.md")):
                if p.is_symlink() or p.parent.is_symlink():
                    continue
                head = p.read_text(encoding="utf-8").split("---", 2)
                if len(head) == 3 and re.search(r"(?m)^\s+origin:\s*tigerkit\s*$", head[1]):
                    ids.append(p.parent.name)
            if ids:
                selections[agent] = ids
    def installer_contract():
        helptext = run(["npx", "--yes", "skills@latest", "add", "--help"], True)
        if not all(x in helptext for x in ("--copy", "--agent", "--skill", "--global", "--yes")):
            raise ValueError("installer options changed; tk-retro required")
        try:
            version = run(["npx", "--yes", "skills@latest", "--version"], True).strip()
        except (OSError, subprocess.CalledProcessError):
            version = "unverified"
        return "installer version: " + version
    contract = stage("installer-contract", installer_contract)
    def reinstall():
        if contract != "success":
            return "skip: installer contract not verified"
        if not selections:
            return "skip: no existing global TigerKit collection"
        sha = run(["git", "ls-remote", "https://github.com/"+REPO+".git", "HEAD"], True).split()[0]
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("invalid remote HEAD")
        stamp = safe(STATE/"last-success.json")
        selection = {"sha": sha, "hosts": selections}
        if not args.force and stamp.exists() and json.loads(stamp.read_text()) == selection:
            return "skip: unchanged remote HEAD and selection"
        for agent, ids in selections.items():
            run(["npx","--yes","skills@latest","add",REPO,"--global","--agent",agent,"--skill",*ids,"--copy","-y"])
        stamp.write_text(json.dumps(selection)+"\n", encoding="utf-8")
    stage("tigerkit", reinstall)
    pending = {"pending-add": [], "pending-remove": [], "unresolved": []}
    def update_stage():
        pending.update(update_skills())
        return json.dumps(pending, ensure_ascii=False)
    stage("skills-update", update_stage if contract=="success" else lambda: "skip: installer contract not verified")
    stage("gh-upgrade", lambda: run(["gh","extension","upgrade","--all"]))
    def gh_check():
        output = run(["gh","extension","list"], True)
        attach = ROOT.parent/"tk-pr-media/references/gh-attach.md"
        stack = ROOT.parent/"tk-pr-open/references/split-to-stack.md"
        if not attach.is_file() or not stack.is_file():
            return "skip: canonical extension references absent"
        allowed = re.findall(r"REPO=([^\s]+)\n\s+VERSION=(v[^\s]+)", attach.read_text())
        stack_repo = re.search("저장소가 정확히 "+chr(96)+"([^"+chr(96)+"]+)"+chr(96), stack.read_text())
        if not allowed or not stack_repo:
            raise ValueError("extension contract cannot be parsed")
        for name, candidates in (("attach", allowed), ("stack", [(stack_repo[1], None)])):
            lines = [l for l in output.splitlines() if re.match(r"^gh\s+"+name+r"\s", l)]
            if len(lines)!=1 or not any(repo in lines[0].split() and (tag is None or tag in lines[0].split()) for repo,tag in candidates):
                raise ValueError("extension source/version mismatch or missing: gh "+name)
        return "source/version matched; actual pin state unverified"
    stage("gh-check", gh_check)
    for agent in HOSTS:
        stage("user-guidance:"+agent, lambda agent=agent: guidance(agent))
    stage("route-mode", route)
    stage("route-mode:codex-profiles", lambda: codex_profiles("codex" in selections))
    for agent, ids in selections.items():
        stage("dependencies:"+agent, lambda agent=agent,ids=ids: run([sys.executable, "-B", HOSTS[agent]/"tk-doctor/scripts/skill_dependencies.py","check","--python-syntax","--installed-root",HOSTS[agent],"--skill",*ids]))
    artifact_hosts = [agent for agent, ids in selections.items() if "tk-artifacts" in ids]
    cli = cli_version = None

    def check_cli():
        nonlocal cli, cli_version
        if not artifact_hosts:
            return "skip: tk-artifacts가 동기화 대상에 없어요"
        cli = shutil.which("open-artifacts")
        cli_version = open_artifacts_version(cli)
        return f"open-artifacts {cli_version} ({', '.join(artifact_hosts)})"

    stage("open-artifacts-check", check_cli)
    stage("open-artifacts-daemon", (lambda: open_artifacts_daemon_check(cli, cli_version)) if cli_version
          else lambda: "skip: Open Artifacts CLI 확인을 완료한 동기화 대상이 없어요")
    if artifact_hosts:
        hosts = list(dict.fromkeys([*artifact_hosts, "orca"]))
        stage("open-artifacts-agents", lambda: open_artifacts_agents(cli, cli_version, hosts) if cli_version
              else "skip: Open Artifacts CLI 확인을 완료하지 못했어요")
        for host in hosts:
            stage("open-artifacts-integrations:" + host, lambda host=host: open_artifacts_integrations(host))
    if args.full:
        folder = safe(STATE/"sync.d")
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            stage("user:"+path.name, lambda path=path: run([safe(path)]) if not path.is_symlink() and path.is_file() and os.access(path,os.X_OK) and path.stat().st_uid==os.getuid() else "skip: not an owned executable regular file")
    print(json.dumps({**{s:sum(r["status"]==s for r in rows) for s in ("success","failed","skipped","warning")}, **pending}, ensure_ascii=False))
    return int(any(r["status"]=="failed" for r in rows))

if __name__ == "__main__":
    sys.exit(main())
