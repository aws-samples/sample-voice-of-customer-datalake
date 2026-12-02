"""A run's dropped notes are logged once (the Mac's b- check of 7.225.00, run 01M8VPRD1GX92R7XHFJ2BFHS1M: the Stop's
ended path logged the run's four "a note was dropped" lines again, which the approval step had logged when it drafted
the packs). The run's end reads the notes again on its second call, finds the run drafted (``claim_run``) and drafts
nothing: it now says nothing of the notes either.
"""
from __future__ import annotations

import pytest

from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_end import RUN, World, _draft, _key, _meta, _notes, _task
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)
from engineering.runtime.test.test_engineering_understand_routing import _fan_out

CALC = 'calculator'
KEPT = Note('architecture', CALC, 'Operations live in ops.py.', ('calculator/ops.py:4',), 'module layout')
ABOUT_DOCS = Note('convention', CALC, 'The docs are written in Markdown.', ('docs/a.md:1',), 'docs')


class _FailingClaim:
    """A pack store whose claim of the run fails, as one written before its answer was lost would."""

    def __init__(self, store: object) -> None:
        self._store = store

    def __getattr__(self, name: str) -> object:
        return getattr(self._store, name)

    def claim_run(self, *_args: object, **_kwargs: object) -> bool:
        raise OSError('the answer to the claim was lost')


def _mapped(world: World, *notes: Note) -> None:
    """The run: calculator fanned out, its one mapper's ``notes`` recorded."""
    _meta(world)
    _fan_out(world, (CALC,))
    key = _key(CALC, 'mapper-1')
    _task(world, 't-1', CALC, (key,), agent='mapper-1')
    _notes(world, key, *notes)


def _said(caplog: pytest.LogCaptureFixture, message: str) -> list[str]:
    return [r.__dict__.get('subject', r.__dict__.get('package', '')) for r in caplog.records if r.getMessage() == message]


def test_a_run_drafted_already_logs_its_dropped_notes_no_second_time(world: World,
                                                                       caplog: pytest.LogCaptureFixture) -> None:
    _mapped(world, KEPT, ABOUT_DOCS)
    _draft(world)
    assert _said(caplog, 'engineering pack: a note was dropped') == ['docs']
    _draft(world, RUN)   # (the Stop's ended path, after the approval step drafted)
    assert _said(caplog, 'engineering pack: a note was dropped') == ['docs']


def test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped(world: World,
                                                                     caplog: pytest.LogCaptureFixture) -> None:
    # (nothing to draft, so no claim: each call says what it dropped and why the package is left out)
    _mapped(world, ABOUT_DOCS)
    _draft(world)
    assert _said(caplog, 'engineering pack: a note was dropped') == ['docs']
    assert _said(caplog, 'engineering pack: a package left with no notes is not drafted') == [CALC]


def test_a_claim_that_fails_still_says_what_was_dropped(world: World, caplog: pytest.LogCaptureFixture) -> None:
    # (round 1: a claim may be written before it fails; its notes said then, never lost to the next "drafted already")
    _mapped(world, KEPT, ABOUT_DOCS)
    _draft(world, RUN, _FailingClaim(world.store()))   # pyright: ignore[reportArgumentType]
    assert _said(caplog, 'engineering pack: a note was dropped') == ['docs']
