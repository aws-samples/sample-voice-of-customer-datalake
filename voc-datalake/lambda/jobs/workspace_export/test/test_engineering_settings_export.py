"""voc-workspace-export's ``agents_workflows`` entity and the engineering agents' settings of a workspace (3g3-c,
slice c1): its hard cap's row and the setup guide's progress, each with its history, with their listed fields only;
never another workspace's or the deployment's."""
from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from engineering.settings import save_hard_cap
from jobs.workspace_export import agents, handler
from jobs.workspace_export.test.conftest import OTHER, WS, World, seed
from jobs.workspace_export.test.test_agents import _rows
from shared.agents_engineering_setup_routes import save_setup
from shared.ws_repo import WorkspaceScope, engineering_settings_pk

AT = datetime(2026, 12, 4, 15, tzinfo=UTC)


def test_the_workspaces_engineering_settings_are_exported_with_their_listed_fields_only(world: World) -> None:
    seed(world)
    for scope, name in ((WorkspaceScope(WS), 'ours'), (WorkspaceScope(OTHER), 'theirs'), (None, 'deployment')):
        save_hard_cap(world.agents, on=True, by=name, at=AT, workspace=scope)
        save_setup(world.agents, revision=0, steps={'triage': 'done'}, intro='started', by=name, at=AT,
                   workspace=scope)
    cap_pk = engineering_settings_pk(WorkspaceScope(WS), 'engineering')
    world.agents.update_item(Key={'pk': cap_pk, 'sk': 'HARD_CAP'}, UpdateExpression='SET later_field = :x',
                             ExpressionAttributeValues={':x': 'not listed'})
    rows, manifest = _rows(world)
    by_kind = sorted((row['pk'].split('#', 2)[2], row['sk'].split('#')[0]) for row in rows)
    assert by_kind == [('SETTINGS#engineering', 'HARD_CAP'), ('SETTINGS#engineering', 'LOG'),
                       ('SETTINGS#engineering_setup', 'LOG'), ('SETTINGS#engineering_setup', 'config')]
    cap = next(row for row in rows if row['sk'] == 'HARD_CAP')
    assert (cap['hard_cap'], cap['updated_by']) == (True, 'ours')
    assert set(cap) <= set(agents.HARD_CAP_FIELDS)
    setup = next(row for row in rows if row['sk'] == 'config')
    assert (setup['steps']['triage'], setup['intro'], setup['revision']) == ('done', 'started', 1)
    assert set(setup) <= set(agents.SETUP_FIELDS)
    text = json.dumps(rows, default=str)
    assert 'theirs' not in text
    assert 'deployment' not in text
    assert 'not listed' not in text
    assert manifest['entities']['agents_workflows']['count'] == 4
    assert manifest['agents']['registry_rows_skipped'] == 0


@pytest.mark.parametrize('checks', [3, 4, 5, 7])
def test_a_hand_over_anywhere_exports_each_setting_row_once(world: World, checks: int) -> None:
    """Hand-overs after any page or row (a time budget of ``checks`` looks), inside a setting's partition too."""
    seed(world)
    scope = WorkspaceScope(WS)
    save_hard_cap(world.agents, on=True, by='ours', at=AT, workspace=scope)
    save_hard_cap(world.agents, on=False, by='ours', at=AT, workspace=scope)
    save_setup(world.agents, revision=0, steps={'triage': 'done'}, intro=None, by='ours', at=AT, workspace=scope)
    rows, manifest = _rows(world, checks)
    cap, setup = engineering_settings_pk(scope, 'engineering'), engineering_settings_pk(scope, 'engineering_setup')
    assert sorted((row['pk'], row['sk'].split('#')[0]) for row in rows) == sorted([
        (cap, 'HARD_CAP'), (cap, 'LOG'), (cap, 'LOG'), (setup, 'config'), (setup, 'LOG')])
    assert manifest['entities']['agents_workflows']['count'] == 5


@pytest.mark.parametrize('cursor', [
    {'todo': ['ENGINEERING#engineering'], 'part': 2}, {'todo': ['ENGINEERING#categories'], 'part': 0},
], ids=['a-part-past-the-settings-kinds', 'another-setting'])
def test_a_malformed_carried_cursor_on_a_setting_fails_the_job_as_malformed(cursor: dict) -> None:
    with pytest.raises(ValueError, match='agents'):
        handler.RunState.from_event(_carried_in_the_agents_phase(cursor), WorkspaceScope(WS))


def test_a_setting_is_listed_by_its_name_only() -> None:
    assert agents._LISTED.fullmatch('ENGINEERING#engineering')
    assert agents._LISTED.fullmatch('ENGINEERING#engineering_setup')
    for refused in ('ENGINEERING#engineering_other', 'ENGINEERING#', 'ENGINEERING#ENGINEERING', 'ENGINEERING#categories',
                    'SETTINGS#engineering'):
        assert agents._LISTED.fullmatch(refused) is None, refused


def _carried_in_the_agents_phase(cursor: dict) -> dict:
    """A run handed over in the agents phase with ``cursor`` over its registry walk's defaults."""
    walk = {'reg': None, 'reg_done': False, 'start': None}
    return {'run': {'generation': 1, 'phase': 'agents_workflows', 'cursor': {**walk, **cursor}}}
