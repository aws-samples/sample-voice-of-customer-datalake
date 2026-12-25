"""The participants' tokens in a workspace (7.480.00, working; the Mac's 19:43 blocker families, participant_asks
A1b): a token row stays ``TOKEN#{sha}`` (deployment-wide by design: the emailed link carries the token alone); a
workspace's names its workspace, is listed in the workspace's index before it is written, and is deleted only while it
names the workspace (``release_token``); its hash is remembered on the workspace's person; a workspace ask's delete and
a workspace person's erasure release theirs; a deployment form never attributes one. Against moto (voc-participants
with its gsi1)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import feedback_form_participants
from shared.digests import sha256_hex
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_asks import (
    RESPONSE_SK,
    UNSUBSCRIBE_SK,
    create_ask,
    delete_ask,
    get_ask,
    hashed_token_key,
    mint_response_token,
    mint_unsubscribe_token,
    recipient_rows,
    release_token,
    resolve_token,
    token_workspace,
)
from shared.participants_erasure import erase_person
from shared.participants_keys import indexed_token, participants_index_pk, person_key, token_index_key
from shared.participants_store import create_person
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
PERSON = 'per_0000000000000001'
ACTOR = {'sub': 'sub-admin', 'role': 'admin'}


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), 'test-participants',
                                     PARTICIPANTS_LISTING_INDEX)


def _person(table: Any, scope: WorkspaceScope | None, email: str = 'kim@example.com') -> str:
    return str(create_person(table, email=email, email_lc=email, fields={}, origin='manual', created_by='sub-ada',
                             workspace=scope)['person_id'])


def _ask(table: Any, scope: WorkspaceScope | None, person_id: str) -> dict[str, Any]:
    return create_ask(table, {'subject': 'How did it go?', 'kind': 'form'}, [person_id], 'sub-ada', workspace=scope)


def _holder(table: Any) -> tuple[str, dict[str, Any], str, str]:
    """A person of A sent a form ask: the person, the ask, its response token and the person's unsubscribe token."""
    person_id = _person(table, A)
    ask = _ask(table, A, person_id)
    return (person_id, ask, mint_response_token(table, ask, person_id, workspace=A),
            mint_unsubscribe_token(table, person_id, workspace=A))


def _row(table: Any, key: dict[str, str]) -> dict[str, Any] | None:
    return table.get_item(Key=key, ConsistentRead=True).get('Item')


def _hash(token: str) -> str:
    return sha256_hex(token)


# ---- the keys ----

def test_a_tokens_index_row_names_its_hash_in_the_workspaces_index():
    token_hash = 'a' * 64
    assert token_index_key(token_hash, workspace=A) == {'pk': participants_index_pk(workspace=A),
                                                        'sk': f'TOKEN#{token_hash}'}
    assert indexed_token(token_index_key(token_hash, workspace=A)) == token_hash
    assert indexed_token({'sk': 'TOKEN#not-a-hash'}) is None
    assert indexed_token({'sk': f'PERSON#{PERSON}'}) is None
    with pytest.raises(ValueError, match="token's hash"):
        token_index_key('TOKEN#x', workspace=A)


# ---- the mint ----

def test_a_workspaces_tokens_name_it_and_are_listed_and_remembered_there(table):
    person_id, ask, response, unsubscribe = _holder(table)

    for token, kind in ((response, RESPONSE_SK), (unsubscribe, UNSUBSCRIBE_SK)):
        row = resolve_token(table, token, kind)
        assert row is not None
        assert (row[WORKSPACE_FIELD], token_workspace(row)) == (A.ws, A)
        assert _row(table, token_index_key(_hash(token), workspace=A)) is not None   # listed in A's index
    person = _row(table, person_key(person_id, workspace=A))
    assert person is not None
    assert (set(person['token_hashes']), person['unsub_token_hash']) == ({_hash(response), _hash(unsubscribe)},
                                                                         _hash(unsubscribe))
    [recipient] = recipient_rows(table, str(ask['ask_id']), workspace=A)
    assert recipient['response_token_hash'] == _hash(response)


def test_a_deployment_token_names_no_workspace_and_is_listed_nowhere(table):
    person_id = _person(table, None)
    token = mint_unsubscribe_token(table, person_id, workspace=None)
    row = resolve_token(table, token, UNSUBSCRIBE_SK)
    assert row is not None
    assert WORKSPACE_FIELD not in row
    assert token_workspace(row) is None
    assert not [r for r in table.scan()['Items'] if str(r['pk']).startswith('WS#')]


