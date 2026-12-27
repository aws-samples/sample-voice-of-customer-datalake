"""shared/ws_repo.py ``WorkspaceTable.transact_write_items``'s ``project_in`` (8.01.00, G116).

A participant link in a workspace is put in one transaction with a check that its project stands
(shared/participants_lists.py ``link_while_project_stands``). The view builds that check itself from its own scope:
the project's ``META`` in voc-projects, ``WS#{ws}#PROJECT#{id}``, under shared/project_writes.py
``PROJECT_WRITABLE_CONDITION``, last in the transaction, so no caller can point it at another workspace's project.
"""
from unittest.mock import MagicMock

import pytest

from shared.participants_keys import project_link_key
from shared.project_writes import PROJECT_WRITABLE_CONDITION, project_writable_condition
from shared.ws_repo import OutOfScopeError, WorkspaceScope, ws_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
A = WorkspaceScope(WS)


def _table(name: str) -> MagicMock:
    table = MagicMock()
    table.name = name
    return table


def _link(project_id: str) -> dict:
    return {'Put': {'Item': {**project_link_key(project_id, 'LIST', 'lst_0123456789abcdef', workspace=A),
                             'target_id': 'lst_0123456789abcdef'}}}


def test_the_check_is_the_views_own_workspaces_project_and_comes_last():
    participants, projects = _table('voc-participants'), _table('voc-projects')

    ws_table(A, participants).transact_write_items([_link('proj_1')], project_in=(projects, 'proj_1'))

    sent = participants.meta.client.transact_write_items.call_args.kwargs['TransactItems']
    assert len(sent) == 2
    assert sent[0]['Put']['TableName'] == 'voc-participants'
    check = sent[-1]['ConditionCheck']
    assert check['TableName'] == 'voc-projects'
    assert check['Key'] == {'pk': f'WS#{WS}#PROJECT#proj_1', 'sk': 'META'}
    assert check['ConditionExpression'] == PROJECT_WRITABLE_CONDITION
    assert sent[-1] == project_writable_condition('voc-projects', 'proj_1', workspace=A)


def test_without_project_in_nothing_else_is_sent():
    participants = _table('voc-participants')

    ws_table(A, participants).transact_write_items([_link('proj_1')])

    assert len(participants.meta.client.transact_write_items.call_args.kwargs['TransactItems']) == 1


@pytest.mark.parametrize('project_id', ['', 'proj_1#META', None, 7], ids=['empty', 'a-key', 'none', 'a-number'])
def test_an_id_that_is_not_one_plain_id_is_refused_before_dynamodb(project_id):
    participants = _table('voc-participants')

    with pytest.raises(OutOfScopeError, match='one project id'):
        ws_table(A, participants).transact_write_items([_link('proj_1')],
                                                       project_in=(_table('voc-projects'), project_id))

    assert participants.meta.client.transact_write_items.call_args_list == []


def test_a_handle_with_no_table_name_is_refused_before_dynamodb():
    participants = _table('voc-participants')

    with pytest.raises(OutOfScopeError, match='names the projects table'):
        ws_table(A, participants).transact_write_items([_link('proj_1')], project_in=(_table(''), 'proj_1'))

    assert participants.meta.client.transact_write_items.call_args_list == []


def test_the_check_counts_in_the_hundred_entries():
    participants = _table('voc-participants')
    links = [_link(f'proj_{n}') for n in range(100)]

    with pytest.raises(ValueError, match='not 101'):
        ws_table(A, participants).transact_write_items(links, project_in=(_table('voc-projects'), 'proj_1'))

    assert participants.meta.client.transact_write_items.call_args_list == []
