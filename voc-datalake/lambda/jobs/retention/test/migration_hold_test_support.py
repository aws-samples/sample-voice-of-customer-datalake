"""Test support for voc-retention's checks of M3's freeze and hold (jobs/retention/migration_hold.py ``check_freeze``,
``check_hold``; test_migration_freeze_check.py, test_migration_hold_check.py): the metric lines a check printed."""
from __future__ import annotations

import json
from typing import Any

import pytest


def emitted(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    """Every ``MigrationHoldPastMax`` metric line printed since the last read of ``capsys``, parsed."""
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()
            if line.startswith('{') and 'MigrationHoldPastMax' in line]
