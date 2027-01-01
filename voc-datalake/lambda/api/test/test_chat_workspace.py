"""The caller's conversations inside a workspace (api/chat_handler.py; shared/conversations.py)."""
from __future__ import annotations

import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, B_MARK, WS_A, WS_B, chat_world

from memory.scanner import handler as scanner
from shared.test.repo_paths import load_module_from_path, repo_root


def _rows() -> dict[str, list[str]]:
    table = boto3.resource('dynamodb', region_name='us-east-1').Table('conversations')
    rows: dict[str, list[str]] = {}
    for item in table.scan(ConsistentRead=True)['Items']:
        rows.setdefault(str(item['pk']), []).append(str(item['sk']))
    return rows


def _write_refused(world, caller) -> bool:
    """A save inside WS_B by ``caller``: the one workspace 404, and nothing written."""
    before = _rows()
    answered = world.call('POST', '/chat/conversations/conv_new', ws=WS_B, caller=caller, body={'title': 'x', 'messages': []})
    return answered == (404, {'success': False, 'error': 'Workspace not found'}) and _rows() == before


#: An entered platform admin who is not a member of WS_B (the token's group alone; never elevated on these routes).
PLATFORM_ADMIN = {**ADA, 'cognito:groups': '[platform-admins, users]'}


@contextmanager
def _platform_admin_world(lambda_context) -> Generator[tuple[Any, MagicMock]]:
    """chat_world with the platform admin's live group check answered by a Cognito double: the world, and the double,
    whose ``admin_list_groups_for_user`` a route that never elevates must not call."""
    from shared import platform_admin_gate
    from shared.test.cognito_doubles import live_cognito

    cognito = live_cognito(groups=('platform-admins', 'users'), sub='sub-ada')
    with chat_world(lambda_context) as world, patch.object(platform_admin_gate, 'get_cognito_idp_client',
                                                            return_value=cognito):
        yield world, cognito


def test_a_save_inside_a_workspace_lands_in_the_callers_partition_there(lambda_context):
    with chat_world(lambda_context) as world:
        status, _ = world.call('POST', '/chat/conversations/conv_new', ws=WS_A,
                               body={'title': 'Trip notes', 'messages': []})
        assert status == 200
        assert 'CONV#conv_new' in _rows()[f'WS#{WS_A}#USER#sub-ada']
        assert 'CONV#conv_new' not in _rows()['USER#sub-ada']
        status, _ = world.call('POST', '/chat/conversations/conv_old', ws=None,
                               body={'title': 'Before', 'messages': []})
        assert status == 200
        assert 'CONV#conv_old' in _rows()['USER#sub-ada']


def test_the_list_inside_a_workspace_is_only_the_callers_conversations_there(lambda_context):
    with chat_world(lambda_context) as world:
        status, body = world.call('GET', '/chat/conversations/_list', ws=WS_A)
        assert status == 200
        assert [c['id'] for c in body['conversations']] == ['conv_a']
        assert body['conversations'][0]['title'] == 'alderbrook returns'
        status, body = world.call('GET', '/chat/conversations/_list', ws=None)
        assert [c['title'] for c in body['conversations']] == ['Before workspaces']


@pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY, {**ADA, 'cognito:groups': '[platform-admins, users]'}],
                         ids=['deployment-admin', 'member', 'platform-admin'])
def test_a_workspace_the_caller_is_not_a_member_of_is_the_one_404(lambda_context, caller):
    """Without a platform admin's elevation: the stream Lambda, which writes the same rows, checks membership only."""
    with chat_world(lambda_context) as world:
        assert _write_refused(world, caller)


