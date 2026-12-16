"""대본을 실행하지 않고 엔진 함수 호출과 컷 인수를 집계한다."""

import ast
from collections import Counter
from inspect import isfunction, signature
from symtable import symtable
from tokenize import open as open_source

import comic
import direction
import lesson


def shadowed_names(table):
    names = {
        symbol.get_name()
        for symbol in table.get_symbols()
        if symbol.is_assigned()
        or symbol.is_parameter()
        or (table.get_type() != "module" and symbol.is_imported())
    }
    for child in table.get_children():
        names.update(shadowed_names(child))
    return names


def report(path):
    with open_source(path) as source:
        code = source.read()
    tree = ast.parse(code, filename=str(path))
    nodes = list(ast.walk(tree))
    shadowed = shadowed_names(symtable(code, str(path), "exec"))
    import_counts = Counter(
        node.asname or node.name.partition(".")[0]
        for node in nodes
        if isinstance(node, ast.alias)
    )
    functions = {
        "comic": {"panel": comic.panel},
        "direction": {
            name: value
            for name, value in vars(direction).items()
            if not name.startswith("_")
            and isfunction(value)
            and value.__module__ == direction.__name__
        },
        "lesson": {"lesson": lesson.lesson},
    }
    modules, names, imports = {}, {}, set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in functions:
                    binding = alias.asname or alias.name
                    if import_counts[binding] == 1:
                        modules[binding] = alias.name
                    if alias.name == "direction":
                        imports.add("direction")
        if isinstance(node, ast.ImportFrom) and not node.level and node.module in functions:
            for alias in node.names:
                candidates = functions[node.module] if alias.name == "*" else [alias.name]
                for name in candidates:
                    if name in functions[node.module]:
                        binding = alias.asname or name
                        expected_imports = 0 if alias.name == "*" else 1
                        if import_counts[binding] == expected_imports:
                            names[binding] = (node.module, name)
                        if node.module == "direction":
                            imports.add(name)

    calls, cuts, shapes = Counter(), Counter(), Counter()
    has_lesson = False
    for node in nodes:
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Name) and fn.id not in shadowed:
            module, name = names.get(fn.id, (None, None))
        elif isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
            if fn.value.id in shadowed:
                continue
            module, name = modules.get(fn.value.id), fn.attr
        else:
            continue
        target = functions.get(module, {}).get(name)
        if target is None:
            continue
        if module == "direction":
            calls[name] += 1
        if module == "lesson":
            has_lesson = True
        parameters = signature(target).parameters
        keywords = {kw.arg: kw.value for kw in node.keywords}
        for key, counts in (("cut", cuts), ("shape", shapes)):
            if key not in parameters:
                continue
            value = keywords.get(key)
            if (
                isinstance(value, ast.Constant)
                and isinstance(value.value, str)
                and value.value.isidentifier()
            ):
                counts[value.value] += 1
            elif value is not None or None in keywords:
                counts["?"] += 1
            else:
                counts[parameters[key].default] += 1

    def counts_text(counts):
        return ", ".join(f"{name}={count}" for name, count in sorted(counts.items())) or "-"

    summary = (
        f"direction import: {', '.join(sorted(imports)) or '-'}"
        f" | 호출: {counts_text(calls)} | cut: {counts_text(cuts)}"
        f" | shape: {counts_text(shapes)} | lesson: {'예' if has_lesson else '미확인'}"
    )
    if not calls:
        summary += " | 경고: direction 호출을 찾지 못했습니다. 컷 표의 연출과 대조하세요."
    print(summary)
