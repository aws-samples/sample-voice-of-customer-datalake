"""(8.00.00) A kept note whose mapper gave citations the run's end refuses is said, per package, with how many were
removed (``NoteBatch.citations_removed``): the claim stands on fewer than it was written with, never silently."""
from __future__ import annotations

import pytest

from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_end import World, _draft, _key, _meta, _notes, _task
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)
from engineering.runtime.test.test_engineering_understand_routing import _fan_out

CALC = 'calculator'
REMOVED = 'engineering pack: citations were removed from kept notes'
#: One citation under the package (kept) and one outside it (removed): the note stays, on one citation.
HALF_CITED = Note('architecture', CALC, 'Operations live in ops.py.', ('calculator/ops.py:4', 'docs/a.md:1'),
                  'module layout')
CITED = Note('convention', CALC, 'Errors are raised once.', ('calculator/ops.py:9',), 'errors')


def _mapped(world: World, *notes: Note) -> None:
    _meta(world)
    _fan_out(world, (CALC,))
    key = _key(CALC, 'mapper-1')
    _task(world, 't-1', CALC, (key,), agent='mapper-1')
    _notes(world, key, *notes)


def _removed(caplog: pytest.LogCaptureFixture) -> list[tuple[str, int]]:
    return [(r.__dict__['package'], r.__dict__['count']) for r in caplog.records if r.getMessage() == REMOVED]


def test_a_kept_note_that_lost_a_citation_is_said_with_the_count(world: World,
                                                                caplog: pytest.LogCaptureFixture) -> None:
    _mapped(world, HALF_CITED, CITED)
    _draft(world)
    assert _removed(caplog) == [(CALC, 1)]


def test_notes_kept_whole_say_nothing_of_citations(world: World, caplog: pytest.LogCaptureFixture) -> None:
    _mapped(world, CITED)
    _draft(world)
    assert _removed(caplog) == []
