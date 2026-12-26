"""One commit's KB: list, classify, parse (a process pool, bounded), resolve, map the tests, cluster, summarise, write.

``build(repo, out, source)`` reads only the checkout's tracked files and writes only ``out`` (through a temporary
file beside it, renamed at the end). The run coordinator's ``kb_build`` step runs it in its image as ``code`` through
the sandbox runner, with no network and no credentials (``/opt/voc/kb.py index``; ``runtime/harness/kb_tools.py``),
and ``unit`` checks the file (``query.open_kb``) before it is kept or read. Every loop is bounded by the listing or
by ``limits``; past ``seconds`` the files not reached are ``timeout`` and the KB is ``partial``. Nothing here raises
for one file's sake: a file that cannot be read or parsed is listed with its status. The parsers run in a pool of
worker processes (at least two), so a grammar that crashes or hangs on a file costs that file; ``workers=1`` parses
in this process, for tests only, without that guarantee.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from pathlib import Path

from engineering.codekb import languages, limits, schema
from engineering.codekb.index import cluster as clustering
from engineering.codekb.index import files as listing
from engineering.codekb.index import tests as test_links
from engineering.codekb.index.grammars import QUERIES, GrammarError, load, versions
from engineering.codekb.index.parse import Import, Parsed, parse
from engineering.codekb.index.resolve import CallResolver, Resolver
from engineering.codekb.index.summaries import summarise
from engineering.codekb.index.write import Rows, write
from engineering.knowledge import package_graph, workspaces

_CHUNK_FILES = 32


@dataclass(frozen=True)
class Source:
    """What the KB is of; written to its ``meta``."""
    connection: str
    branch: str
    commit: str
    built_at: int
    base_commit: str = ''


def bundle_digest() -> str:
    """sha256 of what decides the KB's rows besides the code: the schema, the binding's and grammars' versions and
    every query file. A change to it forces a full re-index."""
    digest = hashlib.sha256(schema.SCHEMA.encode())
    for package, version in sorted(versions().items()):
        digest.update(f'\n{package}=={version}'.encode())
    for query in sorted(QUERIES.rglob('*.scm')):
        digest.update(f'\n{query.relative_to(QUERIES).as_posix()}\n'.encode())
        digest.update(query.read_bytes())
    return digest.hexdigest()


def _parse_one(language: str, data: bytes) -> Parsed:
    try:
        return parse(load(language), data)
    except GrammarError:
        return Parsed('no_grammar')
    except Exception as error:   # anything else one file's parse raises is that file's error, never the build's
        return Parsed('error', detail=type(error).__name__)


def _parse_chunk(items: Sequence[tuple[str, str, bytes]]) -> list[Parsed]:
    """A worker's batch: (path, language, bytes) each, parsed in order."""
    return [_parse_one(language, data) for _path, language, data in items]


def _stop_workers(pool: concurrent.futures.ProcessPoolExecutor, before: set[int | None]) -> None:
    """The pool's queued work cancelled and its workers ended now (a worker stuck in a grammar would otherwise hold
    the build past its deadline: leaving the pool waits for every running chunk). Only the children this pool started
    (those not alive in ``before``) are killed, never a caller's own."""
    pool.shutdown(wait=False, cancel_futures=True)
    for child in multiprocessing.active_children():
        if child.pid not in before:
            child.kill()
    pool.shutdown(wait=True)


#: A worker's function: a batch of (path, language, bytes) to their parses (a module-level function: spawned).
Work = Callable[[Sequence[tuple[str, str, bytes]]], list[Parsed]]


