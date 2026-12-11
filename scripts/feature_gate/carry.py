"""A verdict carried forward with no replay (the owner, 2026-12-07 13:39; voc-eval's 13:40, 13:50, 14:06, 15:42).

Every carry onto a new train gives the commits new shas, and every change to a test's file moves its digest, so the
accepted entries turned "moved" and an evaluator replayed their breaks (about an hour a train). An accepted entry is
carried instead, its original evaluator kept, when nothing the gate tracks of its evidence changed since the tree the
evaluator judged.

**What the evaluator judged** is the entry's ``judged`` (voc-eval's 15:42 (1)), written by ``accept`` from the tree it
runs in, the evaluator's: every evidence file's content sha256, the test's ast hashes, the item's fields and records.
Every carry compares the working tree with it, so no old commit is needed and no landing or rebase can slip an
upstream change in; it is bound to the verdict (the acceptance's commit gives back the verdict's digest, with judged's
hashes). An acceptance from before ``judged`` takes the closed fallback (15:42 (2)): its verdict's sha must be here,
give back its digest, and agree with the acceptance's commit on every evidence file and item record; the carry's
record keeps those hashes (the **fingerprint**) for when the sha is gone; else nothing carries and the one replay
writes ``judged``. Compared:

1. the node still resolves to exactly one test (``resolve``: no problem; a parametrized pytest test only as a named
   case), with the verdict's command;
2. the test file: a pytest test's own function, and its module with every *other* test pytest collects taken out
   (the suite's ``python_functions`` and ``python_classes``; never a fixture, nor a function the test names; a test
   class keeps its decorators, attributes and helpers), the same (ast, so other tests may be added, removed or edited,
   but no helper, constant, fixture, import, ``pytestmark`` or parametrize table); a vitest or Playwright file
   unchanged byte for byte;
3. every file the digest covers (the conftest chain, pytest.ini, its in-repo imports, ``drives``) and every test-support
   module those reach (followed to their closure; past ``SUPPORT_CAP`` nothing carries), the same; none joined or left; none of
   them, nor any file the verdict's Break touches, untracked; except one conftest whose only change a reviewed support-change
   record names (support_change.py: one autouse fixture, the owner's (B) of 2026-12-10). With such a record an entry
   first tries the digest route (``_digest_route``, 7.555.00): its digest's files only, the recorded conftest at its
   before, bound to the acceptance's commit and the entry's own fields; conditions 3 and 4 beyond the digest (the
   support closure, the break's targets, the toolchain) and the item's records are not compared there, as ``check``
   never compared them on an acceptance no carry held;
4. every file the verdict's Break touches, and the toolchain (``TOOLCHAIN``: the interpreters, the runners, their
   configs, the pinned runner script), the same (a lockfile's own version fields aside);
5. the item's kind, title and exemption and its decision and exemption records, as ``judged`` holds them (the
   fallback: as both the verdict's sha and the acceptance's commit hold them); the entry's acceptance, author,
   rejections, ``judged`` and verdict file, as the commit that made the acceptance holds them.

A carried entry holds ``carried: {from, to, trains, since, base, at, by}`` (``by`` is this tool's own id, never an
evaluator's; a fallback carry adds its copy of what was judged, ``files_checked``, ``test``, ``records``) and the test's
current digest. ``check`` does not trust the record's verdict: it
compares again every time. A condition that fails is named, and the entry is moved as before, for an evaluator.
``audit_picks`` names the carried entries a train replays anyway (voc-eval's 13:40 (3)): a tenth of them, at least
``AUDIT_MIN``, chosen from a seed the evaluator gives, and every one carried, without a replay, for
``AUDIT_DAYS`` or with a ``since`` that cannot be read or lies outside ``at``.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import weakref
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any

from . import gitio, pytest_static, registry, resolve, support_change, verdict

CARRIED_KEY = 'carried'
#: Written by ``accept`` (voc-eval's 15:42 (1)): what the evaluator judged, as content hashes.
JUDGED_KEY = 'judged'
#: The toolchain's files, as one hash (every pin and runner config counts for every test: one hash keeps `judged` small).
TOOLCHAIN_KEY = '<toolchain>'
CARRIED_KEYS = ('from', 'to', 'trains', 'since', 'base', 'at', 'by')
#: The fallback's own copy of what was judged (an entry with ``judged`` keeps none: that is the copy).
FINGERPRINT_KEYS = ('files_checked', 'test', 'records')
#: Set by ``carry --revert``: the audit found the rule missed something; the entry stays moved until a replay.
REVERTED_KEY = 'reverted_at'
CARRY_BY = 'feature-gate/carry'
#: A change to any of these carries nothing (voc-eval's 13:40 (4)): the interpreters, the runners, their configs and
#: the script every verdict's command runs through.
TOOLCHAIN: tuple[str, ...] = (':(glob)**/.python-version', ':(glob)**/.nvmrc', ':(glob)**/requirements*.txt',
                              ':(glob)**/package-lock.json', ':(glob)**/pytest.ini', ':(glob)**/vitest.config.*',
                              ':(glob)**/vitest.*.config.*', ':(glob)**/playwright*.config.*',
                              ':(literal)scripts/pinned.sh')
#: The entry fields an acceptance stands on: none may differ from the commit that recorded it.
ENTRY_FIELDS = ('runner', 'node', 'suite', 'file', 'name', 'spec', 'title', 'written_by', 'accepted_by', 'accepted_at',
                'verdict', 'rejections', 'needs_rewrite', resolve.DRIVES_KEY, JUDGED_KEY)
ITEM_FIELDS = ('kind', 'title', 'exemption')
ITEM_RECORDS = ('decision.md', 'exemption.md')
#: Folders and names of the test side: a module there has its own imports followed (voc-eval's 13:50 (1)).
SUPPORT_PARTS = frozenset({'test', 'tests', 'test-support', 'test_support', 'fixtures', 'e2e', '__tests__'})
SUPPORT_CAP = 500
AUDIT_SHARE = 0.10
AUDIT_MIN = 5
AUDIT_DAYS = 7
STAMP = '%Y-%m-%dT%H:%M:%SZ'
LOCKFILE = 'package-lock.json'

Read = Callable[[str], 'str | None']
Fingerprint = dict[str, Any]


@dataclass
class Decision:
    """Whether an accepted entry carries from what was judged to the tree, and the fingerprint it carries."""

    reasons: list[str] = field(default_factory=list)
    base: str | None = None
    fingerprint: Fingerprint = field(default_factory=dict)
    judged: bool = False   # compared with the entry's judged: the record keeps no copy of it
    support: str | None = None   # the support-change record it carries by (support_change.py), if any

    @property
    def carries(self) -> bool:
        return not self.reasons


# ---- git and the tree ----

def _literal(paths: list[str]) -> list[str]:
    """Every path as a literal pathspec; only this module's own ``TOOLCHAIN`` patterns keep their magic (security
    review: a path read from a verdict never does)."""
    return [p if p in TOOLCHAIN else f':(literal){p}' for p in paths]


def changed(git: gitio.Git, sha: str, paths: list[str]) -> list[str] | None:
    """The paths among ``paths`` (literal paths, or pathspecs with their own magic) that differ between commit
    ``sha`` and the working tree, None when git cannot tell (the sha unknown here)."""
    if not paths:
        return []
    out = git(['-c', 'core.quotePath=false', 'diff', '--name-only', '--no-renames', '--no-ext-diff',
               gitio.check_ref(sha), '--', *_literal(paths)])
    return None if out is None else sorted({line for line in out.splitlines() if line})


def tracked(git: gitio.Git, paths: list[str]) -> set[str]:
    if not paths:
        return set()
    return set((git(['-c', 'core.quotePath=false', 'ls-files', '--', *_literal(paths)]) or '').splitlines())


def untracked(git: gitio.Git, paths: list[str]) -> list[str]:
    """The paths among ``paths`` that git does not track (an untracked file on disk can join the evidence unseen)."""
    have = tracked(git, paths)
    return sorted(p for p in paths if p not in have)


def digest_at(git: gitio.Git, sha: str, files: list[str]) -> str | None:
    """``resolve._digest`` of ``files`` as commit ``sha`` holds them, None when one of them is not there."""
    h = hashlib.sha256()
    for rel in files:
        text = gitio.show(git, sha, rel)
        if text is None:
            return None
        h.update(rel.encode('utf-8') + b'\0' + text.encode('utf-8') + b'\0')
    return h.hexdigest()


RECORDED_SCAN = 200   # commits that wrote one verdict file, newest first: far more than any acceptance gets
ACCEPTED = ('accepted_by', 'accepted_at', 'verdict')


def recorded_at(git: gitio.Git, item_id: str, entry: dict[str, Any]) -> str | None:
    """The commit that made the acceptance: of the commits on HEAD's line that wrote its verdict file (added it, or a
    replay's accept rewrote it in place: its path is fixed), newest first, the first whose registry holds this
    acceptance (``accepted_by``, ``accepted_at``, ``verdict``) while its parent's does not (security review: a later
    commit that edits the verdict file, or ``judged`` beside it, is not the acceptance's). None: no such commit (the
    acceptance is not committed, or its verdict file was committed apart from it)."""
    rel = entry.get('verdict')
    if not isinstance(rel, str):
        return None
    out = git(['log', f'-{RECORDED_SCAN}', '--format=%H', '--diff-filter=AM', '--no-renames', 'HEAD', '--',
               f':(literal){rel}'])
    tid = resolve.test_id(entry)
    want = [entry.get(k) for k in ACCEPTED]

    def holds(sha: str | None) -> bool:
        at = _entry_at(git, sha, item_id, tid) if sha else None
        return at is not None and [at[1].get(k) for k in ACCEPTED] == want

    for sha in (s for s in (out or '').split() if registry.is_sha(s)):
        if holds(sha) and not holds(gitio.commit_of(git, f'{sha}^', ours=True)):
            return sha
    return None


def tree_reader(root: Path) -> Read:
    def read(rel: str) -> str | None:
        path = root / rel
        if not resolve._safe(root, rel) or path.is_symlink() or not path.is_file():   # never outside the repository
            return None
        return path.read_text(encoding='utf-8', errors='replace')
    return read


def git_reader(git: gitio.Git, sha: str) -> Read:
    return lambda rel: gitio.show(git, sha, rel)


def support_closure(root: Path, start: list[str]) -> tuple[list[str], str | None]:
    """The test-support modules the evidence reaches past resolve's one level (voc-eval's 13:50 (1)): each module on
    the test's side, and each runner config, has its in-repo imports followed, cycles skipped. With a problem (then
    nothing carries): past ``SUPPORT_CAP`` files, or a module reached through a link (its file would go unhashed)."""
    seen = set(start)
    queue = [rel for rel in start if _support(rel) or _is_toolchain(rel)]   # a runner config's imports set it up
    out: list[str] = []
    while queue:
        if len(seen) > SUPPORT_CAP:
            return [], f'the test-support modules it reaches pass {SUPPORT_CAP} files: too many to compare'
        rel = queue.pop(0)
        text = tree_reader(root)(rel)
        if text is None:
            continue
        # resolve's own import rules, one module further each round
        found = (resolve._python_imports(root, rel, text, []) if rel.endswith('.py')
                 else resolve._relative_imports(root, rel, text))
        for dep in found:
            if dep in seen or not resolve._canonical(dep):
                continue
            if resolve._unsafe(root, dep):
                return [], f'{rel} imports {dep} through a link: nothing carries (its file would go unhashed)'
            seen.add(dep)
            out.append(dep)
            if _support(dep):
                queue.append(dep)
    if len(seen) > SUPPORT_CAP:
        return [], f'the test-support modules it reaches pass {SUPPORT_CAP} files: too many to compare'
    return sorted(out), None


def _support(rel: str) -> bool:
    pure = PurePosixPath(rel)
    return (bool(SUPPORT_PARTS & set(pure.parts[:-1])) or pure.name.startswith('test_') or pure.name == 'conftest.py'
            or '.test.' in pure.name or '.spec.' in pure.name)


# ---- hashes ----

def _hash(text: str | None) -> str | None:
    return None if text is None else hashlib.sha256(text.encode('utf-8', errors='replace')).hexdigest()


def _lock_minus_version(text: str | None) -> object:
    """A package-lock.json with the release's own version fields taken out (``version`` and ``packages[""].version``:
    every release bumps them), or the text itself when it is no JSON object."""
    try:
        data = json.loads(text or '')
    except ValueError:
        return text
    if not isinstance(data, dict):
        return text
    data.pop('version', None)
    packages = data.get('packages')
    root = packages.get('') if isinstance(packages, dict) else None
    if isinstance(root, dict):
        root.pop('version', None)
    return data


def file_hash(rel: str, text: str | None) -> str | None:
    """A file's content sha256 (a lockfile's without its release version fields), None when it is not there."""
    if text is not None and rel.endswith(LOCKFILE):
        return _hash(json.dumps(_lock_minus_version(text), sort_keys=True))
    return _hash(text)


# ---- the test file ----

def _strip_case(name: str) -> str:
    return re.sub(r'\[.*\]$', '', name)


def _is_fixture(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Decorated ``@fixture``, ``@pytest.fixture`` or either called (never ``usefixtures`` or another mark)."""
    for d in node.decorator_list:
        target = d.func if isinstance(d, ast.Call) else d
        name = target.attr if isinstance(target, ast.Attribute) else target.id if isinstance(target, ast.Name) else ''
        if name == 'fixture':
            return True
    return False


