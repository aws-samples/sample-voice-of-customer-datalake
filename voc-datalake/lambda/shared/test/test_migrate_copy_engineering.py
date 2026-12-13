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
    dry_run_on,
    migrate_copy_script,
    redone_families,
    rows_by_key,
    run_copy_step,
)
from shared.test.migrate_scripts_retention import (
    RETENTION_FUNCTION,
    copy_deployment_with_retention,
    table_deployment_with_retention,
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
    yield from table_deployment_with_retention(script, TABLE, [*ROWS, AUDIT, OTHER])


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'engineering', store, HOLDER, apply=apply)


def _moved(dep, pk: str) -> str:
    """Where a source row's partition goes: default's prefix in the scope's place."""
    return f'WS#{dep.ws}#{pk.removeprefix("WS#default#")}'


def _defaults(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, dep.tables[TABLE])


def test_a_dry_run_counts_the_engineering_rows_only_and_writes_nothing(script, deployment):
    report, unchanged = dry_run_on(script, deployment, TABLE, 'engineering', HOLDER)
    assert (report['status'], report.get('outcome'), report.get('families'), unchanged) == (
        'ready', 'would_copy', {'engineering': len(ROWS)}, True)


def test_each_row_moves_to_defaults_id_in_the_scopes_place(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report.get('families') == {
        'engineering': {'read': len(ROWS), 'copied': len(ROWS), 'already': 0, 'changed': 0}}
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
    assert redone_families(script, deployment, TABLE, 'engineering', HOLDER) == {
        'engineering': {'read': len(ROWS), 'copied': 0, 'already': len(ROWS), 'changed': 0}}


@pytest.mark.parametrize('apply', [True, False])
def test_a_deployment_without_the_table_says_so_and_keeps_no_checkpoint(script, apply):
    """voc-engineering exists only with -c engineeringAgents=true: nothing walked and no checkpoint written, so a deploy
    that adds the table later is copied by a rerun, never reported done from a walk of nothing."""
    deployments = copy_deployment_with_retention(script, ())
    dep = next(deployments)
    try:
        report = _run(script, dep.store, apply=apply)
        assert (report['status'], report.get('outcome'), 'families' in report, report.get('workspace_id')) == (
            'ready', 'table_not_deployed', False, dep.ws)
        assert not any(sk.startswith('MIGRATION#voc-engineering') for _pk, sk in rows_by_key(dep.workspaces))
    finally:
        next(deployments, None)


#: voc-retention's ``MIGRATION_DEFAULT_WORKSPACE`` other than default's id (copy_deployment_with_retention's
#: ``migration_default``): unset, and another workspace's id.
NOT_DEFAULTS: tuple[str | None, ...] = (None, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')


@pytest.mark.parametrize('apply', [True, False])
@pytest.mark.parametrize('step', ['engineering', 'engineering-agents'])
@pytest.mark.parametrize('named', NOT_DEFAULTS)
def test_until_the_erasure_walks_defaults_id_the_engineering_steps_refuse(script, step, named, apply):
    """3g3-c slice 2b (TENETS.md D5): before M3's step 7 an erasure by email walks default's id only with
    -c migrationDefault naming it, so the steps that copy the engineering rows under it refuse (a dry run too), copy
    nothing and keep no checkpoint until voc-retention carries it."""
    deployments = copy_deployment_with_retention(script, (), tables={TABLE: ROWS, 'voc-agents': ()},
                                                 migration_default=named)
    dep = next(deployments)
    try:
        report = run_copy_step(script, step, dep.store, HOLDER, apply=apply)
        assert (report['status'], report.get('reason'), report.get('workspace_id')) == (
            'refused', 'erasure_not_ready', dep.ws)
        assert _defaults(dep) == {}
        assert not any(sk.startswith('MIGRATION#') for _pk, sk in rows_by_key(dep.workspaces))
    finally:
        next(deployments, None)


def test_a_deployment_without_the_retention_function_is_refused_too(script):
    """Fail closed: no voc-retention in the stacks reads as no flag."""
    deployments = copy_deployment_with_retention(script, (), tables={TABLE: ROWS}, retention=False)
    dep = next(deployments)
    try:
        assert run_copy_step(script, 'engineering', dep.store, HOLDER).get('reason') == 'erasure_not_ready'
    finally:
        next(deployments, None)


def test_the_step_7_deploys_variable_reaches_default_too(script):
    """After M3's step 7 deploy (-c engineeringWorkspace, the migration's flag dropped) the erasure walks default's id
    by ENGINEERING_WORKSPACE: a rerun of the steps goes on."""
    function = [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': RETENTION_FUNCTION}]
    lambdas = type('Lambda', (), {'get_function_configuration': staticmethod(lambda **_named: {
        'Environment': {'Variables': {'ENGINEERING_WORKSPACE': 'ws_a', 'MIGRATION_DEFAULT_WORKSPACE': 'ws_b'}}})})()
    assert script.erasure_reach(lambdas, function, '') == {'ws_a', 'ws_b'}


def test_engineering_agents_without_voc_engineering_is_not_held(script):
    """No engineering agents, no engineering erasure to wait for: the step copies voc-agents' rows (none here)."""
    deployments = copy_deployment_with_retention(script, (), tables={'voc-agents': ()}, migration_default=None)
    dep = next(deployments)
    try:
        assert run_copy_step(script, 'engineering-agents', dep.store, HOLDER).get('reason') != 'erasure_not_ready'
    finally:
        next(deployments, None)


def test_the_flag_is_read_from_the_retention_function_by_its_name(script):
    """store_for finds voc-retention among the stacks' functions by its physical name (the prefix's form), never a
    function whose name only begins with it (voc-retention-schedule's target is the worker itself)."""
    def answering() -> object:
        return type('Lambda', (), {'get_function_configuration': staticmethod(
            lambda FunctionName: {'Environment': {'Variables': {'MIGRATION_DEFAULT_WORKSPACE': FunctionName}}})})()

    function = [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': RETENTION_FUNCTION}]
    other = [{'ResourceType': 'AWS::Lambda::Function',
              'PhysicalResourceId': 'voc-retention-sweep-111122223333-us-east-1'},
             {'ResourceType': 'AWS::SQS::Queue', 'PhysicalResourceId': RETENTION_FUNCTION}]
    assert script.erasure_reach(answering(), function, '') == {RETENTION_FUNCTION}
    assert script.erasure_reach(answering(), other, '') == frozenset()
    assert script.erasure_reach(answering(), function, 'b') == frozenset()
    prefixed = [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': f'b-{RETENTION_FUNCTION}'}]
    assert script.erasure_reach(answering(), prefixed, 'b') == {f'b-{RETENTION_FUNCTION}'}


def test_a_function_without_variables_reads_as_no_flag(script):
    lambdas = type('Lambda', (), {'get_function_configuration': staticmethod(lambda **_named: {})})()
    function = [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': RETENTION_FUNCTION}]
    assert script.erasure_reach(lambdas, function, '') == frozenset()


def test_only_a_table_the_deployment_may_leave_out_is_not_deployed(script):
    deployments = copy_deployment_with_retention(script, ())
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
