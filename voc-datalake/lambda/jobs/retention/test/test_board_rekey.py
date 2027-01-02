"""The boards phase re-keys an erased +1 (boards_rekey.py): a new id the erasure keys with its job's own secret over
the request and the old id (shared/feature_requests_store.py ``erased_support_id``), old row gone, totals kept."""
import hashlib
import hmac
from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.retention import boards_rekey
from shared.feature_boards_store import board_key
from shared.feature_requests_store import compute_totals, support_id_for, support_key

REQUEST = 'fr_000000000001'


def _seed(aws, *, version: int | None = 0) -> str:
    """A sales-board request with the account manager's own +1 (email-derived id) and the support engineer's; the
    account manager's old support id."""
    table = aws['feature_requests']
    table.put_item(Item={**board_key('brd_ops'), 'board_id': 'brd_ops', 'template': 'sales'})
    meta = {'pk': f'FR#{REQUEST}', 'sk': 'META', 'request_id': REQUEST, 'board_id': 'brd_ops',
            'totals': {'supporters': 2, 'customers': 2}}
    if version is not None:
        meta['version'] = version
    table.put_item(Item=meta)
    old_id = support_id_for(REQUEST, 'account.manager@example.com')
    table.put_item(Item={**support_key(REQUEST, old_id), 'support_id': old_id, 'request_id': REQUEST,
                         'email': 'account.manager@example.com', 'name': 'Account manager', 'is_reporter': True, 'customer': 'Example Air',
                         'impact': 'committed', 'amount_usd': 500, 'created_at': '2026-03-04T10:00:00+00:00'})
    engineer = support_id_for(REQUEST, 'support.engineer@example.com')
    table.put_item(Item={**support_key(REQUEST, engineer), 'support_id': engineer, 'request_id': REQUEST,
                         'email': 'support.engineer@example.com', 'customer': 'Other Co', 'created_at': '2026-03-05T10:00:00+00:00'})
    return old_id


JOB = 'er_0123456789ab'
#: An erasure job's secret, as its claim sets it on the job row (runs.py ``claim_erasure_job``), and another job's.
SECRET, OTHER_SECRET = bytes.fromhex('5a' * 32), bytes.fromhex('a5' * 32)
#: Any re-keyed id the tests below hand ``rekey`` (the eraser's own is ``erased_support_id``).
NEW_ID = 'sup_0123456789abcdef'


def test_the_rekeyed_support_keeps_its_values_without_the_person(aws):
    table = aws['feature_requests']
    old_id = _seed(aws)
    new_id = NEW_ID
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    assert boards_rekey.rekey(table, current, new_id) == boards_rekey.SUPPORT_REKEYED
    assert 'Item' not in table.get_item(Key=support_key(REQUEST, old_id))
    row = table.get_item(Key=support_key(REQUEST, new_id))['Item']
    assert (row['support_id'], row['request_id'], row['is_reporter']) == (new_id, REQUEST, True)
    assert (row['customer'], row['impact'], row['amount_usd']) == ('Example Air', 'committed', 500)
    assert row['created_at'] == '2026-03-04T10:00:00+00:00'
    assert row['deidentified_at']
    assert 'email' not in row
    assert 'name' not in row
    assert old_id not in str(row)


