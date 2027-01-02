"""The deletes M3's delta mirrors a cleared credential with (the "mirror" decision, 2026-12-10 09:15): a workspace's
plugin credentials parameter and its design-tool tokens (shared/workspace_credentials.py ``delete_credentials``,
``delete_design_tools``), and a plugin's config row (shared/plugin_configs.py ``delete_configs``). Each removes the
one name or row asked for and nothing of another plugin or workspace; the row's delete keeps its list as a history
row and is conditioned on the row being the one read (moto-backed)."""
from __future__ import annotations

import json
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared.exceptions import ConflictError
from shared.plugin_configs import ConfigRow, delete_configs, read_config_row, save_configs
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_credentials import (
    delete_credentials,
    delete_design_tools,
    read_credentials,
    read_design_tools,
)
from shared.ws_repo import WorkspaceScope, ws_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
PREFIX = '/voc/ws'


@pytest.fixture
def aws():
    with mock_aws():
        yield boto3.client('ssm', region_name='us-east-1'), create_pk_sk_table('aggregates')


def _put(ssm: Any, name: str, value: dict[str, Any]) -> None:
    ssm.put_parameter(Name=name, Value=json.dumps(value), Type='SecureString')


def test_a_plugins_credentials_go_by_their_own_name_only(aws):
    ssm, _ = aws
    for ws in (WS, OTHER):
        _put(ssm, f'{PREFIX}/{ws}/credentials/github_issues', {'token': 't'})
    _put(ssm, f'{PREFIX}/{WS}/credentials/webscraper', {'key': 'k'})

    delete_credentials(ssm, PREFIX, WS, 'github_issues')

    assert read_credentials(ssm, PREFIX, WS, 'github_issues') == {}
    assert read_credentials(ssm, PREFIX, WS, 'webscraper') == {'key': 'k'}
    assert read_credentials(ssm, PREFIX, OTHER, 'github_issues') == {'token': 't'}


def test_deleting_what_is_not_there_is_done(aws):
    ssm, _ = aws
    delete_credentials(ssm, PREFIX, WS, 'github_issues')
    delete_design_tools(ssm, PREFIX, WS)
    assert ssm.describe_parameters()['Parameters'] == []


def test_the_design_tokens_go_by_their_own_name_only(aws):
    ssm, _ = aws
    _put(ssm, f'{PREFIX}/{WS}/credentials/_design_tools', {'figma_token': 'f'})
    _put(ssm, f'{PREFIX}/{WS}/credentials/github_issues', {'token': 't'})

    delete_design_tools(ssm, PREFIX, WS)

    assert read_design_tools(ssm, PREFIX, WS) == {}
    assert read_credentials(ssm, PREFIX, WS, 'github_issues') == {'token': 't'}


def test_a_malformed_name_is_refused_before_any_call(aws):
    ssm, _ = aws
    with pytest.raises(ValueError, match='not a plugin id'):
        delete_credentials(ssm, PREFIX, WS, '../radar')
    with pytest.raises(ValueError, match='not a workspace id'):
        delete_design_tools(ssm, PREFIX, 'ws_x')


def _history(table: Any) -> list[dict[str, Any]]:
    return [row for row in table.scan()['Items'] if str(row['pk']).endswith('#PLUGIN_CONFIG#HISTORY')]


def test_a_config_rows_delete_keeps_its_list_as_history(aws):
    _, table = aws
    view = ws_table(WorkspaceScope(WS), table)
    save_configs(view, 'webscraper', '[{"id": "s1"}]', replaced=None, updated_by='sub-admin')
    row = read_config_row(view, 'webscraper')
    assert row is not None

    delete_configs(view, 'webscraper', replaced=row, deleted_by='migration')

    assert read_config_row(view, 'webscraper') is None
    history = _history(table)
    assert [(h['configs'], h['updated_by'], h['superseded_by_sub']) for h in history] == [
        ('[{"id": "s1"}]', 'sub-admin', 'migration')]


def test_a_config_row_changed_since_it_was_read_is_a_conflict_and_kept(aws):
    _, table = aws
    view = ws_table(WorkspaceScope(WS), table)
    save_configs(view, 'webscraper', '[1]', replaced=None, updated_by='sub-admin')
    stale = read_config_row(view, 'webscraper')
    assert stale is not None
    save_configs(view, 'webscraper', '[2]', replaced=stale, updated_by='sub-admin')

    with pytest.raises(ConflictError):
        delete_configs(view, 'webscraper', replaced=stale, deleted_by='migration')
    kept = read_config_row(view, 'webscraper')
    assert kept is not None
    assert kept.configs == '[2]'


def test_another_workspaces_row_is_never_reached(aws):
    _, table = aws
    for ws in (WS, OTHER):
        save_configs(ws_table(WorkspaceScope(ws), table), 'webscraper', '[1]', replaced=None, updated_by='s')
    mine = ws_table(WorkspaceScope(WS), table)
    row = read_config_row(mine, 'webscraper')
    assert row is not None

    delete_configs(mine, 'webscraper', replaced=row, deleted_by='migration')

    theirs = read_config_row(ws_table(WorkspaceScope(OTHER), table), 'webscraper')
    assert theirs is not None
    assert theirs.configs == '[1]'


def test_an_empty_deleter_is_refused(aws):
    _, table = aws
    view = ws_table(WorkspaceScope(WS), table)
    with pytest.raises(TypeError):
        delete_configs(view, 'webscraper', replaced=ConfigRow('[1]', {}), deleted_by='')
