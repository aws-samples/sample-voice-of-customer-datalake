"""(7.603.00, precondition (c)) The voice relay's live calls are the deployment's work: migration_quiet.py
``voice_sessions_live`` reads the live set the starts keep (shared/voice_sessions.py ``LIVE_KEY``), and quiescence
names them."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from types import ModuleType
from typing import Any

import pytest

from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
NOW = datetime(2026, 12, 14, 22, 0, tzinfo=UTC)
EPOCH = int(NOW.timestamp())


@pytest.fixture
def quiet() -> Iterator[ModuleType]:
    loaded = 'migration_quiet' in sys.modules
    module = load_module_from_path('migration_quiet', _SCRIPT)
    try:
        yield module
    finally:
        if not loaded:
            sys.modules.pop('migration_quiet', None)


class _Aggregates:
    def __init__(self, item: dict[str, Any] | None) -> None:
        self.item, self.asked = item, []

    def get_item(self, **kwargs: Any) -> dict[str, Any]:
        self.asked.append(kwargs)
        return {} if self.item is None else {'Item': self.item}


def _live(live: object) -> _Aggregates:
    return _Aggregates({'pk': 'VOICEUSE#LIVE', 'sk': 'LIVE', 'live': live, 'version': Decimal(3)})


def test_a_call_still_live_counts_and_one_whose_stream_expired_does_not(quiet: ModuleType) -> None:
    aggregates = _live({'s1': Decimal(EPOCH + 600), 's0': Decimal(EPOCH - 1), 's2': Decimal(EPOCH)})
    assert quiet.voice_sessions_live(aggregates, NOW) == 1
    assert aggregates.asked == [{'Key': {'pk': 'VOICEUSE#LIVE', 'sk': 'LIVE'}, 'ConsistentRead': True}]


def test_no_live_set_or_an_empty_one_is_quiet(quiet: ModuleType) -> None:
    assert quiet.voice_sessions_live(_Aggregates(None), NOW) == 0
    assert quiet.voice_sessions_live(_live({}), NOW) == 0


def test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read(quiet: ModuleType) -> None:
    assert quiet.voice_sessions_live(_live({'s1': 'soon', 's2': True}), NOW) == 2
    assert quiet.voice_sessions_live(_live(['s1']), NOW) is None


def test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read(quiet: ModuleType) -> None:
    counts = dict.fromkeys(quiet.WORK, 0)
    assert quiet.work_verdict({**counts, 'voice_sessions': 1}) == (False, 'running: voice_sessions: 1')
    assert quiet.work_verdict({**counts, 'voice_sessions': None}) == (False, 'not read: voice_sessions')
    assert not quiet.is_quiet({}, {**counts, 'voice_sessions': 1})
    assert quiet.is_quiet({}, counts)

