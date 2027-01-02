"""A CSV dataset upload's unchanged rows link the file it archived (7.183.00, shared/csv_links.py): one ``csv_links``
message per 100 of their ids, carrying the source, the ids and the file's URI and nothing of the rows, counted in the
answer and the import history (``links_queued``: what an erasure of those items will find). None without an archive
of the whole file; a batch the queue refuses is left out of the count and said, and no row fails for it."""
from unittest.mock import patch

import pytest
from test_manual_import_csv_dataset import DATASET, _hash_of, _post, _sent, _store
from test_manual_import_csv_dataset import _no_source_profiles as _dataset_profiles
from test_manual_import_csv_dataset import feedback as _dataset_feedback

from shared.csv_datasets import csv_row_id_v2, dataset_key
from shared.csv_links import CSV_LINKS

#: The handler's feedback world and its unconfigured source profiles (test_manual_import_csv_dataset.py's fixtures).
feedback = _dataset_feedback
no_source_profiles = _dataset_profiles
URI = 's3://test-raw-data/raw/csv_upload/2026/11/29/job.csv'
DATASET_KEY = str(dataset_key(DATASET))


def _csv(rows: int) -> str:
    return 'id,text\n' + ''.join(f'{n},review {n}\n' for n in range(1, rows + 1))


def _store_unchanged(table, csv_text: str) -> None:
    for row, content_hash in _hash_of(csv_text).items():
        _store(table, csv_row_id_v2(DATASET_KEY, row), content_hash)


def _links(sqs) -> list[dict]:
    return [message[CSV_LINKS] for message in _sent(sqs) if CSV_LINKS in message]


@pytest.fixture
def archived():
    with patch('manual_import_handler._archive_csv_file', return_value=URI):
        yield


@pytest.mark.usefixtures('archived')
def test_a_250_row_upload_with_no_change_sends_3_link_messages(feedback, api_gateway_event, lambda_context):
    table, sqs = feedback
    csv_text = _csv(250)
    _store_unchanged(table, csv_text)
    with patch('manual_import_handler._record_run') as recorded:
        status, body = _post(api_gateway_event, lambda_context, {'csv_text': csv_text, 'dataset_name': DATASET})
    links = _links(sqs)
    assert (status, body['imported_count'], body['links_queued']) == (200, 0, 250)
    assert [len(batch['ids']) for batch in links] == [100, 100, 50]
    assert {(batch['source_platform'], batch['s3_raw_uri']) for batch in links} == {('manual_import', URI)}
    assert [set(batch) for batch in links] == [{'source_platform', 'ids', 's3_raw_uri'}] * 3
    assert recorded.call_args.kwargs['links_queued'] == 250


@pytest.mark.usefixtures('archived')
def test_only_the_unchanged_rows_are_linked(feedback, api_gateway_event, lambda_context):
    table, sqs = feedback
    _store_unchanged(table, _csv(2))
    status, body = _post(api_gateway_event, lambda_context, {'csv_text': _csv(3), 'dataset_name': DATASET})
    (batch,) = _links(sqs)
    assert (status, body['imported_count'], body['links_queued']) == (200, 1, 2)
    assert batch['ids'] == [csv_row_id_v2(DATASET_KEY, str(n)) for n in (1, 2)]


def test_without_an_archive_of_the_file_nothing_is_linked(feedback, api_gateway_event, lambda_context):
    table, sqs = feedback
    _store_unchanged(table, _csv(2))
    status, body = _post(api_gateway_event, lambda_context, {'csv_text': _csv(2), 'dataset_name': DATASET})
    assert (status, body['links_queued'], _links(sqs)) == (200, 0, [])


@pytest.mark.usefixtures('archived')
def test_a_batch_the_queue_refuses_is_left_out_of_the_count_and_said(feedback, api_gateway_event, lambda_context):
    table, sqs = feedback
    csv_text = _csv(150)
    _store_unchanged(table, csv_text)
    sqs.send_message_batch.side_effect = lambda Entries, **_kw: {
        'Successful': [{'Id': e['Id']} for e in Entries[1:]],
        'Failed': [{'Id': Entries[0]['Id'], 'Message': 'throttled'}]}
    with patch('manual_import_handler._record_run') as recorded:
        status, body = _post(api_gateway_event, lambda_context, {'csv_text': csv_text, 'dataset_name': DATASET})
    assert (status, body['links_queued'], body['errors']) == (200, 50, ['link batch 0: throttled'])
    # (kept on the run, among its warnings, so its history says why the count is short)
    run = recorded.call_args.kwargs
    assert (run['links_queued'], run['warnings'], run['errors']) == (50, ['link batch 0: throttled'], [])


def test_an_upload_without_a_dataset_says_nothing_of_links(feedback, api_gateway_event, lambda_context):
    _table, sqs = feedback
    status, body = _post(api_gateway_event, lambda_context, {'csv_text': _csv(2)})
    assert (status, 'links_queued' in body, _links(sqs)) == (200, False, [])
