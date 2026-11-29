"""A pytest node, found statically: the file pytest would collect, the class and the function, and what skips them.

The rules come from voc-datalake/pytest.ini (the gate's own pytest config): the rootdir is voc-datalake/, a file must
be under a ``testpaths`` folder, never under a ``norecursedirs`` folder or an ``--ignore=`` path of ``addopts``, and
match ``python_files``; a class must match ``python_classes`` and have no ``__init__``; a function must match
``python_functions``. Two definitions of one name in one scope are refused (pytest keeps the last, so the first
never runs). Skips: ``@pytest.mark.skip`` / ``skipif`` / ``xfail`` on the function or its class, a ``pytestmark``
(plain or annotated) of the module or the class, a module-level ``pytest.skip(...)``, and a mark bound to a
module-level name first (``later = pytest.mark.skip``; ``@later``). A skip decided at run time inside the body is
not seen: the run per build (report.py) proves it runs.
"""
from __future__ import annotations

import ast
import configparser
import fnmatch
import shlex
from dataclasses import dataclass, field
from pathlib import Path

ROOTDIR = 'voc-datalake'
INI = f'{ROOTDIR}/pytest.ini'
SKIPS = ('skip', 'skipif', 'xfail')
FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class Config:
    testpaths: tuple[str, ...] = ('lambda', 'plugins')
    norecursedirs: tuple[str, ...] = ('cdk.out', '.venv', 'node_modules', 'dist', 'frontend', '.git', 'layers',
                                      '_template')
    ignores: tuple[str, ...] = ('frontend', 'lambda/layers')
    files: tuple[str, ...] = ('test_*.py', '*_test.py')
    classes: tuple[str, ...] = ('Test*',)
    functions: tuple[str, ...] = ('test_*',)


def config(root: Path) -> Config:
    path = root / INI
    if not path.is_file():
        return Config()
    ini = configparser.RawConfigParser()
    ini.read_string(path.read_text(encoding='utf-8'))
    if not ini.has_section('pytest'):
        return Config()
    words = {key: tuple(ini.get('pytest', key).split()) for key in ini.options('pytest')}
    addopts = shlex.split(ini.get('pytest', 'addopts', fallback=''))
    default = Config()
    return Config(
        testpaths=words.get('testpaths', default.testpaths),
        norecursedirs=words.get('norecursedirs', default.norecursedirs),
        ignores=tuple(a.removeprefix('--ignore=') for a in addopts if a.startswith('--ignore=')),
        files=words.get('python_files', default.files),
        classes=words.get('python_classes', default.classes),
        functions=words.get('python_functions', default.functions),
    )


def _matches(name: str, patterns: tuple[str, ...]) -> bool:
    """pytest's rule: a pattern with a glob character is a glob, else a prefix."""
    return any(fnmatch.fnmatchcase(name, p) if any(c in p for c in '*?[') else name.startswith(p) for p in patterns)


def path_problem(cfg: Config, path: str) -> str | None:
    if not path.startswith(ROOTDIR + '/'):
        return f'{path} is outside {ROOTDIR}/, the pytest rootdir'
    rel = path.removeprefix(ROOTDIR + '/')
    parts = rel.split('/')
    if parts[0] not in cfg.testpaths:
        return f'{path} is outside the pytest testpaths ({", ".join(cfg.testpaths)})'
    for folder in parts[:-1]:
        if _matches_glob(folder, cfg.norecursedirs):
            return f'{path} is under {folder}, which pytest does not collect'
    for ignored in cfg.ignores:
        if rel == ignored or rel.startswith(ignored.rstrip('/') + '/'):
            return f'{path} is under --ignore={ignored}'
    if not any(fnmatch.fnmatchcase(parts[-1], p) for p in cfg.files):
        return f'{path} does not match python_files ({" ".join(cfg.files)})'
    return None


