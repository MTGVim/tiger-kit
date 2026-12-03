#!/usr/bin/env python3
"""Validate and plan skill installation, or explicitly archive retired copies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote

ID = re.compile(r'tk-[a-z0-9]+(?:-[a-z0-9]+)*\Z')
SHARED_RETIREMENT_GROUP = frozenset({'tk-questioning', 'tk-writing'})


class DependencyError(ValueError):
    """Invalid package metadata or unsafe installation boundary."""


def exact_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value) or len(value) > 64:
        raise DependencyError(f'invalid exact skill ID: {value!r}')
    return value


def safe_path(base, path):
    """Reject symlinks at every boundary, including dangling links."""
    base = Path(base).absolute()
    path = Path(path).absolute()
    if '..' in path.parts:
        raise DependencyError(f'path must be normalized: {path}')
    try:
        path.relative_to(base)
    except ValueError:
        raise DependencyError(f'path escapes root: {path}') from None
    for part in (path, *path.parents):
        if part.is_symlink():
            raise DependencyError(f'symlink boundary is not supported: {part}')
    if not path.resolve().is_relative_to(base.resolve()):
        raise DependencyError(f'path escapes root: {path}')
    return path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DependencyError(f'duplicate JSON key: {key}')
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
    except (OSError, ValueError) as exc:
        raise DependencyError(f'{path}: {exc}') from None


def declaration(value, label):
    if not isinstance(value, dict) or set(value) != {'version', 'requires'} or type(value['version']) is not int or value['version'] != 1:
        raise DependencyError(f'{label}: expected version 1 and requires only')
    requires = value['requires']
    if not isinstance(requires, list):
        raise DependencyError(f'{label}: requires must be a list')
    for name in requires:
        exact_id(name)
    if len(set(requires)) != len(requires):
        raise DependencyError(f'{label}: duplicate dependency ID')
    return sorted(requires)


def read_manifest(base, name):
    """Read one package identity and declaration without requiring unused resources."""
    exact_id(name)
    package = safe_path(base, Path(base) / name)
    skill = safe_path(base, package / 'SKILL.md')
    if not skill.is_file():
        raise DependencyError(f'{name}: missing or nonregular SKILL.md')
    try:
        text = skill.read_text(encoding='utf-8')
    except OSError as exc:
        raise DependencyError(f'{name}: missing/unreadable SKILL.md: {exc}') from None
    match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', text, re.S)
    if not match:
        raise DependencyError(f'{name}: SKILL.md identity mismatch (missing frontmatter)')
    try:
        import yaml
    except ImportError:
        raise DependencyError(
            'PyYAML is required to validate SKILL.md; provision it only in an approved Python environment'
        ) from None
    checked_nodes = set()

    class UniqueSafeLoader(yaml.SafeLoader):
        def flatten_mapping(self, node):
            # Validate each original mapping before merge expansion mutates it.
            # Merged/aliased nodes can be visited again after valid overrides.
            if id(node) not in checked_nodes:
                checked_nodes.add(id(node))
                keys = set()
                merge_key = object()
                for key, _ in node.value:
                    if key.tag == 'tag:yaml.org,2002:merge':
                        value = merge_key
                    elif key.tag == 'tag:yaml.org,2002:value':
                        value = key.value
                    else:
                        value = self.construct_object(key)
                    if value in keys:
                        raise yaml.YAMLError('duplicate YAML mapping key')
                    keys.add(value)
            return super().flatten_mapping(node)

    try:
        metadata = yaml.load(match[1], Loader=UniqueSafeLoader)
    except Exception:
        # SafeLoader constructors can raise non-YAMLError exceptions too.
        # Normalize only this parser boundary; never expose input or traceback.
        raise DependencyError(f'{name}: SKILL.md identity mismatch (invalid YAML frontmatter)') from None
    if not isinstance(metadata, dict) or metadata.get('name') != name:
        raise DependencyError(f'{name}: SKILL.md identity mismatch (exact name required)')
    description = metadata.get('description')
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        raise DependencyError(f'{name}: SKILL.md description must be non-empty and at most 1024 characters')
    dep = safe_path(base, package / 'dependencies.json')
    if not dep.is_file():
        raise DependencyError(f'{name}: missing or nonregular dependencies.json')
    return declaration(read_json(dep), dep)


def read_package(base, name):
    requires = read_manifest(base, name)
    package = Path(base) / name
    for entry in package.rglob('*'):
        if entry.is_symlink():
            raise DependencyError(f'symlink boundary is not supported: {entry}')
    if name == 'tk-doctor':
        for group in ('engineering', 'questioning', 'writing', 'ui-evidence', 'pr', 'repository', 'verification'):
            overview = safe_path(package, package / 'references' / group / 'overview.md')
            if not overview.is_file():
                raise DependencyError(f'missing shared reference: {overview}')
        questions = package / 'references/questioning/references/questions.md'
        if not safe_path(package, questions).is_file():
            raise DependencyError(f'missing shared reference: {questions}')
    return requires


def read_source(root):
    base = safe_path(root, Path(root) / 'skills')
    if not base.is_dir():
        raise DependencyError(f'missing skills directory: {base}')
    graph = {}
    for package in sorted(base.iterdir()):
        if package.name.startswith('tk-'):
            graph[exact_id(package.name)] = read_package(base, package.name)
    if not graph:
        raise DependencyError(f'no skill packages: {base}')
    for name, deps in graph.items():
        for dep in deps:
            if dep not in graph:
                raise DependencyError(f'{name}: unknown dependency ID: {dep}')
    return graph


def validate_dependencies(root: Path) -> list[str]:
    """Return source-declaration errors; no catalog generation required."""
    try:
        read_source(Path(root))
        return []
    except (DependencyError, OSError, UnicodeError, RuntimeError) as exc:
        return [str(exc)]


AGENTS = {'codex': '.agents/skills', 'claude-code': '.claude/skills',
          'hermes-agent': '.hermes/skills'}


def closure(graph, selected):
    pending = list(selected)
    seen = set()
    while pending:
        name = exact_id(pending.pop())
        if name not in graph:
            raise DependencyError(f'unknown skill/dependency ID: {name}')
        if name not in seen:
            seen.add(name)
            pending.extend(graph[name])
    return sorted(seen)


def install_location(target, agent, scope):
    if not target.is_absolute():
        raise DependencyError('target must be an exact absolute directory')
    safe_path(target, target)
    if not target.is_dir():
        raise DependencyError(f'target must already exist: {target}')
    if scope == 'global':
        if target != Path.home():
            raise DependencyError('global target must equal the current HOME; no alternate-home installation')
        if any(os.environ.get(key) for key in ('CLAUDE_CONFIG_DIR', 'HERMES_HOME', 'CODEX_HOME')):
            raise DependencyError('global environment overrides require manual host-specific guidance')
    return safe_path(target, target / AGENTS[agent])


def validate_release(data):
    if (not isinstance(data, dict) or set(data) != {'revision', 'packages', 'fingerprints'}
            or not isinstance(data['revision'], str) or not re.fullmatch(r'[0-9a-f]{40}', data['revision'])
            or not isinstance(data['packages'], list) or not isinstance(data['fingerprints'], dict)):
        raise DependencyError('invalid retirement inventory')
    retired = {exact_id(name) for name in data['packages']}
    if len(retired) != len(data['packages']) or not retired <= data['fingerprints'].keys():
        raise DependencyError('retirement inventory has duplicate IDs or missing fingerprints')
    for name, digest in data['fingerprints'].items():
        exact_id(name)
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise DependencyError(f'invalid retirement fingerprint: {name}')


def previous_release():
    path = Path(__file__).absolute().parents[1] / 'references/retired-skills.json'
    data = read_json(safe_path(path.parent, path))
    if not isinstance(data, dict) or not isinstance(data.get('additional', []), list):
        raise DependencyError('invalid retirement inventory')
    releases = release_records(data)
    for release in releases:
        validate_release(release)
    if len({release['revision'] for release in releases}) != len(releases):
        raise DependencyError('duplicate retirement baseline revision')
    policies = data.get('replacements')
    retired = set().union(*(release['packages'] for release in releases))
    if not isinstance(policies, dict) or policies.keys() != retired:
        raise DependencyError('replacement policies must cover exactly the retired IDs')
    for name, choices in policies.items():
        if not isinstance(choices, list) or len(set(map(exact_id, choices))) != len(choices):
            raise DependencyError(f'invalid replacement policy for {name}')
    return data


def release_records(data):
    return [{key: value for key, value in data.items() if key not in {'additional', 'replacements'}},
            *data.get('additional', [])]


def fingerprint(package):
    """Match the complete copy, preserving paths, bytes and added local entries."""
    safe_path(package, package)
    records = []
    for entry in package.rglob('*'):
        safe_path(package, entry)
        relative = entry.relative_to(package).as_posix()
        if entry.is_file():
            records.append((relative, hashlib.sha256(entry.read_bytes()).hexdigest()))
        elif entry.is_dir():
            records.append((relative, None))
        else:
            raise DependencyError(f'unsupported package entry: {entry}')
    return hashlib.sha256(json.dumps(sorted(records)).encode()).hexdigest()


def installation_plan(graph, selected, source, target, agent, scope, upgrade_root=None):
    if not source or source.startswith('-') or any(c in source for c in '\x00\r\n'):
        raise DependencyError('source must be a nonempty literal, not an option or control text')
    names = closure(graph, selected)
    installed_root = install_location(target, agent, scope)
    missing = []
    present = []
    upgrade = []
    previous = release_records(previous_release()) if upgrade_root else []
    for name in names:
        package = safe_path(installed_root, installed_root / name)
        if package.exists():
            if upgrade_root:
                current = fingerprint(package)
                if current == fingerprint(upgrade_root / 'skills' / name):
                    present.append(name)
                elif any(current == release['fingerprints'].get(name) for release in previous):
                    upgrade.append(name)
                else:
                    raise DependencyError(f'{name}: installed copy differs from the trusted versions; preserve it')
            elif read_package(installed_root, name) == graph[name]:
                present.append(name)
            else:
                raise DependencyError(f'{name}: installed declaration differs from catalog; refuse overwrite')
        else:
            missing.append(name)
    changes = sorted(missing + upgrade)
    argv = ['npx', '--yes', 'skills@1.7.4', 'add', source, '--skill', *changes,
            '--agent', agent, '--copy'] if changes else []
    if argv and scope == 'global':
        argv.append('--global')
    return {'selected': sorted(set(selected)), 'closure': names, 'present': present,
            'missing': missing, 'upgrade': upgrade, 'source': source, 'scope': scope, 'agent': agent,
            'cwd': str(target), 'installed_root': str(installed_root), 'argv': argv,
            'executed': False}


def consumer_requirements(collection, consumer, candidates, pristine_retired, destination=None):
    """Inspect the actual collection, including nested and undeclared consumers."""
    requires = set()
    ids = '|'.join(map(re.escape, candidates))
    names = rf'({ids})(?![A-Za-z0-9_-]|\.[A-Za-z0-9_])'
    prefix = (r'(?:\.\./|<|(?:\]\(|\[[^\]\r\n]+\]:)\s*<?(?:\./)*|'
              r'(?:\.agents|\.claude|\.codex|\.hermes)/skills/|'
              + re.escape(collection.as_posix() + '/') + r'|(?<![\w./-])[/\$])')
    reference = re.compile(prefix + names)
    # A concrete local path can span Markdown container syntax we do not parse.
    local_path = re.compile(r'(?<![\w./-])(?:\./)*' + names + r'(?=/)')
    invoke_before = re.compile(r'\b(?:use|invoke|call|load|run|require|read|follow|activate|apply|select|open)\s+'
                               r'(?:the\s+)?[\x60"\x27]?' + names, re.IGNORECASE)
    invoke_after = re.compile(r'(?<![\w./-])' + names
                              + r'[\x60"\x27]?(?:[ \t]*스킬)?(?:을|를|으로|로)?[ \t]*'
                              r'(?:(?:먼저|직접|명시적으로)[ \t]+)?'
                              r'(?:호출|실행|사용|읽|불러|선택|참조|적용)')
    mention = re.compile(r'(?<![\w./-])' + names)
    # Keep ambiguous references in the normal conservative scan. Only erase explicit paths
    # proved to stay in the sibling collection without traversing a symlink.
    scoped_path = re.compile(r'(?<![\w./:-])((?:/|\.{1,2}/|\.(?:agents|claude|codex|hermes)/skills/)'
                             r'(?:[\w.-]+/)*' + names + r'(?:/[\w.-]+)*)')
    pending = [consumer]
    while pending:
        entry = safe_path(collection, pending.pop())
        if entry.is_dir():
            pending.extend(entry.iterdir())
            continue
        if not entry.is_file():
            raise DependencyError(f'unsupported consumer entry: {entry}')
        if entry.name == 'dependencies.json':
            declared = declaration(read_json(entry), entry)
            for name in set(declared).intersection(candidates):
                if destination is not None:
                    try:
                        check_installed(collection, [name])
                    except (DependencyError, OSError, UnicodeError):
                        pass
                    else:
                        continue
                requires.add(name)
            continue
        body = unquote(entry.read_text(encoding='utf-8')).replace('\\', '/')
        if '\x00' in body:
            raise DependencyError(f'unsupported consumer content: {entry}')
        if destination is not None:
            if entry == consumer / 'SKILL.md':
                frontmatter = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', body, re.S)
                if frontmatter:
                    identity = re.compile(r'^name:[ \t]+[\x27\x22]?' + re.escape(consumer.name)
                                          + r'[\x27\x22]?[ \t]*\r?$', re.M)
                    body = body[:frontmatter.start(1)] + identity.sub('', frontmatter[1]) + body[frontmatter.end(1):]

            def keep_unresolved(match):
                raw, name = match.groups()
                if re.match(r'\.(agents|claude|codex|hermes)/skills/', raw):
                    start = collection.parent.parent
                else:
                    start = entry.parent
                path = Path(os.path.normpath(start / raw))
                if path.is_relative_to(collection / name):
                    safe_path(collection, path)
                    return ''
                if path.is_relative_to(destination / name):
                    requires.add(name)
                return match[0]

            body = scoped_path.sub(keep_unresolved, body)
        requires.update(reference.findall(body))
        if not pristine_retired:
            requires.update(local_path.findall(body))
            requires.update(name.lower() for name in invoke_before.findall(body))
            requires.update(invoke_after.findall(body))
            if entry.name.lower() == 'skill.md':
                requires.update(mention.findall(body))
    return requires


def collection_consumers(collection):
    return (path for path in sorted(collection.iterdir())
            if path.is_dir() or path.is_symlink() or path.suffix.lower() == '.md')


def outside_requirements(roots, candidates, destination):
    for root in roots:
        try:
            safe_path(root, root)
            if not root.exists():
                continue
            for consumer in collection_consumers(root):
                yield str(consumer), consumer_requirements(root, consumer, candidates, False, destination)
        except (DependencyError, OSError, UnicodeError):
            raise DependencyError(f'cannot verify references in {root}') from None


def restore_directory(source, target):
    """Move the backup back without replacing even an empty destination."""
    if os.name == 'nt':
        os.rename(source, target)
        return
    import ctypes

    libc = ctypes.CDLL(None, use_errno=True)
    old, new = os.fsencode(source), os.fsencode(target)
    if sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        status = libc.renameat2(-100, old, -100, new, 1)  # AT_FDCWD, RENAME_NOREPLACE
    elif sys.platform == 'darwin' and hasattr(libc, 'renamex_np'):
        status = libc.renamex_np(old, new, 4)  # RENAME_EXCL
    else:
        raise DependencyError('exclusive restore is unavailable on this platform')
    if status != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(target))


def directory_identity(path):
    entry = path.lstat()
    return entry.st_dev, entry.st_ino


def retire(installed_root, selected, backup=None, other_roots=(), guard=None):
    previous = previous_release()
    releases = release_records(previous)
    retired = set().union(*(release['packages'] for release in releases))
    selected = sorted({exact_id(name) for name in selected})
    if set(selected) - retired:
        raise DependencyError('retire accepts only explicitly selected retired package IDs')
    preserved = {}
    eligible = {}
    matched = {}
    matched_revisions = {}
    for name in selected:
        package = installed_root / name
        try:
            safe_path(installed_root, package)
            if not package.exists():
                continue
            digest = fingerprint(package) if package.is_dir() else None
            revisions = [release['revision'] for release in releases
                         if digest and digest == release['fingerprints'].get(name)]
            if not revisions:
                raise DependencyError('copy differs from the pinned prior releases')
            eligible[name] = package
            matched[name] = digest
            matched_revisions[name] = revisions
        except (DependencyError, OSError) as exc:
            preserved[name] = str(exc)

    requirements = {}
    unreadable = set()
    candidates = set(eligible)
    if SHARED_RETIREMENT_GROUP <= set(selected) and len(candidates & SHARED_RETIREMENT_GROUP) == 1:
        present = next(iter(candidates & SHARED_RETIREMENT_GROUP))
        missing = next(iter(SHARED_RETIREMENT_GROUP - {present}))
        preserved[present] = f'{missing} must be a pristine installed copy before moving the retirement group'
        del eligible[present]
    if candidates:
        for package in collection_consumers(installed_root):
            name = package.name
            try:
                requirements[name] = consumer_requirements(installed_root, package, candidates, name in eligible)
                requirements[name].discard(name)
            except (DependencyError, OSError, UnicodeError):
                unreadable.add(name)
                requirements[name] = candidates
                if name in eligible:
                    preserved[name] = f'cannot verify references of {name}'
                    del eligible[name]
        try:
            requirements.update(outside_requirements(other_roots, candidates, installed_root))
        except DependencyError as error:
            preserved.update((name, str(error)) for name in eligible)
            eligible.clear()

    # A candidate kept for one consumer can itself require another old package.
    while eligible:
        blocked = {}
        for consumer in sorted(requirements.keys() - eligible.keys()):
            for name in eligible.keys() & requirements[consumer]:
                if consumer in unreadable:
                    blocked[name] = f'cannot verify references of {consumer}'
                else:
                    blocked.setdefault(name, f'required by installed {consumer}')
        if not blocked:
            break
        preserved.update(blocked)
        for name in blocked:
            package = eligible.pop(name)
            # A planned retirement that stays installed is now an outside consumer.
            try:
                requirements[name] = consumer_requirements(installed_root, package, candidates, False) - {name}
            except (DependencyError, OSError, UnicodeError):
                unreadable.add(name)
                requirements[name] = candidates

    # Move consumers before their dependencies so a failed move cannot strand one.
    order = []
    remaining = set(eligible)
    while remaining:
        required = set().union(*(requirements[name] for name in remaining))
        ready = sorted(remaining - required)
        if (not ready and SHARED_RETIREMENT_GROUP <= remaining
                and all(requirements[name] & SHARED_RETIREMENT_GROUP
                        for name in SHARED_RETIREMENT_GROUP)
                and not any(requirements[name] & SHARED_RETIREMENT_GROUP
                            for name in remaining - SHARED_RETIREMENT_GROUP)):
            order.append(sorted(SHARED_RETIREMENT_GROUP))
            remaining.difference_update(SHARED_RETIREMENT_GROUP)
            continue
        if not ready:
            for name in sorted(remaining):
                preserved[name] = 'retirement order blocked by a dependency cycle'
                del eligible[name]
            if order:
                # Replan before moving anything with the retained cycle as outside consumers.
                result = retire(installed_root, set(selected) - remaining, backup, other_roots, guard)
                result['preserved'].update(preserved)
                return result
            break
        order.extend([name] for name in ready)
        remaining.difference_update(ready)

    archived = {}
    if backup is not None and eligible:
        def check_consumers(group):
            for consumer in collection_consumers(installed_root):
                if consumer.name in group:
                    continue
                try:
                    pristine = consumer.name in eligible and fingerprint(consumer) == matched[consumer.name]
                    requires = consumer_requirements(installed_root, consumer, group, pristine)
                except (DependencyError, OSError, UnicodeError):
                    raise DependencyError(f'cannot verify references of {consumer.name}') from None
                if requires.intersection(group):
                    raise DependencyError(f'required by installed {consumer.name}')
            for consumer, requires in outside_requirements(other_roots, group, installed_root):
                if requires.intersection(group):
                    raise DependencyError(f'required by installed {consumer}')

        if not backup.is_absolute() or not backup.parent.is_dir():
            raise DependencyError('backup must be an absolute new directory with an existing parent')
        backup = safe_path(backup.parent, backup)
        if installed_root.is_relative_to(backup) or backup.is_relative_to(installed_root):
            raise DependencyError('backup must be outside the skill collection')
        if backup.parent.stat().st_dev != installed_root.stat().st_dev:
            raise DependencyError('backup must be on the same filesystem')
        backup.mkdir(mode=0o700, exist_ok=False)
        for index, group in enumerate(order):
            identities = {}
            name = group[0]
            try:
                check_consumers(group)
                for name in group:
                    if guard is not None:
                        guard(name, matched[name])
                    source = eligible[name]
                    identities[name] = directory_identity(source)
                    if fingerprint(source) != matched[name]:
                        raise DependencyError(f'{name}: copy changed after inspection')
                    source.rename(backup / name)
                check_consumers(group)
                for name in group:
                    if safe_path(installed_root, eligible[name]).exists():
                        raise DependencyError(f'{name}: original path is occupied after move')
                    stored = safe_path(backup, backup / name)
                    observed = fingerprint(stored)
                    if directory_identity(stored) != identities[name] or observed != matched[name]:
                        raise DependencyError(f'{name}: backup copy changed after inspection')
                    if guard is not None:
                        guard(name, observed)
            except (DependencyError, OSError, UnicodeError, KeyboardInterrupt) as exc:
                for member in group:
                    preserved[member] = f'archive stopped at {name}: {exc or type(exc).__name__}'
                for member in reversed(group):
                    stored = backup / member
                    if not (stored.exists() or stored.is_symlink()):
                        continue
                    try:
                        source = safe_path(backup, stored)
                        target = safe_path(installed_root, eligible[member])
                        if directory_identity(source) != identities.get(member):
                            raise DependencyError('backup identity changed; verify its origin before restoring')
                        restore_directory(source, target)
                    except (DependencyError, OSError, KeyboardInterrupt) as restore_error:
                        archived[member] = str(stored)
                        preserved[member] += (f'; backup remains at {stored}; verify it and restore to '
                                              f'{eligible[member]} only when vacant: {restore_error}')
                for pending_group in order[index + 1:]:
                    for pending in pending_group:
                        preserved[pending] = f'archive stopped after failed move of {name}'
                break
            archived.update((member, str(backup / member)) for member in group)
    return {'eligible': sorted(eligible), 'archived': archived, 'preserved': preserved,
            'installed_root': str(installed_root), 'baseline': previous['revision'],
            'matched_revisions': matched_revisions, 'candidate_fingerprints': matched}


def catalog_value(graph):
    return {'version': 1, 'packages': {name: {'requires': deps}
                                      for name, deps in sorted(graph.items())}}


def read_catalog(path):
    path = safe_path(path.parent, path)
    value = read_json(path)
    if (not isinstance(value, dict) or set(value) != {'version', 'packages'}
            or type(value['version']) is not int or value['version'] != 1
            or not isinstance(value['packages'], dict) or not value['packages']):
        raise DependencyError(f'{path}: invalid installation catalog schema')
    graph = {}
    for name, metadata in value['packages'].items():
        exact_id(name)
        if not isinstance(metadata, dict) or set(metadata) != {'requires'}:
            raise DependencyError(f'{name}: invalid catalog package metadata')
        graph[name] = declaration({'version': 1, **metadata}, name)
    closure(graph, graph)
    return graph


def check_installed(base, selected):
    graph = {}
    pending = list(selected)
    while pending:
        name = exact_id(pending.pop())
        if name not in graph:
            graph[name] = read_package(base, name)
            pending.extend(graph[name])
    return {'closure': sorted(graph), 'errors': []}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    validate = sub.add_parser('validate', help='validate source package declarations')
    validate.add_argument('--root', type=Path, required=True)
    validate.add_argument('--catalog', type=Path, help='also reject a stale generated catalog')
    build = sub.add_parser('build-catalog', help='generate metadata; writes only with explicit --output')
    build.add_argument('--root', type=Path, required=True)
    build.add_argument('--output', type=Path)
    check = sub.add_parser('check', help='check only selected installed dependency closure')
    check.add_argument('--installed-root', type=Path, required=True)
    check.add_argument('--skill', nargs='+', required=True)
    plan = sub.add_parser('plan', help='emit literal installer argv, never execute')
    origin = plan.add_mutually_exclusive_group()
    origin.add_argument('--root', type=Path)
    origin.add_argument('--catalog', type=Path,
                        default=Path(__file__).absolute().parents[1] / 'references/install-catalog.json')
    plan.add_argument('--skill', nargs='+', required=True)
    plan.add_argument('--source', required=True)
    plan.add_argument('--target', type=Path, required=True)
    plan.add_argument('--agent', choices=sorted(AGENTS), required=True)
    plan.add_argument('--scope', choices=['project', 'global'], required=True)
    plan.add_argument('--upgrade', action='store_true', help='upgrade exact prior copies from a trusted local --root')
    archive = sub.add_parser('retire', help='inspect or archive explicitly selected, unmodified retired copies')
    archive.add_argument('--skill', nargs='+', required=True)
    archive.add_argument('--target', type=Path, required=True)
    archive.add_argument('--agent', choices=sorted(AGENTS), required=True)
    archive.add_argument('--scope', choices=['project', 'global'], required=True)
    archive.add_argument('--backup', type=Path, help='apply by moving eligible copies to this new directory')
    archive.add_argument('--replacement', nargs='+', help='installed current selection to verify before applying')
    archive.add_argument('--preview', action='store_true', help='show the exact backup selection for approval without moving')
    archive.add_argument('--approval', help='approval fingerprint from the verified preview for this backup')
    args = parser.parse_args(argv)
    try:
        if args.command == 'validate':
            errors = validate_dependencies(args.root)
            if not errors and args.catalog and read_catalog(args.catalog) != read_source(args.root):
                errors.append('stale installation catalog: regenerate with build-catalog')
            result = {'errors': errors}
        elif args.command == 'build-catalog':
            result = catalog_value(read_source(args.root))
            if args.output:
                output = safe_path(args.output.parent, args.output)
                output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
            errors = []
        elif args.command == 'check':
            result = check_installed(args.installed_root, args.skill)
            errors = []
        elif args.command == 'retire':
            installed = install_location(args.target, args.agent, args.scope)
            roots = [args.target / relative for relative in (*AGENTS.values(), '.codex/skills')]
            siblings = [root for root in roots if root != installed]
            if args.backup is None and (args.preview or args.approval or args.replacement):
                raise DependencyError('a verified preview or approval requires an explicit --backup path')
            if args.preview and args.approval:
                raise DependencyError('--preview cannot use --approval')
            result = retire(installed, args.skill, other_roots=siblings)
            if args.backup is not None:
                graph = read_catalog(Path(__file__).absolute().parents[1] / 'references/install-catalog.json')
                selection = sorted(set(args.replacement or []))
                replacements = closure(graph, selection)
                inventory = previous_release()
                for name in sorted(set(args.skill)):
                    choices = inventory['replacements'][name]
                    if choices and not set(choices).intersection(replacements):
                        raise DependencyError(f'{name}: --replacement closure must contain one of {", ".join(choices)}')
                previous = release_records(inventory)

                def replacement_snapshot():
                    state = {}
                    for name in replacements:
                        if read_package(installed, name) != graph[name]:
                            raise DependencyError(f'{name}: replacement declaration differs from the current catalog')
                        digest = fingerprint(installed / name)
                        if any(name in release['packages'] and digest == release['fingerprints'].get(name)
                               for release in previous):
                            raise DependencyError(f'{name}: replacement is still a known prior copy')
                        state[name] = digest
                    return state

                if not args.backup.is_absolute() or not args.backup.parent.is_dir():
                    raise DependencyError('backup must be an absolute new directory with an existing parent')
                backup = safe_path(args.backup.parent, args.backup)
                if any(backup.is_relative_to(root) or root.is_relative_to(backup) for root in roots):
                    raise DependencyError('backup must be outside all skill collections in this scope')
                if backup.exists() or backup.parent.stat().st_dev != installed.stat().st_dev:
                    raise DependencyError('backup must be new and on the same filesystem')
                replacement_state = replacement_snapshot()
                scope = {'backup': str(backup), 'agent': args.agent, 'scope': args.scope,
                         'selected': sorted(set(args.skill)), 'replacement': selection,
                         'replacement_fingerprints': replacement_state}
                approved = result['candidate_fingerprints']
                eligible = set(result['eligible'])
                digest = hashlib.sha256(json.dumps([scope, result], sort_keys=True).encode()).hexdigest()
                if args.preview:
                    result.update(scope)
                    result['approval'] = digest
                else:
                    if args.approval != digest:
                        raise DependencyError('retirement state or scope does not match approval; get a fresh --preview and approval')

                    def guard(name, observed):
                        if name not in eligible or approved.get(name) != observed:
                            raise DependencyError(f'{name}: candidate changed since approved preview')
                        if replacement_snapshot() != replacement_state:
                            raise DependencyError('replacement closure changed since approved preview')

                    result = retire(installed, args.skill, backup, siblings, guard)
                result['replacement_closure'] = replacements
            errors = list(result['preserved']) if args.backup and not args.preview else []
        else:
            upgrade_root = None
            if args.upgrade:
                if not args.root or Path(args.source) != args.root or not args.root.is_absolute():
                    raise DependencyError('upgrade requires the same absolute trusted local checkout in --root and --source')
                upgrade_root = args.root
            graph = read_source(args.root) if args.root else read_catalog(args.catalog)
            result = installation_plan(graph, args.skill, args.source,
                                       args.target, args.agent, args.scope, upgrade_root)
            errors = []
        print(json.dumps(result, indent=2, sort_keys=True))
        return 1 if errors else 0
    except (DependencyError, OSError, UnicodeError, RuntimeError) as exc:
        print(json.dumps({'errors': [str(exc)], 'guidance':
                          'Stop the affected action. Invoke tk-doctor explicitly to plan missing dependencies; '
                          'if unavailable, obtain tk-doctor alone from the trusted source. Do not install automatically.'},
                         indent=2), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
