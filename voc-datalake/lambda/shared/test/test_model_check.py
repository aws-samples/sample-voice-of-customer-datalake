"""Which models this deployment can call: the stored check (shared/model_check.py, 7.618.00 S1).

voc-lead's 02:56 rulings: a model with zero quota, or a probe whose ``ok`` fails, never passes; one stored result per
deployment, read again at each deploy (a row of another release) and when 24 h old, at most one check at a time; the
probe costs a model call, so never per request. And their 22:0x points: the check's claim fails closed on a DynamoDB
error (its own conditional claim, both error kinds; 23:5x); a row of another ``APP_VERSION`` starts the check on the
first read, one of this release does not. And round 1's: the admin's ask recorded before the hand-over, no second check
over one that just landed, a transient check read again after an hour, the worker's errors caught. The table is moto's;
every read is a stand-in passed in.
"""
from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from moto import mock_aws

from shared import image_model_status, model_check
from shared.model_capacity import ProbeResult, Quota, probe_result
from shared.model_config import AGENT_ONLY_MODELS, ALLOWED_MODELS, WEB_SEARCH_MODELS
from shared.test.radar_fixtures import radar_pk_sk_table

NOW = 1_800_000_000
RELEASE = '7.618.0'
OPUS = 'global.anthropic.claude-opus-5-5'
HAIKU = 'global.anthropic.claude-haiku-5-5'
FABLE = 'global.anthropic.claude-fable-5-2'
LUNA = 'openai.gpt-5.6-luna'
SOL = 'openai.gpt-5.6-sol'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield radar_pk_sk_table('aggregates')  # (voc-aggregates' shape)


def _quota(tokens: int) -> Quota:
    return Quota(name='q', tokens_per_minute=tokens)


class Reads:
    """Stand-ins for the access read, the quota read and the probe, each logging what it was asked."""

    def __init__(self, *, access: dict[str, str] | None = None, quotas: dict[str, int | None] | None = None,
                 probes: dict[str, str] | None = None) -> None:
        self.access_of, self.quotas, self.probe_of = access or {}, quotas or {}, probes or {}
        self.asked_access: list[list[str]] = []
        self.probed: list[str] = []

    def access(self, ids: list[str]) -> dict[str, str]:
        self.asked_access.append(list(ids))
        return {model_id: self.access_of.get(model_id, 'available') for model_id in ids}

    def quota(self, model_id: str) -> Quota | None:
        tokens = self.quotas.get(model_id, 1000)
        return None if tokens is None else _quota(tokens)

    def probe(self, model_id: str) -> ProbeResult:
        self.probed.append(model_id)
        return probe_result(model_id, model_id, self.probe_of.get(model_id, 'available'), latency_ms=None, code=None,
                            quota=None)


def _run(table: Any, reads: Reads, models: list[tuple[str, str]], *, now: int = NOW, release: str = RELEASE,
         trigger: str = model_check.ADMIN, quotas_read: bool = False):
    return model_check.run_check(table, now=now, release=release, by=model_check.BY_ADMIN, trigger=trigger,
                                 models=models, access=reads.access, quota=reads.quota, probe=reads.probe, claimed_at=None,
                                 quotas_read=quotas_read)


def _store(table: Any, *, checked_at: int | None = NOW, release: str = RELEASE, **extra: Any) -> None:
    item: dict[str, Any] = {**model_check.ROW_KEY, 'models': {}, **extra}
    if checked_at is not None:
        item |= {'checked_at': checked_at, 'release': release}
    table.put_item(Item=item)


def _row(table: Any) -> dict[str, Any]:
    return table.get_item(Key=dict(model_check.ROW_KEY))['Item']


# --- what is checked -------------------------------------------------------------------------------------------------

def test_every_model_a_picker_can_offer_is_checked_the_agents_own_only_under_global_the_gpt_ones_only_while_offered():
    claude = [(m['id'], model_check.CLAUDE_FAMILY) for m in ALLOWED_MODELS]
    assert model_check.offered(scope='global', web_search=True) == [
        *claude, *[(m['id'], model_check.AGENT_FAMILY) for m in AGENT_ONLY_MODELS],
        *[(m['id'], model_check.WEB_SEARCH_FAMILY) for m in WEB_SEARCH_MODELS]]
    assert model_check.offered(scope='eu', web_search=False) == claude


@pytest.mark.parametrize(('access', 'tokens', 'status'), [
    ('available', 1000, 'available'),
    ('available', 0, 'no_quota'),
    ('available', None, 'quota_unknown'),
    ('available', 'stale', 'quota_unknown'),
    ('available', 'not-listed', 'quota_not_listed'),
    ('no_access', 1000, 'no_access'),
    ('not_subscribed', 1000, 'not_subscribed'),
    ('not_in_region', 1000, 'not_in_region'),
    ('unknown', 1000, 'access_unknown'),
], ids=['passes', 'zero-quota', 'quota-unread', 'quota-stale', 'not-listed', 'no-access', 'not-subscribed', 'not-in-region', 'access-unread'])
def test_a_claude_model_passes_only_with_access_and_a_quota_above_zero(access, tokens, status):
    if tokens == 'stale':  # (Service Quotas failed: the last stored reading answered)
        quota: Quota | None = Quota(name='q', tokens_per_minute=1000, stale=True)
    else:
        quota = None if tokens in (None, 'not-listed') else _quota(tokens)
    # (not listed: the quotas were read, and none answers to the model's name)
    assert model_check.claude_status(access, quota, quotas_read=tokens == 'not-listed') == status


def test_a_zero_quota_model_and_a_gpt_model_whose_probe_fails_never_pass(table):
    reads = Reads(quotas={HAIKU: 0}, probes={SOL: 'no_access'})
    entries = _run(table, reads, [(OPUS, 'claude'), (HAIKU, 'claude'), (LUNA, 'web_search'), (SOL, 'web_search')])
    assert {model_id: (e.passes, e.status) for model_id, e in entries.items()} == {
        OPUS: (True, 'available'), HAIKU: (False, 'no_quota'), LUNA: (True, 'available'), SOL: (False, 'no_access')}


