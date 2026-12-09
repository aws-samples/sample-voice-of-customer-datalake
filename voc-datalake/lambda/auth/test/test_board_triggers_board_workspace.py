"""The board pool's PreSignUp trigger and a board kept in a workspace (docs/feature-requests.md -> Sign-in; 3h, the
feedback boards' workspace form, B3b, 7.513.00).

A sign-up from a workspace's board page names that workspace by its slug (``ClientMetadata.board_workspace``). The
trigger resolves the slug from its guard in voc-workspaces (``SLUG#{slug}`` / ``META``, projected to its keys,
``workspace_id`` and ``deleted_at``), reads that workspace's status (``WS#{ws}`` / ``META``) and, only while it says
``active``, that workspace's own two settings rows in voc-participants (``WS#{ws}#SETTINGS``: ``board_audience``, which
its boards write since 7.511.00, and ``engagement``, its company domains), decided by the one rule the deployment's
boards use, except that a workspace with no audience row admits nobody. The deployment's boards and a review link admit as before; the named workspace only adds. A slug of the
wrong shape, a platform slug, a guard that is gone, deleted or names no workspace id, and a workspace not active admit
nobody of the workspace, and another workspace's rows are never read.
"""
from __future__ import annotations

from typing import Any

import pytest
from moto import mock_aws

from auth import board_triggers
from shared.participants_settings import BOARD_AUDIENCE_KEY, SETTINGS_KEY, board_audience_key, settings_key
from shared.review_share_audience import workspace_meta_key
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_ids import PLATFORM_SLUGS, is_workspace_slug
from shared.ws_repo import LOOKUP_SORT_KEY, SLUG_PARTITION_PREFIX, WorkspaceScope

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
WS_GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
PARTNER = 'someone@partner.example'
GUARD_READ = {'ConsistentRead': True, 'ProjectionExpression': '#pk, #sk, #workspace_id, #deleted_at',
              'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#workspace_id': 'workspace_id',
                                           '#deleted_at': 'deleted_at'}}


def _audience(**fields: Any) -> dict[str, Any]:
    return {'company': False, 'anyone': False, 'domains': [], 'emails': [], **fields}


@pytest.fixture
def tables(monkeypatch):
    """voc-participants (the deployment's settings admit only example.com; its boards nobody else) and voc-workspaces:
    A (slug ``team-a``) and C (``team-c``, deleted, its guard kept) active, B (``team-b``) being deleted, ``team-gone``
    a guard whose workspace's META is gone, ``team-odd`` a guard naming no workspace id."""
    monkeypatch.setenv('PARTICIPANTS_TABLE', 'participants')
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    with mock_aws():
        participants = create_pk_sk_table('participants')
        participants.put_item(Item={**SETTINGS_KEY, 'company_domains': ['example.com']})
        participants.put_item(Item={**BOARD_AUDIENCE_KEY, **_audience(company=True)})
        workspaces = create_pk_sk_table('workspaces')
        for workspace_id, status in ((WS_A, 'active'), (WS_B, 'deleting')):
            workspaces.put_item(Item={**workspace_meta_key(workspace_id), 'status': status})
        for slug, workspace_id, extra in (('team-a', WS_A, {}), ('team-b', WS_B, {}), ('team-gone', WS_GONE, {}),
                                          ('team-odd', 'not-a-workspace', {}),
                                          ('team-c', WS_A, {'deleted_at': '2026-12-01T00:00:00Z'})):
            workspaces.put_item(Item={'pk': f'SLUG#{slug}', 'sk': 'META', 'workspace_id': workspace_id,
                                      'created_at': 'x', **extra})
        for name in ('_table', '_projects', '_workspaces'):
            monkeypatch.setattr(board_triggers, name, None)
        yield participants
    for name in ('_table', '_projects', '_workspaces'):
        monkeypatch.setattr(board_triggers, name, None)


def _put_rows(participants: Any, workspace_id: str, audience: dict[str, Any] | None,
              domains: list[str] | None = None) -> None:
    scope = WorkspaceScope(workspace_id)
    if audience is not None:
        participants.put_item(Item={**board_audience_key(workspace=scope), **audience})
    if domains is not None:
        participants.put_item(Item={**settings_key(workspace=scope), 'company_domains': domains})


def _admitted(email: str = PARTNER, **metadata: object) -> bool:
    event = {'triggerSource': 'PreSignUp_SignUp', 'response': {},
             'request': {'userAttributes': {'email': email}, 'clientMetadata': metadata}}
    try:
        board_triggers.pre_sign_up_handler(event, None)
    except board_triggers.SignUpRefusedError:
        return False
    return True


def _recording(table: Any, calls: list[dict[str, Any]]) -> type:
    class Recording:
        def get_item(self, **request: Any) -> dict:
            calls.append(request)
            return table.get_item(**request)

    return Recording


@pytest.fixture
def workspace_reads(tables, monkeypatch) -> list[dict[str, Any]]:  # noqa: ARG001 - in tables' moto
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(board_triggers, 'get_workspaces_table', _recording(board_triggers.get_workspaces_table(), calls))
    return calls


@pytest.fixture
def participant_reads(tables, monkeypatch) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(board_triggers, 'get_table', _recording(tables, calls))
    return calls


