"""(The 8.00.00 review's cdk-iam-06) voc-retention's intake from the Silver rewrite queue (jobs/retention/
rewrite_queue.py): the processor asks for a passed recheck's Silver rewrite by a message there, no longer by invoking
the worker, and the worker runs ONLY that mode from the queue's deliveries: a queued erasure, daily window or
maintenance mode, a body that is no JSON object and a record of another source are refused, logged and counted, and
start nothing.

Before the fix the processor invoked voc-retention by name, so it could start any mode; and a delivery of records
(no ``mode``) would have been read as the daily window's run. On moto, through the real ``handle_event``."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from jobs.retention import handler, registries, rewrite_queue
from jobs.retention.test.test_silver_redaction import _event, _history, _records, _versioned
from shared import pii_redaction
from shared.pii_silver_rewrite import MODE
from shared.test.pii_fixtures import comprehend_client

#: Every case runs on moto (the worker's tables and the versioned bucket).
pytestmark = pytest.mark.usefixtures('aws')


def _delivery(*bodies: str, source: str = 'aws:sqs') -> dict[str, Any]:
    """An SQS delivery of ``bodies``, one record each."""
    return {'Records': [{'messageId': f'm{index}', 'eventSource': source, 'body': body}
                        for index, body in enumerate(bodies)]}


@pytest.fixture(autouse=True)
def _comprehend(monkeypatch: pytest.MonkeyPatch) -> None:
    """Comprehend on and a stand-in, as test_silver_redaction.py's (the rewrite's strict pass)."""
    monkeypatch.setenv('PII_COMPREHEND', '1')
    client = comprehend_client(fails=False)
    monkeypatch.setattr(pii_redaction, '_comprehend', lambda: client)


@pytest.fixture
def emit() -> Any:
    with patch.object(registries, 'emit') as mock:
        yield mock


@pytest.fixture
def runs() -> Any:
    """The worker's run of a mode other than the rewrite (an erasure, the daily window): never reached from a queue."""
    with patch.object(handler, '_invocation') as invocation, \
            patch.object(handler, '_maintenance_alone', wraps=handler._maintenance_alone) as alone:
        yield {'invocation': invocation, 'alone': alone}


def test_a_queued_rewrite_runs_the_rewrite(aws, worker_context, invoke_mock, emit, runs):
    keys = _history(aws)
    result = handler.handle_event(_delivery(json.dumps(_event())), worker_context)
    assert [entry['versions_rewritten'] for entry in result['results']] == [2]
    assert keys['category'] not in _versioned(aws)
    assert len(_records(aws)) == 1
    emit.assert_not_called()
    runs['invocation'].assert_not_called()
    invoke_mock.assert_not_called()


@pytest.mark.parametrize('body', [
    {'mode': 'erase', 'job_id': 'er_0123456789ab', 'value': 'someone@example.com'},
    {'mode': 'retention'},
    {},
    {'mode': 'board_raw_gone', 'workspace_id': 'ws_x'},
    {'mode': f'{MODE}_not'},
])
def test_a_queued_message_of_any_other_mode_is_refused_and_starts_nothing(worker_context, invoke_mock, emit, runs,
                                                                          body):
    result = handler.handle_event(_delivery(json.dumps(body)), worker_context)
    assert result == {'status': 'queued', 'results': [{'status': 'refused'}]}
    runs['invocation'].assert_not_called()
    runs['alone'].assert_not_called()
    invoke_mock.assert_not_called()
    emit.assert_called_once_with(registries.FAILED_METRIC, rewrite_queue.REFUSED_ERROR_TYPE)


@pytest.mark.parametrize('delivery', [
    _delivery('not json'),
    _delivery(json.dumps(['a', 'list'])),
    _delivery(json.dumps({'mode': MODE}), source='aws:kinesis'),
    {'Records': 'none'},
    {'Records': [None]},
])
def test_a_delivery_that_is_no_rewrite_is_refused_never_read_as_the_daily_window(worker_context, invoke_mock, emit,
                                                                                runs, delivery):
    result = handler.handle_event(delivery, worker_context)
    assert result['status'] == 'queued'
    assert {entry['status'] for entry in result['results']} == {'refused'}
    runs['invocation'].assert_not_called()
    invoke_mock.assert_not_called()
    assert emit.call_count == len(result['results'])


@pytest.mark.usefixtures('emit', 'runs')
def test_the_refusal_logs_the_mode_never_the_body(worker_context):
    with patch.object(rewrite_queue, 'logger', MagicMock()) as logger:
        handler.handle_event(_delivery(json.dumps({'mode': 'erase', 'value': 'someone@example.com'})), worker_context)
    ((message,), kwargs) = logger.error.call_args
    assert 'someone@example.com' not in json.dumps([message, kwargs])
    assert kwargs['extra']['mode'] == 'erase'


@pytest.mark.usefixtures('emit', 'runs')
def test_a_rewrite_that_fails_uncaught_raises_so_the_queue_keeps_its_message(worker_context):
    with patch.object(handler.silver_redaction, 'handle', side_effect=RuntimeError('boom')), \
            pytest.raises(RuntimeError):
        handler.handle_event(_delivery(json.dumps(_event())), worker_context)
