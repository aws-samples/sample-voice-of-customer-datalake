"""The asks in a workspace (7.454.00, working; the Mac's 19:43 blocker families, participant_asks A1a): an ask, its
recipients and their mirrors in the workspace's own partitions and its listing the workspace's (the send counts stay
the deployment's: one sending account), every call through the participants' layer; each ask's partition listed in the workspace's index before its first row
(so the hard delete reaches it); a workspace person's asks erased like the deployment's. The tokens are not per
workspace yet: a person holding one is still refused (A1b). Against moto (voc-participants with its gsi1)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from shared import participants_asks, participants_store
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_asks import (
    RCPT_CANCELLED,
    RCPT_QUEUED,
    asks_of_person,
    bump_count,
    cancel_ask,
    cancel_queued,
    create_ask,
    delete_ask,
    finish_ask,
    get_ask,
    list_asks,
    live_response,
    mark_responded,
    recipient_rows,
    send_state,
)
from shared.participants_erasure import erase_person
from shared.participants_keys import (
    ask_partition,
    asks_index_pk,
    indexed_partitions,
    participants_index_pk,
    person_key,
)
from shared.participants_store import create_person
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
ASK_ID = 'ask_0123456789abcdef'
PEOPLE = ['per_0000000000000001', 'per_0000000000000002', 'per_0000000000000003']
ACTOR = {'sub': 'sub-admin', 'role': 'admin'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        made = create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), 'test-participants',
                                      PARTICIPANTS_LISTING_INDEX)
        original = participants_asks.new_id
        participants_asks.new_id = lambda _prefix: ASK_ID   # every new ask the same id in each scope
        try:
            yield made
        finally:
            participants_asks.new_id = original


def _keys(table: Any) -> set[tuple[str, str]]:
    return {(str(row['pk']), str(row['sk'])) for row in table.scan()['Items']}


def _ask(table: Any, scope: WorkspaceScope | None) -> dict[str, Any]:
    return create_ask(table, {'subject': 'How did it go?'}, PEOPLE, 'sub-ada', workspace=scope)


# ---- the keys ----

def test_an_asks_keys_are_the_workspaces_own():
    assert ask_partition(ASK_ID, workspace=A) == f'WS#{A.ws}#ASK#{ASK_ID}'
    assert asks_index_pk(workspace=A) == f'WS#{A.ws}#ASKS'
    assert (ask_partition(ASK_ID, workspace=None), asks_index_pk(workspace=None)) == (f'ASK#{ASK_ID}', 'ASKS')


# ---- an ask in a workspace ----

def test_an_ask_in_a_workspace_is_written_in_its_partitions_and_listed_in_its_index_first(table):
    _ask(table, A)
    keys = _keys(table)
    prefix = f'WS#{A.ws}#'

    assert all(pk.startswith(prefix) for pk, _sk in keys)   # nothing of the deployment's
    assert (participants_index_pk(workspace=A), f'ASK#{ASK_ID}') in keys
    assert (ask_partition(ASK_ID, workspace=A), 'META') in keys
    assert {(f'{prefix}PERSON#{p}', f'ASK#{ASK_ID}') for p in PEOPLE} <= keys   # the mirrors
    assert {(ask_partition(ASK_ID, workspace=A), f'RCPT#{p}') for p in PEOPLE} <= keys
    # The index row names the ask's partition inside the workspace: the hard delete's owner list reaches it.
    assert indexed_partitions({'sk': f'ASK#{ASK_ID}'}, workspace=A) == [ask_partition(ASK_ID, workspace=A)]


def test_a_workspaces_ask_is_read_listed_and_paged_in_its_scope_only(table):
    _ask(table, A)
    _ask(table, None)

    mine = get_ask(table, ASK_ID, workspace=A)
    assert mine is not None
    assert mine['pk'] == ask_partition(ASK_ID, workspace=A)
    assert get_ask(table, ASK_ID, workspace=B) is None
    assert [ask['gsi1pk'] for ask in list_asks(table, workspace=A)] == [asks_index_pk(workspace=A)]
    assert [ask['gsi1pk'] for ask in list_asks(table, workspace=None)] == ['ASKS']
    first = recipient_rows(table, ASK_ID, workspace=A, limit=2)
    rest = recipient_rows(table, ASK_ID, workspace=A, after=str(first[-1]['sk']))
    assert [row['person_id'] for row in [*first, *rest]] == PEOPLE


def test_a_person_in_a_workspace_sees_its_own_asks(table):
    _ask(table, A)
    (asked,) = asks_of_person(table, PEOPLE[0], workspace=A)
    assert (asked['ask_id'], asked['status'], asked['subject']) == (ASK_ID, RCPT_QUEUED, 'How did it go?')
    assert asks_of_person(table, PEOPLE[0], workspace=None) == []


def test_a_workspaces_cancel_settles_and_answers_touch_its_rows_only(table):
    _ask(table, A)
    _ask(table, None)

    assert mark_responded(table, ASK_ID, PEOPLE[0], workspace=A)
    assert cancel_ask(table, ASK_ID, 'sub-admin', workspace=A)
    assert cancel_queued(table, ASK_ID, workspace=A) == 2
    statuses = {row['person_id']: row['status'] for row in recipient_rows(table, ASK_ID, workspace=A)}
    assert statuses == {PEOPLE[0]: 'responded', PEOPLE[1]: RCPT_CANCELLED, PEOPLE[2]: RCPT_CANCELLED}
    deployment = {row['person_id']: row['status'] for row in recipient_rows(table, ASK_ID, workspace=None)}
    assert set(deployment.values()) == {RCPT_QUEUED}
    theirs = get_ask(table, ASK_ID, workspace=None)
    assert theirs is not None
    assert theirs['status'] == 'queued'


def test_the_send_jobs_reads_and_writes_reach_the_workspaces_ask(table):
    """The send job's own calls (its state read, its finish, its counts, a token's live recipient) in a workspace's
    scope reach that workspace's ask, never the deployment's of the same id."""
    _ask(table, A)
    _ask(table, None)

    assert finish_ask(table, ASK_ID, 'sending', workspace=A)
    bump_count(table, ASK_ID, 'sent', workspace=A)
    state = send_state(table, ASK_ID, workspace=A)
    mine = get_ask(table, ASK_ID, workspace=A)
    assert state is not None
    assert mine is not None
    assert (state['status'], mine['counts']['sent']) == ('sending', 1)
    assert live_response(table, {'ask_id': ASK_ID, 'person_id': PEOPLE[0]}, workspace=A)
    assert not live_response(table, {'ask_id': ASK_ID, 'person_id': PEOPLE[0]}, workspace=B)
    theirs = get_ask(table, ASK_ID, workspace=None)
    assert theirs is not None
    assert (theirs['status'], theirs['counts']['sent']) == ('queued', 0)


def test_a_workspaces_ask_is_deleted_whole_and_recorded_naming_it(table):
    _ask(table, A)
    rows = recipient_rows(table, ASK_ID, workspace=A)
    ask = get_ask(table, ASK_ID, workspace=A)
    assert ask is not None
    assert delete_ask(table, ask, rows, ACTOR, workspace=A) == 3

    left = {key for key in _keys(table) if key[0].startswith(f'WS#{A.ws}#ASK#') or key[1] == f'ASK#{ASK_ID}'}
    assert left == {(participants_index_pk(workspace=A), f'ASK#{ASK_ID}')}   # the index row stays (an opaque id)
    (record,) = table.query(KeyConditionExpression=Key('pk').eq('AUDIT#delete'))['Items']
    assert (record['target']['workspace_id'], record['target']['ask_id']) == (A.ws, ASK_ID)


def test_a_workspace_ask_naming_a_token_is_deleted_whole_with_it(table):
    """Since 7.480.00 a workspace ask's recipients may hold tokens: its delete releases each one naming the workspace
    with the ask's rows."""
    _ask(table, A)
    rows = [{**row, 'response_token_hash': 'h' * 64} for row in recipient_rows(table, ASK_ID, workspace=A)]
    table.put_item(Item={'pk': f'TOKEN#{"h" * 64}', 'sk': 'RESPONSE', 'ask_id': ASK_ID, 'person_id': PEOPLE[0],
                         'workspace_id': A.ws})
    ask = get_ask(table, ASK_ID, workspace=A)
    assert ask is not None
    assert delete_ask(table, ask, rows, ACTOR, workspace=A) == 3
    assert not [key for key in _keys(table) if key[0].startswith(('TOKEN#', ask_partition(ASK_ID, workspace=A)))]