def test_the_named_workspaces_boards_admit_what_the_deployments_refuse(tables, workspace_reads, participant_reads):
    """The deployment's rows first (they refuse), then the guard, the status and the workspace's own two rows."""
    _put_rows(tables, WS_A, _audience(company=True, domains=['partner.example']))
    assert _admitted(board_workspace='team-a')
    assert workspace_reads == [{'Key': {'pk': 'SLUG#team-a', 'sk': 'META'}, **GUARD_READ},
                                   {'Key': workspace_meta_key(WS_A), 'ConsistentRead': True,
                                    'ProjectionExpression': '#pk, #sk, #status',
                                    'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#status': 'status'}}]
    assert [call['Key'] for call in participant_reads] == [SETTINGS_KEY, BOARD_AUDIENCE_KEY,
                                                           {'pk': f'WS#{WS_A}#SETTINGS', 'sk': 'board_audience'},
                                                           {'pk': f'WS#{WS_A}#SETTINGS', 'sk': 'engagement'}]
    assert all(call['ConsistentRead'] is True for call in participant_reads)
    assert _admitted() is False


def test_a_list_board_alone_never_reads_the_workspaces_company_domains(tables, participant_reads):
    _put_rows(tables, WS_A, _audience(domains=['partner.example']), domains=['partner.example'])
    assert (_admitted(board_workspace='team-a'), _admitted('bo@other.example', board_workspace='team-a')) == (True, False)
    workspace_keys = [call['Key'] for call in participant_reads if call['Key']['pk'] != 'SETTINGS']
    assert workspace_keys == [{'pk': f'WS#{WS_A}#SETTINGS', 'sk': 'board_audience'}] * 2


def test_a_workspace_admits_only_its_own_audience(tables):
    _put_rows(tables, WS_A, _audience(emails=['ann@elsewhere.example']))
    _put_rows(tables, WS_B, _audience(anyone=True))
    assert (_admitted('ann@elsewhere.example', board_workspace='team-a'),
            _admitted(board_workspace='team-a')) == (True, False)


def test_a_company_board_in_a_workspace_reads_the_workspaces_own_domains(tables):
    """The workspace's company domains, never the deployment's (example.com); none saved there admits nobody."""
    _put_rows(tables, WS_A, _audience(company=True))
    assert _admitted('ann@example.com', board_workspace='team-a')  # the deployment's own board admits it
    assert _admitted('bo@team.example', board_workspace='team-a') is False
    _put_rows(tables, WS_A, None, domains=['team.example'])
    assert _admitted('bo@team.example', board_workspace='team-a')


def test_a_workspace_with_no_audience_row_admits_nobody_not_even_its_company_domains(tables, participant_reads):
    """Its boards were made before 7.511.00 wrote the row: unlike the deployment before boards, its company domains do
    not decide, and they are never read."""
    _put_rows(tables, WS_A, None, domains=['team.example'])
    assert _admitted('bo@team.example', board_workspace='team-a') is False
    assert [call['Key'] for call in participant_reads[2:]] == [{'pk': f'WS#{WS_A}#SETTINGS', 'sk': 'board_audience'}]


@pytest.mark.parametrize(('slug', 'reads'), [('team-b', 2), ('team-gone', 2), ('team-odd', 1), ('team-c', 1),
                                             ('team-none', 1)],
                         ids=['deleting', 'meta-gone', 'not-a-workspace-id', 'slug-deleted', 'no-guard'])
def test_a_workspace_that_cannot_be_used_admits_nobody_and_its_rows_are_never_read(tables, workspace_reads,
                                                                                   participant_reads, slug, reads):
    """A guard naming no workspace id, a deleted one or none stops at the guard; an id not active, at its status."""
    for workspace_id in (WS_A, WS_B, WS_GONE):
        _put_rows(tables, workspace_id, _audience(anyone=True))
    assert _admitted(board_workspace=slug) is False
    assert len(workspace_reads) == reads
    assert [call['Key'] for call in participant_reads] == [SETTINGS_KEY, BOARD_AUDIENCE_KEY]


@pytest.mark.parametrize('slug', ['api', 'Team-A', 'a', '-team', 'team-a#x', 'x' * 41, 7, None, ['team-a']],
                         ids=['platform', 'upper', 'short', 'dash-first', 'hash', 'long', 'int', 'none', 'list'])
def test_a_slug_no_workspace_may_have_reads_nothing_of_the_workspaces(tables, workspace_reads, slug):
    _put_rows(tables, WS_A, _audience(anyone=True))
    assert _admitted(board_workspace=slug) is False
    assert workspace_reads == []


def test_the_deployments_boards_still_admit_when_a_workspace_is_named(workspace_reads):
    """Adding a workspace never narrows: the deployment's company board admits example.com, no workspace read."""
    assert _admitted('ann@example.com', board_workspace='team-b')
    assert workspace_reads == []


def test_no_workspaces_table_reads_no_workspace(tables, monkeypatch):
    _put_rows(tables, WS_A, _audience(anyone=True))
    monkeypatch.delenv('WORKSPACES_TABLE')
    assert _admitted(board_workspace='team-a') is False


@pytest.mark.parametrize('slug', ['team-a', 'default', 'a1b', 'ab', 'z' * 40, 'z' * 41, *sorted(PLATFORM_SLUGS),
                                  'Team', '-ab', 'ab-', 'a_b'])
def test_the_bundles_slug_rule_is_the_workspaces(slug):
    assert board_triggers.is_board_workspace_slug(slug) is is_workspace_slug(slug)


def test_the_bundles_spelled_keys_are_the_stores():
    scope = WorkspaceScope(WS_A)
    assert board_triggers.slug_guard_key('team-a') == {'pk': f'{SLUG_PARTITION_PREFIX}team-a', 'sk': LOOKUP_SORT_KEY}
    assert board_triggers.workspace_settings_key(WS_A) == settings_key(workspace=scope)
    assert board_triggers.workspace_board_audience_key(WS_A) == board_audience_key(workspace=scope)
