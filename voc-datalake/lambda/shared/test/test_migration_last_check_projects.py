"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) digests each source as the delta digested
default's copy, on the copy steps that write more than ``copy_page``'s copies: after M2 and M3's delta pass of the
projects', their participant links' and the docshares' steps, the rows check passes with nothing changed, and a
project edited since is a stop. Against moto, on the projects' delta world (test_migrate_copy_delta_projects.py's)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_delta_projects as world
from shared.test.migrate_scripts import copies_of, loaded_script, run_copy_step
from shared.test.repo_paths import repo_root

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment

PROJECT_STEPS: Final = ('projects', 'project_links', 'docshares')
FREEZE: Final = 'frz-2026-12-15T09.00.00'
AT: Final = '2026-12-15T09:30:00+00:00'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'


@pytest.fixture(scope='module')
def check(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The last check, on the same M2 module the world's store was built from."""
    yield from loaded_script('migration_last_check', _SCRIPT, ('migration_last_check', 'migration_verify',
                                                               'migration_routes'))


def _checked(script: ModuleType, check: ModuleType, deployment: Any) -> dict[str, Any]:
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        assert run_copy_step(script, step, store, HOLDER).get('status') == 'ready'
    return check.last_check_rows(store, deployment.ws, lambda: True, at=AT,
                                 steps={step: script.COPY_STEPS[step] for step in PROJECT_STEPS})


def test_the_projects_steps_sources_match_the_deltas_records(script, check, deployment):
    answer = _checked(script, check, deployment)

    assert answer.get('status') == 'ready', answer
    assert (answer.get('summary') or {}).get('tables_checked') == 2   # voc-projects and voc-participants


def test_a_project_edited_after_the_delta_stops(script, check, deployment):
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        run_copy_step(script, step, store, HOLDER)
    source = next(row for key, row in copies_of(deployment, deployment.projects).items()
                  if key[1] == world.PRD['sk'])
    deployment.projects.put_item(Item={**{name: value for name, value in source.items()
                                          if name not in ('migrated_from', 'migrated_at')},
                                       **source['migrated_from'], 'title': 'Edited after the delta'})

    answer = check.last_check_rows(store, deployment.ws, lambda: True, at=AT,
                                   steps={step: script.COPY_STEPS[step] for step in PROJECT_STEPS})

    assert answer.get('reason') == 'last_check_differs'
