"""scripts/workspaces/migration_engineering_objects.py: 3g3-c Option A, the rules for copying the engineering
workspace bucket's objects into default (E2). A key moves from ``ws/default/…`` to ``ws/{d}/…``; a JSON object's
references under the old scope are re-keyed (migrate_copy.py's anchored rule) and written back in its writer's own
form; every other object is copied byte for byte. The module is loaded by path, with migrate_copy.py."""
from __future__ import annotations

import json
from typing import Any

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, MIGRATE_COPY_SCRIPT, loaded_script

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', MIGRATE_COPY_SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_copy', 'migration_objects',
                              'migration_engineering_objects'))


def _moved(script, key: str, value: Any, **form: Any) -> bytes:
    body = json.dumps(value, **form).encode()
    return script.eng_objects.moved_body(key, body, WS, script._rescoped)


@pytest.mark.parametrize(('key', 'moved'), [
    ('ws/default/runs/r1/_manifest/v0001.json', f'ws/{WS}/runs/r1/_manifest/v0001.json'),
    ('ws/default/', f'ws/{WS}/'),
    ('ws/defaults/x', None),
    ('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/x', None),
    ('engineering/cache/c1/abc/g1/READY', None),
])
def test_only_a_key_under_the_old_scope_moves(script, key, moved):
    assert script.eng_objects.moved_key(key, WS) == moved


def test_the_steps_target_refuses_a_key_outside_the_old_scope(script):
    """The walk lists ``ws/default/`` only; a key outside it is refused as a key the copy cannot place."""
    assert script._engineering_target(WS, 'ws/default/a.json') == f'ws/{WS}/a.json'
    with pytest.raises(ValueError, match='ws/default/'):
        script._engineering_target(WS, 'ws/other/a.json')


@pytest.mark.parametrize('key', ['ws/default/a/../../x', 'ws/default/./x', 'ws/default/a//x'])
def test_a_key_with_a_dot_or_empty_segment_is_never_placed(script, key):
    """As the raw copy's: a reader or an erasure that tidies the path would place it outside ``ws/{d}/``."""
    with pytest.raises(ValueError, match='never copied'):
        script.eng_objects.moved_key(key, WS)


def test_a_writer_that_keeps_non_ascii_text_keeps_its_form(script):
    """skills/model.py, registry/cards.py, orchestration/compile.py write ``ensure_ascii=False``: re-keyed so."""
    card = {'summary': 'café', 'key': 'ws/default/runs/r1/card.md'}
    body = json.dumps(card, sort_keys=True, ensure_ascii=False).encode()
    moved = script.eng_objects.moved_body('ws/default/registry/cards/c1.json', body, WS, script._rescoped)
    assert moved == json.dumps({**card, 'key': f'ws/{WS}/runs/r1/card.md'}, sort_keys=True,
                               ensure_ascii=False).encode()


def test_a_manifest_is_re_keyed_in_its_writers_form(script):
    """runtime/manifest.py: ``json.dumps(body, sort_keys=True)``; its keys lists are followed (cross_run_input.py)."""
    manifest = {'run_id': 'r1', 'keys': {'outputs': ['ws/default/runs/r1/coder/out.json'], 'transcripts': []},
                'flow': {'id': 'bug-fixer'}}
    moved = _moved(script, 'ws/default/runs/r1/_manifest/v0001.json', manifest, sort_keys=True)
    expected = {**manifest, 'keys': {'outputs': [f'ws/{WS}/runs/r1/coder/out.json'], 'transcripts': []}}
    assert moved == json.dumps(expected, sort_keys=True).encode()


def test_a_seed_record_keeps_its_compact_form(script):
    """harness/seed.py ``encode``: compact and sorted; its ``patch_key`` must start with the run's own seed prefix."""
    seed = {'patch_key': 'ws/default/runs/r1/_seed/t1/patch.diff', 'kiro': {'state': 'ws/default/runs/r1/_seed/t1/k'}}
    moved = _moved(script, 'ws/default/runs/r1/_seed/t1/seed.json', seed, separators=(',', ':'), sort_keys=True)
    assert moved == json.dumps({'kiro': {'state': f'ws/{WS}/runs/r1/_seed/t1/k'},
                                'patch_key': f'ws/{WS}/runs/r1/_seed/t1/patch.diff'},
                               separators=(',', ':'), sort_keys=True).encode()


def test_a_checkpoint_keeps_its_writers_key_order(script):
    """harness/interface.py: ``json.dumps(state)``, unsorted: the copy keeps the order it was written in."""
    state = {'position': {'results': ['ws/default/runs/r1/coder/a.json']}, 'notes': [], 'plan': [], 'patch': None}
    moved = _moved(script, 'ws/default/runs/r1/coder/_checkpoints/attempt-1/000001-ab12cd34.json', state)
    assert moved.decode() == json.dumps({**state, 'position': {'results': [f'ws/{WS}/runs/r1/coder/a.json']}})
    assert list(json.loads(moved)) == ['position', 'notes', 'plan', 'patch']


def test_a_reports_scope_field_names_default(script):
    """reports/store.py: sorted, indented by one, its ``"ws"`` the scope; its text kept."""
    report = {'ws': 'default', 'run_id': 'r1', 'summary': 'see src/ws/default/index.ts'}
    moved = _moved(script, 'ws/default/reports/r1/run/r1/v0001.json', report, sort_keys=True, indent=1)
    assert moved == json.dumps({**report, 'ws': WS}, sort_keys=True, indent=1).encode()


@pytest.mark.parametrize(('key', 'scope'), [
    ('ws/default/runs/r1/_gate/g1/record.json', 'default'),  # another object's own field: its writer's data
    ('ws/default/reports/r1/run/r1/v0001.json', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'),  # a report naming another scope
])
def test_only_a_reports_default_scope_field_is_renamed(script, key, scope):
    body = json.dumps({'ws': scope, 'n': 1}, sort_keys=True).encode()
    assert script.eng_objects.moved_body(key, body, WS, script._rescoped) is body


@pytest.mark.parametrize('key', [
    'ws/default/runs/r1/coder/_transcripts/attempt-1/0001.jsonl',  # a record of what was said: as it is
    'ws/default/runs/r1/_seed/t1/patch.diff',
    'ws/default/knowledge/c1/pkg/v000001/notes.md',
])
def test_any_other_object_is_copied_byte_for_byte(script, key):
    body = b'{"key":"ws/default/runs/r1/x"}\n'
    assert script.eng_objects.moved_body(key, body, WS, script._rescoped) is body
    assert not script.eng_objects.rewritten(key)  # and the walk streams it, never reading it whole


@pytest.mark.parametrize('body', [b'\xff\xfe not text', b'not json', b'{"summary":"src/ws/default/x"}'])
def test_a_json_object_with_nothing_to_re_key_is_copied_as_it_is(script, body):
    assert script.eng_objects.moved_body('ws/default/runs/r1/x.json', body, WS, script._rescoped) is body


def test_a_body_that_would_change_in_no_writers_form_is_refused(script):
    """Never written back in another form than its writer's: the step stops, named."""
    body = b'{"patch_key":  "ws/default/runs/r1/_seed/t1/p.diff"}'
    with pytest.raises(script.eng_objects.ObjectRefused) as refused:
        script.eng_objects.moved_body('ws/default/runs/r1/_seed/t1/seed.json', body, WS, script._rescoped)
    assert refused.value.reason == 'unknown_json_form'
