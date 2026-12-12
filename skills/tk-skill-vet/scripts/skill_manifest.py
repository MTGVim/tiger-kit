"""Read skill identities and dependency declarations without executing skills."""
import json
from pathlib import Path
import re
import stat

ID = re.compile(r'tk-[a-z0-9]+(?:-[a-z0-9]+)*\Z')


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
        try:
            info = part.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        if (stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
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
    if name != 'tk-writing':
        reference = '../tk-writing/' + reference
        if 'tk-writing' not in requires:
            raise DependencyError(f'{name}: missing tk-writing dependency for CLI argument rules')
    if f']({reference})' not in body:
        raise DependencyError(f'{name}: missing shared CLI argument rules link')

    resources = {
        'tk-writing': 'references/cli-arguments.md',
        'tk-explain': 'references/design-system-playground.html',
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
