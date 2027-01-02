"""voc-retention reaches an email's copies outside its item (8.00.00, G66 and G67; jobs/retention/email_copies.py).

End to end in moto: the inbound bucket and the raw bucket versioned, voc-watermarks keyed on ``source`` alone, the
copies rows written by the intake itself (email_intake/state.py ``record_copies``), the content row too
(``remember_content``). The expected keys are computed here from the address and the content hash, not by the code
under test. On the old code an item's erasure left its ``inbound-raw/`` original and its content row, and an erasure by
email reached no original of a redacted item and no raw copy a filtered email left.
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key

from email_intake.state import IntakeState
from jobs.retention import email_copies, handler
from jobs.retention.test.conftest import BUCKET, days_ago, erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_named_workspace_erasure import _job as _named_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as _named_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO, put_workspace_feedback
from shared.test.moto_s3 import create_versioned_bucket
from shared.ws_repo import WorkspaceScope

WATERMARKS: Final = 'test-watermarks'
INBOUND: Final = 'test-inbound-email'
ADDRESS: Final = 'partner.contact@example.com'
OTHER: Final = 'other.contact@example.com'
ITEM_ID: Final = 'em_' + 'a' * 32
OTHER_ITEM: Final = 'em_' + 'b' * 32
MESSAGE_HASH: Final = 'c' * 32
AUTHOR: Final = 'Pat'


def _h(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:32]


@pytest.fixture
def stores(aws, monkeypatch) -> Iterator[dict[str, Any]]:
    """voc-watermarks and the inbound bucket beside the conftest's tables and raw bucket, the worker pointed at both."""
    region = aws['aggregates'].meta.client.meta.region_name
    watermarks = boto3.resource('dynamodb', region_name=region).create_table(
        TableName=WATERMARKS, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'source', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'source', 'AttributeType': 'S'}])
    create_versioned_bucket(INBOUND)
    monkeypatch.setenv(email_copies.INBOUND_BUCKET_ENV, INBOUND)
    with patch.object(handler, 'EMAIL_SENDERS_TABLE', WATERMARKS, create=True):
        yield {**aws, 'watermarks': watermarks}


def _put(stores: dict[str, Any], bucket: str, key: str, versions: int = 1) -> None:
    for n in range(versions):
        stores['s3'].put_object(Bucket=bucket, Key=key, Body=f'version {n}'.encode())


def _keys(stores: dict[str, Any], bucket: str) -> set[str]:
    page = stores['s3'].list_object_versions(Bucket=bucket)
    return {entry['Key'] for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]}


def _sources(stores: dict[str, Any]) -> set[str]:
    return {row['source'] for row in stores['watermarks'].scan()['Items']}


def _state(stores: dict[str, Any], ws: str | None = None, back: int = 0) -> IntakeState:
    state = IntakeState(stores['watermarks'], stores['aggregates'], day=days_ago(back))
    return state if ws is None else state.in_workspace(WorkspaceScope(ws))


def _email_item(stores: dict[str, Any], *, address: str | None = ADDRESS, ws: str | None = None,
                item_id: str = ITEM_ID) -> None:
    """One stored email item, by ``Pat`` (``pii: allow`` when it keeps ``address``, else redacted: the placeholder), in
    ``ws`` or the deployment."""
    metadata = {'message_hash': MESSAGE_HASH, 'thread_id': 't1', 'email': address or '[EMAIL]'}
    if ws is None:
        put_feedback(stores, item_id, 'email_intake', metadata=metadata, author=AUTHOR)
    else:
        put_workspace_feedback(stores, ws, item_id, 'email_intake', metadata=metadata, author=AUTHOR)


