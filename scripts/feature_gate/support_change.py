"""A reviewed support-change record: the carry's one way past a conftest whose only change is one autouse fixture (the
owner, 2026-12-10 23:18 UTC: "lets do b"; voc-eval's five conditions, voc-lead.md 22:56).

M3-2 added one autouse fixture to ``voc-datalake/lambda/conftest.py``. It pins a production default (the migration's
freeze: "not frozen") that every test already assumed, and it moved the digest of every test under that conftest, so
no acceptance carried (carry.py, condition 3: the conftest chain unchanged). A record here lets the carry take that one
file's change for no change, on five conditions, each checked by the tool:

1. **The record names each file** with the sha256 of its content before and after the change, the fixture, and the
   train's commit that made the change (``train``): the file's ``before`` is its content at ``train``'s first parent,
   its ``after`` at ``train``.
2. **A machine check** (``machine_problems``): the file is a ``conftest.py``; after it, the named fixture is a top-level
   function decorated ``@pytest.fixture(autouse=True)``; the file with that fixture's block taken out (its decorators to
   its last line, and the blank lines right after it) is the same, byte for byte, before and after. So the after file
   minus the block is the before file (or the before file minus the same fixture's older block, when the change
   extended a fixture that was there): any second change, anywhere else in the file, voids the record.
3. **Only that file** (``substitute``): an entry carries by a record only when, of the files that changed since what
   was judged, exactly one is a recorded conftest whose judged hash is the record's ``before`` and whose current hash
   is its ``after``. Every other difference (the test, its own file, another conftest in its chain, a support module,
   the toolchain, the records) still stops the carry, by name, and so do two recorded conftests in one chain.
4. **The audit** replays its seeded tenth as before; a pick not red at its own assertion is ``carry --revert <sha>``,
   which reverts every carry made at that sha, and voids each record those carries used (``voided_at``): a voided
   record carries nothing again, so the train's entries go back to an evaluator's replay, condition (A).
5. **Reviewed:** a record counts only once a session other than its proposer (another root) reviewed it on a commit
   (``reviewed_by``, ``reviewed_at``), and only while its machine check passes.

A record is a JSON file, ``docs/feature-tests/support-changes/<id>.json``; ``cli.py``'s ``support-change`` proposes and
reviews one. ``check`` reads them the same way the carry does, every time.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import Any

from . import registry

RECORDS_DIR = 'docs/feature-tests/support-changes'
KEYS = ('id', 'train', 'files', 'reason', 'proposed_by', 'reviewed_by', 'reviewed_at', 'voided_at')
FILE_KEYS = ('path', 'before', 'after', 'fixture')
ID_RE = re.compile(r'[a-z0-9][a-z0-9-]{2,63}')
SHA256_RE = re.compile(r'[0-9a-f]{64}')
#: A carried record's key naming the support-change record it carried by.
CARRIED_SUPPORT_KEY = 'support'

Show = Callable[[str, str], 'str | None']   # (commit, path) -> the file's text there, None when absent


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8', errors='replace')).hexdigest()


def _root(session: object) -> str:
    return str(session or '').partition('/')[0]


# ---- the fixture block ----

def _autouse(dec: ast.expr) -> bool:
    """``@pytest.fixture(autouse=True)`` exactly."""
    return (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr == 'fixture'
            and isinstance(dec.func.value, ast.Name) and dec.func.value.id == 'pytest' and not dec.args
            and len(dec.keywords) == 1
            and dec.keywords[0].arg == 'autouse' and isinstance(dec.keywords[0].value, ast.Constant)
            and dec.keywords[0].value.value is True)


def _only_autouse(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Its one decorator is ``@pytest.fixture(autouse=True)``, no other argument (a scope, params, a name)."""
    return len(node.decorator_list) == 1 and _autouse(node.decorator_list[0])


def _top_function(tree: ast.Module, name: str) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name == name]
    return found[0] if len(found) == 1 else None


def _parsed_function(text: str, name: str) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    try:
        return _top_function(ast.parse(text), name)
    except SyntaxError:
        return None


