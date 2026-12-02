"""Read an installed skill's identity before executing its Python helpers."""

import re


def check_identity(path, expected_name):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"{expected_name}: missing or unsafe SKILL.md")
    frontmatter = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", path.read_text(encoding="utf-8"), re.S)
    if not frontmatter:
        raise ValueError(f"{expected_name}: SKILL.md identity mismatch (missing frontmatter)")
    try:
        import yaml
    except ImportError:
        raise ValueError("PyYAML is required to validate SKILL.md; provision it only in an approved Python environment") from None

    checked_nodes = set()

    class IdentityLoader(yaml.SafeLoader):
        def flatten_mapping(self, node):
            # Check the original keys before YAML merge expansion modifies them.
            if id(node) not in checked_nodes:
                checked_nodes.add(id(node))
                names = sum(isinstance(key, yaml.ScalarNode) and key.value == "name" for key, _ in node.value)
                if names > 1:
                    raise yaml.YAMLError("duplicate identity key")
            return super().flatten_mapping(node)

    try:
        metadata = yaml.load(frontmatter[1], Loader=IdentityLoader)
    except (yaml.YAMLError, ValueError, TypeError, AttributeError, RecursionError):
        raise ValueError(f"{expected_name}: SKILL.md identity mismatch (invalid YAML frontmatter)") from None
    if not isinstance(metadata, dict) or metadata.get("name") != expected_name:
        raise ValueError(f"{expected_name}: SKILL.md identity mismatch (exact name required)")
