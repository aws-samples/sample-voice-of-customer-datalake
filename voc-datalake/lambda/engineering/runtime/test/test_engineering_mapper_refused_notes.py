"""A mapper whose notes were refused does not finish as if it wrote them (the Mac's b- check of 7.279.00, Understand run
01M90BEBZ3F18KJC03JMD7VVZN): the tests mapper cited ``/.github/workflows/test.yml`` with a leading slash, write_notes
refused every note, the mapper called finish 0 s later saying it "wrote 9 cited notes", and the run's end left the
package undrafted with only a log warning.

(a) a mapper's finish is refused while its last write_notes was refused and nothing was written since, quoting why;
(b) one leading ``/`` on a cited path is read as checkout-relative, before the checkout's check;
(c) a fanned-out package no mapper wrote notes for is named on the run's page beside its approval.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from engineering.board.test.table import TABLE
from engineering.run_overview import waiting_detail
from engineering.runtime.test.run_waiting import mark_waiting
from engineering.runtime.test.test_engineering_citations import _mapper, _write
from engineering.runtime.test.test_engineering_understand_end import (
    API,
    RUN,
    WEB,
    WEB_NOTE,
    World,
    _fan_out,
    _key,
    _meta,
    _notes,
    _task,
    world,
)

__all__ = ['world']   # (the fixture, taken from the end's tests)

ZERO = {'kind': 'convention', 'subject': 'divide by zero', 'claim': 'divide() raises ZeroDivisionError when b is 0.',
        'citations': ['calculator/ops.py:18-19']}


def _finish(w: Any) -> Any:
    return w.session.tools.call('finish', {'summary': 'wrote 9 cited notes'})


def test_a_mapper_may_not_finish_while_its_last_write_notes_was_refused(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert _write(w, {**ZERO, 'citations': ['calculator/ops.py:999']}).error
    answer = _finish(w)
    assert answer.error
    assert 'write_notes was refused' in answer.text
    assert 'calculator/ops.py:999' in answer.text   # (why, quoted: what to fix)
    assert w.board.moves == []
    assert not w.session.context.finished


def test_a_mapper_finishes_once_a_write_notes_wrote(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert _write(w, {**ZERO, 'citations': ['calculator/ops.py:999']}).error
    assert not _write(w, ZERO).error
    assert not _finish(w).error
    assert [move[2] for move in w.board.moves] == ['done']


def test_a_mapper_that_wrote_then_had_a_write_refused_may_not_finish(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert not _write(w, ZERO).error
    w2 = w.session.tools.call('write_notes', {'package': 'calculator', 'shard': 'files-2',
                                              'notes': [{**ZERO, 'subject': ''}]})
    assert w2.error
    answer = _finish(w)
    assert answer.error
    assert 'write_notes was refused' in answer.text


def test_a_leading_slash_is_read_as_checkout_relative(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    answer = _write(w, {**ZERO, 'citations': ['/calculator/ops.py:18-19']})
    assert not answer.error, answer.text
    [line] = w.store.objects[json.loads(answer.text)['key']].decode().splitlines()
    assert json.loads(line)['citations'] == ['calculator/ops.py:18-19']


def test_two_leading_slashes_are_still_refused(tmp_path: Path) -> None:
    w = _mapper(tmp_path)
    assert _write(w, {**ZERO, 'citations': ['//calculator/ops.py:18-19']}).error


def _meta_row(w: World) -> dict[str, Any]:
    return w.client.get_item(TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{RUN}'},
                                                   'sk': {'S': 'META'}})['Item']


def _api_unmapped(w: World) -> None:
    """The run waits at its approval step; it fanned out web and api, and only web's mapper wrote notes."""
    _meta(w)
    _fan_out(w, (WEB, API))
    web = _key(WEB, 'mapper-1')
    _task(w, 't-1', WEB, (web,), agent='mapper-1')
    _task(w, 't-2', API, (), agent='mapper-2')
    _notes(w, web, WEB_NOTE)
    mark_waiting(w.client, TABLE, RUN)


def _draft(w: World) -> Any:
    from engineering.runtime.understand_end import draft_pack
    return draft_pack(RUN, client=w.client, table=TABLE, workspace=w.workspace, store=w.store(), at_approval=True)


def test_an_undrafted_package_is_named_on_the_runs_page_beside_its_approval(world: World) -> None:
    _api_unmapped(world)
    _draft(world)
    shown = waiting_detail(_meta_row(world))
    assert shown is not None
    assert f'Not drafted: {API}' in shown
    assert WEB not in shown


def test_a_run_whose_every_package_has_notes_is_not_marked(world: World) -> None:
    _meta(world)
    _fan_out(world, (WEB,))
    web = _key(WEB, 'mapper-1')
    _task(world, 't-1', WEB, (web,), agent='mapper-1')
    _notes(world, web, WEB_NOTE)
    mark_waiting(world.client, TABLE, RUN)
    _draft(world)
    assert 'needs_human_detail' not in _meta_row(world)


