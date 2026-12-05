"""A workspace's inbox address is off while the inbox is not deployed (E1's commit review, with E2): with no inbound
domain there is no address to answer, so the settings never read it as on, and a caps-only save never asks for one
(``_address_on``, the one rule of the page and the save)."""
from __future__ import annotations

from typing import Final
from unittest.mock import MagicMock

import pytest

import settings_handler
from shared import email_intake_settings as inbox

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ON: Final = {inbox.ADDRESS_ENABLED: True}


def _claims_named(ws: str) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'EMAIL_INBOX#acme', 'sk': 'META', 'workspace_id': ws}}
    return table


def test_the_address_is_on_when_deployed_with_its_row_and_claim(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'INBOUND_EMAIL_DOMAIN', 'inbox.example.com')
    assert settings_handler._address_on(_claims_named(WS), ON, 'acme', WS) is True


def test_the_address_is_off_without_the_inbox_even_with_its_row_and_claim(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'INBOUND_EMAIL_DOMAIN', '')
    table = _claims_named(WS)
    assert settings_handler._address_on(table, ON, 'acme', WS) is False
    table.get_item.assert_not_called()
