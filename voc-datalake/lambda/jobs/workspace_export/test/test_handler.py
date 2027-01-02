"""voc-workspace-export (jobs/workspace_export/handler.py): one workspace's data as JSONL files and a manifest in one
streaming ZIP64, resumed across invocations, every read in the workspace's own partitions and every object under its
exports; the job row, the lock, the generation claim, the deleting check and the notice."""
from __future__ import annotations

import io
import json
import zipfile
from datetime import UTC, datetime, timedelta
from typing import Any, Final
from unittest.mock import patch

import pytest
import time_machine
from botocore.exceptions import ClientError

from jobs.workspace_export import entities, handler
from jobs.workspace_export import projects as export_projects
from jobs.workspace_export.entities import FEEDBACK_START_UNKNOWN
from jobs.workspace_export.test.conftest import (
    CREATED,
    EXPORT_ID,
    FEEDBACK_DAYS,
    FEEDBACK_PER_DAY,
    OTHER,
    WS,
    Budget,
    World,
    day,
    queue,
    seed,
    seed_memory,
)
from shared import enrichment_pending, export_jobs
from shared.project_keys import project_pk, project_registry_key
from shared.prototype_pins import pin_form_id, pin_form_ids_key
from shared.ws_repo import WorkspaceScope

ZIP_KEY = f'ws/{WS}/exports/{EXPORT_ID}/workspace-export.zip'
SCOPE = WorkspaceScope(WS)
FEEDBACK_COUNT = FEEDBACK_DAYS * FEEDBACK_PER_DAY


def _row(world: World, export_id: str = EXPORT_ID) -> dict[str, Any]:
    return world.aggregates.get_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': export_id})['Item']


def _lock(world: World) -> dict[str, Any]:
    return world.aggregates.get_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': 'LOCK'})['Item']


def _run(world: World, event: dict[str, Any], checks: int | None = None, limit: int = 100) -> list[dict[str, Any]]:
    """Every invocation of one export: the first with ``event``, each next with the payload its predecessor
    invoked, each with its own budget of ``checks``."""
    results = []
    for _ in range(limit):
        world.invoke.reset_mock()
        result = handler.handle_event(event, Budget(checks))
        results.append(result)
        if result['status'] != 'continued':
            return results
        [(function_name, event)] = [call.args for call in world.invoke.call_args_list]
        assert function_name == 'voc-workspace-export'
    raise AssertionError('the export did not end')


def _handed_over(world: World) -> dict[str, Any]:
    """A seeded export's first invocation, with time for six checks, which hands over: the event it hands over."""
    seed(world)
    assert handler.handle_event(queue(world), Budget(6))['status'] == 'continued'
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    return following


def _unzip(world: World) -> dict[str, bytes]:
    body, tagging = world.s3.objects[ZIP_KEY]
    assert tagging == 'voc-export=true'
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        assert archive.testzip() is None, 'every CRC checks'
        return {info.filename: archive.read(info) for info in archive.infolist()}


def _jsonl(files: dict[str, bytes], entity: str) -> list[dict[str, Any]]:
    names = sorted(name for name in files if name.startswith(f'{entity}/'))
    return [json.loads(line) for name in names for line in files[name].decode().splitlines()]


#: The calls that only read the workspace's own objects (objects.py): its listing and its object reads.
_OBJECT_READS = ('list_objects_v2', 'get_object')


def _assert_only_this_workspaces_exports(world: World) -> None:
    """Every write under this export's folder, tagged; every read of the workspace's own objects under ``ws/{WS}/``
    (the listing's prefix exactly), never another workspace's."""
    calls = world.s3.calls
    assert calls
    for method, key in calls:
        if method == 'list_objects_v2' or (method == 'get_object' and not key.startswith(f'ws/{WS}/exports/')):
            assert key.startswith(f'ws/{WS}/')
        else:
            assert key.startswith(f'ws/{WS}/exports/{EXPORT_ID}/'), (method, key)
    assert all(tagging == 'voc-export=true' for key, (_body, tagging) in world.s3.objects.items()
               if key.startswith(f'ws/{WS}/exports/'))


def test_a_one_invocation_export_holds_every_entity_and_its_manifest(world):
    seed(world)
    [result] = _run(world, queue(world))
    assert result == {'status': 'completed', 'export_id': EXPORT_ID}
    files = _unzip(world)
    feedback = _jsonl(files, 'feedback')
    assert len(feedback) == FEEDBACK_COUNT
    assert {row['workspace_marker'] for row in feedback} == {WS}
    assert (feedback[0]['sentiment_score'], feedback[0]['tags']) == (0.25, ['checkout', 'mobile'])
    assert [row['sk'] for row in _jsonl(files, 'plugin_configs')] == ['webscraper']
    # Every list a save replaced, with who saved and who replaced it; never another workspace's.
    [history] = _jsonl(files, 'plugin_config_history')
    assert (history['pk'], history['configs'], history['updated_by'], history['superseded_by_sub']) == (
        f'WS#{WS}#PLUGIN_CONFIG#HISTORY', '[]', 'sub-ada', 'sub-ada')
    assert json.loads(files['manifest.json'])['entities']['plugin_config_history']['count'] == 1
    assert [row['form_id'] for row in _jsonl(files, 'feedback_forms')] == ['ff_1']
    # The forms' tagged test responses, from their own partition beside the forms one (7.55.00's AI review).
    assert [row['response_id'] for row in _jsonl(files, 'feedback_form_tests')] == ['r1']
    # Each run's detail row (its errors too), the summary where the detail is gone.
    runs = _jsonl(files, 'import_runs')
    assert [(run['run_id'], run.get('errors')) for run in runs] == [('run1', ['row 3: empty']), ('run2', None)]
    # The erasure job without its value hash; its lock row is not a job.
    [erasure] = _jsonl(files, 'erasure_jobs')
    assert erasure['sk'] == 'er_0123456789ab'
    assert 'value_hash' not in erasure
    assert [row['sk'] for row in _jsonl(files, 'workspace')] == ['META']
    assert [row['sk'] for row in _jsonl(files, 'members')] == ['MEMBER#sub-ada', 'MEMBER#sub-vic']
    assert [row['kind'] for row in _jsonl(files, 'audit')] == ['workspace_created', 'member_added']
    manifest = json.loads(files['manifest.json'])
    assert manifest['workspace'] == {'id': WS, 'name': 'Acme Outfitters', 'slug': 'acme'}
    assert manifest['entities']['feedback'] == {'files': ['feedback/feedback-0001.jsonl'], 'count': FEEDBACK_COUNT}
    assert manifest['entities']['members']['count'] == 2
    assert manifest['counts_check'] | {'note': None} == {
        'feedback': FEEDBACK_COUNT, 'daily_total': FEEDBACK_COUNT, 'matches': True, 'note': None}
    assert 'raw_objects' not in manifest
    assert (manifest['objects']['count'], manifest['objects']['bytes'], manifest['objects']['not_included']) == (
        0, 0, [])
    assert 'older versions' in manifest['objects']['versions']
    assert 'credentials' in manifest['excluded']
    # The projects are exported since 7.39.00, the agents and workflows since 7.80.00 and the settings since
    # 7.614.00 (none here): nothing is left to a later phase.
    assert manifest['not_per_workspace'] == {}
    assert manifest['entities']['settings'] == {'files': [], 'count': 0}
    assert manifest['entities']['agents_workflows'] == {'files': [], 'count': 0}
    assert manifest['entities']['projects_documents'] == {'files': [], 'count': 0}
    assert set(manifest['not_exported']) >= {'metrics', 'runs', 'logs', 'watermarks', 'idempotency', 'user_rows',
                                             'enrichment_pending'}
    # (8.00.00, the owner's decision) The pending enrichment registry is operational: listed, never exported.
    assert enrichment_pending.REGISTRY_PARTITION in manifest['not_exported']['enrichment_pending']
    # The members' conversations are theirs: counted, never exported (7.24.00), so excluded by design, never "not per
    # workspace". The company memory is exported since 7.22.00, so memory is in neither list.
    assert 'conversations' in manifest['excluded']
    assert 'conversations' not in manifest['not_exported']
    assert manifest['conversations'] | {'note': None} == {'counted': True, 'people': 0, 'note': None}
    assert {'memory', 'conversations'}.isdisjoint(manifest['not_per_workspace'])
    assert 'memory' not in manifest['not_exported']
    _assert_only_this_workspaces_exports(world)