def _named_in(node: ast.AST) -> set[str]:
    """Every name, attribute and argument the test's own node mentions: a function it calls or takes as a fixture."""
    out: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.arg):
            out.add(n.arg)
    return out


def _calls(node: ast.AST) -> bool:
    """Whether evaluating ``node`` can run code or rebind a name: a call, or a ``:=``."""
    return any(isinstance(n, (ast.Call, ast.NamedExpr)) for n in ast.walk(node))


def _mark(expr: ast.expr) -> bool:
    """A ``pytest.mark.<name>`` (or ``mark.<name>``) expression."""
    dotted = []
    while isinstance(expr, ast.Attribute):
        dotted.append(expr.attr)
        expr = expr.value
    if isinstance(expr, ast.Name):
        dotted.append(expr.id)
    return dotted[::-1][:2] == ['pytest', 'mark'] and len(dotted) > 2


def _inert(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """No code of its own runs when the module is imported: its decorators are ``pytest.mark.x`` or
    ``pytest.mark.x(...)``, and nothing in their arguments, its argument defaults or its annotations calls or binds
    (``:=``) anything."""
    a = node.args
    evaluated: list[ast.expr] = [*a.defaults, *(k for k in a.kw_defaults if k is not None)]
    evaluated += [x.annotation for x in [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg]
                  if x is not None and x.annotation is not None]
    if node.returns is not None:
        evaluated.append(node.returns)
    for d in node.decorator_list:
        if isinstance(d, ast.Call):
            if not _mark(d.func):
                return False
            evaluated += [*d.args, *(k.value for k in d.keywords)]
        elif not _mark(d):
            return False
    return not any(_calls(x) for x in evaluated)


def _collected(node: ast.stmt, cfg: pytest_static.Config, keep: set[str]) -> bool:
    """A test function pytest collects (its name matches ``python_functions``, it is no fixture) that the target does
    not name, and whose decorators and defaults run nothing at import (security review: another test's
    ``@mock.patch`` or a default that patches the module would change the target's run, so such a test is compared)."""
    return (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and pytest_static._matches(node.name, cfg.functions)
            and not _is_fixture(node) and node.name not in keep and _inert(node))


def _without_tests(body: list[ast.stmt], cfg: pytest_static.Config, keep: set[str]) -> list[ast.stmt]:
    """``body`` with the tests pytest collects taken out: at module level, and in a class it collects
    (``python_classes``, no ``__init__``), and such a class itself when only tests were in it (no decorator, base,
    keyword or other member, and not named by what is kept: another test class added beside it); anything else stays
    and is compared."""
    out: list[ast.stmt] = []
    for node in body:
        if _collected(node, cfg, keep):
            continue
        if (isinstance(node, ast.ClassDef) and pytest_static._matches(node.name, cfg.classes)
                and not any(isinstance(n, ast.FunctionDef) and n.name == '__init__' for n in node.body)):
            remaining = [n for n in node.body if not _collected(n, cfg, keep)]
            if not remaining and not (node.decorator_list or node.bases or node.keywords or node.name in keep):
                continue
            node.body = remaining or [ast.Pass()]
        out.append(node)
    return out


def pytest_frame(text: str, names: list[str], cfg: pytest_static.Config) -> tuple[str, str] | None:
    """(the test's own node, the module without the other tests pytest collects), as ast dumps, or None when the file
    does not parse or holds no such test."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return None
    body: list[ast.stmt] = tree.body
    target: ast.AST | None = None
    for depth, name in enumerate(names):
        node = next((n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name == name), None)
        if node is None:
            return None
        if depth == len(names) - 1:
            target = node
        elif isinstance(node, ast.ClassDef):
            body = node.body
        else:
            return None
    if target is None:
        return None
    # Kept: whatever the test names, and whatever the code kept names in turn (a helper that calls a test_* function),
    # to a fixpoint; each round keeps one more function or ends, so at most one round per function.
    keep = _named_in(target) | set(names[:-1])   # the test's own classes always stay compared
    rounds = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(tree)) + 1
    for _ in range(rounds):
        rest = ast.parse(text)
        rest.body = _without_tests(rest.body, cfg, keep)
        grown = keep | _named_in(rest)
        if grown == keep:
            break
        keep = grown
    rest = ast.parse(text)
    rest.body = _without_tests(rest.body, cfg, keep)
    return ast.dump(target, include_attributes=False), ast.dump(rest, include_attributes=False)


def _test_part(entry: dict[str, Any], text: str | None, cfg: pytest_static.Config) -> dict[str, str | None]:
    """A pytest test's own ast and its module's, hashed (empty for a JS test: its file is compared whole)."""
    if entry.get('runner') != 'pytest':
        return {}
    rest = resolve.test_id(entry).partition('::')[2]
    frame = pytest_frame(text, [_strip_case(p) for p in rest.split('::')], cfg) if text is not None else None
    return {'own': _hash(frame[0]) if frame else None, 'module': _hash(frame[1]) if frame else None}


# ---- the records ----

def _records_part(item: dict[str, Any], entry: dict[str, Any], read: Read) -> dict[str, str | None]:
    out = {f'item.{k}': _hash(json.dumps(item.get(k), sort_keys=True)) for k in ITEM_FIELDS}
    out |= {f'entry.{k}': _hash(json.dumps(entry.get(k), sort_keys=True)) for k in ENTRY_FIELDS}
    for rel in [verdict.record_path(str(item['id']), name) for name in ITEM_RECORDS] + [str(entry.get('verdict'))]:
        out[rel] = _hash(read(rel))
    return out


#: The registry as each commit holds it, per git callable (one run of check or carry): most entries share a commit.
_REGISTRIES: weakref.WeakKeyDictionary[Callable[..., Any], dict[str, registry.Registry | None]] = \
    weakref.WeakKeyDictionary()


def _registry_at(git: gitio.Git, sha: str) -> registry.Registry | None:
    cache = _REGISTRIES.setdefault(git, {})
    if sha not in cache:
        cache[sha] = _load_registry_at(git, sha)
    return cache[sha]


def _load_registry_at(git: gitio.Git, sha: str) -> registry.Registry | None:
    listing = git(['ls-tree', '--name-only', gitio.check_ref(sha), f'{registry.REGISTRY_DIR}/'])
    if listing is None:
        return None
    files = [line for line in listing.splitlines() if line.endswith('.json')]
    try:
        return registry.from_texts({rel: gitio.show(git, sha, rel) for rel in files})
    except (ValueError, KeyError):
        return None


def _entry_at(git: gitio.Git, sha: str, item_id: str, tid: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    then = _registry_at(git, sha)
    old_item = then.by_id.get(item_id) if then else None
    if old_item is None:
        return None
    old = next((e for layer in ('unit', 'e2e') for e in old_item.get(layer, []) if resolve.test_id(e) == tid), None)
    return None if old is None else (old_item, old)


# ---- the fingerprint ----

def fingerprint(entry: dict[str, Any], files: list[str], read: Read, cfg: pytest_static.Config,
                records: dict[str, str | None]) -> Fingerprint:
    """The evidence of ``entry`` as ``read`` gives it: each of ``files`` hashed (a pytest test's own file by its ast
    instead; the toolchain files as one hash, ``TOOLCHAIN_KEY``, of those present), the test's ast, the records."""
    test_file = resolve.test_id(entry).partition('::')[0]
    pytest_file = entry.get('runner') == 'pytest'
    hashed = {rel: file_hash(rel, read(rel)) for rel in files if not (pytest_file and rel == test_file)}
    tools = sorted((rel, h) for rel, h in hashed.items() if _is_toolchain(rel) and h is not None)
    out = {rel: h for rel, h in hashed.items() if not _is_toolchain(rel)}
    out[TOOLCHAIN_KEY] = _hash(json.dumps(tools))
    return {'files_checked': out, 'test': _test_part(entry, read(test_file), cfg), 'records': records}


_TOOLCHAINS: weakref.WeakKeyDictionary[Callable[..., Any], list[str]] = weakref.WeakKeyDictionary()


def toolchain_files(git: gitio.Git) -> list[str]:
    """The toolchain files the index tracks (``TOOLCHAIN``), listed once per git callable (one run)."""
    if git not in _TOOLCHAINS:
        out = git(['-c', 'core.quotePath=false', 'ls-files', '--', *TOOLCHAIN]) or ''
        _TOOLCHAINS[git] = sorted(set(out.splitlines()) - {''})
    return list(_TOOLCHAINS[git])


@dataclass
class Evidence:
    """The files an acceptance stands on, found in the tree at ``root``: every key hashed, the break's targets named
    for the reasons."""

    keys: list[str]
    targets: list[str]
    problems: list[str]


def evidence(git: gitio.Git, root: Path, v: verdict.Verdict, found: resolve.Resolved) -> Evidence:
    """The test, its digest's files, the support modules and runner-config imports they reach, the break's targets and
    the toolchain, with what stops them being compared (an untracked file, a link, the cap, a target no path)."""
    problems: list[str] = []
    named = sorted({f.path for block in verdict.fences(v.sections.get('Break', ''), 'diff')
                    for f in verdict.diff_files(block) if f.path})
    targets = [p for p in named if resolve._canonical(p)]
    problems += [f'the break names {p!r}, no path of this repository' for p in named if p not in targets]
    if not named:
        problems.append('the verdict names no break target')
    support, problem = support_closure(root, list(found.files))
    if problem:
        problems.append(problem)
    files = sorted({*found.files, *support, *targets})
    problems += [f'{p} is not tracked by git' for p in untracked(git, files)]
    keys = sorted({*files, *toolchain_files(git)})
    # A link reads as nothing on both sides, so where it points would go unseen (security review): never compared.
    problems += [f'{p} is a link: nothing carries' for p in keys if resolve._canonical(p) and resolve._unsafe(root, p)]
    return Evidence(keys, targets, problems)


def _item_records(records: dict[str, str | None]) -> dict[str, str | None]:
    """The item's fields and its decision and exemption records; the entry's own fields and its verdict file are the
    acceptance's commit's."""
    return {k: h for k, h in records.items()
            if k.startswith('item.') or PurePosixPath(k).name in ITEM_RECORDS}


def judged_now(git: gitio.Git, root: Path, item: dict[str, Any], entry: dict[str, Any], v: verdict.Verdict,
               found: resolve.Resolved) -> tuple[dict[str, Any] | None, list[str]]:
    """What ``accept`` records as judged (voc-eval's 15:42 (1)): the evidence's content hashes in the tree it runs in,
    which is the tree the evaluator ran, and the item's fields and records as that tree holds them; None, with why,
    when the evidence cannot all be compared (then nothing is recorded, and a later carry takes the fallback)."""
    ev = evidence(git, root, v, found)
    problems = [*found.problems, *ev.problems]
    if problems:
        return None, problems
    read = tree_reader(root)
    fp = fingerprint(entry, ev.keys, read, pytest_static.config(root), {})
    return {'files_checked': fp['files_checked'], 'test': fp['test'],
            'records': _item_records(_records_part(item, entry, read))}, []


def judged_problems(judged: object) -> list[str]:
    parts = ('files_checked', 'test', 'records')
    if not (isinstance(judged, dict) and set(judged) == set(parts) and all(isinstance(judged[p], dict) for p in parts)
            and all(isinstance(k, str) and (h is None or isinstance(h, str))
                    for p in parts for k, h in judged[p].items())
            and not any(k.startswith('entry.') for k in judged['records'])):
        return [(f'{JUDGED_KEY} is not {{files_checked: {{path: sha256}}, test: {{own, module}}, records: {{item.field '
                 'or record path: sha256}}}}')]
    return []


def _evaluated(git: gitio.Git, item: dict[str, Any], entry: dict[str, Any], v: verdict.Verdict,
               found: resolve.Resolved, keys: list[str], cfg: pytest_static.Config,
               d: Decision) -> Fingerprint | None:
    """What the evaluator judged, with the records as the commit that recorded the acceptance held them. From the
    entry's ``judged`` (written by ``accept``) when there is one; for an acceptance recorded before it (voc-eval's
    15:42 (2), closed): from the verdict's sha, which must be here and give back the verdict's digest, else from the
    carry's record made while it was here; a record must match what git gives. None (the reason in ``d``) otherwise."""
    sha = str(v.front.get('sha', ''))
    prev = entry.get(CARRIED_KEY)
    prev = prev if isinstance(prev, dict) and not shape_problems(prev, sha) else None
    recorded = recorded_at(git, str(item['id']), entry)
    at = _entry_at(git, recorded, str(item['id']), resolve.test_id(entry)) if recorded else None
    if recorded is None or at is None:
        d.reasons.append("the acceptance is not committed: no commit on HEAD's line made it with its verdict file")
        return None
    read_rec = git_reader(git, recorded)
    records = _records_part(*at, read_rec)
    own = {k: h for k, h in records.items() if k not in _item_records(records)}
    judged = entry.get(JUDGED_KEY)
    if judged is not None:
        if problems := judged_problems(judged):
            d.reasons += problems
            return None
        # Bound to the verdict (security review): the acceptance's commit gives back the verdict's digest, and judged
        # holds what that commit holds of the digest's files, so a hand-written judged cannot stand for another tree.
        bound = fingerprint(entry, list(found.files), read_rec, cfg, {})
        if digest_at(git, recorded, list(found.files)) != v.front.get('digest') or any(
                judged['files_checked'].get(k) != h for k, h in bound['files_checked'].items() if k != TOOLCHAIN_KEY) \
                or judged['test'] != bound['test']:
            d.reasons.append(f"{JUDGED_KEY} does not hold the files the verdict's digest names as the acceptance's "
                             f'commit {recorded} has them: replay it once')
            return None
        d.base, d.judged = recorded, True
        # The entry's own fields as the acceptance's commit left them (judged is one of them); the item's fields and
        # records as the evaluator's tree held them (a rebase can carry an upstream decision into the recording commit).
        return {'files_checked': dict(judged['files_checked']), 'test': dict(judged['test']),
                'records': {**_item_records(judged['records']), **own}}   # own last: judged never stands for it
    if prev is not None and not all(k in prev for k in FINGERPRINT_KEYS):
        prev = None   # a record made from judged holds no copy: the fallback has nothing of it to read
    if registry.is_sha(sha) and gitio.is_commit(git, sha):
        return _fallback_from_sha(git, (at[0], entry), v, found, (keys, cfg), (recorded, read_rec, own), prev, d)
    if prev is None:
        d.reasons.append(f"the verdict's sha {sha} is not here, the entry records nothing as judged, and no carry record "
                         'holds it: replay it once (the first carry of an older acceptance runs where its sha is)')
        return None
    d.base = str(prev['base'])
    return {'files_checked': dict(prev['files_checked']), 'test': dict(prev['test']),
            'records': {**own, **_item_records(prev['records'])}}


def _fallback_from_sha(git: gitio.Git, acceptance: tuple[dict[str, Any], dict[str, Any]], v: verdict.Verdict,
                       found: resolve.Resolved, scope: tuple[list[str], pytest_static.Config],
                       rec: tuple[str, Read, dict[str, str | None]], prev: dict[str, Any] | None,
                       d: Decision) -> Fingerprint | None:
    """An acceptance from before ``judged`` (voc-eval's 15:42 (2), closed): it carries only where the verdict's sha and
    the commit that made the acceptance agree on every evidence file and item record (round-2 reviews: on a staged
    evaluation the sha is the judged tree's parent, and a rebased acceptance commit may hold an upstream change). The
    judged tree itself is never read (README, known limits). Any difference: replay once."""
    keys, cfg = scope
    recorded, read_rec, own = rec
    item_rec, entry = acceptance   # the item as the acceptance's commit holds it
    sha = str(v.front.get('sha', ''))
    if digest_at(git, sha, list(found.files)) != v.front.get('digest'):
        d.reasons.append(f"the verdict's sha {sha} does not give back its digest (the test's own files differ there: "
                         'staged, or one joined or left since): replay it once; the re-record writes what was judged')
        return None
    since = changed(git, sha, list(TOOLCHAIN))
    item_sha = _registry_at(git, sha)
    item_then = item_sha.by_id.get(str(item_rec['id'])) if item_sha else None
    if since is None or item_then is None:
        d.reasons.append(f"the verdict's sha {sha} does not hold the item and its toolchain: replay it once")
        return None
    files = sorted({*keys, *since, *(prev or {}).get('files_checked', {})} - {TOOLCHAIN_KEY})
    read_sha = git_reader(git, sha)
    then = fingerprint(entry, files, read_sha, cfg, {**own, **_item_records(_records_part(item_then, entry, read_sha))})
    at_rec = fingerprint(entry, files, read_rec, cfg,
                         {**own, **_item_records(_records_part(item_rec, entry, read_rec))})
    files_apart = [k for k, h in then['files_checked'].items() if h != at_rec['files_checked'].get(k)]
    records_apart = [k for k, h in then['records'].items() if h != at_rec['records'].get(k)]
    test_apart = ['the test'] if then['test'] != at_rec['test'] else []
    apart = sorted([*files_apart, *records_apart, *test_apart])
    if apart:
        d.reasons.append(f"the verdict's sha {sha} and the acceptance's commit {recorded} differ on {', '.join(apart)}: "
                         'what was judged is not known (staged, or a rebase brought a change in): replay it once')
        return None
    if prev is not None and (prev['test'] != then['test'] or any(
            then['files_checked'].get(k) != h for k, h in prev['files_checked'].items())):
        d.reasons.append(f"the carry record does not match the verdict's sha {sha}")
    d.base = sha
    return then


def decide(git: gitio.Git, root: Path, item: dict[str, Any], entry: dict[str, Any], v: verdict.Verdict,
           found: resolve.Resolved) -> Decision:
    """Whether the accepted ``entry`` of ``item`` carries from what its verdict ``v`` judged to the tree at ``root``
    (``found``: the entry resolved there)."""
    d = Decision()
    if found.problems:
        d.reasons += [f'the node does not resolve to one test: {p}' for p in found.problems]
    d.reasons += [f'the node is not one case: {p}' for p in resolve.case_problems(root, entry)]
    if verdict._normal(resolve.command(entry)) not in verdict._normal(v.sections.get('Command', '')):   # its rule
        d.reasons.append("the test's command is not the verdict's")
    recorded = recorded_at(git, str(item['id']), entry) if not d.reasons and not found.problems else None
    # Bound to the acceptance (as judged is, above): the commit that made it gives back the verdict's digest.
    if recorded is not None and registry.is_sha(v.front.get('sha')) and digest_at(
            git, recorded, list(found.files)) == v.front.get('digest') and _own_fields_hold(
            git, root, item, entry, recorded) and (rid := _digest_route(git, root, v, found)):
        d.support, d.judged, d.base = rid, True, str(v.front.get('sha'))
        return d
    ev = evidence(git, root, v, found)
    d.reasons += ev.problems
    if found.problems:
        return d
    cfg = pytest_static.config(root)
    then = _evaluated(git, item, entry, v, found, ev.keys, cfg, d)
    if then is None:
        return d
    keys = sorted({*ev.keys, *then['files_checked']} - {TOOLCHAIN_KEY})
    now = fingerprint(entry, keys, tree_reader(root), cfg, _records_part(item, entry, tree_reader(root)))
    usable, blocked = _usable(git, root)
    unread = [f'a support-change record cannot be used: {p}' for p in blocked.get('*', ())]
    d.support, why = support_change.substitute(then['files_checked'], now['files_checked'], usable, {
        rel: [*blocked.get(rel, ()), *unread] for rel in {*blocked, *now['files_checked']}
        if PurePosixPath(rel).name == 'conftest.py'})
    d.reasons += why
    test = resolve.test_id(entry).partition('::')[2]
    since = 'what was judged' if d.judged else (d.base or '?')   # judged is the evaluator's tree, not d.base's
    d.reasons += _differences(then, now, dict.fromkeys(ev.targets, "the break's target"), test, since)
    d.fingerprint = then
    return d


Usable = tuple[dict[str, list[dict[str, Any]]], dict[str, list[str]]]
_USABLE: weakref.WeakKeyDictionary[Callable[..., Any], Usable] = weakref.WeakKeyDictionary()


def _usable(git: gitio.Git, root: Path) -> Usable:
    """The support-change records that may carry now (support_change.py: reviewed, not voided, every file's
    machine check passing), and why each other one carries nothing, read once per git callable (one run). A record
    that cannot be read is named for every conftest an entry's evidence changed."""
    if git not in _USABLE:
        recs, unread = support_change.load(root)
        usable, blocked = support_change.usable(
            recs, lambda sha, rel: gitio.show(git, sha, rel), lambda sha: gitio.commit_of(git, f'{sha}^', ours=True))
        _USABLE[git] = usable, {**blocked, **({'*': unread} if unread else {})}
    return _USABLE[git]


def _digest_route(git: gitio.Git, root: Path, v: verdict.Verdict, found: resolve.Resolved) -> str | None:
    """The support-change record by which ``found`` carries on its digest alone: exactly one file of the digest is a
    usable record's conftest, holding the record's after content now, and the digest with that file's before content
    in its place is the verdict's (support_change.py, condition 3: nothing else of the digest changed). None
    otherwise, and the carry compares the whole evidence as before. It stands where ``check`` stands on an
    acceptance no carry holds: the digest's files, never the toolchain, product code or the item's records, which
    the seeded audit's replays judge. A digest file that is a link or outside the repository refuses the route."""
    if any(not resolve._safe(root, name) or (root / name).is_symlink() for name in found.files) or untracked(
            git, list(found.files)):
        return None   # never read a link, a path outside the repository or a file git does not track
    usable, _ = _usable(git, root)
    read = tree_reader(root)
    hits = [(rel, r) for rel in found.files for r in usable.get(rel, ())
            if (text := read(rel)) is not None and support_change.sha256(text) == r['after']]
    if len(hits) != 1:
        return None
    rel, rec = hits[0]
    before = _before_text(git, root, rec['id'], rel)
    if before is None or support_change.sha256(before) != rec['before']:
        return None
    h = hashlib.sha256()
    for name in found.files:
        data = before.encode('utf-8') if name == rel else (root / name).read_bytes()
        h.update(name.encode('utf-8') + b'\0' + data + b'\0')
    return str(rec['id']) if h.hexdigest() == v.front.get('digest') else None


def _own_fields_hold(git: gitio.Git, root: Path, item: dict[str, Any], entry: dict[str, Any], recorded: str) -> bool:
    """The entry's own fields (``ENTRY_FIELDS``) and its verdict file as the commit that made the acceptance holds
    them, as the full route compares them."""
    at = _entry_at(git, recorded, str(item['id']), resolve.test_id(entry))
    if at is None:
        return False
    then = _records_part(*at, git_reader(git, recorded))
    now = _records_part(item, entry, tree_reader(root))
    own = [k for k in then if k not in _item_records(then)]
    return all(then[k] == now.get(k) for k in own)


_BEFORE: weakref.WeakKeyDictionary[Callable[..., Any], dict[tuple[str, str], str | None]] = weakref.WeakKeyDictionary()


def _before_text(git: gitio.Git, root: Path, rec_id: str, rel: str) -> str | None:
    """The record's file as the train's first parent holds it, read once per git callable (one run)."""
    seen = _BEFORE.setdefault(git, {})
    if (rec_id, rel) not in seen:
        recs, _ = support_change.load(root)
        train = next((str(r['train']) for r in recs if r['id'] == rec_id), None)
        parent = gitio.commit_of(git, f'{train}^', ours=True) if train else None
        seen[(rec_id, rel)] = gitio.show(git, parent, rel) if parent else None
    return seen[(rec_id, rel)]


def _is_toolchain(rel: str) -> bool:
    return any(_matches_spec(rel, spec) for spec in TOOLCHAIN)


def _matches_spec(rel: str, spec: str) -> bool:
    magic, _, pattern = spec.partition(')')
    if magic == ':(literal':
        return rel == pattern
    return PurePosixPath(rel).name == pattern.removeprefix('**/') or PurePosixPath(rel).match(pattern.removeprefix('**/'))


def _differences(then: Fingerprint, now: Fingerprint, labels: dict[str, str], test: str, base: str) -> list[str]:
    out = []
    if any(side['test'] and None in side['test'].values() for side in (then, now)):
        # A test not found at the top of its module or its class (under an if, a try, a with): never compared as None.
        return [(f'the test {_strip_case(test)} cannot be found in its file at {base} or now (only a test at the top '
                 'of its module or class is compared)')]
    if then['test'].get('own') != now['test'].get('own'):
        out.append(f'the test {_strip_case(test)} itself changed since {base}')
    if then['test'].get('module') != now['test'].get('module'):
        out.append(f'its file changed outside its test functions since {base} (a helper, constant, fixture, import, '
                   'class attribute or parametrize table)')
    for rel, h in sorted(now['files_checked'].items()):
        if rel not in then['files_checked']:
            out.append(f'{rel} joined the evidence since {base}')
        elif then['files_checked'][rel] != h and rel == TOOLCHAIN_KEY:
            out.append(f'the toolchain changed since {base} (a pin, a lockfile beyond its version, a runner config, '
                       'scripts/pinned.sh: one joined, left or changed)')
        elif then['files_checked'][rel] != h:
            out.append(f"{labels.get(rel, 'a file the test reads')} {rel} changed since {base}")
    for key, h in sorted(now['records'].items()):
        if then['records'].get(key) != h:
            out.append(f'{key} changed since the acceptance was recorded')
    return out


# ---- the record and the audit ----

def shape_problems(carried: object, sha: str) -> list[str]:
    """A ``carried`` record's own shape: its keys and their types, its tool, ``from`` the verdict's sha, and no
    revert."""
    if not isinstance(carried, dict):
        return ['carried is not an object']
    out = [f'carried: missing {key!r}' for key in CARRIED_KEYS if key not in carried]
    out += [f'carried: unknown key {key!r}' for key in carried
            if key not in (*CARRIED_KEYS, *FINGERPRINT_KEYS, REVERTED_KEY, support_change.CARRIED_SUPPORT_KEY)]
    if carried.get('by') != CARRY_BY:
        out.append(f"carried: by {carried.get('by')!r} is not {CARRY_BY} (a carry is the tool's, never a session's)")
    if carried.get('from') != sha:
        out.append(f"carried: from {carried.get('from')!r} is not the verdict's sha {sha}")
    for key in ('to', 'base'):
        if not registry.is_sha(carried.get(key)):
            out.append(f'carried: {key} {carried.get(key)!r} is not a commit sha')
    present = [key for key in FINGERPRINT_KEYS if key in carried]
    if present and len(present) != len(FINGERPRINT_KEYS):
        out.append(f'carried: holds {", ".join(present)} but not all of {", ".join(FINGERPRINT_KEYS)}')
    for key in present:
        part = carried[key]
        if not (isinstance(part, dict) and all(isinstance(k, str) and (h is None or isinstance(h, str))
                                               for k, h in part.items())):
            out.append(f'carried: {key} is not a map of hashes')
    trains = carried.get('trains')
    if not (isinstance(trains, list) and trains and all(registry.is_sha(t) for t in trains)
            and trains[-1] == carried.get('to')):
        out.append("carried: trains is not the list of shas that made the carry, ending with its 'to'")
    if REVERTED_KEY in carried:
        out.append(f'its carry was reverted at {carried[REVERTED_KEY]} (an audit pick was not red at its own '
                   'assertion): moved, for an evaluator to replay')
    return out


def record(previous: object, sha: str, head: str, d: Decision, now: datetime) -> dict[str, Any]:
    """The ``carried`` record of a carry made now (``since`` and ``trains``, every train that made it, kept from the
    carry before of the same acceptance; the fingerprint is always what the evaluator judged, never the carried-to
    tree's)."""
    stamp = now.strftime(STAMP)
    same: dict[str, Any] = previous if isinstance(previous, dict) and previous.get('from') == sha else {}
    trains = same.get('trains')
    before = [t for t in trains if t != head] if isinstance(trains, list) else []
    return {'from': sha, 'to': head, 'trains': [*before, head], 'since': same.get('since') or stamp, 'base': d.base,
            **({} if d.judged else {k: d.fingerprint[k] for k in FINGERPRINT_KEYS}), 'at': stamp, 'by': CARRY_BY,
            **({support_change.CARRIED_SUPPORT_KEY: d.support} if d.support else {})}


def _stamp(value: object, now: datetime) -> datetime | None:
    try:
        return datetime.strptime(str(value), STAMP).replace(tzinfo=now.tzinfo)
    except ValueError:
        return None


def audit_picks(carried: list[tuple[str, dict[str, Any]]], seed: str, now: datetime) -> list[str]:
    """The carried test ids a train replays anyway: a tenth (at least ``AUDIT_MIN``, all when fewer), the lowest
    sha256 of ``<seed>:<item>: <test id>`` (each id names its item; the evaluator gives the seed, so a carrier cannot
    steer it; anyone can check the pick), then every one carried for ``AUDIT_DAYS`` without a replay, or whose ``since`` cannot be read or does not
    come before its ``at`` and now."""
    def key(tid: str) -> str:
        return hashlib.sha256(f'{seed}:{tid}'.encode()).hexdigest()

    ids = sorted({tid for tid, _ in carried}, key=key)
    share = min(len(ids), max(AUDIT_MIN, math.ceil(len(ids) * AUDIT_SHARE)))
    picks = ids[:share]
    for tid, rec in carried:
        since, at = _stamp(rec.get('since'), now), _stamp(rec.get('at'), now)
        stale = since is None or at is None or not since <= at <= now or now - since >= timedelta(days=AUDIT_DAYS)
        if stale and tid not in picks:
            picks.append(tid)
    return picks