def test_a_platform_admin_outside_their_memberships_reads_an_empty_list_never_elevated(lambda_context):
    """7.49.00: a platform admin who entered a workspace (the console's Enter, or a direct link) gets 200 and an empty
    list there, as the stream Lambda answers their runs and saves nothing for them (session/workspace-member.ts
    resolveSessionOwner): never elevated, so no live check, no audit row, nothing written and no read beyond the
    resolver's and one META status read (7.614.00); a conversation by id is the one conversation 404, and a write
    still the workspace 404."""
    caller = PLATFORM_ADMIN
    with _platform_admin_world(lambda_context) as (world, cognito):
        before = _rows()
        assert world.call('GET', '/chat/conversations/_list', ws=WS_B, caller=caller) == (200, {'conversations': []})
        assert world.call('GET', '/chat/conversations/_list', ws=WS_B, caller=caller,
                          query={'kind': 'assistant'}) == (200, {'conversations': []})
        assert world.call('GET', '/chat/conversations/conv_b', ws=WS_B, caller=caller)[0] == 404
        assert _write_refused(world, caller)
        assert _rows() == before
    cognito.admin_list_groups_for_user.assert_not_called()


@pytest.mark.parametrize(('caller', 'ws'), [(ADA, WS_B), (ADA_MEMBER_ONLY, WS_B),
                                            ({**ADA, 'cognito:groups': '[platform-admins, users]'}, 'ws_not-an-id')],
                         ids=['deployment-admin', 'member-elsewhere', 'platform-admin-malformed-id'])
def test_anyone_else_reading_a_workspace_that_is_not_theirs_gets_the_one_404(lambda_context, caller, ws):
    with chat_world(lambda_context) as world:
        assert world.call('GET', '/chat/conversations/_list', ws=ws, caller=caller) == (
            404, {'success': False, 'error': 'Workspace not found'})


def test_a_delete_inside_a_workspace_is_audited_with_its_workspace(lambda_context):
    with chat_world(lambda_context) as world:
        assert world.call('DELETE', '/chat/conversations/conv_a', ws=WS_A)[0] == 200
        table = boto3.resource('dynamodb', region_name='us-east-1').Table('conversations')
        [audit] = [i for i in table.scan()['Items'] if i['pk'] == 'AUDIT#delete']
        assert audit['target'] == {'conversation_id': 'conv_a', 'workspace': WS_A}
        assert 'CONV#conv_a' in _rows()['USER#sub-ada']


def test_the_memory_scanner_mines_a_workspace_conversation_in_its_workspace():
    """A person's own conversation as before; one kept in a workspace is mined there (memory/test/
    test_extraction_workspaces.py), never as the deployment's."""
    row = {'sk': 'CONV#conv_a', 'message_count': 3, 'updated_at': '2026-11-01T00:00:00+00:00'}
    own = scanner._session_from_row({**row, 'pk': 'USER#sub-ada'}) or {}
    assert (own.get('owner_sub'), own.get('workspace')) == ('sub-ada', None)
    kept = scanner._session_from_row({**row, 'pk': f'WS#{WS_A}#USER#sub-ada'}) or {}
    assert (kept.get('owner_sub'), getattr(kept.get('workspace'), 'ws', None)) == ('sub-ada', WS_A)


def _assistant_body(conversation_id: str, base_revision: int) -> dict:
    return {'kind': 'assistant', 'id': conversation_id, 'title': 'Returns', 'messages': [], 'page': {},
            'pending': [], 'createdAt': '2026-11-01T00:00:00+00:00', 'baseRevision': base_revision}


def test_an_assistant_save_inside_a_workspace_keeps_its_revision_rules(lambda_context):
    """The web app's own save shape: read back, revision-conditioned, through the workspace's view of the table."""
    with chat_world(lambda_context) as world:
        status, _ = world.call('POST', '/chat/conversations/conv_a', ws=WS_A, body=_assistant_body('conv_a', 1))
        assert status == 200
        table = boto3.resource('dynamodb', region_name='us-east-1').Table('conversations')
        stored = table.get_item(Key={'pk': f'WS#{WS_A}#USER#sub-ada', 'sk': 'CONV#conv_a'}).get('Item') or {}
        assert stored.get('title') == 'Returns'
        table.update_item(Key={'pk': f'WS#{WS_A}#USER#sub-ada', 'sk': 'CONV#conv_a'},
                          UpdateExpression='SET revision = :r', ExpressionAttributeValues={':r': 5})
        status, _ = world.call('POST', '/chat/conversations/conv_a', ws=WS_A, body=_assistant_body('conv_a', 1))
        assert status == 409


