"""A run whose only send failures are messages SQS refused as malformed sets them aside and moves on (7.624.00).

Part 1 holds every watermark back when a send fails, so one message SQS always refuses (too large, malformed) held a
source back for good. Now each such item whose raw object is in S3 is set aside: counted (``IngestSetAside``, by
source), named on the run's row with its raw key, and the watermarks move. A refused item whose source's policy keeps
no raw copy holds them back for two runs and is dropped on its third in a row, named and counted (voc-lead's review,
12-21 11:21); a refused item without a raw object for any other cause, and any other failure, still hold them back
and count no refused run.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from _shared.test.ingestor_fixtures import FakeWatermarks, with_mock_circuit_breaker
from _shared.test.sqs_response_fixtures import echo_batch_success
from _shared.test.test_base_ingestor_unsent_watermarks import listed_in_a_workspace, reviews, watermarked
from _shared.test.workspace_fixtures import WS
from shared.ingest_tables import ingest_table
from shared.test.source_profile_fixtures import seeded_source_profiles

BUCKET = 'raw-bucket'
REFUSED = 'test_source#refused_runs'
#: The source's runs in a row held back by such items (8.00.00: an item whose id changes every run)
HELD = 'test_source#refused_held_runs'
#: test_source under a policy that keeps no raw copy (redact, a workspace source's default with no profile)
REDACT = [{'id': 'test_source', 'label': 'Test', 'pii': 'redact'}]


def refusing(code: str, refused_ids: set[str]):
    """An SQS answer refusing the entries whose item id is in *refused_ids* with *code* (SenderFault)."""
    def answer(**kwargs) -> dict:
        ids = {e['Id']: json.loads(e['MessageBody'])['id'] for e in kwargs['Entries']}
        bad = [entry_id for entry_id, item_id in ids.items() if item_id in refused_ids]
        return {'Successful': [{'Id': i} for i in ids if i not in bad],
                'Failed': [{'Id': i, 'SenderFault': True, 'Code': code, 'Message': 'm'} for i in bad]}
    return answer


def run(ingestor_aws, store: FakeWatermarks, items: list[dict], *, send, bucket: str = BUCKET):
    """One deployment-wide run over *items*, raw objects written to *bucket*: (the run's result or the exception it
    raised, its completed row's updates, the IngestSetAside counts by source, the order of the raw writes and sends)."""
    events: list[str] = []
    rows: list[dict] = []
    counted: list[tuple[str, float]] = []
    ingestor_aws.s3.put_object.side_effect = lambda **_kw: events.append('raw') or {}
    ingestor_aws.sqs.send_message_batch.side_effect = lambda **kw: (events.append('sent'), send(**kw))[1]
    ingestor = with_mock_circuit_breaker(watermarked(items))
    ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                             key='source')

    class Metric:
        def __init__(self, value: float) -> None:
            self.value = value

        def __enter__(self):
            return self

        def __exit__(self, *_exc) -> None:
            return None

        def add_dimension(self, name: str, value: str) -> None:
            counted.append((f'{name}={value}', self.value))

    with patch('_shared.base_ingestor.RAW_DATA_BUCKET', bucket), patch('_shared.sqs_utils.metrics'), \
            patch('_shared.base_ingestor.single_metric', lambda **kw: Metric(kw['value']), create=True), \
            patch.object(ingestor, '_update_source_run_status', rows.append):
        try:
            outcome = ingestor.run()
        except RuntimeError as error:
            outcome = error
    completed = [row for row in rows if row.get('status') == 'completed']
    return outcome, completed, counted, events


def run_unmetered(ingestor_aws, store: FakeWatermarks, items: list[dict], *, send):
    """``run`` with the metric as the test patched it (``single_metric`` left to the caller's patch)."""
    rows: list[dict] = []
    ingestor_aws.sqs.send_message_batch.side_effect = send
    ingestor = with_mock_circuit_breaker(watermarked(items))
    ingestor.watermarks_table = ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks',
                                             key='source')
    with patch('_shared.base_ingestor.RAW_DATA_BUCKET', BUCKET), patch('_shared.sqs_utils.metrics'), \
            patch.object(ingestor, '_update_source_run_status', rows.append):
        outcome = ingestor.run()
    return outcome, [row for row in rows if row.get('status') == 'completed'], None, None


