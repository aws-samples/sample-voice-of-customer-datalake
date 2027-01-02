"""voc-adoption-rollup's conversation counts (8.00.00, decision #4; jobs/adoption_rollup/conversation_counts.py), on
moto: once voc-retention's walk has marked every assistant conversation with its ``scope_kind``, each scope's months are
counted on its own partition of ``gsi2-by-scope-kind-updated-at``, never every scope's; before, and when the mark cannot
be read, on the kind index as before; the same figures either way."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.adoption_rollup.handler import HISTORY_MONTHS, handle_event
from jobs.adoption_rollup.test.test_adoption_rollup_job import ACME, BIRCH, _rollup, _written
from jobs.adoption_rollup.test.test_adoption_rollup_job import tables as tables  # the shared moto world (a fixture)
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX, CONVERSATIONS_BY_SCOPE_KIND_INDEX
from shared.review_citations import WALK_SCOPE_KINDS_DONE, WALK_STATE_KEY


def _mark_walk_done(tables: dict[str, Any]) -> None:
    tables['aggregates'].put_item(Item={**WALK_STATE_KEY, WALK_SCOPE_KINDS_DONE: '2027-01-03T04:00:00+00:00',
                                        'step_no': 9})


def _counted(tables: dict[str, Any]) -> dict[str, tuple[int, int]]:
    """Each scope's (November, October) assistant conversations, as written."""
    def month(item: dict[str, Any], name: str) -> int:
        return int(item['months'].get(name, {}).get('assistant_conversations', 0))

    return {pk: (month(item, '2026-11'), month(item, '2026-10'))
            for pk, item in _written(tables).items() if pk.endswith('ADOPTION#ROLLUP')}


def _queries(tables: dict[str, Any]) -> tuple[list[dict[str, Any]], Any]:
    calls: list[dict[str, Any]] = []
    real = tables['conversations'].query

    def query(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return real(**kwargs)

    return calls, patch.object(tables['conversations'], 'query', query)


def _partition_of(call: dict[str, Any]) -> str:
    """The partition a count Query's key condition names (``<key> = <partition> AND begins_with(…)``)."""
    equals, _begins = call['KeyConditionExpression'].get_expression()['values']
    return equals.get_expression()['values'][1]


EXPECTED = {'ADOPTION#ROLLUP': (1, 1), f'WS#{ACME}#ADOPTION#ROLLUP': (1, 0), f'WS#{BIRCH}#ADOPTION#ROLLUP': (1, 0)}


@pytest.mark.parametrize('walked', [True, False], ids=['per scope', 'kind index'])
def test_each_scope_counts_its_own_conversations_the_same_on_either_index(tables, walked):
    if walked:
        _mark_walk_done(tables)
    handle_event({}, _rollup(tables))
    assert _counted(tables) == EXPECTED


def test_once_the_walk_is_done_a_scope_reads_its_own_partition_alone(tables):
    _mark_walk_done(tables)
    calls, patched = _queries(tables)
    with patched:
        handle_event({}, _rollup(tables))
    assert {call['IndexName'] for call in calls} == {CONVERSATIONS_BY_SCOPE_KIND_INDEX}
    assert not any('FilterExpression' in call for call in calls)
    # One partition per scope: the deployment's, Acme's and Birch's, each month of the history once.
    partitions = [_partition_of(call) for call in calls]
    scopes = ('assistant', f'WS#{ACME}#assistant', f'WS#{BIRCH}#assistant')
    assert {scope: partitions.count(scope) for scope in scopes} == dict.fromkeys(scopes, HISTORY_MONTHS)
    assert len(partitions) == len(scopes) * HISTORY_MONTHS


def test_before_the_walk_is_done_the_kind_index_is_read_as_before(tables):
    calls, patched = _queries(tables)
    with patched:
        handle_event({}, _rollup(tables))
    assert {call['IndexName'] for call in calls} == {CONVERSATIONS_BY_KIND_INDEX}
    assert all('FilterExpression' in call for call in calls)


def test_the_per_scope_index_lists_only_a_conversation_that_carries_its_kind(tables):
    """What the walk is for: a conversation saved before 8.00.00 (no ``scope_kind``) is on the kind index only, so the
    rollup waits for the walk's mark before it counts on the new one."""
    tables['conversations'].put_item(Item={'pk': f'WS#{ACME}#USER#sub-old', 'sk': 'CONV#old', 'kind': 'assistant',
                                           'updated_at': '2026-11-09T10:00:00+00:00', 'message_count': 1})
    handle_event({}, _rollup(tables))
    assert _counted(tables)[f'WS#{ACME}#ADOPTION#ROLLUP'] == (2, 0)
    _mark_walk_done(tables)
    handle_event({}, _rollup(tables))
    assert _counted(tables)[f'WS#{ACME}#ADOPTION#ROLLUP'] == (1, 0)


def test_a_mark_aws_refuses_to_read_counts_on_the_kind_index(tables):
    _mark_walk_done(tables)
    refused = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'GetItem')
    calls, patched = _queries(tables)
    with patched, patch.object(tables['aggregates'], 'get_item', side_effect=refused):
        assert handle_event({}, _rollup(tables))['written'] == 3
    assert {call['IndexName'] for call in calls} == {CONVERSATIONS_BY_KIND_INDEX}
    assert _counted(tables) == EXPECTED
