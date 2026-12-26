#!/usr/bin/env python3
"""Tell the user about new versions of the external tools and models that skills use. Read-only.

  check_backends.py tk-video "Playwright CLI"   the tools this task uses, by skill or tool name
  check_backends.py --all                       every installed skill
  check_backends.py --all --now                 look everything up again, for a maintainer
  check_backends.py --npm-paths                 npm tools that run from another Node installation

Each skill lists its tools in backends.json. A tool is looked up when its checked_on date and the last
lookup on this computer are both at least 7 days old, and one new version is reported once. No output
means there is nothing to tell. A failed lookup never stops the task.

A project that tries another version keeps it in .tigerkit/backend-trials.json:
  {"trials": [{"name": "stable-diffusion.cpp", "version": "43c763e", "path": "/abs/sd-cli",
               "verify": ["/abs/sd-cli", "--version"]}]}
Active trials are printed first. The exit code is 1 when a trial cannot run, so nobody falls back silently.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

SKILLS = Path(__file__).resolve().parents[2]
DAYS = 7
KINDS = ("git", "npm", "pypi", "huggingface", "github-release", "tiger-audio")
HELD_BY = {"git": "revision", "github-release": "version"}  # what a tiger-audio hold names
LICENSES = {"license:apache-2.0", "license:mit"}
TODAY = datetime.datetime.now(datetime.timezone.utc).date()  # Hugging Face dates are UTC


def output(command, timeout=30, codes=(0,)):
    done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if done.returncode not in codes:
        raise ValueError((done.stderr or done.stdout).strip()[-200:] or f"{command[0]} failed")
    return done.stdout


def get(url, head=None):
    request = urllib.request.Request(url, headers={"Range": f"bytes=0-{head - 1}"} if head else {})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read(head) if head else response.read()


def numbers(version):
    return tuple(int(part) for part in re.findall(r"\d+", version)[:4])


def installed_version(item):
    if not shutil.which(item["installed"][0]):
        return None
    found = re.search(item.get("installed_pattern", r"(\d+(?:\.\d+)+)"), output(item["installed"]))
    if not found and "installed_pattern" in item:
        return None  # a list of tools without this one
    if not found:
        raise ValueError("설치된 버전을 읽지 못했습니다")
    return found[1]


# Each lookup returns the new version and a mark of what changed. The mark stays the same while later
# commits touch other files, so one change is reported once.


def newer_git(item):
    """The latest commit when the paths this skill uses differ from the pinned and the held commit."""
    source, paths, known = item["source"], item["path"], [item["revision"]]
    paths = [paths] if isinstance(paths, str) else paths
    if item.get("held"):
        known.append(item["held"]["revision"])
    latest = output(["git", "ls-remote", source, "HEAD"]).split()[0]
    if latest in known:
        return None
    with tempfile.TemporaryDirectory() as folder:
        git = ["git", "-C", folder]
        output([*git, "init", "-q"])
        output([*git, "remote", "add", "origin", source])
        output([*git, "fetch", "-q", "--depth", "1", "--filter=tree:0", "origin", latest, *known], 60)
        # A moved or deleted path prints nothing, which also counts as a change.
        trees = [[output([*git, "rev-parse", "--verify", "-q", f"{revision}:{path}"], codes=(0, 1)).strip() for path in paths]
                 for revision in (latest, *known)]
    if trees[0] in trees[1:]:
        return None
    return latest[:12], hashlib.sha256("".join(trees[0]).encode()).hexdigest()[:12]


def newer_release(item):
    """The latest version when it is above the version in use and the held one; None for a missing tool."""
    current = item.get("version") or installed_version(item)
    if current is None:
        return None
    if item["kind"] == "npm":
        latest = json.loads(get(f"https://registry.npmjs.org/{item['source']}/latest"))["version"]
    elif item["kind"] == "pypi":
        latest = json.loads(get(f"https://pypi.org/pypi/{item['source']}/json"))["info"]["version"]
    else:
        tags = re.findall(r"refs/tags/(\S+)", output(["git", "ls-remote", "--tags", "--refs", item["source"]]))
        latest = max((match[1] for tag in tags if (match := re.fullmatch(item["tag"], tag))), key=numbers)
    known = max(current, item.get("held", {}).get("version", "0"), key=numbers)
    return (latest, latest) if numbers(latest) > numbers(known) else None


def newer_model(item):
    """The latest commit of a model repository when a file in use changed or disappeared."""
    def blobs(revision):
        rows = json.loads(get(f"https://huggingface.co/api/models/{item['source']}/tree/{revision}?recursive=1"))
        return {row["path"]: row.get("lfs", row)["oid"] for row in rows if row["path"] in item["files"]}

    latest = json.loads(get(f"https://huggingface.co/api/models/{item['source']}"))["sha"]
    known = [item["revision"], *filter(None, [item.get("held", {}).get("revision")])]
    if latest in known or (files := blobs(latest)) in [blobs(revision) for revision in known]:
        return None
    return latest[:12], hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:12]


def gguf_shape(data):
    """Architecture and tensor count from the head of a GGUF file."""
    if data[:4] != b"GGUF":
        raise ValueError("not a GGUF file")
    tensors, pairs = struct.unpack("<QQ", data[8:24])
    at = 24

    def text():
        nonlocal at
        size, = struct.unpack_from("<Q", data, at)
        at += 8 + size
        return data[at - size:at].decode("utf-8", "replace")

    sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
    for _ in range(pairs):  # general.architecture comes first by convention; stop at the first list
        try:
            key = text()
            kind, = struct.unpack_from("<I", data, at)
        except struct.error:
            break
        at += 4
        if kind == 8:
            value = text()
            if key == "general.architecture":
                return value, tensors
        elif kind in sizes:
            at += sizes[kind]
        else:
            break
    return None, tensors


def available_memory():
    if platform.system() == "Linux":
        return int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) * 1024
    total, free = output(["/usr/sbin/sysctl", "-n", "hw.memsize", "kern.memorystatus_level"]).split()
    return int(total) * int(free) // 100


def new_quantized(rule, since):
    """Up to two GGUF files published since that date that the current runner should open and this computer can hold."""
    # ponytail: looks at repositories created after since; a new file in an older repository is missed.
    query = urllib.parse.urlencode([("filter", "base_model:quantized:" + rule["base"]), ("filter", "gguf"),
                                    ("sort", "createdAt"), ("direction", "-1"), ("limit", "100"), ("full", "true")])
    room, api = available_memory(), "https://huggingface.co/api/models"
    repos = [repo["id"] for repo in json.loads(get(f"{api}?{query}")) if repo["createdAt"][:10] >= since
             and not repo.get("gated") and LICENSES & set(repo.get("tags", []))]

    def fits(row):
        name, size = row["path"], row.get("size", 0)
        return (name.endswith(".gguf") and "-of-" not in name and rule.get("name", "").lower() in name.lower()
                and size != rule["bytes"]  # the file in use, or a copy of it
                and .3 < size / rule["bytes"] < 3  # otherwise another part of the model
                and size * 1.5 <= room)  # weights plus working memory

    def shape(found):
        size, repo, name = found
        return gguf_shape(get(f"https://huggingface.co/{repo}/resolve/main/{urllib.parse.quote(name)}", 65536))

    with ThreadPoolExecutor(8) as pool:
        trees = pool.map(lambda repo: json.loads(get(f"{api}/{repo}/tree/main?recursive=1")), repos)
        files = [(row["size"], repo, row["path"]) for repo, rows in zip(repos, trees) for row in rows if fits(row)][:20]
        found = [(size, f"{repo}/{name}") for (size, repo, name), seen in zip(files, pool.map(shape, files))
                 if seen == (rule["architecture"], rule["tensors"])]
    # A smaller file is a clear gain. A larger one may sound or look better, which only a test can show.
    found.sort(key=lambda row: (row[0] >= rule["bytes"], abs(row[0] - rule["bytes"])))
    return found[:2]


def tiger_audio_items(item):
    """The pins of the installed tiger-audio, which keeps its own list."""
    if not shutil.which(item["installed"][0]):
        return []
    engines = json.loads(output(item["installed"], 120, (0, 3)))["engines"]  # 3: some engine is incomplete
    if not all("sources" in engine for engine in engines.values()):
        raise ValueError("설치된 버전에는 엔진 점검 정보가 없습니다. /tk-update로 갱신하세요")
    return [{**source, "name": f"tiger-audio의 {name}", "checked_on": engine["checked_on"], "skill": item["skill"],
             **({"held": engine["held"]} if HELD_BY.get(source["kind"]) in engine.get("held", {}) else {})}
            for name, engine in engines.items() for source in engine["sources"]]


def look_up(item, since):
    lookup = {"git": newer_git, "huggingface": newer_model}.get(item["kind"], newer_release)
    news, lines = lookup(item), []
    if news:
        latest, mark = news
        current = item.get("revision", "")[:12] or item.get("version") or installed_version(item)
        lines.append((f"{key(item)}={mark}", f"{item['name']}: 새 버전 {latest} (지금 {current}, "
                      f"{item['checked_on']}에 점검). 영향은 확인하지 않았습니다."))
    if item.get("quantized"):
        rule = item["quantized"]
        for size, name in new_quantized(rule, since):
            lines.append((name, f"{item['name']}: 새 양자화판 {name} ({size / 1e9:.2f} GB, 지금 {rule['bytes'] / 1e9:.2f} GB). "
                          "지금 실행 도구로 열릴 것으로 보이며 품질은 확인하지 않았습니다."))
    return lines


def key(item):
    return "|".join((item["name"], item["kind"], item["source"]))


def load_items(root=SKILLS):
    return [{**item, "skill": path.parent.name} for path in sorted(root.glob("tk-*/backends.json"))
            for item in json.loads(path.read_text(encoding="utf-8"))["backends"]]


def problems(root=SKILLS):
    """Format errors and pins that code or documents repeat with another value, for release_check.py."""
    found = []
    code = {path: path.read_text(encoding="utf-8", errors="replace") for path in root.rglob("*")
            if path.suffix in (".py", ".sh", ".mjs", ".js") and path.is_file()}
    for item in load_items(root):
        where = f"{item['skill']}/backends.json {item.get('name', '?')}"
        needed = {"name", "kind", "source", "checked_on"} | {
            "git": {"revision", "path"}, "huggingface": {"revision", "files"}, "github-release": {"tag"},
            "tiger-audio": {"installed"}}.get(item.get("kind"), set())
        if item.get("kind") == "tiger-audio":
            needed -= {"checked_on"}
        missing = sorted(needed - item.keys())
        if missing or item["kind"] not in KINDS:
            found.append(f"{where}: {', '.join(missing) or 'kind'} 값을 확인하세요.")
            continue
        if item["kind"] in ("npm", "pypi", "github-release") and not {"version", "installed"} & item.keys():
            found.append(f"{where}: version이나 installed가 필요합니다.")
        if "checked_on" in item:
            try:
                future = datetime.date.fromisoformat(item["checked_on"]) > TODAY + datetime.timedelta(days=1)
            except ValueError:
                future = True
            if future:
                found.append(f"{where}: checked_on 날짜를 확인하세요.")
        if item.get("held") and not (item["held"].get("reason") and {"revision", "version"} & item["held"].keys()):
            found.append(f"{where}: held에는 검토한 버전과 reason이 필요합니다.")
        for value in filter(None, (item.get("revision"), item.get("digest"))):
            found += [f"{path.relative_to(root)}: {item['name']}의 고정값은 backends.json에서 읽으세요."
                      for path, text in code.items() if value in text]
        pins = ([f"{item['source']}=={item.get('version')}"] if item["kind"] == "pypi"
                else [Path(name).name for name in item.get("files", [])]
                or [item.get("version") or item.get("revision", "")[:7]])
        link = re.compile(re.escape(item["source"]) + r"/(?:blob|resolve|tree)/([^/)\s]+)")
        for name in item.get("pinned_in", []):
            path = root / item["skill"] / name
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            found += [f"{item['skill']}/{name}: backends.json의 {item['name']} {pin} 값이 없습니다."
                      for pin in pins if pin not in text]
            if item["kind"] == "huggingface":
                seen = link.findall(text)
                if name.endswith(".json"):
                    seen += [row["revision"] for row in json.loads(text)["files"]
                             if row.get("repo") == item["source"] and row["file"] in item["files"]]
                found += [f"{item['skill']}/{name}: {item['name']}의 리비전 {other[:12]}이 backends.json과 다릅니다."
                          for other in seen if other != item["revision"]]
    return found


def stale(root=SKILLS):
    limit = (TODAY - datetime.timedelta(days=DAYS)).isoformat()
    return [f"{item['skill']} {item['name']}: {item['checked_on']}에 점검" for item in load_items(root)
            if item.get("checked_on", "9") < limit]


def shows(version, text):
    """Whether a version appears whole. 0.1.2 is not 0.1.23, but a short commit may start a longer one."""
    end = r"(?![0-9A-Za-z-]|\.\d)" if "." in version else ""
    return re.search(r"(?<![0-9A-Za-z.])v?" + re.escape(version) + end, text) is not None


def check_trials(folder):
    """Print the versions this project tries. A trial that cannot run is an error, not a reason to use the old one."""
    records = [base / ".tigerkit/backend-trials.json" for base in (folder.resolve(), *folder.resolve().parents)]
    path, failed = next((record for record in records if record.is_file()), None), False
    if not path:
        return False
    for trial in json.loads(path.read_text(encoding="utf-8"))["trials"]:
        try:
            if not Path(trial["path"]).is_absolute() or not Path(trial["path"]).exists():
                raise ValueError("경로가 없습니다")
            if trial.get("verify") and not shows(trial["version"], output(trial["verify"], 120)):
                raise ValueError(f"실행 결과에 버전 {trial['version']}이 없습니다")
            print(f"시험 중: {trial['name']} {trial['version']} → {trial['path']} 경로로 실행하고 결과의 버전을 대조하세요.")
        except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
            failed = True
            print(f"시험 버전을 실행할 수 없습니다: {trial.get('name', '?')} ({error}). 기존 버전으로 바꾸지 말고 알리세요.")
    return failed


def npm_paths():
    """npm tools that run from outside this Node's global folder, which npm update -g does not touch."""
    root = Path(output(["npm", "root", "-g"]).strip()).resolve()
    for item in load_items():
        found = shutil.which(item["installed"][0]) if item["kind"] == "npm" and "installed" in item else None
        if found and root not in Path(found).resolve().parents:
            print(f"{item['name']} {installed_version(item)}은 다른 Node 아래에서 실행됩니다: {Path(found).resolve()}\n"
                  f"  지금 Node로 옮기려면: npm install -g {item['source']}@latest")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help="skill or tool names")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--now", action="store_true", help="ignore the 7 days and what was already reported")
    parser.add_argument("--npm-paths", action="store_true")
    parser.add_argument("--work", type=Path, default=Path.cwd(), help="folder of the project; its parents are searched for .tigerkit too (default: current)")
    args = parser.parse_args()
    if args.npm_paths:
        npm_paths()
        return 0
    if bool(args.names) == args.all:
        parser.error("give skill or tool names, or --all")
    items = load_items()
    unknown = [name for name in args.names if not any(name in (item["skill"], item["name"]) for item in items)]
    if unknown:
        parser.error("not in any backends.json: " + ", ".join(unknown))
    items = [item for item in items if args.all or {item["skill"], item["name"]} & set(args.names)]
    failed = check_trials(args.work)

    state_path = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "tiger-kit/backend-checks.json"
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        looked, reported = dict(state["looked"]), list(state["reported"])
    except (OSError, ValueError, KeyError, TypeError):
        looked, reported = {}, []
    limit = (TODAY - datetime.timedelta(days=DAYS)).isoformat()

    def last(item):
        return max(item.get("checked_on", ""), looked.get(key(item), ""))

    def attempt(action, item):
        try:
            return item, action(item), None
        except Exception as error:  # a broken reply must not stop the task either
            return item, None, error

    errors, told = [], False
    with ThreadPoolExecutor(8) as pool:
        due = [item for item in items if args.now or last(item) <= limit]
        lists = list(pool.map(lambda item: attempt(tiger_audio_items, item),
                              [item for item in due if item["kind"] == "tiger-audio"]))
        due = [item for item in due if item["kind"] != "tiger-audio"]
        for item, pins, error in lists:
            if error:
                errors.append((item, error))
                continue
            looked[key(item)] = TODAY.isoformat()
            due += [pin for pin in pins if args.now or last(pin) <= limit]
        for item, lines, error in pool.map(lambda item: attempt(lambda one: look_up(one, one["checked_on"] if args.now else last(one)), item), due):
            if error:
                errors.append((item, error))
                continue
            looked[key(item)] = TODAY.isoformat()
            for mark, line in lines:
                if args.now or mark not in reported:
                    print(line)
                    reported.append(mark)
                    told = True
    if told:
        print("작업을 마칠 때 이 갱신을 요청하는 상류 회고(tk-retro)를 만들지 한 줄로 제안하세요.")
    for item, error in errors:
        print(f"{item['name']}: 새 버전을 조회하지 못했습니다 ({error}). 지금 버전으로 진행합니다.", file=sys.stderr)
    if due or lists:
        try:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            fresh = state_path.with_suffix(f".{os.getpid()}.tmp")
            fresh.write_text(json.dumps({"looked": looked, "reported": sorted(set(reported))}, ensure_ascii=False, indent=1),
                             encoding="utf-8")
            fresh.replace(state_path)
        except OSError as error:
            print(f"조회 기록을 저장하지 못했습니다 ({error}).", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