#: A running erasure's re-key secret (32 bytes, hex), on its 7.535.00 job row: its first claim seeds the erasure's
#: ``REKEY#`` row with it (runs.py ``take_rekey_key``), so the test knows the secret both rows hold.
RUNNING_SECRET: Final = 'a5' * 32


def test_a_running_erasures_secret_is_never_exported_from_its_rekey_row_or_its_job_row(world):
    """7.538.00 moved an erasure's re-key secret to a ``REKEY#<erasure_id>`` row beside its jobs, held while the job
    runs. With it anyone could tie the +1s that job re-keyed together, so the export holds neither that row (the
    ``er_`` prefix never reads it) nor a job row's own ``rekey_key``: the running job is exported without it."""
    from jobs.retention import runs
    from shared.retention import REKEY_KEY_FIELD

    seed(world)
    job_id = 'er_0123456789ac'
    world.aggregates.put_item(Item={'pk': f'WS#{WS}#JOB#erasure', 'sk': job_id, 'job_id': job_id, 'field': 'author',
                                    'status': 'running', REKEY_KEY_FIELD: RUNNING_SECRET})
    job = world.aggregates.get_item(Key={'pk': f'WS#{WS}#JOB#erasure', 'sk': job_id})['Item']
    assert runs.take_rekey_key(world.aggregates, SCOPE, job, CREATED) == RUNNING_SECRET
    rekey_row = world.aggregates.get_item(Key={'pk': f'WS#{WS}#JOB#erasure', 'sk': f'{runs.REKEY_ROW_PREFIX}{job_id}'})
    assert rekey_row['Item'][REKEY_KEY_FIELD] == RUNNING_SECRET

    [result] = _run(world, queue(world))

    assert result['status'] == 'completed'
    files = _unzip(world)
    erasures = _jsonl(files, 'erasure_jobs')
    assert [row['sk'] for row in erasures] == ['er_0123456789ab', job_id]
    assert REKEY_KEY_FIELD not in erasures[1]
    assert erasures[1][runs.REKEY_TAKEN] is True
    for name, body in files.items():
        assert RUNNING_SECRET.encode() not in body, name
        assert runs.REKEY_ROW_PREFIX.encode() not in body, name


#: The workspace's pin forms, in sort order: three pins, none, one; and a hand-made id only shaped like one's start.
PIN_FORMS: Final = ('pf_00000000000000a1', 'pf_00000000000000a5', 'pf_00000000000000b2', 'pf_hand_made')
#: A reply as the export writes it: the AI's, with its kind, model metadata and approver.
AI_REPLY: Final = {'id': 'r1', 'by': 'ai', 'name': 'AI', 'text': 'Not done: needs data.', 'at': '2026-11-02T10:00:00Z',
                   'kind': 'ai', 'llm_metadata': {'model': 'm'}, 'approved_by': {'sub': 'sub-ada', 'kind': 'user'}}


def _pin(form_id: str, pin: str) -> dict[str, Any]:
    """A stored pin with every field the pin routes write (its keys, the write-once id sets, who moved it), and one
    no release lists; its replies a member's and the AI's, each with a field no release lists."""
    return {'pk': f'WS#{WS}#PINS#{form_id}', 'sk': f'PIN#{pin}', 'pin_id': pin, 'form_id': form_id,
            'project_id': 'proj_1', 'document_id': 'doc_1', 'status': 'addressed', 'flagged': False,
            'created_at': '2026-11-01T10:00:00Z', 'updated_at': '2026-11-02T10:00:00Z', 'comment': f'{pin} text',
            'anchor': {'selector': '#pay', 'route': '/checkout'}, 'user_agent': 'Browser/1', 'console': ['err'],
            'screening': [], 'addressed_by': 'rev_2', 'status_by': 'sub-ada', 'reply_ids': {'r1'},
            'mark_ids': {'m1'}, 'later_field': 'unlisted',
            'replies': [{'by': 'sub-ada', 'name': 'ada', 'text': 'Thanks', 'at': '2026-11-01T11:00:00Z',
                         'later_field': 'unlisted'}, {**AI_REPLY, 'later_field': 'unlisted'}]}


def _seed_pins(world: World) -> None:
    """The workspace's pin forms (``FORM#pf_…`` rows in its forms partition, 3h-S7, ``PIN_FORMS``): three pins on the
    first, none on the second, one on the third, one on the hand-made id; a row not a pin in the first's partition;
    and pins of the same form id in another workspace's and in the deployment's partitions."""
    prefix = f'WS#{WS}#'
    for form_id in PIN_FORMS:
        world.aggregates.put_item(Item={'pk': f'{prefix}FEEDBACK_FORM', 'sk': f'FORM#{form_id}', 'form_id': form_id,
                                        'form_type': 'prototype_pin', 'enabled': True})
    for form_id, pin in ((PIN_FORMS[0], 'pin_1'), (PIN_FORMS[0], 'pin_2'), (PIN_FORMS[0], 'pin_3'),
                         (PIN_FORMS[2], 'pin_4'), (PIN_FORMS[3], 'pin_hand')):
        world.aggregates.put_item(Item=_pin(form_id, pin))
    world.aggregates.put_item(Item={'pk': f'{prefix}PINS#{PIN_FORMS[0]}', 'sk': 'TALLY', 'pin_id': 'not_a_pin'})
    for pk in (f'WS#{OTHER}#PINS#pf_00000000000000a1', 'PINS#pf_00000000000000a1'):
        world.aggregates.put_item(Item={'pk': pk, 'sk': 'PIN#pin_x', 'pin_id': 'pin_x', 'comment': 'not ours'})


