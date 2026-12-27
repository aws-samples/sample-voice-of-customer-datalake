"""voc-workspace-export's ``participants`` (8.00.00, jobs/workspace_export/participants.py): before, a workspace's
participant lists, people, address guards, engagement settings and boards' audience were not in its export
(``not_exported.participants``). Now its engagement settings and boards' audience (``WS#{ws}#SETTINGS``), then every
person, list and ask its index (``WS#{ws}#PARTICIPANTS``) names go out, each row kind with only the fields it lists:
never an address guard or a token's row (hashes of a person's values), a lower-cased address, a token hash or an
ask's sender address; never another workspace's or the deployment's rows."""
from __future__ import annotations

import json
from typing import Any

import pytest

from jobs.workspace_export import entities, handler, participants
from jobs.workspace_export.test.conftest import EXPORT_ID, OTHER, WS, World, seed
from jobs.workspace_export.test.test_handler import _checkpointed, _jsonl, _unzip
from jobs.workspace_export.test.test_handler import _run as _run_from
from jobs.workspace_export.test.test_memory import _run
from jobs.workspace_export.test.test_settings import carried_cursor_ends

OURS = f'WS#{WS}'
GUARD_HASH = 'a' * 64
TOKEN_HASH = 'b' * 64
SENDER = 'sender@example.com'


def _participants_world(world: World) -> None:
    """WS's settings, index, one person (with their guard and mirrors), one list and one ask; OTHER's person and the
    deployment's beside them."""
    seed(world)
    for item in (
        {'pk': f'{OURS}#SETTINGS', 'sk': 'engagement', 'company_domains': ['example.com'],
         'allow_external_people': False, 'daily_send_cap': 100, 'sender_name': 'Acme research',
         'updated_at': '2026-11-01T00:00:00', 'updated_by': 'sub-ada'},
        {'pk': f'{OURS}#SETTINGS', 'sk': 'board_audience', 'company': True, 'anyone': False, 'domains': [],
         'emails': ['vic@example.org'], 'updated_at': '2026-11-01T00:00:00'},
        {'pk': f'{OURS}#SETTINGS', 'sk': 'a_later_kind', 'value': 'never exported'},
        *({'pk': f'{OURS}#PARTICIPANTS', 'sk': sk} for sk in (
            'PERSON#per_1', f'EMAIL#{GUARD_HASH}', 'LIST#lst_1', 'ASK#ask_1', f'TOKEN#{TOKEN_HASH}', 'BOGUS')),
        {'pk': f'{OURS}#PERSON#per_1', 'sk': 'META', 'person_id': 'per_1', 'email': 'Ada@Example.com',
         'email_lc': 'ada@example.com', 'name': 'Ada', 'tags': ['beta'], 'status': 'active', 'origin': 'manual',
         'list_ids': {'lst_1'}, 'token_hashes': {TOKEN_HASH}, 'unsub_token_hash': TOKEN_HASH, 'project_ids': {'p1'},
         'gsi1pk': f'{OURS}#PEOPLE', 'gsi1sk': 'ada@example.com', 'created_by': 'sub-ada'},
        {'pk': f'{OURS}#PERSON#per_1', 'sk': 'LIST#lst_1', 'list_id': 'lst_1', 'added_at': '2026-11-02T00:00:00'},
        {'pk': f'{OURS}#PERSON#per_1', 'sk': 'ASK#ask_1', 'ask_id': 'ask_1', 'added_at': '2026-11-03T00:00:00'},
        {'pk': f'{OURS}#EMAIL#{GUARD_HASH}', 'sk': 'PERSON', 'person_id': 'per_1'},
        {'pk': f'{OURS}#LIST#lst_1', 'sk': 'META', 'list_id': 'lst_1', 'name': 'Beta testers', 'kind': 'beta',
         'member_count': 1, 'project_ids': {'p1'}, 'gsi1pk': f'{OURS}#LISTS', 'gsi1sk': 'beta testers'},
        {'pk': f'{OURS}#LIST#lst_1', 'sk': 'MEMBER#per_1', 'person_id': 'per_1', 'added_by': 'sub-ada'},
        {'pk': f'{OURS}#ASK#ask_1', 'sk': 'META', 'ask_id': 'ask_1', 'subject': 'Tell us', 'message': 'Please',
         'status': 'sent', 'counts': {'recipients': 1, 'sent': 1}, 'created_by_email': SENDER,
         'api_base': 'https://api.example.com', 'cap_sender': 'sub-vic', 'cancelled_by': 'sub-vic'},
        {'pk': f'{OURS}#ASK#ask_1', 'sk': 'RCPT#per_1', 'person_id': 'per_1', 'status': 'sent',
         'response_token_hash': TOKEN_HASH, 'sent_at': '2026-11-03T01:00:00'},
        {'pk': f'WS#{OTHER}#PARTICIPANTS', 'sk': 'PERSON#per_x'},
        {'pk': f'WS#{OTHER}#PERSON#per_x', 'sk': 'META', 'person_id': 'per_x', 'email': 'other-only@example.com'},
        {'pk': 'PERSON#per_d', 'sk': 'META', 'person_id': 'per_d', 'email': 'deployment-only@example.com'},
    ):
        world.participants.put_item(Item=item)


