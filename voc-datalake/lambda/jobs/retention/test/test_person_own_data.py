"""An erasure by email deletes the erased person's own assistant conversations and personal memories (8.00.00, W7b
item 5; jobs/retention/person_own_data.py), on moto: only an account whose email is verified and equals the address
(case aside); in the deployment's erasure every scope, in a workspace's own erasure that workspace only (D8); a
tombstone per row (no content, never the sub), the legal basis, the audit row and the counts; other people's rows and
the company memory are left."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from api.test.moto_helpers import conversations_table
from jobs.retention import handler, person_own_data
from jobs.retention.test.conftest import erasure_rows
from jobs.retention.test.test_board_ballots import ADDRESS, _account, _erase, pool  # noqa: F401  (fixture)
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import JOB_ID, WS, WS_TWO
from shared import review_citations
from shared.digests import sha256_hex
from shared.indexes import MEMORY_BY_STATUS_INDEX
from shared.retention import PERSON_CONVERSATIONS_COUNTER, PERSON_MEMORIES_COUNTER
from shared.test.moto_tables import create_table_with_gsi1

CONVERSATIONS: Final = 'test-conversations'
MEMORY: Final = 'test-memory'
OTHER: Final = '00000000-0000-4000-8000-0000000000ff'


@pytest.fixture
def own(aws, pool) -> Iterator[dict[str, Any]]:  # noqa: F811
    """voc-conversations and voc-memory, the handler pointed at them, and the workspaces the platform lists."""
    del pool
    # With their indexes, as core-stack.ts: every run of the deployment's scope walks them (review_backfill.py).
    tables = {'conversations': conversations_table(CONVERSATIONS),
              'memory': create_table_with_gsi1(None, MEMORY, MEMORY_BY_STATUS_INDEX)}
    _list_workspace(aws, WS, 'Alpha')
    _list_workspace(aws, WS_TWO, 'Beta')
    with patch.object(handler, 'CONVERSATIONS_TABLE', CONVERSATIONS), patch.object(handler, 'MEMORY_TABLE', MEMORY):
        yield tables


def _seed(own: dict[str, Any], sub: str) -> None:
    """``sub``'s conversations and personal memories in the deployment and both workspaces, its row in each
    workspace's list of owners; and another person's, and each scope's company memory."""
    for person in (sub, OTHER):
        for prefix in ('', f'WS#{WS}#', f'WS#{WS_TWO}#'):
            own['conversations'].put_item(Item={'pk': f'{prefix}USER#{person}', 'sk': 'CONV#c1',
                                                'messages_json': '[{"role": "user", "content": "hi"}]'})
            own['memory'].put_item(Item={'pk': f'{prefix}MEM#user#{person}', 'sk': 'MEM#mem_1', 'statement': 'Likes it'})
        for ws in (WS, WS_TWO):
            own['conversations'].put_item(Item={'pk': f'WS#{ws}#CONVERSANTS', 'sk': person, 'first_at': '2026-11-01'})
    for prefix in ('', f'WS#{WS}#', f'WS#{WS_TWO}#'):
        own['memory'].put_item(Item={'pk': f'{prefix}MEM#company', 'sk': 'MEM#mem_c', 'statement': 'Team fact'})


def _keys(table: Any) -> set[tuple[str, str]]:
    return {(row['pk'], row['sk']) for row in table.scan()['Items']}


def _owned(own: dict[str, Any], sub: str) -> set[tuple[str, str]]:
    return {key for name in ('conversations', 'memory') for key in _keys(own[name])
            if sub in key[0] or key[1] == sub}