def _mark_copied(table: Any, support_id: str) -> None:
    """The +1 as M2's feature-boards step left its copy: ``migrated_from`` (its source keys: the old, email-derived
    ``SUP#`` id) and ``migrated_at``."""
    from shared.migration_writes import MIGRATED_AT, MIGRATED_FROM

    table.update_item(Key=support_key(REQUEST, support_id), UpdateExpression='SET #from = :from, #at = :at',
                      ExpressionAttributeNames={'#from': MIGRATED_FROM, '#at': MIGRATED_AT},
                      ExpressionAttributeValues={':from': {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{support_id}'},
                                                 ':at': '2026-12-09T00:00:00+00:00'})


def test_a_copied_supports_rekey_points_its_marker_at_the_new_key(aws):
    """B5, the shared key: a +1 the migration copied into default keeps its copy markers through the re-key, its
    ``migrated_from.sk`` the NEW id (its ``pk`` and ``migrated_at`` as they were), so M3's delta finds the deployment's
    re-keyed +1 at the same key as the migration's own copy; and no attribute names the old, email-derived id (D5)."""
    from shared.feature_requests_store import erased_support_id
    from shared.migration_writes import MIGRATED_AT, MIGRATED_FROM

    table = aws['feature_requests']
    old_id = _seed(aws)
    _mark_copied(table, old_id)
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    new_id = erased_support_id(SECRET, REQUEST, old_id)
    assert boards_rekey.rekey(table, current, new_id) == boards_rekey.SUPPORT_REKEYED
    row = table.get_item(Key=support_key(REQUEST, new_id))['Item']
    assert row[MIGRATED_FROM] == {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{new_id}'}
    assert row[MIGRATED_AT] == '2026-12-09T00:00:00+00:00'
    assert old_id not in str(row)
    assert old_id.removeprefix('sup_') not in str(row)


def test_a_rekeyed_support_never_copied_gets_no_marker(aws):
    """The deployment's own +1 (no ``migrated_from``) is re-keyed with none: the rewrite is a copy's only."""
    from shared.migration_writes import MIGRATED_AT, MIGRATED_FROM

    table = aws['feature_requests']
    old_id = _seed(aws)
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    assert boards_rekey.rekey(table, current, NEW_ID) == boards_rekey.SUPPORT_REKEYED
    row = table.get_item(Key=support_key(REQUEST, NEW_ID))['Item']
    assert (MIGRATED_FROM in row, MIGRATED_AT in row) == (False, False)


def test_the_erased_support_id_is_keyed_by_the_jobs_secret():
    """``erased_support_id``: ``sup_`` + the first 16 hex of HMAC-SHA256(key = the job's secret, request id, unit
    separator, old id), a support id as the store shapes one (``is_id``); the same for one job's secret, request and
    old id (the deployment's +1 and default's copy share all three), another for another request, another old id
    (two +1s of one person on one request) or another job (another secret), and nothing of the address: no part of its
    digests, nor of the old id."""
    from shared.engagement_common import is_id
    from shared.feature_requests_store import SUPPORT_PREFIX, erased_support_id

    old_id = support_id_for(REQUEST, 'account.manager@example.com')
    new_id = erased_support_id(SECRET, REQUEST, old_id)
    assert new_id == 'sup_' + hmac.new(SECRET, f'{REQUEST}\x1f{old_id}'.encode(), hashlib.sha256).hexdigest()[:16]
    assert is_id(new_id, SUPPORT_PREFIX)
    assert new_id == erased_support_id(SECRET, REQUEST, old_id)
    assert new_id != erased_support_id(SECRET, 'fr_000000000002', old_id)
    assert new_id != erased_support_id(SECRET, REQUEST, 'sup_00000000legacy01')
    assert new_id != erased_support_id(OTHER_SECRET, REQUEST, old_id)
    hexes = new_id.removeprefix('sup_')
    for email in ('account.manager@example.com', 'Account.Manager@example.com'):
        old = support_id_for(REQUEST, email).removeprefix('sup_')
        whole = hashlib.sha256(f'{REQUEST}\n{email.lower()}'.encode()).hexdigest()
        bare = hashlib.sha256(email.lower().encode()).hexdigest()
        # no run of 8 hex of the id is a run of the address's digests or of the old id
        runs = {hexes[start:start + 8] for start in range(len(hexes) - 7)}
        assert not any(run in whole or run in bare or run in old for run in runs)


def test_without_the_secret_the_id_is_not_rebuilt_from_public_values():
    """What a board viewer can know of an erasure (the request's id, the +1's time, ``deidentified_at``; the job's id,
    ``er_`` + its start in milliseconds, guessable from that time; the old id, which they may compute from an address
    they know) rebuilds no new id: neither a plain digest of them nor an HMAC keyed by any of them, the secret aside."""
    from shared.feature_requests_store import erased_support_id

    old_id = support_id_for(REQUEST, 'account.manager@example.com')
    new_id = erased_support_id(SECRET, REQUEST, old_id).removeprefix('sup_')
    public = [JOB, REQUEST, old_id, '2026-12-09T10:00:00+00:00', 'er_' + f'{1765274400000:012x}']
    guesses = set()
    for one in public:
        for other in public:
            for text in (f'{one}\x1f{other}', f'{one}{other}', f'{one}\n{other}'):
                guesses.add(hashlib.sha256(text.encode()).hexdigest()[:16])
            guesses.add(hmac.new(one.encode(), f'{REQUEST}\x1f{other}'.encode(), hashlib.sha256).hexdigest()[:16])
    assert new_id not in guesses


def test_a_support_gone_meanwhile_is_not_brought_back(aws):
    table = aws['feature_requests']
    old_id = _seed(aws)
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    table.delete_item(Key=support_key(REQUEST, old_id))  # removed between the read and the write
    assert boards_rekey.rekey(table, current, 'sup_00000000000f') == boards_rekey.SUPPORT_GONE
    assert boards_rekey.current_support(table, REQUEST, old_id) is None
    assert 'Item' not in table.get_item(Key=support_key(REQUEST, 'sup_00000000000f'))


@pytest.mark.parametrize('edit', ['SET updated_at = :u', 'SET customer = :c, updated_at = :u'])
def test_a_support_changed_meanwhile_is_left_as_it_now_is(aws, edit):
    """The Delete holds only while the row is as read (``updated_at``; none at the seed): an edit between the read and
    the write cancels the move, and the edit stands."""
    table = aws['feature_requests']
    old_id = _seed(aws)
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    values = {':u': '2026-11-26T10:00:00+00:00', **({':c': 'Edited Co'} if ':c' in edit else {})}
    table.update_item(Key=support_key(REQUEST, old_id), UpdateExpression=edit, ExpressionAttributeValues=values)

    assert boards_rekey.rekey(table, current, 'sup_00000000000f') == boards_rekey.SUPPORT_CHANGED

    assert boards_rekey.current_support(table, REQUEST, old_id) == {
        **current, 'updated_at': values[':u'], **({'customer': 'Edited Co'} if ':c' in edit else {})}
    assert 'Item' not in table.get_item(Key=support_key(REQUEST, 'sup_00000000000f'))
    again = boards_rekey.current_support(table, REQUEST, old_id)
    assert again is not None
    assert boards_rekey.rekey(table, again, 'sup_00000000000f') == boards_rekey.SUPPORT_REKEYED


def _cancelled(*codes: str, item: bool = False) -> ClientError:
    reasons: list[Any] = [{'Code': code, **({'Item': {'pk': {'S': 'x'}}} if item and n == 1 else {})}
                          for n, code in enumerate(codes)]
    return ClientError({'Error': {'Code': 'TransactionCanceledException'}, 'CancellationReasons': reasons},
                       'TransactWriteItems')


@pytest.mark.parametrize(('error', 'outcome'), [
    (_cancelled('None', 'ConditionalCheckFailed'), boards_rekey.SUPPORT_GONE),
    (_cancelled('None', 'ConditionalCheckFailed', item=True), boards_rekey.SUPPORT_CHANGED),
    (_cancelled('None', 'TransactionConflict'), boards_rekey.SUPPORT_CHANGED),
    (_cancelled('ConditionalCheckFailed', 'None'), boards_rekey.SUPPORT_TAKEN),
    (_cancelled('ConditionalCheckFailed', 'TransactionConflict'), boards_rekey.SUPPORT_CHANGED),
    (_cancelled(), boards_rekey.SUPPORT_CHANGED),
])
def test_the_cancellation_reasons_tell_a_gone_row_from_a_changed_one(error, outcome):
    assert boards_rekey._cancelled(error) == outcome


def test_any_other_cancellation_reason_raises():
    with pytest.raises(ClientError):
        boards_rekey._cancelled(_cancelled('None', 'ValidationError'))


def test_the_recount_keeps_the_erased_supporter(aws):
    table = aws['feature_requests']
    old_id = _seed(aws)
    current = boards_rekey.current_support(table, REQUEST, old_id)
    assert current is not None
    boards_rekey.rekey(table, current, 'sup_00000000000f')
    boards_rekey.recount(table, REQUEST)
    meta = table.get_item(Key={'pk': f'FR#{REQUEST}', 'sk': 'META'})['Item']
    assert (meta['totals']['supporters'], meta['totals']['customers'], meta['totals']['committed_usd']) == (2, 2, 500)
    assert meta['version'] == 1


def test_a_recount_that_cannot_write_is_skipped_not_raised(aws):
    table = aws['feature_requests']
    _seed(aws, version=None)
    with patch.object(boards_rekey.logger, 'warning') as warning:
        boards_rekey.recount(table, REQUEST)  # no version attribute: the conditional write never matches
    warning.assert_called_once()


def test_a_recount_of_a_deleted_request_does_nothing(aws):
    table = aws['feature_requests']
    boards_rekey.recount(table, 'fr_00000000dead')
    assert table.scan()['Items'] == []


def test_compute_totals_counts_a_deidentified_support_once():
    supports = [{'email': 'a@example.com'}, {'email': 'A@example.com'}, {'deidentified_at': 'x'}, {}]
    assert compute_totals(supports, 'blank')['supporters'] == 2