def _exported(world: World, checks: int | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world, checks)
    files = _unzip(world)
    return _jsonl(files, 'participants'), json.loads(files['manifest.json'])


def test_the_workspaces_participants_are_exported_row_by_row_kind(world: World) -> None:
    _participants_world(world)
    rows, manifest = _exported(world)
    assert sorted((row['pk'], row['sk']) for row in rows) == sorted([
        (f'{OURS}#SETTINGS', 'engagement'), (f'{OURS}#SETTINGS', 'board_audience'),
        (f'{OURS}#PERSON#per_1', 'META'), (f'{OURS}#PERSON#per_1', 'LIST#lst_1'),
        (f'{OURS}#PERSON#per_1', 'ASK#ask_1'), (f'{OURS}#LIST#lst_1', 'META'), (f'{OURS}#LIST#lst_1', 'MEMBER#per_1'),
        (f'{OURS}#ASK#ask_1', 'META'), (f'{OURS}#ASK#ask_1', 'RCPT#per_1')])
    person = next(row for row in rows if row['sk'] == 'META' and row['pk'].endswith('#PERSON#per_1'))
    assert (person['email'], person['name'], person['list_ids'], manifest['entities']['participants']['count']) == (
        'Ada@Example.com', 'Ada', ['lst_1'], 9)


def test_no_guard_token_hash_sender_or_derived_field_is_exported(world: World) -> None:
    _participants_world(world)
    rows, _manifest = _exported(world)
    left_out = set().union(*participants.LEFT_OUT.values())
    text = json.dumps(rows)
    assert ([name for row in rows for name in row if name in left_out],
            [value for value in (GUARD_HASH, TOKEN_HASH, SENDER, 'never exported') if value in text]) == ([], [])


def test_nothing_of_another_workspace_or_the_deployment_is_read(world: World) -> None:
    _participants_world(world)
    rows, _manifest = _exported(world)
    text = json.dumps(rows)
    assert ([value for value in ('other-only@example.com', 'deployment-only@example.com', OTHER) if value in text],
            all(row['pk'].startswith(f'{OURS}#') for row in rows)) == ([], True)


def test_the_manifest_counts_what_it_skipped_and_no_longer_lists_participants_as_not_exported(world: World) -> None:
    _participants_world(world)
    _rows, manifest = _exported(world)
    assert (manifest['participants']['rows_skipped'], manifest['participants']['index_rows_skipped'],
            manifest['participants']['note'], 'participants' in manifest['not_exported']) == (
        1, 1, entities.PARTICIPANTS_NOTE, False)


@pytest.mark.parametrize('checks', [3, 4, 5, 7])
def test_a_hand_over_mid_entity_exports_and_counts_nothing_twice(world: World, monkeypatch: pytest.MonkeyPatch,
                                                                 checks: int) -> None:
    _participants_world(world)
    monkeypatch.setattr(participants, 'INDEX_PAGE', 1)
    one_shot, one_manifest = _exported(world)
    world.s3.objects.clear()
    world.aggregates.delete_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID})
    resumed, resumed_manifest = _exported(world, checks)
    assert (sorted(json.dumps(row, sort_keys=True) for row in resumed), resumed_manifest['participants']) == (
        sorted(json.dumps(row, sort_keys=True) for row in one_shot), one_manifest['participants'])


@pytest.mark.parametrize('cursor', [{'stage': 'elsewhere'}, {'stage': 'index', 'todo': [f'EMAIL#{GUARD_HASH}']},
                                    {'stage': 'index', 'todo': ['TOKEN#x']}, {'stage': 'index', 'todo': 'PERSON#p'},
                                    {'stage': 'index', 'reg': 'not a key'}],
                         ids=['stage', 'guard', 'token', 'not-a-list', 'reg'])
def test_a_carried_cursor_naming_no_read_partition_fails_the_export(world: World, cursor: dict[str, Any]) -> None:
    """A run state no release wrote (an address guard or a token to read, an unknown stage) fails as a malformed run,
    before any key is sent."""
    assert carried_cursor_ends(world, 'participants', cursor) == ('failed', handler.MALFORMED_RUN)


def test_a_run_resumed_past_the_entities_by_an_earlier_release_says_participants_are_not_in_it(world: World) -> None:
    _participants_world(world)
    _run_from(world, _checkpointed(world, 'objects'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['participants']['count'], manifest['participants']['note'],
            manifest['not_exported'].get('participants')) == (0, entities.ENGAGEMENT_NOT_RUN,
                                                              entities.ENGAGEMENT_NOT_RUN)


def test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_them(world: World) -> None:
    _participants_world(world)
    _run_from(world, _checkpointed(world, 'radar'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert (manifest['entities']['participants']['count'], 'participants' in manifest['not_exported']) == (9, False)


def test_the_participants_and_the_board_come_after_every_earlier_entity() -> None:
    """Appended after the Radar, so a checkpoint of an earlier release never shifts onto them."""
    names = entities.ENTITIES
    assert names.index('participants') > names.index('radar')
    assert names.index('prioritization') > names.index('radar')
