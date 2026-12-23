#!/usr/bin/env python3
"""단일 위임 대응표 도우미.

모델 추천 판단과 호스트 설정의 적용·검증은 SKILL.md의 대화형 절차가 담당한다.
"""
import argparse
import copy
import json
import os
import re
import stat
import tempfile
import hashlib
import math
import subprocess
import sys
from pathlib import Path

TIER_DESCRIPTIONS = {
    "light": "좁은 사실 수집, 탐색·분류, 기계적 검사",
    "standard": "구현과 독립 리뷰",
    "top": "아키텍처, 미지 문제 탐사와 연구",
    "visual": "모션·이미지·영상 기획, 제작과 시각 검증",
}
TIERS = tuple(TIER_DESCRIPTIONS)
PROVIDERS = ("anthropic", "openai", "google")
KNOWN_EFFORTS = frozenset(("low", "medium", "high", "xhigh", "max"))
DEFAULT_STANDARD_MIN_TOP_RATIO = 0.8
OVERRIDE_MISMATCH = "override와 실효값 불일치"


def standard_min_top_ratio(mapping):
    policy = mapping.get("recommendationPolicy", {})
    if not isinstance(policy, dict):
        raise ValueError("recommendationPolicy 형식 오류")
    ratio = policy.get("standardMinTopRatio", DEFAULT_STANDARD_MIN_TOP_RATIO)
    if type(ratio) not in (int, float) or not 0 < ratio <= 1 or not math.isfinite(ratio):
        raise ValueError("standardMinTopRatio는 0보다 크고 1 이하인 수여야 합니다")
    return ratio


def config_path():
    if os.environ.get("ROUTE_MODE_CONFIG"):
        return Path(os.environ["ROUTE_MODE_CONFIG"])
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "route-mode" / "routes.json"


