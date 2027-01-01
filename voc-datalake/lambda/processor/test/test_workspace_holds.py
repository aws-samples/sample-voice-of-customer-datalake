"""The processor HOLDS a deleting workspace's messages while its delete can still be cancelled (8.00.00, G107;
shared/held_messages.py), so a cancel replays them: before, they were dropped and lost. Driven through the real
``lambda_handler`` and status check (test_workspace_status.py's world), with the hard delete on."""
import gzip
import json
from contextlib import contextmanager

from processor import handler
from processor.test.sqs_fixtures import sqs_record
from processor.test.test_workspace_status import WS, deleting_world, review
from shared import held_messages

SENT = '1766826000000'


def _record(n: int, **fields) -> dict:
    record = sqs_record(f'msg-{n}', review(id=f'rev-{n}', workspace_id=WS, **fields))
    record['attributes'] = {'SentTimestamp': str(int(SENT) + n)}
    return record


@contextmanager
def _deleting(monkeypatch, job: dict | None, *, enabled: bool = True, meta: str = 'deleting'):
    """A workspace whose ``META`` reads ``meta`` (the cache sees it not active), its delete job row ``job`` (None:
    none), the drop counter at 0."""
    with deleting_world(meta, monkeypatch, enabled=enabled) as w:
        # The cached status says not active, as a container that read it while deleting.
        monkeypatch.setattr(handler, 'workspace_active', lambda _scope: False)
        if job is not None:
            w.workspaces.put_item(Item={'pk': 'WSDELETE', 'sk': WS, 'workspace_id': WS, **job})
        w.workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'WSDELETE_DROPS', 'dropped': 0})
        yield w


def _held(w) -> list[dict]:
    return w.workspaces.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :h)',
                              ExpressionAttributeValues={':pk': f'WS#{WS}', ':h': 'HELD#'})['Items']


def _dropped(w) -> int:
    return int(w.workspaces.get_item(Key={'pk': f'WS#{WS}', 'sk': 'WSDELETE_DROPS'})['Item']['dropped'])


def _metric_names(metrics) -> list[str]:
    return [call.kwargs['name'] for call in metrics.add_metric.call_args_list]


FENCE = {'status': 'waiting', 'phase': 'fence'}


def test_in_the_fence_each_message_is_held_as_sqs_gave_it_and_acked(monkeypatch, lambda_context):
    with _deleting(monkeypatch, FENCE) as w:
        records = [_record(1), _record(2)]
        assert handler.lambda_handler({'Records': records}, lambda_context) == {'batchItemFailures': []}
        held = sorted(_held(w), key=lambda row: row['sk'])
        stored = w.feedback.scan()['Items']
        dropped = _dropped(w)
    assert [row['sk'] for row in held] == [f'HELD#{int(SENT) + 1}#msg-1', f'HELD#{int(SENT) + 2}#msg-2']
    assert [gzip.decompress(row['held_body'].value).decode('utf-8') for row in held] == [r['body'] for r in records]
    assert stored == []
    w.llm.assert_not_called()
    assert dropped == 0   # held, not dropped: nothing is lost
    assert _metric_names(w.metrics).count('WorkspaceMessagesHeld') == 2
    assert 'WorkspaceMessagesDropped' not in _metric_names(w.metrics)


def test_a_failed_job_still_in_its_fence_holds_too(monkeypatch, lambda_context):
    with _deleting(monkeypatch, {'status': 'failed', 'phase': 'fence'}) as w:
        handler.lambda_handler({'Records': [_record(1)]}, lambda_context)
        assert len(_held(w)) == 1


def test_once_the_delete_began_the_message_is_dropped_as_before(monkeypatch, lambda_context):
    with _deleting(monkeypatch, {'status': 'running', 'phase': 'feedback'}) as w:
        assert handler.lambda_handler({'Records': [_record(1)]}, lambda_context) == {'batchItemFailures': []}
        assert (_held(w), _dropped(w)) == ([], 1)
        assert 'WorkspaceMessagesDropped' in _metric_names(w.metrics)


