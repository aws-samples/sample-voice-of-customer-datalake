"""7.604.00, the owner's (d) (2) (12-15 18:21): the processor writes no item an erasure removed when the rule says so
(shared/erased_items.py): a message queued before the removal (a redelivery, a DLQ redrive) is refused whatever
removed it; one queued after it only when a person's or an item's erasure request did. Through ``record_handler``
(SQS's SentTimestamp read there), on a fake voc-aggregates; the enrichment and the put are stubbed (the idempotency
cases on real Powertools over a moto table, ``store``)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord

from processor import handler
from processor.test import test_idempotency_outcome
from processor.test.sqs_fixtures import sqs_record

DELETED = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
BEFORE, AFTER = DELETED - timedelta(hours=1), DELETED + timedelta(hours=1)


class Aggregates:
    """voc-aggregates' GetItem on a dict of rows by (pk, sk), each read's key kept."""

    def __init__(self) -> None:
        self.rows: dict[tuple[str, str], dict[str, Any]] = {}
        self.reads: list[tuple[str, str]] = []
        self.consistent: list[object] = []   # (7.610.00) each read's ConsistentRead, as asked

    def get_item(self, *, Key: dict[str, str], **read: Any) -> dict[str, Any]:
        self.reads.append((Key['pk'], Key['sk']))
        self.consistent.append(read.get('ConsistentRead'))
        row = self.rows.get((Key['pk'], Key['sk']))
        return {'Item': row} if row is not None else {}

    def put_item(self, **_write: Any) -> dict[str, Any]:   # the processor's own log rows
        return {}


@pytest.fixture
def _no_tombstones() -> None:
    """The real rule here (conftest.py's stand-in overridden)."""


#: voc-idempotency on moto (the outcome tests' own fixture, shared by name: no conftest.py changed).
store = test_idempotency_outcome.store


@pytest.fixture
def tombstones() -> Iterator[Aggregates]:
    """The fake voc-aggregates the rule reads (the idempotency layer left as the test sets it)."""
    table = Aggregates()
    with patch.object(handler, 'aggregates_table', table):
        yield table


@pytest.fixture
def aggregates(tombstones: Aggregates) -> Iterator[Aggregates]:
    """``tombstones``, with no idempotency layer."""
    with patch.object(handler, 'persistence_layer', None):
        yield tombstones


#: The sample record's own feedback id (``feedback_id_of``: its source and message id), its tombstone's key.
SAMPLE_ID = handler.feedback_id_of({'source_platform': 'webscraper', 'id': 'test-source-id-123'})


def _erased(table: Aggregates, **fields: Any) -> None:
    table.rows[('AUDIT#tombstone#webscraper', SAMPLE_ID)] = {
        'pk': 'AUDIT#tombstone#webscraper', 'sk': SAMPLE_ID, 'mode': 'erase', 'deleted_at': DELETED.isoformat(),
        **fields}


def _run(body: dict[str, Any], sent: datetime, ingested: datetime | None) -> tuple[dict[str, Any], Any, Any]:
    """One SQS record through the handler: its outcome, the put and the metric mocks."""
    message = {**body, **({'ingested_at': ingested.isoformat()} if ingested else {})}
    record = sqs_record('m1', message)
    record['attributes'] = {'SentTimestamp': str(int(sent.timestamp() * 1000))}
    item = {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': SAMPLE_ID, 'source_platform': 'webscraper',
            'llm_metadata': {}}
    with patch.object(handler, 'process_feedback', return_value=item), \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write, \
            patch.object(handler, 'count_metric') as metric:
        outcome = handler.record_handler(SQSRecord(record))
    return outcome, write, metric


def _erasing_while_enriched(table: Aggregates, item: dict[str, Any]) -> Any:
    """A stand-in ``process_feedback`` that returns ``item`` after a person's erasure removed it (its tombstone
    written while the models ran)."""
    def enriched(_raw: dict[str, Any], _scope: Any) -> dict[str, Any]:
        _erased(table, kind='request')
        return item

    return enriched


def _handled_with(record: dict[str, Any], enriched: Any) -> tuple[dict[str, Any], Any]:
    """``record`` through ``record_handler`` with ``enriched`` as ``process_feedback``: its outcome and the put mock."""
    with patch.object(handler, 'process_feedback', side_effect=enriched), \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        return handler.record_handler(SQSRecord(record)), write


def _counted(metric: Any) -> list[str]:
    return [call.args[0] for call in metric.call_args_list]


def test_a_redelivery_of_a_message_queued_before_an_erasure_writes_nothing(aggregates, sample_sqs_record):
    _erased(aggregates, kind='source')
    outcome, write, metric = _run(sample_sqs_record, BEFORE, BEFORE)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()
    assert 'ErasedItemRefused' in _counted(metric)


def test_a_dlq_redrive_of_an_erased_item_writes_nothing(aggregates, sample_sqs_record):
    """Its SentTimestamp is the redrive's, after the erasure; its body was ingested before: the earlier wins."""
    _erased(aggregates, kind='retention')
    outcome, write, _metric = _run(sample_sqs_record, AFTER, BEFORE)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


def test_a_new_import_after_a_persons_erasure_request_is_refused(aggregates, sample_sqs_record):
    _erased(aggregates, kind='request')
    outcome, write, _metric = _run(sample_sqs_record, AFTER, AFTER)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


@pytest.mark.parametrize('kind', ['source', 'retention'])
def test_a_new_import_after_a_whole_source_erase_or_a_retention_removal_is_written(aggregates, sample_sqs_record,
                                                                                    kind):
    _erased(aggregates, kind=kind)
    outcome, write, _metric = _run(sample_sqs_record, AFTER, AFTER)
    assert outcome == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()


@pytest.mark.usefixtures('aggregates')
def test_an_item_with_no_tombstone_is_processed_as_before(sample_sqs_record):
    outcome, write, metric = _run(sample_sqs_record, AFTER, AFTER)
    assert outcome == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()
    assert 'ErasedItemRefused' not in _counted(metric)


def test_an_old_tombstone_reads_its_job_a_whole_source_erase_lets_a_reimport_through(aggregates, sample_sqs_record):
    _erased(aggregates, job_id='er_0123456789ab')
    aggregates.rows[('JOB#erasure', 'er_0123456789ab')] = {
        'pk': 'JOB#erasure', 'sk': 'er_0123456789ab', 'field': 'source'}
    outcome, write, _metric = _run(sample_sqs_record, AFTER, AFTER)
    assert outcome == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()


def test_an_old_tombstone_whose_job_is_not_read_refuses(aggregates, sample_sqs_record):
    _erased(aggregates, job_id='er_0123456789ab')
    outcome, write, _metric = _run(sample_sqs_record, AFTER, AFTER)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


def test_the_refusal_names_the_tombstones_kind_and_time_never_the_text(aggregates, sample_sqs_record):
    _erased(aggregates, kind='request')
    with patch.object(handler.logger, 'info') as info:
        _run(sample_sqs_record, AFTER, AFTER)
    logged = [json.dumps(call.kwargs.get('extra', {})) for call in info.call_args_list]
    assert any('"kind": "request"' in line and DELETED.isoformat() in line for line in logged)
    assert not any(sample_sqs_record['text'] in line for line in logged)


def test_a_refused_item_is_never_enriched(aggregates, sample_sqs_record):
    """Read before the enrichment: its text goes to no model (TENETS.md D5)."""
    _erased(aggregates, kind='request')
    record = sqs_record('m1', {**sample_sqs_record, 'ingested_at': AFTER.isoformat()})
    record['attributes'] = {'SentTimestamp': str(int(AFTER.timestamp() * 1000))}
    with patch.object(handler, 'process_feedback') as process, patch.object(handler, 'write_to_dynamodb') as write:
        outcome = handler.record_handler(SQSRecord(record))
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    process.assert_not_called()
    write.assert_not_called()


def test_an_erased_radar_review_is_not_stored_again(aggregates, sample_sqs_record):
    _erased(aggregates, kind='request')
    with patch.object(handler, 'radar_table', object()), \
            patch.object(handler.radar_store, 'store_item') as store, \
            patch.object(handler.radar_store, 'is_stored', return_value=False), \
            patch.object(handler, 'build_feedback_item') as build:
        outcome = handler.process_radar_record(dict(sample_sqs_record, ingested_at=AFTER.isoformat()), 'Rival', None)
    assert outcome == {'status': 'skipped', 'reason': 'erased', 'radar': True}
    store.assert_not_called()
    build.assert_not_called()


@pytest.mark.parametrize('kind', ['request', 'source', 'retention'])
def test_a_redrive_with_no_body_time_and_a_new_sqs_time_is_refused(aggregates, sample_sqs_record, kind):
    """voc-lead's 18:58: SQS's time alone is no queued time (a redrive's is new): refused, whatever removed the item."""
    _erased(aggregates, kind=kind)
    outcome, write, _metric = _run({k: v for k, v in sample_sqs_record.items() if k != 'ingested_at'}, AFTER, None)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


def test_a_replayed_stored_item_is_checked_at_write(aggregates, sample_sqs_record):
    """A record a release before 7.604.00 stored answers with the item itself: written through ``_write_processed``,
    whose own read refuses it when the rule does (nothing put; raised for ``_processed`` to answer)."""
    _erased(aggregates, kind='request')
    item = {'pk': 'SOURCE#webscraper', 'sk': f'FEEDBACK#{SAMPLE_ID}', 'feedback_id': SAMPLE_ID,
            'source_platform': 'webscraper', 'llm_metadata': {}}
    raw = {**sample_sqs_record, 'ingested_at': AFTER.isoformat()}
    with patch.object(handler, 'write_to_dynamodb', return_value=True) as write, \
            pytest.raises(handler._ErasedMeanwhile) as raised:
        handler._write_processed(raw, item, None)
    assert raised.value.outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


def test_a_csv_reimport_after_a_whole_source_erase_is_written(aggregates, sample_sqs_record):
    """voc-lead's 18:58: the manual import's own message (``_queued``) carries its ``ingested_at``, after the erase,
    over a time the row carried from before it."""
    from api import manual_import_handler

    _erased(aggregates, kind='source')
    with patch('shared.queued_stamp.now_iso', return_value=AFTER.isoformat()):
        body = json.loads(manual_import_handler._queued({**sample_sqs_record, 'ingested_at': BEFORE.isoformat()}, None))
    assert body['ingested_at'] == AFTER.isoformat()
    outcome, write, _metric = _run(body, AFTER, None)
    assert outcome == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()


def test_a_removal_during_the_enrichment_is_seen_before_the_put(aggregates, sample_sqs_record):
    """Round 3: the rule is read again just before the put; a person's erasure that lands while the models run (its
    tombstone written, the item deleted) leaves nothing written."""
    item = {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': SAMPLE_ID, 'source_platform': 'webscraper',
            'llm_metadata': {}}

    enriched = _erasing_while_enriched(aggregates, item)
    record = sqs_record('m1', {**sample_sqs_record, 'ingested_at': BEFORE.isoformat()})
    record['attributes'] = {'SentTimestamp': str(int(BEFORE.timestamp() * 1000))}
    outcome, write = _handled_with(record, enriched)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()
    assert aggregates.reads.count(('AUDIT#tombstone#webscraper', SAMPLE_ID)) == 2   # before the models, before the put


def test_a_refusal_is_never_stored_so_a_reimport_within_the_hour_is_written(tombstones, store, sample_sqs_record):
    """Round 3: a redrive from before this release (no ``ingested_at``) is refused after a whole-source erase; the
    refusal is answered outside the idempotent wrapper, so the same row's re-import minutes later (stamped after the
    erase, the same idempotency key) is written, not answered "erased" from the store."""
    _erased(tombstones, kind='source')
    old = {k: v for k, v in sample_sqs_record.items() if k != 'ingested_at'}
    first, write, _metric = _run(old, AFTER, None)
    assert first == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()
    assert store.scan()['Items'] == []
    again, write, _metric = _run(old, AFTER, AFTER)
    assert again == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()


def test_a_refusal_at_the_put_is_never_stored(tombstones, store, sample_sqs_record):
    """Round 3: a removal during the enrichment refuses the put; the idempotent wrapper keeps no record of it."""
    item = {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': SAMPLE_ID,
            'source_platform': 'webscraper',
            'llm_metadata': {}}

    enriched = _erasing_while_enriched(tombstones, item)
    record = sqs_record('m1', {**sample_sqs_record, 'ingested_at': BEFORE.isoformat()})
    outcome, write = _handled_with(record, enriched)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()
    assert store.scan()['Items'] == []


@pytest.mark.usefixtures('store')
def test_an_outcome_stored_before_a_removal_does_not_stop_a_reimport(tombstones, sample_sqs_record):
    """Round 3: an item written, then removed by a whole-source erase within the record's hour: the re-import (the
    same key) finds the stored "success", and since the rule lets it through it is processed and written again."""
    first, write, _metric = _run(sample_sqs_record, BEFORE, BEFORE)
    assert first == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()
    _erased(tombstones, kind='source')
    again, write, _metric = _run(sample_sqs_record, AFTER, AFTER)
    assert again == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_called_once()


@pytest.mark.usefixtures('tombstones', 'store')
def test_a_redelivery_with_no_removal_is_still_answered_from_the_store(sample_sqs_record):
    """Round 3: with no tombstone a replay writes nothing, as part (1) has it."""
    _run(sample_sqs_record, BEFORE, BEFORE)
    again, write, metric = _run(sample_sqs_record, BEFORE, BEFORE)
    assert again == {'status': 'success', 'feedback_id': SAMPLE_ID}
    write.assert_not_called()
    assert 'IdempotencyReplayed' in _counted(metric)


def test_a_radar_review_removed_during_its_enrichment_is_not_stored(aggregates, sample_sqs_record):
    """Round 3: the Radar path reads the rule again before its store."""
    def built(*_args: Any) -> dict[str, Any]:
        _erased(aggregates, kind='request')
        return {'feedback_id': SAMPLE_ID}

    raw = {**sample_sqs_record, 'ingested_at': BEFORE.isoformat()}
    with patch.object(handler, 'radar_table', object()), \
            patch.object(handler.radar_store, 'is_stored', return_value=False), \
            patch.object(handler, 'build_feedback_item', side_effect=built), \
            patch.object(handler.radar_store, 'radar_item', side_effect=lambda item, *_a, **_k: item), \
            patch.object(handler.radar_store, 'store_item') as store_item:
        outcome = handler.process_radar_record(raw, 'Brand', None)
    assert outcome == {'status': 'skipped', 'reason': 'erased', 'radar': True}
    store_item.assert_not_called()
    assert aggregates.reads.count(('AUDIT#tombstone#webscraper', SAMPLE_ID)) == 2   # before the models, the store


@pytest.mark.usefixtures('aggregates')
def test_the_sqs_time_is_this_records_only(sample_sqs_record):
    """Round 3: ``record_handler`` sets the record's SQS time while it runs and resets it after."""
    seen: list[str | None] = []

    def enriched(_raw: dict[str, Any], _scope: Any) -> dict[str, Any]:
        seen.append(handler._SQS_SENT.get())
        return {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': SAMPLE_ID, 'llm_metadata': {}}

    record = sqs_record('m1', {**sample_sqs_record, 'ingested_at': BEFORE.isoformat()})
    record['attributes'] = {'SentTimestamp': '1765800000000'}
    with patch.object(handler, 'process_feedback', side_effect=enriched), \
            patch.object(handler, 'write_to_dynamodb', return_value=True):
        handler.record_handler(SQSRecord(record))
    assert seen == ['1765800000000']
    assert handler._SQS_SENT.get() is None


def test_an_sqs_time_before_the_bodys_and_the_removal_refuses(aggregates, sample_sqs_record):
    """Round 4: SQS's time, earlier than the body's, is the queued time: before a whole-source erase, refused."""
    _erased(aggregates, kind='source')
    outcome, write, _metric = _run(sample_sqs_record, BEFORE, AFTER)
    assert outcome == {'status': 'skipped', 'reason': 'erased'}
    write.assert_not_called()


def test_a_reimport_behind_an_in_progress_copy_is_retried(tombstones, sample_sqs_record):
    """Round 4: a message the rule lets write a removed item, meeting another copy's in-progress record (maybe one
    queued before the removal, to be refused at its put), fails for SQS to retry: never acked as in progress."""
    _erased(tombstones, kind='source')
    record = sqs_record('m1', {**sample_sqs_record, 'ingested_at': AFTER.isoformat()})
    busy = handler.IdempotencyAlreadyInProgressError('in progress')
    with patch.object(handler, 'persistence_layer', object()), patch.object(handler, 'idempotency_config', object()), \
            patch.object(handler, '_process_feedback_idempotent', side_effect=busy), \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write, \
            patch.object(handler, 'count_metric') as metric, pytest.raises(handler.ReimportBehindInProgressError):
        handler.record_handler(SQSRecord(record))
    write.assert_not_called()
    assert 'ErasedReimportRetried' in _counted(metric)


@pytest.mark.usefixtures('tombstones')
def test_an_in_progress_copy_with_no_removal_is_still_skipped(sample_sqs_record):
    """Round 4: with no tombstone, another copy's in-progress record skips this one, as before."""
    busy = handler.IdempotencyAlreadyInProgressError('in progress')
    with patch.object(handler, 'persistence_layer', object()), patch.object(handler, 'idempotency_config', object()), \
            patch.object(handler, '_process_feedback_idempotent', side_effect=busy):
        outcome = handler.record_handler(SQSRecord(sqs_record('m1', sample_sqs_record)))
    assert outcome == {'status': 'skipped', 'reason': 'idempotency_in_progress'}


@pytest.mark.parametrize('stored', [None, {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': 'old'}])
def test_an_old_shape_replay_of_a_removed_item_is_processed_again(tombstones, sample_sqs_record, stored):
    """Round 4: a record a release before stored (the item, or None) answers a re-import the rule lets through: the
    re-import is processed again (its own content), not written from the stored item nor skipped as a duplicate."""
    _erased(tombstones, kind='source')
    fresh = {'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#f1', 'feedback_id': SAMPLE_ID, 'llm_metadata': {}}
    with patch.object(handler, 'persistence_layer', object()), patch.object(handler, 'idempotency_config', object()), \
            patch.object(handler, '_process_feedback_idempotent', return_value=stored), \
            patch.object(handler, 'process_feedback', return_value=fresh) as process, \
            patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        outcome = handler.record_handler(SQSRecord(sqs_record('m1', {**sample_sqs_record,
                                                                      'ingested_at': AFTER.isoformat()})))
    assert outcome == {'status': 'success', 'feedback_id': SAMPLE_ID}
    process.assert_called_once()
    write.assert_called_once_with(fresh, None)


def test_every_read_of_the_rule_is_strongly_consistent(aggregates, sample_sqs_record):
    """(7.610.00) The tombstone and an old tombstone's job row are read strongly: an erasure's tombstone, written a
    moment before, is seen by the next message (an eventually consistent read could miss it and write the item back)."""
    _erased(aggregates, job_id='er_0123456789ab')
    aggregates.rows[('JOB#erasure', 'er_0123456789ab')] = {
        'pk': 'JOB#erasure', 'sk': 'er_0123456789ab', 'field': 'source'}
    _run(sample_sqs_record, AFTER, AFTER)
    assert ('AUDIT#tombstone#webscraper', SAMPLE_ID) in aggregates.reads
    assert ('JOB#erasure', 'er_0123456789ab') in aggregates.reads
    assert aggregates.consistent == [True] * len(aggregates.reads)
