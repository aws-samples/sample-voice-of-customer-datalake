"""Which pytest tests an incremental local run takes (8.00.00; scripts/validate.sh --failed / --incremental).

    python3 scripts/lib/pytest_select.py affected --cdk <voc-datalake> --changed <file> [--shard 1|2] [--cache <file>]
        The test modules a change can reach: one per line, relative to voc-datalake/ (pytest's rootdir), or one line
        ``ALL <reason>`` when a change reaches every test (a pytest setting, the requirements, the suite's plugins).
        ``<file>`` lists the changed paths (relative to the repository root), one per line; a deleted path counts.
    python3 scripts/lib/pytest_select.py failed --cdk <voc-datalake> <junit.xml>... [--shard 1|2]
        The node ids of the tests a junit report holds failed or errored (a collection error: its file).

The selection is a static import graph of every Python file under voc-datalake/, read with ``ast`` (no test is
imported or run). A test module is affected when it, a module it imports (transitively), a ``conftest.py`` or
``__init__.py`` above it, or a module one of those imports, changed. It is conservative where Python is dynamic:

- an import resolves against the importer's own folder and every folder above it, then the suite's import roots
  (voc-datalake/, lambda/, plugins/); a bare name none of those holds (a conftest adds its folder to ``sys.path``)
  matches every module of that name;
- a string that names a module (``'shared.http.fetch'``, a ``patch``/``importlib`` target) counts as its import;
- a string that names a file (``'handler.py'``, ``'persona.schema.json'``) or, for a changed non-Python file, one of
  its folders (``'orchestration'``) links the test to that file: tests that read a file rather than import it.

What it cannot see (a path built from variables, a subprocess reading the tree) is why the full gate, and CI, run
every test: an incremental run is a local shortcut, never the gate (docs/coverage-gate.md → Incremental local runs).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

#: Changed paths (relative to the repository root) that reach every test: the run's settings and dependencies, the
#: plugins every run loads, and this selector itself.
GLOBAL_INPUTS = (
    'voc-datalake/pytest.ini', 'voc-datalake/pyproject.toml', 'voc-datalake/requirements-dev.txt',
    'voc-datalake/lambda/shared/test/network_guard.py', 'voc-datalake/lambda/shared/test/pytest_shard.py',
    'scripts/coverage/python.coveragerc', 'scripts/pytest-suite.sh', 'scripts/lib/pytest_select.py',
    '.python-version',
)
GLOBAL_PATTERNS = (re.compile(r'^voc-datalake/requirements[^/]*\.txt$'),
                   re.compile(r'^voc-datalake/lambda/layers/[^/]+/requirements[^/]*\.txt$'))
#: Folders never walked (pytest.ini norecursedirs, build output, dependencies).
SKIP_DIRS = {'cdk.out', '.venv', 'node_modules', 'dist', 'frontend', '.git', 'layers', '_template', '__pycache__',
             '.cache', 'coverage_html', '.hypothesis', '.mutmut-cache', 'mutants'}
#: The suite's import roots besides the importer's own folders (sys.path: the rootdir, PYTHONPATH, plugins/conftest.py).
ROOTS = ('', 'lambda', 'plugins')
#: Folder names too common to link a test to a changed file by (they name half the tree).
GENERIC_DIRS = {'', '.', 'voc-datalake', 'lambda', 'plugins', 'scripts', 'lib', 'src', 'test', 'tests', 'docs',
                'frontend', 'shared', 'api', 'jobs', 'templates', 'data', 'fixtures', 'images', 'common'}
TEST_MODULE = re.compile(r'^(test_.*|.*_test)\.py$')
DOTTED = re.compile(r'^[A-Za-z_]\w*(\.[A-Za-z_]\w*)+$')
FILE_NAME = re.compile(r'(?:^|/)([\w.-]+\.[A-Za-z0-9]{1,6})$')


def walk_python(cdk: Path) -> Iterator[str]:
    """Every .py file under voc-datalake/ but the skipped folders, relative to it (posix)."""
    for dirpath, dirnames, filenames in os.walk(cdk):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.'))
        rel = Path(dirpath).relative_to(cdk)
        for name in sorted(filenames):
            if name.endswith('.py'):
                yield (rel / name).as_posix()


class Facts:
    """What one file imports and names: (level, module, names) imports and its string constants."""

    def __init__(self, imports: list[tuple[int, str, list[str]]], strings: list[str]) -> None:
        self.imports = imports
        self.strings = strings


def read_facts(path: Path) -> Facts:
    try:
        tree = ast.parse(path.read_text(encoding='utf-8', errors='replace'), filename=str(path))
    except (SyntaxError, ValueError):
        return Facts([], [])   # a file that does not parse is a changed one's own business: it is still selected
    imports: list[tuple[int, str, list[str]]] = []
    strings: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend((0, alias.name, []) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append((node.level, node.module or '', [alias.name for alias in node.names]))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and 0 < len(node.value) < 300:
            strings.append(node.value)
    return Facts(imports, strings)


class Graph:
    """The files under voc-datalake/ and which files each one depends on."""

    def __init__(self, cdk: Path, files: Iterable[str], facts: dict[str, Facts]) -> None:
        self.cdk = cdk
        self.files = set(files)
        self.facts = facts
        self.by_stem: dict[str, list[str]] = defaultdict(list)
        for rel in self.files:
            name = rel.rsplit('/', 1)[-1]
            stem = name[:-3] if name != '__init__.py' else (rel.rsplit('/', 2)[-2] if '/' in rel else '')
            if stem:
                self.by_stem[stem].append(rel)

    def module_files(self, base: str, dotted: str) -> list[str]:
        """The files `dotted` names below folder `base` ('' = voc-datalake/): the module and its packages' inits."""
        parts = dotted.split('.')
        prefix = f'{base}/' if base else ''
        stem = f'{prefix}{"/".join(parts)}'
        module = [c for c in (f'{stem}.py', f'{stem}/__init__.py') if c in self.files]
        if not module:   # only the module itself makes a match; its packages' inits come with it
            return []
        inits = [f'{prefix}{"/".join(parts[:k])}/__init__.py' for k in range(1, len(parts))]
        return [init for init in inits if init in self.files] + module

    def bases(self, rel: str) -> list[str]:
        """Where an absolute import in `rel` can resolve: its own folder, each folder above it, then the roots."""
        parts = rel.split('/')[:-1]
        own = ['/'.join(parts[:k]) for k in range(len(parts), 0, -1)]
        return own + [root for root in ROOTS if root not in own]

    def resolve(self, rel: str, dotted: str) -> list[str]:
        for base in self.bases(rel):
            found = self.module_files(base, dotted)
            if found:
                return found
        return []

    def resolve_import(self, rel: str, level: int, module: str, names: list[str]) -> list[str]:
        if level > 0:   # relative: from the importer's package, `level - 1` folders up
            parts = rel.split('/')[:-1]
            base = '/'.join(parts[:len(parts) - (level - 1)]) if level - 1 <= len(parts) else ''
            targets = [module] if module else []
            targets += [f'{module}.{n}' if module else n for n in names if n != '*']
            out: list[str] = []
            for target in targets:
                out += self.module_files(base, target)
            init = f'{base}/__init__.py' if base else '__init__.py'
            return out + ([init] if init in self.files else [])
        found = self.resolve(rel, module)
        for name in names:
            if name != '*':
                found += self.resolve(rel, f'{module}.{name}')
        if not found:
            # A bare name no folder on the importer's path holds: a conftest put its folder on sys.path. Every module
            # of that name (never a test module) may be the one.
            top = module.split('.', maxsplit=1)[0]
            found = [f for f in self.by_stem.get(top, []) if not TEST_MODULE.match(f.rsplit('/', 1)[-1])]
        return found

    def resolve_string(self, rel: str, text: str) -> list[str]:
        if DOTTED.match(text):
            parts = text.split('.')
            for k in range(len(parts), 0, -1):
                found = self.resolve(rel, '.'.join(parts[:k]))
                if found:
                    return found
        return []

    def depends_on(self, rel: str) -> set[str]:
        """The files `rel` depends on directly: its imports, the modules its strings name, the conftest.py and
        __init__.py files above it.

        A conftest.py's edges to production modules are left out: its fixtures reset or stub them for every test
        below it (lambda/conftest.py touches about twenty shared modules), so following them would make a change to
        any of those reach every test. A change there still runs the tests that import the module (and, should it
        break the conftest's own fixture, those fail with it); a change to the conftest itself, or to a test-support
        module it imports, reaches every test below it."""
        out: set[str] = set()
        facts = self.facts.get(rel)
        if facts is not None:
            for level, module, names in facts.imports:
                out.update(self.resolve_import(rel, level, module, names))
            for text in facts.strings:
                out.update(self.resolve_string(rel, text))
        if rel.rsplit('/', 1)[-1] == 'conftest.py':
            out = {dep for dep in out if is_test_support(dep)}
        parts = rel.split('/')[:-1]
        for k in range(len(parts), -1, -1):
            folder = '/'.join(parts[:k])
            for name in ('conftest.py', '__init__.py'):
                path = f'{folder}/{name}' if folder else name
                if path in self.files and path != rel:
                    out.add(path)
        return out


