"""Review links (shared/document_share.py, docs/document-review.md -> Share for review).

Against moto: create is a transaction, revoke and the rate counter are conditional
updates, and those conditions are the behaviour.

Since 8.00.00 (G78) a link is stored by its id's hash: ``share['share_id']`` is that stored id, and the id itself (what
a reviewer presents, the link's path) is ``share[RAW]``, kept only on the series' pointer while the link is active.
"""
import hashlib
from datetime import UTC, datetime

import pytest
from moto import mock_aws

from shared import document_share as ds
from shared.document_comments import comments_pk
from shared.exceptions import ConflictError, NotFoundError, TooManyRequestsError, ValidationError
from shared.review_share_audience import (
    RAW_SHARE_ID_FIELD,
    is_share_id,
    is_share_key_id,
    share_key,
    share_key_id,
)
from shared.test.moto_tables import create_pk_sk_table

NOW = 1_800_000_000
SERIES = {'series_id': 'ser_' + 'a' * 24, 'document_type': 'prfaq', 'base_title': 'Launch'}
CREATOR = {'sub': 'owner-sub', 'name': 'Olive Owner'}
REVIEWER = 'rev@partner.example'
#: The link's id itself on ``create_share``'s answer (the stored id is its ``share_id``).
RAW = RAW_SHARE_ID_FIELD


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """The module's epoch clock, movable by the test: ``clock['now'] = …``."""
    state = {'now': NOW}
    monkeypatch.setattr(ds, '_now_epoch', lambda: state['now'])
    return state


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('projects')


def _index_key(project_id='p1'):
    """The series' current-link pointer row."""
    return {'pk': comments_pk(project_id, SERIES['series_id'], workspace=None), 'sk': ds.SHARE_INDEX_SK}


def _rate_key(share_id, email, day):
    """A reviewer's counter on the link whose id is ``share_id``: keyed by the id's hash (8.00.00, G78)."""
    return {'pk': f'DCRATE#{share_key_id(share_id)}#{ds.reviewer_digest(email)}', 'sk': day}


def test_a_reviewers_counter_key_is_keyed_by_the_deployment_digest_key_not_a_bare_sha256():
    """(8.00.00, G79) Anyone who reads the table and knows an address cannot recompute the counter's key."""
    digest = ds.reviewer_digest(REVIEWER)
    assert len(digest) == ds.REVIEWER_DIGEST_CHARS
    assert digest != hashlib.sha256(REVIEWER.encode()).hexdigest()[:24]
    assert digest == ds.reviewer_digest(f'  {REVIEWER.upper()} ')


def _create(table, **values):
    return ds.create_share(table, project_id='p1', series=SERIES, document_id='d1', creator=CREATOR,
                           values=ds.validate_share_body(values), workspace=None)


# ── validate_share_body ─────────────────────────────────────────────────────

def test_an_empty_body_is_an_anyone_link_for_thirty_days():
    assert ds.validate_share_body({}) == {
        'audience': {'mode': 'anyone', 'domains': [], 'emails': []}, 'expires_in_days': ds.DEFAULT_EXPIRY_DAYS}
    assert ds.DEFAULT_EXPIRY_DAYS == 30


@pytest.mark.parametrize('days', [1, 7, 30, 90])
def test_an_expiry_from_one_to_ninety_days_is_accepted(days):
    assert ds.validate_share_body({'expires_in_days': days})['expires_in_days'] == days


@pytest.mark.parametrize('days', [0, 91, -1, True, 7.0, '30', None])
def test_an_expiry_outside_one_to_ninety_whole_days_is_refused(days):
    with pytest.raises(ValidationError, match='expires_in_days'):
        ds.validate_share_body({'expires_in_days': days})


def test_an_unknown_body_field_is_refused():
    with pytest.raises(ValidationError, match='body must be'):
        ds.validate_share_body({'audience': None, 'password': 'x'})


def test_a_list_audience_is_normalised_and_de_duplicated():
    values = ds.validate_share_body({'audience': {
        'mode': 'list', 'domains': ['@Partner.Example', 'partner.example'],
        'emails': ['Ann@Outside.Example', 'ann@outside.example']}})
    assert values['audience'] == {'mode': 'list', 'domains': ['partner.example'], 'emails': ['ann@outside.example']}