def _workspace_item_with_both_originals(stores: dict[str, Any]) -> None:
    """A listed workspace's email item with its own original (``inbound-raw/ws/<ws>/``) and the shared one of
    before (``inbound-raw/``)."""
    _list_workspace(stores, WS, 'Alpha')
    _email_item(stores, ws=WS)
    _put(stores, INBOUND, f'inbound-raw/ws/{WS}/{ITEM_ID}/message.eml')
    _put(stores, INBOUND, f'inbound-raw/{ITEM_ID}/message.eml')


def _erase(stores: dict[str, Any], context: Any, field: str = 'email', value: str = ADDRESS) -> dict[str, Any]:
    return handler.handle_event(erasure_job(stores, JOB_ID, field, value, legal_basis=BASIS), context)


class TestTheItemPath:
    def test_an_erased_items_original_goes_with_every_version(self, stores, worker_context):
        _email_item(stores)
        _put(stores, INBOUND, f'inbound-raw/{ITEM_ID}/message.eml', versions=2)
        _put(stores, INBOUND, f'inbound-raw/{OTHER_ITEM}/message.eml')

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == {f'inbound-raw/{OTHER_ITEM}/message.eml'}
        job, audit = erasure_rows(stores, JOB_ID)
        assert job['email_copies_deleted'] == audit['email_copies_deleted'] == 1

    def test_an_item_matched_by_another_field_takes_its_original_too(self, stores, worker_context):
        _email_item(stores, address=None)
        _put(stores, INBOUND, f'inbound-raw/{ITEM_ID}/message.eml')

        _erase(stores, worker_context, 'source_id', ITEM_ID)

        assert _keys(stores, INBOUND) == set()

    def test_the_content_row_goes_rebuilt_from_the_message_hash(self, stores, worker_context):
        _email_item(stores)
        _state(stores).remember_content(ADDRESS, MESSAGE_HASH, 't1')
        _state(stores).remember_content(OTHER, MESSAGE_HASH, 't2')

        _erase(stores, worker_context)

        assert _sources(stores) == {f'email_intake#content#{_h(f"{OTHER}|{MESSAGE_HASH}")}'}
        job, _ = erasure_rows(stores, JOB_ID)
        assert job['email_content_rows_deleted'] == 1

    def test_a_redacted_items_content_row_is_left_to_its_ttl(self, stores, worker_context):
        """The item keeps no address: nothing to rebuild the key from."""
        _email_item(stores, address=None)
        _state(stores).remember_content(ADDRESS, MESSAGE_HASH, 't1')

        _erase(stores, worker_context, 'source_id', ITEM_ID)

        assert _sources(stores) == {f'email_intake#content#{_h(f"{ADDRESS}|{MESSAGE_HASH}")}'}

    def test_a_workspace_items_own_original_and_its_shared_one_of_before_go_for_the_deployments_job(
            self, stores, worker_context):
        _workspace_item_with_both_originals(stores)
        _put(stores, INBOUND, f'inbound-raw/ws/{WS_TWO}/{ITEM_ID}/message.eml')

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == {f'inbound-raw/ws/{WS_TWO}/{ITEM_ID}/message.eml'}

    def test_a_workspaces_own_job_lists_the_shared_original_and_deletes_its_own(self, stores, worker_context):
        _workspace_item_with_both_originals(stores)

        # (by author: no META, so the job Scans its own items, test_named_workspace_erasure.py)
        handler.handle_event(_named_job(stores, 'author', AUTHOR), worker_context)

        assert _keys(stores, INBOUND) == {f'inbound-raw/{ITEM_ID}/message.eml'}
        assert f'inbound-raw/{ITEM_ID}/' in _named_job_row(stores)['files_needing_review']['keys']

    def test_another_sources_item_reaches_no_original(self, stores, worker_context):
        put_feedback(stores, ITEM_ID, 'web', metadata={'email': ADDRESS})
        _put(stores, INBOUND, f'inbound-raw/{ITEM_ID}/message.eml')

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == {f'inbound-raw/{ITEM_ID}/message.eml'}


