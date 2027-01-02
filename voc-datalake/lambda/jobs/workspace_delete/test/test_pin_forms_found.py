"""VBF-4: a workspace's hard delete finds a pin form's pins through its projects' prototype rows too, not only through
the forms partition's ``FORM#pf_…`` rows. The forms page's delete removes a pin form's row and keeps its pins, so a
pin form deleted there left ``WS#{ws}#PINS#{form}`` behind after the hard delete. A prototype row names its form
(shared/prototype_pins.py ``form_id_of``: the one it stores since 3h-S7, else ``pin_form_id`` of its document), as
voc-retention's erasure reads it (jobs/retention/pins.py)."""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Final, cast
from unittest.mock import patch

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
from shared import workspace_deletes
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

    listed, _steps = _listing(_context(world))

    assert listed == [*sorted({pins_pk(STORED, workspace=SCOPE), pins_pk(pin_form_id(LEGACY_DOC), workspace=SCOPE)}),
                      pin_form_ids_pk(workspace=SCOPE)]


#: (8.00.00, G77) A form whose row the forms page deleted and whose prototype went with its project.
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


# ── G112 (8.00.00): the listing is paged, one Query a step, and hands over like any other sweep ─────────────────────

#: Projects past one registry page and one forms page at the patched ``PAGE`` of 2 (``_seed_many``).
MANY: Final = 5


def _context(world: World) -> sweeps.Context:
    """The listing reads only these of the job's handles (the rest are the sweeps')."""
    return cast(sweeps.Context, SimpleNamespace(scope=SCOPE, aggregates=ws_table(SCOPE, world.aggregates),
                                                projects=ws_table(SCOPE, world.projects),
                                                project_claims=world.projects))


def _pin_sweep() -> sweeps.Sweep:
    return next(sweep for sweep in sweeps.SWEEPS if sweep.name == sweeps.PIN_FAMILY)


def _listing(ctx: sweeps.Context) -> tuple[list[str], int]:
    """The pins entry's listing stages, one step at a time, each cursor stored and read back as a hand-over stores it
    on the job row (JSON), until its rows stage: the pin partitions it listed, and how many steps it took."""
    cursor, steps = None, 0
    while True:
        batch = _pin_sweep().pages(ctx, cursor)
        steps += 1
        assert batch.rows == []  # a listing step deletes nothing
        cursor = json.loads(json.dumps(batch.following))
        if cursor is None or 'stage' not in cursor:
            return sorted(sweeps.inventory(ctx, sweeps.PIN_FAMILY)), steps


def _form(n: int) -> str:
    return f'pf_{n:016x}'


def _seed_many(world: World) -> list[dict[str, str]]:
    """``MANY`` more projects of the deleted workspace, each with a prototype storing its own pin form, three forms
    in the forms partition too; each form's pin. The pins' keys."""
    pins = []
    for n in range(MANY):
        project_id = f'proj_many{n}'
        seed_project(world, WS, project_id)
        world.projects.put_item(Item={'pk': project_pk(project_id, workspace=SCOPE), 'sk': f'PROTOTYPE#doc_m{n}',
                                      'document_type': 'prototype', 'pin_form_id': _form(n + 1)})
        if n < 3:
            world.aggregates.put_item(Item={'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': f'FORM#{_form(n + 1)}',
                                            'form_id': _form(n + 1)})
        pins.append(_pin(world, SCOPE, _form(n + 1)))
    return pins


def test_the_listing_reads_one_page_a_step_and_resumes_from_its_stored_cursor(world):
    """With pages of 2, the forms partition (3 forms) and the registry (6 projects) each take several steps, and
    each project's prototype rows one more: every step is one Query, its cursor survives the job row's JSON, and
    every pin partition is listed once (the old listing read them all in one step that could not hand over)."""
    _seeded(world)
    _seed_many(world)
    calls = {'n': 0}
    ctx = _context(world)
    # (The listing's voc-projects view is the workspace layer's, which cannot be patched: its table's Query is.)
    real = world.projects.query

    def counted(*args: Any, **kwargs: Any) -> Any:
        calls['n'] += 1
        return real(*args, **kwargs)

    with patch.object(sweeps, 'PAGE', 2), patch.object(world.projects, 'query', counted):
        listed, steps = _listing(ctx)

    expected = {pins_pk(STORED, workspace=SCOPE), pins_pk(pin_form_id(LEGACY_DOC), workspace=SCOPE),
                *(pins_pk(_form(n + 1), workspace=SCOPE) for n in range(MANY)),
                # (8.00.00, G77) and the pin form registry's own partition, last
                pin_form_ids_pk(workspace=SCOPE)}
    assert listed == sorted(expected)
    # At least: 2 forms pages, 3 registry pages (6 ids), one prototype page for each of the 6 projects.
    assert steps >= 2 + 3 + 6
    # At most one Query of voc-projects a step: never the whole registry in one.
    assert calls['n'] <= steps


def test_the_pins_of_a_listing_larger_than_one_step_go_across_hand_overs(world):
    """The whole job, pages of 2, an invocation's time running low every few pages: it hands over inside the pins
    listing (a checkpoint in its ``prototypes`` stage) and still deletes every pin, the other workspace's and the
    deployment's kept."""
    pins = _seeded(world)
    many = _seed_many(world)
    stages: list[object] = []
    real = workspace_deletes.record_progress

    def recorded(workspaces: Any, ws: str, generation: int, fields: Any) -> bool:
        checkpoint = fields.get('checkpoint') or {}
        if checkpoint.get('phase') == sweeps.PIN_FAMILY:
            stages.append((checkpoint.get('cursor') or {}).get('stage'))
        return real(workspaces, ws, generation, fields)

    event = request_job(world)
    with patch.object(sweeps, 'PAGE', 2), patch.object(workspace_deletes, 'record_progress', recorded):
        outcomes = run_to_the_end(world, event, budget=4, limit=600)

    assert outcomes[-1]['status'] == 'completed'
    assert 'prototypes' in stages
    assert [_there(world, key) for key in many] == [False] * MANY
    assert {name: _there(world, key) for name, key in pins.items()} == {
        'stored': False, 'legacy': False, 'other': True, 'deployment': True}
