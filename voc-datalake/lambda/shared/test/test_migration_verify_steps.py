"""(7.603.00) M3's verify of default's rows on the copy steps that write more than ``copy_page``'s copies (piece 4a's
review): the projects' (registry and claim rows, a comment series' list row moved into its project's partition, the
review links and their registry), their participant links and the docshares; after M2 and M3's delta pass, default's
rows verify clean: every row a step writes with a full ``migrated_from`` is one the delta recorded, and the listing
rows are not copies. Against moto, on the projects' delta world (test_migrate_copy_delta_projects.py's)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_delta_projects as world
from shared.test.migrate_scripts import copies_of, loaded_script, run_copy_step, written
from shared.test.repo_paths import repo_root

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment

PROJECT_STEPS: Final = ('projects', 'project_links', 'docshares')
FREEZE: Final = 'frz-2026-12-15T07.00.00'
AT: Final = '2026-12-15T07:30:00+00:00'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'


@pytest.fixture(scope='module')
def verify(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The verify, on the same M2 module the world's store was built from."""
    yield from loaded_script('migration_verify', _SCRIPT, ('migration_verify', 'migration_routes'))


def _delta(script: ModuleType, deployment: Any) -> Any:
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        assert run_copy_step(script, step, store, HOLDER).get('status') == 'ready'
    return store


def test_the_projects_steps_rows_verify_clean_after_their_delta(script, verify, deployment):
    store = _delta(script, deployment)
    steps = {step: script.COPY_STEPS[step] for step in PROJECT_STEPS}
    answer = verify.verify_rows(store, deployment.ws, lambda: True, at=AT, steps=steps)
    assert answer.get('status') == 'ready', answer
    copies = [row for table in ('voc-projects', 'voc-participants', 'voc-aggregates')
              for row in copies_of(deployment, deployment.tables[table]).values()
              if set(row.get('migrated_from') or {}) == {'pk', 'sk'}]
    assert (answer.get('summary') or {}).get('rows_verified') == len(copies)


def test_a_projects_copy_changed_after_the_delta_is_named_by_its_family(script, verify, deployment):
    store = _delta(script, deployment)
    key = (f'WS#{deployment.ws}#{world.PRD["pk"]}', world.PRD['sk'])
    prd = written(copies_of(deployment, deployment.projects).get(key), key)
    deployment.projects.put_item(Item={**prd, 'title': 'Changed under the freeze'})
    steps = {step: script.COPY_STEPS[step] for step in PROJECT_STEPS}
    answer = verify.verify_rows(store, deployment.ws, lambda: True, at=AT, steps=steps)
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'rows_differ')
    assert answer.get('differences') == [{'table': 'voc-projects', 'family': 'projects', 'missing': 1, 'extra': 1}]


def test_the_projects_registry_and_claims_verify_clean_after_m2(script, verify, deployment):
    store = _delta(script, deployment)
    assert verify.verify_projects(store, deployment.ws, lambda: True) == {
        'status': 'ready', 'summary': {'projects_verified': 1}}


def _claim(deployment: Any, project: str, ws: str) -> None:
    deployment.projects.put_item(Item={'pk': f'PROJECT_ID#{project}', 'sk': 'CLAIM', 'workspace_id': ws,
                                       'claimed_at': '2026-12-15T00:00:00+00:00'})


def test_a_registry_or_claim_off_refuses_by_count_never_by_id(script, verify, deployment):
    store = _delta(script, deployment)
    ws = deployment.ws
    deployment.projects.delete_item(Key={'pk': f'PROJECT_ID#{world.P}', 'sk': 'CLAIM'})
    answer = verify.verify_projects(store, ws, lambda: True)
    assert answer == {'status': 'refused', 'reason': 'projects_differ', 'missing': 0, 'extra': 0, 'unclaimed': 1,
                      'claimed_outside': 0}
    _claim(deployment, world.P, ws)
    _claim(deployment, 'proj_stray', ws)   # a claim naming default for an id no registry holds
    assert verify.verify_projects(store, ws, lambda: True).get('claimed_outside') == 1
    deployment.projects.delete_item(Key={'pk': 'PROJECT_ID#proj_stray', 'sk': 'CLAIM'})
    deployment.projects.delete_item(Key={'pk': f'WS#{ws}#PROJECT_IDS', 'sk': world.P})
    answer = verify.verify_projects(store, ws, lambda: True)
    assert (answer.get('missing'), answer.get('claimed_outside')) == (1, 1)
    assert world.P not in str(answer)


def test_another_workspaces_claim_is_not_defaults(script, verify, deployment):
    store = _delta(script, deployment)
    _claim(deployment, 'proj_theirs', 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ')
    assert verify.verify_projects(store, deployment.ws, lambda: True).get('status') == 'ready'


def test_the_claims_walk_renews_the_hold_and_a_lost_one_stops(script, verify, deployment):
    store = _delta(script, deployment)
    assert verify.verify_projects(store, deployment.ws, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}


def test_a_hold_lost_on_a_later_page_of_the_claims_walk_stops_before_that_page(script, verify, deployment):
    store = _delta(script, deployment)
    asked: list[Any] = []

    def paged(_table: str, cursor: Any) -> tuple[list[dict[str, Any]], Any]:
        asked.append(cursor)
        return ([], {'at': 1}) if cursor is None else ([], None)

    answers = iter([True, False])
    paged_store = dataclasses.replace(store, scan_page=paged)
    assert verify.verify_projects(paged_store, deployment.ws, lambda: next(answers)) == {
        'status': 'refused', 'reason': 'lock_lost'}
    assert asked == [None]   # the second page never asked for