def without_fixture(text: str, name: str) -> str | None:
    """``text`` with the top-level function ``name`` taken out: its decorators to its last line, and every blank line
    right after it (at the file's end, the blank lines right before it instead). ``text`` itself when no such function
    is there; None when it does not parse, or names it twice."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    if sum(isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.name == name for n in tree.body) > 1:
        return None
    node = _top_function(tree, name)
    if node is None:
        return text
    lines = text.splitlines(keepends=True)
    start = min([node.lineno, *(d.lineno for d in node.decorator_list)]) - 1
    end = node.end_lineno or node.lineno
    while end < len(lines) and not lines[end].strip():
        end += 1
    if end == len(lines):   # the file's last block: the blank lines before it were its own too
        while start > 0 and not lines[start - 1].strip():
            start -= 1
    return ''.join(lines[:start] + lines[end:])


def machine_problems(entry: dict[str, Any], before: str | None, after: str | None) -> list[str]:
    """Condition 2 for one file of a record: the texts given back its hashes, the fixture is an autouse fixture after
    the change, and the file minus that fixture's block is the same before and after, byte for byte."""
    path, name = str(entry.get('path')), str(entry.get('fixture'))
    if PurePosixPath(path).name != 'conftest.py':
        return [f'{path}: not a conftest.py (a record covers a conftest only)']
    if before is None or after is None:
        return [f'{path}: not in the train or its parent']
    out = []
    if sha256(before) != entry.get('before'):
        out.append(f"{path}: its content at the train's parent is not the record's before")
    if sha256(after) != entry.get('after'):
        out.append(f"{path}: its content at the train is not the record's after")
    if before == after:
        out.append(f'{path}: the train did not change it')
    node, old = _parsed_function(after, name), _parsed_function(before, name)
    if node is None or not _only_autouse(node):
        out.append(f'{path}: {name} is not one top-level @pytest.fixture(autouse=True) after the change')
    if old is not None and not _only_autouse(old):
        # extending a fixture in place, never turning another function into one
        out.append(f'{path}: {name} was there before and was not an autouse fixture')
    rest_before, rest_after = without_fixture(before, name), without_fixture(after, name)
    if rest_before is None or rest_after is None or rest_before != rest_after:
        out.append(f'{path}: the file minus the fixture {name} is not the same before and after (a second change)')
    return out


# ---- the records ----

def shape_problems(rec: object) -> list[str]:
    if not isinstance(rec, dict):
        return ['a support-change record is not an object']
    out = [f'missing {k!r}' for k in KEYS if k not in rec] + [f'unknown key {k!r}' for k in rec if k not in KEYS]
    if not ID_RE.fullmatch(str(rec.get('id', ''))):
        out.append(f"id {rec.get('id')!r} is not a lower-case slug")
    if not registry.is_sha(rec.get('train')):
        out.append(f"train {rec.get('train')!r} is not a commit sha")
    out += _files_problems(rec.get('files'))
    if not str(rec.get('reason') or '').strip():
        out.append('reason is empty')
    if not str(rec.get('proposed_by') or '').strip():
        out.append('proposed_by is empty')
    return out + _review_problems(rec)


def _files_problems(files: object) -> list[str]:
    if not (isinstance(files, list) and files):
        return ['files is not a non-empty list']
    out = []
    paths = [f.get('path') for f in files if isinstance(f, dict)]
    if len(set(paths)) != len(paths):
        out.append('a file is named twice')
    for f in files:
        if not (isinstance(f, dict) and set(f) == set(FILE_KEYS)):
            out.append(f'a file is not {{{", ".join(FILE_KEYS)}}}')
            continue
        out += [f"{f['path']}: {k} is not a sha256" for k in ('before', 'after') if not SHA256_RE.fullmatch(str(f[k]))]
    return out


def _review_problems(rec: dict[str, Any]) -> list[str]:
    out = []
    reviewed = rec.get('reviewed_by'), rec.get('reviewed_at')
    if (reviewed[0] is None) != (reviewed[1] is None):
        out.append('reviewed_by and reviewed_at are set together or not at all')
    if reviewed[0] is not None and _root(reviewed[0]) == _root(rec.get('proposed_by')):
        out.append('reviewed by its proposer: another session reviews a record')
    if reviewed[1] is not None and not registry.is_sha(reviewed[1]):
        out.append(f'reviewed_at {reviewed[1]!r} is not a commit sha')
    if rec.get('voided_at') is not None and not registry.is_sha(rec.get('voided_at')):
        out.append(f"voided_at {rec.get('voided_at')!r} is not a commit sha")
    return out


