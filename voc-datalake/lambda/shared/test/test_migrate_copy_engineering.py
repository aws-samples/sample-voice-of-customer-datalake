"""``scripts/workspaces/migrate_copy.py engineering``: 3g3-c Option A, M2's engineering step (E1), the engineering
agents' rows copied into default (docs/multi-workspace.md, 3g3-c), against moto (DynamoDB and KMS).

voc-engineering's rows sit under the agents' literal scope, ``WS#default#…`` (lambda/engineering/connectors/identity.py
``WORKSPACE``), which is no workspace's. Each moves to ``WS#{d}#…``: default's prefix in the scope's place, never in
front of it. Every reference under the old scope (a person's memory's ``REF#{partition}`` rows, a task's
``result_keys`` and ``spec.seed_key``, a bus message's ``ws`` and object keys) names default's id in the copy, since
the readers keep only references under their own scope; free text is never rewritten. The memory erasure's audit rows
(``AUDIT#``) are the deployment's and never copied, and a deployment without the table walks nothing and keeps no
checkpoint. The script is loaded by path."""
from __future__ import annotations

import json
from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    copies_of,
    copy_deployment,
    migrate_copy_script,
    rows_by_key,
    run_copy_step,
)

HOLDER = 'migration-m2-eng123'
TABLE = 'voc-engineering'
MESSAGE = json.dumps({'ws': 'default', 'run_id': 'r1', 'type': 'done', 'summary': 'tests pass',
                      'refs': {'s3': ['ws/default/runs/r1/coder/commits/abc/report.json']}},
                     separators=(',', ':'), sort_keys=True)
#: A customer's own text quoting the scope's spellings mid-text (a repository's path, a pasted message).
FREE_TEXT = 'Fix src/ws/default/index.ts and the {"ws":"default"} sample under lib/WS#default#keys'
INBOX_REFS = json.dumps({'s3': ['ws/default/runs/r1/coder/out.json'], 'commit': 'abc'}, separators=(',', ':'),
                        sort_keys=True)
ROWS = [
    {'pk': 'WS#default#RUN#r1', 'sk': 'META', 'status': 'done', 'title': FREE_TEXT},
    {'pk': 'WS#default#RUN#r1', 'sk': 'TASK#t1', 'result_keys': {'ws/default/runs/r1/coder/out.json'},
     'spec': {'seed_key': 'ws/default/runs/r1/_seed/t1/seed.json', 'goal': FREE_TEXT}},
    {'pk': 'WS#default#RUN#r1', 'sk': 'MSG#0001', 'message': MESSAGE},
    {'pk': 'WS#default#RUN#r1', 'sk': 'EVT#e1', 'seq': 1, 'digest': 'd' * 64},
    {'pk': 'WS#default#RUN#r1', 'sk': 'INBOX#coder#0001', 'refs': INBOX_REFS, 'summary': FREE_TEXT},
    {'pk': 'WS#default#RUN#r1', 'sk': 'AGENT#coder', 'restore_key': 'ws/default/runs/r1/coder/_checkpoints/3.json'},
    {'pk': 'WS#default#RUNLIST#2026-11', 'sk': 'RUN#2026-11-30T10:00:00+00:00#r1'},
    {'pk': 'WS#default#AMEM#PERSON#sub-ada', 'sk': 'REF#WS#default#AMEM#REPO#c1',
     'partition': 'WS#default#AMEM#REPO#c1'},
]
#: The memory erasure's tombstone (kept, never copied) and another workspace's run (never the deployment's).
AUDIT = {'pk': 'AUDIT#tombstone#agent_memory_person', 'sk': 'a1b2', 'at': '2026-11-30T10:00:00+00:00'}
OTHER = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#RUN#r9', 'sk': 'META', 'title': 'another workspace'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    deployments = copy_deployment(script, (), tables={TABLE: [*ROWS, AUDIT, OTHER]})
    yield next(deployments)
    next(deployments, None)  # runs the shared fixture to its end: out of moto


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'engineering', store, HOLDER, apply=apply)