def test_a_workspaces_prototype_pins_are_exported_and_never_another_scopes(world):
    """3h-S7: each of the workspace's pin forms' pins (``WS#{ws}#PINS#{form}``), replies included, in prototype_pins,
    each with only the fields it lists (``PIN_FIELDS``, a reply's ``PIN_REPLY_FIELDS``); a form with no pins passed
    over, a hand-made id and a row not a pin left out; the pin forms themselves stay in feedback_forms; no pin of
    another workspace or of the deployment."""
    seed(world)
    _seed_pins(world)
    _run(world, queue(world))
    files = _unzip(world)
    pins = _jsonl(files, 'prototype_pins')
    assert [(row['form_id'], row['pin_id']) for row in pins] == [
        (PIN_FORMS[0], 'pin_1'), (PIN_FORMS[0], 'pin_2'), (PIN_FORMS[0], 'pin_3'), (PIN_FORMS[2], 'pin_4')]
    listed = set(_pin(PIN_FORMS[0], 'pin_1')) - {'pk', 'sk', 'reply_ids', 'mark_ids', 'status_by', 'later_field'}
    assert set(pins[0]) == listed == set(entities.PIN_FIELDS)
    assert pins[0]['replies'] == [{'by': 'sub-ada', 'name': 'ada', 'text': 'Thanks', 'at': '2026-11-01T11:00:00Z'},
                                  AI_REPLY]
    assert sorted(row['form_id'] for row in _jsonl(files, 'feedback_forms')) == ['ff_1', *PIN_FORMS]
    manifest = json.loads(files['manifest.json'])
    assert manifest['entities']['prototype_pins']['count'] == 4
    assert manifest['prototype_pins']['note'] == entities.PINS_NOTE
    assert 'pin_fields' in manifest['excluded']


def _handed_pins_cursors(world: World) -> list[dict[str, Any]]:
    """The export run to its end with three clock checks an invocation: the prototype_pins cursors it handed
    over."""
    handed: list[dict[str, Any]] = []
    real_invoke = world.invoke.side_effect

    def keep(function_name: str, payload: dict[str, Any]) -> Any:
        handed.append(payload)
        return real_invoke(function_name, payload) if real_invoke else None

    world.invoke.side_effect = keep
    results = _run(world, queue(world), checks=3, limit=300)
    assert results[-1]['status'] == 'completed', results[-1]
    return [payload['run']['cursor'] for payload in handed if payload['run'].get('phase') == 'prototype_pins']


def test_a_workspaces_prototype_pins_resume_across_invocations(world):
    """Three clock checks an invocation, so hand-overs fall inside a form's pins and between forms: their cursor (the
    form reached, where the forms' walk resumes and the pin after the last) resumes exactly, no pin twice and none
    lost, and the count is the rows'."""
    seed(world)
    _seed_pins(world)
    cursors = _handed_pins_cursors(world)
    # A hand-over inside a form's pins (after the second), and one between forms (past the form with no pins).
    assert any(cursor.get('form') and cursor.get('start') for cursor in cursors), cursors
    assert any(cursor.get('form') is None and cursor.get('forms_start') for cursor in cursors), cursors
    files = _unzip(world)
    pins = _jsonl(files, 'prototype_pins')
    assert [row['pin_id'] for row in pins] == ['pin_1', 'pin_2', 'pin_3', 'pin_4']
    assert json.loads(files['manifest.json'])['entities']['prototype_pins']['count'] == 4


@pytest.mark.parametrize('form', ['FEEDBACK_FORM', 'ff_00000000000000a1', 7])
def test_a_carried_pins_cursor_naming_no_pin_form_fails_the_export(world, form):
    """A carried prototype_pins cursor whose form is not a pin form id (a partition name, another form kind, a
    number) fails the export as a malformed run before anything is read, so no carried value names a key."""
    seed(world)
    _seed_pins(world)
    run = {'generation': 0, 'phase': 'prototype_pins', 'cursor': {'form': form, 'forms_start': None, 'start': None}}
    assert handler.handle_event({**queue(world), 'run': run}, Budget())['status'] == 'failed'
    row = _row(world)
    assert (row['status'], row['error']) == ('failed', handler.MALFORMED_RUN)


#: VBF-4: a live project of the workspace whose prototype rows name pin forms: the first form deleted from the
#: forms page (no ``FORM#`` row left, its pins kept), the second the forms partition still lists (``PIN_FORMS[0]``).
PROTOTYPE_PROJECT: Final = 'proj_vbf4'
UNLISTED_FORM: Final = 'pf_00000000000000c3'
#: A legacy prototype row's form (no form stored: ``pin_form_id`` of its document), the forms page's delete done.
LEGACY_FORM: Final = pin_form_id('doc_legacy')
#: Another workspace's prototype's form: a pin under this workspace's scope with that id is no pin of its own.
THEIRS_FORM: Final = 'pf_00000000000000d4'


def _seed_prototypes(world: World) -> None:
    """``_seed_pins``, then the project (its registry row; prototype rows storing the unlisted form and a listed
    one, and a legacy row), the unlisted and the legacy forms' pins; another workspace's project naming its own form,
    and a pin under this workspace's scope with that form's id, which no row of this workspace names."""
    _seed_pins(world)
    for ws, name, form in ((WS, 'doc_gone', UNLISTED_FORM), (OTHER, 'doc_theirs', THEIRS_FORM)):
        scope = WorkspaceScope(ws)
        world.projects.put_item(Item={**project_registry_key(PROTOTYPE_PROJECT, workspace=scope),
                                      'created_at': CREATED.isoformat()})
        world.projects.put_item(Item={'pk': project_pk(PROTOTYPE_PROJECT, workspace=scope), 'sk': f'PROTOTYPE#{name}',
                                      'document_type': 'prototype', 'pin_form_id': form})
    own = project_pk(PROTOTYPE_PROJECT, workspace=WorkspaceScope(WS))
    world.projects.put_item(Item={'pk': own, 'sk': 'PROTOTYPE#doc_live', 'document_type': 'prototype',
                                  'pin_form_id': PIN_FORMS[0]})
    world.projects.put_item(Item={'pk': own, 'sk': 'PROTOTYPE#doc_legacy', 'document_type': 'prototype'})
    for form, pin in ((UNLISTED_FORM, 'pin_5'), (UNLISTED_FORM, 'pin_6'), (LEGACY_FORM, 'pin_7'),
                      (THEIRS_FORM, 'pin_theirs')):
        world.aggregates.put_item(Item=_pin(form, pin))


def _by_form(pins: list[dict[str, Any]]) -> dict[str, list[str]]:
    return {form: [row['pin_id'] for row in pins if row['form_id'] == form] for form in dict.fromkeys(
        row['form_id'] for row in pins)}


