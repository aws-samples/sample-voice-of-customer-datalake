"""(8.00.00, the owner's decision of 2026-12-26) ``ai_writing.autonomous_write_is_live``: an autonomous write into a
person's own memory (an engineering run's note) lands live only for a person working AI-driven; for anyone else, and
when the way of working cannot be read, it waits as ``proposed`` (never live on a guess); no person is a refusal."""
from __future__ import annotations

from typing import Any

import pytest
from botocore.exceptions import ClientError

from shared import ai_mode
from shared.ai_writing import autonomous_write_is_live
from shared.exceptions import AuthorizationError


class Rows:
    """The aggregates table's way-of-working rows, by person (``None``: the read fails)."""

    def __init__(self, modes: dict[str, str] | None) -> None:
        self.modes = modes

    def get_item(self, *, Key: dict[str, str], ConsistentRead: bool) -> dict[str, Any]:
        assert ConsistentRead is True
        if self.modes is None:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                              'GetItem')
        sub = Key['pk'].removeprefix('USERFLAGS#')
        return {'Item': {**Key, 'mode': self.modes[sub]}} if sub in self.modes else {}


@pytest.mark.parametrize(('modes', 'live'), [
    ({}, True),   # (no row: AI-driven, the default way of working)
    ({'sub-ada': ai_mode.MODE_AI_DRIVEN}, True),
    ({'sub-ada': ai_mode.MODE_AI_ASSISTED}, False),
    ({'sub-ada': ai_mode.MODE_HUMAN_DRIVEN}, False),
    (None, False),   # (unreadable: proposed, never live on a guess)
])
def test_a_note_is_live_only_for_a_person_working_ai_driven(modes: dict[str, str] | None, live: bool) -> None:
    assert ai_mode.ai_mode_key('sub-ada')['pk'] == 'USERFLAGS#sub-ada'
    assert autonomous_write_is_live(Rows(modes), 'sub-ada') is live


@pytest.mark.parametrize('subject', ['', 'agent:engineering-run-x', 'mcp:tok1'])
def test_no_person_to_evaluate_is_a_refusal(subject: str) -> None:
    with pytest.raises(AuthorizationError):
        autonomous_write_is_live(Rows({}), subject)
