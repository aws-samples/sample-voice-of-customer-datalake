"""No test under ``lambda/api/test`` imports an API module through ``api.``, and no test file imports one both ways.

Why: ``lambda/api/test/conftest.py`` puts ``lambda/api`` on ``sys.path``, so the API's tests import its modules bare
(``import projects``). The same file imported as ``api.projects`` is a second module object with its own globals: a
module it imports is bound again, a patch of one copy misses the other, and a registry filled by one copy is empty in
the other. A reader test that imported ``api.metrics_handler`` rebound ``adoption_metrics_routes``'s bound reader for
every later test in the process, and the adoption tests failed only when the two ran together.

What counts: ``import api.X``, ``from api import X`` and ``from api.X import ...`` where ``lambda/api/X.py`` exists,
at any depth in the file (a function's own import counts), and in ``lambda/api/test`` a string literal given to a
call that names one that way (a patch target: ``patch('api.X.name')`` imports ``api.X``); ``api.test`` helpers are
not API modules. Outside ``lambda/api/test`` the bare name is not on the path, so ``api.X`` is how those tests reach
the API; there only a file importing one module both ways is refused, a bare name its own lambda folder holds a
file of (``handler``, its own ``handler.py``) being that folder's module, not the API's.

Limits: the syntax tree only. An ``importlib`` call or a patch target built from a computed name is not seen; nor is
one module imported bare by one test file and through ``api.`` by another (both run in one process in a full run).
Exit 1 listing each import refused.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

API_TESTS = 'lambda/api/test/'


def api_modules(root: Path) -> set[str]:
    return {path.stem for path in (root / 'lambda' / 'api').glob('*.py') if path.stem != '__init__'}


def _imports(tree: ast.AST, modules: set[str]) -> Iterable[tuple[int, str, bool]]:
    """Each import of an API module: its line, the module, and whether it went through ``api.``."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split('.')
                if head[0] == 'api' and len(head) > 1 and head[1] in modules:
                    yield node.lineno, head[1], True
                elif head[0] in modules:
                    yield node.lineno, head[0], False
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            head = node.module.split('.')
            if head == ['api']:
                for alias in node.names:
                    if alias.name in modules:
                        yield node.lineno, alias.name, True
            elif head[0] == 'api' and head[1] in modules:
                yield node.lineno, head[1], True
            elif head[0] in modules:
                yield node.lineno, head[0], False


def _patch_targets(tree: ast.AST, modules: set[str]) -> Iterable[tuple[int, str]]:
    """Each string argument of a call that names an API module through ``api.``: its line and the module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for arg in [*node.args, *(keyword.value for keyword in node.keywords)]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    head = arg.value.split('.')
                    if len(head) > 1 and head[0] == 'api' and head[1] in modules:
                        yield arg.lineno, head[1]


def own_modules(root: Path, path: str) -> set[str]:
    """The module names the test file ``path``'s own lambda folder holds (its test folder's parent, else its own)."""
    folder = (root / path).parent
    folder = folder.parent if folder.name == 'test' else folder
    return {file.stem for file in folder.glob('*.py')}


def refused_imports(path: str, source: str, modules: set[str], own: frozenset[str] = frozenset()) -> list[str]:
    tree = ast.parse(source, filename=path)
    found = list(_imports(tree, modules))
    bare = {module for _, module, through_api in found if not through_api and module not in own}
    in_api_tests = path.startswith(API_TESTS)
    problems: list[str] = []
    for line, module, through_api in found:
        if through_api and in_api_tests:
            problems.append(f'{path}:{line} imports {module} through api.: import it bare, as the API tests do')
        elif through_api and module in bare:
            problems.append(f'{path}:{line} imports {module} both bare and through api.: one way only')
    if in_api_tests:
        problems += [f'{path}:{line} patches {module} through api.: name the module bare, as the API tests import it'
                     for line, module in _patch_targets(tree, modules)]
    return problems


def tracked_python(root: Path) -> list[str]:
    """The repo's Python files under lambda/, as git lists them."""
    return subprocess.run(['git', 'ls-files', '--', 'lambda/*.py'],  # noqa: S607 — git from PATH
                          cwd=root, check=True, capture_output=True, text=True).stdout.split()


def main(root: Path | None = None, files: list[str] | None = None) -> int:
    """Check every test file of ``files`` (git's list of lambda/'s Python files when None) under ``root`` (the working
    directory when None); prints each refusal, 1 when there is one."""
    root = Path.cwd() if root is None else root
    modules = api_modules(root)
    problems: list[str] = []
    for path in tracked_python(root) if files is None else files:
        if '/test/' in path or Path(path).name.startswith('test_'):
            own = frozenset() if path.startswith(API_TESTS) else frozenset(own_modules(root, path))
            problems += refused_imports(path, (root / path).read_text(encoding='utf-8'), modules, own)
    for line in problems:
        print(line)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
