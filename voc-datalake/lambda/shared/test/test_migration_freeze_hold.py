"""``shared/migration_freeze.py``'s hold reader (7.533.00, ``held_until``): what voc-retention reads to wait while
M3's hold stands; one strongly consistent read of the freeze row, its projection LOCKSTEP with the grant; a failed
read raises; no ``held_at`` to cap it by, or an end now, holds nothing."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared.migration_freeze import FREEZE_KEY, HOLD_READ_ATTRIBUTES, held_until
from shared.test.repo_paths import repo_root

NOW = datetime(2026, 12, 7, 19, 30, tzinfo=UTC)


def _table(item: dict[str, str]) -> MagicMock:
    table = MagicMock()
    table.get_item.return_value = {'Item': item}
    return table


def test_the_hold_is_read_strongly_consistent_its_projection_only_and_lockstep_with_the_grant():
    table = _table({'holder': 'migration-m3-run555', 'held_at': '2026-12-07T19:00:00+00:00',
                    'hold_until': '2026-12-07T20:00:00+00:00'})
    assert held_until(table, NOW) == datetime(2026, 12, 7, 20, tzinfo=UTC)
    table.get_item.assert_called_once_with(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                           ProjectionExpression='pk, sk, holder, held_at, hold_until')
    grants = (repo_root() / 'lib' / 'utils' / 'workspace-resolution-grants.ts').read_text()
    names = ', '.join(f"'{name}'" for name in HOLD_READ_ATTRIBUTES)
    assert f'MIGRATION_HOLD_READ_ATTRIBUTES = [{names}] as const;' in grants


def test_a_failed_hold_read_raises_never_read_as_not_held():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'GetItem')
    with pytest.raises(ClientError):
        held_until(table, NOW)


def test_a_hold_with_no_start_holds_nothing():
    """Nothing to cap it by: never held without a bound."""
    assert held_until(_table({'holder': 'migration-m3-run555', 'hold_until': '2026-12-07T20:00:00+00:00'}), NOW) is None


def test_a_hold_ending_now_holds_nothing():
    table = _table({'holder': 'migration-m3-run555', 'held_at': '2026-12-07T18:30:00+00:00',
                    'hold_until': NOW.isoformat()})
    assert held_until(table, NOW) is None


def test_the_holds_end_is_its_hold_until_capped_at_its_start_plus_four_hours():
    """7.540.00: the one reader of hold_until (the take's wait and the alarm's check)."""
    from shared.migration_freeze import hold_end

    assert hold_end({'held_at': '2026-12-07T19:00:00+00:00', 'hold_until': '2026-12-07T20:00:00+00:00'}) == datetime(
        2026, 12, 7, 20, tzinfo=UTC)
    assert hold_end({'held_at': '2026-12-07T19:00:00+00:00', 'hold_until': '2026-12-08T19:00:00+00:00'}) == datetime(
        2026, 12, 7, 23, tzinfo=UTC)   # four hours past the start at most
    assert hold_end({'hold_until': '2026-12-07T20:00:00+00:00'}) is None   # nothing to cap it by
    assert hold_end({'held_at': '2026-12-07T19:00:00+00:00', 'hold_until': '2026-12-07T20:00:00'}) is None   # naive