def test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row(world):
    """VBF-4: the forms page's delete removes a pin form's row and keeps its pins; the prototype row that names it
    (one storing its form, a legacy one) brings them into prototype_pins, after the forms partition's own. A form
    both ways is exported once; another workspace's project is never read."""
    seed(world)
    _seed_prototypes(world)
    _run(world, queue(world))
    files = _unzip(world)
    exported = _by_form(_jsonl(files, 'prototype_pins'))
    # The forms partition's forms first (PIN_FORMS[0] once, though its prototype names it too), then the others.
    assert list(exported)[:2] == [PIN_FORMS[0], PIN_FORMS[2]]
    assert exported == {PIN_FORMS[0]: ['pin_1', 'pin_2', 'pin_3'], PIN_FORMS[2]: ['pin_4'],
                        UNLISTED_FORM: ['pin_5', 'pin_6'], LEGACY_FORM: ['pin_7']}
    assert json.loads(files['manifest.json'])['entities']['prototype_pins']['count'] == 7


#: (8.00.00, G77) A form only the workspace's pin form registry names: its row deleted from the forms page and its
#: prototype row gone with its project.
ORPHAN_FORM: Final = 'pf_00000000000000e5'


def test_the_pins_of_a_form_only_the_registry_names_are_exported_once(world):
    """G77: the registry stage, between the forms partition's and the prototypes': a form no other row names has its
    pins exported; one the forms partition holds (PIN_FORMS[0]) or the prototypes name too (UNLISTED_FORM) is
    exported once; another workspace's registry is never read."""
    seed(world)
    _seed_prototypes(world)
    scope = WorkspaceScope(WS)
    for form in (ORPHAN_FORM, PIN_FORMS[0], UNLISTED_FORM):
        world.aggregates.put_item(Item={**pin_form_ids_key(form, workspace=scope), 'first_at': '2026-11-01T10:00:00Z'})
    world.aggregates.put_item(Item={**pin_form_ids_key(THEIRS_FORM, workspace=WorkspaceScope(OTHER)),
                                    'first_at': '2026-11-01T10:00:00Z'})
    world.aggregates.put_item(Item=_pin(ORPHAN_FORM, 'pin_8'))
    _run(world, queue(world))
    exported = _by_form(_jsonl(_unzip(world), 'prototype_pins'))
    assert exported == {PIN_FORMS[0]: ['pin_1', 'pin_2', 'pin_3'], PIN_FORMS[2]: ['pin_4'],
                        UNLISTED_FORM: ['pin_5', 'pin_6'], ORPHAN_FORM: ['pin_8'], LEGACY_FORM: ['pin_7']}


def test_the_prototypes_stage_resumes_across_invocations(world, monkeypatch):
    """Three clock checks an invocation, and one prototype row a page, so the walk pages a project and hand-overs
    fall inside the prototypes' stage: its cursor (the project walk's, the forms to do, the form reached, the pin
    after the last) resumes exactly, no pin twice, none lost."""
    monkeypatch.setattr(export_projects, 'ID_PAGE', 1)
    seed(world)
    _seed_prototypes(world)
    cursors = _handed_pins_cursors(world)
    assert any(cursor.get('stage') == entities.PINS_FROM_PROTOTYPES and cursor.get('form') == UNLISTED_FORM
               for cursor in cursors), cursors
    assert any((cursor.get('walk') or {}).get('start') for cursor in cursors), cursors  # inside a project's rows
    assert _by_form(_jsonl(_unzip(world), 'prototype_pins')) == {
        PIN_FORMS[0]: ['pin_1', 'pin_2', 'pin_3'], PIN_FORMS[2]: ['pin_4'], UNLISTED_FORM: ['pin_5', 'pin_6'],
        LEGACY_FORM: ['pin_7']}


@pytest.mark.parametrize('cursor', [
    {'stage': 'later', 'form': None},
    {'stage': entities.PINS_FROM_PROTOTYPES, 'walk': {}, 'forms': ['FEEDBACK_FORM'], 'form': None},
    {'stage': entities.PINS_FROM_PROTOTYPES, 'walk': {}, 'forms': 'pf_00000000000000c3', 'form': None},
    {'stage': entities.PINS_FROM_PROTOTYPES, 'walk': 'registry', 'forms': [], 'form': None},
    {'stage': entities.PINS_FROM_PROTOTYPES, 'walk': {'ids': ['x#y']}, 'forms': [], 'form': None},
], ids=['stage', 'forms-entry', 'forms-not-a-list', 'walk-not-a-map', 'walk-id'])
def test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export(world, cursor):
    """A carried cursor of the prototypes' stage that no release wrote fails the export as a malformed run."""
    seed(world)
    run = {'generation': 0, 'phase': 'prototype_pins', 'cursor': {'start': None, **cursor}}
    assert handler.handle_event({**queue(world), 'run': run}, Budget())['status'] == 'failed'
    assert _row(world)['error'] == handler.MALFORMED_RUN


def test_the_job_row_lock_and_notice_after_completion(world):
    seed(world)
    _run(world, queue(world))
    row = _row(world)
    assert row['status'] == 'completed'
    assert row['size_bytes'] == len(world.s3.objects[ZIP_KEY][0])
    assert row['counts']['feedback'] == FEEDBACK_COUNT
    # What a resume or a reader needs only: no counts check, no upload id, no finish time on the row.
    assert not {'counts_check', 'upload_id', 'finished_at'} & set(row)
    completed = row['completed_at']
    assert row['expires_at'] > completed
    assert 'released_at' in _lock(world)
    world.notify.assert_called_once_with('sub-ada', EXPORT_ID, 'completed', job_type='workspace_export')


def test_an_export_resumed_across_many_invocations_holds_the_same_rows(world):
    """A budget of a few clock checks per invocation: entries end at each hand-over, the tail and the
    central-directory records cross in work objects, and Python reads every entry back with its CRC."""
    seed(world)
    results = _run(world, queue(world), checks=7)
    assert len(results) >= 3
    assert results[-1]['status'] == 'completed'
    files = _unzip(world)
    feedback = _jsonl(files, 'feedback')
    assert sorted(row['feedback_id'] for row in feedback) == sorted(f'fb-{n}' for n in range(FEEDBACK_COUNT))
    assert len(feedback) == FEEDBACK_COUNT  # no row twice, none lost at a hand-over
    manifest = json.loads(files['manifest.json'])
    assert len(manifest['entities']['feedback']['files']) > 1
    assert manifest['entities']['feedback']['files'] == sorted(name for name in files if name.startswith('feedback/'))
    assert [row['kind'] for row in _jsonl(files, 'audit')] == ['workspace_created', 'member_added']
    # Several parts went up (2 KiB parts here); each hand-over kept its tail or sent it as a part.
    methods = [method for method, _key in world.s3.calls]
    assert methods.count('upload_part') >= 2
    assert methods.count('complete_multipart_upload') == 1
    assert any(key.endswith('/work/cd-0') for _method, key in world.s3.calls)
    assert _row(world)['generation'] == len(results) - 1
    world.notify.assert_called_once()
    _assert_only_this_workspaces_exports(world)