class TestTheDeploymentsErasure:
    def test_it_deletes_the_persons_own_rows_in_every_scope_and_nobody_elses(self, aws, own, pool, worker_context):  # noqa: F811
        sub = _account(pool, ADDRESS)
        _seed(own, sub)
        others = _owned(own, OTHER)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _owned(own, sub) == set()
        assert _owned(own, OTHER) == others
        assert len([key for key in _keys(own['memory']) if key[0].endswith('MEM#company')]) == 3

    def test_each_row_has_a_tombstone_first_and_the_job_counts_them(self, aws, own, pool, worker_context):  # noqa: F811
        sub = _account(pool, ADDRESS)
        _seed(own, sub)
        _erase(aws, worker_context)
        stones = [row for source in ('conversations', 'memory') for row in aws['aggregates'].query(
            KeyConditionExpression=Key('pk').eq(f'AUDIT#tombstone#{source}'))['Items']]
        assert len(stones) == 6
        assert all(sub not in str(stone) and sha256_hex(sub) in stone['sk'] for stone in stones)
        assert {stone['legal_basis'] for stone in stones} == {erasure_rows(aws, JOB_ID)[0]['legal_basis']}
        job, audit = erasure_rows(aws, JOB_ID)
        assert [(row[PERSON_CONVERSATIONS_COUNTER], row[PERSON_MEMORIES_COUNTER]) for row in (job, audit)] == [
            (3, 3), (3, 3)]

    @pytest.mark.parametrize('typed', [ADDRESS.upper(), f'  {ADDRESS}  '])
    def test_the_address_matches_whatever_its_case(self, aws, own, pool, worker_context, typed):  # noqa: F811
        sub = _account(pool, ADDRESS)
        _seed(own, sub)
        _erase(aws, worker_context, value=typed)
        assert _owned(own, sub) == set()

    @pytest.mark.parametrize(('stored', 'verified'), [(ADDRESS, False), ('avery.reviewer@example.co', True),
                                                      ('x.avery.reviewer@example.com', True)])
    def test_an_unverified_or_partial_match_erases_nothing(self, aws, own, pool, worker_context, stored,  # noqa: F811
                                                            verified):
        sub = _account(pool, stored, verified=verified, username='avery')
        _seed(own, sub)
        before = _owned(own, sub)
        _erase(aws, worker_context)
        assert _owned(own, sub) == before


def test_a_workspaces_own_erasure_reaches_its_own_rows_only(aws, own, pool, worker_context):  # noqa: F811
    sub = _account(pool, ADDRESS)
    _seed(own, sub)
    assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'
    left = _owned(own, sub)
    assert {key for key in left if key[0].startswith(f'WS#{WS}#') or key[0] == f'WS#{WS}#CONVERSANTS'} == set()
    assert len(left) == 5  # the deployment's two rows, the other workspace's three
    assert workspace_job_row(aws)[PERSON_CONVERSATIONS_COUNTER] == 1


def test_a_carried_part_of_the_wrong_shape_fails_the_step():
    for carried in ({'person': 5, 'store': 0}, {'person': 0, 'store': 7}, {'person': True, 'store': 0}, 'x'):
        with pytest.raises(ValueError, match='own-data walk'):
            person_own_data.own_step({}, {}, None, carried, ['00000000-0000-4000-8000-000000000001'], lambda: None)


def test_the_walk_needs_one_of_its_tables():
    assert person_own_data.own_start({}) is None


def test_the_persons_own_rows_leave_the_citation_index(aws, own, pool, worker_context):  # noqa: F811
    """(W7b item 6) Their conversations' and memories' index rows go with them: no pointer to their sub is kept."""
    sub = _account(pool, ADDRESS)
    conversation = {'pk': f'USER#{sub}', 'sk': 'CONV#c7'}
    memory = {'pk': f'MEM#user#{sub}', 'sk': 'MEM#mem_7'}
    own['conversations'].put_item(Item={**conversation, 'kind': 'assistant', 'updated_at': '2026-11-01T00:00:00Z',
                                        'messages_json': '[{"role": "tool", "content": "{\\"feedback_id\\": \\"f7\\"}"}]'})
    own['memory'].put_item(Item={**memory, 'statement': 'Likes it', 'cited_feedback_ids': {'f7'}})
    review_citations.index(aws['aggregates'], review_citations.CONVERSATIONS, conversation, ['f7'], scope=None)
    review_citations.index(aws['aggregates'], review_citations.MEMORIES, memory, ['f7'], scope=None)

    _erase(aws, worker_context)

    assert [review_citations.citations(aws['aggregates'], family, 'f7', scope=None)
            for family in review_citations.FAMILIES] == [[], []]