def file_mentions(graph: Graph, changed_repo: list[str], prefix: str) -> dict[str, set[str]]:
    """Changed files (any, also outside voc-datalake/) -> the Python files whose strings name them."""
    wanted: dict[str, set[str]] = defaultdict(set)   # a name to look for -> the changed files it stands for
    for path in changed_repo:
        name = path.rsplit('/', 1)[-1]
        wanted[name].add(path)
        if not path.endswith('.py'):
            for folder in path.split('/')[:-1]:
                if folder not in GENERIC_DIRS:
                    wanted[folder].add(path)
    out: dict[str, set[str]] = defaultdict(set)
    for rel, facts in graph.facts.items():
        for text in facts.strings:
            hits = set(wanted.get(text, ()))
            match = FILE_NAME.search(text)
            if match is not None:
                hits |= wanted.get(match.group(1), set())
            for changed in hits:
                if names_file(text, changed, rel, prefix):
                    out[changed].add(rel)
    return out


def names_file(text: str, changed: str, rel: str, prefix: str) -> bool:
    """Whether the string `text` in `rel` names the changed file (or, for a folder name, its folder).

    A path (``'lambda/jobs/retention/handler.py'``, ``'../templates/x.md'``) must be the end of the changed path; a
    bare Python file name (``'handler.py'``) names only the one in the same package folder, not every handler."""
    if '/' in text:
        tail = text.lstrip('./')   # '../x/y.md', './y.md', an f-string's '/ingestor/handler.py'
        return bool(tail) and (changed == tail or changed.endswith(f'/{tail}'))
    if changed.endswith('.py') and changed.startswith(prefix):
        return package_of(changed[len(prefix):]) == package_of(rel)
    return True


