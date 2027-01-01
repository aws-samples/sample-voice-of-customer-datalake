"""voc-workspace-export's ``agents_workflows`` entity and the engineering agents' settings of a workspace (3g3-c,
slice c1): its hard cap's row and the setup guide's progress, each with its history, with their listed fields only;
never another workspace's or the deployment's. The history since 8.00.00 (stream A3) is in each setting's audit
partition, ``WS#{ws}#AUDIT#engineering#settings#…``; the rows written before it in the setting's own, both exported."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from engineering.settings import save_hard_cap, save_role_model
from jobs.workspace_export import agents, handler
from jobs.workspace_export.test.conftest import OTHER, WS, World, seed
from jobs.workspace_export.test.test_agents import _rows
from shared.agents_engineering_setup_routes import save_setup
from shared.ws_repo import WorkspaceScope, engineering_settings_history_pk, engineering_settings_pk

AT = datetime(2026, 12, 4, 15, tzinfo=UTC)


def test_the_workspaces_engineering_settings_are_exported_with_their_listed_fields_only(world: World) -> None:
    seed(world)
    for scope, name in ((WorkspaceScope(WS), 'ours'), (WorkspaceScope(OTHER), 'theirs'), (None, 'deployment')):
        save_hard_cap(world.agents, on=True, by=name, by_sub='sub-admin', at=AT, workspace=scope)
        save_setup(world.agents, revision=0, steps={'triage': 'done'}, intro='started', by=name, by_sub='sub-admin', at=AT,
                   workspace=scope)
    cap_pk = engineering_settings_pk(WorkspaceScope(WS), 'engineering')
    world.agents.update_item(Key={'pk': cap_pk, 'sk': 'HARD_CAP'}, UpdateExpression='SET later_field = :x',
                             ExpressionAttributeValues={':x': 'not listed'})
    rows, manifest = _rows(world)
    by_kind = sorted((row['pk'].split('#', 2)[2], row['sk'].split('#')[0]) for row in rows)
    assert by_kind == [('AUDIT#engineering#settings#engineering', 'LOG'),
                       ('AUDIT#engineering#settings#engineering_setup', 'LOG'), ('SETTINGS#engineering', 'HARD_CAP'),
                       ('SETTINGS#engineering_setup', 'config')]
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
    save_hard_cap(world.agents, on=True, by='ours', by_sub='sub-admin', at=AT, workspace=scope)
    save_hard_cap(world.agents, on=False, by='ours', by_sub='sub-admin', at=AT, workspace=scope)
    save_setup(world.agents, revision=0, steps={'triage': 'done'}, intro=None, by='ours', by_sub='sub-admin', at=AT,
               workspace=scope)
    rows, manifest = _rows(world, checks)
    cap, setup = engineering_settings_pk(scope, 'engineering'), engineering_settings_pk(scope, 'engineering_setup')
    cap_log = engineering_settings_history_pk(scope, 'engineering')
    setup_log = engineering_settings_history_pk(scope, 'engineering_setup')
    assert sorted((row['pk'], row['sk'].split('#')[0]) for row in rows) == sorted([
        (cap, 'HARD_CAP'), (cap_log, 'LOG'), (cap_log, 'LOG'), (setup, 'config'), (setup_log, 'LOG')])
    assert manifest['entities']['agents_workflows']['count'] == 5


def test_the_history_written_before_the_audit_partition_and_since_are_both_exported(world: World) -> None:
    """(8.00.00, stream A3) A setting's history rows written before the release stay in its partition and are
    exported as before; a save's since is in its audit partition, exported too, with the listed fields only."""
    seed(world)
    scope = WorkspaceScope(WS)
    save_hard_cap(world.agents, on=True, by='ours', by_sub='sub-admin', at=AT, workspace=scope)
    old_pk = engineering_settings_pk(scope, 'engineering')
    world.agents.put_item(Item={'pk': old_pk, 'sk': 'LOG#2026-11-01T09:00:00+00:00#0a0b0c0d', 'hard_cap': False,
                                'by': 'earlier', 'at': '2026-11-01T09:00:00+00:00', 'later_field': 'not listed'})
    rows, _manifest = _rows(world)
    logs = sorted((row['pk'], row['by']) for row in rows if row['sk'].startswith('LOG#'))
    # (R3A) the rows since name who by their sub alone
    assert logs == sorted([(old_pk, 'earlier'), (engineering_settings_history_pk(scope, 'engineering'), 'sub-admin')])
    assert all(set(row) <= set(agents.SETTINGS_LOG_FIELDS) for row in rows if row['sk'].startswith('LOG#'))


