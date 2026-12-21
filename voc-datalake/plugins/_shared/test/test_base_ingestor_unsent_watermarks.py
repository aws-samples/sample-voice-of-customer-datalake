"""A run's watermarks move only once the items they cover were sent (7.624.00, priority 0).

``run`` sends what ``fetch_new_items`` yields in batches of 100. A watermark the fetch wrote used to be written at once,
so a send that failed at the end, or an exception from a later step, left it past items that never reached the queue,
and the next run skipped them for good. Now ``run`` stages every watermark the fetch writes and writes them once every
batch was sent; a run that fails writes none, and the next run reads those items again (the processor skips the ones
that did reach the queue: lambda/processor/test/test_reread_is_a_duplicate.py).
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from _shared import base_ingestor
from _shared.test.ingestor_fixtures import FakeWatermarks, with_mock_circuit_breaker
from _shared.test.sqs_response_fixtures import echo_batch_success, permanent_failure_response
from _shared.test.workspace_fixtures import SCOPE, WS
from shared.ingest_tables import ingest_table
from shared.ws_repo import ws_table

NEWEST = 'newest'
KEYS = ('test_source#newest', 'test_source#last_id')
#: The real directory listing, before plugins/conftest.py's autouse stub replaces it for every test.
REAL_LIST_WATERMARK = base_ingestor.BaseIngestor._list_watermark


def reviews(count: int) -> list[dict]:
    return [{'id': f'r{n}', 'text': f'Review {n}', 'created_at': f'2025-01-01T{n // 60:02d}:{n % 60:02d}:00Z'}
            for n in range(count)]


def watermarked(items: list[dict], *, fail_at: int | None = None):
    """An ingestor as the real ones are: it reads its watermark, yields what is newer, and moves the watermark past
    each item it yields (deployment-wide); *fail_at* raises before that item (a later step that fails)."""
    return watermarked_in(None, items, fail_at=fail_at)


def watermarked_in(scope, items: list[dict], *, fail_at: int | None = None):
    """``watermarked``'s ingestor, run in *scope*."""
    from _shared.base_ingestor import BaseIngestor

    class Watermarked(BaseIngestor):
        def fetch_new_items(self):
            seen = self.get_watermark(NEWEST)
            for n, item in enumerate(items):
                if n == fail_at:
                    raise RuntimeError('a later step failed')
                if seen is None or item['created_at'] > seen:
                    yield dict(item)
                    self.set_watermark(NEWEST, item['created_at'])

    return Watermarked(scope)


def listed_in_a_workspace(ingestor_aws, monkeypatch, items: list[dict], *, send):
    """``watermarked_in(SCOPE, items)``'s ingestor, SQS answering with *send*, whose watermark writes and their
    directory rows are recorded in order (``put <source>``, ``list <sk>``), with the real listing in place of
    plugins/conftest.py's stub: (the ingestor, its events)."""
    monkeypatch.setattr(base_ingestor.BaseIngestor, '_list_watermark', REAL_LIST_WATERMARK)
    monkeypatch.setattr(base_ingestor, 'AGGREGATES_TABLE', 'test-aggregates')
    events: list[str] = []
    store = FakeWatermarks()
    original = store.put_item

    def put(**kw) -> None:
        events.append('put ' + kw['Item']['source'])
        original(**kw)

    store.put_item = put
    ingestor_aws.table.put_item.side_effect = lambda **kw: events.append('list ' + kw['Item']['sk'])
    ingestor_aws.sqs.send_message_batch.side_effect = send
    ingestor = with_mock_circuit_breaker(watermarked_in(SCOPE, items))
    ingestor.watermarks_table = ws_table(SCOPE, store, key='source')
    return ingestor, events


def failing_last(**kwargs) -> dict:
    """An SQS answer that confirms a batch but its last entry (a permanent failure: never retried)."""
    entries = kwargs['Entries']
    return permanent_failure_response(entries[-1]['Id'], 'lost', success_ids=tuple(e['Id'] for e in entries[:-1]))


def run_once(ingestor_aws, store: FakeWatermarks, items: list[dict], *, send=echo_batch_success,
             fail_at: int | None = None, events: list[str] | None = None) -> tuple[list[str], bool]:
    """One run over *items*, its watermarks in *store*: the ids the queue confirmed, and whether the run raised."""
    confirmed: list[str] = []

    def queue(**kwargs) -> dict:
        answer = send(**kwargs)
        ok = {success['Id'] for success in answer['Successful']}
        confirmed.extend(json.loads(e['MessageBody'])['id'] for e in kwargs['Entries'] if e['Id'] in ok)
        if events is not None:
            events.append('sent')
        return answer

    ingestor_aws.sqs.send_message_batch.side_effect = queue
    ingestor = with_mock_circuit_breaker(watermarked(items, fail_at=fail_at))
    ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                             key='source')
    with patch('_shared.base_ingestor.RAW_DATA_BUCKET', ''), patch('_shared.sqs_utils.metrics'):
        try:
            ingestor.run()
        except RuntimeError:
            return confirmed, True
    return confirmed, False


