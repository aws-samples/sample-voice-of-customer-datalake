"""A registered test, resolved statically: it exists, the gate collects it, its digest, and the pinned command for it.

No test module is imported or run: every check here is static. A pytest node is found with ``ast`` under the rules of
voc-datalake/pytest.ini (pytest_static.py); a vitest ``describe > it`` or a Playwright ``describe > test`` title is
found from string literals by jsscan.py's token pass, an ``.each`` case by its filled title (the one template it
fills, 7.572.00). A test is refused when it, a class or describe around it, or its
module is skipped (``skip``, ``skipif``, ``xfail``; ``.skip``, ``.skipIf``, ``.runIf``, ``.todo``, ``.fixme``,
``.fail``), when its file holds a ``.only`` anywhere, when its body skips itself unconditionally (``test.skip()``,
``test.skip(true)``), or, for Playwright, when its spec is not one the mock run takes (``MOCK_SPEC_NAMES``). A
conditional ``test.skip(cond, reason)`` inside a Playwright test is a note, shown in the evaluator's brief. The
runtime proof that a test runs and passes comes with the run per build (report.py).

THE DIGEST is sha256 over the test's whole file, its conftest.py chain (pytest: every one from its folder up to the
repository root), its suite's configs (pytest.ini; the vitest config and its setup files; playwright.config.ts) and
the repository files it imports that are not product code (its helpers and fixtures); the product files it imports are
left out. A change to the test or its own side no longer matches the digest its verdict was given for, and its
acceptance stops counting until it is evaluated again; a product edit never voids it.

Test ids (the CLI's ``<test>``): a pytest node ``<path>::[Class::]test_x``; a vitest ``<file>::<describe> > <it>``; a
Playwright ``<spec>::<describe> > <test>``, paths from the repository root, never absolute, never through ``..``.
"""
from __future__ import annotations

import ast
import hashlib
import os
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from . import jsscan, pytest_static, registry, verdict

SEP = ' > '
VITEST_SUITES = (
    ('voc-datalake/frontend/', 'frontend', 'voc-datalake/frontend'),
    ('voc-datalake/lambda/stream/', 'stream', 'voc-datalake/lambda/stream'),
    ('voc-datalake/lib/', 'cdk', 'voc-datalake'),
)
CDK_TIMEOUT_MS = 30000   # validate.sh's VALIDATE_VITEST_TIMEOUT_MS default for the CDK suite
E2E_DIR = 'voc-datalake/frontend/e2e/'
# The specs the mock run takes (MOCK_SPEC_NAMES), a file of its own: it decides which specs run, not what one tests,
# so it is in no digest, by this exact path (G4: a new spec no longer moves every registered mock e2e's digest);
# _mock_problem still refuses a registered spec that is not in it.
MOCK_SPECS_FILE = 'voc-datalake/frontend/e2e/lib/mock-specs.ts'
SPEC_NAME_RE = re.compile(r'[a-z0-9][a-z0-9-]*')   # a mock list name: tests/<name>.spec.ts
UNIT_RUNNERS = ('pytest', 'vitest')
DRIVES_KEY = 'drives'   # an entry's optional list of the repository files the test runs through a subprocess (G6)
# A test file that starts a process (G6): its entry should name the repository files it runs (`drives`), which the
# digest cannot find from imports. Only a hint: a note in the evaluator's brief when the entry names none.
SUBPROCESS_PY = re.compile(r'\bsubprocess\.\w+\s*\(|\bos\.(?:system|popen|exec\w*|spawn\w*)\s*\(|\bPopen\s*\('
                           r'|\bcreate_subprocess_(?:exec|shell)\s*\(')
SUBPROCESS_JS = re.compile(r'\b(?:spawn|spawnSync|execFile|execFileSync|execSync|fork)\s*\(')
E2E_RUNNERS = ('playwright',)
RUNNERS = UNIT_RUNNERS + E2E_RUNNERS


@dataclass
class Resolved:
    file: str
    segment: str = ''
    files: list[str] = field(default_factory=list)   # what the digest covers
    digest: str = ''
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _vitest_suite(path: str) -> tuple[str, str] | None:
    for prefix, suite, package in VITEST_SUITES:
        if path.startswith(prefix):
            return suite, package
    return None


