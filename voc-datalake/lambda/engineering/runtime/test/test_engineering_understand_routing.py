"""A run's end routes a note to the package it is about, and reports every note it drops (the fan-out fix, the Mac's
b- check of 7.218.00, run 01M8TR1E: the one mapper of `calculator` read tests/ too, its notes about tests/ were
labelled calculator (7.216.00's harness rule), and the package-prefix rule dropped them unreported).

A note whose path citations all lie in another package a mapper of the run recorded notes for goes to that package's
draft, relabelled; one about a package with no mapper is dropped as before, and each dropped note is logged by its
task, package, subject and reason (never its claim: repository text stays out of logs). A package the board added
for its pack and left empty says so.
"""
from __future__ import annotations

import json

import pytest

from engineering.board.test.table import TABLE
from engineering.flow.record import ADDED
from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_end import (
    CONN,
    RUN,
    World,
    _draft,
    _key,
    _meta,
    _notes,
    _run_pk,
    _task,
)
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)

CALC, TESTS = 'calculator', 'tests'
CALC_NOTE = Note('architecture', CALC, 'Operations live in ops.py.', ('calculator/ops.py:4',), 'module layout')
ABOUT_TESTS = Note('test-strategy', CALC, 'Each operation has a test of its own.', ('tests/test_ops.py:3',), 'test layout')
TESTS_NOTE = Note('test-strategy', TESTS, 'Tests run with pytest.', ('tests/conftest.py:1',), 'runner')


def _fan_out(world: World, packages: tuple[str, ...], added: tuple[str, ...] = ()) -> None:
    item = {'pk': _run_pk(RUN), 'sk': {'S': 'STEP#map#fan_out'}, 'kind': {'S': 'step_record'}, 'step': {'S': 'map'},
            'record': {'S': 'fan_out'}, 'by': {'S': 'coordinator-1'}, 'at': {'S': '2026-12-02T10:00:00+00:00'},
            'shards': {'L': [{'S': package} for package in packages]}}
    if added:
        item[ADDED] = {'S': json.dumps(list(added))}
    world.client.put_item(TableName=TABLE, Item=item)


def calculator_mapped(world: World, *notes: Note) -> None:
    """The run: calculator fanned out, its one mapper's ``notes`` recorded."""
    _meta(world)
    _fan_out(world, (CALC,))
    key = _key(CALC, 'mapper-1')
    _task(world, 't-1', CALC, (key,), agent='mapper-1')
    _notes(world, key, *notes)


def _claims(world: World, package: str) -> set[str]:
    versions = world.store().versions('default', CONN, package)
    if not versions:
        return set()
    pack = world.store().load('default', CONN, package, versions[-1].version).pack
    return {note.claim for notes in pack.documents.values() for note in notes}


def _calc_and_tests_mapped(world: World, added: tuple[str, ...] = ()) -> tuple[str, str]:
    """calculator and tests fanned out (``added``: the packages the board added for its pack), a mapper each, each
    task done: the two mappers' notes keys."""
    _meta(world)
    _fan_out(world, (CALC, TESTS), added=added)
    calc, tests = _key(CALC, 'mapper-1'), _key(TESTS, 'mapper-2')
    _task(world, 't-1', CALC, (calc,), agent='mapper-1')
    _task(world, 't-2', TESTS, (tests,), agent='mapper-2')
    return calc, tests


def _calculator_mapper_wrote_about_tests(world: World) -> None:
    """The b- check's run: calculator and tests fanned out, a mapper each; calculator's wrote a note about tests/."""
    calc, tests = _calc_and_tests_mapped(world)
    _notes(world, calc, CALC_NOTE, ABOUT_TESTS)
    _notes(world, tests, TESTS_NOTE)
    _draft(world)


def test_a_note_citing_only_another_mapped_package_reaches_that_packages_draft(world: World) -> None:
    _calculator_mapper_wrote_about_tests(world)
    assert (_claims(world, CALC), _claims(world, TESTS)) == ({CALC_NOTE.claim}, {TESTS_NOTE.claim, ABOUT_TESTS.claim})


def test_a_moved_notes_draft_names_the_mapper_that_wrote_it(world: World) -> None:
    # (D4, review round 1: the draft's author is its notes' writers, the moved note's among them)
    _calculator_mapper_wrote_about_tests(world)
    assert world.store().versions('default', CONN, TESTS)[-1].author == 'mapper-1,mapper-2'


@pytest.mark.parametrize(('outer', 'inner', 'cited'), [
    ('.', CALC, 'calculator/ops.py:4'), ('src', 'src/calc', 'src/calc/a.py:1')], ids=['the-root', 'a-parent'])
