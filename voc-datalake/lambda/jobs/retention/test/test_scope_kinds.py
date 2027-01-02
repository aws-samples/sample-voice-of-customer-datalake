"""voc-retention gives each assistant conversation saved before 8.00.00 its ``scope_kind`` (decision #4;
jobs/retention/scope_kinds.py, a part of review_backfill.py's phase), on moto: from its partition alone, nothing else
of it written; trailing passes a day apart catch a writer older than the release, the walk done once one finds none;
the phase is never held up meanwhile."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest
from moto import mock_aws

from api.test.moto_helpers import conversations_table
from jobs.retention import review_backfill, scope_kinds
from shared.indexes import CONVERSATIONS_BY_SCOPE_KIND_INDEX
from shared.test.moto_tables import create_pk_sk_table

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
START: Final = datetime(2027, 1, 2, 4, 0, tzinfo=UTC)
OLD: Final = '2026-12-01T09:00:00+00:00'


@pytest.fixture
def tables() -> Iterator[dict[str, Any]]:
    with mock_aws():
        yield {'conversations': conversations_table('conversations'), 'aggregates': create_pk_sk_table('aggregates')}


def _put(tables, pk: str, sk: str = 'CONV#c1', kind: str | None = 'assistant', updated_at: str = OLD,
         **fields: Any) -> dict[str, str]:
    item = {'pk': pk, 'sk': sk, 'title': 'Pricing', 'messages_json': '[]', 'updated_at': updated_at, 'revision': 4,
            **({} if kind is None else {'kind': kind}), **fields}
    tables['conversations'].put_item(Item=item)
    return {'pk': pk, 'sk': sk}


def _row(tables, key: dict[str, str]) -> dict[str, Any]:
    return tables['conversations'].get_item(Key=key)['Item']


def _walk(tables, state: dict[str, Any], now: datetime) -> dict[str, Any]:
    """The part's pages to the end of one pass (or until it has nothing to do): the state row as the phase saves it."""
    while (moved := scope_kinds.page(tables['conversations'], state, now)) is not None:
        state = {**state, **moved}
        if state[scope_kinds.STATE_FIELD]['begun'] is None:
            return state
    return state


def test_the_first_pass_gives_each_old_assistant_conversation_its_scopes_kind_and_nothing_else(tables):
    mine, theirs = _put(tables, 'USER#sub-ada'), _put(tables, f'WS#{WS}#USER#sub-ed')
    chat = _put(tables, 'USER#sub-ada', 'CONV#c2', kind='chat')
    before = _row(tables, theirs)
    state = _walk(tables, {}, START)
    assert _row(tables, mine)['scope_kind'] == 'assistant'
    assert _row(tables, theirs) == {**before, 'scope_kind': f'WS#{WS}#assistant'}
    assert 'scope_kind' not in _row(tables, chat)
    # Not done yet: a trailing pass comes a day later.
    assert not scope_kinds.done(state)
    assert state[scope_kinds.STATE_FIELD] == {'after': START.isoformat(), 'begun': None, 'from': None, 'stamped': 0}


def test_a_conversation_saved_since_keeps_its_own(tables):
    key = _put(tables, f'WS#{WS}#USER#sub-ed', scope_kind=f'WS#{WS}#assistant')
    _walk(tables, {}, START)
    assert _row(tables, key)['scope_kind'] == f'WS#{WS}#assistant'


def test_the_trailing_passes_wait_a_day_catch_a_straggler_and_end_once_one_finds_none(tables):
    state = _walk(tables, {}, START)
    # Saved by a writer older than 8.00.00 just after the first pass began: no scope_kind.
    straggler = _put(tables, 'USER#sub-bo', updated_at=(START + timedelta(minutes=5)).isoformat())
    assert scope_kinds.page(tables['conversations'], state, START + timedelta(hours=23)) is None
    day = START + scope_kinds.TRAIL_WAIT
    state = _walk(tables, state, day)
    assert (_row(tables, straggler)['scope_kind'], scope_kinds.done(state)) == ('assistant', False)
    state = _walk(tables, state, day + scope_kinds.TRAIL_WAIT)
    assert state[scope_kinds.DONE_FIELD] == (day + scope_kinds.TRAIL_WAIT).isoformat()
    assert scope_kinds.page(tables['conversations'], state, day + 3 * scope_kinds.TRAIL_WAIT) is None


def test_a_trailing_pass_reads_only_what_was_updated_since_the_last_began(tables):
    state = _walk(tables, {}, START)
    # Older than the window: left as it is (the first pass read it; a row like it is another writer's).
    untouched = _put(tables, 'USER#sub-cy', updated_at=(START - timedelta(hours=1)).isoformat())
    _walk(tables, state, START + scope_kinds.TRAIL_WAIT)
    assert 'scope_kind' not in _row(tables, untouched)


def test_a_conversation_that_became_a_chat_record_is_not_stamped(tables):
    state = _walk(tables, {}, START)
    _put(tables, 'USER#sub-dee', kind='chat', updated_at=(START + timedelta(minutes=1)).isoformat())
    state = _walk(tables, state, START + scope_kinds.TRAIL_WAIT)
    # The trailing pass found nothing to stamp: done.
    assert scope_kinds.done(state)
    assert 'scope_kind' not in _row(tables, {'pk': 'USER#sub-dee', 'sk': 'CONV#c1'})


def test_the_new_index_lists_the_stamped_conversations_per_scope(tables):
    for pk in ('USER#sub-ada', f'WS#{WS}#USER#sub-ed', f'WS#{WS}#USER#sub-fa'):
        _put(tables, pk)
    _walk(tables, {}, START)

    def count(kind: str) -> int:
        return tables['conversations'].query(IndexName=CONVERSATIONS_BY_SCOPE_KIND_INDEX, Select='COUNT',
                                             KeyConditionExpression='scope_kind = :k',
                                             ExpressionAttributeValues={':k': kind})['Count']
    assert (count('assistant'), count(f'WS#{WS}#assistant')) == (1, 2)


@pytest.mark.parametrize('carried', [
    'x', {'after': 7, 'begun': None, 'stamped': 0}, {'after': 'not a time', 'begun': None, 'stamped': 0},
    {'after': '', 'begun': 'later', 'stamped': 0}, {'after': '', 'begun': None, 'stamped': -1},
    {'after': '', 'begun': None, 'stamped': True}])
def test_a_carried_state_that_is_not_one_is_refused(tables, carried):
    with pytest.raises(ValueError, match='scope kinds walk'):
        scope_kinds.page(tables['conversations'], {scope_kinds.STATE_FIELD: carried}, START)


def _run_phase(tables, now: datetime) -> dict[str, Any]:
    """The ``review_citations`` phase stepped to its end at ``now`` (at most 50 steps); its state row."""
    cursor: dict[str, Any] | None = review_backfill.start(lambda: now)
    for _ in range(50):
        cursor = review_backfill.step(tables, cursor, lambda: now)
        if cursor is None:
            return review_backfill.read_state(tables['aggregates'])
    raise AssertionError('the phase did not end')


def test_the_phase_walks_it_after_the_chat_kinds_and_is_never_held_up(tables):
    key = _put(tables, f'WS#{WS}#USER#sub-ed')
    # The phase ends on the first day though the walk waits for its trailing pass.
    state = _run_phase(tables, START)
    assert (_row(tables, key)['scope_kind'], scope_kinds.done(state)) == (f'WS#{WS}#assistant', False)
    assert scope_kinds.done(_run_phase(tables, START + scope_kinds.TRAIL_WAIT))
