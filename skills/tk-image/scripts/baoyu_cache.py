"""Cache one reviewed Baoyu Git tree. No network, skill loading or installation."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile


def require(condition, path):
    if not condition:
        raise ValueError(f"unsafe or mismatched package: {path}")


def directory(path, private=False):
    require(path.is_absolute() and path.resolve(strict=True) == path, path)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid(), path)
    if private:
        require(stat.S_IMODE(info.st_mode) == 0o700, path)


def object_id(kind, data):
    # Match the upstream Git object ID, including its type and byte count.
    return hashlib.sha1(kind + b' ' + str(len(data)).encode() + b'\0' + data).digest()


def tree_id(folder, copy=None):
    entries = []
    for path in folder.iterdir():
        info = path.lstat()
        require(path.name.lower() != '.git' and info.st_uid == os.getuid(), path)
        if copy is None:
            allowed = (0o700,) if stat.S_ISDIR(info.st_mode) else (0o600, 0o700)
            require(stat.S_IMODE(info.st_mode) in allowed, path)
        name = os.fsencode(path.name)
        target = copy / path.name if copy else None
        if stat.S_ISDIR(info.st_mode):
            if target:
                target.mkdir(mode=0o700)
            oid = tree_id(path, target)
            mode, key = b'40000', name + b'/'
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, path)
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
                data = stream.read()
            executable = bool(info.st_mode & stat.S_IXUSR)
            if target:
                with target.open('xb') as stream:
                    stream.write(data)
                target.chmod(0o700 if executable else 0o600)
            oid = object_id(b'blob', data)
            mode, key = (b'100755' if executable else b'100644'), name
        entries.append((key, mode + b' ' + name + b'\0' + oid))
    return object_id(b'tree', b''.join(entry for _, entry in sorted(entries)))


def package(cache, skill, tree, source):
    require(re.fullmatch(r'baoyu-[a-z0-9]+(?:-[a-z0-9]+)*', skill), skill)
    require(re.fullmatch(r'[0-9a-f]{40}', tree), tree)
    directory(cache, private=True)
    for path in (cache, *cache.parents):
        if path.name.casefold() == 'skills':
            require(path.parent.name.casefold() not in
                    {'.agents', '.codex', '.claude', '.hermes'}, path)
    parent = cache / skill
    entry = parent / tree
    if source and not os.path.lexists(entry):
        directory(source)
        require(source.name == skill and not cache.is_relative_to(source)
                and not source.is_relative_to(cache), source)
        parent.mkdir(mode=0o700, exist_ok=True)
        directory(parent, private=True)
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            pending = Path(temp)
            require(tree_id(source, pending).hex() == tree, source)
            require((pending / 'SKILL.md').is_file(), source)
            require(not os.path.lexists(entry), entry)
            pending.rename(entry)
    directory(parent, private=True)
    directory(entry, private=True)
    require(tree_id(entry).hex() == tree and (entry / 'SKILL.md').is_file(), entry)
    return entry


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', required=True, type=Path)
    parser.add_argument('--skill', required=True)
    parser.add_argument('--tree', required=True, help='reviewed Git subtree ID from the pinned commit')
    parser.add_argument('--source', type=Path, help='reviewed package directory, only for a cache miss')
    try:
        print(package(**vars(parser.parse_args())))
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