def entry_from_id(test_id: str) -> dict[str, str]:
    """The runner fields of a test entry, from its id (ValueError when no runner owns it)."""
    path, sep, name = test_id.partition('::')
    if not sep or not name:
        raise ValueError(f'{test_id!r}: no runner owns it (a test id is <path>::<name>)')
    base = path.rsplit('/', 1)[-1]
    if base.endswith('.py') and (base.startswith('test_') or base.endswith('_test.py')):
        return {'runner': 'pytest', 'node': test_id}
    if path.startswith(E2E_DIR) and base.endswith('.spec.ts'):
        return {'runner': 'playwright', 'spec': path, 'title': name}
    suite = _vitest_suite(path)
    if suite and re.search(r'\.test\.tsx?\Z', base):
        return {'runner': 'vitest', 'suite': suite[0], 'file': path, 'name': name}
    raise ValueError(f'{test_id!r}: no runner owns it (pytest test_*.py, vitest *.test.ts(x) in frontend/src, '
                     f'lambda/stream or lib, Playwright {E2E_DIR}**/*.spec.ts)')


def test_id(entry: dict[str, Any]) -> str:
    runner = entry.get('runner')
    if runner == 'pytest':
        return str(entry['node'])
    if runner == 'vitest':
        return f'{entry["file"]}::{entry["name"]}'
    if runner == 'playwright':
        return f'{entry["spec"]}::{entry["title"]}'
    raise ValueError(f'unknown runner {runner!r}')


def entry_file(entry: dict[str, Any]) -> str:
    return test_id(entry).partition('::')[0]


def layer_of(entry: dict[str, Any]) -> str:
    return 'e2e' if entry.get('runner') in E2E_RUNNERS else 'unit'


def red_name(entry: dict[str, Any]) -> str:
    """What a failing run must print to show it is this test: a pytest node id, a vitest or Playwright title."""
    if entry.get('runner') == 'pytest':
        return str(entry['node'])
    return test_id(entry).partition('::')[2].split(SEP)[-1]


def test_key(entry: dict[str, Any], root: Path | None) -> tuple[str, str]:
    """(file, test) whatever spelling names it: a pytest node's parameters do not make another test, nor (read from
    the tree at ``root``; None reads no tree) a vitest ``.each`` case's filled title: its key is its template's."""
    path, _, name = test_id(entry).partition('::')
    if entry.get('runner') == 'pytest':
        name = '::'.join(pytest_static.node_parts(name))
    elif entry.get('runner') == 'vitest' and root is not None:
        name = _template_path(root, path, name) or name
    return path, name


def _template_path(root: Path, path: str, name: str) -> str | None:
    """The template title of the one ``.each`` test whose case ``name`` is, or None."""
    try:
        blocks = jsscan.scan((root / path).read_text(encoding='utf-8')).blocks
    except (OSError, UnicodeDecodeError):
        return None
    found = _named(blocks, name)
    return found[0].path if len(found) == 1 else None


def _named(blocks: list[jsscan.Block], name: str) -> list[jsscan.Block]:
    """The test blocks ``name`` names: its title as written (a template's too, which register then refuses by
    name), else the cases ``.each`` templates fill to it. A title as written is taken first: the repository writes a
    plain title beside a template on purpose (its own case, registrable), and whether the template's table holds that
    value too is not seen statically; the evaluator's run (exactly one test passed) shows a real collision."""
    tests = [b for b in blocks if b.kind == 'test']
    exact = [b for b in tests if b.path == name]
    return exact or [b for b in tests if (p := b.case_pattern()) is not None and p.fullmatch(name) is not None]


def _canonical(path: str) -> bool:
    """Relative and in canonical form (no ``./``, ``//``, ``..``, as ``os.path.normpath`` writes it)."""
    pure = PurePosixPath(path)
    return bool(path) and not pure.is_absolute() and '..' not in pure.parts and os.path.normpath(path) == path \
        and '//' not in path


