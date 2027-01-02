"""(7.615.00, slices D2a and D2c's read; the models note's section 6, voc-lead's 04:55) Each role's card in the Registry
says its Kiro main and backup: its card's defaults and, under this key's stored listing (``KIRO_MODELS``), the main and
backup that listing has (engineering/kiro_models.py ``pick``), the defaults it does not list and when it was listed.
With no listing, nothing is listed and every role stays native. (The note that the names are unverified comes with the
Registry's Kiro card, slice D2c.)"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from agents_handler_fixtures import call as _call
from engineering_skills_fixtures import engineering_skills
from kiro_listing_fixtures import LISTED_AT
from kiro_listing_fixtures import stored_listing as _listing

from shared import agents_store as store
from shared import engineering_kiro_key as kiro_key
from shared.engineering_settings_rows import setting_partition

REGISTRY = '/agents/engineering/registry'
OPUS, SONNET, HAIKU = 'claude-opus-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _kiro(lambda_context: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    status, body = _call(lambda_context, 'GET', REGISTRY)
    assert status == 200, body
    return {card['id']: card.get('kiro') for card in body['cards']}, body


def test_with_no_listing_every_role_shows_its_defaults_and_stays_native(lambda_context: Any) -> None:
    cards, _body = _kiro(lambda_context)
    assert (cards['fixer'], cards['coach']) == ({
        'defaults': {'main': SONNET, 'backup': OPUS}, 'main': None, 'backup': None, 'not_listed': [SONNET, OPUS],
        'on_kiro': False, 'listed_at': None, 'key_set': False, 'fable': None, 'fable_models': []}, None)


def test_each_roles_kiro_says_whether_a_key_is_stored_and_listed(lambda_context: Any) -> None:
    """(7.616.00, O6 of the 12-18 end-to-end pass) The card's line needs to tell no key from a key not listed yet from a
    listing without the role's models: ``key_set`` beside ``listed_at``."""
    none = _kiro(lambda_context)[0]['fixer'] or {}
    store.get_agents_table().put_item(Item={'pk': setting_partition('engineering', None), 'sk': kiro_key.KEY_SK, 'set': True,
                                           'last4': 'abcd', 'stored_at': '2026-12-18T04:00:00+00:00'})
    unlisted = _kiro(lambda_context)[0]['fixer'] or {}
    _listing(['gpt-5.6-sol'])
    listed = _kiro(lambda_context)[0]['fixer'] or {}
    assert [(kiro.get('key_set'), kiro.get('listed_at'), kiro.get('on_kiro')) for kiro in (none, unlisted, listed)] == [
        (False, None, False), (True, None, False), (True, LISTED_AT, False)]


def test_under_a_listing_each_role_runs_the_first_of_its_two_it_has_and_flags_the_others(lambda_context: Any) -> None:
    _listing([OPUS, HAIKU, 'gpt-5.6-sol'])
    cards, _body = _kiro(lambda_context)
    shown = {role: tuple((cards[role] or {}).get(name) for name in ('main', 'backup', 'not_listed', 'on_kiro'))
             for role in ('fixer', 'hunter', 'mapper')}
    assert (shown, (cards['fixer'] or {}).get('listed_at')) == ({
        'fixer': (OPUS, None, [SONNET], True), 'hunter': (OPUS, None, [SONNET], True),
        'mapper': (HAIKU, None, [SONNET], True)}, LISTED_AT)


def test_a_roles_own_card_says_the_same(lambda_context: Any) -> None:
    _listing([SONNET, OPUS])
    status, body = _call(lambda_context, 'GET', f'{REGISTRY}/fixer')
    kiro = body['card'].get('kiro') or {}
    assert (status, kiro.get('main'), kiro.get('backup')) == (200, SONNET, OPUS)

