"""voc-workspace-export's ``radar`` (7.614.00): the workspace's own Radar rows in
voc-radar, the partitions its delete sweeps (jobs/workspace_delete/sweeps.py ``_radar_partitions``): its settings
(``WS#{ws}#SETTINGS#radar``: config, brands, version), its scan state (``WS#{ws}#RADARSCAN``: the last scan; its lock
is operational) and every partition its owner list names (``WS#{ws}#RADAR_OWNED``: release timelines, a brand's scan
state, reviews). Never the deployment's (``SETTINGS#radar``, ``RADARSCAN``) nor another workspace's, a partition the
owner list names outside the workspace included; each row's nested maps after the secret-name check."""
from __future__ import annotations

import json
from typing import Any

import pytest

from jobs.workspace_export import entities, handler
from jobs.workspace_export.test.conftest import OTHER, WS, World, queue, seed
from jobs.workspace_export.test.test_handler import _checkpointed, _jsonl, _unzip
from jobs.workspace_export.test.test_handler import _run as _run_from
from jobs.workspace_export.test.test_memory import _run
from jobs.workspace_export.test.test_settings import carried_cursor_ends


def _radar_world(world: World) -> None:
    """WS's Radar: its config (with a nested secret-named key), brands and version, its scan's last and lock rows, a
    brand's timeline and scan state its owner list names, and one owner-list entry outside the workspace; the
    deployment's and OTHER's Radar beside it."""
    seed(world)
    ours = f'WS#{WS}'
    for item in (
        {'pk': f'{ours}#SETTINGS#radar', 'sk': 'config', 'cadence': 'weekly',
         'provider': {'name': 'search', 'api_key': 'not-for-export'}},
        {'pk': f'{ours}#SETTINGS#radar', 'sk': 'brands', 'brands': ['Acme', 'Rival']},
        {'pk': f'{ours}#SETTINGS#radar', 'sk': 'version', 'version': 3},
        {'pk': f'{ours}#RADARSCAN', 'sk': 'LAST', 'outcome': 'ok'},
        {'pk': f'{ours}#RADARSCAN', 'sk': 'LOCK', 'held_by': 'scan-1'},
        {'pk': f'{ours}#RADAR#rival#RELEASES', 'sk': '2026-12-01', 'title': 'Rival 2.0'},
        {'pk': f'{ours}#RADARSCAN#rival', 'sk': 'STATE', 'cursor': 'p2'},
        {'pk': f'{ours}#RADAR_OWNED', 'sk': f'{ours}#RADAR#rival#RELEASES'},
        {'pk': f'{ours}#RADAR_OWNED', 'sk': f'{ours}#RADARSCAN#rival'},
        {'pk': f'{ours}#RADAR_OWNED', 'sk': f'WS#{OTHER}#RADAR#theirs#RELEASES'},
        {'pk': f'WS#{OTHER}#RADAR#theirs#RELEASES', 'sk': '2026-12-02', 'title': 'Other only'},
        {'pk': f'WS#{OTHER}#SETTINGS#radar', 'sk': 'config', 'cadence': 'Other only'},
        {'pk': 'SETTINGS#radar', 'sk': 'config', 'cadence': 'Deployment only'},
        {'pk': 'RADARSCAN', 'sk': 'LAST', 'outcome': 'Deployment only'},
    ):
        world.radar.put_item(Item=item)


def _radar(world: World) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world)
    files = _unzip(world)
    return _jsonl(files, 'radar'), json.loads(files['manifest.json'])


def test_the_workspaces_own_radar_rows_are_exported_and_nothing_else(world: World) -> None:
    _radar_world(world)
    rows, manifest = _radar(world)
    ours = f'WS#{WS}'
    text = json.dumps(rows)
    assert (sorted((row['pk'], row['sk']) for row in rows),
            [only for only in ('Deployment only', 'Other only', 'not-for-export', 'scan-1') if only in text],
            manifest['entities'].get('radar', {}).get('count')) == ([
        (f'{ours}#RADAR#rival#RELEASES', '2026-12-01'), (f'{ours}#RADARSCAN', 'LAST'),
        (f'{ours}#RADARSCAN#rival', 'STATE'), (f'{ours}#SETTINGS#radar', 'brands'),
        (f'{ours}#SETTINGS#radar', 'config'), (f'{ours}#SETTINGS#radar', 'version')], [], 6)


def test_the_radar_leaves_not_exported_and_its_refusals_and_skips_are_counted(world: World) -> None:
    _radar_world(world)
    rows, manifest = _radar(world)
    config = next((row for row in rows if row['sk'] == 'config'), {})
    assert ('radar' in manifest['not_exported'], config.get('provider'),
            manifest['settings'].get('radar_partitions_outside_skipped'),
            manifest['settings']['secret_named_fields_refused']) == (False, {'name': 'search'}, 1, 1)