def test_a_note_of_a_package_citing_a_package_nested_in_it_stays_its_own(world: World, outer: str, inner: str,
                                                                          cited: str) -> None:
    # (review round 1: the root's notes, and a parent's, never move into a package nested in them, since every path
    # of the nested package is theirs too; only a note the package-prefix rule would drop moves)
    _meta(world)
    _fan_out(world, (outer, inner))
    own, nested = _key(outer, 'mapper-1'), _key(inner, 'mapper-2')
    _task(world, 't-1', outer, (own,), agent='mapper-1')
    _task(world, 't-2', inner, (nested,), agent='mapper-2')
    about_inner = Note('architecture', outer, 'The operations live in one module.', (cited,), 'layout')
    _notes(world, own, about_inner)
    _notes(world, nested, Note('convention', inner, 'Each function has a docstring.', (cited,), 'docstrings'))
    _draft(world)
    assert _claims(world, outer) == {about_inner.claim}
    assert about_inner.claim not in _claims(world, inner)


def test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped(world: World) -> None:
    # (round 2: the run's end has no layout, so docs/ may be a package of its own with no mapper: never the root's)
    _meta(world)
    _fan_out(world, ('.', CALC))
    root, calc = _key('.', 'mapper-1'), _key(CALC, 'mapper-2')
    _task(world, 't-1', '.', (root,), agent='mapper-1')
    _task(world, 't-2', CALC, (calc,), agent='mapper-2')
    about_docs = Note('convention', CALC, 'The docs are written in Markdown.', ('docs/a.md:1',), 'docs')
    _notes(world, root, Note('ci', '.', 'CI runs on each push.', ('.github/workflows/ci.yml:3',), 'ci'))
    _notes(world, calc, CALC_NOTE, about_docs)
    _draft(world)
    assert about_docs.claim not in _claims(world, '.') | _claims(world, CALC)


def test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason(
        world: World, caplog: pytest.LogCaptureFixture) -> None:
    _meta(world)
    _fan_out(world, (CALC,))
    calc = _key(CALC, 'mapper-1')
    _task(world, 't-1', CALC, (calc,), agent='mapper-1')
    _notes(world, calc, CALC_NOTE, ABOUT_TESTS)
    _draft(world)
    assert _claims(world, CALC) == {CALC_NOTE.claim}
    logged = [r for r in caplog.records if r.getMessage() == 'engineering pack: a note was dropped']
    assert [(r.__dict__['package'], r.__dict__['tasks'], r.__dict__['subject'], r.__dict__['reason']) for r in logged] \
        == [(CALC, ['t-1'], 'test layout', 'citation')]
    assert all(ABOUT_TESTS.claim not in r.getMessage() and ABOUT_TESTS.claim not in str(r.__dict__) for r in logged)


def test_a_package_the_board_added_for_its_pack_and_left_empty_is_logged_as_empty(
        world: World, caplog: pytest.LogCaptureFixture) -> None:
    calc, tests = _calc_and_tests_mapped(world, added=(TESTS,))
    _notes(world, calc, CALC_NOTE)
    _notes(world, tests)   # (its mapper found nothing: the package gone from the repository, say)
    _draft(world)
    empty = [r for r in caplog.records if 'left with no notes' in r.getMessage()]
    assert [(r.__dict__['package'], r.__dict__['added_for_its_pack']) for r in empty] == [(TESTS, True)]


def test_the_notes_of_history_pages_are_the_roots_draft_and_no_page_is_drafted_as_a_package(world: World) -> None:
    # (8.00.00, G248) A map by history fans out pages, history/<n>; their mappers write under the repository's root
    # (harness write_notes, outputs.shard_package), and the run's end reads them there, never as a package history/1.
    _meta(world)
    _fan_out(world, ('history/1', 'history/2'))
    first, second = _key('.', 'mapper-1', shard='h1'), _key('.', 'mapper-2', shard='h2')
    _task(world, 't-1', 'history/1', (first,), agent='mapper-1')
    _task(world, 't-2', 'history/2', (second,), agent='mapper-2')
    commits = Note('how-we-work', '.', 'Commit messages start with a type.', ('b1' * 20,), 'commit messages')
    size = Note('how-we-work', '.', 'A change touches one package.', ('c2' * 20,), 'change size')
    _notes(world, first, commits)
    _notes(world, second, size)
    _draft(world)
    assert _claims(world, '.') == {commits.claim, size.claim}
    assert world.store().versions('default', CONN, '.')[-1].author == 'mapper-1,mapper-2'
    assert (world.store().versions('default', CONN, 'history/1'),
            world.store().versions('default', CONN, 'history/2')) == ([], [])