def test_only_the_gpt_models_are_probed_and_the_claude_ones_access_is_read_once(table):
    reads = Reads()
    _run(table, reads, [(OPUS, 'claude'), (FABLE, 'agent'), (LUNA, 'web_search'), (SOL, 'web_search')])
    assert sorted(reads.probed) == [LUNA, SOL]
    assert reads.asked_access == [[OPUS, FABLE]]


def test_fable_is_checked_as_the_others_its_quota_included(table):
    entries = _run(table, Reads(quotas={FABLE: 0}), [(FABLE, 'agent')])
    assert (entries[FABLE].family, entries[FABLE].status) == ('agent', 'no_quota')


def test_a_model_the_access_read_did_not_answer_is_unread_never_passed(table):
    reads = Reads()
    entries = model_check.run_check(table, now=NOW, release=RELEASE, by='sub-1', trigger=model_check.ADMIN,
                                    models=[(OPUS, 'claude')], access=lambda _ids: {}, quota=reads.quota,
                                    probe=reads.probe, claimed_at=None)
    assert entries[OPUS].status == 'access_unknown'


def test_the_check_is_stored_whole_with_its_release_its_starter_and_each_verdict(table):
    _store(table, checked_at=None, refresh_requested_at=Decimal(NOW))
    _run(table, Reads(quotas={HAIKU: 0}), [(OPUS, 'claude'), (HAIKU, 'claude')])
    assert _row(table) == {
        **model_check.ROW_KEY, 'checked_at': NOW, 'full_at': NOW, 'release': RELEASE, 'by': 'admin',
        'trigger': 'admin', 'quotas_read': False, 'models': {OPUS: {'family': 'claude', 'status': 'available', 'read': 'available', 'carried': False},
                   HAIKU: {'family': 'claude', 'status': 'no_quota', 'read': 'no_quota', 'carried': False}}}


# --- a transient read ------------------------------------------------------------------------------------------------

def test_a_transient_read_keeps_the_last_verdict_once_then_fails_open(table):
    _run(table, Reads(), [(LUNA, 'web_search')])
    throttled = Reads(probes={LUNA: 'throttled'})
    kept = _run(table, throttled, [(LUNA, 'web_search')], now=NOW + 60)[LUNA]
    assert (kept.passes, kept.read, kept.carried) == (True, 'throttled', True)
    again = _run(table, throttled, [(LUNA, 'web_search')], now=NOW + 120)[LUNA]
    assert (again.passes, again.status, again.carried) == (True, 'throttled', False)
    third = _run(table, throttled, [(LUNA, 'web_search')], now=NOW + 180)[LUNA]
    assert (third.passes, third.status, third.carried) == (True, 'throttled', False)


def test_a_lasting_failure_is_kept_as_history_over_transient_reads_the_page_saying_usable_meanwhile(table):
    # (ruling F3: no page says it fails while the calls run it, and the failure stays readable with its time)
    _run(table, Reads(quotas={OPUS: 0}), [(OPUS, 'claude')])
    unread = Reads(access={OPUS: 'unknown'})
    carried = _run(table, unread, [(OPUS, 'claude')], now=NOW + 60)[OPUS]
    later = _run(table, unread, [(OPUS, 'claude')], now=NOW + 120)[OPUS]
    shown = model_check.view(model_check.stored(table, now=NOW + 121), now=NOW + 121)['models'][0]
    assert (carried.passes, carried.last_failure, carried.last_failure_at) == (False, 'no_quota', NOW)
    assert (later.passes, later.status, later.last_failure, later.last_failure_at) == (True, 'access_unknown',
                                                                                        'no_quota', NOW)
    assert shown['passes'] is True
    assert shown['why'].endswith(model_check.USABLE_MEANWHILE)
    assert shown['last_failure'] == {'status': 'no_quota', 'why': model_check.WHYS['no_quota'], 'at': NOW}


def test_the_gpt_probes_no_capacity_is_a_busy_moment_its_last_verdict_kept(table):
    _run(table, Reads(), [(LUNA, 'web_search')])
    kept = _run(table, Reads(probes={LUNA: 'no_capacity'}), [(LUNA, 'web_search')], now=NOW + 60)[LUNA]
    assert (kept.passes, kept.read, kept.carried) == (True, 'no_capacity', True)


def test_a_lasting_failure_is_never_carried(table):
    _run(table, Reads(), [(OPUS, 'claude')])
    entry = _run(table, Reads(quotas={OPUS: 0}), [(OPUS, 'claude')], now=NOW + 60)[OPUS]
    assert (entry.passes, entry.carried) == (False, False)


@pytest.mark.parametrize('access', ['no_access', 'not_subscribed', 'not_in_region'])
def test_a_model_whose_access_is_refused_is_unusable_whatever_its_quota_reads(access):
    # (ruling S16-2: a quota not listed is usable; a refused access never is)
    from shared.model_pick import status_usable
    reads = [model_check.claude_status(access, quota, quotas_read=True) for quota in (None, _quota(0), _quota(1000))]
    assert (reads, [status_usable(read) for read in reads]) == ([access] * 3, [False] * 3)


def test_an_agreement_still_pending_reads_as_access_unknown_a_model_a_call_may_run(monkeypatch):
    # (being accepted, a deploy's own say: no lasting verdict yet, read again within the hour; S2a's S16-1)
    from shared.model_pick import status_usable
    access = {OPUS: {'status': 'not_subscribed', 'agreement': 'PENDING'},
              HAIKU: {'status': 'not_subscribed', 'agreement': 'NOT_AVAILABLE'}}
    monkeypatch.setattr(model_check, 'with_access',
                        lambda rows: [{**row, 'access': access[row['model_id']]} for row in rows])
    statuses = [model_check.claude_status(read, _quota(1000), quotas_read=True)
                for read in model_check.account_access([OPUS, HAIKU]).values()]
    assert (statuses, [status_usable(s) for s in statuses]) == (['access_unknown', 'not_subscribed'], [True, False])