def is_test_support(rel: str) -> bool:
    """A module that exists for the tests: under a test/ or tests/ folder, a conftest, or the suite's root helpers."""
    parts = rel.split('/')
    return 'test' in parts[:-1] or 'tests' in parts[:-1] or parts[-1] == 'conftest.py' or len(parts) == 1


def package_of(rel: str) -> str:
    parts = rel.split('/')
    return '/'.join(parts[:2]) if len(parts) > 2 else parts[0]


def load_facts(cdk: Path, files: list[str], cache_file: Path | None) -> dict[str, Facts]:
    cache: dict[str, list[object]] = {}
    if cache_file is not None and cache_file.is_file():
        try:
            loaded = json.loads(cache_file.read_text(encoding='utf-8'))
            cache = loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            cache = {}
    facts: dict[str, Facts] = {}
    fresh: dict[str, list[object]] = {}
    for rel in files:
        path = cdk / rel
        try:
            stat = path.stat()
        except OSError:
            continue
        key = f'{stat.st_mtime_ns}:{stat.st_size}'
        entry = cache.get(rel)
        if isinstance(entry, list) and len(entry) == 3 and entry[0] == key and isinstance(entry[1], list) \
                and isinstance(entry[2], list):
            imports = [(int(i[0]), str(i[1]), [str(n) for n in i[2]]) for i in entry[1] if isinstance(i, list) and len(i) == 3]
            facts[rel] = Facts(imports, [str(s) for s in entry[2]])
        else:
            facts[rel] = read_facts(path)
        fresh[rel] = [key, [[lvl, mod, names] for lvl, mod, names in facts[rel].imports], facts[rel].strings]
    if cache_file is not None:
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache_file.with_suffix('.tmp')
            tmp.write_text(json.dumps(fresh), encoding='utf-8')
            tmp.replace(cache_file)
        except OSError:
            pass
    return facts


def global_reason(changed: list[str]) -> str | None:
    for path in changed:
        if path in GLOBAL_INPUTS or any(p.match(path) for p in GLOBAL_PATTERNS):
            return path
    return None


def shard_rule(cdk: Path):
    """The suite's own shard rule (lambda/shared/test/pytest_shard.py shard_of)."""
    sys.path.insert(0, str(cdk / 'lambda'))
    from shared.test.pytest_shard import shard_of  # the tree's own rule, read only when asked
    return shard_of