@pytest.mark.parametrize('audience', [
    {'mode': 'list'},
    {'mode': 'list', 'domains': [], 'emails': []},
    {'mode': 'everyone'},
    {'mode': 'anyone', 'groups': []},
    'anyone',
    {'mode': 'list', 'domains': ['not a domain']},
    {'mode': 'list', 'emails': ['not-an-email']},
    {'mode': 'list', 'emails': 'ann@outside.example'},
    {'mode': 'list', 'domains': [f'd{i}.example' for i in range(ds.MAX_AUDIENCE_DOMAINS + 1)]},
    {'mode': 'list', 'emails': [f'u{i}@x.example' for i in range(ds.MAX_AUDIENCE_EMAILS + 1)]},
])
def test_a_malformed_or_oversized_audience_is_refused(audience):
    with pytest.raises(ValidationError):
        ds.validate_share_body({'audience': audience})


def test_the_audience_bounds_are_the_documented_ones():
    assert (ds.MAX_AUDIENCE_DOMAINS, ds.MAX_AUDIENCE_EMAILS, ds.MAX_EXPIRY_DAYS) == (20, 200, 90)


# ── create / current / revoke ───────────────────────────────────────────────

def test_creating_a_link_stores_it_with_its_expiry_and_points_the_series_at_it(table):
    share, created = _create(table, expires_in_days=7)
    assert created is True
    assert is_share_id(share[RAW])
    assert share['share_id'] == share_key_id(share[RAW])
    stored = table.get_item(Key=share_key(share['share_id']))['Item']
    assert stored['expires_at_epoch'] == NOW + 7 * 86_400
    assert stored['ttl'] == NOW + 7 * 86_400 + ds.KEPT_AFTER_EXPIRY_SECONDS
    assert stored['revoked'] is False
    assert (stored['project_id'], stored['series_id'], stored['document_id']) == ('p1', SERIES['series_id'], 'd1')
    assert (stored['created_by_sub'], stored['created_by_name']) == ('owner-sub', 'Olive Owner')
    index = table.get_item(Key=_index_key())['Item']
    assert index['share_id'] == share['share_id']
    assert index[RAW] == share[RAW]
    assert index['ttl'] == NOW + 7 * 86_400


def test_the_default_link_expires_thirty_days_out(table):
    share, _ = _create(table)
    assert share['expires_at_epoch'] == NOW + 30 * 86_400
    assert share['expires_at'] == datetime.fromtimestamp(NOW + 30 * 86_400, UTC).isoformat()


def test_a_second_create_returns_the_active_link_unchanged(table):
    first, _ = _create(table, expires_in_days=7)
    second, created = _create(table, expires_in_days=90, audience={'mode': 'list', 'domains': ['x.example']})
    assert created is False
    assert second['share_id'] == first['share_id']
    assert second['audience']['mode'] == 'anyone'
    assert len([row for row in table.scan()['Items'] if row['pk'].startswith('DOCSHARE#')]) == 1


def test_current_share_is_the_active_link_and_none_without_one(table):
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None
    share, _ = _create(table)
    current = ds.current_share(table, 'p1', SERIES['series_id'], workspace=None)
    assert current is not None
    assert current['share_id'] == share['share_id']
    assert ds.current_share(table, 'p2', SERIES['series_id'], workspace=None) is None


def test_an_expired_link_is_no_longer_current_and_a_new_one_can_be_made(table, clock):
    old, _ = _create(table, expires_in_days=1)
    clock['now'] = NOW + 86_400
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None
    new, created = _create(table)
    assert created is True
    assert new['share_id'] != old['share_id']


def test_a_stale_index_pointing_at_a_malformed_id_reads_as_no_link(table):
    table.put_item(Item={**_index_key(), 'share_id': 'DOCSHARE#x'})
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None


def test_revoking_keeps_the_link_as_revoked_and_clears_the_series_pointer(table):
    share, _ = _create(table)
    assert ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None) is True
    stored = table.get_item(Key=share_key(share['share_id']))['Item']
    assert stored['revoked'] is True
    assert stored['revoked_by'] == 'Olive Owner'
    assert 'Item' not in table.get_item(Key=_index_key())
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None


def test_revoking_without_a_link_reports_false(table):
    assert ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None) is False


