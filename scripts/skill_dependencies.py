#!/usr/bin/env python3
"""Repository entry point for skill catalog validation and maintenance."""
import importlib.util
from pathlib import Path
import sys

_IMPL = Path(__file__).resolve().parents[1] / 'scripts/tk_sync/skill_dependencies.py'
_SPEC = importlib.util.spec_from_file_location('_tk_skill_dependencies', _IMPL)
assert _SPEC is not None and _SPEC.loader is not None
_BYTECODE = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    _MODULE = importlib.util.module_from_spec(_SPEC)
    _SPEC.loader.exec_module(_MODULE)
finally:
    sys.dont_write_bytecode = _BYTECODE
validate_dependencies = _MODULE.validate_dependencies
main = _MODULE.main

if __name__ == '__main__':
    # retire can move installed copies, so it runs only under the Python the user approved.
    if sys.argv[1:2] and sys.argv[1] in ('validate', 'build-catalog', 'check', 'plan'):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        sys.dont_write_bytecode = True
        import cached_yaml
        sys.dont_write_bytecode = _BYTECODE
        _code = cached_yaml.rerun(__file__, sys.argv[1:])
        if _code is not None:
            sys.exit(_code)
    sys.exit(main())