def test_an_assistant_save_carries_its_scopes_kind_and_a_chat_record_none(lambda_context):
    """8.00.00, decision #4: the leadership view counts one scope's assistant conversations on
    ``gsi2-by-scope-kind-updated-at``, so each save names its own scope (the workspace's inside one, the deployment's
    outside), and a chat-page record stays off that index."""
    with chat_world(lambda_context) as world:
        for ws in (WS_A, None):
            assert world.call('POST', '/chat/conversations/conv_a', ws=ws, body=_assistant_body('conv_a', 1))[0] == 200
        assert world.call('POST', '/chat/conversations/conv_c', ws=WS_A,
                          body={'title': 'Chat', 'messages': []})[0] == 200
        table = boto3.resource('dynamodb', region_name='us-east-1').Table('conversations')

        def stored(pk: str, sk: str) -> dict:
            return table.get_item(Key={'pk': pk, 'sk': sk}).get('Item') or {}

        assert stored(f'WS#{WS_A}#USER#sub-ada', 'CONV#conv_a').get('scope_kind') == f'WS#{WS_A}#assistant'
        assert stored('USER#sub-ada', 'CONV#conv_a').get('scope_kind') == 'assistant'
        assert 'scope_kind' not in stored(f'WS#{WS_A}#USER#sub-ada', 'CONV#conv_c')


def test_a_credential_has_no_conversations_inside_a_workspace(lambda_context):
    with chat_world(lambda_context) as world:
        caller = {'sub': 'mcp:tok_1', 'voc:acting_subject': 'sub-ada', 'cognito:groups': ''}
        assert world.call('GET', '/chat/conversations/_list', ws=WS_A, caller=caller) == (
            404, {'success': False, 'error': 'Workspace not found'})


# ── The workspace's list of conversation owners (7.19.00): WS#{ws}#CONVERSANTS / {sub} ──

_CONVERSANTS = f'WS#{WS_A}#CONVERSANTS'
#: A's viewer, who stays a member.
VIC = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}


def _conversations_table():
    return boto3.resource('dynamodb', region_name='us-east-1').Table('conversations')


def _conversants() -> dict[str, dict]:
    """The owner rows of workspace A, by sub, read the way the export and the delete will: one Query on the
    workspace's own partition, knowing only its id."""
    items = _conversations_table().query(KeyConditionExpression=Key('pk').eq(_CONVERSANTS), ConsistentRead=True)['Items']
    return {str(item['sk']): item for item in items}


def _second_body(body: dict) -> dict:
    """The same save shape for another conversation (an assistant save names its id in the body too)."""
    return {**body, 'id': 'conv_two'} if 'kind' in body else body


@pytest.mark.parametrize('body', [{'title': 'Trip notes', 'messages': []}, _assistant_body('conv_new', 0)],
                         ids=['legacy', 'assistant'])
def test_a_first_save_in_a_workspace_lists_its_owner_once(lambda_context, body):
    with chat_world(lambda_context) as world:
        assert _conversants() == {}
        assert world.call('POST', '/chat/conversations/conv_new', ws=WS_A, body=body)[0] == 200
        listed = _conversants()
        assert list(listed) == ['sub-ada']
        row = listed['sub-ada']
        assert set(row) == {'pk', 'sk', 'first_at'}
        assert (row['pk'], row['sk']) == (_CONVERSANTS, 'sub-ada')
        assert world.call('POST', '/chat/conversations/conv_new', ws=WS_A, body=body)[0] == 200
        assert world.call('POST', '/chat/conversations/conv_two', ws=WS_A, body=_second_body(body))[0] == 200
        assert _conversants() == {'sub-ada': row}