@pytest.fixture
def store() -> FakeWatermarks:
    return FakeWatermarks()


class TestAMessageRefusedAsMalformed:
    def test_is_set_aside_with_its_raw_key_and_the_watermarks_move(self, ingestor_aws, store):
        outcome, completed, counted, _ = run(ingestor_aws, store, reviews(3),
                                             send=refusing('InvalidMessageContents', {'r1'}))
        [row] = completed
        [line] = row['errors']
        assert (outcome, counted, store.values['test_source#newest'], REFUSED in store.values) == (
            {'status': 'success', 'items_processed': 2}, [('source=test_source', 1)],
            '2025-01-01T00:02:00Z', False)
        assert line.startswith(
            'r1: set aside, SQS refused it (InvalidMessageContents); its raw object: raw/test_source/')

    def test_without_its_raw_object_it_holds_the_watermarks_back(self, ingestor_aws, store):
        outcome, completed, counted, _ = run(ingestor_aws, store, reviews(3), bucket='',
                                             send=refusing('InvalidMessageContents', {'r1'}))
        assert (type(outcome), completed, counted, store.values) == (RuntimeError, [], [], {})

    def test_its_raw_object_is_written_before_the_send(self, ingestor_aws, store):
        _, _, _, events = run(ingestor_aws, store, reviews(3), send=echo_batch_success)
        assert events == ['raw', 'raw', 'raw', 'sent']

    def test_a_run_row_names_twenty_and_counts_the_rest(self, ingestor_aws, store):
        items = reviews(23)
        every = {item['id'] for item in items}
        _, [row], counted, _ = run(ingestor_aws, store, items, send=refusing('MessageTooLong', every))
        assert (len(row['errors']), row['errors'][-1], counted) == (
            21, 'and 3 more set aside (in the run\'s log)', [('source=test_source', 23)])


    def test_a_metric_that_cannot_be_emitted_undoes_nothing(self, ingestor_aws, store):
        def broken(**_kw):
            raise ValueError('no namespace')

        with patch('_shared.base_ingestor.single_metric', broken):
            outcome, completed, _, _ = run_unmetered(ingestor_aws, store, reviews(3),
                                                     send=refusing('InvalidMessageContents', {'r1'}))
        assert (outcome, len(completed[0]['errors']), store.values['test_source#newest']) == (
            {'status': 'success', 'items_processed': 2}, 1, '2025-01-01T00:02:00Z')

    def test_a_raw_key_reads_as_data_explorer_shows_it(self):
        from _shared.base_ingestor import raw_object_key

        assert (raw_object_key('s3://bucket/raw/web_x/2026/01/01/h.a/b.json'),
                raw_object_key('s3://bucket/ws/ws_1/raw/web_x/2026/01/01/h.a/b.json')) == (
            'raw/web_x/2026/01/01/h.a/b.json', 'raw/web_x/2026/01/01/h.a/b.json')


def no_raw_for(item_id: str):
    """``store_raw_to_s3`` keeping every raw object but *item_id*'s (a raw write that failed)."""
    def store(_self, item, _raw_content=None):
        return None if item.get('id') == item_id else f's3://{BUCKET}/raw/test_source/{item.get("id")}.json'
    return store


class FailingRefusedRead(FakeWatermarks):
    """voc-watermarks whose read of the refused runs fails (a throttle)."""

    def get_item(self, *, Key) -> dict:
        if Key['source'] == REFUSED:
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'm'}}, 'GetItem')
        return super().get_item(Key=Key)


