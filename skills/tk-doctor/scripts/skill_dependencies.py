#!/usr/bin/env python3
"""Validate and plan skill installation, or explicitly archive retired copies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

ID = re.compile(r'tk-[a-z0-9]+(?:-[a-z0-9]+)*\Z')
SHARED_RETIREMENT_GROUP = frozenset({'tk-questioning', 'tk-writing'})
RETIREMENT_POLICY = 'skills/tk-doctor/references/retired-skills.json'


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


def read_json(path, *, content=None):
    try:
        text = path.read_text(encoding='utf-8') if content is None else content.decode('utf-8')
        return json.loads(text, object_pairs_hook=unique_object)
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


def validate_cli_usage(package, name, metadata, body, requires):
    """Validate the public usage contract for current release source."""
    sections = re.findall(r'^## 사용법[ \t]*\n(.*?)(?=^#{1,6} |^<!--|^<a |\Z)', body, re.M | re.S)
    if len(sections) != 1:
        raise DependencyError(f'{name}: expected one ## 사용법 section')

    usage = sections[0]
    synopsis = re.match(r'\s*```text\n([^\n]+)\n```\n', usage)
    hint = metadata.get('argument-hint')
    if not isinstance(hint, str) or not hint.strip() or not synopsis or synopsis[1] != f'/{name} {hint}':
        raise DependencyError(f'{name}: argument-hint differs from ## 사용법 synopsis')

    word = r'[a-z][a-z0-9-]*'
    flag_pattern = rf'(?<![\w-])--{word}(?![\w-])'
    flags = set(re.findall(flag_pattern, hint))
    documented = re.findall(r'^- `([^`]+)`', usage, re.M)
    if flags != set(re.findall(flag_pattern, ' '.join(documented))):
        raise DependencyError(f'{name}: documented flags differ from argument-hint')

    syntax = re.sub(r'<[^>]+>', '', hint)
    syntax = re.sub(rf'--{word}(?: +{word}(?:\|{word})*)?', '', syntax)
    commands = set(re.findall(word, syntax))
    descriptions = re.findall(r'^- (.+)$', usage, re.M)
    literals = re.findall(r'`([^`]+)`', ' '.join(descriptions))
    documented_commands = set(re.findall(rf'(?<![\w-]){word}(?![\w-])', ' '.join(literals)))
    if commands - documented_commands:
        missing = ', '.join(sorted(commands - documented_commands))
        raise DependencyError(f'{name}: usage is missing command descriptions: {missing}')

    examples = re.findall(r'^```text\n(.*?)^```$', usage[synopsis.end():], re.M | re.S)
    invocations = [line[len(name) + 1:].strip() for block in examples for line in block.splitlines()
                   if line == f'/{name}' or line.startswith(f'/{name} ')]
    if len(invocations) < 2:
        raise DependencyError(f'{name}: ## 사용법 needs at least two invocation examples')
    for example in invocations:
        if example.partition(' ')[0] in {'--help', '-h', 'help'}:
            continue
        unquoted = re.sub(r'"[^"]*"|\x27[^\x27]*\x27', '', example)
        for argument in unquoted.split():
            if argument == '--':
                break
            if argument.startswith('--') and argument.partition('=')[0] not in flags:
                raise DependencyError(f'{name}: unknown flag in usage example: {argument}')

    reference = 'references/cli-arguments.md'
    if name != 'tk-doctor':
        reference = '../tk-doctor/' + reference
        if 'tk-doctor' not in requires:
            raise DependencyError(f'{name}: missing tk-doctor dependency for CLI argument rules')
    if f']({reference})' not in body:
        raise DependencyError(f'{name}: missing shared CLI argument rules link')

    resources = {
        'tk-doctor': 'references/cli-arguments.md',
        'tk-artifacts': 'references/design-system-playground.html',
    }
    if name in resources:
        path = safe_path(package, package / resources[name])
        if not path.is_file():
            raise DependencyError(f'missing shared resource: {path}')


def read_manifest(base, name, *, validate_cli=False):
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
    requires = declaration(read_json(dep), dep)
    if validate_cli:
        validate_cli_usage(package, name, metadata, text[match.end():], requires)
    return requires


def read_package(base, name, *, validate_cli=False):
    requires = read_manifest(base, name, validate_cli=validate_cli)
    package = Path(base) / name
    for entry in package.rglob('*'):
        if entry.is_symlink():
            raise DependencyError(f'symlink boundary is not supported: {entry}')
    required = {
        'tk-doctor': ('references/repository/references/worktree-state.md', 'scripts/worktree_state.py'),
        'tk-questioning': ('references/overview.md', 'references/questions.md', 'references/visual-questions.md',
                           'scripts/check_chat_questions.py'),
        'tk-skill-vet': ('references/workflow.md', 'references/sources.md'),
        'tk-verify': ('references/ui-evidence/overview.md', 'references/ui-evidence/references/ui-evidence.md',
                      'references/verification/overview.md',
                      'references/verification/references/providers.json',
                      'references/verification/scripts/launch-macos-background.js',
                      'references/verification/scripts/verify_preferences.py'),
    }
    for relative in required.get(name, ()):
        path = safe_path(package, package / relative)
        if not path.is_file():
            raise DependencyError(f'missing shared resource: {path}')
    return requires


def read_source(root, *, validate_cli=False):
    base = safe_path(root, Path(root) / 'skills')
    if not base.is_dir():
        raise DependencyError(f'missing skills directory: {base}')
    graph = {}
    for package in sorted(base.iterdir()):
        if package.name.startswith('tk-'):
            graph[exact_id(package.name)] = read_package(base, package.name, validate_cli=validate_cli)
    if not graph:
        raise DependencyError(f'no skill packages: {base}')
    for name, deps in graph.items():
        for dep in deps:
            if dep not in graph:
                raise DependencyError(f'{name}: unknown dependency ID: {dep}')
    return graph


def validate_dependencies(root: Path) -> list[str]:
    """Return current release metadata and CLI usage errors."""
    try:
        read_source(Path(root), validate_cli=True)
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
    return validate_retirement_inventory(read_json(safe_path(path.parent, path)))


def validate_retirement_inventory(data):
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


def generated_python_cache(package, directory):
    if directory.name != '__pycache__' or not directory.is_dir():
        return False
    for entry in directory.iterdir():
        safe_path(package, entry)
        name = re.fullmatch(r'([^.]+)\.cpython-[0-9]+(?:\.opt-[0-9]+)?\.pyc', entry.name)
        if not entry.is_file() or name is None or not (directory.parent / (name[1] + '.py')).is_file():
            return False
        safe_path(package, directory.parent / (name[1] + '.py'))
    return True


def fingerprint(package, *, ignore_python_cache=False):
    """Match the complete copy, preserving paths, bytes and added local entries."""
    safe_path(package, package)
    records = []
    for entry in package.rglob('*'):
        safe_path(package, entry)
        if ignore_python_cache and generated_python_cache(package, entry if entry.is_dir() else entry.parent):
            continue
        relative = entry.relative_to(package).as_posix()
        if entry.is_file():
            records.append((relative, hashlib.sha256(entry.read_bytes()).hexdigest()))
        elif entry.is_dir():
            records.append((relative, None))
        else:
            raise DependencyError(f'unsupported package entry: {entry}')
    return hashlib.sha256(json.dumps(sorted(records)).encode()).hexdigest()


def git_tree_hash(package, *, ignore_python_cache=False):
    """Compare an installed copy with the GitHub tree SHA in a Skills lock."""
    def digest(kind, content):
        return hashlib.sha1(kind + b' ' + str(len(content)).encode() + b'\0' + content).digest()

    def tree(directory):
        records = []
        for entry in directory.iterdir():
            safe_path(package, entry)
            if ignore_python_cache and generated_python_cache(package, entry):
                continue
            name = os.fsencode(entry.name)
            if entry.is_dir():
                records.append((name + b'/', b'40000 ' + name + b'\0' + tree(entry)))
            elif entry.is_file():
                mode = b'100755' if entry.stat().st_mode & 0o100 else b'100644'
                records.append((name, mode + b' ' + name + b'\0' + digest(b'blob', entry.read_bytes())))
            else:
                raise DependencyError(f'unsupported package entry: {entry}')
        return digest(b'tree', b''.join(record for _, record in sorted(records)))

    return tree(safe_path(package, package)).hex()


def installation_plan(graph, selected, source, target, agent, scope, upgrade_root=None):
    if not source or source.startswith('-') or any(c in source for c in '\x00\r\n'):
        raise DependencyError('source must be a nonempty literal, not an option or control text')
    names = closure(graph, selected)
    installed_root = install_location(target, agent, scope)
    missing = []
    present = []
    upgrade = []
    source_provenance = None
    if upgrade_root is not None:
        upgrade_root, source_graph, inventory, source_provenance = trusted_source(upgrade_root)
        if graph != source_graph:
            raise DependencyError('upgrade graph differs from the trusted source checkout')
        previous = release_records(inventory)
    else:
        previous = []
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
    argv = ['npx', '--yes', 'skills@latest', 'add', source, '--skill', *changes,
            '--agent', agent, '--copy'] if changes else []
    if argv and scope == 'global':
        argv.append('--global')
    result = {'selected': sorted(set(selected)), 'closure': names, 'present': present,
              'missing': missing, 'upgrade': upgrade, 'source': source, 'scope': scope, 'agent': agent,
              'cwd': str(target), 'installed_root': str(installed_root), 'argv': argv,
              'executed': False}
    if source_provenance is not None:
        result['source_provenance'] = source_provenance
    return result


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
                               r'(?:the\s+)?[`"\x27]?' + names, re.IGNORECASE)
    invoke_after = re.compile(r'(?<![\w./-])' + names
                              + r'[`"\x27]?(?:[ \t]*스킬)?(?:을|를|으로|로)?[ \t]*'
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


def retire(installed_root, selected, backup=None, other_roots=(), guard=None, inventory=None):
    previous = inventory if inventory is not None else previous_release()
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
                result = retire(installed_root, set(selected) - remaining, backup, other_roots,
                                guard, previous)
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


def git_command(path, *args, raw=False):
    """Run a local Git query without inherited repository redirection variables."""
    path = Path(path)
    if not path.is_absolute():
        raise DependencyError('trusted source root must be an exact absolute directory')
    path = safe_path(path, path)
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    try:
        result = subprocess.run(['git', '-C', str(path), *args], capture_output=True,
                                text=not raw, env=env)
    except OSError:
        raise DependencyError('Git is required to verify the trusted source checkout') from None
    if result.returncode:
        raise DependencyError(f'{path}: trusted Git checkout provenance is unavailable')
    return result.stdout if raw else result.stdout.strip()


def git_checkout(path):
    """Return the exact Git root and commit for a local directory."""
    path = Path(path)
    if not path.is_absolute():
        raise DependencyError('trusted source root must be an exact absolute directory')
    path = safe_path(path, path)
    root = Path(git_command(path, 'rev-parse', '--show-toplevel')).absolute()
    root = safe_path(root, root)
    marker = root / '.git'
    if marker.is_symlink() or not (marker.is_file() or marker.is_dir()):
        raise DependencyError(f'{root}: trusted Git checkout provenance is unavailable')
    head = git_command(root, 'rev-parse', '--verify', 'HEAD^{commit}')
    git_dir = git_command(root, 'rev-parse', '--absolute-git-dir')
    if not re.fullmatch(r'[0-9a-f]{40}', head) or not Path(git_dir).is_absolute():
        raise DependencyError(f'{path}: invalid Git checkout identity')
    return root, head, git_dir


def tracked_source_file(root, path, label):
    path = safe_path(root, Path(path).absolute())
    if path.is_symlink() or not path.is_file():
        raise DependencyError(f'{label} is not a regular source file in the trusted checkout')
    relative = path.relative_to(root).as_posix()
    try:
        git_command(root, 'ls-files', '--error-unmatch', '--', relative)
    except DependencyError:
        raise DependencyError(f'{label} is not tracked in the trusted Git checkout') from None
    return relative, hashlib.sha256(path.read_bytes()).hexdigest()


def trusted_source(root):
    """Bind source policy and package bytes to the Git checkout running this helper."""
    root = Path(root)
    if not root.is_absolute():
        raise DependencyError('trusted source root must be an exact absolute directory')
    root = safe_path(root, root)
    requested_root = root
    source_root, source_head, source_git_dir = git_checkout(requested_root)
    if not os.path.samefile(requested_root, source_root):
        raise DependencyError('--root must be the exact Git checkout root')
    helper_path = Path(__file__).absolute()
    helper_root, helper_head, helper_git_dir = git_checkout(helper_path.parent)
    if not os.path.samefile(source_root, helper_root):
        raise DependencyError('trusted source root must be the Git checkout containing the running helper')
    if source_head != helper_head or source_git_dir != helper_git_dir:
        raise DependencyError('Git source identity changed while validating the checkout')
    helper_relative, helper_hash = tracked_source_file(source_root, helper_path, 'running helper')
    entrypoint_relative, entrypoint_hash = tracked_source_file(source_root, Path(sys.argv[0]).absolute(),
                                                               'running CLI entrypoint')

    graph = read_source(source_root)
    catalog = safe_path(source_root, source_root / 'skills/tk-doctor/references/install-catalog.json')
    policy = safe_path(source_root, source_root / RETIREMENT_POLICY)
    if not catalog.is_file() or read_catalog(catalog) != graph:
        raise DependencyError(f'{catalog}: stale or missing installation catalog')
    policy_bytes = policy.read_bytes()
    committed_policy = git_command(source_root, '--no-replace-objects', 'cat-file', 'blob',
                                   f'{source_head}:{RETIREMENT_POLICY}', raw=True)
    if policy_bytes != committed_policy:
        raise DependencyError(f'{policy}: retirement policy differs from trusted Git HEAD {source_head}')
    inventory = validate_retirement_inventory(read_json(policy, content=policy_bytes))
    root_stat = source_root.stat()
    provenance = {
        'source_root': str(source_root),
        'source_head': source_head,
        'source_git_dir': source_git_dir,
        'source_root_identity': [root_stat.st_dev, root_stat.st_ino],
        'helper_path': helper_relative,
        'helper_sha256': helper_hash,
        'entrypoint_path': entrypoint_relative,
        'entrypoint_sha256': entrypoint_hash,
        'catalog_sha256': hashlib.sha256(catalog.read_bytes()).hexdigest(),
        'retirement_policy_sha256': hashlib.sha256(policy_bytes).hexdigest(),
    }
    return source_root, graph, inventory, provenance


def check_installed(base, selected, source_root=None, *, python_syntax=False,
                    package_root=None, ignore_python_cache=False):
    graph = {}
    roots = {}
    pending = list(selected)
    while pending:
        name = exact_id(pending.pop())
        if name not in graph:
            roots[name] = package_root(name) if package_root is not None else base
            graph[name] = read_package(roots[name], name)
            pending.extend(graph[name])
    if python_syntax:
        for name in sorted(graph):
            package = safe_path(roots[name], roots[name] / name)
            for script in sorted(package.rglob('*.py')):
                script = safe_path(package, script)
                if script.is_dir():
                    continue
                if not script.is_file():
                    raise DependencyError(f'{script}: expected a regular Python file')
                try:
                    compile(script.read_bytes(), str(script), 'exec')
                except SyntaxError as exc:
                    raise DependencyError(f'{script}:{exc.lineno}: {exc.msg}') from None
    result = {'closure': sorted(graph), 'errors': [],
              'verification': 'metadata-only' if source_root is None else 'full-source'}
    if source_root is not None:
        source_root, source_graph, _, provenance = trusted_source(source_root)
        expected = closure(source_graph, selected)
        if result['closure'] != expected:
            raise DependencyError('installed dependency closure differs from the trusted source')
        fingerprints = {}
        source_skills = safe_path(source_root, source_root / 'skills')
        for name in expected:
            installed_root = roots[name]
            expected_fingerprint = fingerprint(safe_path(source_skills, source_skills / name))
            installed_fingerprint = fingerprint(safe_path(installed_root, installed_root / name),
                                                ignore_python_cache=ignore_python_cache)
            if installed_fingerprint != expected_fingerprint:
                raise DependencyError(f'{name}: installed package differs from the trusted source; preserve it')
            fingerprints[name] = installed_fingerprint
        result.update({'source_root': str(source_root), 'source_provenance': provenance,
                       'fingerprints': fingerprints})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    validate = sub.add_parser('validate', help='validate source package declarations')
    validate.add_argument('--root', type=Path, required=True)
    validate.add_argument('--catalog', type=Path, help='also reject a stale generated catalog')
    build = sub.add_parser('build-catalog', help='generate metadata; writes only with explicit --output')
    build.add_argument('--root', type=Path, required=True)
    build.add_argument('--output', type=Path)
    check = sub.add_parser('check', help='check metadata or full package bytes against a trusted --root')
    check.add_argument('--installed-root', type=Path, required=True)
    check.add_argument('--root', type=Path, help='trusted checkout; compare the full installed packages to this source')
    check.add_argument('--skill', nargs='+', required=True)
    check.add_argument('--python-syntax', action='store_true', help='also compile selected Python sources in memory')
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
    archive = sub.add_parser('retire', help='inspect or archive retired copies; replacement checks need a trusted --root')
    archive.add_argument('--skill', nargs='+', required=True)
    archive.add_argument('--target', type=Path, required=True)
    archive.add_argument('--agent', choices=sorted(AGENTS), required=True)
    archive.add_argument('--scope', choices=['project', 'global'], required=True)
    archive.add_argument('--root', type=Path, help='trusted source checkout for full replacement verification')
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
            result = check_installed(args.installed_root, args.skill, args.root, python_syntax=args.python_syntax)
            errors = []
        elif args.command == 'retire':
            installed = install_location(args.target, args.agent, args.scope)
            roots = [args.target / relative for relative in (*AGENTS.values(), '.codex/skills')]
            siblings = [root for root in roots if root != installed]
            if args.backup is None and (args.preview or args.approval or args.replacement):
                raise DependencyError('a verified preview or approval requires an explicit --backup path')
            if args.preview and args.approval:
                raise DependencyError('--preview cannot use --approval')
            if args.root is not None:
                source_root, graph, inventory, source_provenance = trusted_source(args.root)
            else:
                source_root, graph, source_provenance = None, None, None
                inventory = previous_release()
            result = retire(installed, args.skill, other_roots=siblings, inventory=inventory)
            retired_names = sorted(set(args.skill))
            needs_replacement = any(inventory['replacements'][name] for name in retired_names)
            if needs_replacement and (source_root is None or not args.replacement):
                if args.backup is not None:
                    raise DependencyError('--root and --replacement are required to verify a replacement closure')
                reason = 'replacement closure is unverified; use --root and --replacement before preview or archive'
                blocked = set(result['eligible']).intersection(
                    name for name in retired_names if inventory['replacements'][name])
                result['eligible'] = [name for name in result['eligible'] if name not in blocked]
                result['preserved'].update((name, reason) for name in sorted(blocked))
            if args.backup is not None:
                selection = sorted(set(args.replacement or []))
                if selection and source_root is None:
                    raise DependencyError('--root trusted source is required to verify a replacement closure')
                if graph is None:
                    graph = {}
                replacements = closure(graph, selection)
                for name in retired_names:
                    choices = inventory['replacements'][name]
                    if choices and not selection:
                        raise DependencyError(f'{name}: --replacement and a trusted --root are required')
                    if choices and not set(choices).intersection(replacements):
                        raise DependencyError(f'{name}: --replacement closure must contain one of {", ".join(choices)}')
                source_fingerprints = {}
                if replacements:
                    source_skills = safe_path(source_root, source_root / 'skills')
                    source_fingerprints = {
                        name: fingerprint(safe_path(source_skills, source_skills / name))
                        for name in replacements
                    }

                def replacement_snapshot():
                    if source_root is not None:
                        current_root, current_graph, current_inventory, current_provenance = trusted_source(source_root)
                        if (current_provenance != source_provenance or current_graph != graph
                                or current_inventory != inventory):
                            raise DependencyError('trusted source identity or retirement policy changed since preview')
                        current_source_skills = safe_path(current_root, current_root / 'skills')
                        current_fingerprints = {
                            name: fingerprint(safe_path(current_source_skills, current_source_skills / name))
                            for name in replacements
                        }
                    else:
                        current_fingerprints = {}
                    if current_fingerprints != source_fingerprints:
                        raise DependencyError('replacement source changed since preview')
                    state = {}
                    for name in replacements:
                        if read_package(installed, name) != graph[name]:
                            raise DependencyError(f'{name}: replacement declaration differs from the current catalog')
                        digest = fingerprint(safe_path(installed, installed / name))
                        if digest != source_fingerprints[name]:
                            raise DependencyError(f'{name}: installed package differs from the trusted source; preserve it')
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
                         'source_root': str(source_root) if source_root is not None else None,
                         'source_provenance': source_provenance,
                         'replacement_closure': replacements,
                         'source_fingerprints': source_fingerprints,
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

                    result = retire(installed, args.skill, backup, siblings, guard, inventory)
                result.update(scope)
                result['approval'] = digest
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