def test_a_one_shot_and_a_resumed_export_hold_identical_files(world):
    seed(world)
    _run(world, queue(world), checks=5)
    resumed = _unzip(world)
    world.s3.objects.clear()
    world.aggregates.delete_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID})
    _run(world, queue(world))
    one_shot = _unzip(world)
    rows = {entity: _jsonl(resumed, entity) for entity in ('feedback', 'members', 'audit', 'import_runs')}
    assert rows == {entity: _jsonl(one_shot, entity) for entity in rows}


def test_a_long_entity_continues_in_its_next_file(world):
    seed(world)
    with patch.object(handler, 'FILE_CAP', 1500):
        _run(world, queue(world))
    files = _unzip(world)
    names = sorted(name for name in files if name.startswith('feedback/'))
    assert len(names) > 1
    assert all(len(files[name]) <= 1500 for name in names)
    assert names[:2] == ['feedback/feedback-0001.jsonl', 'feedback/feedback-0002.jsonl']
    assert len(_jsonl(files, 'feedback')) == FEEDBACK_COUNT


def test_a_counts_mismatch_is_reported_not_fatal(world):
    seed(world, daily_total=FEEDBACK_COUNT + 3)
    _run(world, queue(world))
    row = _row(world)
    assert row['status'] == 'completed'
    check = json.loads(_unzip(world)['manifest.json'])['counts_check']
    assert (check['feedback'], check['daily_total'], check['matches']) == (FEEDBACK_COUNT, FEEDBACK_COUNT + 3, False)


def test_the_counts_check_counts_the_micro_feedback_the_export_holds(world):
    """Review round 3 (7.66.00): a micro-feedback item (``voc_app``) adds no ``count`` to its day, only the day's
    sentinel (``APP_FEEDBACK_SENTINEL_FIELD``), and the export holds it as any review: the check adds the sentinel, so
    a workspace with micro-feedback still matches."""
    from shared.metric_keys import APP_FEEDBACK_SENTINEL_FIELD
    seed(world, daily_total=FEEDBACK_COUNT - 2)
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#METRIC#daily_total', 'sk': day(1)},
                                 UpdateExpression='SET #app = :two',
                                 ExpressionAttributeNames={'#app': APP_FEEDBACK_SENTINEL_FIELD},
                                 ExpressionAttributeValues={':two': 2})
    _run(world, queue(world))
    check = json.loads(_unzip(world)['manifest.json'])['counts_check']
    assert (check['feedback'], check['daily_total'], check['matches']) == (FEEDBACK_COUNT, FEEDBACK_COUNT, True)


def test_a_duplicate_or_stale_delivery_claims_nothing_and_does_nothing(world):
    seed(world)
    event = queue(world)
    _run(world, event)
    calls = list(world.s3.calls)
    assert handler.handle_event(event, Budget()) == {'status': 'not_claimed', 'export_id': EXPORT_ID}
    assert handler.handle_event({**event, 'run': {'generation': 4}}, Budget())['status'] == 'not_claimed'
    assert world.s3.calls == calls
    world.notify.assert_called_once()


def _deleting(world: World) -> None:
    world.workspaces.update_item(Key={'pk': f'WS#{WS}', 'sk': 'META'}, UpdateExpression='SET #s = :d',
                                 ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':d': 'deleting'})


def test_a_workspace_that_began_deleting_cancels_the_export_before_it_starts(world):
    seed(world)
    _deleting(world)
    [result] = _run(world, queue(world))
    assert result['status'] == 'cancelled'
    row = _row(world)
    assert (row['status'], row['error']) == ('cancelled', 'workspace_deleting')
    assert world.s3.calls == []
    assert 'released_at' in _lock(world)
    world.notify.assert_called_once_with('sub-ada', EXPORT_ID, 'cancelled', job_type='workspace_export')


def test_a_delete_that_begins_mid_export_aborts_the_upload_at_the_next_invocation(world):
    seed(world)
    event = queue(world)
    first = handler.handle_event(event, Budget(6))
    assert first['status'] == 'continued'
    _deleting(world)
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    world.invoke.reset_mock()
    assert handler.handle_event(following, Budget(6))['status'] == 'cancelled'
    assert world.s3.aborted == ['upload-1']
    assert ZIP_KEY not in world.s3.objects
    world.invoke.assert_not_called()


def test_a_delete_seen_before_a_hand_over_cancels_without_handing_over(world):
    seed(world)
    # Active at the start, deleting by the time the invocation would hand over.
    with patch.object(handler.ExportRun, '_deleting', side_effect=[False, True]):
        result = handler.handle_event(queue(world), Budget(6))
    assert result['status'] == 'cancelled'
    assert world.s3.aborted == ['upload-1']
    assert not any(key.endswith(('/work/tail-0', '/work/cd-0')) for _method, key in world.s3.calls)
    world.invoke.assert_not_called()


def test_a_delete_seen_before_completing_cancels(world):
    seed(world)
    with patch.object(handler.ExportRun, '_deleting', side_effect=[False, True]):
        assert handler.handle_event(queue(world), Budget())['status'] == 'cancelled'
    assert ZIP_KEY not in world.s3.objects
    assert world.s3.aborted == ['upload-1']


def test_a_hand_over_whose_row_was_erased_aborts_its_upload_and_deletes_its_work_objects(world):
    """An erasure marked the export erased mid-run: the next hand-over's progress is refused, and nothing it wrote
    may stay (the zip's parts with the upload, every work object it knows of)."""
    following = _handed_over(world)
    world.invoke.reset_mock()
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                 UpdateExpression='SET #s = :e', ExpressionAttributeNames={'#s': 'status'},
                                 ExpressionAttributeValues={':e': 'erased'})
    with patch.object(handler.export_jobs, 'claim_generation', return_value=_row(world)):
        assert handler.handle_event(following, Budget(6)) == {'status': 'stopped', 'export_id': EXPORT_ID}
    assert world.s3.aborted == ['upload-1']
    assert [key for key in world.s3.objects if '/work/' in key] == []
    assert any(method == 'delete_object' and key.endswith('/work/cd-0') for method, key in world.s3.calls)
    world.invoke.assert_not_called()
    assert _row(world)['status'] == 'erased'


def test_an_erasure_marked_after_the_last_entity_stops_the_completion(world):
    """D5: an erasure marks the export after its last entity is written but before the zip completes (its sweep may
    have run before this invocation's upload began): the row is re-checked right before completing, so the upload
    is aborted, never completed, and every work object goes."""
    following = _handed_over(world)
    assert [key for key in world.s3.objects if '/work/' in key]
    real_list_parts = world.s3.list_parts

    def erased_meanwhile(**kwargs: Any) -> dict[str, Any]:
        world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                     UpdateExpression='SET #s = :e', ExpressionAttributeNames={'#s': 'status'},
                                     ExpressionAttributeValues={':e': 'erased'})
        return real_list_parts(**kwargs)

    with patch.object(world.s3, 'list_parts', side_effect=erased_meanwhile):
        assert handler.handle_event(following, Budget()) == {'status': 'stopped', 'export_id': EXPORT_ID}
    assert ZIP_KEY not in world.s3.objects
    assert not any(method == 'complete_multipart_upload' for method, _key in world.s3.calls)
    assert world.s3.aborted == ['upload-1']
    assert [key for key in world.s3.objects if '/work/' in key] == []
    assert _row(world)['status'] == 'erased'
    world.notify.assert_not_called()