def test_a_transient_read_with_no_verdict_before_it_is_usable_meanwhile(table):
    # (ruling F3: the page says what the call path does; Bedrock judges the call)
    entry = _run(table, Reads(access={OPUS: 'unknown'}), [(OPUS, 'claude')])[OPUS]
    assert (entry.passes, entry.carried) == (True, False)


# --- when it runs ----------------------------------------------------------------------------------------------------

def _start_if_stale(table: Any, invoke: Any, *, now: int = NOW, release: str = RELEASE,
                    offered_ids: frozenset[str] | None = None):
    # (the models offered now: by default the stored row's own, so only the offer's own test moves them)
    if offered_ids is None:
        check = model_check.stored(table, now=now)
        offered_ids = frozenset(check.models) if check is not None else frozenset()
    return model_check.start_if_stale(table, now=now, release=release, by=model_check.BY_MEMBER, invoke=invoke,
                                      offered_ids=offered_ids)


def test_a_row_of_another_release_starts_the_check_on_the_first_read(table):
    _store(table, release='7.617.0')
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    invoke.assert_called_once_with({'action': model_check.CHECK_ACTION, 'by': 'member', 'trigger': 'release',
                                    'release': 'unknown', 'claimed_at': NOW})  # (no APP_VERSION in the test's env)


def test_a_row_of_this_release_under_24_hours_old_starts_nothing(table):
    _store(table, checked_at=NOW - model_check.STALE_SECONDS + 1)
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] is None
    invoke.assert_not_called()


def test_a_row_24_hours_old_starts_the_check(table):
    _store(table, checked_at=NOW - model_check.STALE_SECONDS)
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'age'


def _store_read(table: Any, read: str, *, age: int, trigger: str = 'age', model: str = OPUS,
                family: str = 'claude') -> None:
    _store(table, checked_at=NOW - age, trigger=trigger,
           models={model: {'family': family, 'status': 'available', 'read': read, 'carried': read != 'available'}})


def test_a_check_of_other_models_than_those_offered_now_starts_the_check(table):
    _store_read(table, 'available', age=60)
    invoke = MagicMock()
    assert _start_if_stale(table, invoke, offered_ids=frozenset({OPUS, LUNA}))[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'offer'


def test_a_retrys_own_transient_probe_waits_for_the_day(table):
    _store_read(table, 'throttled', age=model_check.RETRY_SECONDS, trigger='retry', model=LUNA, family='web_search')
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] is None
    invoke.assert_not_called()


def test_a_gpt_models_transient_probe_makes_the_hours_retry_due_once(table):
    _store_read(table, 'throttled', age=model_check.RETRY_SECONDS, trigger='age', model=LUNA, family='web_search')
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'retry'


def test_a_claude_models_transient_read_is_retried_every_hour_even_after_a_retry(table):
    _store_read(table, 'quota_unknown', age=model_check.RETRY_SECONDS, trigger='retry')
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'retry'


def _gpt_row(table: Any, *, trigger: str) -> None:
    _store(table, checked_at=NOW - model_check.RETRY_SECONDS, trigger=trigger, models={
        LUNA: {'family': 'web_search', 'status': 'available', 'read': 'available', 'carried': False},
        SOL: {'family': 'web_search', 'status': 'available', 'read': 'throttled', 'carried': True}})


def _retry_after(table: Any, trigger: str) -> tuple[Reads, dict[str, model_check.Entry]]:
    """A retry over the GPT row a check of ``trigger`` stored: what it probed, and its entries."""
    _gpt_row(table, trigger=trigger)
    reads = Reads()
    entries = model_check.run_check(table, now=NOW, release=RELEASE, by='r', trigger='retry',
                                    models=[(LUNA, 'web_search'), (SOL, 'web_search')], access=reads.access,
                                    quota=reads.quota, probe=reads.probe, claimed_at=None)
    return reads, entries


def test_a_retry_probes_only_the_gpt_models_whose_read_was_transient_and_keeps_the_others(table):
    reads, entries = _retry_after(table, 'age')
    assert reads.probed == [SOL]
    assert set(entries) == {LUNA, SOL}
    assert (entries[LUNA].read, entries[SOL].read, entries[SOL].passes) == ('available', 'available', True)


def test_a_retry_after_a_retry_probes_no_gpt_model(table):
    reads, entries = _retry_after(table, 'retry')
    assert reads.probed == []
    assert entries.get(SOL) == model_check.Entry(family='web_search', status='available', read='throttled', carried=True)


def test_a_check_holding_a_transient_read_is_read_again_after_an_hour(table):
    _store_read(table, 'throttled', age=model_check.RETRY_SECONDS)
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'retry'


@pytest.mark.parametrize(('read', 'age'), [('throttled', model_check.RETRY_SECONDS - 1),
                                           ('available', model_check.RETRY_SECONDS)], ids=['under-an-hour', 'lasting'])
def test_a_check_is_not_read_again_sooner_without_a_transient_read_or_under_an_hour(table, read, age):
    _store_read(table, read, age=age)
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] is None
    invoke.assert_not_called()


def test_no_row_starts_the_first_check(table):
    invoke = MagicMock()
    check, outcome = _start_if_stale(table, invoke)
    assert (check, outcome) == (None, model_check.STARTED)
    assert invoke.call_args.args[0]['trigger'] == 'first'


def test_a_check_under_way_is_not_started_again_by_a_read(table):
    _store(table, release='7.617.0', refresh_requested_at=Decimal(NOW - 60))
    invoke = MagicMock()
    check, outcome = _start_if_stale(table, invoke)
    assert (check is not None and check.under_way, outcome) == (True, None)
    invoke.assert_not_called()


