"""(7.603.00, piece 5c-2b; voc-lead's 16:10 of 12-15) scripts/workspaces/migration_rollback_compare.py
``rollback_rows``: the rows part of M4's rollback's comparison, two-sided. After M2's step and M3's delta pass,
against moto through the store's real wiring: what a rollback would lose refuses (default's copy changed alone, a
copy missing from default while its source stands, a copy in default no source makes, one whose source is gone), and
what an erasure, a window or the sweep did on both sides is a note (``erased_in_default``), as is an unsubscribe in
the deployment and step 5's ``deleted_at`` mark on a registry row. Nothing is written."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_delta_projects as projects_world
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    answered,
    copy_deployment,
    loaded_script,
    rows_by_key,
    run_copy_step,
)
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_rollback_compare.py'
HOLDER: Final = 'migration-m3-roll123'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
AT: Final = '2027-01-02T00:00:00+00:00'
STEPS: Final = {'participants': ('voc-participants', ('participants',))}
PERSON: Final = {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'active',
                 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-01T00:00:00+00:00'}
LIST: Final = {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS', 'gsi1sk': 'beta testers'}
#: A list whose ``ttl`` passes between the delta and the rollback (``AT``).
SWEPT: Final = {'pk': 'LIST#lst_2', 'sk': 'META', 'name': 'Old list', 'gsi1pk': 'LISTS', 'gsi1sk': 'old list',
                'ttl': int(datetime(2027, 1, 1, tzinfo=UTC).timestamp())}
ROWS: Final = [PERSON, LIST, SWEPT]


@pytest.fixture(scope='module')
def rollback() -> Iterator[ModuleType]:
    yield from loaded_script('migration_rollback_compare', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_rollback_compare', 'migration_last_check',
                              'migration_verify', 'migration_routes', 'migration_people', 'migration_quiet'))


@pytest.fixture
def world(rollback) -> Iterator[SimpleNamespace]:
    """M2's participants step, then the delta pass's (the records the rollback compares against)."""
    m2 = rollback.m2
    for found in copy_deployment(m2, (), tables={'voc-participants': [dict(row) for row in ROWS]}):
        assert run_copy_step(m2, 'participants', found.store, HOLDER).get('status') == 'ready'
        delta = dataclasses.replace(found.store, delta=FREEZE)
        assert run_copy_step(m2, 'participants', delta, HOLDER).get('status') == 'ready'
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'])


def _rows(rollback: ModuleType, world: Any, renew: Any = lambda: True) -> dict[str, Any]:
    return rollback.rollback_rows(world.store, world.ws, renew, at=AT, steps=STEPS)


def _copy_key(world: Any, source: dict[str, Any]) -> dict[str, str]:
    return {'pk': f'WS#{world.ws}#{source["pk"]}', 'sk': source['sk']}


def _set_both(world: Any, source: dict[str, Any], **fields: Any) -> None:
    """The deployment's row and default's copy changed alike (an erasure's de-identification reaches both)."""
    for key in ({'pk': source['pk'], 'sk': source['sk']}, _copy_key(world, source)):
        row = world.participants.get_item(Key=key, ConsistentRead=True)['Item']
        world.participants.put_item(Item={**row, **fields})


def _differs(answer: dict[str, Any]) -> list[tuple[str, str]]:
    return [(entry['family'], entry['kind']) for entry in answer.get('differences') or ()]


def test_with_nothing_changed_the_rows_compare_alike_and_nothing_is_written(rollback, world):
    before = rows_by_key(world.participants)

    assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1}}
    assert rows_by_key(world.participants) == before


def test_an_erasure_on_both_sides_is_a_note_never_a_refusal(rollback, world):
    _set_both(world, PERSON, email='erased@example.invalid')

    answer = _rows(rollback, world)

    assert answer == {'status': 'ready', 'summary': {'tables_compared': 1},
                      'erased_in_default': {'matched_in_default': {'participants': 1}}}