def _mark_deleting() -> None:
    _workspaces_table().update_item(Key={'pk': f'WS#{WS_A}', 'sk': 'META'}, UpdateExpression='SET #s = :s',
                                    ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':s': 'deleting'})


def _remove_meta() -> None:
    _workspaces_table().delete_item(Key={'pk': f'WS#{WS_A}', 'sk': 'META'})


def _workspaces_table():
    return boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')


@pytest.mark.parametrize('body', [{'title': 'Trip notes', 'messages': []}, _assistant_body('conv_new', 0)],
                         ids=['legacy', 'assistant'])
@pytest.mark.parametrize('not_active', [_mark_deleting, _remove_meta], ids=['deleting', 'no-meta'])
def test_a_save_in_a_workspace_that_is_not_active_writes_nothing(lambda_context, body, not_active):
    """The hard delete sweeps the partitions its owner list names, so nothing is written once the workspace is
    marked: the save's resolution (``fresh``: a strongly consistent read of META, no warm cache) answers the one 404
    before the owner row or the conversation row, the save shape aside. The warm cache is primed first, so the
    refusal is the fresh read's."""
    _assert_refused_once_not_active(lambda_context, not_active, '/chat/conversations/conv_new', body)


def _assert_refused_once_not_active(lambda_context: Any, not_active: Callable[[], None], path: str, body: dict) -> None:
    """With the warm cache primed by a listing, then A made not active: ``POST path`` in A answers the one 404 and
    writes nothing, no owner listed."""
    with chat_world(lambda_context) as world:
        assert world.call('GET', '/chat/conversations/_list', ws=WS_A)[0] == 200
        not_active()
        before = _rows()
        assert world.call('POST', path, ws=WS_A, body=body) == (404, {'success': False, 'error': 'Workspace not found'})
        assert _rows() == before
        assert _conversants() == {}


_RUN_ID = 'run_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def test_a_stop_in_a_workspace_lists_the_owner_before_its_marker(lambda_context):
    """A run can be stopped before its first save, so no conversation is needed: the owner is listed, then the
    marker is written in their partition there."""
    with chat_world(lambda_context) as world:
        assert world.call('POST', '/chat/conversations/conv_unsaved/cancel', ws=WS_A, body={'runId': _RUN_ID})[0] == 200
        assert list(_conversants()) == ['sub-ada']
        assert 'RUNCANCEL#conv_unsaved' in _rows()[f'WS#{WS_A}#USER#sub-ada']
        assert 'CONV#conv_unsaved' not in _rows()[f'WS#{WS_A}#USER#sub-ada']


@pytest.mark.parametrize('not_active', [_mark_deleting, _remove_meta], ids=['deleting', 'no-meta'])
def test_a_stop_in_a_workspace_that_is_not_active_writes_nothing(lambda_context, not_active):
    _assert_refused_once_not_active(lambda_context, not_active, '/chat/conversations/conv_a/cancel', {'runId': _RUN_ID})


def test_a_stop_outside_a_workspace_lists_nobody(lambda_context):
    with chat_world(lambda_context) as world:
        assert world.call('POST', '/chat/conversations/conv_a/cancel', ws=None, body={'runId': _RUN_ID})[0] == 200
        assert 'RUNCANCEL#conv_a' in _rows()['USER#sub-ada']
        assert _conversants() == {}
        assert [pk for pk in _rows() if pk.endswith('#CONVERSANTS')] == []


