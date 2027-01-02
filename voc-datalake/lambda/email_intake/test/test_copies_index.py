"""The intake names every copy of an email under its people (8.00.00, G66; email_intake/state.py ``record_copies``).

An accepted email's original (``inbound-raw/<item id>/``, a workspace's own ``inbound-raw/ws/<ws>/<item id>/``) goes in
its sender's copies row of the day (and, for a forward, the original author's), before the message is queued, so an
erasure by email reaches it even when the item keeps no address; a raw copy no item may name (filtered mail) goes in
the month's raw copies row. The expected keys are built here from the address (sha256, its first 32 hex characters).
"""
from __future__ import annotations

import hashlib
from email import message_from_bytes
from email.utils import getaddresses
from typing import Any
from unittest.mock import patch

import pytest

from email_intake import intake
from email_intake.test.conftest import BUCKET, DAY, DOMAIN, WS_A, fixture_bytes, mail, put_email, run
from shared.test.source_profile_fixtures import seeded_source_profiles
from shared.ws_repo import SENDER_DIRECTORY

SENDER = 'ana@customer.example'
RAW = 'test-raw-lake'
ALLOW = [{'id': 'email_intake', 'label': 'Email', 'pii': 'allow'}]


def _h(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:32]


def _row(aws: Any, source: str) -> dict[str, Any] | None:
    return aws['watermarks'].get_item(Key={'source': source}).get('Item')


def _to_workspace(aws: Any, routed_ctx: Any) -> intake.Outcome:
    """An email to ``WS_A``'s address, decided as SES delivered it to that envelope (test_workspace_inboxes.py)."""
    raw = mail(f'acme@{DOMAIN}')
    key = put_email(aws, 'new.eml', raw=raw)
    envelope = [address for _name, address in getaddresses(message_from_bytes(raw).get_all('To', []))]
    return intake.process_email(raw, key, routed_ctx, envelope=envelope)


def test_an_accepted_emails_original_is_named_under_its_sender(aws, ctx):
    outcome = run(aws, ctx, 'new.eml')

    row = _row(aws, f'email_intake#copies#{_h(SENDER)}#{DAY}')
    assert row is not None
    assert row['keys'] == {f'inbound-raw/{outcome.item_id}/'}
    assert int(row['ttl']) > 0


def test_the_copies_row_is_written_before_the_message_is_queued(aws, ctx):
    """A queueing that fails (SQS brings the email back) leaves no original unnamed."""
    with patch.object(intake, '_queue', side_effect=RuntimeError('queue down')), pytest.raises(RuntimeError):
        run(aws, ctx, 'new.eml')

    assert _row(aws, f'email_intake#copies#{_h(SENDER)}#{DAY}') is not None


def test_a_forwards_original_is_named_under_the_forwarder_and_the_original_author(aws, ctx):
    run(aws, ctx, 'forward_gmail.eml')

    for person in ('sam@company.example', 'bo@customer.example'):
        assert _row(aws, f'email_intake#copies#{_h(person)}#{DAY}') is not None


def test_a_workspaces_original_is_its_own_and_named_in_its_rows(aws, routed_ctx):
    outcome = _to_workspace(aws, routed_ctx)

    original = f'inbound-raw/ws/{WS_A}/{outcome.item_id}/'
    listed = [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=BUCKET, Prefix='inbound-raw/').get('Contents', [])]
    assert listed == [f'{original}message.eml']
    tail = f'email_intake#copies#{_h(SENDER)}#{DAY}'
    row = _row(aws, f'WS#{WS_A}#{tail}')
    assert row is not None
    assert row['keys'] == {original}
    directory = aws['aggregates'].get_item(Key={'pk': f'WS#{WS_A}#{SENDER_DIRECTORY}', 'sk': tail}).get('Item')
    assert directory is not None


def test_a_workspaces_content_row_is_listed_in_the_senders_listing(aws, routed_ctx):
    _to_workspace(aws, routed_ctx)

    listed = aws['aggregates'].query(KeyConditionExpression='pk = :p',
                                     ExpressionAttributeValues={':p': f'WS#{WS_A}#{SENDER_DIRECTORY}'})['Items']
    assert any(row['sk'].startswith('email_intake#content#') for row in listed)


def test_a_filtered_emails_raw_copy_is_named_in_the_months_row(aws, ctx):
    aws['s3'].create_bucket(Bucket=RAW)
    ctx.raw_bucket = RAW
    resent = fixture_bytes('new.eml').replace(b'Message-ID: <', b'Message-ID: <resent-')
    with seeded_source_profiles(ALLOW):
        run(aws, ctx, 'new.eml')
        outcome = run(aws, ctx, 'resent.eml', raw=resent)
    assert outcome.reason == 'seen_in_thread'

    row = _row(aws, f'email_intake#rawcopies#{_h(SENDER)}#{DAY[:7]}')
    assert row is not None
    assert 'ttl' not in row
    kept = {o['Key'] for o in aws['s3'].list_objects_v2(Bucket=RAW).get('Contents', [])}
    assert set(row['keys']) == kept


def test_a_redact_inbox_names_no_raw_copy(aws, ctx):
    run(aws, ctx, 'new.eml')

    assert _row(aws, f'email_intake#rawcopies#{_h(SENDER)}#{DAY[:7]}') is None