@pytest.fixture
def store() -> FakeWatermarks:
    return FakeWatermarks()


class TestARunThatFailsMovesNoWatermark:
    def test_a_failed_last_send_writes_none_and_the_next_run_reads_them_again(self, ingestor_aws, store):
        items = reviews(3)
        sent, raised = run_once(ingestor_aws, store, items, send=failing_last)
        assert (sent, raised, {key: store.values.get(key) for key in KEYS}) == (
            ['r0', 'r1'], True, dict.fromkeys(KEYS))
        again, _ = run_once(ingestor_aws, store, items)
        assert (again, store.values['test_source#newest']) == (['r0', 'r1', 'r2'], items[-1]['created_at'])

    def test_a_later_batch_failing_after_one_was_sent_keeps_every_watermark_back(self, ingestor_aws, store):
        # (the first batch of 100 was sent; the 101st item's batch fails: the watermark is not moved past the first
        # batch either, so the next run sends all 101 again; the processor skips the 100 it stored)
        sends = iter([echo_batch_success] * 10 + [failing_last])

        def send(**kw) -> dict:
            return next(sends)(**kw)

        sent, raised = run_once(ingestor_aws, store, reviews(101), send=send)
        assert (len(sent), raised, store.values) == (100, True, {})
        again, _ = run_once(ingestor_aws, store, reviews(101))
        assert len(again) == 101

    def test_an_exception_from_a_later_step_writes_none(self, ingestor_aws, store):
        sent, raised = run_once(ingestor_aws, store, reviews(3), fail_at=2)
        assert (sent, raised, store.values) == ([], True, {})
        again, _ = run_once(ingestor_aws, store, reviews(3))
        assert again == ['r0', 'r1', 'r2']


class TestARunThatSendsEverything:
    def test_its_watermarks_are_written_only_after_its_sends(self, ingestor_aws, store):
        events: list[str] = []
        original = store.put_item
        store.put_item = lambda **kw: (events.append('written'), original(**kw))[1]
        run_once(ingestor_aws, store, reviews(3), events=events)
        assert (events, store.values['test_source#newest'], store.values['test_source#last_id']) == (
            ['sent', 'written', 'written'], '2025-01-01T00:02:00Z', 'r2')

    def test_it_reads_back_a_watermark_it_wrote_before_it_is_stored(self, ingestor_aws, store):
        from _shared.base_ingestor import BaseIngestor

        seen: list[tuple[str | None, bool]] = []

        class ReadsItsOwn(BaseIngestor):
            def fetch_new_items(self):
                self.set_watermark('cursor', 'page-2')
                seen.append((self.get_watermark('cursor'), 'test_source#cursor' in store.values))
                yield {'id': 'r1', 'text': 'Review', 'created_at': '2025-01-01T00:00:00Z'}

        ingestor_aws.sqs.send_message_batch.side_effect = echo_batch_success
        ingestor = with_mock_circuit_breaker(ReadsItsOwn(None))
        ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                                 key='source')
        with patch('_shared.base_ingestor.RAW_DATA_BUCKET', ''), patch('_shared.sqs_utils.metrics'):
            ingestor.run()
        assert (seen, store.values['test_source#cursor']) == ([('page-2', False)], 'page-2')

    def test_after_a_failed_run_a_watermark_written_outside_a_run_is_written_at_once(self, ingestor_aws, store):
        ingestor_aws.sqs.send_message_batch.side_effect = failing_last
        ingestor = with_mock_circuit_breaker(watermarked(reviews(3)))
        ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                                 key='source')
        with patch('_shared.base_ingestor.RAW_DATA_BUCKET', ''), patch('_shared.sqs_utils.metrics'), \
                pytest.raises(RuntimeError):
            ingestor.run()
        ingestor.set_watermark(NEWEST, 'set by hand')
        assert store.values == {'test_source#newest': 'set by hand'}

    def test_a_workspace_runs_watermarks_are_each_listed_before_they_are_written(self, ingestor_aws, monkeypatch):
        # (shared/ws_repo.py: the workspace's directory row first, so its delete finds every watermark it wrote)
        ingestor, events = listed_in_a_workspace(ingestor_aws, monkeypatch, reviews(1), send=echo_batch_success)
        with patch('_shared.base_ingestor.RAW_DATA_BUCKET', ''), patch('_shared.sqs_utils.metrics'):
            ingestor.run()
        assert events == [f'list test_source#{NEWEST}', f'put WS#{WS}#test_source#{NEWEST}',
                          'list test_source#last_id', f'put WS#{WS}#test_source#last_id']

    @pytest.mark.usefixtures('ingestor_aws')
    def test_outside_a_run_a_watermark_is_written_at_once(self, store):
        ingestor = watermarked([])
        ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                                 key='source')
        ingestor.set_watermark(NEWEST, 'x')
        assert store.values == {'test_source#newest': 'x'}