def _pool_parse(chunks: list[list[tuple[str, str, bytes]]], workers: int, deadline: float,
                clock: Callable[[], float], results: dict[str, Parsed],
                work: Work = _parse_chunk) -> list[list[tuple[str, str, bytes]]]:
    """Parses ``chunks`` in a pool of ``workers`` until ``deadline``; answers the chunks a broken pool lost (a worker
    that died takes every chunk not yet finished with it, started or not)."""
    lost: list[list[tuple[str, str, bytes]]] = []
    before = {child.pid for child in multiprocessing.active_children()}
    pool = concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context('spawn'))
    try:
        futures = {pool.submit(work, chunk): chunk for chunk in chunks}
        done, _pending = concurrent.futures.wait(futures, timeout=max(0.0, deadline - clock()))
        for future in done:
            try:
                parsed_list = future.result()
            except BrokenProcessPool:
                lost.append(futures[future])
                continue
            for (path, _language, _data), parsed in zip(futures[future], parsed_list, strict=True):
                results[path] = parsed
    finally:
        _stop_workers(pool, before)
    return lost


#: Rounds of retrying a broken pool's lost chunks, halved each round: one file that kills its worker is alone after
#: about log2(_CHUNK_FILES) rounds; past this many, what is still lost is an error (workers that die whatever).
_RETRY_ROUNDS = 32


def _retry_singles(singles: list[list[tuple[str, str, bytes]]], workers: int, deadline: float,
                   clock: Callable[[], float], results: dict[str, Parsed], work: Work) -> None:
    """Single files lost: in pools of ``workers`` taking ``4 * workers`` files each (one file a task), so a crash
    loses at most the files in flight; each of those then gets a pool of its own, and is an ``error`` only when that
    one breaks too."""
    for start in range(0, len(singles), 4 * workers):
        if clock() > deadline:
            return
        group = singles[start:start + 4 * workers]
        again = _pool_parse(group, workers, deadline, clock, results, work) if len(group) > 1 else group
        for chunk in again:
            if clock() <= deadline and _pool_parse([chunk], 1, min(deadline, clock() + 5 * limits.PARSE_SECONDS),
                                                   clock, results, work):
                results[chunk[0][0]] = Parsed('error', detail='worker died')