@pytest.mark.parametrize('cursor', [
    {'stage': 'later'},
    {'stage': 'owned', 'partition': f'WS#{OTHER}#RADAR#theirs#RELEASES'},
    {'stage': 'settings', 'partition': f'WS#{WS}#SETTINGS#radar'},
    {'stage': 'owned', 'partition': 7},
    {'stage': 'owned', 'pending': 'a name'},
    {'stage': 'owned', 'pending': [7]},
    {'stage': 'owned', 'listed': 'yes'},
], ids=['stage', 'another-workspaces-partition', 'partition-outside-owned', 'not-a-name', 'pending-not-a-list',
        'pending-not-names', 'listed-not-a-flag'])
def test_a_carried_radar_cursor_no_release_wrote_fails_the_export(world: World, cursor: dict[str, Any]) -> None:
    """Never a key outside the workspace from a carried cursor: the run fails as malformed before any read."""
    assert carried_cursor_ends(world, 'radar', cursor) == ('failed', handler.MALFORMED_RUN)


def test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it(world: World) -> None:
    _radar_world(world)
    _run_from(world, _checkpointed(world, 'objects'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['radar']['count'], manifest['not_exported'].get('radar')) == (
        0, entities.SETTINGS_NOT_RUN)


def test_the_note_says_the_reviews_hold_personal_data_and_what_an_erasure_does_to_them(world: World) -> None:
    """The commit review (voc-lead's 04:45): the Radar's scanned reviews are found on the web, with personal data as
    found; the manifest says so, and says the erasure reaches them (jobs/retention/radar_walk.py, 7.337.00), never more
    than it does: a person's erasure deletes the reviews it matches."""
    _radar_world(world)
    _rows, manifest = _radar(world)
    note = manifest['settings']['note'].lower()
    wanted = ['found on the web', 'personal data', "a person's erasure", 'deletes']
    assert [said for said in wanted if said in note] == wanted



def test_the_owner_list_is_read_a_page_of_entries_per_query_not_one(world: World, monkeypatch) -> None:
    """(7.615.00) A large workspace's Radar names many partitions: its owner list is read in pages
    (``RADAR_OWNED_PAGE`` entries a Query, keys carried in the cursor), never one Query per entry, and every entry is
    still exported or skipped as before."""
    _radar_world(world)
    for brand in range(5):
        partition = f'WS#{WS}#RADAR#brand{brand}#RELEASES'
        world.radar.put_item(Item={'pk': f'WS#{WS}#RADAR_OWNED', 'sk': partition})
        world.radar.put_item(Item={'pk': partition, 'sk': '2026-12-01', 'title': f'brand {brand}'})
    asked: list[str] = []
    real = entities.WorkspaceTable.query

    def counted(self, key_name: str, value: str, **kwargs):
        if value == f'WS#{WS}#RADAR_OWNED':
            asked.append(value)
        return real(self, key_name, value, **kwargs)

    monkeypatch.setattr(entities.WorkspaceTable, 'query', counted)
    _rows, manifest = _radar(world)
    assert (len(asked), manifest['entities']['radar']['count'],
            manifest['settings']['radar_partitions_outside_skipped']) == (1, 11, 1)



def test_an_earlier_releases_one_entry_cursor_resumes_from_where_it_stood(world: World) -> None:
    """A run handed over by the one-entry-a-Query release (``owned_start`` past the first entry, no ``pending``) reads
    the owner list's next page from there: the entries after it are exported, the one before is not read again."""
    _radar_world(world)
    ours = f'WS#{WS}'
    first = {'pk': f'{ours}#RADAR_OWNED', 'sk': f'{ours}#RADAR#rival#RELEASES'}
    _run_from(world, {**queue(world), 'run': {'generation': 0, 'phase': 'radar',
                                               'cursor': {'stage': 'owned', 'owned_start': first, 'start': None}}})
    rows = _jsonl(_unzip(world), 'radar')
    assert sorted((row['pk'], row['sk']) for row in rows) == [(f'{ours}#RADARSCAN#rival', 'STATE')]


def test_a_radar_rows_top_level_secret_named_attributes_are_left_out_and_counted(world: World) -> None:
    """The commit review of 7.614.00 (voc-lead's 12:10): a Radar row's own secret-named attributes are left out and
    counted with the nested ones (``provider.api_key``); its keys are never refused."""
    _radar_world(world)
    world.radar.put_item(Item={'pk': f'WS#{WS}#RADARSCAN', 'sk': 'LAST', 'outcome': 'ok',
                               'session_id': 'top-level-not-for-export', 'access_token': 'top-level-not-for-export'})
    rows, manifest = _radar(world)
    last = next(row for row in rows if row['sk'] == 'LAST')
    assert (sorted(last), 'top-level-not-for-export' in json.dumps(rows),
            manifest['settings']['secret_named_fields_refused']) == (['outcome', 'pk', 'sk'], False, 3)