def test_an_entered_platform_admin_stops_their_run_with_a_marker_in_their_own_partition(lambda_context):
    """G36: a platform admin who entered a workspace they are not a member of runs the assistant there, which saves
    nothing; their Stop writes the marker the run polls in their own partition outside any workspace, keyed by the
    workspace (``RUNCANCEL#{ws}#{id}``, the stream's record.ts ``enteredCancelKey``), and nothing inside the
    workspace: no partition of theirs, no owner row. Never elevated: no live group check, no audit row."""
    with _platform_admin_world(lambda_context) as (world, cognito):
        before = {pk: sks for pk, sks in _rows().items() if pk.startswith(f'WS#{WS_B}#')}
        status, body = world.call('POST', '/chat/conversations/conv_b/cancel', ws=WS_B, caller=PLATFORM_ADMIN,
                                  body={'runId': _RUN_ID})
        assert (status, body) == (200, {'success': True, 'id': 'conv_b', 'runId': _RUN_ID})
        assert f'RUNCANCEL#{WS_B}#conv_b' in _rows()['USER#sub-ada']
        assert 'RUNCANCEL#conv_b' not in _rows()['USER#sub-ada']
        assert {pk: sks for pk, sks in _rows().items() if pk.startswith(f'WS#{WS_B}#')} == before
    cognito.admin_list_groups_for_user.assert_not_called()


@pytest.mark.parametrize(('caller', 'ws'), [(ADA, WS_B), (PLATFORM_ADMIN, 'ws_not-an-id'),
                                            (PLATFORM_ADMIN, 'ws_01JCJNPR0000000000000000J9')],
                         ids=['deployment-admin', 'platform-admin-malformed-id', 'platform-admin-unknown'])
def test_anyone_else_stopping_in_a_workspace_that_is_not_theirs_gets_the_one_404_and_writes_nothing(
        lambda_context, caller, ws):
    with _platform_admin_world(lambda_context) as (world, _cognito):
        before = _rows()
        assert world.call('POST', '/chat/conversations/conv_b/cancel', ws=ws, caller=caller,
                          body={'runId': _RUN_ID}) == (404, {'success': False, 'error': 'Workspace not found'})
        assert _rows() == before


def test_a_save_outside_a_workspace_lists_nobody(lambda_context):
    with chat_world(lambda_context) as world:
        status, _ = world.call('POST', '/chat/conversations/conv_own', ws=None, body={'title': 'Mine', 'messages': []})
        assert status == 200
        assert [pk for pk in _rows() if pk.endswith('#CONVERSANTS')] == []


def test_a_refused_save_lists_nobody(lambda_context):
    """A body the route refuses (an id that does not match the path) writes neither the list nor the conversation."""
    with chat_world(lambda_context) as world:
        status, _ = world.call('POST', '/chat/conversations/conv_new', ws=WS_A,
                               body={'id': 'conv_other', 'title': 'x', 'messages': []})
        assert status == 400
        assert _conversants() == {}


@pytest.mark.parametrize(('path', 'body'), [
    ('/chat/conversations/conv_new', {'title': 'x', 'messages': []}),
    ('/chat/conversations/conv_a/cancel', {'runId': _RUN_ID}),
], ids=['save', 'stop'])
def test_the_owner_is_listed_before_the_conversation_is_written(lambda_context, path, body):
    """A fault listing the owner fails the save (or the Stop), and no conversation row or marker is stored unlisted."""
    import chat_handler

    fault = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}}, 'PutItem')
    with chat_world(lambda_context) as world, patch.object(chat_handler, 'record_conversant', side_effect=fault):
        before = _rows()
        with pytest.raises(ClientError, match='ProvisionedThroughputExceeded'):
            world.call('POST', path, ws=WS_A, body=body)
        assert _rows() == before