class TestTheIndexPath:
    def test_a_redacted_items_original_is_reached_by_the_address(self, stores, worker_context):
        """The item keeps no address, so no erasure by email matches it; the copies row the intake wrote does."""
        original = f'inbound-raw/{ITEM_ID}/'
        _put(stores, INBOUND, f'{original}message.eml')
        _state(stores, back=30).record_copies((ADDRESS,), original=original)

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == set()
        assert _sources(stores) == set()
        tombstone = stores['aggregates'].get_item(
            Key={'pk': 'AUDIT#tombstone#email_intake', 'sk': f'original#{ITEM_ID}'})['Item']
        assert tombstone['job_id'] == JOB_ID
        assert tombstone['legal_basis'] == BASIS
        assert ADDRESS not in str(tombstone)

    def test_a_filtered_emails_raw_copy_is_reached_by_the_address(self, stores, worker_context):
        raw = f'raw/email_intake/2026/12/01/{ITEM_ID}/{"d" * 16}.eml'
        _put(stores, BUCKET, raw)
        _state(stores).record_copies(('Partner <Partner.Contact@Example.com>',), raw_key=raw)

        _erase(stores, worker_context)

        assert raw not in _keys(stores, BUCKET)
        job, _ = erasure_rows(stores, JOB_ID)
        assert job['email_copies_deleted'] == 1

    def test_another_addresss_copies_stay(self, stores, worker_context):
        original = f'inbound-raw/{OTHER_ITEM}/'
        _put(stores, INBOUND, f'{original}message.eml')
        _state(stores).record_copies((OTHER,), original=original)

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == {f'{original}message.eml'}
        assert _sources(stores) == {f'email_intake#copies#{_h(OTHER)}#{days_ago(0)}'}

    def test_a_workspaces_rows_reach_its_own_originals_and_their_listing_goes(self, stores, worker_context):
        _list_workspace(stores, WS, 'Alpha')
        original = f'inbound-raw/ws/{WS}/{ITEM_ID}/'
        _put(stores, INBOUND, f'{original}message.eml')
        _state(stores, WS).record_copies((ADDRESS,), original=original)

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == set()
        listing = stores['aggregates'].query(KeyConditionExpression=Key('pk').eq(f'WS#{WS}#EMAIL_SENDER_KEYS'))
        assert listing['Items'] == []

    def test_a_key_outside_its_scopes_shape_is_listed_never_deleted(self, stores, worker_context):
        """A workspace's row naming another workspace's original: listed for review, the object kept."""
        _list_workspace(stores, WS, 'Alpha')
        foreign = f'inbound-raw/ws/{WS_TWO}/{ITEM_ID}/'
        _put(stores, INBOUND, f'{foreign}message.eml')
        _state(stores, WS).record_copies((ADDRESS,), original=foreign)

        _erase(stores, worker_context)

        assert _keys(stores, INBOUND) == {f'{foreign}message.eml'}
        job, _ = erasure_rows(stores, JOB_ID)
        assert foreign in job['files_needing_review']['keys']

    def test_an_erasure_limited_to_the_inbox_source_reads_the_index(self, stores, worker_context):
        original = f'inbound-raw/{ITEM_ID}/'
        _put(stores, INBOUND, f'{original}message.eml')
        _state(stores).record_copies((ADDRESS,), original=original)

        handler.handle_event(erasure_job(stores, JOB_ID, 'email', ADDRESS, legal_basis=BASIS,
                                         source='email_intake'), worker_context)

        assert _keys(stores, INBOUND) == set()

    def test_an_erasure_by_another_field_leaves_the_index(self, stores, worker_context):
        original = f'inbound-raw/{ITEM_ID}/'
        _put(stores, INBOUND, f'{original}message.eml')
        _state(stores).record_copies((ADDRESS,), original=original)

        _erase(stores, worker_context, 'author', ADDRESS)

        assert _keys(stores, INBOUND) == {f'{original}message.eml'}
