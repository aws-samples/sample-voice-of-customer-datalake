"""Two rules of 7.226.00's refused-citations mark its tests left unpinned (voc-eval/134's breaks): the count is not part
of what a note is (two notes alike but for it are one note), and a stored count is read back only up to 1000.
"""
from __future__ import annotations

import pytest

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import from_json, reduce_package, to_json

TESTS = 'tests'
ASSERTS = Note('convention', TESTS, 'Tests use bare assert statements.', ('tests/test_ops.py:6',), 'asserts')


def _counted(refused: int) -> Note:
    return Note(ASSERTS.kind, ASSERTS.package, ASSERTS.claim, ASSERTS.citations, ASSERTS.subject, refused=refused)


def test_two_notes_alike_but_for_their_refused_count_are_one_note() -> None:
    assert _counted(1) == _counted(0)
    assert hash(_counted(1)) == hash(_counted(3))
    assert len({_counted(1), _counted(3), ASSERTS}) == 1


def test_the_same_note_found_again_with_another_count_is_merged_not_doubled() -> None:
    pack = reduce_package(TESTS, [_counted(1), _counted(3)])
    assert [(n.claim, n.refused) for n in pack.documents['convention']] == [(ASSERTS.claim, 3)]


@pytest.mark.parametrize(('stored', 'read'), [(1000, 1000), (1001, 0)], ids=['the-bound', 'one-past-it'])
def test_a_stored_count_is_read_back_up_to_one_thousand(stored: int, read: int) -> None:
    # (the numbers as written, not the constant: the bound itself is the rule pinned)
    data = to_json(reduce_package(TESTS, [ASSERTS]))
    data['documents']['convention'][0]['refused'] = stored
    assert from_json(data).documents['convention'][0].refused == read
