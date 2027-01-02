"""The plugin ingestion tick skips its deployment-wide run while the migration's freeze is set (3h-M3s-1,
docs/multi-workspace.md "The scheduled jobs"): the fan-out to the workspaces still runs, first; a freeze that cannot
be read raises. A workspace's run reads neither; a deployment-wide run that is not the tick reads both and is refused
once moved (7.585.00). With the real freeze read, which plugins/conftest.py otherwise stands in for."""
import importlib
import sys
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import cast
from unittest.mock import MagicMock, call, patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor
from _shared.test.workspace_fixtures import EVENTS_NAMING_NO_WORKSPACE, SCHEDULED_TICK, ws_event
from shared.exceptions import ConfigurationError

#: The real read, taken before plugins/conftest.py's autouse stand-in replaces it for each test.
REAL_DEPLOYMENT_FROZEN = base_ingestor._deployment_frozen
FROZEN = {'status': 'skipped', 'reason': 'deployment_frozen'}
FREEZE_READ = call(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk')


@pytest.fixture
def workspaces(monkeypatch):
    """voc-workspaces as a double behind the real read: its ``get_item`` answers the freeze row or none."""
    monkeypatch.setattr(base_ingestor, '_deployment_frozen', REAL_DEPLOYMENT_FROZEN)
    monkeypatch.setattr(base_ingestor, 'WORKSPACES_TABLE', 'test-workspaces')
    with patch('_shared.base_ingestor.get_dynamodb_resource') as dynamo:
        table = dynamo.return_value.Table.return_value
        table.get_item.return_value = {}
        yield table


def _frozen(table: MagicMock) -> None:
    table.get_item.return_value = {'Item': {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}}


def _tick(run: MagicMock, workspaces: MagicMock, order: MagicMock | None = None) -> tuple[object, list, MagicMock]:
    """The tick through ``run_in_workspace``: its result, the order of the fan-out, the freeze read and ``run``, and
    the metrics double."""
    order = MagicMock() if order is None else order
    order.attach_mock(run, 'run')
    order.attach_mock(workspaces.get_item, 'get_item')
    with patch('_shared.base_ingestor.fan_out_once') as fan_out, patch.object(base_ingestor, 'metrics') as metrics:
        order.attach_mock(fan_out, 'fan_out_once')
        result = base_ingestor.run_in_workspace(dict(SCHEDULED_TICK), run)
    return result, order.mock_calls, metrics


FAN_OUT = call.fan_out_once('test_source', SCHEDULED_TICK)
READ = call.get_item(**FREEZE_READ.kwargs)
#: The cut-over's mark, read when no freeze is set (shared/migration_mark.py ``deployment_branch_closed``, 7.581.00).
#: Its key and its read written out, as the freeze's above, not imported: deliberate wire pins (the GetItem a role's
#: grant allows, lib/stacks/ingestion-roles.ts).
MARK = {'pk': 'MIGRATION#mark', 'sk': 'mark'}
MARK_READ = call.get_item(Key=MARK, ConsistentRead=True, ProjectionExpression='#a0, #a1, #a2',
                          ExpressionAttributeNames={'#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to'})


def test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run(workspaces):
    _frozen(workspaces)
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'logger') as logger:
        result, order, metrics = _tick(run, workspaces)
    logger.info.assert_called_once_with(
        "Scheduled tick's deployment-wide run skipped: the migration's freeze is set",
        extra={'plugin_id': 'test_source'})
    assert result == FROZEN
    assert order == [FAN_OUT, READ]  # the workspaces ran first, then the read; run() never did
    metrics.add_metric.assert_called_once_with(name='IngestorDeploymentFrozen', unit='Count', value=1)
    # The table read is voc-workspaces (WORKSPACES_TABLE), through the ingest table's resource.
    resource = cast(MagicMock, base_ingestor.get_dynamodb_resource)  # patched by the fixture
    assert resource.return_value.Table.call_args == call('test-workspaces')


def test_without_the_freeze_the_tick_fans_out_then_runs_as_before(workspaces):
    run = MagicMock(return_value={'status': 'success', 'items_processed': 3})
    result, order, metrics = _tick(run, workspaces)
    assert result == {'status': 'success', 'items_processed': 3}
    assert order == [FAN_OUT, READ, MARK_READ, call.run(None)]
    metrics.add_metric.assert_not_called()


