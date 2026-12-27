"""shared/project_object_retry.py (8.00.00, G100): a deleted project's objects that S3 refused to delete are recorded
on its META tombstone and retried on the projects API's twin, which records the outcome (moto)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from shared import project_object_retry as retry
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, project_meta_key
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import WorkspaceContext
from shared.ws_repo import WorkspaceScope

PROJECT: Final = 'proj_gone_000001'
WS: Final = 'ws_01JZ0000000000000000000000'
CONTEXT: Final = WorkspaceContext(ws=WS, role='admin', name='Acme', slug='acme', platform_admin=False)
TWIN: Final = 'voc-projects-assist'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-projects', boto3.resource('dynamodb', region_name='us-east-1'))


@pytest.fixture
def invoke(monkeypatch) -> Iterator[MagicMock]:
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', TWIN)
    with patch.object(retry, 'invoke_lambda_async') as invoked:
        yield invoked


@pytest.fixture
def slept(monkeypatch) -> list[float]:
    waits: list[float] = []
    monkeypatch.setattr(retry, '_sleep', waits.append)
    return waits


def _tombstone(table: Any, scope: WorkspaceScope | None = None, **fields: Any) -> dict[str, str]:
    key = project_meta_key(PROJECT, workspace=scope)
    table.put_item(Item={**key, 'project_id': PROJECT, 'status': 'deleting', PROJECT_DELETION_ATTRIBUTE: '2026-12-27',
                         **fields})
    return key


def _meta(table: Any, key: dict[str, str]) -> dict[str, Any]:
    return table.get_item(Key=key, ConsistentRead=True)['Item']


class TestAfterTheDeletesSweep:
    def test_nothing_refused_writes_nothing_and_starts_nothing(self, table, invoke):
        key = _tombstone(table)
        retry.after_sweep(table, PROJECT, ['per_1'], {'prototypes': 0, 'product_docs': 0, 'avatars': 0},
                          workspace=None, source=None)
        assert retry.OBJECTS_LEFT not in _meta(table, key)
        invoke.assert_not_called()

    def test_what_was_refused_is_recorded_and_the_retry_starts_on_the_twin(self, table, invoke):
        key = _tombstone(table)
        retry.after_sweep(table, PROJECT, ['per_1'], {'prototypes': 0, 'product_docs': 2, 'avatars': 1},
                          workspace=None, source=None)
        assert _meta(table, key)[retry.OBJECTS_LEFT] == {'product_docs': 2, 'avatars': 1}
        invoke.assert_called_once_with(TWIN, {'action': retry.RETRY_ACTION, 'project_id': PROJECT,
                                              'persona_ids': ['per_1']})

    def test_a_workspace_project_s_retry_names_its_workspace(self, table, invoke):
        scope = WorkspaceScope(WS)
        key = _tombstone(table, scope)
        retry.after_sweep(table, PROJECT, [], {'product_docs': 1}, workspace=scope, source=CONTEXT)
        assert _meta(table, key)[retry.OBJECTS_LEFT] == {'product_docs': 1}
        assert invoke.call_args.args[1]['workspace_id'] == WS

    def test_a_workspace_project_with_no_membership_to_name_it_starts_no_retry(self, table, invoke):
        scope = WorkspaceScope(WS)
        key = _tombstone(table, scope)
        retry.after_sweep(table, PROJECT, [], {'product_docs': 1}, workspace=scope, source=None)
        assert _meta(table, key)[retry.OBJECTS_LEFT] == {'product_docs': 1}
        invoke.assert_not_called()

    def test_a_retry_that_cannot_start_never_fails_the_delete(self, table, invoke):
        key = _tombstone(table)
        invoke.side_effect = RuntimeError('throttled')
        retry.after_sweep(table, PROJECT, [], {'prototypes': 1}, workspace=None, source=None)
        assert _meta(table, key)[retry.OBJECTS_LEFT] == {'prototypes': 1}


class TestTheTwin:
    def _event(self, **fields: Any) -> dict[str, Any]:
        return {'action': retry.RETRY_ACTION, 'project_id': PROJECT, 'persona_ids': ['per_1'], **fields}

    def test_it_is_the_twin_s_event_and_never_a_request(self):
        assert retry.is_retry_event(self._event())
        assert not retry.is_retry_event({**self._event(), 'httpMethod': 'POST'})

    def test_a_sweep_that_clears_on_a_later_try_records_the_project_clear(self, table, slept):
        key = _tombstone(table, objects_left={'product_docs': 2})
        answers = iter([{'product_docs': 1}, {'product_docs': 0, 'prototypes': 0}])
        sweep = MagicMock(side_effect=lambda *_args: next(answers))

        assert retry.run(self._event(), sweep, table) == {'status': 'cleared'}

        sweep.assert_called_with(PROJECT, ['per_1'], None)
        assert slept == list(retry.BACKOFF_SECONDS[:2])
        meta = _meta(table, key)
        assert (retry.OBJECTS_LEFT in meta, retry.OBJECTS_CLEARED_AT in meta) == (False, True)

    @pytest.mark.usefixtures('slept')
    def test_objects_still_left_after_every_try_are_recorded(self, table):
        key = _tombstone(table, objects_left={'product_docs': 2})
        sweep = MagicMock(return_value={'product_docs': 1})

        assert retry.run(self._event(), sweep, table) == {'status': 'left', retry.OBJECTS_LEFT: {'product_docs': 1}}

        assert sweep.call_count == len(retry.BACKOFF_SECONDS)
        meta = _meta(table, key)
        assert (meta[retry.OBJECTS_LEFT], retry.OBJECTS_RETRIED_AT in meta) == ({'product_docs': 1}, True)

    @pytest.mark.usefixtures('slept')
    def test_a_workspace_s_event_sweeps_and_records_in_that_workspace(self, table):
        scope = WorkspaceScope(WS)
        key = _tombstone(table, scope, objects_left={'avatars': 1})
        sweep = MagicMock(return_value={})
        assert retry.run(self._event(workspace_id=WS), sweep, table) == {'status': 'cleared'}
        assert sweep.call_args.args[2] == scope
        assert retry.OBJECTS_LEFT not in _meta(table, key)

    @pytest.mark.usefixtures('slept')
    def test_a_live_project_is_never_swept(self, table):
        table.put_item(Item={**project_meta_key(PROJECT, workspace=None), 'status': 'active'})
        sweep = MagicMock()
        assert retry.run(self._event(), sweep, table) == {'status': 'skipped'}
        sweep.assert_not_called()

    @pytest.mark.parametrize('fields', [
        {'project_id': 'bad id!'}, {'project_id': None}, {'persona_ids': 'per_1'}, {'persona_ids': [1]},
        {'workspace_id': 'not-a-workspace'},
    ])
    @pytest.mark.usefixtures('slept')
    def test_an_event_of_another_shape_is_ignored(self, table, fields):
        sweep = MagicMock()
        assert retry.run(self._event(**fields), sweep, table) == {'status': 'ignored'}
        sweep.assert_not_called()
