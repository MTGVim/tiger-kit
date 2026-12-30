#!/usr/bin/env python3
"""Count what recent Claude Code and Codex sessions of this repository read, ran, failed on and spent. Read-only."""
import argparse
import collections
import json
import os
import re
import statistics
import subprocess
import time
from pathlib import Path

SKIP = {"cd", "echo", "true", "false", "if", "then", "else", "fi", "for", "while", "do", "done", "export", "exit",
        "set", "[", "{", "}"}
# One alternative per piece of shell text that is data or hides data, leftmost first: an escaped character, a
# quoted string ($'…' and "…" may hold an escaped quote, and "…" a `$(…)` with quoted strings of its own), a
# comment, and last a quote left without its pair, which takes the rest with it. Each alternative is chosen by
# the next one or two characters (`$(` against a lone `$`), so a string that does not close fails once instead
# of being retried in every other reading.
DOUBLE = r'"(?:\\.|[^"\\])*"'
QUOTED = re.compile(r"\\.|\$'(?:\\.|[^'\\])*'|'[^']*'"
                    r'|"(?:\\.|\$\((?:\\.|' + DOUBLE + r'|[^()"\\])*\)|\$(?!\()|[^"\\$])*"'
                    r"|(?<!\S)#[^\n]*|['\"].*", re.S)