def test_a_failure_whose_row_was_erased_deletes_its_work_objects_too(world):
    following = _handed_over(world)
    assert [key for key in world.s3.objects if '/work/' in key]  # generation 0 left its work objects
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                 UpdateExpression='SET #s = :e', ExpressionAttributeNames={'#s': 'status'},
                                 ExpressionAttributeValues={':e': 'erased'})
    fault = ClientError({'Error': {'Code': 'InternalError', 'Message': 'x'}}, 'Query')
    with patch.object(handler.export_jobs, 'claim_generation', return_value=_row(world)), \
            patch.object(handler.ExportRun, '_write_entities', side_effect=fault):
        assert handler.handle_event(following, Budget())['status'] == 'failed'
    assert [key for key in world.s3.objects if '/work/' in key] == []
    assert world.s3.aborted == ['upload-1']
    assert _row(world)['status'] == 'erased'
    world.notify.assert_not_called()


def test_a_missing_workspace_cancels_too(world):
    seed(world)
    world.workspaces.delete_item(Key={'pk': f'WS#{WS}', 'sk': 'META'})
    assert _run(world, queue(world))[0]['status'] == 'cancelled'


def test_an_aws_fault_fails_the_job_with_its_type_only_and_aborts_the_upload(world):
    seed(world)
    world.s3.fail_on = 'complete_multipart_upload'
    world.s3.error = ClientError({'Error': {'Code': 'InternalError', 'Message': f'arn:aws:s3:::{WS}'}}, 'Complete')
    [result] = _run(world, queue(world))
    assert result['status'] == 'failed'
    row = _row(world)
    assert row['error'] == 'Export failed (ClientError)'
    assert world.s3.aborted == ['upload-1']
    assert 'released_at' in _lock(world)
    world.notify.assert_called_once_with('sub-ada', EXPORT_ID, 'failed', job_type='workspace_export')


def test_too_many_hand_overs_fail_the_job(world):
    seed(world)
    event = queue(world)
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                 UpdateExpression='SET #s = :r, #g = :g, progress_at = :p',
                                 ExpressionAttributeNames={'#s': 'status', '#g': 'generation'},
                                 ExpressionAttributeValues={':r': 'running', ':g': handler.MAX_GENERATIONS - 1,
                                                            ':p': datetime.now(UTC).isoformat()})
    result = handler.handle_event({**event, 'run': {'generation': handler.MAX_GENERATIONS, 'upload_id': 'u-9'}},
                                  Budget())
    assert result['status'] == 'failed'
    assert _row(world)['error'] == 'Stopped after too many hand-overs'


@pytest.mark.parametrize(('broken', 'message'), [
    ({'phase': 'a phase of a later release'}, 'not an export phase'),
    ({'phase': 99}, 'not an export phase'),
    ({'part': 0}, 'part is not a part number'),
    ({'part': '2'}, 'part is not a count'),
    ({'counts': ['feedback']}, 'counts is not a mapping'),
    ({'counts': {'feedback': -1}}, 'counts is not a count'),
    ({'files': {'feedback': 'feedback-0001.jsonl'}}, 'files is not a list'),
    ({'files': {'feedback': [3]}}, 'files is not a list of names'),
    ({'memory_counts': ['cursors']}, 'memory_counts is not a mapping'),
    ({'memory_counts': {'cursors': 3}}, 'memory_counts is not a mapping'),
    ({'cd_generations': 0}, 'cd_generations is not a list'),
    ({'cd_generations': ['1']}, 'cd_generations is not a count'),
    ({'tail_generation': '1'}, 'tail_generation is not a count'),
    ({'zip': 'not a zip state'}, 'zip is not a mapping'),
    ({'zip': {'offset': -1, 'entries': 0}}, 'not a zip state'),
    ({'objects': ['after']}, 'objects is not a mapping'),
    ({'objects': {'copied_bytes': {'n': 1}}}, 'copied_bytes is not a count'),
    ({'objects': {'skipped_count': -2}}, 'skipped_count is not a count'),
    ({'objects': {'rates': {'deflate': [1024, None]}}}, 'rates is not a measurement'),
    ({'cursor': 'a cursor'}, 'cursor is not a mapping'),
    ({'memory_exported': 'yes'}, 'memory_exported is not a flag'),
    ({'conversations_counted': 1}, 'conversations_counted is not a flag'),
    ({'conversation_count': ['not', 'a', 'count']}, 'conversation_count is not a count state'),
    ({'conversation_count': {'subs': [None]}}, 'subs is not a page of owners'),
], ids=lambda case: json.dumps(case)[:40])
def test_a_hand_over_whose_run_state_cannot_be_read_fails_the_job_cleanly(world, broken, message):
    """A run state whose checked fields (handler.py ``RunState.from_event``) have the wrong shape fails the job at
    once: the row ``failed``, the upload the state names aborted, the lock released and the starter notified; never a
    row left running until its lock goes stale. (REVIEW-3 workspace-01) The work objects it names go too."""
    following = _handed_over(world)
    assert [key for key in world.s3.objects if '/work/' in key]  # generation 0 left its work objects
    with pytest.raises(ValueError, match=message):
        handler.RunState.from_event({'run': {**following['run'], **broken}}, SCOPE)
    upload_id = following['run']['upload_id']
    world.notify.reset_mock()
    result = handler.handle_event({**following, 'run': {**following['run'], **broken}}, Budget())
    assert result == {'status': 'failed', 'export_id': EXPORT_ID}
    row = _row(world)
    assert (row['status'], row['error']) == ('failed', handler.MALFORMED_RUN)
    assert world.s3.aborted == [upload_id]
    assert [key for key in world.s3.objects if '/work/' in key] == []
    assert 'released_at' in _lock(world)
    world.notify.assert_called_once_with('sub-ada', EXPORT_ID, 'failed', job_type='workspace_export')


def test_an_unreadable_run_state_without_a_known_upload_fails_without_an_abort(world):
    seed(world)
    result = handler.handle_event(
        {**queue(world), 'run': {'generation': 0, 'phase': {'not': 'a phase'}, 'upload_id': 7}}, Budget())
    assert result['status'] == 'failed'
    assert _row(world)['error'] == handler.MALFORMED_RUN
    assert world.s3.aborted == []
    assert 'released_at' in _lock(world)


@pytest.mark.parametrize('generation', [0, 2, 'one', None], ids=['an-earlier-one', 'a-later-one', 'unreadable',
                                                                 'absent'])
