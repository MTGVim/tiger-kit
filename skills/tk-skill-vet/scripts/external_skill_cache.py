"""Cache reviewed external skill trees and track project-local links."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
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


def validate_cache(cache):
    directory(cache, private=True)
    for path in (cache, *cache.parents):
        if path.name.casefold() == 'skills':
            require(path.parent.name.casefold() not in
                    {'.agents', '.codex', '.claude', '.hermes'}, path)


def package(cache, skill, tree, source):
    require(skill == "motionmaxxing" or re.fullmatch(r'baoyu-[a-z0-9]+(?:-[a-z0-9]+)*', skill), skill)
    require(re.fullmatch(r'[0-9a-f]{40}', tree), tree)
    validate_cache(cache)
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


def links_for(parent):
    path = parent / '.links.json'
    if not os.path.lexists(path):
        return {}
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600, path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), encoding='utf-8') as stream:
        data = json.load(stream)
    require(isinstance(data, dict), path)
    for tree, paths in data.items():
        require(re.fullmatch(r'[0-9a-f]{40}', tree) and isinstance(paths, list) and
                all(isinstance(value, str) and Path(value).is_absolute() for value in paths), path)
    return data


def record_link(parent, links, entry, link):
    paths = links.setdefault(entry.name, [])
    if str(link) in paths:
        return
    paths.append(str(link))
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            json.dump(links, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
            staged.replace(parent / '.links.json')
        finally:
            staged.unlink(missing_ok=True)


def install_link(entry, link, old_tree, links):
    require(link.name == entry.parent.name and link.parent.name == 'skills' and
            link.parent.parent.name in {'.agents', '.codex', '.claude', '.hermes'} and
            link.parent.parent.parent != Path.home().resolve(), link)
    for directory_path in (link.parent, link.parent.parent, link.parent.parent.parent):
        directory(directory_path)
        require(directory_path.stat().st_mode & 0o022 == 0, directory_path)
    require(not link.is_relative_to(entry.parent.parent), link)
    if os.path.lexists(link):
        require(link.is_symlink(), link)
        current = link.resolve(strict=True)
        if current == entry:
            record_link(entry.parent, links, entry, link)
            return
        require(old_tree and current == entry.parent / old_tree and
                str(link) in links.get(old_tree, []), link)
        record_link(entry.parent, links, entry, link)
        with tempfile.TemporaryDirectory(dir=link.parent) as temp:
            staged = Path(temp) / 'link'
            staged.symlink_to(entry, target_is_directory=True)
            require(link.is_symlink() and link.resolve(strict=True) == current, link)
            staged.replace(link)
    else:
        require(old_tree is None, link)
        record_link(entry.parent, links, entry, link)
        link.symlink_to(entry, target_is_directory=True)


def cleanup_candidates(entry, links):
    candidates = []
    unregistered = []
    for old in sorted(entry.parent.iterdir()):
        tree = old.name
        if not re.fullmatch(r'[0-9a-f]{40}', tree) or old == entry or not old.is_dir() or old.is_symlink():
            continue
        active = False
        for path in map(Path, links.get(tree, [])):
            try:
                if path.is_symlink() and path.resolve(strict=True) == old:
                    active = True
                    break
                path.lstat()
            except FileNotFoundError:
                continue
            except (OSError, RuntimeError):
                active = True
                break
        if not active:
            try:
                directory(old, private=True)
                require(tree_id(old).hex() == tree, old)
                size = sum(path.stat().st_size for path in old.rglob('*') if path.is_file())
            except (OSError, ValueError, RuntimeError):
                continue
            records = candidates if tree in links else unregistered
            records.append({"path": str(old), "tree": tree, "bytes": size})
    return candidates, unregistered


def run(args):
    validate_cache(args.cache)
    lock = args.cache / '.links.lock'
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_NOFOLLOW | os.O_WRONLY, 0o600), 'wb') as handle:
        info = os.fstat(handle.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
                and stat.S_IMODE(info.st_mode) == 0o600, lock)
        fcntl.flock(handle, fcntl.LOCK_EX)
        entry = package(args.cache, args.skill, args.tree, args.source)
        if args.link is None and not args.cleanup and not args.prune:
            print(entry)
            return
        links = links_for(entry.parent)
        if args.link:
            install_link(entry, args.link, args.replace_tree, links)
        candidates, unregistered = cleanup_candidates(entry, links) if args.cleanup or args.prune else ([], [])
        if args.prune:
            selected = next((row for row in candidates if row["tree"] == args.prune), None)
            require(selected is not None and approval(selected, links) == args.approval, args.prune)
            shutil.rmtree(Path(selected["path"]))
            print(json.dumps({"removed": selected}, ensure_ascii=False))
            return
        result = {"package": str(entry), "link": str(args.link) if args.link else None}
        if args.cleanup:
            result["cleanup_candidates"] = [{**row, "approval": approval(row, links)} for row in candidates]
            result["unregistered_versions"] = unregistered
        print(json.dumps(result, ensure_ascii=False))


def approval(candidate, links):
    evidence = [candidate, links.get(candidate["tree"], [])]
    return hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', required=True, type=Path)
    parser.add_argument('--skill', required=True)
    parser.add_argument('--tree', required=True, help='reviewed Git subtree ID from the pinned commit')
    parser.add_argument('--source', type=Path, help='reviewed package directory, only for a cache miss')
    parser.add_argument('--link', type=Path, help='approved project skill link')
    parser.add_argument('--replace-tree', help='current managed link tree, for an approved retarget')
    parser.add_argument('--cleanup', action='store_true', help='preview old trees with no recorded live links')
    parser.add_argument('--prune', help='remove one previously reviewed cleanup candidate')
    parser.add_argument('--approval', help='cleanup candidate approval fingerprint')
    args = parser.parse_args()
    if args.replace_tree and (not args.link or not re.fullmatch(r'[0-9a-f]{40}', args.replace_tree)):
        parser.error('--replace-tree requires --link and a reviewed tree ID')
    if bool(args.prune) != bool(args.approval) or (args.prune and (args.source or args.link)):
        parser.error('--prune requires --approval and runs separately from installation')
    try:
        run(args)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
