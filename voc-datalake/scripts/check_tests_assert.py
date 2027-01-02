#!/usr/bin/env python3
"""Every pytest test asserts something: a bare ``assert``, ``pytest.raises``/``warns``/``fail``, a mock's
``assert_*`` method, or a helper that does one of those: the module's own functions, and the ones it imports from a
sibling test module (``from test_<x> import <name>``, ``test_<x>.py`` beside it: a suite's shared checks), each
followed through its own module's functions. A test that asserts nothing passes whatever the code does. Exit 1
listing each one."""
from __future__ import annotations

import ast
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ASSERTING_CALLS = {'raises', 'warns', 'fail', 'deprecated_call'}
ASSERTING_PREFIXES = ('assert', 'expect')


def _call_name(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Attribute):
        return func.attr
    return func.id if isinstance(func, ast.Name) else ''


#: A module's names a call may reach: each a function and the namespace its own body's calls resolve in.
Namespace = dict[str, tuple[ast.AST, 'Namespace']]


def _asserts(node: ast.AST, names: Namespace, seen: set[int]) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Assert):
            return True
        if not isinstance(sub, ast.Call):
            continue
        name = _call_name(sub)
        if name in ASSERTING_CALLS or name.startswith(ASSERTING_PREFIXES):
            return True
        if name in names and id(names[name][0]) not in seen:
            helper, theirs = names[name]
            seen.add(id(helper))
            if _asserts(helper, theirs, seen):
                return True
    return False


def _test_files() -> list[str]:
    listed = subprocess.run(['git', 'ls-files', '*.py'], capture_output=True, text=True, check=True).stdout.split()  # noqa: S607 — git from PATH
    return [f for f in listed if f.rsplit('/', 1)[-1].startswith('test_') or f.endswith('_test.py')]


def _functions(tree: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]


def _namespace(source: str, sibling: Callable[[str], str | None], modules: dict[str, Namespace]) -> Namespace:
    """The names a module's calls may reach: the functions it imports from a sibling test module (``from test_<x>
    import <name>``, or ``from .test_<x>``, by the name it uses, resolving in that module's own namespace), in its imports' order, so a later
    import of the same name from anywhere else rebinds it away; then its own functions, which take a name's place. A
    test function is never a helper."""
    tree = ast.parse(source)
    names: Namespace = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module = node.module or ''
        followed = node.level <= 1 and module.startswith('test_') and '.' not in module
        theirs = _module(module, sibling, modules) if followed else None
        for alias in node.names:
            bound = alias.asname or alias.name
            names.pop(bound, None)
            if theirs is not None and alias.name in theirs:
                names[bound] = theirs[alias.name]
    for function in _functions(tree):
        if not function.name.startswith('test_'):
            names[function.name] = (function, names)
    return names


def _module(module: str, sibling: Callable[[str], str | None], modules: dict[str, Namespace]) -> Namespace | None:
    """A sibling test module's namespace, read once (a module importing back from one being read sees it empty)."""
    if module not in modules:
        source = sibling(module)
        if source is None:
            return None
        modules[module] = {}
        modules[module].update(_namespace(source, sibling, modules))
    return modules[module]


def silent_tests(path: str, source: str, sibling: Callable[[str], str | None]) -> list[str]:
    """``path:line name`` of each test in ``source`` that asserts nothing; ``sibling(module)``: the source of a module
    beside it, or None."""
    names = _namespace(source, sibling, {})
    return [f'{path}:{f.lineno} {f.name}' for f in _functions(ast.parse(source, filename=path))
            if f.name.startswith('test_') and not _asserts(f, names, set())]


def _sibling_of(path: str) -> Callable[[str], str | None]:
    def read(module: str) -> str | None:
        candidate = Path(path).parent / f'{module}.py'
        return candidate.read_text(encoding='utf-8') if candidate.is_file() else None
    return read


def main() -> int:
    silent: list[str] = []
    for path in _test_files():
        silent.extend(silent_tests(path, Path(path).read_text(encoding='utf-8'), _sibling_of(path)))
    for line in silent:
        print(f'test asserts nothing: {line}')
    return 1 if silent else 0


if __name__ == '__main__':
    sys.exit(main())
