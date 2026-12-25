"""The Understand flow's refresh marks what it kept and checks the kept citations against the refresh's files
(7.210.00): a file gone, or a line past its end, is marked in the draft's footnote; the version and commit a kept
document comes from are named."""
from __future__ import annotations

import json

import pytest

from engineering.knowledge import understand
from engineering.knowledge.shards import Budget, Entry
from engineering.knowledge.test.fixtures import SHA_A, SHA_B, SHA_C, rules
from engineering.knowledge.test.test_understand import (
    ADMIN,
    AGENT,
    CONN,
    LAYOUT,
    RUN,
    TEXTS,
    WEB,
    World,
    first_model,
    note,
    run,
    world,
)
from engineering.knowledge.understand import RunPlace, Sources, citation_check, understand_package
from engineering.quality_gate.test.gate_fakes import RecordedModel
from engineering.workspace.layout import knowledge_key

__all__ = ['world']   # (the fixture, taken from the flow's tests)

HOME, APP = 'packages/web/src/routes/home.ts', 'packages/web/src/app.ts'


def _history_only() -> RecordedModel:
    """A refresh that learns the history again and nothing from the files or the pull requests."""
    return RecordedModel({'mapper:files': [''], 'mapper:pull_requests': [''],
                          'mapper:history': [note('how-we-work', 'Commits are small.', SHA_C, subject='size')]})


def _refresh(world: World, texts: dict[str, str]) -> None:
    texts = {**texts, SHA_C: 'chore(web): split the session module'}
    sources = Sources(files=[Entry(p, len(texts[p])) for p in LAYOUT.files[WEB.path] if p in texts],
                      commits_newest_first=[Entry(SHA_C, 30), Entry(SHA_B, 30), Entry(SHA_A, 30)],
                      pull_requests=[Entry('12', 20)], read=texts.get)
    understand_package(
        place=RunPlace('default', RUN, 'mapper-0', SHA_C, 2), connection=CONN, package=WEB, packages=LAYOUT.packages,
        sources=sources, budget=Budget(), model=_history_only(), rules=rules(), workspace=world.workspace,
        store=world.store, mapped={}, max_shards=10, author=AGENT)


def _v1(world: World) -> None:
    done = run(world, first_model(), {}, max_shards=10)
    assert done.version is not None
    world.store.approve('default', CONN, WEB.path, done.version.version, ADMIN)


def _doc(world: World, kind: str) -> str:
    return world.workspace.read_text(knowledge_key('default', CONN, WEB.path, 2, f'{kind}.md')) or ''


def test_a_kept_citation_whose_file_is_gone_or_line_past_its_end_is_marked(world: World) -> None:
    _v1(world)
    texts = {path: text for path, text in TEXTS.items() if path != HOME}   # (home.ts deleted)
    texts[APP] = 'export const x = 1'   # (one line: line 2 is gone)
    _refresh(world, texts)
    pack = json.loads(world.workspace.read_text(knowledge_key('default', CONN, WEB.path, 2, 'pack.json')) or '')
    assert sorted(pack['stale']) == [f'{APP}:2', f'{HOME}:1']
    assert f"`{HOME}:1` (not found at this refresh's commit)" in _doc(world, 'architecture')
    assert f"`{APP}:2` (not found at this refresh's commit)" in _doc(world, 'convention')
    assert f'Kept from version 1 (built from commit `{SHA_B[:12]}`)' in _doc(world, 'architecture')


def test_kept_citations_the_refresh_still_holds_are_not_marked(world: World) -> None:
    _v1(world)
    _refresh(world, dict(TEXTS))
    pack = json.loads(world.workspace.read_text(knowledge_key('default', CONN, WEB.path, 2, 'pack.json')) or '')
    assert 'stale' not in pack
    assert set(pack['kept']) == {'architecture', 'convention', 'review-guide'}
    assert 'not found at' not in _doc(world, 'architecture')


def test_a_learned_again_document_shows_what_it_dropped(world: World) -> None:
    _v1(world)
    _refresh(world, dict(TEXTS))
    how = _doc(world, 'how-we-work')
    assert 'Commits are small.' in how
    dropped = how.split('## Dropped since version 1: not found again by this refresh', 1)
    assert len(dropped) == 2
    assert 'Commit messages follow a type(scope) prefix.' in dropped[1]


def _sources(texts: dict[str, str | None], reads: list[str]) -> Sources:
    def read(ref: str) -> str | None:
        reads.append(ref)
        return texts.get(ref)
    return Sources(files=[Entry(p, 1) for p in texts], commits_newest_first=[], pull_requests=[], read=read)


def test_the_check_knows_paths_and_lines_only_and_reads_each_file_once() -> None:
    reads: list[str] = []
    check = citation_check(_sources({APP: 'a\nb\n', HOME: None}, reads))
    assert [check(f'{APP}:2'), check(f'{APP}:3'), check(f'{APP}:1'), check('packages/web/gone.ts:1'),
            check(f'{HOME}:1'), check(SHA_A), check('https://github.com/lumen-fixtures/harbor/pull/7#discussion_r42')
            ] == [True, False, True, False, None, None, None]
    assert reads == [APP, HOME]


def test_the_check_reads_at_most_its_cap_of_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(understand, 'MAX_CHECKED_FILES', 2)
    reads: list[str] = []
    paths = [f'packages/web/f{n}.ts' for n in range(3)]
    check = understand.citation_check(_sources(dict.fromkeys(paths, 'x\n'), reads))
    assert [check(f'{p}:1') for p in paths] == [True, True, None]
    assert reads == paths[:2]


def test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers() -> None:
    reads: list[str] = []
    sources = _sources({APP: 'a\n'}, reads)
    check = citation_check(sources, WEB.path, [p.path for p in LAYOUT.packages])
    assert [check('packages/web/gone.ts:1'), check('services/billing/billing/invoice.py:1'), check(f'{APP}:0'),
            check(f'{APP}:²'), check(f'{APP}:1')] == [False, None, None, None, True]


def test_the_check_counts_lines_as_the_mapper_numbers_them() -> None:
    check = citation_check(_sources({APP: 'a\fb\u2028c\rd\n'}, []))
    assert [check(f'{APP}:1'), check(f'{APP}:2')] == [True, False]   # (one line: split at \\n only)


def test_the_check_never_reads_a_file_past_its_byte_bounds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(understand, 'MAX_CHECKED_FILE_BYTES', 10)
    monkeypatch.setattr(understand, 'MAX_CHECKED_BYTES', 15)
    reads: list[str] = []
    sizes = {APP: 11, HOME: 8, 'packages/web/b.ts': 8}
    sources = Sources(files=[Entry(p, n) for p, n in sizes.items()], commits_newest_first=[], pull_requests=[],
                      read=lambda ref: reads.append(ref) or 'x\n')
    check = understand.citation_check(sources)
    assert [check(f'{APP}:1'), check(f'{HOME}:1'), check('packages/web/b.ts:1')] == [None, True, None]
    assert reads == [HOME]   # (too big alone; then past the bytes in all)