def record_path(rec_id: str) -> str:
    return f'{RECORDS_DIR}/{rec_id}.json'


def load(root: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Every record under ``RECORDS_DIR``, and the problems of the ones that cannot be read or are misshapen."""
    folder = root / RECORDS_DIR
    recs, problems = [], []
    for path in sorted(folder.glob('*.json')) if folder.is_dir() else []:
        rel = f'{RECORDS_DIR}/{path.name}'
        try:
            rec = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            problems.append(f'{rel}: cannot be read ({error})')
            continue
        shape = shape_problems(rec)
        if not shape and path.stem != rec['id']:
            shape = [f"its id {rec['id']!r} is not its file's name"]
        problems += [f'{rel}: {p}' for p in shape]
        if not shape:
            recs.append(rec)
    return recs, problems


def problems_of(rec: dict[str, Any], show: Show, parent: Callable[[str], str | None]) -> list[str]:
    """Why ``rec`` carries nothing now: not reviewed, voided, its train or its parent not here, or a file's machine
    check failing. Empty when it may be used."""
    out = []
    if rec.get('reviewed_by') is None:
        out.append('not reviewed yet')
    if rec.get('voided_at') is not None:
        out.append(f"voided at {rec['voided_at']} (an audit pick was not red at its own assertion)")
    first = parent(str(rec['train']))
    if first is None:
        out.append(f"its train {rec['train']} or its first parent is not here")
        return out
    for f in rec['files']:
        out += machine_problems(f, show(first, f['path']), show(str(rec['train']), f['path']))
    return out


def _changes(rec: dict[str, Any]) -> set[tuple[str, str, str]]:
    return {(f['path'], f['before'], f['after']) for f in rec['files']}


def voided_changes(recs: list[dict[str, Any]]) -> set[tuple[str, str, str]]:
    """Every (path, before, after) a voided record names: such a change never carries again, under any record."""
    return {c for rec in recs if rec.get('voided_at') is not None for c in _changes(rec)}


def usable(recs: list[dict[str, Any]], show: Show,
           parent: Callable[[str], str | None]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[str]]]:
    """The reviewed, unvoided records whose every file passes its machine check and names no change a voided
    record named, by the path of each file (``{path: [{id, before, after}]}``); and, by path, why each other record
    carries nothing, for the reasons of an entry it does not carry."""
    out: dict[str, list[dict[str, Any]]] = {}
    blocked: dict[str, list[str]] = {}
    voided = voided_changes(recs)
    for rec in recs:
        problems = problems_of(rec, show, parent)
        if rec.get('voided_at') is None and _changes(rec) & voided:
            problems.append('a voided record named the same change: it never carries again')
        for f in rec['files']:
            if problems:
                blocked.setdefault(f['path'], []).append(f"the support-change record {rec['id']} carries nothing "
                                                        f"({'; '.join(problems)})")
            else:
                out.setdefault(f['path'], []).append({'id': rec['id'], 'before': f['before'], 'after': f['after']})
    return out, blocked


def substitute(then: dict[str, str | None], now: dict[str, str | None], records: dict[str, list[dict[str, Any]]],
               blocked: dict[str, list[str]] | None = None) -> tuple[str | None, list[str]]:
    """Condition 3: of the files whose hash differs between what was judged (``then``) and the tree (``now``), the one
    a usable record covers from its ``before`` to its ``after``. Returns the record's id and, in ``now``, that file's
    hash put back to the judged one, so the carry's comparison takes it for unchanged; or None, with why, when no file
    or more than one is covered (a second recorded conftest in the chain stops it too)."""
    covered = []
    for rel, h in now.items():
        old = then.get(rel)
        if rel in then and old != h:
            covered += [(rel, r['id']) for r in records.get(rel, ()) if r['before'] == old and r['after'] == h]
    if not covered:   # a record that would have been asked: why it carries nothing
        return None, [why for rel, h in now.items() if rel in then and then.get(rel) != h
                      for why in (blocked or {}).get(rel, ())]
    if len(covered) > 1:
        names = ', '.join(sorted(f'{rel} ({rid})' for rel, rid in covered))
        return None, [f'more than one recorded support change in its evidence ({names}): a record carries one file']
    rel, rid = covered[0]
    now[rel] = then[rel]
    return rid, []