def test_once_moved_the_tick_fans_out_then_skips_its_deployment_wide_run(workspaces):
    """7.581.00: a mark and no freeze; default is one of the fan-out's workspaces, the old keys are not written."""
    marked = {'Item': {**MARK, 'migrated_to': 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'}}
    workspaces.get_item.side_effect = lambda **read: marked if read['Key'] == MARK else {}
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'logger') as logger:
        result, order, metrics = _tick(run, workspaces)
    assert result == {'status': 'skipped', 'reason': 'deployment_moved'}
    assert order == [FAN_OUT, READ, MARK_READ]
    metrics.add_metric.assert_called_once_with(name='IngestorDeploymentFrozen', unit='Count', value=1)
    logger.info.assert_called_once_with(
        "Scheduled tick's deployment-wide run skipped: the deployment moved into default",
        extra={'plugin_id': 'test_source'})


def test_a_mark_that_cannot_be_read_raises_after_the_fan_out_and_nothing_runs(workspaces):
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    workspaces.get_item.side_effect = [{}, error]
    order = MagicMock()
    with pytest.raises(ClientError):
        _tick(MagicMock(), workspaces, order)
    assert order.mock_calls == [FAN_OUT, READ, MARK_READ]


def test_a_freeze_that_cannot_be_read_raises_after_the_fan_out_and_nothing_runs(workspaces):
    """The workspaces still ran on this delivery; Lambda's asynchronous retry carries the same event id: it finds the
    tick's claim (no second fan-out) and reads the freeze again."""
    workspaces.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}},
                                                  'GetItem')
    order = MagicMock()
    with pytest.raises(ClientError):
        _tick(MagicMock(), workspaces, order)
    assert order.mock_calls == [FAN_OUT, READ]


def test_a_tick_without_the_workspaces_table_cannot_tell_and_raises_after_the_fan_out(workspaces, monkeypatch):
    monkeypatch.setattr(base_ingestor, 'WORKSPACES_TABLE', '')
    order = MagicMock()
    with pytest.raises(ConfigurationError, match="migration's freeze or the mark"):
        _tick(MagicMock(), workspaces, order)
    assert order.mock_calls == [FAN_OUT]


#: Every plugin with an ingestor (a folder with a manifest.json and ingestor/handler.py): M1 counts each one's tick
#: rule as skipping (scripts/workspaces/migration_quiet.py ``ingest_schedule_names``), so each handler must skip.
PLUGINS = sorted(folder.name for folder in Path(__file__).resolve().parents[2].iterdir()
                 if not folder.name.startswith('_') and (folder / 'manifest.json').is_file())


class _Context:
    """The Lambda context the handlers' decorators and the app reviews' parts read."""

    function_name = 'voc-ingestor-test'
    memory_limit_in_mb = 512
    invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789012:function:voc-ingestor-test'
    aws_request_id = 'req-1'

    @staticmethod
    def get_remaining_time_in_millis() -> int:
        return 600_000


