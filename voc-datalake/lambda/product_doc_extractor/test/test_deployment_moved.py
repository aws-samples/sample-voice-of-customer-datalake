"""Once the deployment moved, a deployment upload (``projects/...``) is refused and kept (7.585.00, the route split's
slice C2, Q10; docs/multi-workspace.md "The cut-over mark").

M3's cut-over moves the deployment into default (the mark, ``MIGRATION#mark``, with M3's freeze row gone). From then
on an object under the deployment's ``projects/`` is not extracted: nothing is written (no record update, no text),
one line is logged and counted, and the object stays where it is. A workspace's upload (``ws/{ws}/...``) still goes;
while M3's freeze stands nothing changes (default 4: a late object is step 7's to find); a freeze or a mark that
cannot be read raises out of the handler before any record is touched, so Lambda retries the event (never read as
not moved). The reads are the stdlib copies of shared/'s, held to them
here (``test_the_reads_are_shareds``).
"""
from __future__ import annotations

import inspect
import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock

import pytest
from moto import mock_aws

from shared import migration_freeze, migration_mark

from .conftest import TEST_BUCKET, TEST_PROJECTS_TABLE, TEST_WORKSPACES_TABLE
from .test_workspace_uploads import _World as UploadsWorld

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PROJECT = 'proj_20261213101500_a1b2c3d4'
DOC = '0123456789abcdef'
BODY = b'# Checkout\n\nThe pay button sits under the basket.\n'
RAW_KEY = f'projects/{PROJECT}/product_docs/raw/{DOC}.md'
EXTRACTED_KEY = f'projects/{PROJECT}/product_docs/extracted/{DOC}.txt'
DOC_KEY = {'pk': f'PROJECT#{PROJECT}', 'sk': f'PRODUCT_DOC#{DOC}'}
WS_RAW_KEY = f'ws/{WS}/{RAW_KEY}'
WS_EXTRACTED_KEY = f'ws/{WS}/{EXTRACTED_KEY}'
WS_DOC_KEY = {'pk': f'WS#{WS}#PROJECT#{PROJECT}', 'sk': f'PRODUCT_DOC#{DOC}'}
FREEZE_ROW = {'pk': 'MIGRATION#freeze', 'sk': 'freeze', 'holder': 'migration-m3-run'}
MARK_ROW = {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': WS}
REFUSAL = 'Refused a deployment upload: the deployment moved into a workspace; nothing was written'


def _event(key: str) -> dict[str, Any]:
    return {'Records': [{'eventName': 'ObjectCreated:Put',
                         's3': {'bucket': {'name': TEST_BUCKET}, 'object': {'key': key, 'size': len(BODY)}}}]}


def _doc(key: dict[str, str], raw_key: str) -> dict[str, Any]:
    return {**key, 'doc_id': DOC, 'filename': 'checkout.md', 'content_type': 'text/markdown', 'size_bytes': len(BODY),
            's3_raw_key': raw_key, 's3_extracted_key': None, 'status': 'pending', 'error': None,
            'extracted_chars': 0, 'created_at': '2026-12-13T10:15:00+00:00'}


class _World(UploadsWorld):
    """test_workspace_uploads.py's world (the raw bucket, voc-projects and voc-workspaces on moto), seeded with one
    deployment upload, and one workspace upload of an active workspace whose claim names it."""

    def __init__(self) -> None:
        super().__init__()
        for raw_key, key in ((RAW_KEY, DOC_KEY), (WS_RAW_KEY, WS_DOC_KEY)):
            self.s3.put_object(Bucket=TEST_BUCKET, Key=raw_key, Body=BODY)
            self.projects.put_item(Item=_doc(key, raw_key))
        self.projects.put_item(Item={'pk': f'PROJECT_ID#{PROJECT}', 'sk': 'CLAIM', 'workspace_id': WS})
        self.workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active'})

    def status(self, key: dict[str, str]) -> str:
        return str(self.projects.get_item(Key=key).get('Item', {}).get('status'))


@pytest.fixture
def world() -> Iterator[_World]:
    with mock_aws():
        yield _World()


@pytest.fixture
def moved(world: _World) -> _World:
    world.workspaces.put_item(Item=MARK_ROW)
    return world


def test_once_moved_a_deployment_upload_is_refused_nothing_is_written_and_the_object_is_kept(
        extractor, moved, json_logs):
    assert extractor.lambda_handler(_event(RAW_KEY)) == {'processed': 1}

    assert moved.objects() == sorted([RAW_KEY, WS_RAW_KEY])  # kept, and no text beside it
    assert moved.status(DOC_KEY) == 'pending'
    [line] = [line for line in json_logs() if line['message'] == REFUSAL]
    assert (line['level'], line['error_type'], line['s3_key']) == ('WARNING', 'deployment_moved', RAW_KEY)
    # Counted: an embedded-metric line (CloudWatch reads `_aws`), one ProductDocDeploymentMoved by the service.
    assert line['ProductDocDeploymentMoved'] == 1
    assert line['_aws']['CloudWatchMetrics'] == [{
        'Namespace': 'VoC', 'Dimensions': [['service']],
        'Metrics': [{'Name': 'ProductDocDeploymentMoved', 'Unit': 'Count'}]}]
    assert isinstance(line['_aws']['Timestamp'], int)
    assert line['service'] == 'voc-product-doc-extractor'


def test_a_malformed_mark_is_a_move_too(extractor, world):
    """Any mark row closes the deployment's branch (shared/migration_mark.py ``deployment_branch_closed``)."""
    world.workspaces.put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': 'not-a-workspace'})

    extractor.lambda_handler(_event(RAW_KEY))

    assert world.objects() == sorted([RAW_KEY, WS_RAW_KEY])
    assert world.status(DOC_KEY) == 'pending'


def test_once_moved_a_workspaces_upload_still_goes(extractor, moved):
    extractor.lambda_handler(_event(WS_RAW_KEY))

    assert moved.objects() == sorted([RAW_KEY, WS_RAW_KEY, WS_EXTRACTED_KEY])
    assert moved.status(WS_DOC_KEY) == 'ready'


@pytest.mark.parametrize('marked', [False, True], ids=['freeze', 'freeze-and-mark'])
def test_while_frozen_a_deployment_upload_is_extracted_as_before(extractor, world, json_logs, marked):
    """Default 4: no new refusal during the freeze; the mark is not what decides then."""
    world.workspaces.put_item(Item=FREEZE_ROW)
    if marked:
        world.workspaces.put_item(Item=MARK_ROW)

    extractor.lambda_handler(_event(RAW_KEY))

    assert world.objects() == sorted([RAW_KEY, WS_RAW_KEY, EXTRACTED_KEY])
    assert world.status(DOC_KEY) == 'ready'
    assert [line for line in json_logs() if line['message'] == REFUSAL] == []


def test_with_no_freeze_and_no_mark_a_deployment_upload_is_extracted_as_before(extractor, world):
    extractor.lambda_handler(_event(RAW_KEY))

    assert world.status(DOC_KEY) == 'ready'
    assert world.s3.get_object(Bucket=TEST_BUCKET, Key=EXTRACTED_KEY)['Body'].read() == BODY


def _throttled(failing: str) -> MagicMock:
    """voc-workspaces whose freeze read (``freeze``) or mark read (``mark``) fails as a throttled GetItem does."""
    workspaces = MagicMock()
    error = RuntimeError('throttled')
    workspaces.get_item.side_effect = error if failing == 'freeze' else [{}, error]
    return workspaces


@pytest.mark.parametrize('failing', ['freeze', 'mark'])
def test_a_read_that_fails_raises_out_of_the_handler_with_no_record_touched(extractor, failing):
    """Never read as not moved, and never left for no one to retry: the read is made once, before any record, so
    its error leaves the handler and Lambda's asynchronous retry runs the whole event again, nothing yet read or
    written (the record's row, the object, the text), the workspace upload beside it included."""
    projects, s3 = MagicMock(), MagicMock()
    extractor._clients.update({f'table:{TEST_WORKSPACES_TABLE}': _throttled(failing),
                               f'table:{TEST_PROJECTS_TABLE}': projects, 's3': s3})
    event = {'Records': [*_event(WS_RAW_KEY)['Records'], *_event(RAW_KEY)['Records']]}

    with pytest.raises(RuntimeError, match='throttled'):
        extractor.lambda_handler(event)

    assert projects.mock_calls == []
    assert s3.mock_calls == []


def test_a_read_that_fails_is_retried_and_the_retry_extracts(extractor, world):
    """The retry Lambda makes of the event finds the record still ``pending`` and extracts it."""
    real = extractor._table(TEST_WORKSPACES_TABLE)
    extractor._clients[f'table:{TEST_WORKSPACES_TABLE}'] = _throttled('freeze')
    with pytest.raises(RuntimeError, match='throttled'):
        extractor.lambda_handler(_event(RAW_KEY))
    assert world.status(DOC_KEY) == 'pending'

    extractor._clients[f'table:{TEST_WORKSPACES_TABLE}'] = real
    extractor.lambda_handler(_event(RAW_KEY))

    assert world.status(DOC_KEY) == 'ready'


def test_without_the_workspaces_table_nothing_can_tell_and_the_handler_raises(extractor, monkeypatch):
    projects, s3 = MagicMock(), MagicMock()
    extractor._clients.update({f'table:{TEST_PROJECTS_TABLE}': projects, 's3': s3})
    monkeypatch.setattr(extractor, 'WORKSPACES_TABLE', '')

    with pytest.raises(RuntimeError, match="the migration's freeze or the mark cannot be read"):
        extractor.lambda_handler(_event(RAW_KEY))

    assert projects.mock_calls == []
    assert s3.mock_calls == []


def test_a_batch_of_workspace_uploads_reads_neither(extractor, world, monkeypatch):
    """The move is read only for a batch holding a deployment upload."""
    reads = MagicMock(wraps=extractor._deployment_moved)
    monkeypatch.setattr(extractor, '_deployment_moved', reads)

    extractor.lambda_handler(_event(WS_RAW_KEY))

    reads.assert_not_called()
    assert world.status(WS_DOC_KEY) == 'ready'


@pytest.mark.parametrize('key', [EXTRACTED_KEY, f'projects/{PROJECT}/notes.md'], ids=['own-text', 'not-an-upload'])
def test_a_projects_object_that_is_not_an_upload_reads_neither(extractor, key):
    workspaces = MagicMock()
    extractor._clients[f'table:{TEST_WORKSPACES_TABLE}'] = workspaces

    extractor.lambda_handler(_event(key))

    assert workspaces.mock_calls == []


@pytest.mark.parametrize(('freeze', 'mark'), [
    (None, None), (FREEZE_ROW, None), (None, MARK_ROW),
    (None, {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': 'not-a-workspace'}),
    (None, {'pk': 'MIGRATION#mark', 'sk': 'mark'}),
], ids=['neither', 'freeze', 'mark', 'malformed-mark', 'mark-naming-nothing'])
def test_the_reads_are_shareds(extractor, freeze, mark):
    """LOCKSTEP: the stdlib copies send the very GetItems shared/migration_freeze.py ``deployment_frozen`` and
    shared/migration_mark.py ``deployment_branch_closed`` send (the keys and the attributes the role's grants allow),
    and answer as they do."""
    assert extractor.FREEZE_KEY == migration_freeze.FREEZE_KEY
    assert extractor.FREEZE_READ_ATTRIBUTES == migration_freeze.FREEZE_READ_ATTRIBUTES
    assert extractor.MARK_KEY == migration_mark.MARK_KEY
    assert extractor.MARK_READ_ATTRIBUTES == migration_mark.MARK_READ_ATTRIBUTES

    answers = {'MIGRATION#freeze': freeze, 'MIGRATION#mark': mark}

    def answer(**read: Any) -> dict[str, Any]:
        row = answers[read['Key']['pk']]
        return {} if row is None else {'Item': row}

    def table() -> MagicMock:
        double = MagicMock()
        double.get_item.side_effect = answer
        return double

    theirs, ours = table(), table()
    extractor._clients[f'table:{TEST_WORKSPACES_TABLE}'] = ours

    assert extractor._deployment_moved() == (migration_mark.deployment_branch_closed(theirs) == 'moved')
    assert ours.get_item.call_args_list == theirs.get_item.call_args_list
    assert len(ours.get_item.call_args_list) == (1 if freeze else 2)  # the mark is not read under the freeze


@pytest.mark.parametrize('failing', ['freeze', 'mark'])
def test_a_read_that_fails_raises_as_shareds_does(extractor, failing):
    """LOCKSTEP: a failing freeze or mark read raises out of both, after the same reads (never read as not moved)."""
    theirs, ours = _throttled(failing), _throttled(failing)
    extractor._clients[f'table:{TEST_WORKSPACES_TABLE}'] = ours

    with pytest.raises(RuntimeError, match='throttled'):
        migration_mark.deployment_branch_closed(theirs)
    with pytest.raises(RuntimeError, match='throttled'):
        extractor._deployment_moved()
    assert ours.get_item.call_args_list == theirs.get_item.call_args_list


@pytest.mark.usefixtures('moved')
def test_the_refusal_line_names_no_record_content(extractor, json_logs):
    extractor.lambda_handler(_event(RAW_KEY))

    [line] = [line for line in json_logs() if line['message'] == REFUSAL]
    assert 'pay button' not in json.dumps(line)


def test_each_record_is_told_the_move_by_its_caller(extractor):
    """7.586.00 (C2's review nit): ``moved`` is a required keyword of ``_process_record``, so no caller can leave it
    out and extract a deployment upload past the move by a default."""
    moved = inspect.signature(extractor._process_record).parameters['moved']
    assert (moved.kind, moved.default) == (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.empty)