def test_a_workspace_tokens_index_row_is_written_before_the_token(table):
    """A put of the token row that fails leaves its index row (an opaque hash), so the hard delete never misses a
    token row there is."""
    person_id = _person(table, A)

    class TokenPutFails:
        def __init__(self, raw: Any) -> None:
            self._raw = raw

        def put_item(self, **kwargs: Any) -> Any:
            if str(kwargs['Item']['pk']).startswith('TOKEN#'):
                raise RuntimeError('the token row could not be put')
            return self._raw.put_item(**kwargs)

        def __getattr__(self, name: str) -> Any:
            return getattr(self._raw, name)

    with pytest.raises(RuntimeError):
        mint_unsubscribe_token(TokenPutFails(table), person_id, workspace=A)
    listed = [indexed_token(r) for r in table.query(
        KeyConditionExpression='pk = :pk AND begins_with(sk, :t)',
        ExpressionAttributeValues={':pk': participants_index_pk(workspace=A), ':t': 'TOKEN#'})['Items']]
    assert len(listed) == 1
    assert listed[0] is not None
    assert not [r for r in table.scan()['Items'] if str(r['pk']).startswith('TOKEN#')]


# ---- the release ----

def test_a_token_is_released_only_by_the_workspace_it_names(table):
    mine = mint_unsubscribe_token(table, _person(table, A), workspace=A)
    deployments = mint_unsubscribe_token(table, _person(table, None, 'pat@example.com'), workspace=None)

    assert not release_token(table, _hash(mine), UNSUBSCRIBE_SK, workspace=B)
    assert not release_token(table, _hash(deployments), UNSUBSCRIBE_SK, workspace=A)
    assert not release_token(table, 'b' * 64, UNSUBSCRIBE_SK, workspace=A)   # no such token
    assert resolve_token(table, mine, UNSUBSCRIBE_SK) is not None
    assert release_token(table, _hash(mine), UNSUBSCRIBE_SK, workspace=A)
    assert resolve_token(table, mine, UNSUBSCRIBE_SK) is None
    assert resolve_token(table, deployments, UNSUBSCRIBE_SK) is not None


def test_a_workspaces_ask_delete_releases_its_recipients_tokens(table):
    person_id = _person(table, A)
    ask = _ask(table, A, person_id)
    token = mint_response_token(table, ask, person_id, workspace=A)
    ask_id = str(ask['ask_id'])
    rows = recipient_rows(table, ask_id, workspace=A)
    current = get_ask(table, ask_id, workspace=A)
    assert current is not None

    assert delete_ask(table, current, rows, ACTOR, workspace=A) == 1
    assert resolve_token(table, token, RESPONSE_SK) is None
    assert get_ask(table, ask_id, workspace=A) is None


def test_a_workspace_person_holding_tokens_is_erased_with_them(table):
    person_id, _ask_row, response, unsubscribe = _holder(table)
    theirs = mint_unsubscribe_token(table, _person(table, None, 'pat@example.com'), workspace=None)

    removed = erase_person(table, person_id, legal_basis='request', actor=ACTOR, workspace=A)

    assert removed['tokens'] == 2
    assert resolve_token(table, response, RESPONSE_SK) is None
    assert resolve_token(table, unsubscribe, UNSUBSCRIBE_SK) is None
    assert resolve_token(table, theirs, UNSUBSCRIBE_SK) is not None   # the deployment's, untouched
    assert _row(table, person_key(person_id, workspace=A)) is None
    assert _row(table, hashed_token_key(_hash(response), RESPONSE_SK)) is None


# ---- a deployment form ----

def test_a_deployment_form_never_attributes_a_workspaces_token(table, monkeypatch):
    person_id = _person(table, A)
    token = mint_response_token(table, _ask(table, A, person_id), person_id, workspace=A)
    monkeypatch.setattr(feedback_form_participants, '_participants_table', lambda: table)
    monkeypatch.setattr(feedback_form_participants, 'live_response', lambda *_a, **_k: True)   # even a live one

    assert feedback_form_participants.resolve_form_participant({'participant_token': token}, workspace=None) is None


def test_a_token_is_read_strongly_consistent():
    """(7.603.00) Where an opt-out writes is the workspace its token row names: M4's rollback, once it removes step 5's
    stamp, waits out only the requests already running, so a later one must never read a stale stamp."""
    from unittest.mock import MagicMock

    from shared.participants_asks import UNSUBSCRIBE_SK as KIND
    from shared.participants_asks import resolve_token as resolved

    table = MagicMock()
    table.get_item.return_value = {'Item': {'person_id': 'per_1'}}

    assert resolved(table, 'u' * 43, KIND) == {'person_id': 'per_1'}
    assert table.get_item.call_args.kwargs.get('ConsistentRead') is True