def test_a_check_that_landed_after_the_read_is_never_checked_again_by_that_read(table):
    _store(table, checked_at=NOW - model_check.STALE_SECONDS)
    seen = model_check.stored(table, now=NOW)
    _run(table, Reads(), [(OPUS, 'claude')], now=NOW)  # (another start's check lands between the read and the claim)
    invoke = MagicMock()
    assert seen is not None
    assert model_check.start(table, now=NOW + 1, by='r', trigger='age', invoke=invoke,
                             seen=seen.checked_at) == model_check.UNDER_WAY
    invoke.assert_not_called()


class _ReadBefore:
    """A table whose first read answers ``item``, the row as a reader saw it before another check landed."""

    def __init__(self, table: Any, item: dict[str, Any]) -> None:
        self.table, self.item, self.reads = table, item, 0

    def get_item(self, **kwargs: Any) -> dict[str, Any]:
        self.reads += 1
        return {'Item': self.item} if self.reads == 1 else self.table.get_item(**kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.table, name)


def test_a_read_whose_claim_is_refused_answers_the_row_as_it_is_then(table):
    _store(table, checked_at=NOW - model_check.STALE_SECONDS)
    old = _row(table)
    _run(table, Reads(), [(OPUS, 'claude')], now=NOW)  # (landed after the reader read the row)
    invoke = MagicMock()
    check, outcome = model_check.start_if_stale(_ReadBefore(table, old), now=NOW + 1, release=RELEASE, by='r',
                                                invoke=invoke, offered_ids=frozenset({OPUS}))
    assert (check is not None and check.checked_at, outcome) == (NOW, None)
    invoke.assert_not_called()


def test_a_first_reads_start_never_claims_over_a_check_that_landed(table):
    _run(table, Reads(), [(OPUS, 'claude')])
    invoke = MagicMock()
    assert model_check.start(table, now=NOW + 1, by='r', trigger='first', invoke=invoke,
                             seen=None) == model_check.UNDER_WAY
    invoke.assert_not_called()


def test_one_check_at_a_time_and_the_claim_ends_at_its_cap(table):
    invoke = MagicMock()
    start = lambda now: model_check.start(table, now=now, by='a', trigger='admin', invoke=invoke)  # noqa: E731
    assert [start(NOW), start(NOW + 1), start(NOW + model_check.CLAIM_SECONDS),
            start(NOW + model_check.CLAIM_SECONDS + 1)] == [
        model_check.STARTED, model_check.UNDER_WAY, model_check.UNDER_WAY, model_check.STARTED]
    assert invoke.call_count == 2


def test_a_claim_reads_as_under_way_through_its_last_second(table):
    model_check.start(table, now=NOW, by='a', trigger='first', invoke=MagicMock())
    at_cap = model_check.stored(table, now=NOW + model_check.CLAIM_SECONDS)
    past = model_check.stored(table, now=NOW + model_check.CLAIM_SECONDS + 1)
    assert (at_cap is not None and at_cap.under_way, past is not None and past.under_way) == (True, False)


def test_a_stored_check_clears_its_claim(table):
    assert model_check.start(table, now=NOW, by='a', trigger='admin', invoke=MagicMock()) == model_check.STARTED
    _run(table, Reads(), [(OPUS, 'claude')], now=NOW + 30)
    check = model_check.stored(table, now=NOW + 31)
    assert check is not None
    assert (check.under_way, check.checked_at) == (False, NOW + 30)


def test_a_row_holding_only_a_claim_is_a_check_under_way_with_no_result(table):
    model_check.start(table, now=NOW, by='a', trigger='first', invoke=MagicMock())
    check = model_check.stored(table, now=NOW + 1)
    assert check == model_check.Check(checked_at=None, release=None, models={}, under_way=True, claimed_at=NOW)


def test_a_failed_invoke_gives_the_claim_back(table):
    refused = ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'm'}}, 'Invoke')
    assert model_check.start(table, now=NOW, by='a', trigger='admin',
                             invoke=MagicMock(side_effect=refused)) == model_check.NOT_STARTED
    assert 'refresh_requested_at' not in _row(table)
    assert model_check.start(table, now=NOW + 1, by='a', trigger='admin', invoke=MagicMock()) == model_check.STARTED


def test_the_admins_ask_is_recorded_before_the_check_is_handed_over(table):
    order = MagicMock()
    assert model_check.start(table, now=NOW, by='a', trigger='admin', invoke=order.invoke,
                             record=order.record) == model_check.STARTED
    assert [call[0] for call in order.mock_calls] == ['record', 'invoke']
    order.record.assert_called_once_with(model_check.STARTED)


def test_a_record_that_fails_starts_nothing_and_gives_the_claim_back(table):
    invoke = MagicMock()
    record = MagicMock(side_effect=ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem'))
    with pytest.raises(ClientError):
        model_check.start(table, now=NOW, by='a', trigger='admin', invoke=invoke, record=record)
    invoke.assert_not_called()
    assert 'refresh_requested_at' not in _row(table)


def test_a_second_record_that_fails_is_logged_and_the_ask_still_answers_not_started(table, monkeypatch):
    failed = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem')
    record = MagicMock(side_effect=[None, failed])
    logger = MagicMock()
    monkeypatch.setattr(model_check, 'logger', logger)
    refused = ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'm'}}, 'Invoke')
    try:
        outcome = model_check.start(table, now=NOW, by='a', trigger='admin', invoke=MagicMock(side_effect=refused),
                                    record=record)
    except ClientError:  # (raised, the ask would answer 500 although its outcome is known)
        outcome = 'raised'
    assert outcome == model_check.NOT_STARTED
    assert logger.exception.call_count == 1


