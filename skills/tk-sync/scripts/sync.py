#!/usr/bin/env python3
"""Run the official TigerKit synchronizer from a single revision without a checkout."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


REPO = "MTGVim/tiger-kit"
API = "https://api.github.com/repos/" + REPO
RAW = "https://raw.githubusercontent.com/" + REPO
SHA = re.compile(r"[0-9a-f]{40}")
ENGINE = (
    "scripts/tk_sync/sync.py",
    "scripts/tk_sync/backend_updates.py",
    "scripts/tk_sync/skill_dependencies.py",
    "scripts/tk_sync/install_user_guidance.py",
    "scripts/tk_sync/install-catalog.json",
    "scripts/tk_sync/retired-skills.json",
    "scripts/tk_sync/TK.md",
    "skills/tk-skill-vet/scripts/skill_manifest.py",
)


def get(url, limit):
    request = Request(url, headers={"User-Agent": "TigerKit-tk-sync"})
    with urlopen(request, timeout=30) as response:
        content = response.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f"응답 크기를 확인할 수 없습니다. {url}")
    return content


def github_cli():
    name = "gh.exe" if os.name == "nt" else "gh"
    for directory in os.get_exec_path():
        folder = Path(directory)
        if folder.is_absolute():
            executable = folder / name
            if executable.is_file() and os.access(executable, os.X_OK):
                return str(executable)
    return None


def run_gh(gh, *args, capture=False):
    env = {**os.environ, "GH_PROMPT_DISABLED": "1"}
    env.pop("GH_DEBUG", None)
    env.pop("GH_FORCE_TTY", None)
    return subprocess.run(
        [gh, *args], env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, timeout=30 if capture else 10,
    )


@lru_cache(maxsize=1)
def authenticated_gh():
    gh = github_cli()
    if gh is None:
        reason = "GitHub CLI(gh)를 찾을 수 없습니다. GitHub CLI를 설치한 뒤"
    else:
        try:
            if run_gh(gh, "auth", "status", "--active", "--hostname", "github.com", "--no-refresh").returncode == 0:
                return gh
        except (OSError, subprocess.TimeoutExpired):
            pass
        reason = "GitHub CLI의 github.com 로그인을 확인하지 못했습니다."
    print(f"경고: {reason} `gh auth login --hostname github.com`으로 로그인할 수 있습니다. "
          "이번 실행은 비인증 GitHub REST API를 사용합니다(공인 IP당 시간당 60회).",
          file=sys.stderr)
    return None


def api(path):
    limit = 8 * 1024 * 1024
    gh = authenticated_gh()
    if gh:
        endpoint = f"repos/{REPO}{path}"
        try:
            response = run_gh(gh, "api", "--hostname", "github.com", "--method", "GET", endpoint, capture=True)
        except (OSError, subprocess.TimeoutExpired):
            raise ValueError(f"GitHub CLI의 REST 요청을 실행할 수 없습니다. {endpoint}") from None
        if response.returncode != 0:
            raise ValueError(f"GitHub CLI의 REST 요청이 실패했습니다. {endpoint} "
                             "로그인과 한도를 확인하려면 `gh auth status --hostname github.com`과 "
                             "`gh api --hostname github.com rate_limit`을 사용하세요.")
        if len(response.stdout) > limit:
            raise ValueError(f"GitHub REST 응답 크기를 확인할 수 없습니다. {endpoint}")
        return json.loads(response.stdout)

    try:
        return json.loads(get(API + path, limit))
    except HTTPError as error:
        remaining = error.headers.get("x-ratelimit-remaining")
        retry = error.headers.get("retry-after", "")
        reset = error.headers.get("x-ratelimit-reset", "")
        limited = error.code == 429
        if error.code == 403:
            limited = remaining == "0" or bool(retry)
            if not limited:
                detail = error.read(4096).lower()
                limited = b"rate limit exceeded" in detail or b"secondary rate limit" in detail
        if limited:
            resume = ""
            if retry.isdecimal():
                resume = f" {retry}초 뒤 다시 실행하세요."
            elif remaining == "0" and reset.isdecimal() and len(reset) <= 10:
                at = datetime.fromtimestamp(int(reset), timezone.utc).astimezone()
                resume = f" {at:%Y-%m-%d %H:%M:%S %z} 이후 다시 실행하세요."
            raise ValueError(f"비인증 GitHub REST API 요청 한도에 도달했습니다(HTTP {error.code}).{resume} "
                             "GitHub CLI 로그인 후 인증 한도를 사용할 수 있습니다.") from None
        raise


def entries(tree, *, recursive=False):
    suffix = "?recursive=1" if recursive else ""
    response = api(f"/git/trees/{tree}" + suffix)
    if response.get("truncated") is not False or response.get("sha") != tree:
        raise ValueError("GitHub에서 전체 파일 목록을 확인할 수 없습니다.")
    result = {}
    for item in response["tree"]:
        path = item["path"]
        name = PurePosixPath(path)
        if (name.is_absolute() or ".." in name.parts or "\\" in path
                or name.as_posix() != path or path in result
                or not SHA.fullmatch(item["sha"])):
            raise ValueError("GitHub 파일 목록에 잘못된 경로나 지문이 있습니다.")
        result[path] = item
    return result


class Source:
    def __init__(self, root):
        self.root = root
        commit = api("/commits/main")
        self.revision = commit["sha"]
        tree = commit["commit"]["tree"]["sha"]
        if not SHA.fullmatch(self.revision) or not SHA.fullmatch(tree):
            raise ValueError("TigerKit main의 커밋을 확인할 수 없습니다.")
        self.files = entries(tree, recursive=True)

    def _file(self, path):
        item = self.files.get(path, {})
        if item.get("type") != "blob" or item.get("mode") not in {"100644", "100755"}:
            raise ValueError(f"공식 리비전에서 일반 파일을 찾을 수 없습니다. {path}")
        size = item.get("size")
        if type(size) is not int or not 0 <= size <= 64 * 1024 * 1024:
            raise ValueError(f"파일 크기를 확인할 수 없습니다. {path}")
        dest = self.root / path
        if dest.exists():
            return
        data = get(f"{RAW}/{self.revision}/{quote(path)}", size)
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if len(data) != size or blob != item["sha"]:
            raise ValueError(f"공식 리비전과 받은 파일의 지문이 다릅니다. {path}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        dest.chmod(0o755 if item["mode"] == "100755" else 0o644)

    def materialize(self, paths):
        with ThreadPoolExecutor(max_workers=8) as workers:
            for _ in workers.map(self._file, sorted(set(paths))):
                pass

    def packages(self, names):
        paths = []
        for name in names:
            prefix = f"skills/{name}/"
            if self.files.get(prefix + "SKILL.md", {}).get("type") != "blob":
                raise ValueError(f"공식 리비전에서 스킬을 찾을 수 없습니다. {name}")
            paths.extend(path for path, item in self.files.items()
                         if path.startswith(prefix) and item["type"] != "tree")
        self.materialize(paths)

    def github_json(self, path):
        return api(path)

    def skill_trees(self, revision):
        if not isinstance(revision, str) or not SHA.fullmatch(revision):
            raise ValueError("설치 기록에서 이전 TigerKit 리비전을 확인할 수 없습니다.")
        if revision == self.revision:
            return {path.split("/")[1]: item["sha"] for path, item in self.files.items()
                    if item["type"] == "tree" and path.startswith("skills/") and path.count("/") == 1}
        commit = api(f"/git/commits/{revision}")
        if commit["sha"] != revision:
            raise ValueError("이전 TigerKit 리비전이 설치 기록과 다릅니다.")
        skills = entries(commit["tree"]["sha"])["skills"]
        return {name: item["sha"] for name, item in entries(skills["sha"]).items()
                if item["type"] == "tree"}


def main():
    if any(arg in {"--help", "-h"} for arg in sys.argv[1:]):
        if "_UPDATE_LAUNCHER" in globals():
            print("사용법: tk-update [--agent <호스트>] [--full] [--pretty | --output details]")
            print("선택 설치: --skill <ID...> --scope <global|project> --dry-run")
            print("승인한 갱신: --revision <SHA> --approval <지문> (선택 설치는 --apply 추가)")
            return 0
        print("사용법: python3 -B scripts/sync.py [--dry-run] [--agent <호스트>] [--pretty | --output details]")
        print("선택 설치: --skill <ID...> --scope <global|project> --dry-run")
        print("승인한 동기화: --revision <미리보기 SHA> --approval <지문> (선택 설치는 --apply 추가)")
        return 0
    actions = {"--dry-run", "--apply", "--approval", "--approve-backend-script", "--decline-backend-draft"}
    if not any(arg.split("=", 1)[0] in actions for arg in sys.argv[1:]):
        sys.argv.append("--dry-run")
    try:
        with tempfile.TemporaryDirectory(prefix="tk-sync-files-") as directory:
            source = Source(Path(directory).resolve())
            source.materialize(ENGINE)
            entry = source.root / "scripts/tk_sync/sync.py"
            if b"\nSYNC_REMOTE_PROTOCOL = 1\n" not in entry.read_bytes():
                raise ValueError("공식 리비전이 현재 파일 다운로드 방식을 지원하지 않습니다.")
            sys.path.insert(0, str(entry.parent))
            sys.dont_write_bytecode = True
            runpy.run_path(str(entry), run_name="__main__",
                           init_globals={"_REMOTE_SOURCE": source,
                                         "_SYNC_LAUNCHER": globals().get("_UPDATE_LAUNCHER", Path(__file__).resolve())})
    except (OSError, ValueError, KeyError, TypeError, HTTPException) as error:
        print(f"tk-sync 준비 실패: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
