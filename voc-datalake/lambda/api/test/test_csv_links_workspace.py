"""A CSV dataset upload in a workspace links its unchanged rows under the workspace (7.183.00): the ``csv_links``
batch carries the request's workspace (never the body's) and the URI of the file archived under ``ws/<ws>/raw/``, so
the processor links the workspace's own items to the workspace's own file
(processor/test/test_csv_link_batches.py: a workspace batch links the workspace's item)."""
from test_manual_import_workspace import ADMIN_A, BUCKET, CSV, WS_A, WS_B, _call
from test_manual_import_workspace import world as _workspace_world

import manual_import_handler as h
from shared.csv_datasets import csv_row_id_v2, dataset_key
from shared.csv_links import CSV_LINKS
from shared.feedback_keys import feedback_item_id

#: The workspace manual-import world (test_manual_import_workspace.py's fixture).
world = _workspace_world
DATASET = 'Example reviews'


def _store_unchanged(feedback) -> None:
    """Both rows as the processor stored them in workspace A from an earlier upload of the same file."""
    key = str(dataset_key(DATASET))
    items, _ = h._parse_csv_to_items(CSV, 'csv_upload', None, key)
    for item in items:
        stored = feedback_item_id('manual_import', csv_row_id_v2(key, item['csv_row_id']))
        feedback.put_item(Item={'pk': f'WS#{WS_A}#SOURCE#manual_import', 'sk': f'FEEDBACK#{stored}',
                                'csv_content_hash': item['content_hash'], 'original_text': item['text']})


def test_a_workspace_re_upload_queues_its_links_in_the_workspace_for_its_own_file(world, lambda_context) -> None:
    _store_unchanged(world.feedback)
    status, body = _call(lambda_context, 'POST', '/scrapers/manual/csv-upload', claims=ADMIN_A, ws=WS_A,
                         body={'csv_text': CSV, 'dataset_name': DATASET, 'workspace_id': WS_B})
    (message,) = world.messages()
    [key] = world.keys()
    assert (status, body['imported_count'], body['links_queued']) == (200, 0, 2)
    assert key.startswith(f'ws/{WS_A}/raw/csv_upload/')
    assert message['workspace_id'] == WS_A
    assert message[CSV_LINKS]['s3_raw_uri'] == f's3://{BUCKET}/{key}'
    assert len(message[CSV_LINKS]['ids']) == 2