def _matches_glob(name: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def _dotted(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        return _dotted(node.func)
    if isinstance(node, ast.Attribute):
        return f'{_dotted(node.value)}.{node.attr}'
    if isinstance(node, ast.Name):
        return node.id
    return ''


@dataclass
class Marks:
    """The module-level names bound to a skip mark (``later = pytest.mark.skip``), and the names ``pytest.mark``
    itself was imported under (``from pytest import mark as m``)."""
    bound: dict[str, str] = field(default_factory=dict)
    mark_names: set[str] = field(default_factory=set)

    def of(self, expr: ast.expr | None) -> str | None:
        """'skip' / 'skipif' / 'xfail' when the expression is (or lists, or names) such a mark."""
        if expr is None:
            return None
        if isinstance(expr, ast.List | ast.Tuple):
            return next((m for e in expr.elts if (m := self.of(e))), None)
        if isinstance(expr, ast.Name) and expr.id in self.bound:
            return self.bound[expr.id]
        name = _dotted(expr)
        head, _, rest = name.partition('.')
        if head in self.mark_names and rest:
            name = f'pytest.mark.{rest}'
        return next((mark for mark in SKIPS if name.endswith(f'mark.{mark}')), None)


def _calls(stmt: ast.stmt, suffix: str) -> bool:
    """The statement is (or assigns) a call whose callee ends with ``suffix`` (``pytest.skip``, ``importorskip``)."""
    value = stmt.value if isinstance(stmt, ast.Expr | ast.Assign | ast.AnnAssign) else None
    return isinstance(value, ast.Call) and _dotted(value.func).endswith(suffix)


def _assigned(stmt: ast.stmt) -> tuple[str, ast.expr | None] | None:
    """(name, value) of a one-name assignment: plain, annotated or augmented (``pytestmark += [...]``)."""
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
        return stmt.targets[0].id, stmt.value
    if isinstance(stmt, ast.AnnAssign | ast.AugAssign) and isinstance(stmt.target, ast.Name):
        return stmt.target.id, stmt.value
    return None


def _flat(body: list[ast.stmt]) -> list[ast.stmt]:
    """The statements of a scope, those under its if / try / with / for / while included (never a def's body)."""
    return [s for stmt in body for s in [stmt, *[n for b in _nested(stmt) for n in _flat(b)]]]


def _module_marks(tree: ast.Module) -> Marks:
    marks = Marks()
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == 'pytest':
            marks.mark_names |= {a.asname or a.name for a in stmt.names if a.name == 'mark'}
        pair = _assigned(stmt)
        if pair and pair[0] != 'pytestmark' and (mark := marks.of(pair[1])):
            marks.bound[pair[0]] = mark
    return marks


def _pytestmark(body: list[ast.stmt], marks: Marks) -> str | None:
    """A skip in any ``pytestmark`` assignment of the scope, under an ``if`` too (any of them may be the one in force)."""
    for stmt in _flat(body):
        pair = _assigned(stmt)
        if pair and pair[0] == 'pytestmark' and (mark := marks.of(pair[1])):
            return mark
    return None


def _module_skip(tree: ast.Module, marks: Marks) -> str | None:
    for stmt in tree.body:
        if isinstance(stmt, ast.Expr) and _dotted(stmt.value) == 'pytest.skip':
            return 'skip'
    return _pytestmark(tree.body, marks)


def _defs(body: list[ast.stmt], name: str) -> list[ast.stmt]:
    return [s for s in body if isinstance(s, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) and s.name == name]


def _truth(test: ast.expr) -> bool | None:
    """The value of a constant condition (``False``, ``0``, ``None``, ``''``, ``not True``), None when it is not one."""
    if isinstance(test, ast.Constant):
        return bool(test.value)
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not) and (inner := _truth(test.operand)) is not None:
        return not inner
    return None


def _found_defs(body: list[ast.stmt], name: str, dead: bool = False) -> list[tuple[ast.stmt, bool]]:
    """The defs of ``name`` in a scope, under if / try / with / for / while too, each with whether it sits only under
    a branch that never runs (``if False:``, or the ``else`` of ``if True:``)."""
    out: list[tuple[ast.stmt, bool]] = [(s, dead) for s in _defs(body, name)]
    for stmt in body:
        if isinstance(stmt, ast.If):
            truth = _truth(stmt.test)
            out += _found_defs(stmt.body, name, dead or truth is False)
            out += _found_defs(stmt.orelse, name, dead or truth is True)
        else:
            out += [d for b in _nested(stmt) for d in _found_defs(b, name, dead)]
    return out


def _target_names(target: ast.expr) -> list[str]:
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Tuple | ast.List):
        return [n for e in target.elts for n in _target_names(e)]
    if isinstance(target, ast.Starred):
        return _target_names(target.value)
    return []