def test_a_refused_asks_record_that_fails_is_logged_and_the_ask_still_answers_under_way(table, monkeypatch):
    model_check.start(table, now=NOW, by='a', trigger='admin', invoke=MagicMock())
    logger = MagicMock()
    monkeypatch.setattr(model_check, 'logger', logger)
    record = MagicMock(side_effect=ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem'))
    try:
        outcome = model_check.start(table, now=NOW + 1, by='b', trigger='admin', invoke=MagicMock(), record=record)
    except ClientError:  # (raised, the ask would answer 500 although its outcome is known)
        outcome = 'raised'
    assert outcome == model_check.UNDER_WAY
    assert logger.exception.call_count == 1


def test_a_hand_over_that_fails_after_its_record_is_recorded_again_as_not_started(table):
    record = MagicMock()
    refused = ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'm'}}, 'Invoke')
    assert model_check.start(table, now=NOW, by='a', trigger='admin', invoke=MagicMock(side_effect=refused),
                             record=record) == model_check.NOT_STARTED
    assert [call.args for call in record.call_args_list] == [(model_check.STARTED,), (model_check.NOT_STARTED,)]


def test_an_ask_refused_is_recorded_with_its_outcome(table):
    record = MagicMock()
    model_check.start(table, now=NOW, by='a', trigger='admin', invoke=MagicMock())
    assert model_check.start(table, now=NOW + 1, by='b', trigger='admin', invoke=MagicMock(),
                             record=record) == model_check.UNDER_WAY
    record.assert_called_once_with(model_check.UNDER_WAY)