def affected(cdk: Path, changed_repo: list[str], prefix: str = 'voc-datalake/', cache_file: Path | None = None
             ) -> tuple[str | None, list[str]]:
    """(the reason every test is affected, or None; the affected test modules relative to voc-datalake/)."""
    reason = global_reason(changed_repo)
    if reason is not None:
        return reason, []
    files = list(walk_python(cdk))
    facts = load_facts(cdk, files, cache_file)
    inside = [p[len(prefix):] for p in changed_repo if p.startswith(prefix)]
    deleted = [p for p in inside if p.endswith('.py') and p not in facts]
    graph = Graph(cdk, [*files, *deleted], facts)
    dependents: dict[str, set[str]] = defaultdict(set)
    for rel in files:
        for dep in graph.depends_on(rel):
            dependents[dep].add(rel)
    seeds = {p for p in inside if p.endswith('.py')}
    for readers in file_mentions(graph, changed_repo, prefix).values():
        seeds |= readers
    reached = set(seeds)
    todo = list(seeds)
    while todo:
        for reader in dependents.get(todo.pop(), ()):
            if reader not in reached:
                reached.add(reader)
                todo.append(reader)
    tests = sorted(p for p in reached if p in facts and TEST_MODULE.match(p.rsplit('/', 1)[-1])
                   and p.startswith(('lambda/', 'plugins/')))
    return None, tests


def node_id(cdk: Path, classname: str, name: str) -> str | None:
    """A junit testcase's pytest node id (junitxml writes the id's path dotted, '.py' dropped, classes after it)."""
    if not classname:   # a collection error: `name` is the module, dotted
        rel = name.replace('.', '/') + '.py'
        return rel if (cdk / rel).is_file() else None
    parts = classname.split('.')
    for k in range(len(parts), 0, -1):
        rel = '/'.join(parts[:k]) + '.py'
        if (cdk / rel).is_file():
            return '::'.join([rel, *parts[k:], name])
    return None


def failed_ids(cdk: Path, reports: list[Path]) -> list[str]:
    out: list[str] = []
    for report in reports:
        if not report.is_file():
            continue
        try:
            root = ET.parse(report).getroot()  # noqa: S314 - this run's own pytest junit report; Python's expat bounds expansion
        except ET.ParseError:
            continue
        for case in root.iter('testcase'):
            if case.find('failure') is None and case.find('error') is None:
                continue
            nid = node_id(cdk, case.get('classname', ''), case.get('name', ''))
            if nid is not None and nid not in out:
                out.append(nid)
    return out


def test_count(report: Path) -> int:
    """How many tests a junit report holds (0 for a missing or unreadable one)."""
    try:
        return sum(1 for _ in ET.parse(report).getroot().iter('testcase'))  # noqa: S314 - as in failed_ids
    except (OSError, ET.ParseError):
        return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    aff = sub.add_parser('affected')
    aff.add_argument('--cdk', required=True, type=Path)
    aff.add_argument('--changed', required=True, type=Path)
    aff.add_argument('--shard', type=int, choices=(1, 2), help='only the test modules of this shard')
    aff.add_argument('--with-shard', action='store_true', help='prefix each module with its shard and a tab')
    aff.add_argument('--cache', type=Path)
    fail = sub.add_parser('failed')
    fail.add_argument('--cdk', required=True, type=Path)
    fail.add_argument('--shard', type=int, choices=(1, 2))
    fail.add_argument('reports', nargs='*', type=Path)
    count = sub.add_parser('count')
    count.add_argument('reports', nargs='*', type=Path)
    args = parser.parse_args(argv)
    if args.command == 'count':
        print(sum(test_count(report) for report in args.reports))
        return 0
    cdk = args.cdk.resolve()
    wants_shard = args.shard is not None or getattr(args, 'with_shard', False)
    shard_of = shard_rule(cdk) if wants_shard else None

    def keep(nid: str) -> bool:
        return args.shard is None or shard_of is None or shard_of(nid.split('::', 1)[0]) == args.shard

    if args.command == 'affected':
        changed = [line.strip() for line in args.changed.read_text(encoding='utf-8').splitlines() if line.strip()]
        reason, tests = affected(cdk, changed, cache_file=args.cache)
        if reason is not None:
            print(f'ALL {reason}')
            return 0
        tests = [t for t in tests if keep(t)]
        print(f'pytest_select: {len(tests)} test module(s) affected by {len(changed)} changed file(s)', file=sys.stderr)
        for test in tests:
            print(f'{shard_of(test)}\t{test}' if shard_of is not None and args.with_shard else test)
        return 0
    for nid in failed_ids(cdk, args.reports):
        if keep(nid):
            print(nid)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