def _nested(stmt: ast.stmt) -> list[list[ast.stmt]]:
    """The statement lists of a compound statement that bind names in the same scope (never a def's body)."""
    if isinstance(stmt, ast.If | ast.While | ast.For | ast.AsyncFor):
        return [stmt.body, stmt.orelse]
    if isinstance(stmt, ast.With | ast.AsyncWith):
        return [stmt.body]
    if isinstance(stmt, ast.Try | ast.TryStar):
        return [stmt.body, *[h.body for h in stmt.handlers], stmt.orelse, stmt.finalbody]
    return []


def _bound_here(stmt: ast.stmt) -> list[str]:
    if isinstance(stmt, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        return [stmt.name]
    if isinstance(stmt, ast.Assign):
        return [n for t in stmt.targets for n in _target_names(t)]
    if isinstance(stmt, ast.AnnAssign | ast.AugAssign | ast.For | ast.AsyncFor):
        return _target_names(stmt.target)
    if isinstance(stmt, ast.Import | ast.ImportFrom):
        return [a.asname or a.name.split('.', 1)[0] for a in stmt.names]
    if isinstance(stmt, ast.With | ast.AsyncWith):
        return [n for item in stmt.items if item.optional_vars for n in _target_names(item.optional_vars)]
    if isinstance(stmt, ast.Try | ast.TryStar):
        return [h.name for h in stmt.handlers if h.name]
    return []


def bindings(body: list[ast.stmt], name: str) -> int:
    """How many times the scope binds ``name``: defs, assignments, imports, loop and with targets, at any depth of
    if / try / with / for / while, never inside a def or a class."""
    return sum(_bound_here(s).count(name) + sum(bindings(b, name) for b in _nested(s)) for s in body)


def _sets_test_false(body: list[ast.stmt]) -> bool:
    return any((pair := _assigned(s)) and pair[0] == '__test__' and isinstance(pair[1], ast.Constant)
               and pair[1].value is False for s in body)


def _decorator_skip(node: ast.stmt, marks: Marks) -> str | None:
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        return next((m for d in node.decorator_list if (m := marks.of(d))), None)
    return None


def _class_problems(cls: ast.ClassDef, cfg: Config, marks: Marks) -> list[str]:
    out = []
    if not _matches(cls.name, cfg.classes):
        out.append(f'class {cls.name} is not collected (python_classes {" ".join(cfg.classes)})')
    if _defs(cls.body, '__init__'):
        out.append(f'class {cls.name} has an __init__: pytest does not collect it')
    if _sets_test_false(cls.body):
        out.append(f'{cls.name} sets __test__ = False: pytest does not collect it')
    if mark := _pytestmark(cls.body, marks):
        out.append(f'{cls.name} is marked {mark}: the gate does not run it')
    return out


def _walk(tree: ast.Module, parts: list[str], path: str, cfg: Config, marks: Marks,
          problems: list[str]) -> FunctionNode | None:
    body: list[ast.stmt] = tree.body
    found: ast.stmt | None = None
    for k, part in enumerate(parts):
        defs = _found_defs(body, part)
        if not defs:
            problems.append(f'no test {"::".join(parts[:k + 1])} in {path}')
            return None
        if bindings(body, part) > 1:
            problems.append(f'{part} is defined twice in the same scope (pytest keeps the last)')
            return None
        live = [d for d, dead in defs if not dead]
        if not live:
            problems.append(f'{part} is bound only under an `if` that is always false: pytest never collects it')
            return None
        found = live[0]
        if mark := _decorator_skip(found, marks):
            problems.append(f'{part} is marked {mark}: the gate does not run it')
        if isinstance(found, ast.ClassDef):
            problems += _class_problems(found, cfg, marks)
            body = found.body
    if not isinstance(found, ast.FunctionDef | ast.AsyncFunctionDef):
        problems.append(f'{"::".join(parts)} is not a test function')
        return None
    if not _matches(found.name, cfg.functions):
        problems.append(f'{found.name} is not a test function (python_functions {" ".join(cfg.functions)})')
        return None
    if any(_calls(s, 'pytest.skip') for s in found.body):
        problems.append(f'{found.name} calls pytest.skip() in its body unconditionally: the gate does not run it')
    return found


def node_parts(rest: str) -> list[str]:
    """The classes and the function a node's name holds (``[Class::]test_x[case]``), its case left out whole: a case
    id may hold ``::`` or ``[``, so the name ends at its first ``[``."""
    return rest.split('[', 1)[0].split('::')


def _mark_name(expr: ast.expr, marks: Marks) -> str:
    """``parametrize`` for ``pytest.mark.parametrize(...)`` (or the mark imported under another name)."""
    name = _dotted(expr)
    head, _, rest = name.partition('.')
    if head in marks.mark_names and rest:
        name = f'pytest.mark.{rest}'
    return name.rpartition('mark.')[2] if 'mark.' in name else ''


def _chain(tree: ast.Module, parts: list[str]) -> list[ast.stmt] | None:
    """The classes and the function a node names, outermost first (None: not found)."""
    body: list[ast.stmt] = tree.body
    out: list[ast.stmt] = []
    for part in parts:
        live = [d for d, dead in _found_defs(body, part) if not dead]
        if not live:
            return None
        out.append(live[0])
        body = live[0].body if isinstance(live[0], ast.ClassDef) else []
    return out


def _has_parametrize(scope: list[ast.stmt], decorators: list[ast.expr], marks: Marks) -> bool:
    """A scope's decorators or its ``pytestmark`` (a list or one mark) hold a parametrize mark."""
    return any(_mark_name(d, marks) == 'parametrize' for d in _scope_marks(scope, decorators))


def parametrized(source: str, rest: str) -> bool:
    """The test ``rest`` names (``[Class::]test_x``, a ``[case]`` ignored) has a parametrize mark: its own, a
    class's around it or the module's, the marks pytest takes. Its case ids are pytest's to compute (``--collect-only``):
    a fixture's ``params``, a ``pytest_generate_tests`` hook and a parametrize a class inherits from its base are not
    seen (a bare name is then accepted, never wrongly refused)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    chain = _chain(tree, node_parts(rest))
    if not chain:
        return False
    marks = _module_marks(tree)
    return _has_parametrize(tree.body, [], marks) or any(
        _has_parametrize(node.body if isinstance(node, ast.ClassDef) else [], node.decorator_list, marks)
        for node in chain if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef))


def generates_cases(source: str) -> bool:
    """The module may give any test cases that ``parametrized`` does not see: it defines a ``pytest_generate_tests``
    hook (a file that cannot be parsed counts too: nothing is known of it)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return True
    return any(isinstance(node, FunctionNode) and node.name == 'pytest_generate_tests' for node in ast.walk(tree))


@dataclass(frozen=True)
class Fixture:
    """A fixture the module defines: whether it has ``params`` (it gives every test that takes it cases), whether it
    may be ``autouse`` (a value that is not the constant False counts) and the fixtures it takes in turn."""
    params: bool
    autouse: bool
    takes: frozenset[str]


def _args(node: FunctionNode) -> frozenset[str]:
    a = node.args
    return frozenset(x.arg for x in [*a.posonlyargs, *a.args, *a.kwonlyargs])


def fixtures(*sources: str) -> dict[str, Fixture] | None:
    """The fixtures the modules define (``@pytest.fixture``, called or bare, at any depth), by the name a test takes
    them under (``name=`` when it is a constant); None when a file cannot be parsed."""
    try:
        trees = [ast.parse(source) for source in sources]
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    out: dict[str, Fixture] = {}
    for node in (n for tree in trees for n in ast.walk(tree)):
        if not isinstance(node, FunctionNode):
            continue
        for dec in node.decorator_list:
            if _dotted(dec).split('.')[-1] not in ('fixture', 'yield_fixture'):
                continue
            kw = {k.arg: k.value for k in dec.keywords} if isinstance(dec, ast.Call) else {}
            name = kw.get('name')
            key = name.value if isinstance(name, ast.Constant) and isinstance(name.value, str) else node.name
            auto = kw.get('autouse')
            new = Fixture('params' in kw, auto is not None and not (isinstance(auto, ast.Constant) and not auto.value),
                          _args(node))
            old = out.get(key)
            # A name defined twice (in a file, or a conftest's overridden by a nearer one, which may take it in turn):
            # never wrongly refused, so the name gives cases when either definition does.
            out[key] = new if old is None else Fixture(old.params or new.params, old.autouse or new.autouse,
                                                       old.takes | new.takes)
    return out


def _scope_marks(scope: list[ast.stmt], decorators: list[ast.expr]) -> list[ast.expr]:
    """A scope's decorators and every mark of its ``pytestmark`` assignments (a list or one mark, under an ``if`` too)."""
    found = list(decorators)
    for stmt in _flat(scope):
        pair = _assigned(stmt)
        if pair and pair[0] == 'pytestmark' and pair[1] is not None:
            found += list(pair[1].elts) if isinstance(pair[1], ast.List | ast.Tuple) else [pair[1]]
    return found


def _usefixtures(tree: ast.Module, chain: list[ast.stmt]) -> list[str]:
    """The fixture names ``pytest.mark.usefixtures(...)`` gives the test, as pytest applies the mark: on the function,
    on a class around it (its decorators or its ``pytestmark``) or in the module's ``pytestmark``; a mark bound to a
    module-level name first (``uses = pytest.mark.usefixtures("db")``; ``@uses``) too. Only constant names are seen."""
    marks = _module_marks(tree)
    named = {pair[0]: pair[1] for stmt in tree.body if (pair := _assigned(stmt)) and pair[1] is not None}
    found = _scope_marks(tree.body, [])
    for node in chain:
        if isinstance(node, ast.ClassDef):
            found += _scope_marks(node.body, node.decorator_list)
        elif isinstance(node, FunctionNode):
            found += node.decorator_list
    out: list[str] = []
    for found_expr in found:
        expr = named[found_expr.id] if isinstance(found_expr, ast.Name) and found_expr.id in named else found_expr
        if isinstance(expr, ast.Call) and _mark_name(expr, marks) == 'usefixtures':
            out += [a.value for a in expr.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    return out


def takes_params(source: str, rest: str, known: dict[str, Fixture]) -> bool:
    """The test ``rest`` names takes (by argument name, by a ``usefixtures`` mark of its own, its classes' or its
    module's, or through the fixtures those take, or by an autouse fixture) a fixture of ``known`` that has ``params``:
    the cases it may have that ``parametrized`` does not see. A test that is not found counts (nothing is known of
    it)."""
    try:
        tree = ast.parse(source)
        chain = _chain(tree, node_parts(rest))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return True
    if not chain or not isinstance(chain[-1], FunctionNode):
        return True
    todo = [*_args(chain[-1]), *_usefixtures(tree, chain), *(name for name, f in known.items() if f.autouse)]
    seen: set[str] = set()
    while todo:   # bounded: each fixture name is expanded once
        name = todo.pop()
        if name in seen or name not in known:
            continue
        seen.add(name)
        if known[name].params:
            return True
        todo += known[name].takes
    return False


def inherits(source: str, rest: str) -> bool:
    """A class around the test has a base (a parametrize it inherits is not seen), or the test is not found."""
    try:
        chain = _chain(ast.parse(source), node_parts(rest))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return True
    return chain is None or any(isinstance(n, ast.ClassDef) and bool(n.bases) for n in chain)


def find(source: str, path: str, rest: str, cfg: Config, problems: list[str]) -> str:
    """The test function's source lines ('' when it is not found); every reason it would not run is in problems."""
    try:
        tree = ast.parse(source, filename=path)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as err:
        problems.append(f'{path} cannot be parsed ({type(err).__name__})')
        return ''
    marks = _module_marks(tree)
    if _sets_test_false(tree.body):
        problems.append(f'{path} sets __test__ = False: pytest does not collect it')
    if any(_calls(s, 'importorskip') for s in _flat(tree.body)):
        problems.append(f'{path} calls pytest.importorskip at module level: it may skip every test')
    if mark := _module_skip(tree, marks):
        problems.append(f'{path} is marked {mark} at module level: the gate does not run it')
    parts = node_parts(rest)
    fn = _walk(tree, parts, path, cfg, marks, problems)
    if fn is None:
        return ''
    first = min([d.lineno for d in fn.decorator_list] + [fn.lineno])
    return '\n'.join(source.splitlines()[first - 1:fn.end_lineno])