def test_an_unreadable_run_state_for_another_generation_never_fails_the_running_export(world, generation):
    """A late or repeated event, or one with no readable generation, while the row runs at generation 0 waiting for
    1: nothing is written, nothing aborted, the lock kept; the export goes on."""
    following = _handed_over(world)
    lock = _lock(world)
    carried = {**following['run'], 'phase': 'a phase of a later release', 'generation': generation}
    if generation is None:
        del carried['generation']
    broken = {**following, 'run': carried}
    assert handler.handle_event(broken, Budget())['status'] == 'not_claimed'
    assert _row(world)['status'] == 'running'
    assert world.s3.aborted == []
    assert _lock(world) == lock
    assert _run(world, following)[-1]['status'] == 'completed'


@pytest.mark.parametrize('carried', [{}, {'generation': None}, {'generation': True}, {'generation': -1},
                                     {'generation': '1'}])
def test_a_carried_run_must_name_its_generation(carried):
    """No silent fallback to generation 0: a carried run without a generation is malformed."""
    with pytest.raises(ValueError, match='generation'):
        handler.RunState.from_event({'run': {'phase': 'objects', **carried}}, SCOPE)


def test_a_claim_that_lands_between_the_check_and_the_failure_keeps_its_run(world):
    """The malformed event's check reads the row waiting for generation 1; a real claim of generation 1 lands right
    after it (another delivery). The failure's write carries the same condition (shared/export_jobs.py
    ``fail_awaited``), so it writes nothing: the row stays running, the upload is not aborted, the lock is kept."""
    following = _handed_over(world)
    lock = _lock(world)
    awaits = export_jobs.awaits_generation

    def then_claimed(row: Any, generation: object) -> bool:
        waiting = awaits(row, generation)
        world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                     UpdateExpression='SET #g = :g', ExpressionAttributeNames={'#g': 'generation'},
                                     ExpressionAttributeValues={':g': 1})
        return waiting

    broken = {**following, 'run': {**following['run'], 'phase': 'a phase of a later release'}}
    with patch.object(export_jobs, 'awaits_generation', then_claimed):
        assert handler.handle_event(broken, Budget())['status'] == 'not_claimed'
    row = _row(world)
    assert (row['status'], row['generation']) == ('running', 1)
    assert 'error' not in row
    assert world.s3.aborted == []
    assert _lock(world) == lock
    world.notify.assert_not_called()


def test_an_unreadable_run_state_of_a_job_that_is_not_here_does_nothing(world):
    seed(world)
    event = {'export_id': 'ex_01JC3Q8ZK6V7W9X2Y4A5B6C7ZZ', 'workspace_id': WS, 'run': {'phase': 'later'}}
    assert handler.handle_event(event, Budget())['status'] == 'not_claimed'
    assert _row(world)['status'] == 'queued'
    assert world.s3.calls == []


@pytest.mark.parametrize('event', [
    {'export_id': EXPORT_ID},
    {'export_id': EXPORT_ID, 'workspace_id': 'ws_bogus'},
    {'export_id': EXPORT_ID, 'workspace_id': None},
    {'export_id': 'er_0123456789ab', 'workspace_id': WS},
])
def test_an_event_without_a_workspace_or_an_export_id_is_ignored(world, event):
    seed(world)
    assert handler.handle_event(event, Budget()) == {'status': 'ignored'}
    assert _row(world)['status'] == 'queued'


def test_a_row_that_names_another_workspace_fails_before_any_read(world):
    seed(world)
    event = queue(world, ws=OTHER)
    assert handler.handle_event(event, Budget())['status'] == 'failed'
    assert _row(world)['error'] == 'The job row names another workspace'
    assert world.s3.calls == []


def test_another_workspaces_event_finds_no_job_here(world):
    seed(world)
    queue(world)
    assert handler.handle_event({'export_id': EXPORT_ID, 'workspace_id': OTHER}, Budget())['status'] == 'not_claimed'