def test_a_removed_members_conversations_stay_findable_through_the_list(lambda_context):
    """The member saves, is removed (their MEMBER# row deleted) and can no longer write there; their conversations
    are kept, and the workspace's list still names their partition."""
    with chat_world(lambda_context) as world:
        status, _ = world.call('POST', '/chat/conversations/conv_new', ws=WS_A, body={'title': 'Kept', 'messages': []})
        assert status == 200
        workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
        workspaces.delete_item(Key={'pk': f'WS#{WS_A}', 'sk': 'MEMBER#sub-ada'})
        status, _ = world.call('POST', '/chat/conversations/conv_late', ws=WS_A, body={'title': 'Late', 'messages': []})
        assert status == 404
        # A member who stays saves after the removal: the list then names both, the former member first listed.
        status, _ = world.call('POST', '/chat/conversations/conv_vic', ws=WS_A, caller=VIC,
                               body={'title': 'Returns desk', 'messages': []})
        assert status == 200
        listed = _conversants()
        assert sorted(listed) == ['sub-ada', 'sub-vic']
        assert listed['sub-ada']['first_at'] <= listed['sub-vic']['first_at']
        # Every conversation of the workspace is reached through the list, as a whole-table read finds them.
        through_list = {(sub, str(item['sk'])) for sub in listed for item in _conversations_table().query(
            KeyConditionExpression=Key('pk').eq(f'WS#{WS_A}#USER#{sub}'))['Items']}
        everywhere = {(pk.removeprefix(f'WS#{WS_A}#USER#'), sk) for pk, sks in _rows().items()
                      if pk.startswith(f'WS#{WS_A}#USER#') for sk in sks}
        assert through_list == everywhere == {('sub-ada', 'CONV#conv_a'), ('sub-ada', 'CONV#conv_new'),
                                              ('sub-vic', 'CONV#conv_vic')}
        # The backfill (a dry run) finds nobody of A missing (B's seeded owner, never saved through a route, is).
        backfill = load_module_from_path('backfill_conversants_removed_member',
                                         repo_root() / 'scripts' / 'conversations' / 'backfill_conversants.py')
        missing: list[str] = []
        try:
            backfill.run(_conversations_table(), apply=False, workspace_active=lambda _scope: True, out=missing.append)
        finally:
            sys.modules.pop(backfill.__name__, None)
        assert [line.split()[:2] for line in missing] == [[WS_B, f'sub-{B_MARK}-bea']]


@pytest.mark.parametrize('ws', ['ws_01JCJNPR0000000000000000J9', WS_B], ids=['made-up', 'deleting'])
def test_a_platform_admin_reading_a_deleted_or_unknown_workspace_gets_the_one_404(lambda_context, ws):
    """7.614.00 (b-): the empty list is for a platform admin in a live workspace they are not a member of; one that
    is being deleted or never existed is the one 404, as every workspace route answers, and nothing is written."""
    caller = PLATFORM_ADMIN
    with _platform_admin_world(lambda_context) as (world, cognito):
        if ws == WS_B:
            workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
            workspaces.update_item(Key={'pk': f'WS#{WS_B}', 'sk': 'META'}, UpdateExpression='SET #s = :s',
                                   ExpressionAttributeNames={'#s': 'status'},
                                   ExpressionAttributeValues={':s': 'deleting'})
        before = _rows()
        assert world.call('GET', '/chat/conversations/_list', ws=ws, caller=caller) == (
            404, {'success': False, 'error': 'Workspace not found'})
        assert _rows() == before
    cognito.admin_list_groups_for_user.assert_not_called()


def test_a_failed_status_read_for_a_platform_admin_is_the_routes_service_error(lambda_context):
    """7.614.00: the platform admin's status read failing is the route's own 500, the AWS error kept in the log."""
    from shared import request_workspace as request_workspace_module

    throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                            'GetItem')
    with _platform_admin_world(lambda_context) as (world, _cognito), \
            patch.object(request_workspace_module, 'is_active', side_effect=throttled):
        status, body = world.call('GET', '/chat/conversations/_list', ws=WS_B, caller=PLATFORM_ADMIN)
    assert (status, body.get('success')) == (500, False)
    assert 'slow down' not in str(body)
