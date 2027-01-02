"""LOCKSTEP for M1's held intake queue (7.596.00, scripts/workspaces/migrate_default.py ``INTAKE_HOLDS_ITS_MAIL``):
under M3's own freeze M1 leaves the email intake's queue out of its count when the intake reports that release or
later, trusting that such an intake decides no email while the freeze row stands (7.595.00, ``MigrationFrozen``).
This holds the trust to the code and to what the operator reads, so the three are never carried apart and a renumber
at the carry moves them together: the release M1 names is the one docs/email-intake.md gives for the intake's freeze
hold (``MigrationFrozen``) and the one docs/multi-workspace.md tells the operator an intake must report, this checkout
is that release or later, and this checkout's intake, the freeze row standing, raises ``MigrationFrozen`` before it
reads anything else.
"""
from __future__ import annotations

import json
import re
from typing import Any
from unittest.mock import MagicMock

import pytest

from email_intake import intake
from shared.migration_freeze import FREEZE_KEY
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import doc_paragraph, repo_root

ROOT = repo_root()


@pytest.fixture(scope='module')
def m1():
    yield from loaded_script('migrate_default', ROOT / 'scripts' / 'workspaces' / 'migrate_default.py',
                             ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'))


def _release(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split('.'))


def test_the_release_m1_trusts_is_the_one_the_intake_doc_gives_for_its_freeze_hold(m1):
    paragraph = doc_paragraph('email-intake.md', "**During the migration's freeze (")
    assert '`MigrationFrozen`' in paragraph
    named = re.match(r"\*\*During the migration's freeze \((\d+\.\d+\.\d+)", paragraph)
    assert named, "docs/email-intake.md's freeze paragraph names no release"
    # the doc writes the release as a CHANGELOG heading does (8.00.00); M1's is the same release, as 8.0.0
    assert _release(named.group(1))[:2] == m1.INTAKE_HOLDS_ITS_MAIL[:2]


def test_the_operator_is_told_the_release_an_intake_must_report_for_m1_to_hold_its_queue(m1):
    paragraph = doc_paragraph('multi-workspace.md', '**The email intake under the freeze.**')
    named = re.search(r'an intake that reports (\d+\.\d+\.\d+) or later', paragraph)
    assert named, "docs/multi-workspace.md's intake paragraph names no release"
    assert _release(named.group(1)) == m1.INTAKE_HOLDS_ITS_MAIL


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