class _Failing:
    """A table whose every call fails with ``error``."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    def __getattr__(self, _name: str) -> Any:
        def fail(**_kwargs: Any) -> None:
            raise self.error
        return fail


@pytest.mark.parametrize('error', [
    ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'm'}}, 'UpdateItem'),
    EndpointConnectionError(endpoint_url='https://dynamodb'),
], ids=['client-error', 'botocore-error'])
def test_the_checks_claim_fails_closed_on_a_dynamodb_error(error):
    invoke = MagicMock()
    assert model_check.start(_Failing(error), now=NOW, by='a', trigger='age', invoke=invoke) == model_check.NOT_STARTED
    invoke.assert_not_called()


# --- what a read is told ---------------------------------------------------------------------------------------------

def test_the_view_says_each_verdict_in_words(table):
    _run(table, Reads(quotas={HAIKU: 0}), [(OPUS, 'claude'), (HAIKU, 'claude')])
    assert model_check.view(model_check.stored(table, now=NOW + 1), now=NOW + 1, order=[OPUS, HAIKU]) == {
        'checked_at': NOW, 'release': RELEASE, 'under_way': False, 'expired': False, 'quotas_read': False, 'models': [
            {'model_id': OPUS, 'family': 'claude', 'passes': True, 'status': 'available',
             'why': model_check.WHYS['available'], 'carried': False, 'last_failure': None},
            {'model_id': HAIKU, 'family': 'claude', 'passes': False, 'status': 'no_quota',
             'why': 'The tokens-per-minute quota for this model is 0 in this account.', 'carried': False,
             'last_failure': None}]}


def test_every_status_the_check_can_store_has_words():
    statuses = {'available', 'no_access', 'not_subscribed', 'not_in_region', 'no_quota', 'quota_unknown',
                'quota_not_listed', 'access_unknown', 'throttled', 'no_capacity', 'unavailable', 'not_ready', 'error'}
    assert statuses <= set(model_check.WHYS)


def test_no_check_yet_is_an_empty_view():
    assert model_check.view(None, now=NOW) == {'checked_at': None, 'release': None, 'under_way': False,
                                               'expired': True, 'quotas_read': None, 'models': []}


# --- the worker ------------------------------------------------------------------------------------------------------

def test_the_worker_runs_the_check_its_starter_asked_for_with_the_deployments_reads(table, monkeypatch):
    reads = Reads(probes={SOL: 'no_access'})
    monkeypatch.setattr(model_check, 'account_access', reads.access)
    monkeypatch.setattr(model_check, 'probe_web_search_model', reads.probe)
    monkeypatch.setattr(model_check, 'epoch_now', lambda: NOW)
    monkeypatch.setattr(model_check, 'fresh_reads', lambda ids: {model_id: reads.quota(model_id) for model_id in ids})
    monkeypatch.setenv('APP_VERSION', RELEASE)
    monkeypatch.setenv('WEB_SEARCH_MODELS_OFFERED', 'true')
    monkeypatch.delenv('BEDROCK_INFERENCE_SCOPE', raising=False)
    _store(table, checked_at=None, refresh_requested_at=Decimal(NOW))
    answer = model_check.run_check_event(_event(by='member', trigger='age'), table)
    expected = len(ALLOWED_MODELS) + len(AGENT_ONLY_MODELS) + len(WEB_SEARCH_MODELS)
    assert answer == {'models': expected, 'passed': expected - 1}
    assert (_row(table)['by'], _row(table)['trigger'], _row(table)['release']) == ('member', 'age', RELEASE)


# --- the starter is a kind, never a person's id (8.01.00, G86) ------------------------------------------------------

def test_a_starter_named_by_an_id_is_stored_and_handed_on_as_not_named(table):
    # (an event from before 8.01.00 named the reader's sub: no erasure reaches this row or its logs, TENETS.md D5)
    _run_as(table, 'sub-of-a-person')
    assert _row(table)['by'] == model_check.NOT_NAMED
    invoke = MagicMock()
    _store(table, release='7.617.0')
    model_check.start(table, now=NOW + 1, by='sub-of-a-person', trigger='release', invoke=invoke)
    assert invoke.call_args.args[0]['by'] == model_check.NOT_NAMED


@pytest.mark.parametrize('kind', sorted(model_check.STARTERS))
def test_each_starter_kind_is_kept_as_it_is(table, kind):
    _run_as(table, kind)
    assert _row(table)['by'] == kind


def _run_as(table: Any, by: str) -> None:
    reads = Reads()
    model_check.run_check(table, now=NOW, release=RELEASE, by=by, trigger=model_check.ADMIN, models=[(OPUS, 'claude')],
                          access=reads.access, quota=reads.quota, probe=reads.probe, claimed_at=None)


def _event(**extra: Any) -> dict[str, Any]:
    return {'action': model_check.CHECK_ACTION, 'release': RELEASE, 'claimed_at': NOW, **extra}


def _at_this_release(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('APP_VERSION', RELEASE)
    monkeypatch.setattr(model_check, 'epoch_now', lambda: NOW)


@pytest.fixture
def this_release(monkeypatch: pytest.MonkeyPatch) -> None:
    _at_this_release(monkeypatch)


@pytest.fixture
def claimed(table: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    _at_this_release(monkeypatch)
    _store(table, checked_at=None, refresh_requested_at=Decimal(NOW))


@pytest.mark.usefixtures('claimed')
def test_the_worker_reads_the_quotas_and_the_access_afresh_before_the_check(table, monkeypatch):
    order = MagicMock()
    order.check.return_value = {}
    order.fresh_quotas.return_value = {}
    monkeypatch.setattr(model_check.image_model_status, 'clear_access_cache', order.forget_access)
    monkeypatch.setattr(model_check.model_capacity, 'fresh_quotas', order.fresh_quotas)
    monkeypatch.setattr(model_check, 'run_check', order.check)
    monkeypatch.delenv('BEDROCK_INFERENCE_SCOPE', raising=False)
    model_check.run_check_event(_event(), table)
    assert [call[0] for call in order.mock_calls] == ['forget_access', 'fresh_quotas', 'check']
    # (every Claude model's quota, the agents' own included; never a GPT model's)
    assert order.fresh_quotas.call_args.args[0] == [m['id'] for m in [*ALLOWED_MODELS, *AGENT_ONLY_MODELS]]


@pytest.mark.usefixtures('claimed')
def test_the_worker_catches_its_aws_errors_and_keeps_its_claim_to_its_cap(table, monkeypatch):
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: {})
    failed = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem')
    monkeypatch.setattr(model_check, 'run_check', MagicMock(side_effect=failed))
    try:
        answer: object = model_check.run_check_event(_event(), table)
    except ClientError:  # (raised out of the worker, the event's run would end in a function error)
        answer = 'raised'
    assert answer == {'models': 0, 'passed': 0}
    assert _row(table).get('refresh_requested_at') == NOW  # (a failing check is not paid for again at every read)


@pytest.mark.usefixtures('claimed')
def test_an_event_naming_no_starter_is_recorded_as_unknown_never_as_an_admin(table, monkeypatch):
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: {})
    run = MagicMock(return_value={})
    monkeypatch.setattr(model_check, 'run_check', run)
    model_check.run_check_event(_event(), table)
    assert (run.call_args.kwargs['by'], run.call_args.kwargs['trigger']) == ('unknown', 'unknown')


def test_forgetting_the_access_cache_reads_access_again(monkeypatch):
    calls = []
    client = MagicMock()
    client.get_foundation_model_availability.side_effect = lambda **_kwargs: calls.append(1) or {}
    monkeypatch.setattr(image_model_status, '_client', lambda *_args: client)
    image_model_status.clear_access_cache()
    image_model_status.image_access('m', 'us-east-1')
    image_model_status.image_access('m', 'us-east-1')
    image_model_status.clear_access_cache()
    image_model_status.image_access('m', 'us-east-1')
    assert len(calls) == 2


@pytest.mark.parametrize('event', [_event(release='7.617.0'), {'action': model_check.CHECK_ACTION, 'release': RELEASE}],
                         ids=['another-release', 'no-claim'])
@pytest.mark.usefixtures('this_release')
def test_the_worker_skips_an_event_of_another_release_or_with_no_claim_its_claim_left_to_its_cap(table, monkeypatch,
                                                                                               event):
    run = MagicMock(return_value={})
    monkeypatch.setattr(model_check, 'run_check', run)
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: {})
    if 'claimed_at' in event:
        _store(table, checked_at=None, refresh_requested_at=Decimal(NOW))
    else:
        _store(table, checked_at=NOW - 5)  # (no claim on the row either)
    try:
        answer: object = model_check.run_check_event(event, table)
    except TypeError:  # (an event naming no claim, read as one)
        answer = 'raised'
    assert answer == {'models': 0, 'passed': 0}
    run.assert_not_called()
    assert _row(table).get('refresh_requested_at') == (NOW if 'claimed_at' in event else None)


def test_a_check_whose_claim_another_start_took_stores_nothing(table):
    _store(table, checked_at=NOW - 10, refresh_requested_at=Decimal(NOW + model_check.CLAIM_SECONDS + 1))
    reads = Reads()
    entries = model_check.run_check(table, now=NOW + model_check.CLAIM_SECONDS + 2, release=RELEASE, by='late',
                                    trigger='age', models=[(OPUS, 'claude'), (LUNA, 'web_search')],
                                    access=reads.access, quota=reads.quota, probe=reads.probe, claimed_at=NOW)
    assert (entries, _row(table)['checked_at'], _row(table).get('refresh_requested_at')) == (
        {}, NOW - 10, NOW + model_check.CLAIM_SECONDS + 1)
    assert (reads.asked_access, reads.probed) == ([], [])  # (nothing paid for under a claim that is not its own)


def test_a_failed_hand_overs_give_back_never_removes_a_newer_starts_claim(table):
    newer = NOW + model_check.CLAIM_SECONDS + 1
    _store(table, checked_at=None, refresh_requested_at=Decimal(newer))
    model_check._give_back(table, NOW)  # (the give-back's own condition)
    assert _row(table).get('refresh_requested_at') == newer


@pytest.mark.parametrize('refreshed', [True, False])
@pytest.mark.usefixtures('claimed')
def test_the_check_is_told_whether_the_quotas_were_read(table, monkeypatch, refreshed):
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: {} if refreshed else None)
    run = MagicMock(return_value={})
    monkeypatch.setattr(model_check, 'run_check', run)
    model_check.run_check_event(_event(), table)
    assert run.call_args.kwargs['quotas_read'] is refreshed


@pytest.mark.usefixtures('claimed')
def test_a_failed_quota_re_read_reads_every_quota_as_not_read(table, monkeypatch):
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: None)
    run = MagicMock(return_value={})
    monkeypatch.setattr(model_check, 'run_check', run)
    model_check.run_check_event(_event(), table)
    assert run.call_args.kwargs['quota'](OPUS) is None


def test_each_stored_check_logs_every_verdict(table, monkeypatch):
    logger = MagicMock()
    monkeypatch.setattr(model_check, 'logger', logger)
    _run(table, Reads(quotas={HAIKU: 0}), [(OPUS, 'claude'), (HAIKU, 'claude')])
    assert logger.info.call_args.kwargs['extra']['models'] == {
        OPUS: {'status': 'available', 'read': 'available'}, HAIKU: {'status': 'no_quota', 'read': 'no_quota'}}


@pytest.mark.parametrize(('row', 'at'), [('late', NOW + model_check.CLAIM_SECONDS + 1), ('landed', NOW)],
                         ids=['past-its-cap', 'after-its-check-landed'])
@pytest.mark.usefixtures('this_release')
def test_an_event_whose_claim_no_longer_stands_pays_nothing(table, monkeypatch, row, at):
    if row == 'late':
        _store(table, checked_at=None, refresh_requested_at=Decimal(NOW))
    else:
        _store(table, checked_at=NOW - 5)  # (its check landed: the claim is gone)
    monkeypatch.setattr(model_check, 'epoch_now', lambda: at)
    reads = MagicMock(return_value=True)
    monkeypatch.setattr(model_check, 'fresh_reads', reads)
    monkeypatch.setattr(model_check, 'run_check', MagicMock(return_value={}))
    assert model_check.run_check_event(_event(), table) == {'models': 0, 'passed': 0}
    reads.assert_not_called()


class _PutFails:
    """The table, but its put fails as DynamoDB's own error would (not a failed condition)."""

    def __init__(self, table: Any) -> None:
        self.table = table

    def put_item(self, **_kwargs: Any) -> None:
        raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem')

    def __getattr__(self, name: str) -> Any:
        return getattr(self.table, name)


