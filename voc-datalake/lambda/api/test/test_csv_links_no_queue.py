"""With no processing queue configured (a local run, a test), a CSV dataset upload's unchanged rows are reported
queued to link and nothing is sent (7.183.00, ``_queue_links``), as the upload's rows are (``_send_items_to_sqs``)."""
from unittest.mock import patch

import pytest
from test_csv_dataset_links import _csv, _store_unchanged
from test_csv_dataset_links import archived as _archived
from test_csv_dataset_links import feedback as _links_feedback
from test_csv_dataset_links import no_source_profiles as _links_profiles
from test_manual_import_csv_dataset import DATASET, _post

#: The handler's feedback world, its unconfigured source profiles (test_manual_import_csv_dataset.py's, as
#: test_csv_dataset_links.py names them) and the upload's archived file.
feedback = _links_feedback
no_source_profiles = _links_profiles
archived = _archived


@pytest.mark.usefixtures('archived')
def test_with_no_queue_the_unchanged_rows_are_reported_queued_and_nothing_is_sent(
        feedback, api_gateway_event, lambda_context) -> None:
    table, sqs = feedback
    csv_text = _csv(3)
    _store_unchanged(table, csv_text)
    with patch('manual_import_handler.PROCESSING_QUEUE_URL', ''):
        status, body = _post(api_gateway_event, lambda_context, {'csv_text': csv_text, 'dataset_name': DATASET})
    assert (status, body['links_queued'], 'errors' in body) == (200, 3, False)
    assert sqs.send_message_batch.call_count == 0