def test_with_the_hard_delete_off_the_message_is_dropped_as_before(monkeypatch, lambda_context):
    with _deleting(monkeypatch, FENCE, enabled=False) as w:
        handler.lambda_handler({'Records': [_record(1)]}, lambda_context)
        assert _held(w) == []
        assert 'WorkspaceMessagesDropped' in _metric_names(w.metrics)


def test_a_delivery_with_no_sent_timestamp_is_dropped_never_held_under_a_made_up_key(monkeypatch, lambda_context):
    with _deleting(monkeypatch, FENCE) as w:
        handler.lambda_handler({'Records': [sqs_record('msg-1', review(workspace_id=WS))]}, lambda_context)
        assert (_held(w), _dropped(w)) == ([], 1)


def test_after_a_cancel_the_cached_not_active_is_asked_again_and_the_message_processed(monkeypatch, lambda_context):
    """The container still holds `not active` (30 s); the hold's check fails on the cancelled row, so the status is
    read afresh: `active`, the message is stored as any other."""
    with _deleting(monkeypatch, {'status': 'cancelled', 'phase': 'fence'}, meta='active') as w:
        assert handler.lambda_handler({'Records': [_record(1)]}, lambda_context) == {'batchItemFailures': []}
        (item,) = w.feedback.scan()['Items']
        assert _held(w) == []
    assert item['pk'] == f'WS#{WS}#SOURCE#webscraper'
    w.llm.assert_called_once()


def test_a_body_too_large_to_hold_is_processed_when_the_workspace_reads_active_afresh(monkeypatch, lambda_context):
    """A cancel this container's cached status has not seen yet: the oversized body is not dropped unasked."""
    monkeypatch.setattr(held_messages, 'MAX_HELD_BYTES', 1)
    with _deleting(monkeypatch, {'status': 'cancelled', 'phase': 'fence'}, meta='active') as w:
        assert handler.lambda_handler({'Records': [_record(1)]}, lambda_context) == {'batchItemFailures': []}
        stored = w.feedback.scan()['Items']
        assert (_held(w), _dropped(w)) == ([], 0)
    assert [item['pk'] for item in stored] == [f'WS#{WS}#SOURCE#webscraper']
    assert 'WorkspaceMessagesTooLargeToHold' not in _metric_names(w.metrics)


def test_a_body_too_large_to_hold_of_a_workspace_still_deleting_is_dropped_and_counted(monkeypatch, lambda_context):
    monkeypatch.setattr(held_messages, 'MAX_HELD_BYTES', 1)
    with _deleting(monkeypatch, FENCE) as w:
        assert handler.lambda_handler({'Records': [_record(1)]}, lambda_context) == {'batchItemFailures': []}
        assert (_held(w), _dropped(w), w.feedback.scan()['Items']) == ([], 1, [])
    assert 'WorkspaceMessagesTooLargeToHold' in _metric_names(w.metrics)


def test_a_redelivery_of_a_held_message_holds_it_once(monkeypatch, lambda_context):
    with _deleting(monkeypatch, FENCE) as w:
        for _ in range(2):
            handler.lambda_handler({'Records': [_record(1)]}, lambda_context)
        assert len(_held(w)) == 1


def test_the_held_row_is_the_only_write_and_holds_no_other_attribute(monkeypatch, lambda_context):
    with _deleting(monkeypatch, FENCE) as w:
        before = {(row['pk'], row['sk']) for row in w.workspaces.scan()['Items']}
        handler.lambda_handler({'Records': [_record(1)]}, lambda_context)
        rows = w.workspaces.scan()['Items']
        job = w.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    added = [row for row in rows if (row['pk'], row['sk']) not in before]
    assert [set(row) for row in added] == [{'pk', 'sk', 'held_body', 'held_sent', 'held_at'}]
    assert job == {'pk': 'WSDELETE', 'sk': WS, 'workspace_id': WS, **FENCE}   # the job row is only checked
    assert json.loads(gzip.decompress(added[0]['held_body'].value))['id'] == 'rev-1'
