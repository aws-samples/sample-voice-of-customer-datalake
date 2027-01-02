"""The ``script`` fixture of M1's tests that load it whole (migrate_default.py, with its folder's modules): one copy,
imported by each by its name (test_migrate_default_held_intake.py, test_migrate_default_own_schedules.py)."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root


@pytest.fixture(scope='module', name='script')
def migrate_default_script():
    yield from loaded_script('migrate_default', repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py',
                             ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'))
