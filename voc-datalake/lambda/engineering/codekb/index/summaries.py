"""The KB's summaries, made by rule from its own rows: a file's, a module's, a package's and three overview sections.

The build runs as ``code`` with no network, so no model writes these: each is a sentence or two put together from what
the indexer already holds (counts, languages, the exported names with the most callers, the module's neighbours and
tests, the infrastructure and configuration files), built only from rows ``text.kb_text`` already masked. Each says
``machine_written`` where the reader answers it; ``overview.model`` stays empty, since no model wrote it. A
``secret_suspect`` file is never summarised (``files.py``): its row keeps no summary, and no summary names it.

The overview's ``business`` section is left out: what a repository is for is said in its own words (a README, the
knowledge pack's documents, approved by people), never guessed from its structure. Everything is bounded: a summary
holds at most ``MAX_SUMMARY_CHARS`` characters, a list in it at most ``MAX_NAMED`` names, a section
``MAX_SECTION_CHARS`` and ``MAX_CITATIONS`` paths. The same rows always give the same text (sorted, no clock), so two
builds of one commit stay one dump.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence

from engineering.codekb.index.write import Rows, Summaries

#: The longest summary of a file, a module or a package; the reader cuts at 1,500 (a file's at 200 in a module's list).
MAX_SUMMARY_CHARS = 600
#: The most names a list in a summary holds (exported symbols, neighbouring modules, languages).
MAX_NAMED = 5
MAX_SECTION_CHARS = 3_000
MAX_CITATIONS = 20
#: The kinds a file never gets a summary of (``files.py``'s: a file that looks like it holds a credential).
NEVER_SUMMARISED = frozenset({'secret_suspect'})
#: Infrastructure and configuration kinds the ``deployment`` section lists.
DEPLOYMENT_KINDS = ('infra', 'config')

# The positions of the rows' fields (write.py ``Rows``).
_FILE_ID, _FILE_PATH, _FILE_LANGUAGE, _FILE_KIND, _FILE_LINES, _FILE_PACKAGE, _FILE_MODULE = 0, 1, 3, 4, 6, 7, 8
_SYMBOL_ID, _SYMBOL_FILE, _SYMBOL_PARENT, _SYMBOL_KIND, _SYMBOL_NAME, _SYMBOL_EXPORTED = 0, 1, 2, 3, 4, 10
_CALL_CALLEE = 4
_TEST_FILE, _TEST_TARGET_FILE = 1, 3


def _cut(text: str, limit: int = MAX_SUMMARY_CHARS) -> str:
    return text if len(text) <= limit else f'{text[:limit - 1]}…'


def _hash(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _named(names: Iterable[str]) -> str:
    listed = list(names)
    shown = ', '.join(listed[:MAX_NAMED])
    return f'{shown} and {len(listed) - MAX_NAMED} more' if len(listed) > MAX_NAMED else shown


def _plural(count: int, word: str) -> str:
    return f'{count} {word}' if count == 1 else f'{count} {word}s'


def _languages(counts: Counter[str]) -> str:
    return _named(f'{language} ({n})' for language, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def _common_directory(paths: Sequence[str]) -> str:
    """The longest directory every path is under ('' for the repository's root)."""
    split = [path.split('/')[:-1] for path in paths]
    if not split:
        return ''
    common: list[str] = []
    for parts in zip(*split, strict=False):
        if len(set(parts)) != 1:
            break
        common.append(parts[0])
    return '/'.join(common)


class _Index:
    """The rows looked up by id once, for every summary."""

    def __init__(self, rows: Rows) -> None:
        self.files = {row[_FILE_ID]: row for row in rows.files}
        self.callers: Counter[int] = Counter(callee for call in rows.calls if (callee := call[_CALL_CALLEE]))
        self.defined: dict[int, list[tuple]] = defaultdict(list)
        for symbol in rows.symbols:
            if symbol[_SYMBOL_KIND] != 'module' and symbol[_SYMBOL_PARENT] is None:
                self.defined[symbol[_SYMBOL_FILE]].append(symbol)
        self.tested: dict[int, set[int]] = defaultdict(set)
        for test in rows.tests:
            target = test[_TEST_TARGET_FILE]
            if target is not None:
                self.tested[target].add(test[_TEST_FILE])
        self.module_keys = {module[0]: module[1] for module in rows.modules}
        self.out_edges: dict[int, list[tuple[float, int]]] = defaultdict(list)
        self.in_edges: dict[int, list[tuple[float, int]]] = defaultdict(list)
        for src, dst, weight in rows.module_edges:
            self.out_edges[src].append((weight, dst))
            self.in_edges[dst].append((weight, src))

    def exported(self, file_ids: Iterable[int]) -> list[str]:
        """The top-level exported names of these files, those with the most callers first."""
        found = [symbol for file_id in file_ids for symbol in self.defined.get(file_id, ())
                 if symbol[_SYMBOL_EXPORTED]]
        found.sort(key=lambda s: (-self.callers[s[_SYMBOL_ID]], s[_SYMBOL_NAME], s[_SYMBOL_ID]))
        names: list[str] = []
        for symbol in found:
            if symbol[_SYMBOL_NAME] not in names:
                names.append(symbol[_SYMBOL_NAME])
        return names

    def neighbours(self, edges: Mapping[int, list[tuple[float, int]]], module_id: int) -> list[str]:
        ranked = sorted(edges.get(module_id, ()), key=lambda edge: (-edge[0], self.module_keys.get(edge[1], '')))
        return [self.module_keys[other] for _weight, other in ranked if other in self.module_keys]


def _file_summary(row: tuple, index: _Index) -> str:
    language = row[_FILE_LANGUAGE] or 'unparsed'
    text = f'A {row[_FILE_KIND]} file ({language}, {_plural(row[_FILE_LINES] or 0, "line")})'
    names = index.exported([row[_FILE_ID]])
    if names:
        text += f' defining {_named(names)}'
    tests = len(index.tested.get(row[_FILE_ID], ()))
    if tests:
        text += f'; {_plural(tests, "test file")} exercise it'
    return _cut(f'{text}.')


def _module_summary(module: tuple, members: Sequence[tuple], index: _Index) -> tuple[str, str, str]:
    module_id, key, _files, lines, raw_paths = module
    paths = json.loads(raw_paths)
    title = _common_directory([row[_FILE_PATH] for row in members]) or (paths[0] if paths else key)
    languages = Counter(row[_FILE_LANGUAGE] for row in members if row[_FILE_LANGUAGE])
    kinds = Counter(row[_FILE_KIND] for row in members)
    text = f'{_plural(len(members), "file")}, {_plural(lines, "line")}'
    if languages:
        text += f' in {_languages(languages)}'
    names = index.exported(row[_FILE_ID] for row in members)
    if names:
        text += f'. Exports {_named(names)}'
    uses, used_by = index.neighbours(index.out_edges, module_id), index.neighbours(index.in_edges, module_id)
    if uses:
        text += f'. Uses {_named(uses)}'
    if used_by:
        text += f'. Used by {_named(used_by)}'
    tests = {test for row in members for test in index.tested.get(row[_FILE_ID], ())}
    text += f'. {_plural(len(tests), "test file")} exercise it.' if tests else '. No test is mapped to it.'
    details = json.dumps({'languages': dict(sorted(languages.items())), 'kinds': dict(sorted(kinds.items())),
                          'uses': uses[:MAX_NAMED], 'used_by': used_by[:MAX_NAMED]}, sort_keys=True)
    return _cut(title, 200), _cut(text), details


def _package_summary(package: tuple, members: Sequence[tuple], modules: int) -> str:
    _id, path, kinds, _owners = package
    languages = Counter(row[_FILE_LANGUAGE] for row in members if row[_FILE_LANGUAGE])
    where = 'The repository\'s root package' if path == '.' else f'{kinds or "A"} package {path}'
    lines = sum(row[_FILE_LINES] or 0 for row in members)
    text = f'{where}: {_plural(len(members), "file")}, {_plural(lines, "line")}, {_plural(modules, "module")}'
    if languages:
        text += f'; {_languages(languages)}'
    return _cut(f'{text}.')


def _section(text: str, citations: Sequence[str]) -> tuple[str, str]:
    return _cut(text, MAX_SECTION_CHARS), json.dumps(sorted(set(citations))[:MAX_CITATIONS])


def _overview(rows: Rows, visible: Sequence[tuple], index: _Index) -> list[tuple[str, str, str]]:
    languages = Counter(row[_FILE_LANGUAGE] for row in visible if row[_FILE_LANGUAGE])
    kinds = Counter(kind for package in rows.packages for kind in (package[2] or '').split(',') if kind)
    technology = f'{_plural(len(visible), "file")} listed'
    if languages:
        technology += f'; parsed languages: {_languages(languages)}'
    if kinds:
        technology += f'; package kinds: {_named(f"{k} ({n})" for k, n in sorted(kinds.items()))}'
    largest = sorted(rows.modules, key=lambda module: (-module[3], module[1]))[:MAX_NAMED]
    architecture = (f'{_plural(len(rows.modules), "module")} clustered from the import and call graph'
                    f' in {_plural(len(rows.packages), "package")}')
    if largest:
        architecture += '. The largest: ' + '; '.join(
            f'{module[1]} ({_plural(module[3], "line")}, uses {len(index.out_edges.get(module[0], ()))}, '
            f'used by {len(index.in_edges.get(module[0], ()))})' for module in largest)
    deployed = sorted(row[_FILE_PATH] for row in visible if row[_FILE_KIND] in DEPLOYMENT_KINDS)
    deployment = (f'{_plural(len(deployed), "infrastructure or configuration file")}: {_named(deployed)}'
                  if deployed else 'No infrastructure or configuration file is listed')
    first_paths = [paths[0] for paths in (json.loads(module[4]) for module in largest) if paths]
    return [('architecture', *_section(f'{architecture}.', first_paths)),
            ('deployment', *_section(f'{deployment}.', deployed)),
            ('technology', *_section(f'{technology}.', []))]


def summarise(rows: Rows) -> Summaries:
    """Every summary of ``rows``, by rule (see the module's docstring)."""
    index = _Index(rows)
    visible = [row for row in rows.files if row[_FILE_KIND] not in NEVER_SUMMARISED]
    made = Summaries()
    for row in visible:
        text = _file_summary(row, index)
        made.files[row[_FILE_ID]] = (text, _hash('file', text))
    by_module: dict[int, list[tuple]] = defaultdict(list)
    by_package: dict[int, list[tuple]] = defaultdict(list)
    for row in visible:
        if row[_FILE_MODULE] is not None:
            by_module[row[_FILE_MODULE]].append(row)
        if row[_FILE_PACKAGE] is not None:
            by_package[row[_FILE_PACKAGE]].append(row)
    for module in rows.modules:
        title, text, details = _module_summary(module, by_module.get(module[0], ()), index)
        made.modules[module[0]] = (title, text, details, _hash('module', title, text, details))
    for package in rows.packages:
        members = by_package.get(package[0], ())
        modules = len({row[_FILE_MODULE] for row in members if row[_FILE_MODULE] is not None})
        text = _package_summary(package, members, modules)
        made.packages[package[0]] = (text, _hash('package', text))
    made.overview = _overview(rows, visible, index)
    return made