def _retry_lost(lost: list[list[tuple[str, str, bytes]]], workers: int, deadline: float, clock: Callable[[], float],
                results: dict[str, Parsed], work: Work) -> None:
    """A broken pool's lost chunks again, in a fresh pool of ``workers``, each split in half, in path order: one bad
    file costs itself and a few rounds, never the build. Chunks down to one file go to ``_retry_singles``."""
    for _round in range(_RETRY_ROUNDS):
        if not lost or clock() > deadline:
            return
        lost = sorted(lost, key=lambda chunk: chunk[0][0])   # the futures' set order would vary between runs
        _retry_singles([chunk for chunk in lost if len(chunk) == 1], workers, deadline, clock, results, work)
        again = [half for chunk in lost if len(chunk) > 1 for half in (chunk[:len(chunk) // 2], chunk[len(chunk) // 2:])]
        lost = _pool_parse(again, workers, deadline, clock, results, work) if again else []
    for chunk in lost:
        for path, _language, _data in chunk:
            results[path] = Parsed('error', detail='workers die')


def _parse_all(tasks: list[tuple[str, str, bytes]], workers: int, deadline: float,
               clock: Callable[[], float], work: Work = _parse_chunk) -> dict[str, Parsed]:
    """Every task's parse that finished before ``deadline`` (the others are the caller's ``timeout``)."""
    chunks = [tasks[i:i + _CHUNK_FILES] for i in range(0, len(tasks), _CHUNK_FILES)]
    results: dict[str, Parsed] = {}
    if workers > 1:   # a pool that cannot start (OSError) is the caller's refusal, never an unguarded parse here
        lost = _pool_parse(chunks, workers, deadline, clock, results, work)
        _retry_lost(lost, workers, deadline, clock, results, work)
        return results
    for chunk in chunks:   # workers=1: tests only (no crash or hang guard)
        if clock() > deadline:
            break
        for (path, _language, _data), parsed in zip(chunk, work(chunk), strict=True):
            results[path] = parsed
    return results


def _manifests(read: Callable[[str, int], bytes | None], paths: list[str]) -> dict[str, str]:
    wanted = set(workspaces.manifest_paths(paths)) | {p for p in paths if p in {'tsconfig.json', 'jsconfig.json'}}
    texts = {}
    for path in sorted(wanted):
        data = read(path, workspaces.MAX_MANIFEST_BYTES + 1)
        if data is not None and len(data) <= workspaces.MAX_MANIFEST_BYTES:
            texts[path] = data.decode('utf-8', 'replace')
    return texts


def _listable(paths: list[str]) -> list[str]:
    """The paths ``workspaces`` accepts (a path git lists but the package detector refuses joins the root)."""
    kept = []
    for path in paths:
        try:
            workspaces.check_paths([path])
        except workspaces.ListingError:
            continue
        kept.append(path)
    return kept


@dataclass
class _Parsed:
    """The parse step's outcome: each file's status, the files parsed ok or partial, what was cut and skipped."""
    statuses: dict[str, str]
    good: dict[str, Parsed]
    skipped: Counter[str]
    partial: bool


def _capped(files: Sequence[listing.File], parsed: Mapping[str, Parsed], skipped: Counter[str]) -> _Parsed:
    """Each file's status from its parse, and the build-wide row caps: files past ``limits.MAX_SYMBOLS`` or
    ``limits.MAX_IMPORTS`` in all (in path order) keep their listing and lose their rows (``row_cap``)."""
    statuses: dict[str, str] = {}
    good: dict[str, Parsed] = {}
    symbols = imports = 0
    partial = False
    for f in files:
        if f.status != 'parse':
            statuses[f.path] = f.status
            partial = partial or f.status == 'timeout'   # not reached before the deadline, while listing
            continue
        result = parsed.get(f.path) or Parsed('timeout')
        statuses[f.path] = result.status
        if result.status in {'timeout', 'error', 'no_grammar'}:
            skipped[result.status] += 1
            partial = partial or result.status != 'no_grammar'
            continue
        if symbols + len(result.symbols) > limits.MAX_SYMBOLS or imports + len(result.imports) > limits.MAX_IMPORTS:
            statuses[f.path] = 'not_parsed'
            skipped['row_cap'] += 1
            partial = True
            continue
        symbols += len(result.symbols)
        imports += len(result.imports)
        good[f.path] = result
    return _Parsed(statuses, good, skipped, partial)


def _resolve(files: Sequence[listing.File], good: Mapping[str, Parsed], manifests: Mapping[str, str]
             ) -> tuple[dict[str, list[tuple[Import, str | None]]], dict[str, list[tuple]], bool]:
    """Each parsed file's imports with the file each resolves to, its calls resolved, and whether the call cap cut."""
    language_of = {f.path: f.language for f in files}
    resolver = Resolver({f.path: (f.language if f.path in good else None) for f in files}, manifests)
    imports: dict[str, list[tuple[Import, str | None]]] = {}
    for path in sorted(good):
        language = language_of[path] or ''
        tier1 = languages.BY_NAME[language].tier == 1
        imports[path] = [(item, resolver.resolve_import(path, language, item) if tier1 else None)
                         for item in good[path].imports]
    calls = CallResolver(good, imports)
    resolved: dict[str, list[tuple]] = {}
    count = 0
    cut = False
    for path in sorted(good):
        rows = []
        for call in good[path].calls:
            if count >= limits.MAX_CALLS:
                cut = True
                break
            answer = calls.resolve(path, call.caller, call.name)
            rows.append((call.caller, call.line, call.name, answer.callee, answer.resolution, answer.confidence))
            count += 1
        resolved[path] = rows
    return imports, resolved, cut


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def refused(source: Source, reason: str) -> dict:
    """The summary of a build that wrote nothing: ``reason`` says why (past a cap the KB cannot be cut to fit)."""
    return {'status': 'refused', 'reason': reason, 'schema': schema.SCHEMA, 'commit': source.commit}


def build(repo: Path, out: Path, source: Source, *, workers: int | None = None,
          seconds: float = limits.BUILD_SECONDS, clock: Callable[[], float] = time.monotonic,
          entries: list[listing.Entry] | None = None, marked: Mapping[str, set[str]] | None = None,
          work: Work = _parse_chunk) -> dict:
    """Builds the KB of the checkout at ``repo`` into ``out``; answers the build's summary (status ``built``,
    ``partial`` or ``refused``). ``work`` parses a worker's batch (a test's stand-in; always ``_parse_chunk``)."""
    started = clock()
    try:
        entries = listing.ls_files(repo) if entries is None else entries
    except listing.ListingError as error:
        return refused(source, str(error))
    paths = [entry.path for entry in entries]
    marked = listing.check_attrs(repo, paths) if marked is None else marked
    read = listing.reader(repo)
    files, sources, skipped = listing.classify(entries, marked, read, lambda: clock() > started + seconds)
    manifests = _manifests(read, _listable(paths))
    layout = workspaces.detect(_listable(paths), manifests)
    tasks = [(f.path, f.language, sources[f.path]) for f in files if f.status == 'parse' and f.language]
    count = workers if workers is not None else max(2, min(os.cpu_count() or 2, 32))   # always a pool by default
    try:
        parsed = _parse_all(tasks, count, started + seconds, clock, work)
    except OSError as error:   # no pool here (no /dev/shm, a process cap): refused, never parsed unguarded
        return refused(source, f'no worker pool: {type(error).__name__}')
    step = _capped(files, parsed, skipped)
    imports, calls, cut = _resolve(files, step.good, manifests)
    kinds = {f.path: f.kind for f in files}
    good = step.good
    links = test_links.link(
        [p for p in sorted(good) if kinds[p] == 'test'], kinds,
        {p: [(s.kind, s.name) for s in good[p].symbols] for p in good},
        {p: [r for _i, r in imports[p] if r] for p in good},
        {p: [(c[0], c[3][0], c[3][1]) for c in calls[p] if c[3]] for p in good})
    holder = {path: package for package, held in layout.files.items() for path in held}
    rows = _rows(files, step.statuses, good, imports, calls, links, _modules(files, good, imports, calls, links),
                 layout, holder)
    partial = step.partial or cut
    counts = {'files': len(files), 'parsed': len(good), 'symbols': len(rows.symbols), 'imports': len(rows.imports),
              'calls': len(rows.calls), 'tests': len(rows.tests), 'modules': len(rows.modules),
              'packages': len(rows.packages)}
    rows.meta.update({
        'schema': schema.SCHEMA, 'connection': source.connection, 'branch': source.branch, 'commit': source.commit,
        'base_commit': source.base_commit, 'built_at': str(source.built_at), 'bundle_digest': bundle_digest(),
        'caps': json.dumps({'files': limits.MAX_FILES, 'file_bytes': limits.MAX_FILE_BYTES,
                            'symbols': limits.MAX_SYMBOLS, 'calls': limits.MAX_CALLS,
                            'build_seconds': limits.BUILD_SECONDS}, sort_keys=True),
        'counts': json.dumps(counts, sort_keys=True), 'skipped': json.dumps(dict(sorted(step.skipped.items()))),
        'languages': json.dumps(dict(sorted(Counter(f.language for f in files if f.path in good).items()))),
        'partial': '1' if partial else '0',
        # (large repositories) the packages' declared dependencies on each other, from their manifests: the change
        # impact's second kind of edge beside the resolved imports (codekb/impact.py)
        'package_edges': json.dumps([[edge.src, edge.dst] for edge in package_graph.declared_edges(layout, manifests)],
                                    separators=(',', ':'))})
    # (KB-3) each file's, module's and package's summary and the overview, made by rule from the rows (no model)
    rows.summaries = summarise(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(out.name + '.building')
    temporary.unlink(missing_ok=True)
    write(temporary, rows)
    size = temporary.stat().st_size
    if size > limits.MAX_DB_BYTES:   # a file its own reader would refuse is never published
        temporary.unlink()
        return refused(source, f'the KB would be {size} bytes, over {limits.MAX_DB_BYTES}')
    os.replace(temporary, out)
    return {'status': 'partial' if partial else 'built', 'schema': schema.SCHEMA, 'commit': source.commit,
            'counts': counts, 'skipped': dict(sorted(step.skipped.items())), 'seconds': round(clock() - started, 1),
            'bytes': size, 'sha256': _sha256(out), 'bundle': rows.meta['bundle_digest']}


def _parent_dir(path: str) -> str:
    return path.rsplit('/', 1)[0] if '/' in path else ''


def _modules(files: Sequence[listing.File], good: Mapping[str, Parsed],
             imports: Mapping[str, Sequence[tuple[Import, str | None]]],
             calls: Mapping[str, Sequence[tuple]], links: Sequence[test_links.TestLink]
             ) -> tuple[list[clustering.Module], dict[str, str]]:
    """The modules of the code files, and every listed file's module key."""
    source_lines = {f.path: max(1, f.lines) for f in files if f.kind in test_links.CODE_KINDS and f.path in good}
    file_imports = {p: [r for _i, r in imports.get(p, ()) if r] for p in source_lines}
    call_pairs: Counter[tuple[str, str]] = Counter(
        (path, call[3][0]) for path in source_lines for call in calls.get(path, ()) if call[3] and call[3][0] != path)
    modules = clustering.cluster(source_lines, clustering.edges_for(sorted(source_lines), file_imports, call_pairs))
    owner = {path: module.key for module in modules for path in module.files}
    return modules, _place_others(files, owner, links)


def _place_others(files: Sequence[listing.File], owner: dict[str, str],
                  links: Sequence[test_links.TestLink]) -> dict[str, str]:
    """``owner`` (code file -> module key) with every other file placed: a test in the module its targets are most
    in, anything else in its nearest directory's (walking up), else in none."""
    by_dir: dict[str, str] = {}
    for path in sorted(owner):
        by_dir.setdefault(_parent_dir(path), owner[path])
    targets: dict[str, Counter[str]] = defaultdict(Counter)
    for link in links:
        if link.target_file in owner:
            targets[link.test_file][owner[link.target_file]] += 1
    placed = dict(owner)
    for f in files:
        if f.path in placed:
            continue
        if targets.get(f.path):
            placed[f.path] = min(targets[f.path].items(), key=lambda kv: (-kv[1], kv[0]))[0]
            continue
        directory = _parent_dir(f.path)
        for _level in range(directory.count('/') + 2):   # each level up, then the root
            if directory in by_dir:
                placed[f.path] = by_dir[directory]
                break
            directory = _parent_dir(directory)
    return placed


@dataclass
class _Ids:
    files: dict[str, int]
    modules: dict[str, int]
    owner: dict[str, str]
    symbols: dict[tuple[str, int | None], int]


def _rows(files: Sequence[listing.File], statuses: Mapping[str, str], good: Mapping[str, Parsed],
          imports: Mapping[str, Sequence[tuple[Import, str | None]]], calls: Mapping[str, Sequence[tuple]],
          links: Sequence[test_links.TestLink], modules: tuple[list[clustering.Module], dict[str, str]],
          layout: workspaces.Layout, holder: Mapping[str, str]) -> Rows:
    module_list, owner = modules
    rows = Rows()
    package_ids = {package.path: index for index, package in enumerate(layout.packages, 1)}
    rows.packages = [(index, package.path, ','.join(package.kinds), json.dumps(list(package.owners)))
                     for index, package in enumerate(layout.packages, 1)]
    ids = _Ids({f.path: index for index, f in enumerate(files, 1)},
               {module.key: index for index, module in enumerate(module_list, 1)}, owner, {})
    for f in files:
        module = owner.get(f.path)
        rows.files.append((ids.files[f.path], f.path, f.blob_sha, f.language, f.kind, f.bytes, f.lines,
                           package_ids.get(holder.get(f.path, workspaces.ROOT)),
                           ids.modules.get(module) if module else None, statuses[f.path]))
    counts = Counter(owner.get(f.path) for f in files)
    rows.modules = [(ids.modules[m.key], m.key, counts[m.key], m.lines, json.dumps(list(m.paths)))
                    for m in module_list]
    rows.symbols = _symbol_rows(files, good, ids)
    rows.imports = [(index, ids.files[path], item.line, item.target, ids.files.get(resolved) if resolved else None)
                    for index, (path, item, resolved) in enumerate(
                        ((p, i, r) for p in sorted(imports) for i, r in imports[p]), 1)]
    rows.calls, edges = _call_rows(calls, ids)
    for path in sorted(imports):
        for _item, resolved in imports[path]:
            _add_edge(edges, ids, path, resolved, 3)
    rows.module_edges = [(src, dst, float(weight)) for (src, dst), weight in sorted(edges.items())]
    rows.tests = [(ids.symbols.get((link.test_file, link.test_symbol)) if link.test_symbol is not None else None,
                   ids.files[link.test_file],
                   ids.symbols.get((link.target_file, link.target_symbol))
                   if link.target_file is not None and link.target_symbol is not None else None,
                   ids.files.get(link.target_file) if link.target_file else None, link.reason) for link in links]
    return rows


def _symbol_rows(files: Sequence[listing.File], good: Mapping[str, Parsed], ids: _Ids) -> list[tuple]:
    """Each parsed file's module symbol (its top level), then its definitions in source order."""
    rows: list[tuple] = []
    for f in files:
        result = good.get(f.path)
        if result is None:
            continue
        ids.symbols[(f.path, None)] = len(rows) + 1
        stem = f.path.rsplit('/', 1)[-1].split('.', 1)[0] or f.path
        rows.append((len(rows) + 1, ids.files[f.path], None, 'module', stem, f.path, 1, max(1, f.lines), '', '', 1,
                     hashlib.sha256(f.path.encode()).hexdigest()[:16], f.blob_sha[:16]))
        for index, symbol in enumerate(result.symbols):
            ids.symbols[(f.path, index)] = len(rows) + 1
            parent = ids.symbols.get((f.path, symbol.parent)) if symbol.parent is not None else None
            rows.append((len(rows) + 1, ids.files[f.path], parent, symbol.kind, symbol.name, symbol.qualname,
                         symbol.start_line, symbol.end_line, symbol.signature, symbol.doc, 1 if symbol.exported else 0,
                         symbol.sig_hash, symbol.body_hash))
    return rows


def _add_edge(edges: Counter[tuple[int, int]], ids: _Ids, source: str, target: str | None, weight: int) -> None:
    """A module edge from ``source``'s module to ``target``'s, when both have one and they differ."""
    if target is None:
        return
    left, right = ids.owner.get(source), ids.owner.get(target)
    if left and right and left != right:
        edges[(ids.modules[left], ids.modules[right])] += weight


def _call_rows(calls: Mapping[str, Sequence[tuple]], ids: _Ids) -> tuple[list[tuple], Counter[tuple[int, int]]]:
    rows: list[tuple] = []
    edges: Counter[tuple[int, int]] = Counter()
    for path in sorted(calls):
        for caller, line, name, callee, resolution, confidence in calls[path]:
            rows.append((len(rows) + 1, ids.symbols[(path, caller)], line, name,
                         ids.symbols.get(callee) if callee else None, resolution, round(confidence, 3)))
            _add_edge(edges, ids, path, callee[0] if callee else None, 1)
    return rows, edges