class TestARefusedItemWhoseSourceKeepsNoRawCopy:
    """A source whose policy keeps no raw copy: the item can never be replayed, so it is tried on two more runs."""

    def test_is_dropped_on_its_third_refused_run_named_and_counted(self, ingestor_aws, store):
        send = refusing('InvalidMessageContents', {'r1'})
        with seeded_source_profiles(REDACT):
            first = run(ingestor_aws, store, reviews(3), send=send)
            second = run(ingestor_aws, store, reviews(3), send=send)
            third, [row], counted, _ = run(ingestor_aws, store, reviews(3), send=send)
        assert [type(outcome) for outcome, *_ in (first, second)] == [RuntimeError, RuntimeError]
        [line] = row['errors']
        assert (third, line.split('; its redacted message is kept at ')[0], counted) == (
            {'status': 'success', 'items_processed': 2},
            ('r1: dropped, SQS refused it (InvalidMessageContents) on 3 runs in a row; no raw copy was kept by the '
             "source's policy (test_source)"),
            [('source=test_source', 1), ('outcome=dropped', 1)])
        # (8.00.00, G210) a redact source's message is kept in quarantine before the drop, its key on the line
        assert line.split('; its redacted message is kept at ')[1].startswith('quarantine/test_source/')
        assert (store.values['test_source#newest'], store.values[REFUSED]) == ('2025-01-01T00:02:00Z', '{"r1": 4}')

    def test_read_again_after_its_drop_it_is_dropped_at_once_and_only_logged(self, ingestor_aws, store):
        # (web reviews reads its last day again: a dropped review comes back, and must not hold the source two more
        # runs, nor be named and counted again)
        send = refusing('InvalidMessageContents', {'r1'})
        with seeded_source_profiles(REDACT):
            for _ in range(3):  # (the third drops it)
                run(ingestor_aws, store, reviews(3), send=send)
            del store.values['test_source#newest']  # (the source reads the same reviews again)
            outcome, [row], counted, _ = run(ingestor_aws, store, reviews(3), send=send)
        assert (outcome, row.get('errors'), counted, store.values['test_source#newest'], store.values[REFUSED]) == (
            {'status': 'success', 'items_processed': 2}, None, [], '2025-01-01T00:02:00Z', '{"r1": 4}')

    def test_a_drop_on_a_run_that_then_failed_is_named_on_the_next(self, ingestor_aws, store):
        # (the failed run's row holds only its error's type: the drop is named on the run that completes)
        store.values[REFUSED] = '{"r0": 3}'
        with seeded_source_profiles(REDACT):
            outcome, [row], counted, _ = run(ingestor_aws, store, reviews(3),
                                             send=refusing('InvalidMessageContents', {'r0'}))
        assert (outcome, len(row['errors']), counted, store.values[REFUSED]) == (
            {'status': 'success', 'items_processed': 2}, 1, [('source=test_source', 1), ('outcome=dropped', 1)],
            '{"r0": 4}')

    def test_a_count_stops_at_the_bound_below_the_mark(self, ingestor_aws, store):
        store.values[REFUSED] = '{"r1": 3, "r2": 1}'  # (r1 reached it on a run r2 held back)
        with seeded_source_profiles(REDACT):
            run(ingestor_aws, store, reviews(3), send=refusing('InvalidMessageContents', {'r1', 'r2'}))
        assert store.values[REFUSED] == '{"r1": 3, "r2": 2}'

    def test_a_dropped_item_that_is_later_sent_ends_its_mark(self, ingestor_aws, store):
        store.values[REFUSED] = '{"r1": 4}'
        with seeded_source_profiles(REDACT):
            run(ingestor_aws, store, reviews(3), send=echo_batch_success)
        assert store.values[REFUSED] == '{}'

    def test_its_first_two_refused_runs_hold_the_watermarks_back(self, ingestor_aws, store):
        send = refusing('InvalidMessageContents', {'r1'})
        with seeded_source_profiles(REDACT):
            outcomes = [run(ingestor_aws, store, reviews(3), send=send)[:3] for _ in range(2)]
        assert ([(type(outcome), completed, counted) for outcome, completed, counted in outcomes], store.values) == (
            [(RuntimeError, [], [])] * 2, {REFUSED: '{"r1": 2}', HELD: '2'})

    def test_beside_one_set_aside_each_is_counted_in_its_own_series(self, ingestor_aws, store):
        store.values[REFUSED] = '{"r1": 2}'
        # (r0's raw object kept, r1's not, its source's policy keeping none: the two kinds in one batch)
        with patch('_shared.base_ingestor.BaseIngestor.store_raw_to_s3', no_raw_for('r1')), \
                patch('_shared.base_ingestor.raw_archive_permitted', lambda *_a: False):
            outcome, [row], counted, _ = run(ingestor_aws, store, reviews(3),
                                             send=refusing('MessageTooLong', {'r0', 'r1'}))
        assert (outcome, [line.split(';')[0] for line in row['errors']], counted) == (
            {'status': 'success', 'items_processed': 1},
            ['r0: set aside, SQS refused it (MessageTooLong)',
             'r1: dropped, SQS refused it (MessageTooLong) on 3 runs in a row'],
            [('source=test_source', 1), ('source=test_source', 1), ('outcome=dropped', 1)])

    def test_none_is_dropped_until_each_reached_its_third(self, ingestor_aws, store):
        store.values[REFUSED] = '{"r1": 2}'
        with seeded_source_profiles(REDACT):
            outcome, completed, counted, _ = run(ingestor_aws, store, reviews(3),
                                                 send=refusing('InvalidMessageContents', {'r1', 'r2'}))
        assert (type(outcome), completed, counted, store.values) == (
            RuntimeError, [], [], {REFUSED: '{"r1": 3, "r2": 1}', HELD: '1'})

    def test_a_drop_in_one_batch_keeps_its_count_when_a_later_batch_fails(self, ingestor_aws, store):
        store.values[REFUSED] = '{"r0": 2}'
        with seeded_source_profiles(REDACT):
            outcome, _, counted, _ = run(ingestor_aws, store, reviews(101),
                                         send=refusing('InvalidMessageContents', {'r0', 'r100'}))
        assert (type(outcome), counted, store.values) == (
            RuntimeError, [('source=test_source', 1), ('outcome=dropped', 1)],
            {REFUSED: '{"r0": 3, "r100": 1}', HELD: '1'})

    def test_a_run_that_fails_otherwise_never_counts_toward_the_bound(self, ingestor_aws, store):
        refused = refusing('InvalidMessageContents', {'r1'})
        with seeded_source_profiles(REDACT):
            run(ingestor_aws, store, reviews(3), send=refused)
            for _ in range(3):
                run(ingestor_aws, store, reviews(3), send=refusing('AccessDenied', {'r1'}))
            outcome, completed, _, _ = run(ingestor_aws, store, reviews(3), send=refused)
        assert (type(outcome), completed, store.values) == (RuntimeError, [], {REFUSED: '{"r1": 2}', HELD: '2'})

    def test_a_run_that_completes_ends_its_own_items_runs_in_a_row_only(self, ingestor_aws, store):
        # (a run in parts, such as the app reviews': another part's item keeps its count)
        store.values[REFUSED] = '{"r1": 2, "other": 1}'
        with seeded_source_profiles(REDACT):
            outcome, _, _, _ = run(ingestor_aws, store, reviews(3), send=echo_batch_success)
        assert (outcome, store.values[REFUSED]) == ({'status': 'success', 'items_processed': 3}, '{"other": 1}')

    def test_a_run_none_of_whose_items_was_refused_writes_no_count(self, ingestor_aws, store):
        store.values[REFUSED] = '{"other": 1}'
        writes: list[str] = []
        original = store.put_item
        store.put_item = lambda **kw: (writes.append(kw['Item']['source']), original(**kw))[1]
        with seeded_source_profiles(REDACT):
            run(ingestor_aws, store, reviews(3), send=echo_batch_success)
        assert (REFUSED in writes, store.values[REFUSED]) == (False, '{"other": 1}')

    @pytest.mark.parametrize('stored', ['not json', '[1]', '{"r1": "2"}', '{"r1": true}', '{"r1": 0}', '{"r1": -5}'])
    def test_a_count_that_does_not_read_as_one_starts_again(self, ingestor_aws, store, stored):
        store.values[REFUSED] = stored
        with seeded_source_profiles(REDACT):
            outcome, _, _, _ = run(ingestor_aws, store, reviews(3), send=refusing('InvalidMessageContents', {'r1'}))
        assert (type(outcome), store.values[REFUSED]) == (RuntimeError, '{"r1": 1}')

    def test_it_keeps_the_newest_two_hundred(self, ingestor_aws, store):
        store.values[REFUSED] = json.dumps({f'x{n}': 1 for n in range(200)})
        with seeded_source_profiles(REDACT):
            run(ingestor_aws, store, reviews(3), send=refusing('InvalidMessageContents', {'r1'}))
        kept = json.loads(store.values[REFUSED])
        assert (len(kept), next(iter(kept)), list(kept)[-1]) == (200, 'x1', 'r1')

    def test_a_count_that_cannot_be_read_holds_it_back_and_writes_none(self, ingestor_aws):
        store = FailingRefusedRead()
        send = refusing('InvalidMessageContents', {'r1'})
        with seeded_source_profiles(REDACT):
            outcomes = [run(ingestor_aws, store, reviews(3), send=send)[0] for _ in range(3)]
        assert ([type(outcome) for outcome in outcomes], store.values) == ([RuntimeError] * 3, {})

    def test_an_item_with_no_id_is_held_back_and_never_counted(self, ingestor_aws, store):
        items = [{**item, 'id': ''} if item['id'] == 'r1' else item for item in reviews(3)]
        with seeded_source_profiles(REDACT):
            outcomes = [run(ingestor_aws, store, items, send=refusing('InvalidMessageContents', {''}))[0]
                        for _ in range(3)]
        assert ([type(outcome) for outcome in outcomes], store.values) == ([RuntimeError] * 3, {})

    def test_in_a_workspace_its_count_is_listed_before_it_is_written(self, ingestor_aws, monkeypatch):
        # (shared/ws_repo.py: the workspace's delete finds every watermark through its directory row)
        ingestor, events = listed_in_a_workspace(ingestor_aws, monkeypatch, reviews(1),
                                                 send=refusing('InvalidMessageContents', {'r0'}))
        with seeded_source_profiles(workspaces={WS: REDACT}), patch('_shared.sqs_utils.metrics'), \
                pytest.raises(RuntimeError):
            ingestor.run()
        assert events == ['list test_source#refused_runs', f'put WS#{WS}#test_source#refused_runs',
                          'list test_source#refused_held_runs', f'put WS#{WS}#test_source#refused_held_runs']


