"""A claim the run's end kept with fewer citations than its mapper gave is marked for the approver, never published
as if its evidence were whole (the Mac's b- check of 7.223.00, run 01M8V6RF: *tested operations* cited
tests/test_ops.py :3, :6-7, :10-11, :14-15 and :18-20, and *import of code under test* :3 and pyproject.toml:2; both
reached tests v6 citing only :3, the import line, with nothing to say the rest were refused).

The mark is the approver's (the review render, ``pack.json``), never the agents' read, and only this refresh's: a
claim a later refresh keeps from an approved version carries none.
"""
from __future__ import annotations

import pytest

from engineering.knowledge.notes import MAX_CITATIONS, CitationRules, Note, parse_notes
from engineering.knowledge.reduce import MAX_REFUSED, from_json, reduce_package, render, to_json
from engineering.knowledge.test.fixtures import note_line
from engineering.runtime.test.test_engineering_understand_end import CONN, World, _draft, _key, _meta, _notes, _task
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)
from engineering.runtime.test.test_engineering_understand_routing import _fan_out

TESTS = 'tests'
# (a citation of a folder no mapper covers is refused whatever the citation shape rules: the thinned case that stays)
TESTED = Note('test-strategy', TESTS, 'Each operation has a test of its own.',
              ('tests/test_ops.py:3', 'docs/testing.md:4', 'docs/testing.md:9'), 'tested operations')
WHOLE = Note('convention', TESTS, 'Tests use bare assert statements.', ('tests/test_ops.py:6',), 'asserts')
MARK = '_(its other citations were refused: 2)_'


def _tests_pack(world: World, *notes: Note):
    _meta(world)
    _fan_out(world, (TESTS,))
    key = _key(TESTS, 'mapper-1')
    _task(world, 't-1', TESTS, (key,), agent='mapper-1')
    _notes(world, key, *notes)
    _draft(world)
    versions = world.store().versions('default', CONN, TESTS)
    return world.store().load('default', CONN, TESTS, versions[-1].version).pack


def test_the_b_checks_thinned_claim_is_marked_for_the_approver(world: World) -> None:
    pack = _tests_pack(world, TESTED, WHOLE)
    shown = render(pack, 'test-strategy')
    assert f'Each operation has a test of its own.[^1] {MARK}' in shown
    assert 'refused' not in render(pack, 'convention')


def test_the_agents_read_carries_no_mark(world: World) -> None:
    pack = _tests_pack(world, TESTED)
    assert 'refused' not in render(pack, 'test-strategy', review=False)


def test_a_claim_with_every_citation_kept_is_not_marked() -> None:
    rules = CitationRules('github', 'https://github.com/example/app')
    line = note_line(TESTED).replace('docs/testing.md:4', 'tests/test_ops.py:4').replace('docs/testing.md:9',
                                                                                        'tests/test_ops.py:9')
    (note,) = parse_notes(line, TESTS, rules, {TESTS}).notes
    assert note.refused == 0


def test_the_mark_is_counted_once_per_refused_citation() -> None:
    rules = CitationRules('github', 'https://github.com/example/app', paths=frozenset({'tests/test_ops.py'}))
    line = note_line(TESTED).replace('"docs/testing.md:9"', '"docs/testing.md:9", "docs/testing.md:9"')
    (note,) = parse_notes(line, TESTS, rules, {TESTS}).notes
    assert (note.citations, note.refused) == (('tests/test_ops.py:3',), 2)


def test_the_mark_is_kept_in_the_drafts_pack_json_and_only_when_there_is_one() -> None:
    marked = Note('convention', TESTS, 'Tests use bare assert statements.', ('tests/test_ops.py:6',), 'asserts',
                  refused=1)
    pack = reduce_package(TESTS, [marked])
    data = to_json(pack)
    assert data['documents']['convention'][0]['refused'] == 1
    assert from_json(data).documents['convention'][0].refused == 1
    assert 'refused' not in str(to_json(reduce_package(TESTS, [WHOLE])))


def test_a_claim_kept_from_an_approved_version_carries_no_mark() -> None:
    marked = Note('convention', TESTS, 'Tests use bare assert statements.', ('tests/test_ops.py:6',), 'asserts',
                  refused=1)
    approved = reduce_package(TESTS, [marked])
    refreshed = reduce_package(TESTS, [Note('ci', TESTS, 'CI runs pytest.', ('tests/test_ops.py:1',), 'ci')], approved)
    assert [n.refused for n in refreshed.documents['convention']] == [0]


def test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations() -> None:
    # (two mappers, or one twice: the merged claim holds both's citations, and still says some were refused)
    thinned = Note('convention', TESTS, 'Tests use bare assert statements.', ('tests/test_ops.py:6',), 'asserts',
                   refused=2)
    for order in ([WHOLE, thinned], [thinned, WHOLE]):
        pack = reduce_package(TESTS, order)
        assert [n.refused for n in pack.documents['convention']] == [2]


def test_citations_the_cap_leaves_out_are_not_refused() -> None:
    rules = CitationRules('github', 'https://github.com/example/app')
    many = Note('convention', TESTS, 'Every operation is tested.',
                tuple(f'tests/test_ops.py:{n}' for n in range(1, MAX_CITATIONS + 3)), 'coverage')
    (note,) = parse_notes(note_line(many), TESTS, rules, {TESTS}).notes
    assert (len(note.citations), note.refused) == (MAX_CITATIONS, 0)


@pytest.mark.parametrize('stored', [True, -1, 0, MAX_REFUSED + 1, 10**9, '2', 2.0],
                         ids=['true', 'negative', 'zero', 'past-the-bound', 'huge', 'text', 'a-float'])
def test_a_stored_mark_off_its_shape_reads_as_none(stored: object) -> None:
    data = to_json(reduce_package(TESTS, [WHOLE]))
    data['documents']['convention'][0]['refused'] = stored
    assert from_json(data).documents['convention'][0].refused == 0


def test_a_stored_mark_at_its_bound_is_read() -> None:
    data = to_json(reduce_package(TESTS, [WHOLE]))
    data['documents']['convention'][0]['refused'] = MAX_REFUSED
    assert from_json(data).documents['convention'][0].refused == MAX_REFUSED


def test_a_claim_the_refresh_finds_again_carries_the_refreshs_mark() -> None:
    # (the refresh's claim is the one drafted, with the citations it kept: its mark is this refresh's)
    approved = reduce_package(TESTS, [WHOLE])
    again = Note('convention', TESTS, WHOLE.claim, ('tests/test_ops.py:7',), WHOLE.subject, refused=1)
    refreshed = reduce_package(TESTS, [again], approved)
    assert [n.refused for n in refreshed.documents['convention']] == [1]


def test_a_persons_edit_the_refresh_finds_again_carries_no_mark() -> None:
    edited = Note('convention', TESTS, WHOLE.claim, WHOLE.citations, WHOLE.subject, author='user-1')
    approved = reduce_package(TESTS, [], None)
    approved = type(approved)(TESTS, {'convention': (edited,)})
    again = Note('convention', TESTS, WHOLE.claim, ('tests/test_ops.py:7',), WHOLE.subject, refused=1)
    refreshed = reduce_package(TESTS, [again], approved)
    assert [(n.author, n.refused) for n in refreshed.documents['convention']] == [('user-1', 0)]
