"""What ``GET /settings/model`` gives the AI models page to label and to say (S4a): each offered model kept only on a
transient read says so (``not_confirmed``), for any reader; with no check yet, another release's row or enforcement
off, none does; the models the check fails are listed apart (``unavailable_models``, ``unavailable_web_search_models``),
their key, id and label, never why, so every id the answer names (a pick that stopped passing, the legacy pick, the
deployment's default) has its label."""
from __future__ import annotations

from typing import Any

import pytest
import test_settings_model_pickers as pickers
from test_settings_model_pickers import HAIKU55, MEMBER, OPUS55, SONNET55, _check, _ids, _rows

import settings_handler
from shared.model_config import ALLOWED_MODELS, MODEL_CHECK_ENFORCE_ENV

# (the pickers' fixtures, by their names: the table, the route and the clock)
route = pickers.route
table = pickers.table
_clock = pickers._clock


def _flags(payload: dict[str, Any]) -> dict[str, bool]:
    return {m['id']: m['not_confirmed'] for m in payload['available_models']}


def test_a_model_kept_on_a_transient_read_says_it_is_not_confirmed_to_any_reader(route, table):
    _rows(table, check=_check(**{OPUS55: 'quota_unknown', SONNET55: 'available', HAIKU55: 'quota_not_listed'}))
    _, payload = route('GET', '/settings/model', claims=MEMBER)
    flags = _flags(payload)
    assert (flags[OPUS55], flags[SONNET55], flags[HAIKU55]) == (True, False, False)


@pytest.mark.parametrize('case', ['no check yet', "another release's row", 'enforcement off'])
def test_no_model_is_said_not_confirmed_where_the_check_rules_nothing(route, table, monkeypatch, case):
    check = _check(**{OPUS55: 'throttled'})
    if case == 'no check yet':
        check = None
    elif case == "another release's row":
        check = {**check, 'release': '0.0.0'}
    else:
        monkeypatch.setenv(MODEL_CHECK_ENFORCE_ENV, 'false')
    _rows(table, check=check)
    _, payload = route('GET', '/settings/model')
    assert set(_flags(payload).values()) == {False}


def test_the_models_the_check_fails_are_listed_apart_with_their_labels_never_why(route, table):
    _rows(table, picks={'surfaces': {'chat': OPUS55}}, check=_check(**{OPUS55: 'no_access'}))
    _, payload = route('GET', '/settings/model')
    opus = next(m for m in ALLOWED_MODELS if m['id'] == OPUS55)
    listed = [{name: m[name] for name in ('key', 'id', 'label')} for m in payload['unavailable_models']]
    assert (OPUS55 in _ids(payload['available_models']), listed) == (
        False, [{'key': opus['key'], 'id': OPUS55, 'label': opus['label']}])
    assert 'why' not in payload['unavailable_models'][0]


def test_every_id_the_answer_names_has_a_label(route, table):
    # (a pick that stopped passing, the legacy pick and the deployment's default, each failing the check)
    _rows(table, picks={'surfaces': {'chat': OPUS55}, 'model_id': SONNET55}, default=HAIKU55,
          check=_check(**{OPUS55: 'no_access', SONNET55: 'not_subscribed', HAIKU55: 'no_quota'}))
    _, payload = route('GET', '/settings/model')
    labelled = set(_ids(payload['available_models'])) | set(_ids(payload['unavailable_models']))
    named = {payload['model_id'], payload['deployment_default'], *(s['selected'] for s in payload['surfaces']),
             *(s['default_id'] for s in payload['surfaces'])} - {None}
    assert named <= labelled


def test_a_gpt_model_the_check_fails_is_listed_apart_too(route, table, monkeypatch):
    luna = 'openai.gpt-5.6-luna'
    monkeypatch.setattr(settings_handler, 'web_search_offered', lambda: True)
    _rows(table, check=_check(**{luna: 'no_access'}))
    _, payload = route('GET', '/settings/model')
    assert _ids(payload['unavailable_web_search_models']) == [luna]


def test_the_picker_offers_allowlisted_models_only_and_an_inactive_one_is_not_selectable(route, table):
    # (8.00.00: -c customModels removed) every model the answer lists is allowlisted, and one the account cannot call
    # (its agreement not in force) is listed apart, unpickable: its save is refused in the check's words.
    _rows(table, check=_check(**{OPUS55: 'not_subscribed'}))
    _, payload = route('GET', '/settings/model')
    listed = set(_ids(payload['available_models'])) | set(_ids(payload['unavailable_models']))
    assert ('custom_models' in payload, listed <= {m['id'] for m in ALLOWED_MODELS}) == (False, True)
    assert (OPUS55 in _ids(payload['available_models']), _ids(payload['unavailable_models'])) == (False, [OPUS55])
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': OPUS55})
    assert response['statusCode'] == 400
    response, _ = route('PUT', '/settings/model', {'surface': 'chat', 'model_id': 'amazon.nova-pro-v1:0'})
    assert response['statusCode'] == 400
