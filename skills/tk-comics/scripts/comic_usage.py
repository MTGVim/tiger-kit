"""대본을 실행하지 않고 엔진 함수 호출과 컷 인수를 집계한다."""

import ast
from collections import Counter
from inspect import Parameter, isfunction, signature
from symtable import symtable
from tokenize import open as open_source

import comic
import direction
import lesson
import diagrams
from tkchar.gesture import check_hands


def call_arguments(node, params):
    positional = [
        key
        for key, param in params.items()
        if param.kind in (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD)
    ]
    args = {}
    unknown = set()
    index = 0
    for value in node.args:
        if isinstance(value, ast.Starred):
            sequence = value.value
            if not isinstance(sequence, (ast.Tuple, ast.List)) or any(
                isinstance(item, ast.Starred) for item in sequence.elts
            ):
                unknown.update(positional[index:])
                break
            values = sequence.elts
        else:
            values = (value,)
        args.update(zip(positional[index:], values))
        index += len(values)
    for kw in node.keywords:
        if kw.arg is not None:
            args[kw.arg] = kw.value
        elif isinstance(kw.value, ast.Dict) and all(
            isinstance(key, ast.Constant) and isinstance(key.value, str)
            for key in kw.value.keys
        ):
            args.update(
                (key.value, value) for key, value in zip(kw.value.keys, kw.value.values)
            )
        else:
            unknown.update(
                key
                for key, param in params.items()
                if param.kind in (Parameter.POSITIONAL_OR_KEYWORD, Parameter.KEYWORD_ONLY)
            )
    return args, unknown


def check_literals(node, name, target):
    """대본의 위치 인수와 키워드에서 확인할 수 있는 값만 검사한다."""
    params = signature(comic.draw_actor if name == "actor" else target).parameters
    args, unknown = call_arguments(node, params)
    known = {}
    for key in (
        "size",
        "reach",
        "held",
        "angle",
        "position",
        "caption_position",
        "width",
        "value",
        "intro",
        "kind",
        "title",
        "cols",
        "heading",
    ):
        if key in args:
            try:
                known[key] = ast.literal_eval(args[key])
            except (ValueError, TypeError):
                pass
    unknown.update(args)
    unknown.difference_update(known)
    if name == "actor":
        check_hands(known.get("held"), known.get("reach"), known.get("angle") == "back")
    minimum_size = {"say": 22, "dialogue": 24, "caption": 22, "formula": 28}.get(name, 19)
    if "size" in known:
        size = known["size"]
        if type(size) not in (int, float) or not size >= minimum_size:
            raise ValueError(f"{name} 글자 크기는 {minimum_size} 이상입니다.")
    if name in ("say", "label", "word") and isinstance(known.get("value"), str):
        value = known["value"]
        size = minimum_size if "size" in unknown else known.get("size", params["size"].default)
        width = known.get("width", params["width"].default)
        can_measure = "width" not in unknown and ("size" not in unknown or "width" in known)
        if name == "say":
            if can_measure and (width is not None or "kind" not in unknown):
                kind = known.get("kind", params["kind"].default)
                comic._balloon(value, kind, size, width)
            else:
                comic._balloon_lines(value)
        elif can_measure:
            comic.pr.measure(value, size, width, use_outlines=name == "label")
    if name in ("caption", "tableau"):
        if known.get("position", known.get("caption_position", "top")) not in (
            "top",
            "top-left",
            "bottom",
        ):
            raise ValueError("설명 위치는 top-left, top, bottom 중에서 고르세요.")
    if name in ("save", "render") and isinstance(known.get("intro"), str):
        cols = (
            known.get("cols")
            if "cols" in args or any(kw.arg is None for kw in node.keywords)
            else 1
        )
        comic._heading(
            known.get("title", "?"),
            known["intro"],
            cols * 620 + 20 if isinstance(cols, int) else None,
            known.get("heading", True),
        )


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
        "comic": {
            name: getattr(comic, name)
            for name in (
                "panel",
                "actor",
                "say",
                "label",
                "word",
                "dialogue",
                "save",
                "render",
            )
        },
        "diagrams": {"formula": diagrams.formula},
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
        if (
            isinstance(node, ast.ImportFrom)
            and not node.level
            and node.module in functions
        ):
            for alias in node.names:
                candidates = (
                    functions[node.module] if alias.name == "*" else [alias.name]
                )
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
    errors = []
    positions = Counter()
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
        try:
            check_literals(node, name, target)
        except (TypeError, ValueError, OverflowError) as error:
            errors.append(f"{node.lineno}행 {name} · {error}")
        if module == "direction":
            calls[name] += 1
            if name in ("caption", "tableau"):
                keys = {kw.arg: kw.value for kw in node.keywords}
                if name == "caption" or "caption" in keys:
                    pos = (
                        node.args[1]
                        if name == "caption" and len(node.args) > 1
                        else keys.get(
                            "position" if name == "caption" else "caption_position"
                        )
                    )
                    positions[
                        "top"
                        if pos is None
                        else pos.value
                        if isinstance(pos, ast.Constant)
                        and pos.value in ("top", "top-left", "bottom")
                        else "?"
                    ] += 1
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
        return (
            ", ".join(f"{name}={count}" for name, count in sorted(counts.items()))
            or "-"
        )

    summary = (
        f"direction import: {', '.join(sorted(imports)) or '-'}"
        f" | 호출: {counts_text(calls)} | cut: {counts_text(cuts)}"
        f" | shape: {counts_text(shapes)} | lesson: {'예' if has_lesson else '미확인'}"
    )
    if positions:
        summary += f" | caption: {counts_text(positions)}"
    if errors:
        raise ValueError(" / ".join(" ".join(error.splitlines()) for error in errors))
    if not calls:
        summary += (
            " | 경고: direction 호출을 찾지 못했습니다. 컷 표의 연출과 대조하세요."
        )
    print(summary)
