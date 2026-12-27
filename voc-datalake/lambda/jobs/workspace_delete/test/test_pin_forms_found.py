"""VBF-4: a workspace's hard delete finds a pin form's pins through its projects' prototype rows too, not only through
the forms partition's ``FORM#pf_…`` rows. The forms page's delete removes a pin form's row and keeps its pins, so a
pin form deleted there left ``WS#{ws}#PINS#{form}`` behind after the hard delete. A prototype row names its form
(shared/prototype_pins.py ``form_id_of``: the one it stores since 3h-S7, else ``pin_form_id`` of its document), as
voc-retention's erasure reads it (jobs/retention/pins.py)."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Final, cast

from jobs.workspace_delete import sweeps
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    project_id_of,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_project,
    seed_workspace,
)
from shared.project_keys import project_pk
from shared.prototype_pins import pin_form_id, pin_form_ids_key, pin_form_ids_pk, pins_pk
from shared.ws_repo import WorkspaceScope, ws_table

SCOPE: Final = WorkspaceScope(WS)
#: A version's own scoped form (3h-S7: stored on its prototype row), and a legacy row's (``pin_form_id`` of its
#: document, no form stored).
STORED: Final = 'pf_' + 'a' * 16
LEGACY_DOC: Final = 'doc_legacy'


def _pin(world: World, scope: WorkspaceScope | None, form: str) -> dict[str, str]:
    key = {'pk': pins_pk(form, workspace=scope), 'sk': 'PIN#pin_20261201100000000000a1b2c3'}
    world.aggregates.put_item(Item={**key, 'replies': [], 'comment': 'The button is hidden'})
    return key


def _prototype(world: World, ws: str, sort_key: str, **fields: Any) -> None:
    world.projects.put_item(Item={'pk': project_pk(project_id_of(ws), workspace=WorkspaceScope(ws)), 'sk': sort_key,
                                  'document_type': 'prototype', **fields})


def _seeded(world: World) -> dict[str, dict[str, str]]:
    """The deleted workspace's project with two prototypes whose pin forms the forms page deleted (no ``FORM#`` row
    left): one stores its form, one is a legacy row; each form's pin, and the same form ids' pins elsewhere."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    seed_project(world, WS, project_id_of(WS))
    _prototype(world, WS, 'PROTOTYPE#doc_scoped', pin_form_id=STORED)
    _prototype(world, WS, f'PROTOTYPE#{LEGACY_DOC}')
    legacy = pin_form_id(LEGACY_DOC)
    return {'stored': _pin(world, SCOPE, STORED), 'legacy': _pin(world, SCOPE, legacy),
            'other': _pin(world, WorkspaceScope(OTHER), STORED), 'deployment': _pin(world, None, legacy)}


def _there(world: World, key: dict[str, str]) -> bool:
    return 'Item' in world.aggregates.get_item(Key=key)


def test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete(world):
    """Both prototypes' pins go (the stored form's and the legacy one's), found through their rows before the
    projects go; another workspace's and the deployment's pins of the same form ids stay."""
    pins = _seeded(world)
    event = request_job(world)

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert {name: _there(world, key) for name, key in pins.items()} == {
        'stored': False, 'legacy': False, 'other': True, 'deployment': True}


def test_the_pins_listing_names_each_form_once_from_both_ways(world):
    """A live prototype's form is in the forms partition and on its prototype row: one partition, listed once; a
    registry id not shaped like a project's names no partition; another workspace's project is never read."""
    _seeded(world)
    world.aggregates.put_item(Item={'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': f'FORM#{STORED}', 'form_id': STORED})
    # A registry id not shaped like a project's (a '#' in it), whose would-be partition holds a prototype row.
    world.projects.put_item(Item={'pk': f'WS#{WS}#PROJECT_IDS', 'sk': 'bad#id'})
    world.projects.put_item(Item={'pk': f'WS#{WS}#PROJECT#bad#id', 'sk': 'PROTOTYPE#doc_bad',
                                  'pin_form_id': 'pf_' + 'c' * 16})
    seed_project(world, OTHER, project_id_of(OTHER))
    _prototype(world, OTHER, 'PROTOTYPE#doc_theirs', pin_form_id='pf_' + 'b' * 16)
    # The listing reads only these of the job's handles (the rest are the sweeps')
    ctx = cast(sweeps.Context, SimpleNamespace(scope=SCOPE, aggregates=ws_table(SCOPE, world.aggregates),
                                               projects=ws_table(SCOPE, world.projects),
                                               project_claims=world.projects))

    listed = list(sweeps.PARTITION_FAMILIES['prototype_pins'](ctx))

    assert listed == [*sorted({pins_pk(STORED, workspace=SCOPE), pins_pk(pin_form_id(LEGACY_DOC), workspace=SCOPE)}),
                      pin_form_ids_pk(workspace=SCOPE)]


#: (8.01.00, G77) A form whose row the forms page deleted and whose prototype went with its project.
ORPHAN: Final = 'pf_' + 'e' * 16


def test_a_form_only_the_registry_names_leaves_no_pins_after_the_hard_delete(world):
    """G77: the pin form registry (``WS#{ws}#PIN_FORM_IDS``, put before a form's first pin) names it, so its pins go,
    and the registry's partition after them; another workspace's registry row and pin of the same id stay."""
    pins = _seeded(world)
    for scope in (SCOPE, WorkspaceScope(OTHER)):
        world.aggregates.put_item(Item={**pin_form_ids_key(ORPHAN, workspace=scope), 'first_at': '2026-11-01'})
    orphan, theirs = _pin(world, SCOPE, ORPHAN), _pin(world, WorkspaceScope(OTHER), ORPHAN)

    assert run_to_the_end(world, request_job(world))[-1]['status'] == 'completed'

    assert (_there(world, orphan), _there(world, theirs)) == (False, True)
    assert (_there(world, pin_form_ids_key(ORPHAN, workspace=SCOPE)),
            _there(world, pin_form_ids_key(ORPHAN, workspace=WorkspaceScope(OTHER)))) == (False, True)
    assert _there(world, pins['other'])
