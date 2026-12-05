"""A workspace's hard delete releases its inbox's claim (E1; shared/ws_repo.py ``WorkspaceControlRows.
delete_inbox_claim``, jobs/workspace_delete/sweeps.py's last control stage) and sweeps its inbox's caps and counters.

The claim ``INBOX#{slug}`` / ``META`` goes only when it names this workspace: one naming another workspace is
``OutOfScopeError`` and kept, an absent one is done. The stage runs last, so a delete begun before it keeps its stage
numbers; a job with no slug releases nothing.
"""
from __future__ import annotations

from unittest.mock import MagicMock

import boto3
import pytest
from moto import mock_aws

from jobs.workspace_delete import sweeps
from shared import email_intake_settings as inbox
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import OutOfScopeError, WorkspaceControlRows, WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
A = WorkspaceScope(WS)


@pytest.fixture
def control():
    with mock_aws():
        create_pk_sk_table('voc-workspaces')
        yield boto3.resource('dynamodb', region_name='us-east-1').Table('voc-workspaces')


def _rows(table) -> set[tuple[str, str]]:
    return {(row['pk'], row['sk']) for row in table.scan()['Items']}


def test_the_claim_naming_this_workspace_is_released(control):
    control.put_item(Item={'pk': 'INBOX#acme', 'sk': 'META', 'workspace_id': WS})
    WorkspaceControlRows(A, control).delete_inbox_claim('Acme')
    assert _rows(control) == set()


def test_a_claim_of_another_workspace_is_refused_and_kept(control):
    control.put_item(Item={'pk': 'INBOX#acme', 'sk': 'META', 'workspace_id': OTHER_WS})
    with pytest.raises(OutOfScopeError):
        WorkspaceControlRows(A, control).delete_inbox_claim('acme')
    assert _rows(control) == {('INBOX#acme', 'META')}


def test_an_absent_claim_is_done(control):
    WorkspaceControlRows(A, control).delete_inbox_claim('acme')
    assert _rows(control) == set()


@pytest.mark.parametrize('local', ['', 'a#b', 'a@b'])
def test_a_local_part_of_another_shape_is_refused_before_any_call(local):
    table = MagicMock()
    with pytest.raises(ValueError, match='plain inbox local part'):
        WorkspaceControlRows(A, table).delete_inbox_claim(local)
    assert table.mock_calls == []


def test_the_claims_stage_is_the_last_control_stage():
    assert sweeps._CONTROL_STAGES[-1] is sweeps._inbox_claim


def test_a_job_with_no_slug_releases_nothing():
    ctx = MagicMock()
    ctx.job = {}
    sweeps._inbox_claim(ctx)
    ctx.control.delete_inbox_claim.assert_not_called()


def test_a_jobs_slug_is_released():
    ctx = MagicMock()
    ctx.job = {'slug': 'acme'}
    ctx.control = WorkspaceControlRows(A, MagicMock())
    released: list[str] = []
    ctx.control.delete_inbox_claim = released.append   # type: ignore[method-assign]
    sweeps._inbox_claim(ctx)
    assert released == ['acme']


def test_the_inboxs_caps_and_counters_are_swept_with_the_settings():
    ctx = MagicMock()
    ctx.scope = A
    partitions = set(sweeps._settings(ctx))
    assert inbox.workspace_config_key(WS)['pk'] in partitions
    assert inbox.workspace_stats_key(WS, '2026-12-04')['pk'] in partitions