# ---- the erasure of a workspace person who has asks ----

def _person(table: Any) -> str:
    original = participants_store.new_id
    participants_store.new_id = lambda _prefix: PEOPLE[0]
    try:
        create_person(table, email='pat@example.com', email_lc='pat@example.com', fields={}, origin='manual',
                      created_by='sub-ada', workspace=A)
    finally:
        participants_store.new_id = original
    return PEOPLE[0]


def test_a_workspace_persons_asks_are_erased_like_the_deployments(table):
    person_id = _person(table)
    _ask(table, A)
    table.update_item(Key={'pk': ask_partition(ASK_ID, workspace=A), 'sk': f'RCPT#{person_id}'},
                      UpdateExpression='SET #e = :e', ExpressionAttributeNames={'#e': 'error'},
                      ExpressionAttributeValues={':e': 'bounced'})
    removed = erase_person(table, person_id, legal_basis='erasure_request', actor=ACTOR, workspace=A)

    assert removed['asks'] == 1
    rcpt = table.get_item(Key={'pk': ask_partition(ASK_ID, workspace=A), 'sk': f'RCPT#{person_id}'})['Item']
    assert set(rcpt) == {'pk', 'sk', 'person_id', 'status'}   # the opaque id and its status only
    assert (f'WS#{A.ws}#PERSON#{person_id}', f'ASK#{ASK_ID}') not in _keys(table)   # the mirror gone


def test_a_workspace_persons_erasure_never_releases_a_token_naming_another_scope(table):
    """Since 7.480.00 a token holder is erased (its tokens released); a hash on the person whose token row names
    another workspace, or none (the deployment's), is never deleted by this workspace's erasure."""
    person_id = _person(table)
    for token_hash, owner in (('b' * 64, {'workspace_id': B.ws}), ('d' * 64, {})):
        table.update_item(Key=person_key(person_id, workspace=A), UpdateExpression='ADD token_hashes :h',
                          ExpressionAttributeValues={':h': {token_hash}})
        table.put_item(Item={'pk': f'TOKEN#{token_hash}', 'sk': 'UNSUB', 'person_id': person_id, **owner})
    removed = erase_person(table, person_id, legal_basis='erasure_request', actor=ACTOR, workspace=A)
    assert removed['tokens'] == 2
    assert {(f'TOKEN#{"b" * 64}', 'UNSUB'), (f'TOKEN#{"d" * 64}', 'UNSUB')} <= _keys(table)
    assert (person_key(person_id, workspace=A)['pk'], 'META') not in _keys(table)