def _drop_feedback_days(world: World) -> None:
    """No earliest date and no daily counter: the workspace records no first day of feedback."""
    world.aggregates.delete_item(Key={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date'})
    for offset in (0, 1):
        world.aggregates.delete_item(Key={'pk': f'WS#{WS}#METRIC#daily_total', 'sk': day(offset)})


def test_a_workspace_without_feedback_exports_its_other_entities(world):
    seed(world)
    _drop_feedback_days(world)
    event = queue(world)
    created = _row(world)['created_at']
    _run(world, event)
    files = _unzip(world)
    assert _jsonl(files, 'feedback') == []
    assert json.loads(files['manifest.json'])['entities']['feedback'] == {'files': [], 'count': 0}
    assert created == _row(world)['created_at']  # the job's own created_at kept


def test_the_feedback_starts_at_the_first_counted_day_when_the_watermark_is_missing(world):
    seed(world)
    world.aggregates.delete_item(Key={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date'})
    _run(world, queue(world))
    # The counters' first day is a day after the oldest feedback: those two days are exported, the oldest is not.
    exported = {row['date'] for row in _jsonl(_unzip(world), 'feedback')}
    assert exported == {day(0), day(1)}


def test_the_feedback_starts_at_the_earlier_of_the_watermark_and_the_first_counted_day(world):
    seed(world)
    world.aggregates.put_item(Item={'pk': f'WS#{WS}#METRIC#meta', 'sk': 'earliest_date', 'date': day(0)})
    _run(world, queue(world))
    assert {row['date'] for row in _jsonl(_unzip(world), 'feedback')} == {day(0), day(1)}


def test_counted_feedback_with_no_first_day_fails_with_a_clear_error(world):
    seed(world)
    _drop_feedback_days(world)
    world.aggregates.put_item(Item={'pk': f'WS#{WS}#METRIC#daily_total', 'sk': 'total', 'count': 3})
    [result] = _run(world, queue(world))
    assert result['status'] == 'failed'
    assert _row(world)['error'] == FEEDBACK_START_UNKNOWN
    assert world.s3.aborted == ['upload-1']


def test_a_late_start_exits_without_running(world):
    seed(world)
    event = queue(world)
    stale = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                 UpdateExpression='SET created_at = :c', ExpressionAttributeValues={':c': stale})
    assert handler.handle_event(event, Budget())['status'] == 'not_claimed'
    assert world.s3.calls == []
    assert _row(world)['status'] == 'queued'
    world.notify.assert_not_called()


def test_a_late_hand_over_exits_without_running(world):
    following = _handed_over(world)
    stale = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    world.aggregates.update_item(Key={'pk': f'WS#{WS}#JOB#export', 'sk': EXPORT_ID},
                                 UpdateExpression='SET progress_at = :p', ExpressionAttributeValues={':p': stale})
    calls = len(world.s3.calls)
    assert handler.handle_event(following, Budget())['status'] == 'not_claimed'
    assert len(world.s3.calls) == calls


def _checkpointed(world: World, phase: object) -> dict[str, Any]:
    """The first invocation's event of a queued export, checkpointed at ``phase`` (a name, or an old index)."""
    return {**queue(world), 'run': {'generation': 0, 'phase': phase}}


def test_too_little_time_to_complete_hands_over_once_more(world):
    """Everything written, the time short: the invocation hands over at the completion, which the next one does."""
    seed(world)
    first = handler.handle_event(_checkpointed(world, handler.COMPLETING), Budget(0))
    assert first['status'] == 'continued'
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    assert following['run']['phase'] == handler.COMPLETING
    assert handler.handle_event(following, Budget())['status'] == 'completed'
    assert set(_unzip(world)) == {'manifest.json'}


def test_a_checkpoint_names_its_phase(world):
    following = _handed_over(world)
    assert following['run']['phase'] in handler.PHASES
    assert isinstance(following['run']['phase'], str)
    with pytest.raises(ValueError, match='phase'):
        handler.phase_of('a phase of a later release')


@pytest.mark.parametrize(('old', 'written'), [
    # 4b's last entity, then the ones after it (the forms' test responses since 7.55.00's AI review, written last).
    (8, {'plugin_config_history', 'memory_company', 'memory_imports', 'memory_events', 'feedback_form_tests'}),
    (9, set()),  # 4b's objects: on with them, no memory entity skipped into halfway
    (10, set()),  # 4b's completion
])
def test_an_old_numeric_checkpoint_resumes_by_the_4b_order(world, old, written):
    """A checkpoint from before phases were named holds an index into 4b's phases: 8 is plugin_config_history, 9 the
    objects, 10 the completion. Each resumes on that very phase, so none lands on a memory entity partway (an
    export already past the entities finishes as the 4b export it was)."""
    seed(world)
    seed_memory(world)
    world.s3.seed(f'ws/{WS}/raw/a.json', b'{}', 'application/json')
    assert handler.phase_of(old) == ('plugin_config_history', 'objects', handler.COMPLETING)[old - 8]
    assert handler.handle_event(_checkpointed(world, old), Budget())['status'] == 'completed'
    files = _unzip(world)
    entities_written = {name.split('/', 1)[0] for name in files if name.endswith('.jsonl')}
    assert entities_written == written
    assert ('objects/raw/a.json' in files) is (old <= 9)
    assert not any(name.startswith('feedback/') for name in files)  # never back to an earlier phase
    # Past the memory entities, the manifest says the memory is not in this export; else it lists it as exported.
    manifest = json.loads(files['manifest.json'])
    skipped = not written
    assert ('memory' in manifest['not_exported']) is skipped
    assert (manifest['memory']['note'] == entities.MEMORY_NOT_RUN) is skipped
    # Only 4b's completion is past the conversations' count (7.24.00): there the manifest says they were not counted.
    assert manifest['conversations']['counted'] is (old != 10)


def test_a_run_past_the_memory_entities_keeps_saying_so_across_hand_overs(world):
    """The 4b checkpoint is read once; the hand-overs after it carry ``memory_exported`` False on."""
    seed(world)
    world.s3.seed(f'ws/{WS}/raw/a.json', b'{}', 'application/json')
    assert handler.handle_event(_checkpointed(world, 9), Budget(0))['status'] == 'continued'
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    assert following['run']['memory_exported'] is False
    assert handler.RunState.from_event(following, SCOPE).memory_exported is False
    assert handler.RunState.from_event({'run': {'generation': 1, 'phase': 'objects'}}, SCOPE).memory_exported is True


def test_a_run_resumed_past_the_entities_says_its_pins_are_not_in_it(world):
    """3h-S7 follow-up (d): a checkpoint of an earlier release already past the entities (``objects``, no
    ``pins_exported`` flag) never writes the pins, so the manifest says they are not in this export (as it does for the
    projects), never their usual note with a count of 0 (red with the pins' note written whatever ran)."""
    seed(world)
    _seed_pins(world)
    _run(world, _checkpointed(world, 'objects'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert manifest['entities']['prototype_pins']['count'] == 0
    assert manifest['prototype_pins'] == {'note': entities.PINS_NOT_RUN}
    assert manifest['not_exported']['prototype_pins'] == entities.PINS_NOT_RUN


def test_a_run_checkpointed_before_the_pins_writes_them_and_says_so(world):
    """The other side: a checkpoint of an earlier release still at an entity before the pins writes them (it reaches
    them), and the manifest gives their usual note."""
    seed(world)
    _seed_pins(world)
    _run(world, _checkpointed(world, 'agents_workflows'))
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert manifest['entities']['prototype_pins']['count'] == 4
    assert manifest['prototype_pins'] == {'note': entities.PINS_NOTE}
    assert 'prototype_pins' not in manifest['not_exported']


def test_a_run_of_a_release_that_wrote_its_pins_flagless_says_they_are_in_it(world):
    """A checkpoint of 7.353.00 to 7.400.00 (they wrote the pins but carried no flag) already past the entities, its
    counts naming the pins it wrote: the manifest gives their usual note, never "empty here" (the review's case)."""
    seed(world)
    event = _checkpointed(world, 'objects')
    event['run']['counts'] = {'prototype_pins': 2}
    _run(world, event)
    manifest = json.loads(_unzip(world)['manifest.json'])
    assert manifest['prototype_pins'] == {'note': entities.PINS_NOTE}
    assert 'prototype_pins' not in manifest['not_exported']


def test_a_run_past_the_pins_keeps_saying_so_across_hand_overs(world):
    """The flag is read from the earlier checkpoint once, then carried on every hand-over."""
    seed(world)
    world.s3.seed(f'ws/{WS}/raw/a.json', b'{}', 'application/json')
    assert handler.handle_event(_checkpointed(world, 'objects'), Budget(0))['status'] == 'continued'
    [(_, following)] = [call.args for call in world.invoke.call_args_list]
    assert following['run']['pins_exported'] is False
    assert handler.RunState.from_event(following, SCOPE).pins_exported is False


def test_an_audit_rows_email_hash_is_never_exported(world):
    seed(world)
    world.workspaces.put_item(Item={'pk': f'AUDIT#WS#{WS}', 'sk': '2026-11-03T09:00:00#cc', 'kind': 'account_created',
                                    'actor': 'sub-ada', 'email_sha256': 'a' * 64})
    _run(world, queue(world))
    audit = _jsonl(_unzip(world), 'audit')
    assert [row['kind'] for row in audit] == ['workspace_created', 'member_added', 'account_created']
    assert all('email_sha256' not in row for row in audit)


def test_a_day_longer_than_a_page_continues_within_the_day(world):
    seed(world)
    with patch.object(entities, 'PAGE_LIMIT', 3):
        _run(world, queue(world), checks=9)
    feedback = _jsonl(_unzip(world), 'feedback')
    assert sorted(row['feedback_id'] for row in feedback) == sorted(f'fb-{n}' for n in range(FEEDBACK_COUNT))


def test_an_export_queued_more_than_an_hour_into_the_run_is_claimed(world):
    """(7.613.00, the flaky-test item) The suite's clock starts at noon and ticks; a test that runs more than
    ``STALE_AFTER`` (an hour) into a long, loaded run still queues a fresh job: its row is stamped at the test's
    own time, never the noon the conftest read at import, so the claim takes it."""
    with time_machine.travel(datetime.now(UTC) + timedelta(hours=2), tick=True):
        seed(world)
        results = _run(world, queue(world))

    assert results[-1].get('status') == 'completed'