def test_revoking_a_pointer_whose_link_row_is_gone_still_clears_the_pointer(table):
    table.put_item(Item={**_index_key(), 'share_id': 'shr_' + 'c' * 32})
    assert ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None) is True
    assert 'Item' not in table.get_item(Key=_index_key())
    assert 'Item' not in table.get_item(Key=share_key('shr_' + 'c' * 32)), 'revoke must not create a link row'


def test_a_share_id_collision_is_a_conflict(table, monkeypatch):
    first, _ = _create(table)
    ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None)
    monkeypatch.setattr(ds, 'new_share_id', lambda: first[RAW])
    with pytest.raises(ConflictError):
        _create(table)


def test_the_team_view_carries_the_review_path_and_whether_it_is_active(table, clock):
    share, _ = _create(table, expires_in_days=1)
    view = ds.share_view(share)
    assert view['path'] == f'/review/{share[RAW]}'
    assert view['share_id'] == share[RAW]
    assert view['active'] is True
    assert 'created_by_sub' not in view
    assert 'ttl' not in view
    clock['now'] = NOW + 86_400
    assert ds.share_view(share)['active'] is False


# ── require_share_for ───────────────────────────────────────────────────────

def test_an_anyone_link_admits_a_verified_reviewer(table):
    share, _ = _create(table)
    found, workspace = ds.require_share_for(table, share[RAW], REVIEWER, workspace_active=None)
    assert found['share_id'] == share['share_id']
    # A deployment's link names no workspace.
    assert workspace is None


def test_a_list_link_admits_only_its_audience(table):
    share, _ = _create(table, audience={'mode': 'list', 'domains': ['partner.example'], 'emails': ['ann@x.example']})
    assert ds.require_share_for(table, share[RAW], REVIEWER, workspace_active=None)[0]['share_id'] == share['share_id']
    assert ds.require_share_for(table, share[RAW], 'ann@x.example', workspace_active=None)[0]['share_id'] == \
        share['share_id']
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(table, share[RAW], 'eve@evil.example', workspace_active=None)


def test_an_expired_link_admits_nobody(table, clock):
    share, _ = _create(table, expires_in_days=1)
    clock['now'] = NOW + 86_400 - 1
    assert ds.require_share_for(table, share[RAW], REVIEWER, workspace_active=None)[0]['share_id'] == share['share_id']
    clock['now'] = NOW + 86_400
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(table, share[RAW], REVIEWER, workspace_active=None)


def test_a_revoked_link_admits_nobody(table):
    share, _ = _create(table)
    ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None)
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(table, share[RAW], REVIEWER, workspace_active=None)


@pytest.mark.parametrize('share_id', ['shr_' + 'd' * 32, 'shr_short', 'DOCSHARE#x', ''])
def test_an_unknown_or_malformed_link_answers_the_same_gone_message(table, share_id):
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(table, share_id, REVIEWER, workspace_active=None)


# ── count_reviewer_write ────────────────────────────────────────────────────

class _FixedDay(datetime):
    """``datetime`` whose ``now`` is ``moment`` (the rate counter's UTC day)."""
    moment = datetime(2026, 10, 29, 23, 59, tzinfo=UTC)

    @classmethod
    def now(cls, tz=None) -> datetime:
        return cls.moment.astimezone(tz) if tz else cls.moment


def test_a_reviewer_may_write_the_daily_budget_and_no_more(table, monkeypatch):
    monkeypatch.setattr(ds, 'datetime', _FixedDay)
    share_id = 'shr_' + 'e' * 32
    for _ in range(ds.MAX_REVIEWER_WRITES_PER_DAY):
        ds.count_reviewer_write(table, share_id, REVIEWER, workspace=None)
    with pytest.raises(TooManyRequestsError, match='rate_limited'):
        ds.count_reviewer_write(table, share_id, REVIEWER, workspace=None)
    row = table.get_item(Key=_rate_key(share_id, REVIEWER, '2026-10-29'))['Item']
    assert row['n'] == ds.MAX_REVIEWER_WRITES_PER_DAY == 40
    assert row['ttl'] == NOW + ds.RATE_TTL_SECONDS


