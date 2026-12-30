#!/usr/bin/env python3
"""Show on this session's Orca workspace card what a repeated round is doing. Elsewhere it does nothing.

card_note.py <spec> '쉬는 중 · 다음 <time>'   card_note.py <spec> '회차 중'   card_note.py <spec>  (removes it)

The card's comment belongs to the user. It is written only while every line in it is one this script wrote,
one line for each loop. A failure is printed and never stops the loop: the exit code is always 0.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

NOTE = r"(?:회차 중|쉬는 중 · 다음 [^·\n]+)"
LINE = re.compile(NOTE + r" · 반복 (.+)")


def orca(*args) -> dict:
    done = subprocess.run([os.environ["ORCA_CLI_COMMAND"], *args, "--json"], capture_output=True, text=True,
                          timeout=30, check=True)
    return json.loads(done.stdout)["result"]


def card() -> str:
    """The session's own workspace, wherever its shell happens to be: a terminal names it, a chat is asked."""
    found = os.environ.get("ORCA_WORKTREE_ID")
    if not found and os.environ.get("ORCA_AGENT_SESSION_ID"):
        session = "orca_session_id:" + os.environ["ORCA_AGENT_SESSION_ID"]
        found = orca("agent", "show", session)["places"][0]["worktreeId"]
    found = found or orca("worktree", "current")["worktree"]["id"]
    return found if found.startswith("folder:") else "id:" + found


def main() -> None:
    if not 2 <= len(sys.argv) <= 3:
        print("메모: card_note.py <스펙 경로> ['회차 중' | '쉬는 중 · 다음 <시각>']")
        return
    name, note = Path(sys.argv[1]).stem, sys.argv[2] if len(sys.argv) == 3 else ""
    if not os.environ.get("ORCA_CLI_COMMAND"):
        return
    if note and not re.fullmatch(NOTE, note):
        print(f"메모: 문구 형식이 아니라 쓰지 않음: {note}")
        return
    try:
        selector = card()
        old = orca("worktree", "show", "--worktree", selector)["worktree"].get("comment") or ""
        lines = [line.strip() for line in old.splitlines() if line.strip()]
        owners = [LINE.fullmatch(line) for line in lines]
        if not all(owners):
            print("메모: 사용자가 쓴 메모가 있어 그대로 둠")
            return
        new = [line for line, owner in zip(lines, owners) if owner[1] != name]
        new += [f"{note} · 반복 {name}"] if note else []
        if new != lines:
            orca("worktree", "set", "--worktree", selector, "--comment", "\n".join(new))
    except (OSError, ValueError, LookupError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        print(f"메모를 쓰지 못함({type(error).__name__}), 반복은 계속함")


if __name__ == "__main__":
    main()