def local_config_path():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    try:
        root = subprocess.run(["git", "-C", str(Path.cwd()), "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True, env=env, check=True).stdout.strip()
    except subprocess.CalledProcessError:
        raise ValueError("현재 디렉터리가 Git worktree 안에 없습니다") from None
    return safe_path(Path(root) / ".tigerkit" / "route.json")


def local_policy(path=None):
    p = safe_path(path or local_config_path())
    if not p.exists():
        return None
    data = read_json(p)
    if data.get("version") != 1 or data.get("policy") not in ("inherit", *TIERS):
        raise ValueError("로컬 위임 정책 형식 오류")
    return data["policy"]


def effective_tier(business_tier, *, delegation=False, path=None):
    if business_tier not in TIERS:
        raise ValueError("잘못된 업무 티어")
    if not delegation:
        return business_tier
    return local_policy(path) or business_tier


def set_local_policy(policy, path=None):
    if policy not in ("inherit", *TIERS):
        raise ValueError("잘못된 로컬 위임 정책")
    p = safe_path(path or local_config_path())
    p.parent.mkdir(parents=True, exist_ok=True)
    return atomic_write(p, (json.dumps({"version": 1, "policy": policy}, indent=2) + "\n").encode())


def clear_local_policy(path=None):
    p = safe_path(path or local_config_path())
    if p.exists():
        p.unlink()
    return p


def reset_user_mapping(path=None):
    p = safe_path(path or config_path())
    legacy = safe_path(p.parent / "modes.json")
    if not p.exists():
        return "user mapping preserved (legacy settings exist)" if legacy.exists() else "user mapping unchanged"
    data = read_json(p)
    if data.get("version") != 2:
        return "user mapping preserved (legacy migration required)"
    original = p.read_bytes()
    backup_config(p)
    if safe_path(p).read_bytes() != original:
        raise ValueError("조회 이후 사용자 대응표가 변경되었습니다")
    p.unlink()
    return "user mapping reset"


def owned_by_current_user(path, info):
    if os.name != "nt":
        return info.st_uid == os.getuid()

    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    command = (
        "$ErrorActionPreference = 'Stop'; "
        "$owner = (Get-Acl -LiteralPath $env:TIGERKIT_ROUTE_OWNER_PATH)"
        ".GetOwner([Security.Principal.SecurityIdentifier]); "
        "[Console]::WriteLine($owner.Equals([Security.Principal.WindowsIdentity]::GetCurrent().User))"
    )
    try:
        result = subprocess.run(
            [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
            env={**os.environ, "TIGERKIT_ROUTE_OWNER_PATH": str(path)},
            capture_output=True, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("Windows 파일 소유자를 확인할 수 없습니다") from None
    answer = result.stdout.strip()
    if result.returncode != 0 or answer not in (b"True", b"False"):
        raise ValueError("Windows 파일 소유자를 확인할 수 없습니다")
    return answer == b"True"


def safe_path(path):
    p = Path(path).expanduser().absolute()
    if ".." in p.parts:
        raise ValueError("상위 디렉터리 경로는 사용할 수 없습니다")
    for part in (*reversed(p.parents), p):
        try:
            info = part.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return p
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("심볼릭 링크 경로는 사용할 수 없습니다")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not owned_by_current_user(p, info):
        raise ValueError("사용자 소유 일반 파일만 사용할 수 있습니다")
    return p


def parse_json(raw):
    def unique(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("중복 JSON 키")
            out[k] = v
        return out
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def read_json(path):
    return parse_json(safe_path(path).read_bytes())


def atomic_write(path, data, mode=0o600, *, expected=None, create_only=False):
    p = safe_path(path)
    p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if p.exists():
        mode = stat.S_IMODE(p.stat().st_mode)
    fd, name = tempfile.mkstemp(prefix=".route-mode-", dir=p.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            if expected is not None and os.fstat(stream.fileno()).st_gid != expected.st_gid:
                os.fchown(stream.fileno(), -1, expected.st_gid)
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            safe_path(p)
            if expected is not None:
                # shortcut: same-user metadata changes after this check can race rename;
                # coordinate with other writers if concurrent profile edits are supported.
                check_profile_write(p, expected, replacement=stream.fileno())
        if create_only:
            os.link(name, p)
        else:
            os.replace(name, p)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return p


def profile_xattrs(libc, fd):
    import ctypes

    libc.flistxattr.argtypes = (ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    libc.fgetxattr.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p,
                              ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int)
    libc.flistxattr.restype = libc.fgetxattr.restype = ctypes.c_ssize_t

    def read_xattr(read, *args, options):
        size = read(*args, None, 0, *options)
        if size < 0:
            raise ValueError("프로필의 macOS 확장 속성을 읽을 수 없습니다")
        buffer = ctypes.create_string_buffer(size)
        if read(*args, buffer, size, *options) != size:
            raise ValueError("프로필의 macOS 확장 속성이 변경되었습니다")
        return buffer.raw

    names = read_xattr(libc.flistxattr, fd, options=(0,))
    return {name: read_xattr(libc.fgetxattr, fd, name, options=(0, 0))
            for name in names.split(b"\0") if name}


class ProtectedProvenance(ValueError):
    def __init__(self, attributes):
        super().__init__("프로필의 macOS 보호된 provenance 속성을 새 파일에 복사할 수 없습니다")
        self.attributes = attributes


def copy_profile_xattrs(libc, source, replacement):
    import ctypes

    original = profile_xattrs(libc, source)
    if original:
        libc.fcopyfile.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
        if libc.fcopyfile(source, replacement, None, 1 << 2) != 0:  # COPYFILE_XATTR
            raise ValueError("프로필의 macOS 확장 속성을 복사할 수 없습니다")
        os.fsync(replacement)
    copied = profile_xattrs(libc, replacement)
    if profile_xattrs(libc, source) == original:
        differences = {key for key in original.keys() | copied.keys()
                       if original.get(key) != copied.get(key)}
        if not differences:
            return
        if differences == {b"com.apple.provenance"} and b"com.apple.provenance" in original:
            raise ProtectedProvenance(original)
    raise ValueError("프로필의 macOS 확장 속성을 보존할 수 없습니다")


def write_codex_profile(path, original, updated, expected):
    try:
        atomic_write(path, updated, expected=expected)
    except ProtectedProvenance as protected:
        # macOS can omit the protected provenance attribute from replacement files.
        # Preserve the original inode. The caller has already saved a durable backup.
        import ctypes
        import fcntl

        libc = ctypes.CDLL(None, use_errno=True)
        check_profile_write(safe_path(path), expected)
        fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "r+b", buffering=0) as stream:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            current = os.fstat(fd)
            fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                      "st_size", "st_mtime_ns", "st_flags")
            if any(getattr(current, field) != getattr(expected, field) for field in fields):
                raise ValueError("프로필 조회 이후 파일이 변경되었습니다")
            check_profile_write(safe_path(path), current)
            if stream.read(len(original) + 1) != original or profile_xattrs(libc, fd) != protected.attributes:
                raise ValueError("프로필 조회 이후 내용 또는 확장 속성이 변경되었습니다")

            def unchanged(content):
                linked = safe_path(path).lstat()
                stream.seek(0)
                return ((linked.st_dev, linked.st_ino) == (current.st_dev, current.st_ino)
                        and stream.read(len(content) + 1) == content
                        and profile_xattrs(libc, fd) == protected.attributes)

            written = original
            try:
                stream.seek(0)
                count = stream.write(updated)
                written = updated[:count] + original[count:]
                if count != len(updated):
                    raise OSError("프로필의 전체 내용을 저장하지 못했습니다")
                stream.truncate()
                written = updated
                os.fsync(fd)
                if not unchanged(updated):
                    raise ValueError("프로필 저장 뒤 내용 또는 확장 속성이 달라졌습니다")
            except (OSError, ValueError):
                # An editor that does not use flock may have saved in the meantime.
                if written != original and unchanged(written):
                    stream.seek(0)
                    if stream.write(original) != len(original):
                        raise OSError("프로필 백업 내용의 전체 복원에 실패했습니다")
                    stream.truncate()
                    os.fsync(fd)
                raise


def check_profile_write(path, expected, *, replacement=None):
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns", "st_flags")
    if not stat.S_ISREG(expected.st_mode) or not expected.st_mode & stat.S_IWUSR:
        raise ValueError("프로필에 소유자 쓰기 권한이 없습니다")
    if sys.platform == "darwin":
        import ctypes
        import errno

        libc = ctypes.CDLL(None, use_errno=True)
        libc.acl_get_fd_np.argtypes = (ctypes.c_int, ctypes.c_int)
        libc.acl_get_fd_np.restype = ctypes.c_void_p
        libc.acl_free.argtypes = (ctypes.c_void_p,)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            # Darwin reports ENOENT when the open file has no extended ACL.
            ctypes.set_errno(0)
            acl = libc.acl_get_fd_np(fd, 0x100)  # ACL_TYPE_EXTENDED
            if acl:
                libc.acl_free(acl)
                raise ValueError("프로필에 macOS 확장 ACL이 있습니다")
            if ctypes.get_errno() != errno.ENOENT:
                raise ValueError("프로필의 macOS ACL을 확인할 수 없습니다")
            if replacement is not None:
                copy_profile_xattrs(libc, fd, replacement)
            current = os.fstat(fd)
            if any(getattr(current, field, None) != getattr(expected, field, None)
                   for field in fields):
                raise ValueError("프로필 조회 이후 파일이 변경되었습니다")
        finally:
            os.close(fd)
    current = path.lstat()
    if any(getattr(current, field, None) != getattr(expected, field, None) for field in fields):
        raise ValueError("프로필 조회 이후 파일이 변경되었습니다")


def save(data, path=None):
    p = safe_path(path or config_path())
    return atomic_write(p, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


def backup_config(path):
    from datetime import datetime, timezone
    p = safe_path(path or config_path())
    if p.exists():
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        atomic_write(p.parent / "backups" / ts / p.name, p.read_bytes())


def empty_mapping():
    return {"version": 2, "tiers": TIER_DESCRIPTIONS.copy(), "efforts": {},
            "providers": {}, "overrides": {}}


def _legacy_source(path):
    p = safe_path(path or config_path())
    old = safe_path(p.parent / "modes.json")
    return p if p.exists() and read_json(p).get("version") == 1 else old


def resolve_legacy(old, name, seen=()):
    """기존 extends를 펼친 실효 대응표를 변경 없이 계산한다."""
    if name not in old.get("modes", {}):
        raise ValueError(f"기존 모드를 찾을 수 없습니다: {name}")
    if name in seen:
        raise ValueError("기존 모드 extends 순환")
    mode = old["modes"][name]
    out = resolve_legacy(old, mode["extends"], seen + (name,)) if mode.get("extends") else {}
    for provider, tiers in mode.get("providers", {}).items():
        for tier, cell in tiers.items():
            out.setdefault(provider, {})[tier] = copy.deepcopy(cell)
    return out


def legacy_preview(old, selected=None):
    """활성 모드의 실효값과 수동 override를 보존한다."""
    name = selected or old.get("active")
    resolved = resolve_legacy(old, name)
    new = empty_mapping()
    new["tiers"] = copy.deepcopy(old.get("tiers", new["tiers"]))
    new["efforts"] = copy.deepcopy(old.get("efforts", new["efforts"]))
    new["providers"] = copy.deepcopy(resolved)
    marked = {}
    def mark_chain(mode_name):
        mode = old["modes"][mode_name]
        if mode.get("extends"):
            mark_chain(mode["extends"])
        marked.update(mode.get("overrides", {}))
    mark_chain(name)
    for provider, tiers in resolved.items():
        for tier, cell in tiers.items():
            key = f"{provider}.{tier}"
            if key in marked:
                new["overrides"][key] = copy.deepcopy(cell)
    if "efforts" not in old:
        for provider, tiers in resolved.items():
            new["efforts"][provider] = sorted({cell["effort"] for cell in tiers.values()})
    return new


def load_config(path=None):
    """(유효한 v2 또는 읽기 전용 v1 미리보기, 출처 정보). 파일은 생성하지 않는다."""
    p = safe_path(path or config_path())
    if p.exists():
        original = p.read_bytes()
        raw = parse_json(original)
        if raw.get("version") == 2:
            return raw, {"source": str(p), "legacy": False, "missing": False,
                         "original": original}
        if raw.get("version") == 1:
            return legacy_preview(raw), {"source": str(p), "legacy": True, "missing": False,
                                         "active": raw.get("active"), "modes": list(raw.get("modes", {}))}
        raise ValueError("지원하지 않는 대응표 버전")
    old = safe_path(p.parent / "modes.json")
    if old.exists():
        raw = read_json(old)
        if raw.get("version") != 1:
            raise ValueError("기존 파일이 v1 모드 형식이 아닙니다")
        return legacy_preview(raw), {"source": str(old), "legacy": True, "missing": False,
                                     "active": raw.get("active"), "modes": list(raw.get("modes", {}))}
    return empty_mapping(), {"source": str(p), "legacy": False, "missing": True}


def validate(data):
    errors, warnings = [], []
    try:
        standard_min_top_ratio(data)
    except ValueError as exc:
        errors.append(str(exc))
    if data.get("version") != 2 or "modes" in data or "active" in data:
        errors.append("단일 대응표 v2만 허용합니다")
    providers = data.get("providers")
    if not isinstance(providers, dict):
        errors.append("providers 형식 오류")
        return errors, warnings
    efforts = data.get("efforts", {})
    if not isinstance(efforts, dict):
        errors.append("efforts 형식 오류")
        return errors, warnings
    overrides = data.get("overrides", {})
    if not isinstance(overrides, dict):
        errors.append("overrides 형식 오류")
        return errors, warnings
    for provider, tiers in providers.items():
        if provider not in efforts or not isinstance(efforts[provider], list):
            errors.append(f"{provider}: effort 목록 없음")
            continue
        if not isinstance(tiers, dict):
            errors.append(f"{provider}: 티어 형식 오류")
            continue
        for tier, cell in tiers.items():
            if not isinstance(cell, dict) or not isinstance(cell.get("model"), str) or not cell["model"].strip() or not isinstance(cell.get("effort"), str):
                errors.append(f"{provider}.{tier}: 모델·effort 누락")
                continue
            if cell["effort"] not in efforts[provider]:
                errors.append(f"{provider}.{tier}: 지원 effort 목록과 불일치")
            if provider == "openai" and cell["model"] in ("luna", "terra", "sol"):
                warnings.append(f"{provider}.{tier}: 과거 별칭 {cell['model']} (카탈로그 대조 전 치환 금지)")
        for tier in set(tiers) - set(TIERS):
            errors.append(f"{provider}.{tier}: 알 수 없는 티어")
    for key, cell in overrides.items():
        provider, dot, tier = key.partition(".")
        if not dot or tier not in TIERS or provider not in providers or not isinstance(providers[provider], dict) or providers[provider].get(tier) != cell:
            stored = providers.get(provider)
            stored = stored.get(tier) if isinstance(stored, dict) else None
            shown = ["없음" if value is None else f"{value.get('model')} / {value.get('effort')}"
                     if isinstance(value, dict) else "형식 오류" for value in (stored, cell)]
            fix = f"--set {key}=<모델>:<effort>나 " if tier in TIERS and provider in {*PROVIDERS, *providers} else ""
            errors.append(f"{OVERRIDE_MISMATCH}: {key} (providers {shown[0]}, overrides {shown[1]}). "
                          f"사용자가 남길 값을 정한 뒤 apply에 {fix}--unset {key}를 지정해 고칩니다")
    return errors, warnings


def plan(data, provider, *, include_roles=True):
    if provider not in data["providers"] and provider not in PROVIDERS:
        raise ValueError(f"알 수 없는 공급자: {provider}. 쓸 수 있는 값: {', '.join(dict.fromkeys((*PROVIDERS, *data['providers'])))}")
    table = data["providers"].get(provider, {})
    rows = (["| 티어 | 맡는 일 | 저장된 모델 / effort | 출처 |", "|---|---|---|---|"]
            if include_roles else ["| 티어 | 저장된 모델 / effort | 출처 |", "|---|---|---|"])
    for tier in TIERS:
        cell = table.get(tier)
        model_effort = f"{cell['model']} / {cell['effort']}" if cell else "미설정"
        origin = "사용자 override" if f"{provider}.{tier}" in data.get("overrides", {}) else ""
        description = data.get("tiers", {}).get(tier, TIER_DESCRIPTIONS[tier])
        role = f" {description} |" if include_roles else ""
        rows.append(f"| {tier} |{role} {model_effort} | {origin} |")
    return "\n".join(rows)


def profile_summary(provider, table):
    """티어 프로필 파일의 모델·effort를 대응표와 대조한 한 줄. 파일은 읽기만 한다."""
    env, home, suffix = {"anthropic": ("CLAUDE_CONFIG_DIR", ".claude", "md"),
                         "openai": ("CODEX_HOME", ".codex", "toml")}[provider]
    try:
        folder = Path(os.environ.get(env) or Path.home() / home).expanduser() / "agents"
    except RuntimeError:
        return f"profile files: 확인 못함({env}의 홈 디렉터리를 찾을 수 없습니다)"
    same, notes = [], []
    for tier in TIERS:
        cell = table.get(tier)
        want = f"{cell['model']} / {cell['effort']}" if cell else "미설정"
        try:
            path = safe_path(folder / f"tier-{tier}.{suffix}")
            if not path.exists():
                if cell:
                    notes.append(f"{tier} 파일 없음")
                continue
            text = path.read_text(encoding="utf-8")
            if suffix == "toml":
                import tomllib
                found = tomllib.loads(text)
                values = found.get("model"), found.get("model_reasoning_effort")
            else:
                front = re.match(r"---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", text, re.S | re.M)
                if not front:
                    raise ValueError("frontmatter 없음")
                # YAML 해석기 없이 한 줄짜리 값만 읽는다. 여러 줄 값, 중복 키, 닫히지 않은 따옴표는 확인 못함으로 둔다.
                values = []
                for key in ("model", "effort"):
                    lines = re.findall(rf"^{key}[ \t]*:(.*(?:\n(?:[ \t]*\n)*[ \t]+\S.*)*)", front[1], re.M)
                    value = re.fullmatch(r"""[ \t]*(?:"([^"\n]*)"|'([^'\n]*)'|([^\s"'#]\S*))?(?:[ \t]+#[^\n]*)?\s*""",
                                         lines[0]) if len(lines) == 1 else None
                    if lines and not value:
                        raise ValueError(f"{key} 값 형식")
                    values.append(value and (value[1] or value[2] or value[3]))
            for value in values:
                if value is not None and not (isinstance(value, str) and re.fullmatch(r"[\w.:/@\[\]-]{1,100}", value)):
                    raise ValueError("model·effort 값 형식")
            have = " / ".join(value or "미지정" for value in values)
        except ImportError:
            notes.append(f"{tier} 확인 못함(Python 3.11 이상 필요)")
        except (OSError, ValueError, RecursionError) as error:
            reason = str(error) if type(error) is ValueError else type(error).__name__
            notes.append(f"{tier} 확인 못함({reason})")
        else:
            if have == want:
                same.append(tier)
            else:
                notes.append(f"{tier} 다름(프로필 {have}, 대응표 {want})")
    if same:
        notes.insert(0, f"{', '.join(same)} 일치")
    return f"profile files ({folder}): {'; '.join(notes) or '없음'}"


def edit(data, sets, unsets):
    if not sets and not unsets:
        raise ValueError("변경할 칸을 지정해야 합니다")
    updated = copy.deepcopy(data)
    updated.setdefault("efforts", {})
    updated.setdefault("overrides", {})
    touched = set()
    for item in sets:
        key, sep, value = item.partition("=")
        provider, dot, tier = key.partition(".")
        model, colon, effort = value.rpartition(":")
        if (not sep or not dot or provider not in {*PROVIDERS, *updated["providers"]}
                or tier not in TIERS or not colon or not model.strip() or key in touched):
            raise ValueError(f"잘못되거나 중복된 --set: {item}")
        efforts = updated["efforts"].setdefault(provider, [])
        if effort not in KNOWN_EFFORTS and effort not in efforts:
            raise ValueError(f"잘못되거나 중복된 --set: {item}")
        if provider == "openai" and model in ("luna", "terra", "sol"):
            raise ValueError("확인되지 않은 Codex 별칭을 새 설정에 저장할 수 없습니다")
        if tier == "visual":
            updated.setdefault("tiers", {}).setdefault(tier, TIER_DESCRIPTIONS[tier])
        touched.add(key)
        cell = {"model": model, "effort": effort}
        if effort not in efforts:
            efforts.append(effort)
        updated["providers"].setdefault(provider, {})[tier] = cell
        updated["overrides"][key] = cell
    for key in unsets:
        provider, dot, tier = key.partition(".")
        tiers = updated["providers"].get(provider, {})
        if key in touched or (tier not in tiers and key not in updated["overrides"]):
            raise ValueError(f"해제할 설정이 없거나 중복됨: {key}")
        touched.add(key)
        updated["overrides"].pop(key, None)
        tiers.pop(tier, None)
        if not tiers:
            updated["providers"].pop(provider, None)
    return updated


BEGIN, END = "<!-- TIGERKIT_ROUTE_MODE_BEGIN -->", "<!-- TIGERKIT_ROUTE_MODE_END -->"
OLD_BEGIN, OLD_END = "<!-- route-mode:begin -->", "<!-- route-mode:end -->"
GUIDANCE_MARKERS = (
    ("<!-- TIGERKIT_USER_GUIDANCE_BEGIN -->", "<!-- TIGERKIT_USER_GUIDANCE_END -->"),
    ("<!-- MTGVIM_SHARED_AGENT_BASE_START -->", "<!-- MTGVIM_SHARED_AGENT_BASE_END -->"),
    ("<!-- MTGVIM_FLUENT_KOREAN_START -->", "<!-- MTGVIM_FLUENT_KOREAN_END -->"),
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MARKDOWN_LINE = re.compile(r"[^\r\n]*(?:\r\n|[\r\n]|$)")
HTML_COMMENT_START = re.compile(r"^ {0,3}<!--")
HTML_TAG_START = re.compile(r"^ {0,3}</?[A-Za-z][A-Za-z0-9-]*(?=[ \t/>])")
RAW_HTML_START = re.compile(r"^ {0,3}<(script|pre|style|textarea)(?=[ \t>]|$)", re.I)


def rule_block(prefix="tier-"):
    n = {t: f"`{prefix}{t}`" for t in TIERS}
    return (f"{BEGIN}\n하위 에이전트에 위임할 때는 {n['light']}(좁은 사실 수집, 탐색·분류, 기계적 검사), "
            f"{n['standard']}(구현, 독립 리뷰), {n['top']}(아키텍처, 미지 문제 탐사·연구), "
            f"{n['visual']}(모션·이미지·영상 기획, 제작과 시각 검증) 중에서 고르고, "
            f"현재 호스트에 해당 프로필이 로드돼 있을 때 선택하며 모델·effort 인자를 따로 넘기지 않는다. "
            f"사용자 대응표에서 visual이 미설정이면 남아 있는 {n['visual']} 프로필을 무시하고 {n['top']}을 사용한다. "
            f"해당 프로필이 없으면 현재 호스트나 사용자가 정한 기존 위임 설정을 따른다.\n"
            f"예외: 현재 실행이 명시적으로 Ralphex 세션(TK_RALPH_SESSION=1)임을 확인했다면 "
            f"위 티어 대상 선택을 생략하고 자식에게 부모 모델 상속을 요청한다. "
            f"실행기 표식을 확인할 수 없다면 Ralph 세션이라고 추측하지 않는다.\n{END}\n")


def marker_span(text, start, end):
    begin_count, end_count = text.count(start), text.count(end)
    if begin_count == end_count == 0:
        return None
    if begin_count != 1 or end_count != 1 or text.index(start) >= text.index(end):
        raise ValueError(f"관리 마커가 손상됐거나 여러 개입니다: {start}")
    a, b = text.index(start), text.index(end)
    for position, marker in ((a, start), (b, end)):
        if ((position and text[position - 1] != "\n" and (position, text[0]) != (1, "\ufeff"))
                or text[position + len(marker):].partition("\n")[0] not in ("", "\r")):
            raise ValueError(f"관리 마커를 독립된 줄에 둡니다: {marker}")
    fence = None
    fence_indent = 0
    comment = False
    possible_html_block = False
    raw_html_end = None
    ambiguous_fence = False
    for match_line in MARKDOWN_LINE.finditer(text):
        offset = match_line.start()
        if offset > b:
            break
        if (fence or ambiguous_fence) and (offset == a or offset == b):
            raise ValueError("마크다운 코드 블록 안의 관리 마커를 변경할 수 없습니다")
        if comment and (offset == a or offset == b):
            raise ValueError("HTML 주석 안의 관리 마커를 변경할 수 없습니다")
        line = match_line.group()
        line_at_start = line.removeprefix("\ufeff") if offset == 0 else line
        if comment or (fence is None and HTML_COMMENT_START.match(line_at_start)):
            comment = "-->" not in line_at_start
            continue
        line_at_start = line_at_start.rstrip("\r\n")
        if not fence and raw_html_end is None and (raw := RAW_HTML_START.match(line_at_start)):
            raw_html_end = f"</{raw[1].lower()}>"
        if raw_html_end:
            ambiguous_fence |= FENCE.match(line_at_start) is not None
            if raw_html_end in line_at_start.lower():
                raw_html_end = None
                possible_html_block = False
            continue
        if not line_at_start.strip(" \t"):
            possible_html_block = False
        elif not fence and HTML_TAG_START.match(line_at_start):
            possible_html_block = True
        if fence and line_at_start.strip(" \t") and len(line_at_start) - len(line_at_start.lstrip(" ")) < fence_indent:
            ambiguous_fence = True
        if match := FENCE.match(line_at_start):
            delimiter, suffix = match.groups()
            indent = match.start(1)
            if fence is None and (delimiter[0] == "~" or "`" not in suffix):
                ambiguous_fence |= possible_html_block
                fence = delimiter
                fence_indent = indent
            elif fence and delimiter.startswith(fence) and not suffix.strip(" \t"):
                ambiguous_fence |= indent < fence_indent
                fence = None
    e = b + len(end)
    if text.startswith("\r\n", e):
        e += 2
    elif text.startswith("\n", e):
        e += 1
    return a, e


def rule_span_details(text):
    """Return an isolated route block and its marker version."""
    result = []
    for kind, start, end in (("current", BEGIN, END), ("old", OLD_BEGIN, OLD_END)):
        if span := marker_span(text, start, end):
            result.append((*span, kind))
    if len(result) > 1:
        raise ValueError("route-mode 이전/신규 표시가 동시에 존재합니다")
    rule = result[0] if result else None
    for start, end in GUIDANCE_MARKERS:
        other = marker_span(text, start, end)
        if rule and other and max(rule[0], other[0]) < min(rule[1], other[1]):
            raise ValueError("위임 규칙과 사용자 지침의 관리 구역이 겹칩니다")
    return rule


def rule_span(text):
    details = rule_span_details(text)
    return details[:2] if details else None


def rule_apply(path, action, host, prefix="tier-", config=None):
    """지침 파일에 위임 규칙 블록을 넣거나 뺀다. 바꾸기 전에 백업하고 적용 기록에 남긴다."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", host) or prefix not in ("tier-", ""):
        raise ValueError("잘못된 호스트 이름 또는 접두어")
    path = safe_path(path)
    original = path.read_bytes() if path.exists() else b""
    text = original.decode("utf-8")
    details = rule_span_details(text)
    span = details[:2] if details else None
    if action == "status":
        return "on" if span else "off"
    if action == "migrate":
        if not details or details[2] != "old":
            return "unchanged"
        a, b = span
        old_block = text[a:b]
        new_block = old_block.replace(OLD_BEGIN, BEGIN, 1).replace(OLD_END, END, 1)
        new = text[:a] + new_block + text[b:]
    elif action == "on":
        newline = "\r\n" if text.partition("\n")[0].endswith("\r") else "\n"
        block = rule_block(prefix).replace("\n", newline)
        new = text[:span[0]] + block + text[span[1]:] if span else \
            text + ("" if not text or text.endswith("\n") else newline) + block
    else:
        new = text[:span[0]] + text[span[1]:] if span else text

    if action in ("on", "migrate"):
        rule_span_details(new)
    if new == text:
        return "unchanged"
    root = safe_path(config or config_path()).parent
    journal = safe_path(root / "applied" / f"{host}.json")
    rec = read_json(journal) if journal.exists() else {}
    if not isinstance(rec, dict) or not isinstance(rec.get("rule", []), list):
        raise ValueError("적용 기록 형식 오류")
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    if action == "off" and span and span[0] == len(new) and new.endswith("\n"):
        trims = (2, 1) if new.endswith("\r\n") else (1,)
        for entry in reversed(rec.get("rule", [])):
            if entry.get("file") == str(path) and entry.get("action") == "on":
                for trim in trims:
                    restored = new[:-trim]
                    if entry.get("before_sha256") == hashlib.sha256(restored.encode()).hexdigest():
                        new = restored
                        break
                break
    backup = None
    if path.exists():
        backup = root / "backups" / ts / path.name
        atomic_write(backup, original)
    if (path.read_bytes() if path.exists() else b"") != original:
        raise ValueError("조회 이후 파일이 변경되었습니다")
    rec.setdefault("rule", []).append({"at": ts, "file": str(path), "action": action,
                                      "backup": str(backup) if backup else None,
                                      "before_sha256": hashlib.sha256(original).hexdigest(),
                                      "after_sha256": hashlib.sha256(new.encode()).hexdigest(), "status": "pending"})
    atomic_write(journal, (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode())
    atomic_write(path, new.encode())
    rec["rule"][-1]["status"] = "applied"
    atomic_write(journal, (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode())
    return action


def codex_catalog(home, *, codex_home=None):
    """Read the active provider's entire catalog without logging server output."""
    from queue import Empty, Queue
    import subprocess
    from threading import Thread
    from time import monotonic

    env = {**os.environ, "CODEX_HOME": str(codex_home)} if codex_home else None
    try:
        with subprocess.Popen(["codex", "app-server"], cwd=home, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as server:
            lines = Queue()
            def read():
                try:
                    for line in server.stdout:
                        lines.put(line)
                finally:
                    lines.put(None)
            Thread(target=read, daemon=True).start()
            deadline = monotonic() + 30
            request_id = 0

            def send(message):
                server.stdin.write((json.dumps(message) + "\n").encode())
                server.stdin.flush()

            def request(method, params):
                nonlocal request_id
                request_id += 1
                send({"id": request_id, "method": method, "params": params})
                while monotonic() < deadline:
                    line = lines.get(timeout=max(0, deadline - monotonic()))
                    if line is None:
                        break
                    message = json.loads(line)
                    if message.get("id") == request_id and "method" not in message:
                        return message["result"]
                raise ValueError

            try:
                request("initialize", {"clientInfo": {"name": "tigerkit_doctor", "version": "1"}})
                send({"method": "initialized"})
                catalog = set()
                cursors = set()
                params = {"includeHidden": True, "limit": 100}
                while True:
                    page = request("model/list", params)
                    if not isinstance(page["data"], list):
                        raise ValueError
                    for row in page["data"]:
                        model = row["model"]
                        efforts = row.get("supportedReasoningEfforts")
                        if not isinstance(model, str) or (efforts is not None and not isinstance(efforts, list)):
                            raise ValueError
                        for effort in efforts or []:
                            catalog.add((model, effort["reasoningEffort"]))
                    cursor = page["nextCursor"]
                    if cursor is None:
                        return catalog
                    if not isinstance(cursor, str) or not cursor or cursor in cursors:
                        raise ValueError
                    cursors.add(cursor)
                    params["cursor"] = cursor
            finally:
                server.kill()
    except (OSError, ValueError, TypeError, AttributeError, KeyError, Empty):
        raise RuntimeError("Codex model/list: unverified") from None


def read_codex_profile(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            raise ValueError("unsafe profile file")
        return stream.read(), info


def replace_codex_top_level_settings(source, profile, desired):
    import tomllib

    updated = source
    for key, value in desired.items():
        if key not in profile or profile[key] == value:
            continue
        pattern = rf"""(?m)^([ \t]*{key}[ \t]*=[ \t]*)(?:"(?:[^"\\\r\n]|\\[^\r\n])*"|(?P<literal>'[^'\r\n]*'))(?=[ \t]*(?:#|\r?$))"""
        def replace_value(match):
            literal = match["literal"] and "'" not in value and value.isprintable()
            encoded = f"'{value}'" if literal else json.dumps(value, ensure_ascii=False)
            return match[1] + encoded

        updated, count = re.subn(pattern, replace_value, updated, count=1)
        if count != 1:
            raise ValueError("unsupported formatting for managed key")
    if missing := {key: value for key, value in desired.items() if key not in profile}:
        newline = "\r\n" if "\r\n" in source else "\n"
        updated = "".join(f"{key} = {json.dumps(value, ensure_ascii=False)}{newline}"
                          for key, value in missing.items()) + updated
    if tomllib.loads(updated) != {**profile, **desired}:
        raise ValueError("profile contains unsupported managed key placement")
    return updated


def check_config_directory(directory):
    info = directory.lstat()
    if (not stat.S_ISDIR(info.st_mode) or not owned_by_current_user(directory, info)
            or info.st_mode & 0o022):
        raise ValueError(f"{directory}: 사용자 소유와 디렉터리 쓰기 권한을 확인하세요")


def codex_session_default(*, config, model, effort, approval, tier="top"):
    from datetime import datetime, timezone
    import tomllib

    home = Path.home()
    codex_home = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
    if not codex_home.is_absolute():
        raise ValueError("CODEX_HOME에 절대 경로를 지정해야 합니다")
    path = safe_path(codex_home / "config.toml")
    check_config_directory(next(folder for folder in path.parents if folder.exists()))
    backup_root = home / ".config" / "route-mode" / "backups"
    original, info = read_codex_profile(path) if path.exists() else (b"", None)
    source = original.decode("utf-8")
    try:
        current = tomllib.loads(source)
        desired = {"model": model, "model_reasoning_effort": effort}
        updated = replace_codex_top_level_settings(source, current, desired).encode("utf-8")
    except tomllib.TOMLDecodeError:
        raise ValueError("잘못된 Codex 설정 TOML 형식") from None

    fingerprint_input = [str(path), str(config), hashlib.sha256(original).hexdigest() if info else None, desired]
    if tier != "top":
        fingerprint_input.append(tier)
    fingerprint = hashlib.sha256(json.dumps(
        fingerprint_input, ensure_ascii=False).encode("utf-8")).hexdigest()
    if approval is not None and approval != fingerprint:
        raise ValueError("미리보기 이후 Codex 설정이나 적용할 모델·effort가 변경되었습니다")

    changed = original != updated
    if changed:
        if info is not None:
            safe_path(backup_root / "config.toml")
            for directory in (home, home / ".config", backup_root.parent, backup_root):
                if directory.exists():
                    check_config_directory(directory)
            check_profile_write(path, info)
            if hasattr(os, "listxattr") and os.listxattr(path, follow_symlinks=False):
                raise ValueError("Codex 설정의 확장 속성이나 ACL을 보존할 수 없습니다")
        try:
            supported = (model, effort) in codex_catalog(home, codex_home=codex_home)
        except RuntimeError:
            raise ValueError("Codex 모델 지원 미확인 (model/list)") from None
        if not supported:
            raise ValueError("Codex 카탈로그에서 지정한 모델·effort 조합을 확인할 수 없습니다")

    result = {"path": str(path), "before": {key: current.get(key) for key in desired},
              "after": desired, "approval": fingerprint, "changed": changed, "applied": False}
    if info is not None and changed:
        result["backup_root"] = str(backup_root)
    if approval is None:
        return result
    mapping, meta = load_config(config)
    errors, _ = validate(mapping)
    approved_tier = mapping["providers"].get("openai", {}).get(tier) if not errors else None
    if (meta["legacy"] or not approved_tier
            or (approved_tier["model"], approved_tier["effort"]) != (model, effort)):
        raise ValueError(f"저장된 Codex {tier}이 승인한 모델·effort와 일치하지 않습니다")
    if not changed:
        return result
    if info is None:
        atomic_write(path, updated, create_only=True)
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        backup = backup_root / stamp / path.name
        atomic_write(backup, original, create_only=True)
        if safe_path(backup).read_bytes() != original:
            raise ValueError("원본 백업 검증 실패")
        try:
            write_codex_profile(path, original, updated, info)
        except (OSError, ValueError) as exc:
            raise ValueError(f"{exc}. 원본 백업 {backup}") from exc
        result["backup"] = str(backup)
    if safe_path(path).read_bytes() != updated:
        raise ValueError("저장한 Codex 설정을 다시 읽어 확인하지 못했습니다")
    result["applied"] = True
    return result


def sync_codex_profiles(table, *, config, dry_run, create_missing=False, expected_profiles=None):
    if not table:
        return ["skip: no configured Codex tiers"], False
    from datetime import datetime, timezone
    home = Path.home()
    codex = home / ".codex"
    agents = codex / "agents"
    if os.environ.get("CODEX_HOME") and Path(os.environ["CODEX_HOME"]).expanduser() != codex:
        return ["skip: Codex CODEX_HOME override is outside the global sync target"], False
    override = safe_path(codex / "AGENTS.override.md")
    text = override.read_text(encoding="utf-8") if override.exists() else ""
    if not text.strip():
        guide = safe_path(codex / "AGENTS.md")
        text = guide.read_text(encoding="utf-8") if guide.exists() else ""
    managed = rule_span(text) is not None
    if not managed and not create_missing:
        return ["skip: Codex managed route rule absent"], False
    try:
        import tomllib
    except ImportError:
        raise RuntimeError("Codex profiles: unverified (Python 3.11+ required)") from None
    checked = {}
    if expected_profiles is not None:
        for tier in table:
            path = safe_path(agents / f"tier-{tier}.toml")
            if str(path) not in expected_profiles:
                raise ValueError("승인 뒤 프로필 대상이 바뀌었습니다")
            original, info = read_codex_profile(path) if path.exists() else (None, None)
            digest = hashlib.sha256(original).hexdigest() if original is not None else None
            if digest != expected_profiles[str(path)]:
                raise ValueError("승인 뒤 프로필 내용 또는 대상이 바뀌었습니다")
            checked[path] = (original, info)
    results = []
    failed = False
    catalog = None
    for tier in TIERS:
        if tier not in table:
            continue
        name = f"tier-{tier}"
        try:
            path = safe_path(agents / f"{name}.toml")
            exists = checked[path][0] is not None if expected_profiles is not None else path.exists()
            if exists:
                if not managed:
                    results.append(f"skip: {name} existing profile preserved without a managed route rule")
                    continue
            elif not create_missing:
                results.append(f"skip: {name} profile absent")
                continue
            for folder in (codex, agents):
                if folder == agents and not folder.exists():
                    if not dry_run:
                        folder.mkdir(mode=0o700)
                    continue
                info = folder.stat()
                if info.st_uid != os.getuid() or info.st_mode & 0o022:
                    raise ValueError(f"{folder}: 소유자 또는 그룹/다른 사용자 쓰기 권한을 확인하세요")
            if not exists:
                cell = table[tier]
                if catalog is None:
                    try:
                        catalog = codex_catalog(home)
                    except RuntimeError:
                        catalog = set()
                if (cell["model"], cell["effort"]) not in catalog:
                    results.append(f"{name}: unverified model/effort")
                    failed = True
                    continue
                if dry_run:
                    results.append(f"{name}: would create")
                    continue
                fields = {"name": name, "description": TIER_DESCRIPTIONS[tier],
                          "model": cell["model"], "model_reasoning_effort": cell["effort"],
                          "developer_instructions": "프로필 설명에 해당하는 위임 작업을 요청받은 범위와 권한 안에서 수행합니다."}
                content = "".join(f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in fields.items())
                fd, temp = tempfile.mkstemp(prefix=".route-mode-", dir=agents)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as stream:
                        stream.write(content)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.link(temp, path)
                finally:
                    os.unlink(temp)
                results.append(f"{name}: created")
                continue
            original, info = checked[path] if expected_profiles is not None else read_codex_profile(path)
            source = original.decode("utf-8")
            profile = tomllib.loads(source)
            if profile.get("name") != name or not all(
                isinstance(profile.get(key), str) and profile[key].strip()
                for key in ("description", "developer_instructions", "model", "model_reasoning_effort")
            ):
                results.append(f"skip: {name} user profile does not match the managed tier")
                continue
            cell = table[tier]
            desired = {"model": cell["model"], "model_reasoning_effort": cell["effort"]}
            updated = replace_codex_top_level_settings(source, profile, desired)
            if updated == source:
                results.append(f"{name}: unchanged")
                continue

            check_profile_write(path, info)
            if catalog is None:
                try:
                    catalog = codex_catalog(home)
                except RuntimeError:
                    catalog = set()
            if (cell["model"], cell["effort"]) not in catalog:
                results.append(f"{name}: unverified model/effort")
                failed = True
                continue
            if dry_run:
                results.append(f"{name}: would update")
                continue
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            backup = config.parent / "backups" / stamp / path.name
            atomic_write(backup, original)
            try:
                write_codex_profile(path, original, updated.encode("utf-8"), info)
            except (OSError, ValueError) as exc:
                raise ValueError(f"{exc}; 원본 백업 {backup}") from exc
            results.append(f"{name}: updated")
        except (OSError, ValueError) as exc:
            reason = str(exc) if not isinstance(exc, tomllib.TOMLDecodeError) else "잘못된 TOML 형식"
            results.append(f"{name}: failed profile validation or write ({reason})")
            failed = True
    return results, failed


def main(argv=None):
    ap = argparse.ArgumentParser(prog="route_mode", description="사용자 대응표와 worktree 위임 정책")
    ap.add_argument("--config", help="단일 대응표 (기본: $ROUTE_MODE_CONFIG 또는 ~/.config/route-mode/routes.json)")
    sub = ap.add_subparsers(dest="cmd")
    status = sub.add_parser("status", help="사용자 대응표와 출처 조회 (읽기 전용)")
    status.add_argument("--provider")
    status.add_argument("--host")
    status.add_argument("--rule-file")
    profiles = sub.add_parser("codex-profiles", help="기존 Codex 위임 티어 프로필 점검")
    profiles.add_argument("--apply", action="store_true")
    profiles.add_argument("--create-missing", action="store_true")
    profiles.add_argument("--tier", action="append", choices=TIERS)
    profile_state = profiles.add_mutually_exclusive_group()
    profile_state.add_argument("--snapshot", action="store_true", help="대응표와 대상 프로필의 승인용 지문 출력")
    profile_state.add_argument("--expected-state", help="미리 확인한 대상 지문 JSON")
    defaults = sub.add_parser("codex-session-default", help="새 Codex 세션의 모델·effort 미리보기 및 승인 후 적용")
    defaults.add_argument("--tier", choices=("standard", "top"), default="top")
    defaults.add_argument("--model", required=True)
    defaults.add_argument("--effort", required=True)
    defaults.add_argument("--apply", metavar="APPROVAL_SHA256")
    sub.add_parser("effective", help="저장된 사용자 대응표 출력 (읽기 전용 JSON)")
    resolve = sub.add_parser("resolve", help="실제 위임 경계에서 업무 티어를 적용")
    resolve.add_argument("--tier", required=True, choices=TIERS)
    resolve.add_argument("--delegation", action="store_true")
    for policy in ("inherit", *TIERS, "clear", "reset"):
        sub.add_parser(policy, help="로컬 위임 정책 변경" if policy in ("inherit", *TIERS, "clear")
                      else "사용자 대응표 override 초기화")
    sub.add_parser("path", help="설정 및 레거시 파일 위치 확인")
    sub.add_parser("validate", help="단일 대응표와 별칭 검사 (읽기 전용)")
    p = sub.add_parser("plan", help="공급자별 단일 대응표 비교")
    p.add_argument("--provider", required=True)
    a = sub.add_parser("apply", help="승인된 모델·effort 변경만 저장 (호스트 파일 미변경)")
    a.add_argument("--set", action="append", default=[], metavar="PROVIDER.TIER=MODEL:EFFORT")
    a.add_argument("--unset", action="append", default=[], metavar="PROVIDER.TIER")
    m = sub.add_parser("migrate", help="기존 활성 모드에서 단일 대응표로 읽기 전용 미리보기 또는 승인 후 이전")
    m.add_argument("--source", help="기존 modes.json의 정확한 경로")
    m.add_argument("--select-mode", help="활성 모드 외의 모드를 명시적으로 선택할 때만 지정")
    m.add_argument("--save", action="store_true", help="승인 후 새 파일에 저장")
    m.add_argument("--accept-inactive-modes", action="store_true", help="사용하지 않는 과거 모드의 미이전 승인")
    r = sub.add_parser("rule", help="사용자 지침의 위임 규칙 블록 관리")
    r.add_argument("action", choices=["on", "off", "status", "migrate"])
    r.add_argument("--file", required=True)
    r.add_argument("--host", default="unknown")
    r.add_argument("--prefix", default="tier-")
    args = ap.parse_args(argv)
    if args.cmd is None:
        args.cmd = "status"
        args.provider = args.host = args.rule_file = None
    if args.cmd in ("inherit", *TIERS):
        print(set_local_policy(args.cmd))
        return 0
    if args.cmd == "clear":
        print(clear_local_policy())
        return 0
    if args.cmd == "reset":
        print(reset_user_mapping(args.config or config_path()))
        return 0
    if args.cmd == "resolve":
        print(effective_tier(args.tier, delegation=args.delegation))
        return 0
    if args.cmd == "rule":
        print(rule_apply(args.file, args.action, args.host, args.prefix, args.config))
        return 0
    pth = safe_path(args.config or config_path())
    if args.cmd == "codex-session-default":
        result = codex_session_default(config=pth, model=args.model, effort=args.effort,
                                       approval=args.apply, tier=args.tier)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    if args.cmd == "migrate":
        source = safe_path(args.source or _legacy_source(pth))
        if not source.exists():
            raise ValueError("기존 modes.json을 찾을 수 없습니다")
        raw = read_json(source)
        if raw.get("version") != 1:
            raise ValueError("v1 모드 설정만 이전할 수 있습니다")
        name = args.select_mode or raw.get("active")
        candidate = legacy_preview(raw, name)
        errors, warnings = validate(candidate)
        print(f"source: {source}\nselected legacy mode: {name}")
        print("legacy modes (only selected mode will be migrated):", ", ".join(raw["modes"]))
        for provider in candidate["providers"]:
            print("\n" + provider + "\n" + plan(candidate, provider))
        for message in errors + warnings:
            print(("ERROR " if message in errors else "WARN ") + message)
        if errors:
            return 1
        if args.save:
            if not args.accept_inactive_modes and any(mode != name for mode in raw["modes"]):
                raise ValueError("사용하지 않는 기존 모드가 있습니다. 이전 대상과 미이전 범위를 승인받아야 합니다")
            if pth.exists():
                raise ValueError("새 단일 대응표 파일이 이미 있습니다. 덮어쓰지 않습니다")
            # 원본은 그대로 보존하며 별도 지속 백업도 생성합니다.
            from datetime import datetime, timezone
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            backup_name = source.parent / "backups" / f"legacy-modes-{stamp}.json"
            original = source.read_bytes()
            atomic_write(backup_name, original)
            if pth.exists() or source.read_bytes() != original:
                raise ValueError("이전 시작 이후 원본이나 대상이 변경되었습니다")
            print("saved:", save(candidate, pth))
        return 0
    data, meta = load_config(pth)
    if args.cmd in ("effective", "codex-profiles"):
        if meta["legacy"]:
            raise ValueError("migration required")
        result = data
        errors, _ = validate(result)
        if errors:
            raise ValueError("; ".join(errors))
        if args.cmd == "codex-profiles":
            table = result["providers"].get("openai", {})
            if args.tier:
                if missing := set(args.tier) - table.keys():
                    raise ValueError("미설정 Codex 티어: " + ", ".join(sorted(missing)))
                table = {tier: table[tier] for tier in args.tier}
            effective = (json.dumps(result, ensure_ascii=False) + "\n").encode()
            table_digest = hashlib.sha256(effective).hexdigest()
            if args.snapshot:
                if args.apply:
                    raise ValueError("--snapshot은 읽기 전용입니다")
                agents = Path.home() / ".codex" / "agents"
                fingerprints = {}
                for tier in table:
                    path = safe_path(agents / f"tier-{tier}.toml")
                    original, _ = read_codex_profile(path) if path.exists() else (None, None)
                    fingerprints[str(path)] = (hashlib.sha256(original).hexdigest()
                                               if original is not None else None)
                print(json.dumps({"table": table_digest, "profiles": fingerprints}))
                return 0
            expected_profiles = None
            if args.expected_state is not None:
                expected = json.loads(args.expected_state)
                if expected.get("table") != table_digest:
                    raise ValueError("승인 뒤 유효 모델 대응표가 바뀌었습니다")
                expected_profiles = dict(expected["profiles"])
            rows, failed = sync_codex_profiles(table, config=pth, dry_run=not args.apply,
                                               create_missing=args.create_missing,
                                               expected_profiles=expected_profiles)
            print("; ".join(rows))
            return int(failed)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    errors, warnings = validate(data)
    if args.cmd in ("status", "path", "validate"):
        print(f"config: {meta['source']}")
        print("state:", "legacy preview - migration required" if meta["legacy"] else ("not configured" if meta["missing"] else "saved single mapping"))
        if meta["legacy"]:
            print("legacy active:", meta["active"], "| unused:", ", ".join(m for m in meta["modes"] if m != meta["active"]))
    # override 불일치는 apply로 고치므로, 그것만 남았으면 바꾼 뒤의 대응표를 아래에서 검사한다.
    if args.cmd != "apply" or not all(message.startswith(OVERRIDE_MISMATCH) for message in errors):
        for message in errors + warnings:
            print(("ERROR " if message in errors else "WARN ") + message)
        if errors:
            return 1
    if args.cmd == "status":
        try:
            policy_path = local_config_path()
            requested = local_policy(policy_path)
        except ValueError as error:
            if str(error) != "현재 디렉터리가 Git worktree 안에 없습니다":
                raise
            print("local policy path: unavailable (not inside a Git worktree)")
            requested = None
        else:
            print("local policy path:", policy_path, "(worktree)")
        print("requested local policy:", requested or "inherit (absent)")
        print("effective local policy:", ("session model/effort (unverified)" if requested == "inherit" else requested)
              if requested else "business tier at delegation")
        print("host support: unverified; actual delegated model/effort: unverified")
        providers = [args.provider] if args.provider else dict.fromkeys((*PROVIDERS, *data["providers"]))
        for index, provider in enumerate(providers):
            print("\nprovider:", provider, "\n" + plan(data, provider, include_roles=index == 0))
            if provider in ("anthropic", "openai"):
                print(profile_summary(provider, data["providers"].get(provider, {})))
        if args.host:
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.host):
                raise ValueError("잘못된 호스트")
            rec = safe_path(pth.parent / "applied" / f"{args.host}.json")
            print("application record:", "present" if rec.exists() else "absent")
        if args.rule_file:
            print("managed rule marker:", rule_apply(args.rule_file, "status", args.host or "unknown"))
        print("unverified: profile load, selection rule, "
              f"effective model/effort ({', '.join(TIERS)})")
    elif args.cmd == "path":
        print("destination:", pth)
    elif args.cmd == "validate":
        print("OK" if not meta["legacy"] else "MIGRATION REQUIRED")
        return 1 if meta["legacy"] else 0
    elif args.cmd == "plan":
        print(plan(data, args.provider))
    elif args.cmd == "apply":
        if meta["legacy"]:
            raise ValueError("기존 사용자 설정 이전 승인이 필요합니다. migrate를 먼저 사용하세요")
        updated = edit(data, args.set, args.unset)
        errs, warns = validate(updated)
        if errs:
            raise ValueError("; ".join(errs))
        for w in warns:
            print("WARN", w)
        before = meta.get("original")
        if (pth.read_bytes() if pth.exists() else None) != before:
            raise ValueError("조회 이후 사용자 설정이 변경되었습니다")
        backup_config(pth)
        if (pth.read_bytes() if pth.exists() else None) != before:
            raise ValueError("조회 이후 사용자 설정이 변경되었습니다")
        print("saved:", save(updated, pth))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, TypeError, KeyError, AttributeError, json.JSONDecodeError) as error:
        print(f"ERROR {error}", file=sys.stderr)
        sys.exit(1)
