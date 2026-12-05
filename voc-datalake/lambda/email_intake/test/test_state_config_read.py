"""A workspace inbox's settings row is read once per state (E2's commit review, with E3): ``address_on`` and ``caps``
share one read, so a workspace recipient costs one GetItem of its settings row, not two."""
from __future__ import annotations

from unittest.mock import patch

from email_intake.state import IntakeState
from email_intake.test.conftest import DAY, WS_A
from shared import email_intake_settings as inbox
from shared.ws_repo import WorkspaceScope


def test_address_on_and_caps_read_the_settings_row_once(aws):
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: True, 'daily_cap': 7,
                                     'sender_daily_cap': 3, 'daily_model_calls': 9})
    state = IntakeState(aws['watermarks'], aws['aggregates'], day=DAY, workspace=WorkspaceScope(WS_A))
    with patch.object(state._aggregates, 'get', wraps=state._aggregates.get) as get:
        assert state.address_on() is True
        assert state.caps()['daily_cap'] == 7
        assert state.address_on() is True
    assert get.call_count == 1


def test_a_missing_row_reads_the_defaults_and_off_once(aws):
    state = IntakeState(aws['watermarks'], aws['aggregates'], day=DAY, workspace=WorkspaceScope(WS_A))
    with patch.object(state._aggregates, 'get', wraps=state._aggregates.get) as get:
        assert state.address_on() is False
        assert state.caps() == inbox.caps_from_row(None)
    assert get.call_count == 1