def test_the_plugins_are_the_ones_m1_counts():
    """M1's schedules check (scripts/workspaces/migration_quiet.py ``ingest_schedule_names``) counts exactly these
    plugins' tick rules as skipping, the ones each tested below to skip: red if M1 left one out (its tick read as a
    schedule that does not skip) or counted one that is not a plugin here (a tick taken as skipping untested)."""
    from shared.test.repo_paths import load_module_from_path, repo_root

    quiet = load_module_from_path('migration_quiet', repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py')
    assert PLUGINS
    assert quiet.ingest_schedule_names() == frozenset(quiet.ingest_schedule_name(plugin) for plugin in PLUGINS)


@pytest.mark.parametrize('plugin', PLUGINS)
def test_every_plugins_handler_skips_its_tick_while_frozen_and_builds_nothing(plugin, monkeypatch):
    """Through the plugin's real ``lambda_handler``: the fan-out, then the skip; no ingestor is built or run."""
    monkeypatch.setattr(base_ingestor, '_deployment_frozen', lambda: 'frozen')
    with _plugin_handler(plugin) as handler, patch('_shared.base_ingestor.fan_out_once') as fan_out, \
            patch.object(base_ingestor.BaseIngestor, '__init__', side_effect=AssertionError('built')) as built:
        assert handler.lambda_handler(dict(SCHEDULED_TICK), _Context()) == FROZEN
    fan_out.assert_called_once()
    built.assert_not_called()


@contextmanager
def _plugin_handler(plugin: str) -> Generator[ModuleType, None, None]:
    """The plugin's handler imported as its Lambda does: its ingestor folder first on the path, so its flat sibling
    modules (two plugins ship same-named ones) resolve there; the module table (every module this import added
    dropped, every one it replaced back) and the path as they were after, so no other test meets this import's
    copies."""
    folder = Path(__file__).resolve().parents[2] / plugin / 'ingestor'
    names = {f'{plugin}.ingestor.handler', *(module.stem for module in folder.glob('*.py'))}
    saved_path, before = list(sys.path), dict(sys.modules)
    for name in names:
        sys.modules.pop(name, None)
    sys.path.insert(0, str(folder))
    try:
        yield importlib.import_module(f'{plugin}.ingestor.handler')
    finally:
        imported = {name: module for name, module in sys.modules.items() if before.get(name) is not module}
        sys.modules.clear()
        sys.modules.update(before)
        sys.path[:] = saved_path
        # A package that was there keeps its own submodule attribute, never this import's copy.
        for name, module in imported.items():
            parent_name, _, child = name.rpartition('.')
            parent = before.get(parent_name)
            if parent is not None and getattr(parent, child, None) is module:
                if name in before:
                    setattr(parent, child, before[name])
                else:
                    delattr(parent, child)


@pytest.mark.parametrize('event', [ws_event(), ws_event(execution_id='exec-7')],
                         ids=['workspace-tick', 'workspace-run-now'])
def test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before(workspaces, event):
    """A workspace's run (the fan-out's, a Run now in one) is never the deployment's branch."""
    _frozen(workspaces)
    run = MagicMock(return_value={'status': 'success'})
    with patch('_shared.base_ingestor.fan_out_once') as fan_out:
        assert base_ingestor.run_in_workspace(dict(event), run) == {'status': 'success'}
    run.assert_called_once()
    fan_out.assert_not_called()
    workspaces.get_item.assert_not_called()


# 7.585.00 (the route split's slice C2, Q10): a deployment-wide run that is not the tick (an S3 upload outside any
# ``ws/{ws}/`` folder, the S3 import API's reprocess or a Run now naming no workspace) reads the freeze, then the
# mark: once moved it is refused with nothing built, read or written; while frozen it runs as before (default 4).
MOVED = {'status': 'refused', 'reason': 'deployment_moved'}
#: The deployment-wide events (each test writes its parametrize mark itself, so the feature gate reads its ids).
DEPLOYMENT_WIDE_EVENTS = [*EVENTS_NAMING_NO_WORKSPACE, None]


def _moved(table: MagicMock) -> None:
    marked = {'Item': {**MARK, 'migrated_to': 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'}}
    table.get_item.side_effect = lambda **read: marked if read['Key'] == MARK else {}


@pytest.mark.parametrize('event', DEPLOYMENT_WIDE_EVENTS, ids=['upload-or-empty', 'run-now', 'no-mapping'])
def test_once_moved_a_deployment_wide_run_is_refused_and_nothing_runs(workspaces, event):
    _moved(workspaces)
    run = MagicMock(return_value={'status': 'success'})
    order = MagicMock()
    order.attach_mock(run, 'run')
    order.attach_mock(workspaces.get_item, 'get_item')
    with patch.object(base_ingestor, 'logger') as logger, patch.object(base_ingestor, 'metrics') as metrics, \
            patch('_shared.base_ingestor.fan_out_once') as fan_out:
        assert base_ingestor.run_in_workspace(event, run) == MOVED
    assert order.mock_calls == [READ, MARK_READ]  # the freeze, then the mark; run() never
    fan_out.assert_not_called()
    metrics.add_metric.assert_called_once_with(name='IngestorDeploymentMoved', unit='Count', value=1)
    # The line names the run (a Run now's execution id; an upload's object keys: the S3 import's test), never content.
    named = {'execution_id': event['execution_id']} if isinstance(event, dict) and 'execution_id' in event else {}
    logger.warning.assert_called_once_with(
        "Deployment-wide run refused: the deployment moved into default; nothing else was read or written",
        extra={'plugin_id': 'test_source', **named})


def _upload_refusal_extra(keys) -> dict:
    """An upload of the S3 objects ``keys`` (as S3 encodes them) refused as the deployment moved: its line's extra."""
    records = [{'eventSource': 'aws:s3', 's3': {'bucket': {'name': 'b'}, 'object': {'key': key}}} for key in keys]
    with patch.object(base_ingestor, 'logger') as logger, patch.object(base_ingestor, 'metrics'):
        assert base_ingestor.run_in_workspace({'Records': records}, MagicMock()) == MOVED
    return logger.warning.call_args.kwargs['extra']


def test_the_refusal_names_each_upload_object_by_its_decoded_key(workspaces):
    _moved(workspaces)
    assert _upload_refusal_extra(('reviews/june+1.csv', 'reviews/a%2Bb.json')) == {
        'plugin_id': 'test_source', 'objects': ['reviews/june 1.csv', 'reviews/a+b.json']}


@pytest.mark.parametrize(('count', 'unnamed'), [(50, {}), (53, {'objects_not_named': 3})], ids=['cap', 'past-the-cap'])
def test_the_refusal_names_at_most_fifty_objects_and_counts_the_rest(workspaces, count, unnamed):
    """7.586.00 (C2's review nit): past the cap the line says how many keys it left out, never silently."""
    _moved(workspaces)
    keys = [f'reviews/{n}.csv' for n in range(count)]
    assert _upload_refusal_extra(keys) == {'plugin_id': 'test_source', 'objects': keys[:50], **unnamed}


@pytest.mark.parametrize('event', DEPLOYMENT_WIDE_EVENTS, ids=['upload-or-empty', 'run-now', 'no-mapping'])
def test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read(workspaces, event):
    """Default 4: no new refusal during the freeze (its write refusals are the API's, M3-2; a late object is step
    7's to find)."""
    _frozen(workspaces)
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'metrics') as metrics:
        assert base_ingestor.run_in_workspace(event, run) == {'status': 'success'}
    run.assert_called_once_with(None)
    assert workspaces.get_item.mock_calls == [FREEZE_READ]
    metrics.add_metric.assert_not_called()


def test_with_no_freeze_and_no_mark_a_deployment_wide_run_runs_as_before(workspaces):
    run = MagicMock(return_value={'status': 'success'})
    assert base_ingestor.run_in_workspace({}, run) == {'status': 'success'}
    run.assert_called_once_with(None)
    assert workspaces.get_item.mock_calls == [FREEZE_READ, call(**MARK_READ.kwargs)]


@pytest.mark.parametrize('failing', ['freeze', 'mark'])
def test_a_read_that_fails_raises_and_the_deployment_wide_run_does_not_run(workspaces, failing):
    error = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    workspaces.get_item.side_effect = error if failing == 'freeze' else [{}, error]
    run = MagicMock()
    with pytest.raises(ClientError):
        base_ingestor.run_in_workspace({}, run)
    run.assert_not_called()


def test_a_deployment_wide_run_without_the_workspaces_table_cannot_tell_and_raises(workspaces, monkeypatch):
    monkeypatch.setattr(base_ingestor, 'WORKSPACES_TABLE', '')
    run = MagicMock()
    with pytest.raises(ConfigurationError, match="migration's freeze or the mark"):
        base_ingestor.run_in_workspace({}, run)
    run.assert_not_called()
    workspaces.get_item.assert_not_called()


# 8.00.00 (G32): a deployment born on workspaces (-c workspacesNative=true: PROJECTS_RESOLVE=true on every Lambda,
# shared/workspaces_native.py) has no deployment-wide data path: its tick fans out and skips the deployment's run, and
# any other run that names no workspace is refused, each before any read (no freeze, no mark).
NATIVE_SKIPPED = {'status': 'skipped', 'reason': 'workspaces_native'}
NATIVE_REFUSED = {'status': 'refused', 'reason': 'workspaces_native'}


@pytest.fixture
def native(monkeypatch):
    monkeypatch.setenv('PROJECTS_RESOLVE', 'true')


@pytest.mark.usefixtures('native')
def test_on_workspaces_the_tick_fans_out_then_skips_the_deployment_wide_run_reading_nothing(workspaces):
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'logger') as logger:
        result, order, metrics = _tick(run, workspaces)
    assert result == NATIVE_SKIPPED
    assert order == [FAN_OUT]  # the workspaces ran; no freeze or mark read, run() never
    metrics.add_metric.assert_called_once_with(name='IngestorDeploymentNative', unit='Count', value=1)
    logger.info.assert_called_once_with("Scheduled tick's deployment-wide run skipped: the deployment is on workspaces",
                                        extra={'plugin_id': 'test_source'})


@pytest.mark.usefixtures('native')
@pytest.mark.parametrize('event', DEPLOYMENT_WIDE_EVENTS, ids=['upload-or-empty', 'run-now', 'no-mapping'])
def test_on_workspaces_a_run_naming_no_workspace_is_refused_before_any_read(workspaces, event):
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'logger') as logger, patch.object(base_ingestor, 'metrics') as metrics, \
            patch('_shared.base_ingestor.fan_out_once') as fan_out:
        assert base_ingestor.run_in_workspace(event, run) == NATIVE_REFUSED
    run.assert_not_called()
    fan_out.assert_not_called()
    workspaces.get_item.assert_not_called()
    metrics.add_metric.assert_called_once_with(name='IngestorDeploymentNative', unit='Count', value=1)
    named = {'execution_id': event['execution_id']} if isinstance(event, dict) and 'execution_id' in event else {}
    logger.warning.assert_called_once_with(
        "Deployment-wide run refused: the deployment is on workspaces; nothing else was read or written",
        extra={'plugin_id': 'test_source', **named})


@pytest.mark.parametrize('value', ['True', 'true ', '', 'false'])
@pytest.mark.usefixtures('workspaces')
def test_only_the_switchs_one_value_closes_the_deployment_wide_path(monkeypatch, value):
    monkeypatch.setenv('PROJECTS_RESOLVE', value)
    run = MagicMock(return_value={'status': 'success'})
    with patch.object(base_ingestor, 'metrics'):
        assert base_ingestor.run_in_workspace(None, run) == {'status': 'success'}
    run.assert_called_once_with(None)