def test_a_copy_gone_from_both_sides_is_a_note(rollback, world):
    for key in ({'pk': LIST['pk'], 'sk': LIST['sk']}, _copy_key(world, LIST)):
        world.participants.delete_item(Key=key)

    assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1},
                                      'erased_in_default': {'gone_both_sides': {'participants': 1}}}


def test_an_unsubscribe_in_the_deployment_is_a_note(rollback, world):
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})

    assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1},
                                      'erased_in_default': {'unsubscribed_in_deployment': {'participants': 1}}}


@pytest.mark.parametrize(('change', 'kind'), [
    ('default-changed-alone', 'changed'),
    ('deployment-changed-alone', 'changed'),
    ('missing-from-default', 'removed_in_default'),
    ('extra-in-default', 'new_in_default'),
    ('source-gone', 'gone_in_deployment'),
    ('new-in-deployment', 'new_in_deployment'),
    ('unsubscribe-over-a-write-in-default', 'changed'),
])
def test_what_a_rollback_would_lose_refuses_by_family_and_kind(rollback, world, change, kind):
    copy = world.participants.get_item(Key=_copy_key(world, LIST), ConsistentRead=True)['Item']
    {'default-changed-alone': lambda: world.participants.put_item(Item={**copy, 'name': 'Renamed in default'}),
     'deployment-changed-alone': lambda: world.participants.put_item(Item={**LIST, 'name': 'Renamed by hand'}),
     'missing-from-default': lambda: world.participants.delete_item(Key=_copy_key(world, LIST)),
     'extra-in-default': lambda: world.participants.put_item(Item={
         **copy, 'pk': f'WS#{world.ws}#LIST#lst_9', 'migrated_from': {'pk': 'LIST#lst_9', 'sk': 'META'}}),
     'source-gone': lambda: world.participants.delete_item(Key={'pk': LIST['pk'], 'sk': LIST['sk']}),
     'new-in-deployment': lambda: world.participants.put_item(Item={**LIST, 'pk': 'LIST#lst_7'}),
     'unsubscribe-over-a-write-in-default': lambda: _unsubscribed_over_a_write(world),
     }[change]()
    before = rows_by_key(world.participants)

    answer = _rows(rollback, world)

    assert (answer.get('status'), answer.get('reason'), _differs(answer)) == (
        'refused', 'rollback_rows_differ', [('participants', kind)])
    assert rows_by_key(world.participants) == before


def _unsubscribed_over_a_write(world: Any) -> None:
    """Default's copy of the person written in default (its status alone), then the person unsubscribed in the
    deployment: only unsubscribe's fields differ between the two, yet default's write would be lost."""
    person = world.participants.get_item(Key=_copy_key(world, PERSON), ConsistentRead=True)['Item']
    world.participants.put_item(Item={**person, 'status': 'paused'})
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})


def test_a_copy_past_its_ttl_gone_from_default_is_the_sweeps(rollback, world):
    world.participants.delete_item(Key=_copy_key(world, SWEPT))

    assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1}}


LATER: Final = int(datetime(2028, 1, 1, tzinfo=UTC).timestamp())


@pytest.mark.parametrize('side', ['default-live-source-expired', 'default-expired-source-live'])
def test_a_ttl_past_on_one_side_only_is_a_change(rollback, world, side):
    """Their ttl differ: a write on one side (default's live copy of an expired row would be lost, and the other way
    a row the deployment serves on that default would let expire)."""
    key = _copy_key(world, SWEPT) if side == 'default-live-source-expired' else {'pk': SWEPT['pk'], 'sk': SWEPT['sk']}
    row = world.participants.get_item(Key=key, ConsistentRead=True)['Item']
    world.participants.put_item(Item={**row, 'ttl': LATER})

    answer = _rows(rollback, world)

    assert (answer.get('reason'), _differs(answer)) == ('rollback_rows_differ', [('participants', 'changed')])