def _moved(dep, pk: str) -> str:
    """Where a source row's partition goes: default's prefix in the scope's place."""
    return f'WS#{dep.ws}#{pk.removeprefix("WS#default#")}'


def _defaults(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, dep.tables[TABLE])


def test_a_dry_run_counts_the_engineering_rows_only_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.tables[TABLE])
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'engineering': len(ROWS)})
    assert rows_by_key(deployment.tables[TABLE]) == before


def test_each_row_moves_to_defaults_id_in_the_scopes_place(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families'] == {'engineering': {'read': len(ROWS), 'copied': len(ROWS), 'already': 0, 'changed': 0}}
    ws = deployment.ws
    assert set(_defaults(deployment)) == {
        *((_moved(deployment, row['pk']), row['sk']) for row in ROWS if not row['sk'].startswith('REF#')),
        (f'WS#{ws}#AMEM#PERSON#sub-ada', f'REF#WS#{ws}#AMEM#REPO#c1')}
    meta = _defaults(deployment)[f'WS#{ws}#RUN#r1', 'META']
    assert (meta['status'], meta['migrated_from'], MIGRATED_AT in meta) == (
        'done', {'pk': 'WS#default#RUN#r1', 'sk': 'META'}, True)
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.tables[TABLE]) for row in ROWS)  # M2 deletes nothing


def test_every_reference_under_the_old_scope_names_defaults_id(script, deployment):
    """What the readers follow and hold to their own scope: a key or a reference beginning with the scope, and a bus
    message's ``ws`` and object keys."""
    _run(script, deployment.store)
    ws, copies = deployment.ws, _defaults(deployment)
    task = copies[f'WS#{ws}#RUN#r1', 'TASK#t1']
    assert task['result_keys'] == {f'ws/{ws}/runs/r1/coder/out.json'}
    assert task['spec'] == {'seed_key': f'ws/{ws}/runs/r1/_seed/t1/seed.json', 'goal': FREE_TEXT}
    body = copies[f'WS#{ws}#RUN#r1', 'MSG#0001']['message']
    message = json.loads(body)
    assert (message['ws'], message['refs']['s3']) == (ws, [f'ws/{ws}/runs/r1/coder/commits/abc/report.json'])
    assert body == json.dumps(message, separators=(',', ':'), sort_keys=True)  # the bus's own form (to_json)
    restore = copies[f'WS#{ws}#RUN#r1', 'AGENT#coder']['restore_key']
    assert restore == f'ws/{ws}/runs/r1/coder/_checkpoints/3.json'
    inbox = copies[f'WS#{ws}#RUN#r1', 'INBOX#coder#0001']
    assert json.loads(inbox['refs']) == {'s3': [f'ws/{ws}/runs/r1/coder/out.json'], 'commit': 'abc'}
    ref = copies[f'WS#{ws}#AMEM#PERSON#sub-ada', f'REF#WS#{ws}#AMEM#REPO#c1']
    assert (ref['partition'], ref['migrated_from']) == (
        f'WS#{ws}#AMEM#REPO#c1', {'pk': 'WS#default#AMEM#PERSON#sub-ada', 'sk': 'REF#WS#default#AMEM#REPO#c1'})


def test_free_text_quoting_the_scope_is_never_rewritten(script, deployment):
    """A goal, a title or a summary is the customer's content: a repository path or a pasted sample in it stays."""
    _run(script, deployment.store)
    ws, copies = deployment.ws, _defaults(deployment)
    assert copies[f'WS#{ws}#RUN#r1', 'META']['title'] == FREE_TEXT
    assert copies[f'WS#{ws}#RUN#r1', 'INBOX#coder#0001']['summary'] == FREE_TEXT


def test_an_events_marker_keeps_its_digest(script, deployment):
    """``EVT#`` is copied as it is (engineering_item's docstring: never compared in default's partition)."""
    _run(script, deployment.store)
    marker = _defaults(deployment)[f'WS#{deployment.ws}#RUN#r1', 'EVT#e1']
    assert (marker['seq'], marker['digest']) == (1, 'd' * 64)


