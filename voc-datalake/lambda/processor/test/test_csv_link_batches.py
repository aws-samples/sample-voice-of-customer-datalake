"""A CSV dataset upload's unchanged rows link the file archived with them (7.183.00, shared/csv_links.py): the API
queues one ``csv_links`` message per batch of their ids, and the processor links each stored item's ``also_in_files``
to that file with the conditional write a skipped duplicate uses (shared/raw_file_links.py), so an erasure of the item
lists the file. A batch creates nothing, writes nothing twice, and derives every key itself (the workspace the message
names, the source, the id), never from the message. On moto, through the real ``record_handler``."""
from unittest.mock import patch

import pytest

from processor import handler
from processor.test.test_csv_updates import ROW_ID, csv_message, deliver, items, world
from shared.csv_datasets import csv_row_id_v2
from shared.csv_links import CSV_LINKS
from shared.source_profiles import SourceSettings

BUCKET = 'test-raw-data'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DAY = '2026/01/15'
FIRST = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-1.csv'
AGAIN = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-2.csv'
OTHER_ROW = csv_row_id_v2('example air q3', '4712')


@pytest.fixture(autouse=True)
def _raw_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)


def links(ids: list[str], uri: str = AGAIN, **extra: object) -> dict:
    return {CSV_LINKS: {'source_platform': 'manual_import', 'ids': ids, 's3_raw_uri': uri}, **extra}


def by_id(feedback) -> dict[str, dict]:
    return {item['source_id']: item for item in items(feedback)}


def test_a_batch_links_every_stored_item_to_its_file() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message(id=OTHER_ROW, csv_row_id='4712', s3_raw_uri=FIRST))
        assert deliver(links([ROW_ID, OTHER_ROW])) == {'status': 'linked', 'ids': 2}
        stored = by_id(feedback)
    assert {key: item.get('also_in_files') for key, item in stored.items()} == {ROW_ID: {AGAIN}, OTHER_ROW: {AGAIN}}


def test_a_batch_whose_item_is_gone_links_the_rest_and_creates_nothing() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(links([OTHER_ROW, ROW_ID]))
        stored = items(feedback)
    # (read with .get: an item a broken write created has no source_id, and must show in the comparison)
    assert [(item.get('source_id'), item.get('also_in_files')) for item in stored] == [(ROW_ID, {AGAIN})]


def test_a_redelivered_batch_writes_nothing_twice() -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(links([ROW_ID]))
        (before,) = items(feedback)
        with patch.object(handler, 'count_metric') as counted:
            deliver(links([ROW_ID]))
        (after,) = items(feedback)
    assert after == before
    assert 'UploadFileLinked' not in [call.args[0] for call in counted.call_args_list]


def test_a_batch_never_writes_another_scopes_item_nor_a_file_that_is_no_upload_of_its_own() -> None:
    foreign = f's3://{BUCKET}/ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/raw/csv_upload/{DAY}/up-2.csv'
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(links([ROW_ID], foreign))
        deliver(links([ROW_ID], workspace_id='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
        (item,) = items(feedback)
    assert 'also_in_files' not in item


@pytest.mark.parametrize('body', [
    {CSV_LINKS: {'source_platform': 'manual_import', 'ids': [], 's3_raw_uri': AGAIN}},
    {CSV_LINKS: {'source_platform': 'manual_import', 'ids': ['x'] * 101, 's3_raw_uri': AGAIN}},
    {CSV_LINKS: {'source_platform': 'manual_import', 'ids': [ROW_ID]}},
    {CSV_LINKS: {'source_platform': 'manual_import', 'ids': [ROW_ID], 's3_raw_uri': AGAIN, 'pk': 'SOURCE#x'}},
    {CSV_LINKS: {'source_platform': 'manual_import', 'ids': [ROW_ID], 's3_raw_uri': AGAIN}, 'text': 'smuggled'},
], ids=['no ids', 'past the batch size', 'no file', 'a key of its own', 'a record riding along'])
def test_a_malformed_batch_is_rejected_to_the_dead_letter_queue(body: dict) -> None:
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        with pytest.raises(handler.MessageRejectedError):
            deliver(body)
        (item,) = items(feedback)
    assert 'also_in_files' not in item


def test_a_failed_link_write_fails_the_message_after_trying_every_id() -> None:
    real = handler.table_view
    tried: list[str] = []

    class Flaky:
        def __init__(self, view) -> None:
            self.view = view

        def update_item(self, key, **kwargs):
            tried.append(key['sk'])
            if len(tried) == 1:
                from botocore.exceptions import ClientError
                raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}},
                                  'UpdateItem')
            return self.view.update_item(key, **kwargs)
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=FIRST))
        deliver(csv_message(id=OTHER_ROW, csv_row_id='4712', s3_raw_uri=FIRST))
        with patch.object(handler, 'table_view', lambda scope, table: Flaky(real(scope, table))), \
                pytest.raises(handler.LinkBatchError):
            deliver(links([ROW_ID, OTHER_ROW]))
        stored = by_id(feedback)
    assert len(tried) == 2
    assert [stored[ROW_ID].get('also_in_files'), stored[OTHER_ROW].get('also_in_files')] == [None, {AGAIN}]


@pytest.fixture
def workspace_settings():
    """The workspace's own settings, as the processor reads them for its messages: no dimensions, manual imports kept."""
    handler._settings_cache[('dimensions', WS)] = (float('inf'), [])
    handler._settings_cache[('sources', WS)] = (float('inf'), SourceSettings(
        [{'id': 'manual_import', 'label': 'Manual import', 'pii': 'allow'}], None))
    yield
    handler._settings_cache.pop(('dimensions', WS), None)
    handler._settings_cache.pop(('sources', WS), None)


@pytest.mark.usefixtures('workspace_settings')
def test_a_workspace_batch_links_the_workspaces_item_to_its_own_upload_file() -> None:
    first = f's3://{BUCKET}/ws/{WS}/raw/csv_upload/{DAY}/up-1.csv'
    again = f's3://{BUCKET}/ws/{WS}/raw/csv_upload/{DAY}/up-2.csv'
    with world() as (feedback, _llm):
        deliver(csv_message(s3_raw_uri=first, workspace_id=WS))
        assert deliver(links([ROW_ID], again, workspace_id=WS)) == {'status': 'linked', 'ids': 1}
        (item,) = items(feedback)
    assert item['pk'].startswith(f'WS#{WS}#')
    assert item.get('also_in_files') == {again}