def test_a_second_unsubscribe_after_step_7s_carry_is_a_note(rollback, world):
    """Step 7 carried the first unsubscribe (its record names the delta's copy); the person clicked again since."""
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})
    carried = rollback.last_check.last_check_rows(world.store, world.ws, lambda: True, at=AT, steps=STEPS)
    assert [entry.get('kind') for entry in carried.get('carried') or ()] == ['unsubscribe']
    world.participants.update_item(Key={'pk': PERSON['pk'], 'sk': PERSON['sk']}, UpdateExpression='SET updated_at = :u',
                                   ExpressionAttributeValues={':u': '2026-12-08T11:00:00+00:00'})

    assert _rows(rollback, world) == {'status': 'ready', 'summary': {'tables_compared': 1},
                                      'erased_in_default': {'unsubscribed_in_deployment': {'participants': 1}}}


def test_a_carried_copy_written_in_default_since_refuses_a_further_unsubscribe(rollback, world):
    """Step 7's carry record names the copy it put; one default changed since is no carry: a write in default."""
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00'})
    carried = rollback.last_check.last_check_rows(world.store, world.ws, lambda: True, at=AT, steps=STEPS)
    assert [entry.get('kind') for entry in carried.get('carried') or ()] == ['unsubscribe']
    person = world.participants.get_item(Key=_copy_key(world, PERSON), ConsistentRead=True)['Item']
    world.participants.put_item(Item={**person, 'status': 'paused'})
    world.participants.update_item(Key={'pk': PERSON['pk'], 'sk': PERSON['sk']}, UpdateExpression='SET updated_at = :u',
                                   ExpressionAttributeValues={':u': '2026-12-08T11:00:00+00:00'})

    answer = _rows(rollback, world)

    assert (answer.get('reason'), _differs(answer)) == ('rollback_rows_differ', [('participants', 'changed')])


def test_two_copies_in_default_naming_one_source_refuse(rollback, world):
    copy = world.participants.get_item(Key=_copy_key(world, LIST), ConsistentRead=True)['Item']
    world.participants.put_item(Item={**copy, 'pk': f'WS#{world.ws}#LIST#lst_copy'})   # its migrated_from kept

    answer = _rows(rollback, world)

    assert (answer.get('reason'), _differs(answer)) == ('rollback_rows_differ', [('participants', 'new_in_default')])


def test_a_row_the_rules_refuse_stops_by_the_rollbacks_own_name(rollback, world, monkeypatch):
    def refused(*_args: Any) -> Any:
        raise rollback.copier.ItemRefused('participants', 'person_malformed')

    monkeypatch.setattr(rollback.m2, 'copies_on_page', refused)

    assert answered(lambda: _rows(rollback, world), rollback.m2.REFUSALS, 'a refused row') == {
        'status': 'refused', 'reason': 'rollback_row_refused', 'table': 'voc-participants', 'family': 'participants',
        'refused': 'person_malformed'}


def test_a_lost_hold_stops_lock_lost(rollback, world):
    renewals = iter([True])

    assert _rows(rollback, world, lambda: next(renewals, False)) == {'status': 'refused', 'reason': 'lock_lost'}


def test_outside_a_delta_pass_the_rows_refuse(rollback, world):
    store = dataclasses.replace(world.store, delta='')

    assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {
        'status': 'refused', 'reason': 'delta_only'}


# ── the projects' steps: their copies beyond copy_page's, and step 5's mark (B) ──────────

script = projects_world.script   # the world's fixtures, borrowed
deployment = projects_world.deployment
PROJECT_STEPS: Final = ('projects', 'project_links', 'docshares')