class TestARefusedItemWithNoRawObjectForAnotherCause:
    """No raw bucket, or a raw write that failed: a later run may keep its raw copy, so it is never counted."""

    def test_a_raw_write_that_failed_is_held_back_on_every_run(self, ingestor_aws, store):
        with patch('_shared.base_ingestor.BaseIngestor.store_raw_to_s3', no_raw_for('r1')):
            outcomes = [run(ingestor_aws, store, reviews(3), send=refusing('MessageTooLong', {'r1'}))[:3]
                        for _ in range(3)]
        assert ([(type(outcome), completed, counted) for outcome, completed, counted in outcomes], store.values) == (
            [(RuntimeError, [], [])] * 3, {})

    def test_a_profile_that_cannot_be_read_holds_it_back(self, ingestor_aws, store):
        def unreadable(*_args):
            raise RuntimeError('profiles unavailable')

        with seeded_source_profiles(REDACT), patch('_shared.base_ingestor.raw_archive_permitted', unreadable):
            outcome, _, _, _ = run(ingestor_aws, store, reviews(3), send=refusing('InvalidMessageContents', {'r1'}))
        assert (type(outcome), store.values) == (RuntimeError, {})


class TestAnyOtherFailureHoldsTheWatermarksBack:
    @pytest.mark.parametrize('code', ['AccessDenied', 'KMS.AccessDeniedException', 'Unlisted'])
    def test_a_sender_fault_that_is_not_the_messages_own(self, ingestor_aws, store, code):
        outcome, completed, counted, _ = run(ingestor_aws, store, reviews(3), send=refusing(code, {'r1'}))
        assert (type(outcome), completed, counted, store.values) == (RuntimeError, [], [], {})
