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

from shared import agents_store as store
from shared import engineering_kiro_key as kiro_key
from shared import engineering_kiro_listing as kiro_listing

REGISTRY = '/agents/engineering/registry'
OPUS, SONNET, HAIKU = 'claude-opus-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'
LISTED_AT = '2026-12-18T05:00:00+00:00'


@pytest.fixture(autouse=True)
def tables(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    with engineering_skills(monkeypatch):
        yield


def _listing(models: list[str]) -> None:
    """A stored key and its ended listing (D2b-2's rows: the lock naming the listing, the runtime's result)."""
    table, stored_at, listing_id = store.get_agents_table(), '2026-12-18T04:00:00+00:00', '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'
    table.put_item(Item={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_key.KEY_SK, 'set': True, 'last4': 'abcd',
                         'stored_at': stored_at, 'stored_by': 'alice'})
    table.put_item(Item={'pk': kiro_key.SETTINGS_PK, 'sk': kiro_listing.MODELS_SK,
                         'listing': {'id': listing_id, 'started_at': 1, 'by': 'alice', 'key_at': stored_at}})
    table.put_item(Item={'pk': kiro_listing.LISTING_PK, 'sk': listing_id, 'models': models, 'listed_at': LISTED_AT,
                         'cli_version': '3.12.0', 'unread': ''})


def _kiro(lambda_context: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    status, body = _call(lambda_context, 'GET', REGISTRY)
    assert status == 200, body
    return {card['id']: card.get('kiro') for card in body['cards']}, body


def test_with_no_listing_every_role_shows_its_defaults_and_stays_native(lambda_context: Any) -> None:
    cards, _body = _kiro(lambda_context)
    assert (cards['fixer'], cards['coach']) == ({
        'defaults': {'main': SONNET, 'backup': OPUS}, 'main': None, 'backup': None, 'not_listed': [SONNET, OPUS],
        'on_kiro': False, 'listed_at': None}, None)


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

