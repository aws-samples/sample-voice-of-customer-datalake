"""voc-workspace-export's ``settings`` (7.614.00): the workspace's own settings
rows, each kind's partition ``WS#{ws}#SETTINGS#{kind}`` in voc-aggregates (shared/workspace_settings.py), and never a
row it reads through a fallback: not the deployment's (``SETTINGS#{kind}``), not another workspace's (default's
included). No settings row holds a credential (those are SSM parameters, ``excluded.credentials``); a row of a kind
the export does not list is not read, and a key whose name looks like a secret, at the top of a row or nested, is
left out and counted."""
from __future__ import annotations

import json
from typing import Any

import pytest

from jobs.workspace_export import entities, handler
from jobs.workspace_export.test.conftest import OTHER, WS, Budget, World, queue, seed
from jobs.workspace_export.test.test_handler import _checkpointed, _jsonl, _row, _unzip
from jobs.workspace_export.test.test_handler import _run as _run_from
from jobs.workspace_export.test.test_memory import _run

#: Default's own workspace id in this world (any workspace but WS: the export reads none of them).
DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


def _settings_world(world: World) -> None:
    """WS's own categories, brand and design system (its config and a reference); the deployment's and default's
    categories, which WS would read through a fallback; OTHER's; and a row of WS under a kind the export lists not."""
    seed(world)
    for item in (
        {'pk': f'WS#{WS}#SETTINGS#categories', 'sk': 'config', 'categories': ['Checkout', 'Delivery'],
         'updated_by': 'sub-ada'},
        {'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config', 'brand_name': 'Acme Outfitters'},
        {'pk': f'WS#{WS}#SETTINGS#design_system', 'sk': 'config', 'guidelines': 'Plain words.',
         'integrations': {'api_token': 'not-for-export', 'name': 'Board'}},
        {'pk': f'WS#{WS}#SETTINGS#design_system', 'sk': 'REF#logo', 'title': 'Logo'},
        {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': ['Deployment only']},
        {'pk': f'WS#{DEFAULT}#SETTINGS#categories', 'sk': 'config', 'categories': ['Default only']},
        {'pk': f'WS#{OTHER}#SETTINGS#categories', 'sk': 'config', 'categories': ['Other only']},
        {'pk': f'WS#{WS}#SETTINGS#unlisted_kind', 'sk': 'config', 'value': 'never read'},
    ):
        world.aggregates.put_item(Item=item)


def _settings(world: World) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world)
    files = _unzip(world)
    return _jsonl(files, 'settings'), json.loads(files['manifest.json'])


def test_the_workspaces_own_settings_are_exported_and_no_fallback_row(world: World) -> None:
    _settings_world(world)
    rows, manifest = _settings(world)
    assert sorted((row['pk'], row['sk']) for row in rows) == [
        (f'WS#{WS}#SETTINGS#brand', 'config'), (f'WS#{WS}#SETTINGS#categories', 'config'),
        (f'WS#{WS}#SETTINGS#design_system', 'REF#logo'), (f'WS#{WS}#SETTINGS#design_system', 'config')]
    categories = next(row for row in rows if row['pk'].endswith('#categories'))
    text = json.dumps(rows)
    assert (categories['categories'], categories['updated_by'], manifest['entities']['settings']['count'],
            [only for only in ('Deployment only', 'Default only', 'Other only', 'never read') if only in text]) == (
        ['Checkout', 'Delivery'], 'sub-ada', 4, [])


def test_settings_leave_the_not_per_workspace_list_and_a_secret_named_key_stays_out(world: World) -> None:
    _settings_world(world)
    rows, manifest = _settings(world)
    design = next((row for row in rows if row['pk'].endswith('#design_system') and row['sk'] == 'config'), {})
    assert ('settings' in manifest['not_per_workspace'], design.get('integrations'),
            'not-for-export' in json.dumps(rows), manifest.get('settings', {}).get('secret_named_fields_refused'),
            'settings' in manifest['excluded']) == (False, {'name': 'Board'}, False, 1, True)


def test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps() -> None:
    """One list of a workspace's settings kinds: what its delete removes, its export holds."""
    from jobs.workspace_delete.sweeps import WORKSPACE_SETTINGS_KINDS
    assert getattr(entities, 'SETTINGS_KINDS', None) == WORKSPACE_SETTINGS_KINDS


def test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_settings_are_not_in_it(world: World) -> None:
    """A checkpoint of a release before 7.614.00 already past the entities (``objects``, no ``settings_exported``)
    never writes the settings: the manifest says so, never the usual note over an empty entity."""
    _settings_world(world)
    _run_from(world, _checkpointed(world, 'objects'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['settings']['count'], manifest['settings']['note'],
            manifest['not_exported'].get('settings')) == (0, entities.SETTINGS_NOT_RUN, entities.SETTINGS_NOT_RUN)


def test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings(world: World) -> None:
    """The other side: such a checkpoint still at an entity reaches the settings, the last one, and says so."""
    _settings_world(world)
    _run_from(world, _checkpointed(world, 'prototype_pins'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['settings']['count'], manifest['settings']['note'],
            'settings' in manifest['not_exported']) == (4, entities.SETTINGS_NOTE, False)


@pytest.mark.parametrize('cursor', [{'kind': 'unlisted_kind'}, {'kind': 7}, {'kind': None}],
                         ids=['unlisted', 'number', 'none'])
def test_a_carried_settings_cursor_naming_no_listed_kind_fails_the_export(world: World, cursor: dict[str, Any]) -> None:
    """A run state no release wrote (a kind outside ``SETTINGS_KINDS``) fails as a malformed run, before any key."""
    assert carried_cursor_ends(world, 'settings', cursor) == ('failed', handler.MALFORMED_RUN)


def carried_cursor_ends(world: World, phase: str, cursor: dict[str, Any]) -> tuple[str, str]:
    """A queued export resumed at ``phase`` with ``cursor`` carried: how it ends (its status, its row's error)."""
    seed(world)
    run = {'generation': 0, 'phase': phase, 'cursor': {'start': None, **cursor}}
    return handler.handle_event({**queue(world), 'run': run}, Budget())['status'], str(_row(world).get('error'))


def test_a_settings_rows_top_level_secret_named_attributes_are_left_out_and_counted(world: World) -> None:
    """The commit review of 7.614.00 (voc-lead's 12:10): the secret-name check reads a row's own attribute names too,
    not only its nested maps; the row's keys are never refused. The nested one (``integrations.api_token``) still
    counts beside them."""
    _settings_world(world)
    world.aggregates.put_item(Item={'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config', 'brand_name': 'Acme Outfitters',
                                    'webhook_secret': 'top-level-not-for-export', 'apiKey': 'top-level-not-for-export'})
    rows, manifest = _settings(world)
    brand = next(row for row in rows if row['pk'].endswith('#brand'))
    assert (sorted(brand), 'top-level-not-for-export' in json.dumps(rows),
            manifest['settings']['secret_named_fields_refused']) == (['brand_name', 'pk', 'sk'], False, 3)


def test_a_rows_keys_are_never_refused_even_when_every_name_reads_as_a_secret(world: World,
                                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-eval2's 12:26: the keys' guard reached. With every name refused by the check, a settings row still goes
    out as its ``pk`` and ``sk``, and every other attribute it held, top-level and nested, is counted."""
    _settings_world(world)
    monkeypatch.setattr(entities, 'is_secret_name', lambda _name: True)
    rows, manifest = _settings(world)
    assert ([sorted(row) for row in rows], manifest['settings']['secret_named_fields_refused']) == (
        [['pk', 'sk']] * 4, 6)