def test_the_budget_is_per_reviewer_per_link_and_resets_on_the_next_utc_day(table, monkeypatch):
    monkeypatch.setattr(ds, 'datetime', _FixedDay)
    share_id, other_link = 'shr_' + 'e' * 32, 'shr_' + 'f' * 32
    for _ in range(ds.MAX_REVIEWER_WRITES_PER_DAY):
        ds.count_reviewer_write(table, share_id, REVIEWER, workspace=None)
    ds.count_reviewer_write(table, share_id, 'other@partner.example', workspace=None)
    ds.count_reviewer_write(table, other_link, REVIEWER, workspace=None)
    monkeypatch.setattr(_FixedDay, 'moment', datetime(2026, 10, 30, 0, 0, tzinfo=UTC))
    ds.count_reviewer_write(table, share_id, REVIEWER, workspace=None)
    assert table.get_item(Key=_rate_key(share_id, REVIEWER, '2026-10-30'))['Item']['n'] == 1


def test_the_rate_row_never_carries_the_address(table):
    ds.count_reviewer_write(table, 'shr_' + 'e' * 32, REVIEWER, workspace=None)
    assert REVIEWER not in str(table.scan()['Items'])


# ── G78 (8.00.00): the id is stored only as a hash, and only on the active pointer itself ───────────────────────

def _rows_holding(table, text):
    """The keys of every row whose key or attributes hold ``text``."""
    return [(row['pk'], row['sk']) for row in table.scan()['Items'] if text in str(row)]


def test_no_row_but_the_active_pointer_holds_the_links_id(table):
    share, _ = _create(table)
    ds.count_reviewer_write(table, share[RAW], REVIEWER, workspace=None)
    assert _rows_holding(table, share[RAW]) == [(_index_key()['pk'], _index_key()['sk'])]
    assert is_share_key_id(table.get_item(Key=_index_key())['Item']['share_id'])
    registry = table.get_item(Key={'pk': 'DOCSHARE_IDS', 'sk': share['share_id']})['Item']
    assert registry['project_id'] == 'p1'
    assert 'Item' not in table.get_item(Key=share_key(share[RAW]))


def test_turning_the_link_off_leaves_its_id_nowhere(table):
    share, _ = _create(table)
    ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None)
    assert _rows_holding(table, share[RAW]) == []
    assert table.get_item(Key=share_key(share['share_id']))['Item']['revoked'] is True


def test_the_first_read_after_expiry_takes_the_id_off_the_pointer(table, clock):
    share, _ = _create(table, expires_in_days=1)
    clock['now'] = NOW + 86_400
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None
    assert _rows_holding(table, share[RAW]) == []
    pointer = table.get_item(Key=_index_key())['Item']
    assert pointer['share_id'] == share['share_id']
    assert RAW not in pointer


def test_under_m3s_freeze_the_read_answers_and_leaves_the_pointer_as_it_is(table, clock, monkeypatch):
    """A read's own write waits while the freeze holds the scope's rows (``read_may_write``); the link is still gone."""
    share, _ = _create(table, expires_in_days=1)
    clock['now'] = NOW + 86_400
    monkeypatch.setattr(ds.deployment_freeze, 'read_may_write', lambda _workspace: False)
    assert ds.current_share(table, 'p1', SERIES['series_id'], workspace=None) is None
    assert table.get_item(Key=_index_key())['Item'][RAW] == share[RAW]


def test_an_expired_pointer_replaced_by_a_new_link_keeps_the_new_id(table, clock):
    old, _ = _create(table, expires_in_days=1)
    clock['now'] = NOW + 86_400
    new, _ = _create(table)
    assert table.get_item(Key=_index_key())['Item'][RAW] == new[RAW]
    assert _rows_holding(table, old[RAW]) == []


def _legacy_link(table, share_id='shr_' + '1' * 32, **extra):
    """A link made before 8.00.00: every row keyed by its id itself, the pointer naming it (no ``raw_share_id``)."""
    table.put_item(Item={**share_key(share_id), 'share_id': share_id, 'project_id': 'p1', 'document_id': 'd1',
                         **{key: SERIES[key] for key in SERIES}, 'revoked': False,
                         'audience': {'mode': 'anyone', 'domains': [], 'emails': []},
                         'expires_at_epoch': NOW + 3_600, 'expires_at': 'x', **extra})
    table.put_item(Item={**_index_key(), 'share_id': share_id})
    return share_id