@pytest.mark.usefixtures('claimed')
def test_a_put_that_fails_is_an_error_never_another_starts_row(table, monkeypatch):
    reads = Reads()
    monkeypatch.setattr(model_check, 'fresh_reads', lambda ids: {model_id: reads.quota(model_id) for model_id in ids})
    monkeypatch.setattr(model_check, 'account_access', reads.access)
    monkeypatch.setattr(model_check, 'probe_web_search_model', reads.probe)
    logger = MagicMock()
    monkeypatch.setattr(model_check, 'logger', logger)
    assert model_check.run_check_event(_event(), _PutFails(table)) == {'models': 0, 'passed': 0}
    assert [call.args[0] for call in logger.warning.call_args_list] == [
        'Model check failed; its claim stands to its cap']


@pytest.mark.parametrize('reading', [{OPUS: _quota(1000)}, None], ids=['read', 'not-read'])
def test_the_checks_quotas_are_the_fresh_readings_own(monkeypatch, reading):
    monkeypatch.setattr(model_check.model_capacity, 'fresh_quotas', lambda _ids: reading)
    assert model_check.fresh_reads([OPUS]) == reading


@pytest.mark.usefixtures('claimed')
def test_each_model_is_matched_against_the_fresh_reading_never_a_read_back(table, monkeypatch):
    monkeypatch.setattr(model_check, 'fresh_reads', lambda _ids: {OPUS: _quota(1000), HAIKU: None})
    run = MagicMock(return_value={})
    monkeypatch.setattr(model_check, 'run_check', run)
    model_check.run_check_event(_event(), table)
    quota = run.call_args.kwargs['quota']
    assert (quota(OPUS), quota(HAIKU), run.call_args.kwargs['quotas_read']) == (_quota(1000), None, True)


def test_a_check_whose_claim_is_taken_during_its_run_stores_nothing(table):
    _store(table, checked_at=NOW - 10, refresh_requested_at=Decimal(NOW))
    newer = Decimal(NOW + model_check.CLAIM_SECONDS + 1)
    reads = Reads()

    def access_while_another_start_claims(ids: list[str]) -> dict[str, str]:
        table.update_item(Key=dict(model_check.ROW_KEY), UpdateExpression='SET refresh_requested_at = :n',
                          ExpressionAttributeValues={':n': newer})
        return reads.access(ids)

    entries = model_check.run_check(table, now=NOW + 1, release=RELEASE, by='r', trigger='age',
                                    models=[(OPUS, 'claude')], access=access_while_another_start_claims,
                                    quota=reads.quota, probe=reads.probe, claimed_at=NOW)
    assert (entries, _row(table)['checked_at'], _row(table).get('refresh_requested_at')) == ({}, NOW - 10, newer)


def test_hourly_retries_never_put_off_the_days_full_check(table):
    _store(table, checked_at=NOW - model_check.RETRY_SECONDS, full_at=NOW - model_check.STALE_SECONDS, trigger='retry',
           models={OPUS: {'family': 'claude', 'status': 'available', 'read': 'quota_unknown', 'carried': True}})
    invoke = MagicMock()
    assert _start_if_stale(table, invoke)[1] == model_check.STARTED
    assert invoke.call_args.args[0]['trigger'] == 'age'


def test_a_retry_carries_the_last_full_checks_time_and_any_other_check_sets_its_own(table):
    _store(table, checked_at=NOW - 7200, full_at=NOW - 9000, trigger='age', models={})
    _run(table, Reads(), [(OPUS, 'claude')], now=NOW - 3600, trigger='retry')
    assert _row(table)['full_at'] == NOW - 9000
    _run(table, Reads(), [(OPUS, 'claude')], now=NOW, trigger='age')
    assert _row(table)['full_at'] == NOW


