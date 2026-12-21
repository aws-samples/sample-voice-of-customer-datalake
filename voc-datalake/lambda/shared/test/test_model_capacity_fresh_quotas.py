"""The model check's quotas read afresh (shared/model_capacity.py ``fresh_quotas``, S2).

S1's round 3 (commit F1, first-principles F1): the check read its quotas back through ``lookup_quota``, so a quota that
appeared after the store's last full listing (Fable 5.2's, a newly allowlisted model's) was never learned, and an
eventually consistent read of the row just written could serve the old one. Now one reading answers the check: by code
when the stored row holds a code for every checked model, else the full listing; each model matched against that
reading itself. The aggregates table is moto's; Service Quotas is a stand-in that logs every call.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import model_capacity, model_quota_store
from shared.test.model_capacity_fixtures import GLOBAL
from shared.test.radar_fixtures import radar_pk_sk_table

OPUS = 'global.anthropic.claude-opus-5-5'
FABLE = 'global.anthropic.claude-fable-5-2'
OPUS_QUOTA = GLOBAL + 'Claude Opus 5.5'
FABLE_QUOTA = GLOBAL + 'Claude Fable 5.2'


class Quotas:
    """A Service Quotas stand-in: its listing, each code's value, and every call."""

    def __init__(self, listing: dict[str, tuple[str, float]], *, fail: str | None = None) -> None:
        self.listing, self.fail = listing, fail
        self.calls: list[str] = []

    def _raise(self, operation: str) -> None:
        if self.fail is not None:
            raise ClientError({'Error': {'Code': self.fail, 'Message': 'm'}}, operation)

    def get_paginator(self, _operation: str) -> Quotas:
        return self

    def paginate(self, **_kwargs: Any) -> Iterator[dict[str, Any]]:
        self.calls.append('list')
        self._raise('ListServiceQuotas')
        yield {'Quotas': [{'QuotaName': name, 'QuotaCode': code, 'Value': value}
                          for name, (code, value) in self.listing.items()]}

    def get_service_quota(self, *, ServiceCode: str, QuotaCode: str) -> dict[str, Any]:  # (boto's own names)
        self.calls.append(f'get {QuotaCode}')
        self._raise('GetServiceQuota')
        assert ServiceCode == 'bedrock'
        value = next((v for code, v in self.listing.values() if code == QuotaCode), None)
        return {'Quota': {'Value': value}} if value is not None else {'Quota': {}}


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    monkeypatch.delenv('BEDROCK_INFERENCE_SCOPE', raising=False)
    with mock_aws():
        created = radar_pk_sk_table('aggregates')
        monkeypatch.setattr(model_quota_store, '_table', lambda: created)
        model_capacity.clear_quota_cache()
        yield created


def _client(monkeypatch: pytest.MonkeyPatch, quotas: Quotas) -> Quotas:
    monkeypatch.setitem(model_capacity._clients, 'service-quotas', quotas)  # (the module's client cache)
    return quotas


def _stored(codes: dict[str, str], names: list[str] | None = None) -> None:
    """A stored reading of ``codes`` (each 1.0), taken for ``names`` (its own names by default)."""
    model_quota_store.save(model_quota_store.stored_now(dict.fromkeys(codes, 1.0), codes,
                                                        list(codes) if names is None else names))


@pytest.mark.usefixtures('table')
def test_a_row_holding_every_checked_models_code_is_re_read_by_code(monkeypatch):
    _stored({OPUS_QUOTA: 'L-OPUS', FABLE_QUOTA: 'L-FABLE'})
    quotas = _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0), FABLE_QUOTA: ('L-FABLE', 400.0)}))
    reading = model_capacity.fresh_quotas([OPUS, FABLE])
    assert reading == {OPUS: {'name': OPUS_QUOTA, 'tokens_per_minute': 900},
                       FABLE: {'name': FABLE_QUOTA, 'tokens_per_minute': 400}}
    assert 'list' not in quotas.calls


@pytest.mark.usefixtures('table')
def test_a_checked_model_with_no_stored_code_is_learned_from_the_full_listing(monkeypatch):
    _stored({OPUS_QUOTA: 'L-OPUS'})  # (listed before Fable's quota existed)
    quotas = _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0), FABLE_QUOTA: ('L-FABLE', 400.0)}))
    reading = model_capacity.fresh_quotas([OPUS, FABLE])
    assert reading is not None
    assert (reading[FABLE], quotas.calls) == ({'name': FABLE_QUOTA, 'tokens_per_minute': 400}, ['list'])
    stored = model_quota_store.load()
    assert stored is not None
    assert stored.codes.get(FABLE_QUOTA) == 'L-FABLE'  # (the next check re-reads it by code)


@pytest.mark.usefixtures('table')
def test_no_stored_row_is_read_by_the_full_listing(monkeypatch):
    quotas = _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0)}))
    assert model_capacity.fresh_quotas([OPUS]) == {OPUS: {'name': OPUS_QUOTA, 'tokens_per_minute': 900}}
    assert quotas.calls == ['list']


@pytest.mark.usefixtures('table')
def test_a_model_the_reading_names_no_quota_for_is_none(monkeypatch):
    _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0)}))
    reading = model_capacity.fresh_quotas([OPUS, FABLE])
    assert reading is not None
    assert reading[FABLE] is None


@pytest.mark.parametrize('stored', [False, True], ids=['listing', 'by-code'])
@pytest.mark.usefixtures('table')
def test_service_quotas_out_of_reach_is_no_reading_never_the_stored_values(monkeypatch, stored):
    if stored:
        _stored({OPUS_QUOTA: 'L-OPUS'})
    _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0)}, fail='TooManyRequestsException'))
    assert model_capacity.fresh_quotas([OPUS]) is None


@pytest.mark.usefixtures('table')
def test_a_code_that_reads_no_value_falls_back_to_the_full_listing(monkeypatch):
    _stored({OPUS_QUOTA: 'L-GONE'})  # (a code Service Quotas no longer answers)
    quotas = _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0)}))
    assert model_capacity.fresh_quotas([OPUS]) == {OPUS: {'name': OPUS_QUOTA, 'tokens_per_minute': 900}}
    assert quotas.calls == ['get L-GONE', 'list']


@pytest.mark.usefixtures('table')
def test_the_reading_is_matched_itself_never_read_back_from_the_row(monkeypatch):
    # (a stored row fresh and taken for every allowlisted name: a read back would serve its 1.0, never the reading's 900)
    _stored({OPUS_QUOTA: 'L-OPUS'}, names=model_capacity._expected_names())
    _client(monkeypatch, Quotas({OPUS_QUOTA: ('L-OPUS', 900.0)}))
    monkeypatch.setattr(model_quota_store, 'save', lambda _stored: None)  # (a save that never lands)
    assert model_capacity.fresh_quotas([OPUS]) == {OPUS: {'name': OPUS_QUOTA, 'tokens_per_minute': 900}}