def test_the_page_names_them_once_when_the_draft_is_handed_on_twice(world: World) -> None:
    _api_unmapped(world)
    _draft(world)
    _draft(world)
    assert _meta_row(world)['needs_human_detail']['S'].count('Not drafted') == 1


def test_a_run_no_longer_waiting_there_is_not_marked(world: World) -> None:
    from engineering.runtime.understand_end import say_undrafted
    _api_unmapped(world)
    waiting = _meta_row(world)
    _meta(world, status='active')   # (a Resume after the draft read the run)
    say_undrafted(world.client, TABLE, RUN, waiting, [API])
    assert 'needs_human_detail' not in _meta_row(world)


def test_an_ended_runs_end_names_nothing_and_logs_no_failure(world: World, caplog: pytest.LogCaptureFixture) -> None:
    from engineering.runtime.understand_end import draft_pack
    _api_unmapped(world)
    _meta(world, status='done')   # (the run ended: its page shows no reason at a person)
    draft_pack(RUN, client=world.client, table=TABLE, workspace=world.workspace, store=world.store())
    assert 'needs_human_detail' not in _meta_row(world)
    # (no write tried at all: neither failed nor beaten by a move of the run)
    assert not [r for r in caplog.records if 'undrafted packages' in r.getMessage()]


def test_the_detail_names_ten_and_how_many_more_within_its_bound() -> None:
    from engineering.runtime.understand_end import MAX_DETAIL, undrafted_detail
    detail = undrafted_detail('Waiting for your approval.', [f'packages/p{n}' for n in range(12)])
    assert detail.startswith('Waiting for your approval. Not drafted: packages/p0, ')
    assert 'packages/p9 and 2 more' in detail
    assert 'packages/p10' not in detail
    assert len(detail) <= MAX_DETAIL


# (review round 1)


def test_a_write_refused_for_what_no_retry_fixes_does_not_hold_the_finish(tmp_path: Path) -> None:
    # (the same shard written again: its notes stand; a model cannot fix it by re-citing)
    w = _mapper(tmp_path)
    assert not _write(w, ZERO).error
    assert _write(w, ZERO).error
    assert not _finish(w).error


def test_an_absolute_path_the_checkout_does_not_hold_is_refused_as_before(tmp_path: Path) -> None:
    # (only a path the checkout holds is read as its own; any other is told to be relative, as before)
    w = _mapper(tmp_path)
    answer = _write(w, {**ZERO, 'citations': ['/etc/passwd:1']})
    assert answer.error
    assert 'note 1: /etc/passwd:1: name the path as the checkout does' in answer.text


def test_a_detail_written_meanwhile_is_never_overwritten(world: World, caplog: pytest.LogCaptureFixture) -> None:
    from engineering.runtime.understand_end import say_undrafted
    _api_unmapped(world)
    read = _meta_row(world)
    # (a Resume, then a new wait at the same step with a reason of its own, after the draft read the run)
    world.client.update_item(TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{RUN}'}, 'sk': {'S': 'META'}},
                             UpdateExpression='SET needs_human_detail = :d',
                             ExpressionAttributeValues={':d': {'S': 'The checkout failed at step 2.'}})
    say_undrafted(world.client, TABLE, RUN, read, [API])
    assert _meta_row(world)['needs_human_detail']['S'] == 'The checkout failed at step 2.'
    assert not [r for r in caplog.records if r.levelname == 'ERROR']


def test_a_long_reason_is_shortened_so_the_sentence_stays_whole() -> None:
    from engineering.runtime.understand_end import MAX_DETAIL, undrafted_detail
    detail = undrafted_detail('x' * 490, [API])
    assert len(detail) <= MAX_DETAIL
    assert detail.endswith('Approve what was drafted, or run Understand again.')
    assert f'Not drafted: {API}:' in detail
    assert '…' in detail


@pytest.mark.parametrize('spare', [1, 2])
def test_a_sentence_that_leaves_no_room_for_the_reason_is_said_alone(spare: int) -> None:
    """(8.00.00 fix: engineering-15) A sentence one character short of the bound left ``room`` at 0, and
    ``before[:room - 1]`` kept all of ``before`` but its last character: the detail ran past ``MAX_DETAIL``."""
    from engineering.runtime.understand_end import MAX_DETAIL, undrafted_detail
    base = len(undrafted_detail('', ['p'])) - 1
    name = 'p' * (MAX_DETAIL - spare - base)
    said = undrafted_detail('', [name])
    assert len(said) == MAX_DETAIL - spare
    assert undrafted_detail('x' * 100, [name]) == said