def test_the_workspaces_kiro_key_rows_are_never_exported(world: World) -> None:
    """8.00.00 (W5b): a workspace's Kiro key keeps its state, lock and audit in its own engineering settings partition
    (shared/engineering_settings_view.py); the export takes that partition's hard cap and history only, so not one of
    them, nor the key's last four, leaves (entities.py NOT_EXPORTED ``engineering_kiro_key``)."""
    from shared import engineering_kiro_key as kiro_key
    from shared.engineering_scope import use_scope

    seed(world)
    save_hard_cap(world.agents, on=True, by='ours', by_sub='sub-admin', at=AT, workspace=WorkspaceScope(WS))
    with use_scope(WS):
        kiro_key.store_key(ssm=MagicMock(name='ssm'), table=world.agents, name=f'/voc/engineering-kiro/ws/{WS}/api-key',
                           kms_key='alias/aws/ssm', key='ksk_' + 'q' * 40, by='ours', by_sub='sub-admin', at=AT)
        listing = kiro_key.listing.begin(world.agents, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BC', by='ours', now=1,
                                         key_at=AT.isoformat())
    rows, _manifest = _rows(world)
    assert sorted(row['sk'].split('#')[0] for row in rows) == ['HARD_CAP', 'LOG']
    text = json.dumps(rows, default=str)
    assert 'qqqq' not in text
    assert listing.id not in text
    assert 'kiro' not in text.lower()


def test_the_roles_models_and_the_fable_switch_are_exported_for_the_catalogs_roles_only(world: World) -> None:
    """(8.00.00, W7d) A workspace's ``ROLE_MODELS`` (each catalog role's ``model:``, ``at:``, ``by:``) and its
    ``JUDGEMENT_FABLE`` row are in its export, with the role model's history; an attribute of another name, another
    workspace's and the deployment's are not."""
    seed(world)
    for scope, name in ((WorkspaceScope(WS), 'ours'), (WorkspaceScope(OTHER), 'theirs'), (None, 'deployment')):
        save_role_model(world.agents, role='hunter', choice='opus', by=name, by_sub='sub-admin', at=AT, workspace=scope)
        pk = engineering_settings_pk(scope, 'engineering') if scope else 'SETTINGS#engineering'
        world.agents.put_item(Item={'pk': pk, 'sk': 'JUDGEMENT_FABLE', 'on': True, 'by': name, 'at': AT.isoformat()})
    cap_pk = engineering_settings_pk(WorkspaceScope(WS), 'engineering')
    world.agents.update_item(Key={'pk': cap_pk, 'sk': 'ROLE_MODELS'}, UpdateExpression='SET #g = :g, later = :g',
                             ExpressionAttributeNames={'#g': 'model:ghost-role'}, ExpressionAttributeValues={':g': 'x'})
    rows, _manifest = _rows(world)
    models = next(row for row in rows if row['sk'] == 'ROLE_MODELS')
    fable = next(row for row in rows if row['sk'] == 'JUDGEMENT_FABLE')
    assert ({name for name in models if name not in ('pk', 'sk')}, models['model:hunter']) == (
        {'model:hunter', 'at:hunter', 'by:hunter'}, 'opus')
    assert ((fable['on'], fable['by']), [row['role_model'] for row in rows if 'role_model' in row]) == (
        (True, 'ours'), [{'role': 'hunter', 'model': 'opus'}])
    text = json.dumps(rows, default=str)
    assert [word for word in ('theirs', 'deployment', 'ghost-role', 'later') if word in text] == []


@pytest.mark.parametrize('cursor', [
    {'todo': ['ENGINEERING#engineering'], 'part': 5}, {'todo': ['ENGINEERING#categories'], 'part': 0},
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
