"""Administration -> AI models' lists read the model check (S2a; the 12-20 rulings).

``GET /settings/model``: only the models a call may run (a pass, a transient read or a quota not listed; with no check
yet, or another release's row, every model);
each surface's Automatic as its calls run it (``default_id``, ``default_usable``); a saved pick that stopped passing
says what it falls to, the very walk its calls run (``why`` for an administrator only); ``model_check`` says whether it
was read, enforced, when, and whether it is past its day; a stale check is started by any reader (with a worker twin
to hand it to). ``PUT`` refuses a model the check fails lastingly, in its words.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from handler_events_fixtures import call_route
from test_settings_handler_mutation import aggregates_mock

import settings_handler
from settings_handler import lambda_handler
from shared import model_check, model_pick
from shared.model_config import ALLOWED_MODELS, MODEL_CHECK_ENFORCE_ENV

table = pytest.fixture(aggregates_mock, name='table')
HAIKU55 = 'global.anthropic.claude-haiku-5-5'
HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'
SONNET55 = 'global.anthropic.claude-sonnet-5-5'
OPUS55 = 'global.anthropic.claude-opus-5-5'
NOW = 1_800_000_000
MEMBER = {'sub': 'sub-mo', 'cognito:groups': 'users', 'cognito:username': 'mo'}
#: The default surface's walk past a failing Opus 5.5 and Sonnet 5.5: its default's line (Sonnet), newest passing.
DEFAULT_FALL_TO = 'global.anthropic.claude-sonnet-5'


@pytest.fixture
def route(_clock, api_gateway_event, lambda_context):  # (_clock: a cold container, below; 7.626.00)
    return lambda method, path, body=None, claims=None: call_route(
        lambda_handler, api_gateway_event, lambda_context, method=method, path=path, body=body,
        **({'claims': claims} if claims else {}))


def _rows(table: Any, *, picks: dict[str, Any] | None = None, check: dict[str, Any] | None = None,
          default: str | None = None) -> None:
    rows = {'SETTINGS#model': picks, 'SETTINGS#model_check': check,
            'SETTINGS#model_default': {'model_id': default} if default else None}
    table.get_item.side_effect = lambda Key, **_kwargs: {'Item': rows[Key['pk']]} if rows.get(Key['pk']) else {}


def _check(**statuses: str) -> dict[str, Any]:
    return {'pk': 'SETTINGS#model_check', 'sk': 'current', 'checked_at': NOW, 'full_at': NOW,
            'release': model_pick.release_now(),  # (this release's row, whatever APP_VERSION the run has)
            'models': {model_id: {'family': 'claude', 'status': status, 'read': status, 'carried': False}
                       for model_id, status in statuses.items()}}


@pytest.fixture(autouse=True)
def _clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(model_check, 'epoch_now', lambda: NOW)
    monkeypatch.delenv('ASSIST_WORKER_FUNCTION', raising=False)
    monkeypatch.delenv(MODEL_CHECK_ENFORCE_ENV, raising=False)
    monkeypatch.setattr('shared.model_config._LAST_CHECK', {})  # (a cold container; nothing kept reaches another test)


def _surface(payload: dict[str, Any], key: str) -> dict[str, Any]:
    return next(s for s in payload['surfaces'] if s['key'] == key)


def _ids(models: list[dict[str, Any]]) -> list[str]:
    return [m['id'] for m in models]


def test_no_check_yet_lists_every_model(route, table):
    _rows(table)
    _, payload = route('GET', '/settings/model')
    assert _ids(payload['available_models']) == _ids(ALLOWED_MODELS)
    assert payload['model_check'] == {'read': True, 'enforced': True, 'this_release': None, 'checked_at': None,
                                      'expired': None, 'under_way': False}


def test_the_check_is_summed_up_when_it_ran_and_whether_it_is_past_its_day(route, table):
    _rows(table, check=_check())
    _, payload = route('GET', '/settings/model')
    assert payload['model_check'] == {'read': True, 'enforced': True, 'this_release': True, 'checked_at': NOW,
                                      'expired': False, 'under_way': False}


def test_a_gpt_model_the_check_fails_lastingly_is_left_out_of_the_web_search_list(route, table, monkeypatch):
    luna, terra = 'openai.gpt-5.6-luna', 'openai.gpt-5.6-terra'
    monkeypatch.setattr(settings_handler, 'web_search_offered', lambda: True)
    _rows(table, check=_check(**{luna: 'no_access', terra: 'throttled'}))
    _, payload = route('GET', '/settings/model')
    assert (luna in _ids(payload['web_search_models']), terra in _ids(payload['web_search_models'])) == (False, True)


def test_a_failing_model_is_left_out_of_the_list_and_a_transient_one_kept(route, table):
    _rows(table, check=_check(**{SONNET55: 'no_quota', HAIKU55: 'throttled'}))
    _, payload = route('GET', '/settings/model')
    assert (SONNET55 in _ids(payload['available_models']), HAIKU55 in _ids(payload['available_models'])) == (False, True)


def test_a_surfaces_automatic_that_fails_is_its_lines_next_newest(route, table):
    _rows(table, check=_check(**{HAIKU55: 'no_access'}))
    _, payload = route('GET', '/settings/model')
    assert {k: _surface(payload, 'enrichment')[k] for k in ('default_id', 'default_usable')} == {
        'default_id': HAIKU45, 'default_usable': True}


def test_a_surface_none_of_whose_walk_passes_keeps_its_default_named_and_says_so(route, table):
    _rows(table, check=_check(**{m['id']: 'no_access' for m in ALLOWED_MODELS}))
    _, payload = route('GET', '/settings/model')
    assert {k: _surface(payload, 'enrichment')[k] for k in ('default_id', 'default_usable')} == {
        'default_id': HAIKU55, 'default_usable': False}


def test_a_saved_pick_that_stopped_passing_says_what_its_calls_run(route, table):
    _rows(table, picks={'surfaces': {'enrichment': OPUS55}}, check=_check(**{OPUS55: 'no_quota'}))
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'enrichment').get('fallback') == {'from': OPUS55, 'to': HAIKU55,
                                                               'why': model_check.WHYS['no_quota']}
    assert 'fallback' not in _surface(payload, 'chat')


def test_a_saved_pick_none_of_whose_walk_passes_falls_to_nothing(route, table):
    _rows(table, picks={'surfaces': {'chat': SONNET55}}, check=_check(**{m['id']: 'no_access' for m in ALLOWED_MODELS}))
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'chat').get('fallback', {}).get('to', 'absent') is None


def test_a_check_past_its_day_is_said_to_be_expired(route, table):
    old = NOW - model_check.STALE_SECONDS - model_check.CLAIM_SECONDS - 1
    _rows(table, check={**_check(), 'checked_at': old, 'full_at': old})
    _, payload = route('GET', '/settings/model')
    assert payload['model_check']['expired'] is True


def test_a_member_sees_what_a_pick_falls_to_never_why(route, table):
    _rows(table, picks={'surfaces': {'memory': HAIKU55}}, check=_check(**{HAIKU55: 'no_quota'}))
    _, payload = route('GET', '/settings/model', claims=MEMBER)
    assert _surface(payload, 'memory').get('fallback') == {'from': HAIKU55, 'to': HAIKU45}


def test_a_legacy_global_pick_that_stopped_passing_says_so(route, table):
    _rows(table, picks={'model_id': SONNET55}, check=_check(**{SONNET55: 'not_subscribed'}))
    _, payload = route('GET', '/settings/model')
    assert payload.get('model_id_fallback', {}).get('from') == SONNET55


def test_enforcement_off_lists_every_model_and_says_so(route, table, monkeypatch):
    monkeypatch.setenv(MODEL_CHECK_ENFORCE_ENV, 'false')
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    _, payload = route('GET', '/settings/model')
    assert (SONNET55 in _ids(payload['available_models']), payload['model_check']['enforced']) == (True, False)


def test_any_reader_starts_a_stale_check_with_a_worker_to_hand_it_to(route, table, monkeypatch):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    _rows(table)
    with patch.object(model_check, 'start_if_stale', return_value=(None, model_check.STARTED)) as stale:
        route('GET', '/settings/model', claims=MEMBER)
    assert stale.call_args is not None
    assert stale.call_args.kwargs['by'] == 'sub-mo'


def test_without_a_worker_the_read_only_reads(route, table):
    _rows(table)
    with patch.object(model_check, 'start_if_stale', return_value=(None, None)) as stale:
        route('GET', '/settings/model')
    stale.assert_not_called()


def _check_unreadable(table: Any) -> None:
    rows = table.get_item.side_effect

    def failing(Key: dict, **kwargs: object) -> dict:
        if Key['pk'] == 'SETTINGS#model_check':
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'GetItem')
        return rows(Key=Key, **kwargs)
    table.get_item.side_effect = failing


def test_a_check_that_cannot_be_read_answers_the_verdicts_this_container_last_read(route, table):
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    route('GET', '/settings/model')
    _check_unreadable(table)
    _, payload = route('GET', '/settings/model')
    assert (SONNET55 in _ids(payload['available_models']), payload['model_check']['read']) == (False, False)


@pytest.mark.parametrize(('read_first', 'enforce'), [(False, None), (True, 'false')],
                         ids=['cold-container', 'enforcement-off-after-a-kept-failure'])
def test_an_unread_row_offers_every_model_and_says_unread_when_no_kept_verdict_applies(route, table, monkeypatch,
                                                                                       read_first, enforce):
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    if read_first:  # (a failing verdict read and kept first)
        route('GET', '/settings/model')
    if enforce is not None:
        monkeypatch.setenv(MODEL_CHECK_ENFORCE_ENV, enforce)
    _check_unreadable(table)
    _, payload = route('GET', '/settings/model')
    assert (SONNET55 in _ids(payload['available_models']), payload['model_check']['read']) == (True, False)


def test_an_entry_the_row_holds_malformed_is_not_offered_nor_pickable(route, table):
    _rows(table, check={**_check(), 'models': {SONNET55: 'no_quota'}})
    _, payload = route('GET', '/settings/model')
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert (SONNET55 in _ids(payload['available_models']), response['statusCode']) == (False, 400)


def test_under_a_model_profile_a_surfaces_automatic_is_the_profiles_model(route, table, monkeypatch):
    from shared import model_config
    monkeypatch.setattr(model_config, 'active_profile', lambda: model_config.E2E_PROFILE)
    _rows(table, check=_check())
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'chat')['default_id'] == model_config.apply_model_profile(OPUS55)


def test_a_surfaces_automatic_is_the_pinned_default_its_calls_resolve(route, table):
    _rows(table, check=_check(), default=OPUS55)
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'enrichment')['default_id'] == OPUS55


def test_a_failing_legacy_global_pick_on_automatic_falls_to_each_surfaces_own_line(route, table):
    _rows(table, picks={'model_id': OPUS55}, check=_check(**{OPUS55: 'no_quota'}))
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'enrichment')['default_id'] == HAIKU55


def test_a_read_that_starts_the_check_says_it_is_under_way(route, table, monkeypatch):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    _rows(table)
    stale = model_check.Check(checked_at=NOW, release='unknown', models={}, under_way=False)
    with patch.object(model_check, 'start_if_stale', return_value=(stale, model_check.STARTED)):
        _, payload = route('GET', '/settings/model')
    assert payload['model_check']['under_way'] is True


def test_the_read_that_starts_the_first_check_says_it_is_under_way(route, table, monkeypatch):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    _rows(table)
    with patch.object(model_check, 'start_if_stale', return_value=(None, model_check.STARTED)):
        _, payload = route('GET', '/settings/model')
    assert (payload['model_check']['under_way'], _ids(payload['available_models'])) == (True, _ids(ALLOWED_MODELS))


def test_a_read_that_finds_a_check_under_way_says_so(route, table, monkeypatch):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    _rows(table)
    stale = model_check.Check(checked_at=NOW, release='unknown', models={}, under_way=False)
    with patch.object(model_check, 'start_if_stale', return_value=(stale, model_check.UNDER_WAY)):
        _, payload = route('GET', '/settings/model')
    assert payload['model_check']['under_way'] is True


def test_a_check_that_never_ran_is_not_past_its_day(route, table):
    _rows(table, check={'pk': 'SETTINGS#model_check', 'sk': 'current', 'refresh_requested_at': NOW})
    _, payload = route('GET', '/settings/model')
    assert {k: payload['model_check'][k] for k in ('this_release', 'checked_at', 'expired', 'under_way')} == {
        'this_release': None, 'checked_at': None, 'expired': None, 'under_way': True}


def test_a_pick_on_an_unread_row_is_judged_by_the_verdicts_this_container_last_read(route, table):
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    route('GET', '/settings/model')
    _check_unreadable(table)
    response, body = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert (response['statusCode'], settings_handler.UNREAD_WHY in str(body)) == (400, True)


def test_an_admin_is_told_a_pick_falls_by_the_verdicts_last_read_when_the_row_is_unread(route, table):
    _rows(table, picks={'surfaces': {'chat': SONNET55}}, check=_check(**{SONNET55: 'no_quota'}))
    route('GET', '/settings/model')
    _check_unreadable(table)
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'chat').get('fallback', {}).get('why') == settings_handler.UNREAD_WHY


@pytest.mark.parametrize('entry', ['no_quota', {'family': 'claude', 'status': 'bogus', 'read': 'bogus'}],
                         ids=['not-a-map', 'a-status-the-check-never-writes'])
def test_an_entry_with_no_readable_verdict_a_pick_of_which_falls_says_so_to_an_admin(route, table, entry):
    _rows(table, picks={'surfaces': {'chat': SONNET55}}, check={**_check(), 'models': {SONNET55: entry}})
    _, payload = route('GET', '/settings/model')
    assert _surface(payload, 'chat').get('fallback', {}).get('why') == model_check.WHYS[model_check.MALFORMED]


def test_the_legacy_pick_and_the_pinned_default_say_what_they_fall_to_on_the_default_surface(route, table):
    _rows(table, picks={'model_id': OPUS55}, default=SONNET55,
          check=_check(**{OPUS55: 'no_quota', SONNET55: 'not_subscribed'}))
    _, payload = route('GET', '/settings/model')
    assert (payload['model_id_fallback']['to'], payload['deployment_default_fallback']['to']) == (DEFAULT_FALL_TO,
                                                                                                    DEFAULT_FALL_TO)


def test_enforcement_off_a_pick_the_check_fails_stands(route, table, monkeypatch):
    monkeypatch.setenv(MODEL_CHECK_ENFORCE_ENV, 'false')
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert response['statusCode'] == 200


def test_another_releases_row_is_no_check_yet_for_the_pickers_as_for_the_calls(route, table):
    # (ruling S16-3: listed and pickable until this release's check lands, and the answer says whose row it is)
    _rows(table, check={**_check(**{SONNET55: 'no_quota'}), 'release': '7.619.0'})
    _, payload = route('GET', '/settings/model')
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert (SONNET55 in _ids(payload['available_models']), response['statusCode']) == (True, 200)
    assert payload['model_check']['this_release'] is False


def test_this_releases_row_is_said_to_be_this_releases(route, table):
    _rows(table, check=_check(**{SONNET55: 'available'}))
    _, payload = route('GET', '/settings/model')
    assert payload['model_check']['this_release'] is True


def test_a_model_whose_quota_is_not_listed_is_listed_and_pickable(route, table):
    # (ruling S16-2: the pickers show it, as a call may run it)
    _rows(table, check=_check(**{SONNET55: 'quota_not_listed'}))
    _, payload = route('GET', '/settings/model')
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert (SONNET55 in _ids(payload['available_models']), response['statusCode']) == (True, 200)


def test_a_picks_read_of_the_check_is_kept_as_the_lists_and_the_calls_keep_theirs(route, table):
    # (one rule for the three readers: a later failed read in this container answers from this read)
    _rows(table, check=_check(**{SONNET55: 'available', HAIKU55: 'no_quota'}))
    route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    from shared import model_config
    assert model_config._LAST_CHECK.get('verdicts') == {SONNET55: True, HAIKU55: False}


def test_a_pick_of_a_model_the_check_fails_is_refused_in_its_words(route, table):
    _rows(table, check=_check(**{SONNET55: 'no_quota'}))
    response, body = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert response['statusCode'] == 400
    assert model_check.WHYS['no_quota'] in str(body)
    table.put_item.assert_not_called()


@pytest.mark.parametrize('check', [None, _check(**{SONNET55: 'available'}), _check(**{SONNET55: 'throttled'})],
                         ids=['no-check-yet', 'passing', 'transient'])
def test_a_pick_of_a_usable_model_stands(route, table, check):
    _rows(table, check=check)
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert response['statusCode'] == 200


def test_a_pick_stands_when_the_check_cannot_be_read(route, table):
    _rows(table)
    failed = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'GetItem')
    with patch.object(model_check, 'stored', side_effect=failed):
        response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': SONNET55})
    assert response['statusCode'] == 200
