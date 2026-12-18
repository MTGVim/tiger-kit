#!/usr/bin/env python3
"""Check a user-edited input.json without printing any value.

Covers the mechanical part of references/protected-input.md: safe path
(regular file, not a symlink, one hard link, owned by the current user; with
--secret also file 0600 in an owned 0700 directory), a plain JSON object with
no duplicate keys, exactly the requested keys, and non-empty text in every
required field. Output names keys only, never values or parser excerpts.

Exit 0 Ready, 1 Pending (user still has to fill or fix the file), 2 Unsafe or
usage error.
"""
import argparse
import json
import os
import stat
import sys


MAX_BYTES = 1 << 20


def file_problems(info, parent, secret):
    """Checks on the opened file's fstat and its directory's lstat."""
    if not stat.S_ISREG(info.st_mode):
        return ["not a regular file (symlink or other type)"]
    problems = []
    if info.st_nlink != 1:
        problems.append(f"{info.st_nlink} hard links")
    if info.st_uid != os.geteuid():
        problems.append("file not owned by the current user")
    if secret:
        if stat.S_IMODE(info.st_mode) != 0o600:
            problems.append(f"file mode {stat.S_IMODE(info.st_mode):o}, expected 600")
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.geteuid():
            problems.append("directory not a real directory owned by the current user")
        elif stat.S_IMODE(parent.st_mode) != 0o700:
            problems.append(f"directory mode {stat.S_IMODE(parent.st_mode):o}, expected 700")
    return problems


class DuplicateKeys(ValueError):
    pass


def reject_duplicates(pairs):
    keys = [key for key, _ in pairs]
    duplicated = {key for key in keys if keys.count(key) > 1}
    if duplicated:
        raise DuplicateKeys(duplicated)
    return dict(pairs)


def named(found, allowed, label):
    """Name only requested keys; a user-typed key could itself be a pasted secret."""
    known = sorted(found & allowed)
    other = len(found - allowed)
    return f"{label}: " + ", ".join(known + ([f"{other} other"] if other else []))


def content_problems(raw, required, optional):
    """Return (missing_or_empty, problems) for the file bytes; names requested keys only."""
    allowed = set(required) | set(optional)
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=reject_duplicates)
    except UnicodeDecodeError:
        return [], ["not UTF-8"]
    except DuplicateKeys as error:
        return [], [named(error.args[0], allowed, "duplicate keys")]
    except (ValueError, RecursionError, MemoryError):
        return [], ["not valid JSON (possibly still being saved)"]
    if not isinstance(data, dict):
        return [], ["top level is not a JSON object"]
    problems = []
    if set(data) - allowed:
        problems.append(f"{len(set(data) - allowed)} unexpected keys")
    wrong_type = sorted(k for k in allowed & set(data) if not isinstance(data[k], str))
    if wrong_type:
        problems.append("not text: " + ", ".join(wrong_type))
    empty = [k for k in required if not (isinstance(data.get(k), str) and data[k].strip())]
    return empty, problems


def read_checked(path, secret):
    """Open without following links, check the opened file itself, then read it.
    Returns (bytes, problems)."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        return None, [f"cannot open: {error.strerror}"]
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(fd)
        try:
            parent = os.lstat(os.path.dirname(os.path.abspath(path)))
            same = os.lstat(path)
        except OSError as error:
            return None, [f"cannot stat: {error.strerror}"]
        problems = file_problems(info, parent, secret)
        if (same.st_dev, same.st_ino) != (info.st_dev, info.st_ino):
            problems.append("file replaced while checking")
        if problems:
            return None, problems
        raw = handle.read(MAX_BYTES + 1)
    return raw, []


def check(path, required, optional, secret):
    raw, unsafe = read_checked(path, secret)
    if unsafe:
        return {"status": "Unsafe", "problems": unsafe}
    if len(raw) > MAX_BYTES:
        return {"status": "Pending", "missing_or_empty": [], "problems": ["file larger than 1 MiB"]}
    empty, problems = content_problems(raw, required, optional)
    if empty or problems:
        return {"status": "Pending", "missing_or_empty": empty, "problems": problems}
    return {"status": "Ready"}


def keys(text):
    return [k.strip() for k in (text or "").split(",") if k.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--keys", required=True, help="comma-separated required text keys")
    ap.add_argument("--optional", help="comma-separated keys that may stay empty")
    ap.add_argument("--secret", action="store_true", help="also require file 0600 in an owned 0700 directory")
    args = ap.parse_args()
    required, optional = keys(args.keys), keys(args.optional)
    if not required:
        ap.error("--keys needs at least one key")
    try:
        report = check(args.path, required, optional, args.secret)
    except Exception as error:  # never let a traceback (exit 1) look like Pending
        report = {"status": "Unsafe", "problems": [f"checker error: {type(error).__name__}"]}
    print(json.dumps(report, ensure_ascii=False))
    return {"Ready": 0, "Pending": 1}.get(report["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
