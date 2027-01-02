"""G210 (8.00.00): a redact source's message SQS keeps refusing is kept in quarantine before it is dropped.

On its third refused run in a row such a message is dropped (test_base_ingestor_set_aside.py). Since 8.00.00 a
``redact`` source's is first written, as the policy left it, under the run's scope's quarantine
(``quarantine/{source}/…`` deployment-wide, ``ws/{ws}/quarantine/{source}/…`` in a workspace; shared/quarantine.py),
write-once, and its key is named on the run's line. A ``summary_only`` source's is never kept. A quarantine write that
fails fails the run: nothing is dropped unkept.
"""
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from _shared.test.ingestor_fixtures import FakeWatermarks, with_mock_circuit_breaker
from _shared.test.test_base_ingestor_set_aside import BUCKET, REDACT, REFUSED, refusing
from _shared.test.test_base_ingestor_unsent_watermarks import reviews, watermarked_in
from _shared.test.workspace_fixtures import SCOPE, WS
from shared.ingest_tables import ingest_table
from shared.test.source_profile_fixtures import seeded_source_profiles
from shared.ws_repo import ws_table

SUMMARY_ONLY = [{'id': 'test_source', 'label': 'Test', 'pii': 'summary_only'}]
KEPT_AT = '; its redacted message is kept at '


@pytest.fixture
def store() -> FakeWatermarks:
    return FakeWatermarks()


def _items() -> list[dict]:
    """Three reviews, r1's naming an address the policy redacts."""
    return [{**item, 'text': 'Write to jane@example.com'} if item['id'] == 'r1' else item for item in reviews(3)]


def _watermarks(store: FakeWatermarks, scope):
    """voc-watermarks as the run sees it: deployment-wide, or through ``scope``'s own view."""
    if scope is None:
        return ingest_table(None, SimpleNamespace(Table=lambda _name: store), 'voc-watermarks', key='source')
    return ws_table(scope, store, key='source')


def _runs(ingestor_aws, store: FakeWatermarks, scope=None, times: int = 3) -> list:
    """``times`` runs over ``_items`` in ``scope`` (deployment-wide by default), SQS refusing r1: each run's
    ``(outcome or the exception it raised, its completed rows)``."""
    ingestor_aws.sqs.send_message_batch.side_effect = refusing('InvalidMessageContents', {'r1'})
    outcomes = []
    for _ in range(times):
        rows: list[dict] = []
        ingestor = with_mock_circuit_breaker(watermarked_in(scope, _items()))
        ingestor.watermarks_table = _watermarks(store, scope)
        with patch('_shared.base_ingestor.RAW_DATA_BUCKET', BUCKET), patch('_shared.sqs_utils.metrics'), \
                patch('_shared.base_ingestor.single_metric', create=True), \
                patch.object(ingestor, '_update_source_run_status', rows.append):
            try:
                outcome = ingestor.run()
            except (RuntimeError, ClientError) as error:  # (a held run, or a quarantine write refused)
                outcome = error
        outcomes.append((outcome, [row for row in rows if row.get('status') == 'completed']))
    return outcomes


def _quarantine_puts(ingestor_aws) -> list[dict]:
    return [call.kwargs for call in ingestor_aws.s3.put_object.call_args_list
            if '/quarantine/' in f"/{call.kwargs.get('Key', '')}"]


class TestARedactSource:
    def test_the_redacted_message_is_kept_write_once_before_the_drop_and_named(self, ingestor_aws, store):
        with seeded_source_profiles(REDACT):
            *_, (outcome, [row]) = _runs(ingestor_aws, store)

        [put] = _quarantine_puts(ingestor_aws)
        assert outcome == {'status': 'success', 'items_processed': 2}
        assert put['Bucket'] == BUCKET
        assert put['IfNoneMatch'] == '*'
        assert put['Key'].startswith('quarantine/test_source/')
        assert put['Key'].endswith('.json')
        assert '/r1/' in put['Key']
        body = json.loads(put['Body'])
        assert (body['item_id'], body['source_platform'], body['refused_code']) == (
            'r1', 'test_source', 'InvalidMessageContents')
        assert body['message']['text'] == 'Write to [EMAIL]'
        assert 'jane@example.com' not in put['Body']
        assert 'workspace_id' not in body['message']
        [line] = row['errors']
        assert line.endswith(f"{KEPT_AT}{put['Key']}")

    def test_in_a_workspace_it_is_kept_under_the_workspaces_own_root(self, ingestor_aws, store):
        with seeded_source_profiles(workspaces={WS: REDACT}):
            *_, (outcome, [row]) = _runs(ingestor_aws, store, SCOPE)

        [put] = _quarantine_puts(ingestor_aws)
        assert outcome == {'status': 'success', 'items_processed': 2}
        assert put['Key'].startswith(f'ws/{WS}/quarantine/test_source/')
        assert 'workspace_id' not in json.loads(put['Body'])['message']
        assert row['errors'][0].endswith(f"{KEPT_AT}{put['Key']}")

    def test_nothing_is_kept_before_the_drop(self, ingestor_aws, store):
        with seeded_source_profiles(REDACT):
            _runs(ingestor_aws, store, times=2)
        assert _quarantine_puts(ingestor_aws) == []

    def test_a_quarantine_write_that_fails_fails_the_run_and_drops_nothing(self, ingestor_aws, store):
        ingestor_aws.s3.put_object.side_effect = ClientError(
            {'Error': {'Code': 'AccessDenied', 'Message': 'm'}}, 'PutObject')
        with seeded_source_profiles(REDACT):
            *_, (outcome, completed) = _runs(ingestor_aws, store)

        assert isinstance(outcome, ClientError)
        assert completed == []
        # (the item's count stays at the bound, never marked dropped: the next run keeps it, then drops it)
        assert json.loads(store.values[REFUSED]) == {'r1': 3}
        assert 'test_source#newest' not in store.values


class TestASummaryOnlySource:
    def test_its_message_is_never_kept(self, ingestor_aws, store):
        with seeded_source_profiles(SUMMARY_ONLY):
            *_, (outcome, [row]) = _runs(ingestor_aws, store)

        assert outcome == {'status': 'success', 'items_processed': 2}
        assert _quarantine_puts(ingestor_aws) == []
        [line] = row['errors']
        assert KEPT_AT not in line
        assert line.endswith("no raw copy was kept by the source's policy (test_source)")
