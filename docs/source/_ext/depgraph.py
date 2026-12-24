from __future__ import annotations

import ast
import fnmatch
import html
import sys
from pathlib import Path

from sphinx.application import Sphinx
from sphinx.util import logging

logger = logging.getLogger(__name__)

NOT_EXTERNAL = set(sys.stdlib_module_names) | {"__future__"}
IGNORED_BASES = {"object", "ABC", "abc.ABC", "Generic", "typing.Generic"}


def _discover(pkg_dir: Path, exclude: list[str]) -> dict[str, tuple[Path, bool]]:
    base = pkg_dir.parent
    found: dict[str, tuple[Path, bool]] = {}
    for path in sorted(pkg_dir.rglob("*.py")):
        parts = list(path.relative_to(base).with_suffix("").parts)
        is_pkg = parts[-1] == "__init__"
        if is_pkg:
            parts.pop()
        name = ".".join(parts)
        if not any(fnmatch.fnmatchcase(name, pattern) for pattern in exclude):
            found[name] = (path, is_pkg)
    return found


def _is_type_checking(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _imports(node: ast.AST, typing_only: bool = False):
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        yield node, typing_only
    elif isinstance(node, ast.If) and _is_type_checking(node.test):
        for child in node.body:
            yield from _imports(child, True)
        for child in node.orelse:
            yield from _imports(child, typing_only)
    else:
        for child in ast.iter_child_nodes(node):
            yield from _imports(child, typing_only)


def _resolve(target: str, known: dict) -> str | None:
    while target:
        if target in known:
            return target
        target = target.rpartition(".")[0]
    return None


def _from_module(node: ast.ImportFrom, package: str) -> str:
    if node.level:
        parts = package.split(".") if package else []
        base = parts[: len(parts) - (node.level - 1)]
        return ".".join(base + ([node.module] if node.module else []))
    return node.module or ""


def _edges_of(
    name: str, path: Path, is_pkg: bool, known: dict
) -> tuple[dict[str, bool], dict[str, bool]]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return {}, {}
    package = name if is_pkg else name.rpartition(".")[0]
    edges: dict[str, bool] = {}
    external: dict[str, bool] = {}

    def add(target: str, typing_only: bool, absolute: bool = True) -> None:
        dst = _resolve(target, known)
        if dst:
            if dst != name:
                edges[dst] = (
                    edges.get(dst, True) and typing_only
                )
        elif absolute:
            top = target.partition(".")[0]
            if top and top not in NOT_EXTERNAL:
                external[top] = external.get(top, True) and typing_only

    for node, typing_only in _imports(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                add(alias.name, typing_only)
            continue
        module = _from_module(node, package)
        submodules = [
            f"{module}.{a.name}" for a in node.names if f"{module}.{a.name}" in known
        ]
        if submodules:
            for sub in submodules:
                add(sub, typing_only)
        else:
            add(module, typing_only, absolute=not node.level)
    return edges, external


def _cycle_members(nodes: list[str], graph: dict[str, set[str]]) -> dict[str, str]:
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    in_cycle: dict[str, str] = {}
    counter = 0

    def visit(v: str) -> None:
        nonlocal counter
        index[v] = low[v] = counter
        counter += 1
        stack.append(v)
        on_stack.add(v)
        for w in graph.get(v, ()):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            members = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                members.append(w)
                if w == v:
                    break
            if len(members) > 1:
                for w in members:
                    in_cycle[w] = v

    for node in nodes:
        if node not in index:
            visit(node)
    return in_cycle


def _summary(path: Path) -> str:
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return ""
    return " ".join(doc.strip().split("\n\n")[0].split()) if doc else ""


def _q(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _build_dot(
    modules: dict[str, tuple[Path, bool]],
    root: str,
    url_prefix: str,
    cycle_color: str,
    external_colors: tuple[str, str] | None,
) -> tuple[str, list[str]]:
    parsed = {
        name: _edges_of(name, path, is_pkg, modules)
        for name, (path, is_pkg) in modules.items()
    }
    edges = {name: internal for name, (internal, _) in parsed.items()}
    third_party = (
        {name: ext for name, (_, ext) in parsed.items()} if external_colors else {}
    )
    runtime = {
        name: {dst for dst, typing_only in deps.items() if not typing_only}
        for name, deps in edges.items()
    }
    in_cycle = _cycle_members(sorted(modules), runtime)

    used = {name for name, deps in edges.items() if deps} | {
        dst for deps in edges.values() for dst in deps
    }
    nodes = {
        name for name, (_, is_pkg) in modules.items() if not is_pkg or name in used
    }

    by_parent: dict[str, list[str]] = {}
    for name in modules:
        if name == root:
            continue
        parent = name.rpartition(".")[0]
        while parent and parent not in modules:
            parent = parent.rpartition(".")[0]
        by_parent.setdefault(parent, []).append(name)

    def has_nodes(pkg: str) -> bool:
        return pkg in nodes or any(has_nodes(child) for child in by_parent.get(pkg, []))

    def node_line(name: str, label: str, depth: int) -> str:
        attrs = [f"label={_q(label)}"]
        if url_prefix:
            url = f"{url_prefix.rstrip('/')}/{name.replace('.', '/')}/index.html"
            attrs += [f"URL={_q(url)}", 'target="_top"']
        summary = _summary(modules[name][0])
        attrs.append(f"tooltip={_q(f'{name}: {summary}' if summary else name)}")
        return "  " * depth + f"{_q(name)} [{', '.join(attrs)}];"

    lines = [
        "digraph module_dependencies {",
        "  rankdir=LR;",
        "  newrank=true;",
        "  ranksep=0.7; nodesep=0.25;",
        "",
    ]

    def emit(parent: str, depth: int) -> None:
        indent = "  " * depth
        for name in sorted(by_parent.get(parent, [])):
            if not has_nodes(name):
                continue
            if modules[name][1]:
                lines.append(f"{indent}subgraph {_q('cluster_' + name)} {{")
                lines.append(
                    f'{indent}  label={_q(name.rpartition(".")[2])}; labeljust=l; style="rounded"; fontsize=11;'
                )
                if name in nodes:
                    lines.append(node_line(name, "__init__", depth + 1))
                emit(name, depth + 1)
                lines.append(f"{indent}}}")
            else:
                lines.append(node_line(name, name.rpartition(".")[2], depth))

    if root in nodes:
        lines.append(node_line(root, root, 1))
    emit(root, 1)
    externals = sorted({pkg for deps in third_party.values() for pkg in deps})
    if externals:
        fill, border = external_colors
        lines.append('  subgraph "cluster_third_party" {')
        lines.append(
            '    label="third-party"; labeljust=l; style="rounded"; fontsize=11;'
        )
        for pkg in externals:
            lines.append(
                f'    {_q("ext:" + pkg)} [label={_q(pkg)}, fillcolor={_q(fill)}, color={_q(border)}, tooltip={_q("third-party package " + pkg)}];'
            )
        lines.append("  }")
    lines.append("")

    for name in sorted(edges):
        if name not in nodes:
            continue
        for dst, typing_only in sorted(edges[name].items()):
            if dst not in nodes:
                continue
            attrs = []
            if typing_only:
                attrs.append("style=dashed")
            elif in_cycle.get(name) and in_cycle.get(name) == in_cycle.get(dst):
                attrs += [f"color={_q(cycle_color)}", "penwidth=2"]
            suffix = f" [{', '.join(attrs)}]" if attrs else ""
            lines.append(f"  {_q(name)} -> {_q(dst)}{suffix};")
    for name in sorted(third_party):
        for pkg, typing_only in sorted(third_party[name].items()):
            suffix = " [style=dashed]" if typing_only else ""
            lines.append(f"  {_q(name)} -> {_q('ext:' + pkg)}{suffix};")
    lines.append("}")

    cycles: dict[str, list[str]] = {}
    for name, comp in in_cycle.items():
        cycles.setdefault(comp, []).append(name)
    return "\n".join(lines) + "\n", [
        " <-> ".join(sorted(group)) for group in cycles.values()
    ]


def _module_classes(name: str, path: Path, is_pkg: bool):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return {}, {}
    package = name if is_pkg else name.rpartition(".")[0]
    aliases: dict[str, str] = {}
    for node, _ in _imports(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.partition(".")[0]
                aliases[alias.asname or top] = alias.name if alias.asname else top
        else:
            module = _from_module(node, package)
            for alias in node.names:
                if alias.name != "*":
                    aliases[alias.asname or alias.name] = (
                        f"{module}.{alias.name}" if module else alias.name
                    )
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    return classes, aliases


def _dotted(expr: ast.expr) -> str | None:
    if isinstance(expr, ast.Subscript):
        expr = expr.value
    parts = []
    while isinstance(expr, ast.Attribute):
        parts.append(expr.attr)
        expr = expr.value
    if isinstance(expr, ast.Name):
        parts.append(expr.id)
        return ".".join(reversed(parts))
    return None


def _internal_class(fq: str, table: dict, depth: int = 0) -> str | None:
    module, _, cls = fq.rpartition(".")
    if module not in table or depth > 5:
        return None
    classes, aliases = table[module]
    if cls in classes:
        return fq
    return _internal_class(aliases[cls], table, depth + 1) if cls in aliases else None


def _build_class_dot(
    modules: dict[str, tuple[Path, bool]],
    root: str,
    url_prefix: str,
    external_colors: tuple[str, str],
) -> str:
    table = {
        name: _module_classes(name, path, is_pkg)
        for name, (path, is_pkg) in modules.items()
    }
    edges: set[tuple[str, str]] = set()
    for module, (classes, aliases) in table.items():
        for cls, node in classes.items():
            for base in node.bases:
                dotted = _dotted(base)
                if not dotted:
                    continue
                head, _, rest = dotted.partition(".")
                if head in classes and not rest:
                    fq = f"{module}.{head}"
                elif head in aliases:
                    fq = aliases[head] + (f".{rest}" if rest else "")
                else:
                    fq = dotted
                if fq in IGNORED_BASES:
                    continue
                edges.add(
                    (_internal_class(fq, table) or f"ext:{fq}", f"{module}.{cls}")
                )

    fill, border = external_colors
    lines = [
        "digraph class_hierarchy {",
        "  rankdir=LR;",
        "  nodesep=0.25; ranksep=0.6;",
        "",
    ]
    if not edges:
        lines.append(
            f'  none [label={_q("no class inheritance found in " + root)}, shape=plaintext, style=""];'
        )
    for node_id in sorted({n for edge in edges for n in edge}):
        if node_id.startswith("ext:"):
            label = _q(node_id[4:])
            lines.append(
                f"  {_q(node_id)} [label={label}, fillcolor={_q(fill)}, color={_q(border)}];"
            )
            continue
        module, _, cls = node_id.rpartition(".")
        short = module[len(root) + 1 :] if module.startswith(root + ".") else module
        label = f'<{html.escape(cls)}<BR/><FONT POINT-SIZE="9">{html.escape(short or root)}</FONT>>'
        summary = ast.get_docstring(table[module][0][cls]) or ""
        summary = " ".join(summary.strip().split("\n\n")[0].split())
        attrs = [
            f"label={label}",
            f"tooltip={_q(f'{node_id}: {summary}' if summary else node_id)}",
        ]
        if url_prefix:
            url = f"{url_prefix.rstrip('/')}/{module.replace('.', '/')}/index.html#{node_id}"
            attrs += [f"URL={_q(url)}", 'target="_top"']
        lines.append(f"  {_q(node_id)} [{', '.join(attrs)}];")
    lines.append("")
    for base, sub in sorted(edges):
        lines.append(f"  {_q(base)} -> {_q(sub)} [dir=back, arrowtail=empty];")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _write_if_changed(path: Path, text: str) -> None:
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _generate(app: Sphinx) -> None:
    cfg = app.config
    if not cfg.depgraph_package:
        return
    pkg_dir = (Path(app.confdir) / cfg.depgraph_package).resolve()
    if not (pkg_dir / "__init__.py").is_file():
        logger.warning("depgraph: %s is not a Python package (no __init__.py)", pkg_dir)
        return

    modules = _discover(pkg_dir, list(cfg.depgraph_exclude))
    external = tuple(cfg.depgraph_external_colors) if cfg.depgraph_external else None
    dot, cycles = _build_dot(
        modules,
        pkg_dir.name,
        cfg.depgraph_url_prefix,
        cfg.depgraph_cycle_color,
        external,
    )

    _write_if_changed(Path(app.srcdir) / cfg.depgraph_output, dot)
    if cfg.depgraph_classes_output:
        classes_dot = _build_class_dot(
            modules,
            pkg_dir.name,
            cfg.depgraph_url_prefix,
            tuple(cfg.depgraph_external_colors),
        )
        _write_if_changed(Path(app.srcdir) / cfg.depgraph_classes_output, classes_dot)
    logger.info("depgraph: %d modules -> %s", len(modules), cfg.depgraph_output)
    for cycle in cycles:
        logger.info("depgraph: import cycle: %s", cycle)


def setup(app: Sphinx) -> dict:
    app.add_config_value("depgraph_package", "", "env")
    app.add_config_value("depgraph_output", "_generated/module-deps.dot", "env")
    app.add_config_value("depgraph_url_prefix", "../autoapi", "env")
    app.add_config_value("depgraph_exclude", ["*.__main__"], "env")
    app.add_config_value("depgraph_cycle_color", "#e0382c", "env")
    app.add_config_value("depgraph_external", True, "env")
    app.add_config_value("depgraph_external_colors", ("#80b9f3", "#1a5fa8"), "env")
    app.add_config_value(
        "depgraph_classes_output", "_generated/class-hierarchy.dot", "env"
    )
    app.connect("builder-inited", _generate)
    return {"version": "1.0", "parallel_read_safe": True, "parallel_write_safe": True}