def _unsafe(root: Path, path: str) -> str | None:
    """Why a file the resolver would read is refused: a link on its path, or a real path outside the root."""
    if registry.link_on_path(root / path, root) is not None:
        return f'{path} is a link: the gate never reads a test, a config or an import through one'
    if not (root / path).resolve().is_relative_to(root.resolve()):
        return f'{path} resolves outside the repository'
    return None


def _safe(root: Path, path: str) -> bool:
    """Canonical, no link on its path, and inside the root once resolved."""
    return _canonical(path) and _unsafe(root, path) is None


def _conftests(root: Path, path: str) -> list[str]:
    out = []
    folder = PurePosixPath(path).parent
    while True:
        rel = (folder / 'conftest.py').as_posix().removeprefix('./')
        if (root / rel).is_file():
            out.append(rel)
        if folder == PurePosixPath('.'):
            return out
        folder = folder.parent


IMPORT_EXTS = ('', '.ts', '.tsx', '.js', '.mjs', '/index.ts', '/index.tsx')
PLAYWRIGHT_CONFIG = 'voc-datalake/frontend/e2e/playwright.config.ts'


def _relative_imports(root: Path, path: str, source: str) -> list[str]:
    """The repository files the module imports by a relative path (``from './x'``, ``import '../y'``), one level."""
    tokens = jsscan.tokenize(source)
    out: list[str] = []
    for k, tok in enumerate(tokens):
        prev = tokens[k - 1] if k else None
        if tok.kind != 'str' or not (tok.value or '').startswith('.') or prev is None or prev.kind != 'id' or \
                prev.value not in ('from', 'import'):
            continue
        base = (PurePosixPath(path).parent / str(tok.value)).as_posix()
        for ext in IMPORT_EXTS:
            rel = os.path.normpath(base + ext)
            if _canonical(rel) and ((root / rel).is_file() or (root / rel).is_symlink()):
                if rel not in out:
                    out.append(rel)
                break
    return out