def test_a_quota_not_listed_is_a_lasting_status_never_carried(table):
    # (the reading names another checked model's quota: it was read, so the missing one is not listed)
    _run(table, Reads(), [(OPUS, 'claude'), (HAIKU, 'claude')])
    entries = _run(table, Reads(quotas={OPUS: None}), [(OPUS, 'claude'), (HAIKU, 'claude')], now=NOW + 60,
                   quotas_read=True)
    assert (entries[OPUS].status, entries[OPUS].passes, entries[OPUS].carried, entries[HAIKU].status) == (
        'quota_not_listed', True, False, 'available')  # (usable on the call path, ruling S16-2: so it passes)


def test_the_row_says_whether_its_quotas_were_read(table):
    _run(table, Reads(), [(OPUS, 'claude')], quotas_read=True)
    check = model_check.stored(table, now=NOW)
    assert check is not None
    assert (check.quotas_read, _row(table).get('quotas_read')) == (True, True)


def test_the_view_lists_the_models_in_the_offered_order_then_any_other(table):
    _run(table, Reads(), [(HAIKU, 'claude'), (OPUS, 'claude'), (LUNA, 'web_search')])
    answer = model_check.view(model_check.stored(table, now=NOW), now=NOW, order=[LUNA, OPUS])
    assert [m['model_id'] for m in answer['models']] == [LUNA, OPUS, HAIKU]


@pytest.mark.parametrize(('age', 'expired'), [(model_check.STALE_SECONDS + model_check.CLAIM_SECONDS, False),
                                              (model_check.STALE_SECONDS + model_check.CLAIM_SECONDS + 1, True)],
                         ids=['at-its-day-and-cap', 'past-them'])
def test_a_row_past_its_day_and_the_claims_cap_is_expired(table, age, expired):
    _store(table, checked_at=NOW - age, full_at=NOW - age)
    assert model_check.view(model_check.stored(table, now=NOW), now=NOW)['expired'] is expired


def test_a_gpt_probes_no_capacity_is_said_as_a_busy_moment():
    assert model_check.WHYS['no_capacity'] == ('The model is busy right now (its capacity or quota was reached); it is '
                                               'checked again within the hour.')


@pytest.mark.parametrize('entry', [model_check.Entry('', model_check.MALFORMED, model_check.MALFORMED),
                                   model_check.Entry('claude', 'bogus', 'bogus')],
                         ids=['malformed', 'a-status-the-check-never-writes'])
def test_a_malformed_entry_starts_a_check_as_a_model_the_row_did_not_check(entry):
    models = {'a': model_check.Entry('claude', 'available', 'available'), 'b': entry}
    check = model_check.Check(checked_at=NOW, release='r', models=models, under_way=False, full_at=NOW)
    assert model_check._stale_by(check, now=NOW + 1, release='r', offered_ids=frozenset(models)) == model_check.OFFER


def test_the_stored_checks_verdicts_are_the_call_paths_for_every_kind_of_entry():
    from shared.model_pick import verdicts_of
    item = {'pk': 'SETTINGS#model_check', 'sk': 'current', 'checked_at': NOW, 'release': 'r',
            'models': {'pass': {'family': 'claude', 'status': 'available', 'read': 'available'},
                       'transient': {'family': 'claude', 'status': 'throttled', 'read': 'throttled'},
                       'lasting': {'family': 'claude', 'status': 'no_quota', 'read': 'no_quota'},
                       'no-status': {'family': 'claude', 'read': 'available'},
                       'list-status': {'family': 'claude', 'status': ['available'], 'read': 'available'},
                       'not-a-map': 'available'}}
    table = MagicMock()
    table.get_item.return_value = {'Item': item}
    check = model_check.stored(table, now=NOW)
    assert check is not None
    assert check.verdicts == verdicts_of(item)


def test_a_status_the_check_never_writes_is_said_as_no_readable_verdict():
    models = {'b': model_check.Entry('claude', 'bogus', 'bogus')}
    check = model_check.Check(checked_at=NOW, release='r', models=models, under_way=False, full_at=NOW)
    assert [m['why'] for m in model_check.view(check, now=NOW + 1)['models']] == [
        model_check.WHYS[model_check.MALFORMED]]


def test_a_failed_read_after_a_refused_claim_answers_the_first_read_under_way(table, monkeypatch):
    _store(table, release='7.617.0')
    first = model_check.stored(table, now=NOW)
    assert first is not None
    reads = iter([first])

    def read(_table: object, *, now: int) -> object:
        del now
        for check in reads:
            return check
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'GetItem')
    monkeypatch.setattr(model_check, 'stored', read)
    monkeypatch.setattr(model_check, '_claim', lambda *_args: model_check.UNDER_WAY)
    try:
        answer = model_check.start_if_stale(table, now=NOW, release=RELEASE, by='sub-9', invoke=MagicMock(),
                                            offered_ids=frozenset(first.models))
    except ClientError:  # (the re-read's failure escaped: the reader would say the row was not read)
        answer = 'raised'
    assert answer == (first, model_check.UNDER_WAY)


@pytest.mark.parametrize('before', [model_check.Entry('', model_check.MALFORMED, model_check.MALFORMED),
                                    model_check.Entry('claude', 'bogus', 'bogus')],
                         ids=['malformed', 'a-status-the-check-never-writes'])
def test_a_malformed_entry_is_never_carried_over_a_transient_read(before):
    assert model_check._entry('claude', 'throttled', before) == model_check.Entry('claude', 'throttled', 'throttled')


def test_an_entry_with_a_status_and_no_read_reads_its_status():
    item = {'pk': 'SETTINGS#model_check', 'sk': 'current', 'checked_at': NOW, 'release': 'r',
            'models': {'m': {'family': 'claude', 'status': 'no_quota'}}}
    table = MagicMock()
    table.get_item.return_value = {'Item': item}
    check = model_check.stored(table, now=NOW)
    assert check is not None
    assert check.models['m'] == model_check.Entry('claude', 'no_quota', 'no_quota')