def test_a_legacy_raw_keyed_link_still_works_until_it_expires(table, clock):
    share_id = _legacy_link(table)
    current = ds.current_share(table, 'p1', SERIES['series_id'], workspace=None)
    assert current is not None
    assert ds.share_view(current)['path'] == f'/review/{share_id}'
    found, _ = ds.require_share_for(table, share_id, REVIEWER, workspace_active=None)
    assert found['share_id'] == share_id
    clock['now'] = NOW + 3_600
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(table, share_id, REVIEWER, workspace_active=None)


def test_a_legacy_link_is_revoked_and_found_for_the_projects_delete(table):
    share_id = _legacy_link(table)
    assert [link.share_id for link in ds.deployment_project_links(table, 'p1', series_ids=[SERIES['series_id']])] == \
        [share_id]
    assert ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None) is True
    assert table.get_item(Key=share_key(share_id))['Item']['revoked'] is True


def test_a_legacy_and_a_new_link_of_one_project_are_both_found_and_deleted(table):
    legacy = _legacy_link(table)
    table.put_item(Item={'pk': 'DOCSHARE_IDS', 'sk': legacy, 'project_id': 'p1', 'series_id': SERIES['series_id']})
    ds.revoke_share(table, 'p1', SERIES['series_id'], 'Olive Owner', workspace=None)
    new, _ = _create(table)
    links = ds.deployment_project_links(table, 'p1', series_ids=[SERIES['series_id']])
    assert sorted(link.share_id for link in links) == sorted([legacy, new['share_id']])
    for link in links:
        ds.delete_deployment_link(table, 'p1', link)
    assert [row for row in table.scan()['Items'] if row['pk'] in {'DOCSHARE_IDS', *(f'DOCSHARE#{link.share_id}'
                                                                                    for link in links)}] == []


def test_a_links_audit_digest_is_the_same_for_both_shapes():
    raw = 'shr_' + '2' * 32
    assert ds.ProjectLink(raw, 's').digest == ds.ProjectLink(share_key_id(raw), 's').digest == \
        hashlib.sha256(raw.encode()).hexdigest()[:24]


class _Reads:
    """The table, recording every GetItem key it is sent."""

    def __init__(self, table):
        self._table, self.keys = table, []

    def get_item(self, **request):
        self.keys.append(request['Key'])
        return self._table.get_item(**request)

    def __getattr__(self, name):
        return getattr(self._table, name)


def test_a_presented_id_is_hashed_before_any_read(table):
    share, _ = _create(table)
    reads = _Reads(table)
    ds.require_share_for(reads, share[RAW], REVIEWER, workspace_active=None)
    assert reads.keys == [share_key(share['share_id'])]


def test_a_wrong_id_reads_its_hash_then_the_legacy_key_and_answers_the_one_gone_message(table):
    reads, wrong = _Reads(table), 'shr_' + '3' * 32
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(reads, wrong, REVIEWER, workspace_active=None)
    assert reads.keys == [share_key(share_key_id(wrong)), share_key(wrong)]


def test_a_stored_hash_presented_as_an_id_opens_nothing_and_reads_nothing(table):
    share, _ = _create(table)
    reads = _Reads(table)
    with pytest.raises(NotFoundError, match=ds.LINK_GONE):
        ds.require_share_for(reads, share['share_id'], REVIEWER, workspace_active=None)
    assert reads.keys == []


def test_a_reviewers_counter_is_keyed_by_the_links_hash_a_legacy_links_too(table):
    for share_id in ('shr_' + '4' * 32, _legacy_link(table)):
        ds.count_reviewer_write(table, share_id, REVIEWER, workspace=None)
        day = datetime.now(UTC).strftime('%Y-%m-%d')
        assert table.get_item(Key=_rate_key(share_id, REVIEWER, day))['Item']['n'] == 1
        assert [row for row in table.scan()['Items'] if row['pk'].startswith('DCRATE#') and share_id in row['pk']] == []


def test_the_legacy_window_is_the_longest_expiry_ninety_days():
    """The docs' end of the window (90 days after the 8.00.00 deploy) is the longest a link can be made for."""
    assert ds.MAX_EXPIRY_DAYS == 90
    with pytest.raises(ValidationError):
        ds.validate_share_body({'expires_in_days': ds.MAX_EXPIRY_DAYS + 1})
