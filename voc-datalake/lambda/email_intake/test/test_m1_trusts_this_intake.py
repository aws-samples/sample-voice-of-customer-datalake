"""LOCKSTEP for M1's held intake queue (7.596.00, scripts/workspaces/migrate_default.py ``INTAKE_HOLDS_ITS_MAIL``):
under M3's own freeze M1 leaves the email intake's queue out of its count when the intake reports that release or
later, trusting that such an intake decides no email while the freeze row stands (7.595.00, ``MigrationFrozen``).
This holds the trust to the code, so the two are never carried apart and a renumber at the carry moves both: the
release M1 names is the one whose CHANGELOG section brought ``MigrationFrozen``, this checkout is that release or
later, and this checkout's intake, the freeze row standing, raises ``MigrationFrozen`` before it reads anything else.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from email_intake import intake
from shared.migration_freeze import FREEZE_KEY
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

ROOT = repo_root()


@pytest.fixture(scope='module')
def m1():
    yield from loaded_script('migrate_default', ROOT / 'scripts' / 'workspaces' / 'migrate_default.py',
                             ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'))


def _release(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split('.'))


def test_the_release_m1_trusts_is_the_one_that_brought_the_intakes_freeze_hold(m1):
    changelog = (ROOT.parent / 'CHANGELOG.md').read_text(encoding='utf-8')
    sections = re.split(r'^## \[(\d+\.\d+\.\d+)\][^\n]*$', changelog, flags=re.M)
    bringing = [_release(version) for version, body in zip(sections[1::2], sections[2::2], strict=True)
                if '`MigrationFrozen`' in body]
    assert bringing, 'no CHANGELOG section names MigrationFrozen'
    # the oldest section naming it brought it; M1's release is that section's, as 7.595.00 renumbers at the carry
    assert min(bringing)[:2] == m1.INTAKE_HOLDS_ITS_MAIL[:2]


def test_this_checkout_is_a_release_m1_trusts(m1):
    version = json.loads((ROOT / 'package.json').read_text(encoding='utf-8'))['version']
    assert _release(version) >= m1.INTAKE_HOLDS_ITS_MAIL


def test_while_the_freeze_row_stands_this_intake_raises_migration_frozen_before_any_other_read(ctx):
    reads: list[dict[str, str]] = []

    def get_item(**kwargs: Any) -> dict:
        reads.append(kwargs['Key'])
        return {'Item': dict(FREEZE_KEY)} if kwargs['Key'] == FREEZE_KEY else {}

    workspaces = MagicMock()
    workspaces.get_item.side_effect = get_item
    with pytest.raises(intake.MigrationFrozen):
        intake.deployment_context(ctx.__class__(**{**ctx.__dict__, 'workspaces': workspaces}))
    assert reads == [FREEZE_KEY]