def _python_imports(root: Path, path: str, source: str, problems: list[str]) -> list[str]:
    """The repository modules a pytest file imports (one level): ``import a.b`` / ``from a.b import c`` found from the
    test's folder or any folder above it up to the pytest rootdir (as the suite's conftest puts them on sys.path), a
    relative ``from .x import y`` from the test's own package (one above the repository is a problem line). For
    ``from a.b import c`` both ``a/b`` (its ``.py`` or ``__init__.py``) and, when it is one, the module ``a/b/c``
    (``c.py`` or ``c/__init__.py``): a helper module imported from its package is the test's own side (G5)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    here = PurePosixPath(path).parent
    roots = [here, *[p for p in here.parents if p.as_posix().startswith(pytest_static.ROOTDIR)]]
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            wanted = [(roots, a.name) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level:
            if node.level - 2 >= len(here.parents):
                problems.append(f'{path} line {node.lineno}: a relative import above the repository '
                                f'(from {"." * node.level}{node.module or ""} import)')
                continue
            base = here.parents[node.level - 2] if node.level > 1 else here
            if node.module:
                wanted = [([base], node.module),
                          *[([base], f'{node.module}.{a.name}') for a in node.names if a.name != '*']]
            else:
                wanted = [([base], a.name) for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            wanted = [(roots, node.module), *[(roots, f'{node.module}.{a.name}') for a in node.names if a.name != '*']]
        else:
            continue
        for folders, module in wanted:
            found = _module_file(root, folders, module)
            if found and found != path and found not in out:
                out.append(found)
    return out


def _module_file(root: Path, folders: list[PurePosixPath], module: str) -> str | None:
    rel = module.replace('.', '/')
    for folder in folders:
        for candidate in (f'{folder.as_posix()}/{rel}.py', f'{folder.as_posix()}/{rel}/__init__.py'):
            if (root / candidate).is_file():
                return candidate
    return None


def _setup_files(root: Path, config: str) -> list[str]:
    """The files a vitest config names as ``setupFiles`` or ``globalSetup`` (string literals, relative to the
    config's package)."""
    tokens = jsscan.tokenize((root / config).read_text(encoding='utf-8'))
    package = PurePosixPath(config).parent
    out: list[str] = []
    for k, tok in enumerate(tokens):
        if tok.kind != 'id' or tok.value not in ('setupFiles', 'globalSetup'):
            continue
        for value in jsscan.literal_values(tokens, k + 1):
            rel = os.path.normpath((package / value).as_posix())
            if _canonical(rel) and ((root / rel).is_file() or (root / rel).is_symlink()) and rel not in out:
                out.append(rel)
    return out


def _configs(root: Path, runner: str, path: str) -> list[str]:
    if runner == 'pytest':
        candidates = [pytest_static.INI]
    elif runner == 'playwright':
        candidates = [PLAYWRIGHT_CONFIG]
    else:
        package = (_vitest_suite(path) or ('', 'voc-datalake'))[1]
        candidates = [f'{package}/vitest.config.ts', f'{package}/vitest.config.mts']
    found = [c for c in candidates if (root / c).is_file()]
    if runner == 'vitest':
        found += [f for c in list(found) for f in _setup_files(root, c)]
    return found


def _digest(root: Path, files: list[str]) -> str:
    h = hashlib.sha256()
    for rel in files:
        h.update(rel.encode('utf-8') + b'\0' + (root / rel).read_bytes() + b'\0')
    return h.hexdigest()


# ---- vitest / Playwright ----

def mock_spec_names(root: Path) -> list[str] | None:
    """The spec names the mock run takes: the string literals of ``MOCK_SPEC_NAMES = [...]`` in MOCK_SPECS_FILE."""
    path = root / MOCK_SPECS_FILE
    if not path.is_file():
        return None
    tokens = jsscan.tokenize(path.read_text(encoding='utf-8'))
    start = next((k for k, t in enumerate(tokens) if t.kind == 'id' and t.value == 'MOCK_SPEC_NAMES'), None)
    if start is None:
        return None
    # The list after `=` (a type annotation such as `readonly string[]` has brackets of its own).
    equals = next((k for k in range(start, len(tokens)) if tokens[k].kind == 'punct' and tokens[k].value == '='),
                  len(tokens))
    if not (equals + 1 < len(tokens) and tokens[equals + 1].kind == 'punct' and tokens[equals + 1].value == '['):
        return None
    names: list[str] = []
    for tok in tokens[equals + 2:]:
        if tok.kind == 'punct' and tok.value == ']':
            return names
        if tok.kind == 'str' and tok.value is not None:
            names.append(tok.value)
    return None


def mock_specs_problem(root: Path) -> str | None:
    """Why MOCK_SPECS_FILE is not the list alone (``export const MOCK_SPEC_NAMES[: readonly string[]] = ['a', ...]``,
    comments aside): the digests leave the file out only because the list is all it holds, so anything else in it
    (a helper, a second export) is refused rather than hidden from every digest."""
    path = root / MOCK_SPECS_FILE
    if not path.is_file():
        return None
    tokens = [(t.kind, t.value) for t in jsscan.tokenize(path.read_text(encoding='utf-8'))]
    head = [('id', 'export'), ('id', 'const'), ('id', 'MOCK_SPEC_NAMES')]
    typed = [('punct', ':'), ('id', 'readonly'), ('id', 'string'), ('punct', '['), ('punct', ']')]
    k = len(head)
    ok = tokens[:k] == head
    if ok and tokens[k:k + len(typed)] == typed:
        k += len(typed)
    ok = ok and tokens[k:k + 2] == [('punct', '='), ('punct', '[')]
    k += 2
    want_str = True
    bad_name = None
    while ok and k < len(tokens) and tokens[k] != ('punct', ']'):
        # (each name a spec's file name: env.ts joins them into a RegExp, unescaped)
        if want_str and tokens[k][0] == 'str' and SPEC_NAME_RE.fullmatch(str(tokens[k][1])) is None:
            bad_name = str(tokens[k][1])
        ok = tokens[k][0] == 'str' if want_str else tokens[k] == ('punct', ',')
        want_str = not want_str
        k += 1
    ok = ok and k < len(tokens) and tokens[k + 1:] in ([], [('punct', ';')])
    if ok and bad_name is not None:
        return (f'{MOCK_SPECS_FILE}: {bad_name!r} is no spec file name (tests/<name>.spec.ts, [a-z0-9][a-z0-9-]*): '
                'env.ts joins the names into a pattern, unescaped')
    if ok:
        return None
    return (f'{MOCK_SPECS_FILE} holds more than the MOCK_SPEC_NAMES list: the gate leaves it out of every digest only '
            'as the list alone, so anything else belongs in another file (env.ts)')


def _mock_problem(root: Path, spec: str) -> str | None:
    names = mock_spec_names(root)
    if names is None:
        return f'{spec}: no MOCK_SPEC_NAMES list in {MOCK_SPECS_FILE}'
    name = PurePosixPath(spec).name.removesuffix('.spec.ts')
    if name not in names:
        return f'{spec}: {name} is not in MOCK_SPEC_NAMES ({MOCK_SPECS_FILE}), so the mock run skips it'
    return None


def _resolve_js(source: str, name: str, runner: str, out: Resolved) -> None:
    path = out.file
    scan = jsscan.scan(source)
    if scan.has_only:
        out.problems.append(f'{path} holds a .only: the gate would run only that test')
    if scan.file_skip == 'always':
        out.problems.append(f'{path} skips every test at file level: the gate does not run it')
    elif scan.file_skip == 'conditional':
        out.notes.append(f'{path} has a file-level conditional skip')
    # an .each case by its filled title: the one template that fills to it (the run per build proves the case)
    matches = _named(scan.blocks, name)
    if not matches:
        out.problems.append(f'no test {name!r} in {path} (titles are matched from string literals, joined by "{SEP}")')
        return
    if len(matches) > 1:
        out.problems.append(f'{name!r} is named twice in {path}')
        return
    block = matches[0]
    out.segment = source[block.start:block.end]
    for mod in block.skipped_by:
        out.problems.append(f'{name!r} is {mod}: the gate does not run it')
    if block.self_skip:
        out.problems.append(f'{name!r} calls skip() unconditionally: the gate does not run it')
    if block.conditional_skip and runner == 'playwright':
        out.notes.append(f'{name!r} has a conditional skip (it may skip itself on the mock or a deployment)')


def resolve(root: Path, entry: dict[str, Any]) -> Resolved:
    runner = entry.get('runner')
    if runner not in RUNNERS:
        return Resolved('', problems=[f'unknown runner {runner!r}'])
    path, _, rest = test_id(entry).partition('::')
    out = Resolved(path)
    if not _safe(root, path):
        out.problems.append(f'{path}: a test path is relative to the repository root, in canonical form (no ./, //, '
                            '..), and inside it')
        return out
    if not (root / path).is_file():
        out.problems.append(f'no file {path}')
        return out
    source = (root / path).read_text(encoding='utf-8')
    if runner == 'pytest':
        cfg = pytest_static.config(root)
        problem = pytest_static.path_problem(cfg, path)
        out.problems += [problem] if problem else []
        out.segment = pytest_static.find(source, path, rest, cfg, out.problems)
        out.files = [path, *_conftests(root, path), *_configs(root, 'pytest', path),
                     *_python_imports(root, path, source, out.problems)]
    else:
        if runner == 'playwright' and (problem := _mock_problem(root, path)):
            out.problems.append(problem)
        _resolve_js(source, rest, str(runner), out)
        out.files = [path, *_configs(root, str(runner), path), *_relative_imports(root, path, source)]
    _add_drives(root, entry, source, out)
    if (runner == 'playwright' or MOCK_SPECS_FILE in out.files) and (problem := mock_specs_problem(root)):
        out.problems.append(problem)
    # Every file the digest reads is the repository's own: never through a link, never resolving outside the root.
    refused = {f: why for f in out.files if (why := _unsafe(root, f))}
    out.problems += list(refused.values())
    # Product code the test imports is what the test proves, not the test: an edit there must not void its acceptance.
    # The test's own side (its file, helpers, fixtures, conftest, configs) stays in the digest. The mock list is in
    # none (MOCK_SPECS_FILE).
    out.files = [f for k, f in enumerate(out.files) if f not in refused and (k == 0 or not verdict.is_product_path(f))
                 and f != MOCK_SPECS_FILE]
    out.digest = _digest(root, out.files)
    return out


def _add_drives(root: Path, entry: dict[str, Any], source: str, out: Resolved) -> None:
    """The files the test runs through a subprocess (the entry's ``drives``: a script it starts, another test file)
    join its digest under an import's rules (G6); a path that is no file of the repository is a problem. A test file
    that starts a process while its entry names none gets a note for the evaluator (it may drive a repository file)."""
    drives = entry.get(DRIVES_KEY)
    drives = [d for d in drives if isinstance(d, str)] if isinstance(drives, list) else []   # (check: the shape)
    for rel in drives:
        if not _canonical(rel):
            out.problems.append(f'drives {rel}: not a repository path in canonical form (relative to the root, no ./, '
                                '//, ..)')
        elif not (root / rel).is_file():
            out.problems.append(f'drives {rel}, which is no file of the repository')
        elif verdict.is_product_path(rel):
            out.notes.append(f'drives {rel}, product code: what the test proves, so it is not in the digest')
        elif rel not in out.files:
            out.files.append(rel)
    pattern = SUBPROCESS_PY if out.file.endswith('.py') else SUBPROCESS_JS
    if not drives and pattern.search(source):
        out.notes.append(f'{out.file} starts a subprocess and the entry names no `drives`: if the test runs a '
                         'repository file (a script, another test), register it with --drives so it is in the digest')


def collect_command(node: str) -> str:
    """The pinned command that lists a pytest test's node ids, each parametrized case's included."""
    return ('bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake '
            f'-p no:cacheprovider --no-cov --collect-only -q {shlex.quote(node)}')


#: Where each_cases_command's JSON list is written: the repository's own ignored cache (.gitignore's .cache/).
CASES_REPORT = '.cache/feature-gate/vitest-cases.json'


def each_cases_command(entry: dict[str, Any]) -> str:
    """The pinned command whose JSON list (``CASES_REPORT``) names a vitest file's tests with their titles filled,
    each ``name`` its titles joined by ``' > '``: ``vitest list --no-static-parse`` collects by running the describe
    bodies, which fills an ``.each`` title, and runs no test (its default static parse reports the template as
    written). ``--json=`` names the file in one word: given a word after it, vitest writes its list there."""
    package = _vitest_package(str(entry['file']))
    report = '../' * (package.count('/') + 1) + CASES_REPORT   # vitest resolves it from its root, the package
    return _vitest(str(entry['file']), 'list', f'--no-static-parse --json={report}')


def _vitest_package(path: str) -> str:
    suite = _vitest_suite(path)
    return suite[1] if suite else 'voc-datalake'


def _vitest(path: str, verb: str, tail: str) -> str:
    """The pinned vitest command for one file (``run`` or ``list``) from the repository root; the CDK suite's moves
    into voc-datalake first, where its assets resolve, with its 30 s timeouts for a run."""
    suite = _vitest_suite(path)
    package = _vitest_package(path)
    rel = shlex.quote(path.removeprefix(package + '/'))
    if suite and suite[0] == 'cdk':
        timeouts = f'--testTimeout {CDK_TIMEOUT_MS} --hookTimeout {CDK_TIMEOUT_MS} ' if verb == 'run' else ''
        return f'cd {package} && bash ../scripts/pinned.sh npx vitest {verb} {timeouts}{rel} {tail}'
    return f'bash scripts/pinned.sh npx --prefix {package} vitest {verb} --root {package} {rel} {tail}'


def _template_problems(root: Path, entry: dict[str, Any]) -> list[str]:
    """``register`` refuses a vitest ``.each`` test named by its template (vitest never reports that name: an
    evaluator judges one case), with the command whose report lists its cases' filled titles."""
    path, _, name = test_id(entry).partition('::')
    if not (root / path).is_file():
        return []
    try:
        blocks = jsscan.scan((root / path).read_text(encoding='utf-8')).blocks
    except UnicodeDecodeError:
        return []
    if not any(b.kind == 'test' and b.path == name and b.never_reported for b in blocks):
        return []
    return [(f'{path}::{name} is an .each template, filled per case: register one case by its filled title '
             f'(list them with `{each_cases_command(entry)}`, each case its `name`)')]


def case_problems(root: Path, entry: dict[str, Any]) -> list[str]:
    """``register`` refuses a bare name for a parametrized pytest test (an evaluator judges one case), and a case id
    on a test that is not parametrized (pytest collects no such node): both read statically
    (pytest_static.parametrized), never by collecting; a case id is refused only when nothing it does not see could
    give the test cases (pytest_static.takes_params, generates_cases, inherits). The ids are pytest's: the refusal gives
    the command that lists them, and a named case of a parametrized test is taken as written (the run per build
    proves it exists). A vitest ``.each`` test is read alike (``_template_problems``)."""
    if entry.get('runner') == 'vitest':
        return _template_problems(root, entry)
    return _pytest_case_problems(root, entry) if entry.get('runner') == 'pytest' else []


def _pytest_case_problems(root: Path, entry: dict[str, Any]) -> list[str]:
    """``case_problems`` for a pytest node."""
    node = str(entry['node'])
    path, _, rest = node.partition('::')   # a path holds no '::': the rest is the name and its case, whole
    if not (root / path).is_file():
        return []
    source = (root / path).read_text(encoding='utf-8')
    parametrized = pytest_static.parametrized(source, rest)
    if '[' in rest:
        # Cases the parametrize marks do not give are never wrongly refused when the static read can see where they
        # may come from: a fixture with params the test takes (defined in its file or a conftest.py above), a
        # pytest_generate_tests hook there, or a parametrize a base class gives. A plugin's or an imported fixture's
        # params are not seen: such a case id is refused (register the bare name; the run per build collects it).
        sources = [source]
        for conftest in _conftests(root, path):
            try:
                sources.append((root / conftest).read_text(encoding='utf-8'))
            except UnicodeDecodeError:
                return [(f'{conftest} is not valid UTF-8: the gate cannot read whether it gives '
                         f'{node.partition("[")[0]} cases')]
        if parametrized or pytest_static.inherits(source, rest) or any(map(pytest_static.generates_cases, sources)):
            return []
        known = pytest_static.fixtures(*sources)
        if known is None or pytest_static.takes_params(source, rest, known):
            return []
        bare = f'{path}::{"::".join(pytest_static.node_parts(rest))}'
        return [(f"{node} names a case, but {bare} is not parametrized (no parametrize mark of its own, its classes' "
                 f"or its module's): register {bare}")]
    if not parametrized:
        return []
    return [(f'{node} is parametrized: register one case, {node}[<case>] (list its cases with '
             f'`{collect_command(node)}`)')]


JS_SPECIAL_RE = re.compile(r'[.*+?^${}()|[\]\\/]')


def _js_regex(text: str) -> str:
    """A JavaScript regex source that matches ``text`` literally (vitest's -t, Playwright's -g)."""
    return JS_SPECIAL_RE.sub(lambda m: '\\' + m.group(0), text)


def command(entry: dict[str, Any]) -> str:
    """The exact command an evaluator runs, from the repository root (scripts/pinned.sh: pinned and capped); the CDK
    suite's first moves into voc-datalake, where its assets resolve.

    vitest's -t matches the describe titles and the test's joined by ``' > '`` (vitest 5), anchored at both ends;
    Playwright's -g matches them joined by spaces, anchored at the end (its full title starts with the project and
    the file). An ``.each`` case is registered by its filled title (7.572.00), which both match as written.
    """
    runner = entry['runner']
    if runner == 'pytest':
        return ('bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake '
                f'-p no:cacheprovider --no-cov -q {shlex.quote(str(entry["node"]))}')
    if runner == 'vitest':
        # The CDK app resolves its relative asset paths (lambda/layers/...) from the working folder: from the root its
        # suite throws CannotFindAsset before any assertion. validate.sh runs it from voc-datalake (after the
        # frontend's vite build, which the suite also needs) with its 30 s timeouts: a synth under load passes 5 s.
        return _vitest(str(entry['file']), 'run', '-t ' + shlex.quote('^' + _js_regex(str(entry['name'])) + '$'))
    full = ' '.join(str(entry['title']).split(SEP))
    return ('bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test '
            f'-c voc-datalake/frontend/e2e/playwright.config.ts {shlex.quote(str(entry["spec"]))} '
            f'-g {shlex.quote("(^| )" + _js_regex(full) + "$")}')