def test_the_audit_and_another_workspaces_rows_are_never_copied(script, deployment):
    _run(script, deployment.store)
    assert not any(sk == AUDIT['sk'] or pk.endswith('#RUN#r9') for pk, sk in _defaults(deployment))
    assert {(AUDIT['pk'], AUDIT['sk']), (OTHER['pk'], OTHER['sk'])} <= set(rows_by_key(deployment.tables[TABLE]))


def test_a_walk_redone_without_its_checkpoint_writes_nothing_twice(script, deployment):
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#{TABLE}#engineering'})
    redone = _run(script, deployment.store)
    assert redone['families'] == {'engineering': {'read': len(ROWS), 'copied': 0, 'already': len(ROWS), 'changed': 0}}


@pytest.mark.parametrize('apply', [True, False])
def test_a_deployment_without_the_table_says_so_and_keeps_no_checkpoint(script, apply):
    """voc-engineering exists only with -c engineeringAgents=true: nothing walked and no checkpoint written, so a deploy
    that adds the table later is copied by a rerun, never reported done from a walk of nothing."""
    deployments = copy_deployment(script, ())
    dep = next(deployments)
    try:
        report = _run(script, dep.store, apply=apply)
        assert (report['status'], report['outcome'], 'families' in report, report['workspace_id']) == (
            'ready', 'table_not_deployed', False, dep.ws)
        assert not any(sk.startswith('MIGRATION#voc-engineering') for _pk, sk in rows_by_key(dep.workspaces))
    finally:
        next(deployments, None)


def test_only_a_table_the_deployment_may_leave_out_is_not_deployed(script):
    deployments = copy_deployment(script, ())
    dep = next(deployments)
    try:
        assert (dep.store.has_table(TABLE), dep.store.has_table('voc-memory')) == (False, True)
        with pytest.raises(KeyError):
            dep.store.scan_page('voc-memory', None)  # a required table missing is still an error
    finally:
        next(deployments, None)


@pytest.mark.parametrize('pk', ['RUN#r1', 'WS#defaults#RUN#r1'])
def test_an_engineering_row_without_the_scope_is_refused_never_prefixed_twice(script, pk):
    """The engine's rewrite: a voc-engineering key without ``WS#default#`` is ``scope_missing``."""
    with pytest.raises(script.copier.ItemRefused) as refused:
        script.copier.copied_item({'pk': pk, 'sk': 'META'}, TABLE, 'engineering', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', '')
    assert (refused.value.family, refused.value.reason) == ('engineering', 'scope_missing')


WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def test_the_rewrite_reaches_every_container_and_only_a_leading_scope(script):
    value = {'a': ['WS#default#X', {'ws/default/k', 'plain'}], 'n': 3, 'mid': 'src/ws/default/k', 'x': 'XWS#default#'}
    assert script._rescoped(value, WS) == {'a': [f'WS#{WS}#X', {f'ws/{WS}/k', 'plain'}], 'n': 3,
                                           'mid': 'src/ws/default/k', 'x': 'XWS#default#'}


@pytest.mark.parametrize(('text', 'moved'), [
    ('not json', 'not json'),
    ('["ws/default/a"]', '["ws/default/a"]'),  # no object: as it is
    ('{"summary": "ws/default/a", "ws": "other"}', '{"summary": "ws/default/a", "ws": "other"}'),  # unchanged: same bytes
    ('{"s3":["ws/default/a"]}', f'{{"s3":["ws/{WS}/a"]}}'),
    ('{"refs":{"s3":"ws/default/a"},"ws":"default"}', f'{{"refs":{{"s3":"ws/default/a"}},"ws":"{WS}"}}'),
    # rewritten in the bus's own form (to_json): keys sorted, compact, non-ASCII escaped
    ('{"ws": "default", "summary": "café"}', f'{{"summary":"caf\\u00e9","ws":"{WS}"}}'),
])
def test_a_bus_json_moves_only_its_ws_and_object_keys(script, text, moved):
    assert script._rescoped_bus_json(text, WS) == moved