@pytest.fixture(scope='module')
def projects_rollback(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    yield from loaded_script('migration_rollback_compare', _SCRIPT,
                             ('migration_rollback_compare', 'migration_last_check', 'migration_verify',
                              'migration_routes'))


def _projects(script: ModuleType, projects_rollback: ModuleType, deployment: Any) -> dict[str, Any]:
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        assert run_copy_step(script, step, store, projects_world.HOLDER).get('status') == 'ready'
    return projects_rollback.rollback_rows(store, deployment.ws, lambda: True, at=AT,
                                           steps={step: script.COPY_STEPS[step] for step in PROJECT_STEPS})


def test_the_projects_steps_copies_compare_alike(script, projects_rollback, deployment):
    answer = _projects(script, projects_rollback, deployment)

    assert (answer.get('status'), (answer.get('summary') or {}).get('tables_compared')) == ('ready', 2), answer


def test_step_5s_deleted_at_mark_on_a_registry_row_is_a_note(script, projects_rollback, deployment):
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        run_copy_step(script, step, store, projects_world.HOLDER)
    registry = [row for (pk, _sk), row in rows_by_key(deployment.projects).items()
                if pk == f'WS#{deployment.ws}#PROJECT_IDS']
    assert registry
    marked = {**registry[0], 'deleted_at': '2026-12-08T09:30:00+00:00'}
    deployment.projects.put_item(Item=marked)
    steps = {step: script.COPY_STEPS[step] for step in PROJECT_STEPS}
    unrecorded = projects_rollback.rollback_rows(store, deployment.ws, lambda: True, at=AT, steps=steps)
    _record_mark(projects_rollback, store, deployment, marked)   # as step 5's deleted-projects route records it

    answer = projects_rollback.rollback_rows(store, deployment.ws, lambda: True, at=AT, steps=steps)

    assert (answer.get('status'), answer.get('erased_in_default')) == ('ready', {'deleted_marked': {'projects': 1}})
    assert _differs(unrecorded) == [('projects', 'changed')]   # a mark step 5 never recorded is a write in default


def _record_mark(rollback: ModuleType, store: Any, deployment: Any, marked: dict[str, Any]) -> None:
    """Step 5's deleted-projects record of ``marked`` (migration_routes.py ``serving_record``, its closing record)."""
    routes, key = rollback.routes, store.migration_key(deployment.ws, False)
    for record in (routes.serving_record(deployment.ws, 'deleted-projects', 0, [marked], key,
                                         routes.REGISTRY_ROUTING_FIELDS),
                   routes.closing_record(deployment.ws, 'deleted-projects', pages=1, done=True)):
        deployment.workspaces.put_item(Item=record)


def test_a_deleted_at_on_any_other_row_is_a_change(script, projects_rollback, deployment):
    """Step 5 marks only default's project registry rows: the same attribute anywhere else is a write in default."""
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    for step in PROJECT_STEPS:
        run_copy_step(script, step, store, projects_world.HOLDER)
    other = [row for (pk, _sk), row in rows_by_key(deployment.projects).items()
             if pk.startswith(f'WS#{deployment.ws}#PROJECT#') and 'migrated_from' in row]
    assert other
    deployment.projects.put_item(Item={**other[0], 'deleted_at': '2026-12-08T09:30:00+00:00'})

    answer = projects_rollback.rollback_rows(store, deployment.ws, lambda: True, at=AT,
                                             steps={step: script.COPY_STEPS[step] for step in PROJECT_STEPS})

    assert (answer.get('reason'), _differs(answer)) == ('rollback_rows_differ', [('projects', 'changed')])


def test_the_hold_is_renewed_before_the_deployments_pages_too(rollback, world):
    """The source walk's page is the last renewal of a passing run: a hold lost there stops the rows."""
    calls: list[bool] = []
    assert _rows(rollback, world, lambda: calls.append(True) or True).get('status') == 'ready'
    assert len(calls) == 4   # one before each page read here: the records', default's and the deployment's
    renewals = iter([True] * (len(calls) - 1) + [False])

    assert _rows(rollback, world, lambda: next(renewals, False)) == {'status': 'refused', 'reason': 'lock_lost'}
