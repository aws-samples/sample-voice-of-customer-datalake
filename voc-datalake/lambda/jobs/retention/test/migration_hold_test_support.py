"""Test support for voc-retention's checks of M3's freeze and hold (jobs/retention/migration_hold.py ``check_freeze``,
``check_hold``; test_migration_freeze_check.py, test_migration_hold_check.py): M3's freeze row, and the metric lines a
check printed."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from shared.migration_freeze import FREEZE_KEY

#: The cut-over run holding the freeze, and the checks' clock.
M3 = 'migration-m3-run555'
NOW = datetime.now(UTC)


def put_freeze(aws: dict[str, Any], frozen_for: timedelta, **fields: str) -> None:
    """M3's freeze row, held by ``M3`` since ``frozen_for`` before ``NOW``, with ``fields`` (each over the above)."""
    aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': M3, 'frozen_at': (NOW - frozen_for).isoformat(),
                                     **fields})


def emitted(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    """Every ``MigrationHoldPastMax`` metric line printed since the last read of ``capsys``, parsed."""
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()
            if line.startswith('{') and 'MigrationHoldPastMax' in line]