HEREDOC = re.compile(r"(<<-?\s*\\?(['\"]?)([\w.-]+)\2[^\n]*)\n(?:.*?\n)?[ \t]*\3[ \t]*$", re.S | re.M)
# A value after one of these flags is hidden whatever it looks like.
GUARDED = re.compile(r"--?[\w-]*(?:pass|token|secret|key|auth|cred)[\w-]*", re.I)
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
SHA = re.compile(r"(?<![0-9A-Za-z])(?=[a-f]*[0-9])(?=[0-9]*[a-f])[0-9a-f]{7,40}(?![0-9A-Za-z])", re.I)
FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
SHELL = ("Bash", "exec")  # the tools whose calls fill the command table: Claude Code's shell, Codex's scripts
JS_STRING = re.compile(r"""`(?:\\.|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)
CMD_KEY = re.compile(r"""\bcmd["']?\s*:\s*\Z""")
# What a program is called: a name, or a path to one (`./x`, `~/x`, `$S/x`). Not a quote, a brace or `.method`.
PROGRAM = re.compile(r"(?:[A-Za-z_~/$]|\.[\w.]*/)[\w.+~/$-]*", re.ASCII)
ERROR = re.compile(r"(?:traceback|usage:|fatal:|error:|tk-[a-z-]+:|\w+Error:"
                   r"|\S+: .*(?:error|not found|no such file|denied|cannot|invalid|unknown))", re.I)


def git(repo, *args: str) -> str:
    # Without the variables that point git at one repository whatever folder it is asked about (set inside hooks).
    env = {key: value for key, value in os.environ.items()
           if key not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_PREFIX")}
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL, text=True, timeout=30,
                                   env=env)


def checkout(folder: str):
    # (top as git names it, the repository's shared git directory, folder's path below top)
    top, shared, inside = git(
        folder, "rev-parse", "--show-toplevel", "--git-common-dir", "--show-prefix").split("\n")[:3]
    return top, os.path.realpath(os.path.join(folder, shared)), inside.rstrip("/")


def encode(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", path)  # how Claude Code spells a working directory as a project folder


def no_heredocs(command: str) -> str:
    while True:  # again for a second heredoc opened on the same line
        cut = HEREDOC.sub(r"\1", command)
        if cut == command:
            return command
        command = cut


def unquote(text: str) -> str:
    def swap(found):
        token = found[0]
        if token[0] == "#" or token == "\\\n":
            return ""
        return token if token[0] == "\\" else "'…'"
    return QUOTED.sub(swap, text)


def mask(word: str) -> str:
    # Shapes only, after unquote(): a word with an escape left in it, a URL, a value after = or ?, home, ids,
    # SHAs (also inside a longer word) and long tokens never reach the output.
    # ponytail: a short unquoted argument (`-p hunter2`) is indistinguishable from a file name and stays unless
    # its flag is GUARDED; the output says so.
    if "\\" in word:
        return "'…'"
    if "://" in word:
        return "<url>"
    word = re.sub(r"([=?]).+", r"\1…", word.replace(str(Path.home()), "~"))
    if len(word) >= 20 and re.fullmatch(r"[\w+/-]+", word) and all(
            re.search(kind, word) for kind in ("[0-9]", "[a-z]", "[A-Z]")):
        return "<id>"
    lead, last = ("…/", word.rsplit("/", 1)[-1]) if len(word) > 48 and "/" in word else ("", word)
    if len(last) > 48:
        return lead + "<long>"
    if len(last) >= 20 and re.fullmatch(r"[\w+-]+", last) and re.search(r"\d", last) and re.search(r"[A-Za-z]", last):
        return lead + "<id>"
    return lead + re.sub(r"(?<![A-Za-z])\d+|\d{3,}", "N", SHA.sub("<sha>", UUID.sub("<id>", last)))


def masked(words: list) -> str:
    return " ".join("'…'" if at and GUARDED.fullmatch(words[at - 1]) else mask(word) for at, word in enumerate(words))


def shapes(command: str, strict: bool = False):
    # Heredoc bodies, quoted text and comments are data, not commands. Of a pipeline only its first command
    # counts (the `| head`, `| cut` after it are output trimming), and the first six words name the command.
    # ponytail: split on separators (`$(`, parentheses and backticks too), not a shell grammar; `case` arms
    # and arithmetic give odd shapes. strict (text that is only probably shell: js_commands) keeps a part only
    # when its first word reads like a program.
    for part in re.split(r"&&|\|\||\$\(|[;\n()`]", unquote(no_heredocs(command))):
        words = part.split("|")[0].split()
        while words and re.match(r"\w+=", words[0]):
            words.pop(0)
        if words and words[0] not in SKIP and (not strict or PROGRAM.fullmatch(words[0])):
            yield masked(words[:6])


def js_commands(source: str) -> str:
    # Codex runs shell text from a JavaScript program. Taken as shell text: the string right after a `cmd:` key
    # (`tools.exec_command({cmd:"…"})`) and every template literal (a runner stored earlier is called with one).
    # Any other string is data (a message, a replacement, a heredoc body added piece by piece) and is left out.
    # ponytail: no JavaScript grammar. A template literal that holds a Python body or prose still reads as
    # commands (shapes(strict) drops the parts that do not start like a program), a command kept in a variable
    # is missed, and a quote in a comment can pair up wrongly.
    parts = []
    for found in JS_STRING.finditer(source):
        if found[0][0] == "`" or CMD_KEY.search(source, max(0, found.start() - 16), found.start()):
            # escapes read as JavaScript reads them in either kind of string, so a heredoc written with `\n`
            # has its lines and no_heredocs() can drop its body
            parts.append(re.sub(r"\\(.)", lambda escaped: {"n": "\n", "t": "\t"}.get(escaped[1], escaped[1]),
                                found[0][1:-1]))
    return "\n".join(parts)


def shell(tool, data: dict):
    # The shell text of a call, or None: its command as written, or what js_commands() reads from the script
    # of a Codex exec call (only probably shell, so its shapes are read strict).
    text = data.get("input") if tool == "exec" else data.get("command")
    return None if not isinstance(text, str) else js_commands(text) if tool == "exec" else text


def full_reads(name, data: dict):
    # Whole-file reads only: Read without offset/limit, and `cat <file>.md` outside quoted text whose output
    # reaches the reader as it is. Not one piped on (`| head`, `| wc -l`) or sent to a file or /dev/null;
    # `2>…` moves only the errors, and `||` is not a pipe.
    if name == "Read" and isinstance(data.get("file_path"), str) and not data.get("offset") and not data.get("limit"):
        yield data["file_path"]
    if name in SHELL and shell(name, data) is not None:
        text = re.sub(r"(?<![\w.-])2>(?:&1|\s*[^\s|;&<>]+)", "", unquote(no_heredocs(shell(name, data))))
        for found in re.finditer(r"\bcat\s+([^|;&<>\n]+)(\|\||&>|[|>])?", text):
            if found[2] in (None, "||"):
                yield from (word for word in found[1].split() if word.endswith(".md"))


def tracked_doc(path: str, sizes: dict, roots: list, ran=None):
    # Which tracked file a read path names, or None. A path under a checkout of this repository (longest root
    # first) is its path there. Any other absolute path counts only as a copy of a skill file, by its whole path
    # from a `skills/` component on (an installed copy); the rest belongs to another project. A relative path
    # cannot be resolved because the log does not record `cd`, so it counts only when it stays inside (no `..`)
    # and its longest suffix names exactly one tracked file. With --docs the documents are another repository's
    # than the one the sessions ran in (`ran`, its checkouts): a relative path, or one under those checkouts and
    # not under a checkout of the documents' repository, is the sessions' own file and never a document.
    if path.startswith("~/"):
        path = str(Path.home()) + path[1:]
    for root in roots:
        if path.startswith(root + "/"):
            return path[len(root) + 1:] if path[len(root) + 1:] in sizes else None
    if ran is not None and (not path.startswith("/") or any(path.startswith(root + "/") for root in ran)):
        return None
    if path.startswith("/"):
        return next((path[found.end():] for found in re.finditer(r"/(?=skills/)", path)
                     if path[found.end():] in sizes), None)
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if ".." in parts or path.startswith("~"):
        return None
    for start in range(len(parts)):
        tail = "/".join(parts[start:])
        hits = [doc for doc in sizes if doc == tail or doc.endswith("/" + tail)]
        if hits:
            return hits[0] if len(hits) == 1 else None
    return None


def plain(content) -> str:
    return content if isinstance(content, str) else "\n".join(
        item.get("text", "") for item in content or [] if isinstance(item, dict) and isinstance(item.get("text"), str))


def error_line(content) -> str:
    text = plain(content)
    # The first line that reads like an error, else the first line (`Exit code N` for a failed command).
    lines = [line.strip() for line in text.splitlines() if line.strip()] or ["(출력 없음)"]
    hit = next((line for line in lines if ERROR.match(line)), lines[0])
    return " ".join(mask(word) for word in unquote(hit).split())[:100]


def called(pattern, records) -> bool:
    # Does a tool call input (command, path, skill name) of these records hold the pattern?
    return any(pattern.search(str(value)) for found in records for _, data in found[0].values()
               for value in data.values())


def read_log(path: Path):
    # The same call is logged twice (assistant line and api-request-blob line), so calls key on the tool_use id
    # and usage on the message id. What the model wrote (thinking, text) has no id of its own: it counts
    # once per message id and body, and the copy without a message id not at all.
    calls, failures, usage, cwds, results, written, said = {}, {}, {}, set(), {}, collections.Counter(), set()
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if '"tool_use"' not in line and '"tool_result"' not in line and '"usage"' not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            message = record.get("message") if isinstance(record, dict) else None
            if not isinstance(message, dict):
                continue
            if isinstance(record.get("cwd"), str):
                cwds.add(record["cwd"].rstrip("/"))
            if isinstance(message.get("usage"), dict) and message.get("id"):
                usage[message["id"]] = message["usage"]
            content = message.get("content")
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("id"):
                    data = block.get("input")
                    calls.setdefault(block["id"], (block.get("name"), data if isinstance(data, dict) else {}))
                elif block.get("type") == "tool_result" and block.get("tool_use_id"):
                    results.setdefault(block["tool_use_id"], len(plain(block.get("content"))))
                    if block.get("is_error"):
                        failures.setdefault(block["tool_use_id"], error_line(block.get("content")))
                elif block.get("type") in ("thinking", "text") and message.get("id"):
                    body = block.get(block["type"])
                    key = (message["id"], block["type"], body)
                    if isinstance(body, str) and key not in said:
                        said.add(key)
                        written[block["type"]] += len(body)
    return calls, failures, usage, cwds, results, written


def codex_failure(text: str):
    # What the first command that ended non-zero printed, as error_line() reads it; None when all ended zero.
    code = re.search(r'"exit_code":\s*(-?[1-9]\d*)', text)
    if not code:
        return None
    printed = re.search(r'"output":\s*("(?:\\.|[^"\\])*")', text[code.end():])
    try:
        printed = json.loads(printed[1]) if printed else ""
    except ValueError:
        printed = ""
    return error_line(printed if printed.strip() else f"Exit code {code[1]}")


def read_codex(path: Path):
    # One rollout file is one thread: a session, or a subagent of the session it names. Returns what read_log()
    # returns, then that session's id and whether this thread is a subagent's. A call counts once per call id
    # and a response once per response id; the copy of earlier calls a compacted thread keeps is not a
    # `response_item` and is skipped. Reasoning is stored encrypted, so only the text the model wrote is counted.
    # A forked subagent thread repeats its parent's `session_meta` and calls after its own first line: the first
    # `session_meta` says whose thread this is, and main() counts a call id once a session.
    calls, failures, usage, cwds, results, written, said = {}, {}, {}, set(), {}, collections.Counter(), set()
    session, child, met = path.stem[-36:], False, False
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if not any(kind in line for kind in ('"response_item"', '"token_usage_record"', '"session_meta"',
                                                 '"turn_context"')):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict) or not isinstance(record.get("payload"), dict):
                continue
            kind, payload = record.get("type"), record["payload"]
            if kind == "turn_context" or kind == "session_meta" and not met:
                if isinstance(payload.get("cwd"), str):
                    cwds.add(payload["cwd"].rstrip("/"))
                if kind == "session_meta":
                    session, met = str(payload.get("session_id") or payload.get("id") or session), True
                    child = bool(payload.get("parent_thread_id"))
            elif (kind == "token_usage_record" and isinstance(payload.get("usage"), dict)
                  and payload.get("response_id")):
                # input_tokens includes what was read from and written to the cache
                sent, read, made, wrote = (payload["usage"].get(field) or 0 for field in (
                    "input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens"))
                usage[payload["response_id"]] = dict(zip(FIELDS, (sent - read - made, made, read, wrote)))
            elif kind == "response_item" and payload.get("call_id"):
                call = payload["call_id"]
                if payload.get("type") == "custom_tool_call":
                    calls.setdefault(call, (payload.get("name"), {"input": str(payload.get("input") or "")}))
                elif payload.get("type") == "function_call":
                    try:
                        data = json.loads(payload.get("arguments") or "{}")
                    except (ValueError, TypeError):
                        data = {}
                    calls.setdefault(call, (payload.get("name"), data if isinstance(data, dict) else {}))
                elif payload.get("type") in ("custom_tool_call_output", "function_call_output"):
                    text = plain(payload.get("output"))
                    results.setdefault(call, len(text))
                    failure = codex_failure(text)
                    if failure:
                        failures.setdefault(call, failure)
            elif (kind == "response_item" and payload.get("type") == "message" and payload.get("role") == "assistant"
                  and (payload.get("id") is None or payload["id"] not in said)):
                said.add(payload.get("id"))
                written["text"] += len(plain(payload.get("content")))
    return (calls, failures, usage, cwds, results, written), session, child


def owned(cwds: set, common: str, cache: dict, roots: set):
    # True when a recorded working directory is a checkout of this repository, False when every directory that
    # still exists belongs elsewhere, None when none is left to check. A checkout joins roots both as git names
    # it and as the session spelled it (a symlinked path such as /tmp on macOS).
    verdict = None
    for cwd in cwds:
        if cwd not in cache:
            try:
                top, shared, inside = checkout(cwd) if Path(cwd).is_dir() else (None, "", "")
                # the same directory, not the same spelling: a case-insensitive disk keeps the caller's letters
                cache[cwd] = top if top is None else (top, inside, os.path.samefile(shared, common))
            except (subprocess.SubprocessError, OSError, ValueError):
                cache[cwd] = ("", "", False)
        if cache[cwd] is None:
            continue
        top, inside, same = cache[cwd]
        if same:
            roots |= {top, cwd[:-len(inside) - 1] if inside and cwd.endswith("/" + inside) else cwd}
            verdict = True
        elif verdict is None:
            verdict = False
    return verdict


def short(number: int) -> str:
    return f"{number / 1e6:.2f}M" if number >= 1e6 else f"{number / 1e3:.1f}k" if number >= 1e3 else str(number)


def spent(logs) -> collections.Counter:
    total = collections.Counter()
    for usage in logs:
        for item in usage.values():
            for field in FIELDS:
                total[field] += item.get(field) or 0
    return total


def typed(data: dict) -> int:
    return len(json.dumps(data, ensure_ascii=False))


def about(tool, data: dict, roots: list) -> str:
    # What a call was for, masked like a command: its description, else the file (below a checkout by its
    # path there) or skill it names, else the first words of its command.
    text = next((data[key] for key in ("description", "file_path", "skill")
                 if isinstance(data.get(key), str) and data[key].strip()), None)
    if text is None:
        return next(shapes(shell(tool, data) or "", tool == "exec"), "")
    text = next((text[len(root) + 1:] for root in roots if text.startswith(root + "/")), text)
    return masked(unquote(text).split())[:100]


def named(log: Path) -> str:
    # What its session called a subagent, masked like a command: the description Claude Code keeps beside the
    # log, else the log's file name.
    try:
        note = json.loads(log.with_suffix(".meta.json").read_text(encoding="utf-8", errors="replace"))
        text = note.get("description") if isinstance(note, dict) else None
    except (OSError, ValueError):
        text = None
    return masked(unquote(text).split())[:100] if isinstance(text, str) and text.strip() else log.stem


def tokens(label: str, logs: list) -> str:
    total = spent(logs)
    turns = [len(usage) for usage in logs]
    middle = statistics.median(turns) if turns else 0
    return (f"{label} {len(logs)}개: 모델 응답 {sum(turns)}번(기록당 중앙값 {middle:g}), "
            f"입력 {short(total['input_tokens'])}, 캐시 쓰기 {short(total['cache_creation_input_tokens'])}, "
            f"캐시 읽기 {short(total['cache_read_input_tokens'])}, 출력 {short(total['output_tokens'])}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="집계할 저장소의 worktree(기본 현재 폴더)")
    parser.add_argument("--days", type=float, default=3, help="최근 며칠 안에 바뀐 세션 기록(기본 3)")
    parser.add_argument("--top", type=int, default=15, help="표마다 보여 줄 줄 수(기본 15)")
    parser.add_argument("--match", help="도구 호출 입력(명령·경로·스킬 이름)에 이 정규식이 있는 세션만(예: release_check). "
                                        "--calls와 함께 쓰면 맞는 호출의 번호 앞에 *")
    parser.add_argument("--skip", help="도구 호출 입력에 이 정규식이 있는 세션은 하위 에이전트 기록과 함께 뺍니다"
                                       "(예: 'skills/tk-improve/|^tk-improve$'로 tk-improve 실행 세션 제외). --match보다 먼저입니다")
    parser.add_argument("--docs", metavar="저장소",
                        help="문서 읽기를 이 저장소의 추적 문서로 셉니다(기본 --repo). --repo에 다른 저장소를 주고 "
                             "그 세션이 이 저장소의 스킬 문서를 얼마나 읽었는지 볼 때")
    parser.add_argument("--sessions", action="store_true",
                        help="표 대신 세션마다 한 줄(최근 기록부터 --top줄): 모델 응답 수, 토큰, 쓴 글자 수, 하위 에이전트")
    parser.add_argument("--calls", metavar="ID", help="표 대신 ID로 시작하는 세션과 그 하위 에이전트 기록의 도구 호출을 순서대로")
    args = parser.parse_args()
    try:
        top, common, _ = checkout(args.repo)
        checkouts = [line[9:] for line in git(top, "worktree", "list", "--porcelain").splitlines()
                     if line.startswith("worktree ")]
        # The documents are --repo's unless --docs names another repository (not just another checkout of it).
        source, library = checkout(args.docs)[:2] if args.docs else (top, common)
        shelves = None if library == common else [
            line[9:] for line in git(source, "worktree", "list", "--porcelain").splitlines()
            if line.startswith("worktree ")]
        source = top if shelves is None else source
        sizes = {doc: (Path(source) / doc).stat().st_size
                 for doc in git(source, "ls-files", "-z", "*.md").split("\0") if doc and (Path(source) / doc).is_file()}
        wanted = re.compile(args.match) if args.match else None
    except (subprocess.SubprocessError, OSError, ValueError, re.error) as error:
        parser.exit(1, f"tk-improve: 저장소나 --match를 확인하지 못했습니다: {error}\n")
    try:
        unwanted = re.compile(args.skip) if args.skip else None
    except re.error as error:
        parser.exit(1, f"tk-improve: --skip을 확인하지 못했습니다: {error}\n")
    # Project folders are candidates by name only: those of the current checkouts, and those with the main
    # checkout's folder name in them (a worktree since removed). Each session is then kept only if a working
    # directory it recorded is a checkout of this repository. A session whose directories are all gone cannot
    # be checked and is kept by name (reported as such).
    name = encode(Path(common).parent.name if Path(common).name == ".git" else Path(common).stem)
    since = time.time() - args.days * 86400
    base = Path.home() / ".claude" / "projects"
    projects = sorted({folder for pattern in (f"*{name}*", *(encode(path) + "*" for path in checkouts))
                       for folder in base.glob(pattern) if folder.is_dir()})
    roots, sessions, children, cache, elsewhere, unchecked, stamps = set(checkouts), {}, [], {}, 0, 0, {}
    codex, threads, other, skipped = Path.home() / ".codex" / "sessions", collections.defaultdict(list), 0, 0
    try:
        for folder in projects:
            for log in sorted(folder.glob("*.jsonl")):
                if log.stat().st_mtime < since:
                    continue
                found = read_log(log)
                mine = owned(found[3], common, cache, roots)
                if mine is False:
                    elsewhere += 1
                    continue
                # A subagent's calls count toward the session that started it, for --match too. Call inputs
                # only: the skill list in every session's context would match any skill name.
                kids = [(*read_log(child), named(child))
                        for child in sorted((folder / log.stem / "subagents").glob("*.jsonl"))]
                if unwanted and called(unwanted, (found, *kids)):
                    skipped += 1
                    continue
                if wanted and not called(wanted, (found, *kids)):
                    continue
                if mine is None:
                    # ponytail: taken as checkout roots unseen; a vanished subfolder's `AGENTS.md` would count
                    # as the repository's. Drop these roots if such sessions turn up.
                    unchecked += 1
                    roots |= found[3]
                sessions[log.stem], stamps[log.stem] = found, log.stat().st_mtime
                children += [(log.stem, kid) for kid in kids]
        # Codex keeps every project's threads in one tree, so each is checked by its working directories alone.
        # One whose directories are all gone is kept only if a path holds the main checkout's folder name.
        for log in sorted(codex.rglob("*.jsonl")) if codex.is_dir() else ():
            if log.stat().st_mtime < since:
                continue
            found, session, child = read_codex(log)
            mine = owned(found[3], common, cache, roots)
            if mine is False or mine is None and not any(name in encode(cwd) for cwd in found[3]):
                other += 1
                continue
            threads[session].append((child, found, log.stat().st_mtime, mine is None))
    except OSError as error:
        parser.exit(1, f"tk-improve: 세션 기록을 읽지 못했습니다: {error}\n")
    claude = (len(sessions), len(children))
    for session, parts in threads.items():
        # As with Claude Code: a subagent thread counts under its session only, so not when that session is out
        # of range or another repository's, and --match reads the session and its subagents together.
        records = [found for _, found, *_ in parts]
        if all(child for child, *_ in parts):
            continue
        if unwanted and called(unwanted, records):
            skipped += 1
            continue
        if wanted and not called(wanted, records):
            continue
        seen = set()
        for child, found, stamp, unseen in sorted(parts, key=lambda part: part[0]):
            for call in seen & found[0].keys():  # the copy of its parent's calls a forked thread starts with
                for table in (found[0], found[1], found[4]):
                    table.pop(call, None)
            seen |= found[0].keys()
            if unseen:
                unchecked += 1
                roots |= found[3]
            if child or session in sessions:  # a second thread of one session keeps its calls, as a subagent's
                children.append((session, found))
            else:
                sessions[session], stamps[session] = found, stamp
    hosted = (len(sessions) - claude[0], len(children) - claude[1])  # Codex sessions, Codex subagent threads
    logs = [*sessions.items(), *children]
    calls = sum(len(found[0]) for _, found in logs)
    if sessions and not calls and not skipped:  # a skipped session had calls, so the format was read
        parser.exit(1, "tk-improve: 세션 기록에서 도구 호출을 찾지 못했습니다. "
                       "기록 형식이 바뀌었을 수 있으니 직접 확인하세요.\n")

    picked = [stem for stem in sessions if stem.startswith(args.calls)] if args.calls else []
    if args.calls is not None and not picked:
        parser.exit(1, f"tk-improve: ID가 '{args.calls}'로 시작하는 세션이 범위에 없습니다. "
                       + ("--match에 맞는 호출이 없는 세션은 범위에서 빠집니다. " if wanted else "")
                       + ("--skip에 맞는 호출이 있는 세션은 범위에서 빠집니다. " if unwanted else "")
                       + "--sessions로 ID를 확인하세요.\n")

    longest = sorted(roots, key=len, reverse=True)
    where = (longest,) if shelves is None else (sorted(shelves, key=len, reverse=True), longest)
    docs, commands, errors = (collections.defaultdict(list) for _ in range(3))
    for session, (found, failures, *_) in logs:
        for tool, data in found.values():
            reads = {tracked_doc(path, sizes, *where) for path in full_reads(tool, data)}
            if tool == "Skill":  # loads the whole body; only a skill this repository tracks, by its exact name
                reads.add(f"skills/{data.get('skill')}/SKILL.md")
            for doc in reads & sizes.keys():
                docs[doc].append(session)
            for shape in set(shapes(shell(tool, data) or "", tool == "exec")) if tool in SHELL else ():
                commands[shape].append(session)
        for call, line in failures.items():
            tool, data = found.get(call, ("?", {}))
            first = next(shapes(shell(tool, data) or "", tool == "exec"), "")
            errors[f"{tool}: {first + ' → ' if first else ''}{line}"].append(session)

    print(f"범위: Claude Code 세션 {claude[0]}개와 하위 에이전트 기록 {claude[1]}개, "
          + (f"Codex 세션 {hosted[0]}개와 하위 에이전트 기록 {hosted[1]}개, " if any(hosted) else "")
          + f"최근 {args.days:g}일, "
          f"현재 worktree의 프로젝트 폴더와 이름에 '{name}'이 든 폴더 {len(projects)}개, 도구 호출 {calls}건"
          + (f", --match {args.match}" if args.match else "")
          + (f", --skip {args.skip}에 맞는 세션 {skipped}개 제외" if unwanted else "")
          + (f", 문서는 '{Path(library).parent.name if Path(library).name == '.git' else Path(library).stem}' "
             "저장소의 추적 Markdown" if shelves is not None else "")
          + (f", 다른 저장소의 세션 {elsewhere}개 제외" if elsewhere else "")
          + (f", 다른 저장소의 Codex 기록 {other}개 제외" if other else "")
          + (f", 작업 폴더가 없어 폴더 이름으로만 고른 세션 {unchecked}개 포함" if unchecked else ""))
    print("세는 법: 같은 호출이 기록에 두 번 남으므로 도구 호출 ID와 메시지 ID로 한 번만 셉니다. "
          "Skill 도구 호출은 그 스킬 SKILL.md의 전체 읽기로 셉니다. "
          "cat의 출력을 파이프로 넘기거나 파일로 돌린 호출은 전체 읽기로 세지 않습니다."
          + (" --docs 저장소의 문서는 그 checkout 아래 절대 경로, 설치 사본, Skill 도구 호출로 읽은 것만 세고 "
             "상대 경로로 읽은 것은 세지 못합니다." if shelves is not None else ""))
    print("가림: 따옴표 속 문자열, 주석, heredoc 본문, URL, SHA·ID, 긴 값과 = 뒤의 값만 가립니다. "
          "따옴표 없이 쓴 짧은 인자는 그대로 나오므로 기록에 옮길 때 비밀을 뺍니다.")
    if any(hosted):
        print("Codex 기록: exec 스크립트에서 cmd: 값과 템플릿 문자열을 명령으로 읽으므로 명령이 아닌 글이 섞이거나 "
              "변수에 담아 둔 명령이 빠질 수 있고, 종료 코드가 0이 아닌 명령을 실패로 셉니다. "
              "생각은 암호화되어 있어 글자 수를 세지 못합니다(-).")
    if args.sessions:
        print("\n## 세션별(최근 기록부터): 세션, 모델 응답, 캐시 읽기, 캐시 쓰기, 출력, 도구 호출, "
              "쓴 글자 수 생각/글/도구 입력, 하위 에이전트 기록")
        for stem in sorted(sessions, key=stamps.get, reverse=True)[:args.top]:
            found, _, usage, _, _, written = sessions[stem]
            thought = "-" if stem in threads else short(written["thinking"])
            kids = [kid[2] for owner, kid in children if owner == stem]
            own, below = spent([usage]), spent(kids)
            print(f"{stem[:8]:<8} {len(usage):>5} {short(own['cache_read_input_tokens']):>8} "
                  f"{short(own['cache_creation_input_tokens']):>8} {short(own['output_tokens']):>8} {len(found):>5}  "
                  f"{thought}/{short(written['text'])}/"
                  f"{short(sum(typed(data) for _, data in found.values()))}  "
                  + (f"{len(kids)}개(응답 {sum(map(len, kids))}, 캐시 읽기 {short(below['cache_read_input_tokens'])}, "
                     f"출력 {short(below['output_tokens'])})" if kids else "-"))
    for stem in picked:
        # The session, then each subagent record it started: numbered in file-name order and, for Claude Code,
        # named as the session described it.
        for record, (found, _, usage, _, results, _, *name) in enumerate(
                (sessions[stem], *(kid for owner, kid in children if owner == stem))):
            if record:
                cost = spent([usage])
                print(f"\n### 하위 에이전트 기록 {' '.join(map(str, (record, *name)))}: 모델 응답 {len(usage)}번, "
                      f"캐시 읽기 {short(cost['cache_read_input_tokens'])}, 출력 {short(cost['output_tokens'])}")
            else:
                print(f"\n## 호출 순서 {stem}: 번호, 도구, 입력 글자, 결과 글자, 설명(없으면 경로·스킬 이름·명령 앞 6단어)"
                      + (", *는 --match에 맞는 호출" if wanted else ""))
            for at, (call, (tool, data)) in enumerate(found.items(), 1):
                hit = wanted and any(wanted.search(str(value)) for value in data.values())
                print(f"{'*' * bool(hit) + str(at):>4} {tool!s:<8} {typed(data):>6} {results.get(call, 0):>7}  "
                      f"{about(tool, data, longest)}")
    if args.sessions or picked:
        return
    tables = (
        ("문서 전체 읽기: 세션 수, 횟수, 현재 바이트, 횟수×바이트, 경로", docs,
         lambda doc, hits: (len(hits) * sizes[doc],),
         lambda doc, hits: f"{sizes[doc]:>7} {len(hits) * sizes[doc]:>9}  {doc}"),
        ("반복 명령: 세션 수, 횟수, 명령 앞 6단어", commands,
         lambda shape, hits: (len(set(hits)), len(hits)), lambda shape, hits: f" {shape}"),
        ("실패한 도구 호출: 세션 수, 횟수, 도구: 첫 명령 → 오류 줄", errors,
         lambda line, hits: (len(set(hits)), len(hits)), lambda line, hits: f" {line}"),
    )
    for title, table, rank, tail in tables:
        print(f"\n## {title}")
        for key, hits in sorted(table.items(), key=lambda item: rank(*item), reverse=True)[:args.top]:
            print(f"{len(set(hits)):>4} {len(hits):>5} {tail(key, hits)}")
        if not table:
            print("(없음)")
    print("\n## 토큰: 메시지 ID 기준 합계")
    print(tokens("세션", [found[2] for stem, found in sessions.items() if stem not in threads]))
    print(tokens("하위 에이전트 기록", [found[2] for owner, found in children if owner not in threads]))
    if any(hosted):
        print(tokens("Codex 세션", [found[2] for stem, found in sessions.items() if stem in threads]))
        print(tokens("Codex 하위 에이전트 기록", [found[2] for owner, found in children if owner in threads]))


if __name__ == "__main__":
    main()
