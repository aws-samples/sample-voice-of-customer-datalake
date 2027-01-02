"""voc-retention: an erasure by email takes the person's id off the engineering agents' knowledge packs, in place
(8.00.00, G70's last part; TENETS.md D5; jobs/retention/engineering_knowledge.py, after engineering_actors.py's walk).

Before 8.00.00 no walk read a connection's partition (``WS#<scope>#REPO#<connection>``), so a knowledge pack's version
row kept its author (an administrator's edit), approver and rejecter, its log rows who approved or rejected it, and the
tenets' and agent docs' rows beside them who decided, accepted or approved them, each the person's sub, after a
completed erasure. End to end in moto, the rows written as engineering/knowledge/store.py writes them (an approval and
a rejection through ``PackStore`` itself):

- each value that is one of the person's subs is the erased marker, in every connection the scope lists (a removed one
  too), counted in ``engineering_actors_cleared``; every other value, status, time and sort key is kept, another
  person's approval or rejection too, and no new version is published (the counter is unchanged, no row is added);
- a rejection's typed reason (the version row's ``rejected_reason``, its log row's ``reason``) loses the erased address
  itself, case-insensitively, counted in ``free_text_redacted``; a version row's own ``reason`` and every other text
  are kept;
- a workspace's own erasure reaches its own packs and never the deployment's (D8);
- every call it makes falls under its grants (lib/stacks/retention-engineering-knowledge.ts), whose lists are the
  module's;
- (stream A4) the log rows a decision writes since 8.00.00 are in the connection's knowledge audit partition
  (``WS#<scope>#AUDIT#engineering#knowledge#<connection>``), the person by their sub alone and no typed reason: the
  erasure reads and writes nothing there (the audit-row guard lets no role change them); the log rows written before,
  in the connection's partition (written here as the stores wrote them then), are still rewritten.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from engineering.knowledge.store import Actor, PackStore, knowledge_log_pk
from engineering.knowledge.tenets import TenetsStore
from engineering.workspace.layout import encode_package
from engineering.workspace.store import WorkspaceStore
from jobs.retention import engineering_knowledge, handler
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import matches, named, partition_of, recorded
from jobs.retention.test.test_engineering_actor_erasure import CLEARED, ERASED, dana_and_oscar
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    AGENTS_TABLE,
    ENGINEERING_TABLE,
    RETENTION_WORKER,
    _erase,
    _ts_list,
    _ts_partitions,
)
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job
from jobs.retention.test.test_workspace_erasure import WS

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

KNOWLEDGE_POLICY: Final = RETENTION_WORKER.with_name('retention-engineering-knowledge.ts')
LIVE, REMOVED = 'c-live', 'c-removed'
PACKAGE: Final = 'lambda/shared'
#: The pack's rows' sort keys, as store.py builds them from the package's key segment.
COUNTER: Final = f'KPACK#{encode_package(PACKAGE)}'
V1, V2 = f'{COUNTER}#000001', f'{COUNTER}#000002'
APPROVED_V1: Final = f'KPACKLOG#{encode_package(PACKAGE)}#000001#approved'
REJECTED_V1, REJECTED_V2 = (f'KPACKLOG#{encode_package(PACKAGE)}#{v:06d}#rejected' for v in (1, 2))
SHA: Final = 'a' * 40
CREATED: Final = '2026-11-21T09:00:00+00:00'

#: The packs' object store for a test that reads and writes no object (no S3 client: any object call fails).
NO_OBJECTS: Final = WorkspaceStore(None, 'no-objects')

def _connection(eng: Mapping[str, Any], scope: str, connection: str, *, removed: bool = False) -> None:
    """A connection's row as engineering/connectors/connections.py keeps it (a removed one keeps its row)."""
    eng['agents'].put_item(Item={'pk': f'CONNECTIONS#{scope}', 'sk': f'CONNECTION#{connection}', 'host': 'github',
                                 'repo': 'example-air/app', **({'removed': True} if removed else {})})


def _version(eng: Mapping[str, Any], scope: str, connection: str, version: int, author: str, kind: str,
             base_version: int = 0) -> None:
    """A draft as ``PackStore.publish`` writes it: the counter's ``ADD versions``, then the version row."""
    pk = engineering_knowledge.repo_partition(scope, connection)
    eng['engineering'].update_item(Key={'pk': pk, 'sk': COUNTER}, UpdateExpression='ADD versions :one',
                                   ExpressionAttributeValues={':one': 1})
    eng['engineering'].put_item(Item={
        'pk': pk, 'sk': f'{COUNTER}#{version:06d}', 'package': PACKAGE, 'version': version,
        'status': 'draft', 'author': author, 'author_kind': kind, 'reason': 'edit' if kind == 'person' else 'refresh',
        'built_from': SHA, 'base_version': base_version, 'created_at': CREATED, 'flagged': 0})


def _old_log(eng: Mapping[str, Any], scope: str, connection: str, sk: str, **fields: Any) -> None:
    """A pack's log row as the store wrote it before 8.00.00 (stream A4): in the connection's own partition, where a
    decision since writes it in the knowledge audit partition."""
    eng['engineering'].put_item(Item={'pk': engineering_knowledge.repo_partition(scope, connection), 'sk': sk,
                                      'at': CREATED, **fields})


def _packs(eng: Mapping[str, Any], scope: str, dana: str, oscar: str) -> None:
    """In ``scope``: the live connection's version 1 (an agent's refresh) approved by Dana, version 2 (Dana's edit)
    rejected by Oscar; the removed connection's version 1 (Dana's edit) rejected by Dana; and the live connection's
    tenets and agent docs decided, accepted and approved by Dana. Each decision's log row both as the store writes it
    now (the audit partition) and as it wrote it before 8.00.00 (the connection's partition)."""
    store = PackStore(eng['client'], ENGINEERING_TABLE, workspace=NO_OBJECTS)   # (no object read or written here)
    _connection(eng, scope, LIVE)
    _connection(eng, scope, REMOVED, removed=True)
    _version(eng, scope, LIVE, 1, 'agent-01JE0000000000000000000001', 'agent')
    store.approve(scope, LIVE, PACKAGE, 1, Actor(dana, 'person', admin=True))
    _version(eng, scope, LIVE, 2, dana, 'person', base_version=1)
    store.reject(scope, LIVE, PACKAGE, 2, Actor(oscar, 'person', admin=True), 'Too broad')
    _version(eng, scope, REMOVED, 1, dana, 'person')
    store.reject(scope, REMOVED, PACKAGE, 1, Actor(dana, 'person', admin=True), 'Wrong package')
    _old_log(eng, scope, LIVE, APPROVED_V1, by=dana, version=1)
    _old_log(eng, scope, LIVE, REJECTED_V2, by=oscar, version=2, reason='Too broad')
    _old_log(eng, scope, REMOVED, REJECTED_V1, by=dana, version=1, reason='Wrong package')
    pk = engineering_knowledge.repo_partition(scope, LIVE)
    for row in ({'sk': 'TENETS', 'versions': 1, 'accepted_version': 1, 'accepted_by': dana},
                {'sk': 'TENETS#000001', 'status': 'accepted', 'author': 'agent-01JE0000000000000000000002',
                 'decided_by': dana},
                {'sk': 'TENETSLOG#000001#accepted', 'event': 'accepted', 'by': dana, 'at': CREATED},
                {'sk': 'KDOCSLOG#000001', 'version': 1, 'approved_by': dana, 'source': f'{PACKAGE}@v1'}):
        eng['engineering'].put_item(Item={'pk': pk, **row})


def _rows(eng: Mapping[str, Any], scope: str, connection: str, *, audit: bool = False) -> dict[str, dict[str, Any]]:
    """Every row of the connection's partition (``audit``: of its knowledge audit partition), by its sort key."""
    pk = knowledge_log_pk(scope, connection) if audit else engineering_knowledge.repo_partition(scope, connection)
    found = eng['engineering'].query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']
    return {str(row['sk']): row for row in found}


def _audit(eng: Mapping[str, Any], scope: str) -> dict[str, dict[str, dict[str, Any]]]:
    return {connection: _rows(eng, scope, connection, audit=True) for connection in (LIVE, REMOVED)}


#: Where Dana is on the rows ``_packs`` writes: (connection, sort key, attribute).
DANA_ON: Final = ((LIVE, V1, 'approved_by'), (LIVE, APPROVED_V1, 'by'), (LIVE, V2, 'author'),
                  (REMOVED, V1, 'author'), (REMOVED, V1, 'rejected_by'), (REMOVED, REJECTED_V1, 'by'),
                  (LIVE, 'TENETS', 'accepted_by'),
                  (LIVE, 'TENETS#000001', 'decided_by'), (LIVE, 'TENETSLOG#000001#accepted', 'by'),
                  (LIVE, 'KDOCSLOG#000001', 'approved_by'))


def _assert_erased(before: Mapping[str, Mapping[str, Mapping[str, Any]]],
                   after: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> None:
    """Each of ``DANA_ON`` is the marker, and nothing else of any row moved (no row added or removed)."""
    for connection in (LIVE, REMOVED):
        assert set(after[connection]) == set(before[connection]), connection
    expected = {connection: {sk: dict(row) for sk, row in rows.items()} for connection, rows in before.items()}
    for connection, sk, attribute in DANA_ON:
        expected[connection][sk][attribute] = ERASED
    assert after == expected


class TestTheDeploymentsErasure:
    def test_the_person_s_id_is_the_marker_on_every_pack_row_and_nothing_else_moves(self, aws, engineering,
                                                                                   worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _packs(engineering, 'default', dana, oscar)
        before = {connection: _rows(engineering, 'default', connection) for connection in (LIVE, REMOVED)}
        assert before[LIVE][V2]['rejected_by'] == oscar
        logged = _audit(engineering, 'default')
        # (stream A4) the decisions' log rows since: the person by their sub alone, no reason
        assert (logged[LIVE][APPROVED_V1]['by'], logged[REMOVED][REJECTED_V1]['by']) == (dana, dana)
        assert 'reason' not in logged[REMOVED][REJECTED_V1]

        assert _erase(aws, worker_context)['status'] == 'completed'

        after = {connection: _rows(engineering, 'default', connection) for connection in (LIVE, REMOVED)}
        _assert_erased(before, after)
        assert _audit(engineering, 'default') == logged   # (nothing there moves)
        assert after[LIVE][COUNTER]['versions'] == 2   # (no version published)
        assert after[LIVE][REJECTED_V2]['by'] == oscar
        assert _job(aws)[CLEARED] == len(DANA_ON)

    def test_a_rerun_changes_nothing(self, aws, engineering, worker_context):
        from jobs.retention.test.test_engineering_erasure import SECOND_JOB
        dana, oscar = dana_and_oscar(engineering)
        _packs(engineering, 'default', dana, oscar)
        _erase(aws, worker_context)
        once = {connection: _rows(engineering, 'default', connection) for connection in (LIVE, REMOVED)}

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert {connection: _rows(engineering, 'default', connection) for connection in (LIVE, REMOVED)} == once
        assert _job(aws, SECOND_JOB).get(CLEARED, 0) == 0

    def test_every_call_is_one_its_grants_allow(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _packs(engineering, 'default', dana, oscar)
        source = KNOWLEDGE_POLICY.read_text(encoding='utf-8')
        connections, repos = _ts_partitions('connections'), _ts_partitions('repos')
        connection_reads = set(_ts_list(source, 'KNOWLEDGE_CONNECTION_ATTRIBUTES'))
        person_attributes = set(_ts_list(source, 'KNOWLEDGE_PERSON_ATTRIBUTES'))

        with recorded(engineering['client'], ENGINEERING_TABLE) as raw, \
                recorded(aws['aggregates'].meta.client, ENGINEERING_TABLE) as resource, \
                recorded(engineering['client'], AGENTS_TABLE) as raw_agents, \
                recorded(aws['aggregates'].meta.client, AGENTS_TABLE) as agents:
            _erase(aws, worker_context)

        # (The agents' memory keys its repository partitions ``WS#<scope>#AMEM#REPO#…``: the memory erasure's own.)
        on_repos = [(op, request) for op, request in [*raw, *resource]
                    if '#REPO#' in str(request) and '#AMEM#' not in str(request)]
        # (8.00.00, stream R3D: the notes walk reads the connections' partitions whole for the administrators' names,
        # under its own grant, test_engineering_notes_erasure.py; this walk's is the listing of the connection rows)
        on_connections = [(op, request) for op, request in [*raw_agents, *agents] if 'CONNECTIONS#' in str(request)
                          and any(value in ('CONNECTION#', {'S': 'CONNECTION#'})
                                  for value in (request.get('ExpressionAttributeValues') or {}).values())]
        assert {op for op, _ in on_repos} == {'Query', 'UpdateItem'}
        assert [op for op, _ in on_connections]
        assert {op for op, _ in on_connections} == {'Query'}
        for op, request in on_repos:
            assert matches(partition_of(request), repos), request
            assert named(request) <= person_attributes, named(request)
            assert request.get('ReturnValues', 'NONE') == 'NONE'
            assert op == 'UpdateItem' or request['Select'] == 'SPECIFIC_ATTRIBUTES'
        for _op, request in on_connections:
            assert matches(partition_of(request), connections), request
            assert named(request) <= connection_reads, named(request)
            assert request['Select'] == 'SPECIFIC_ATTRIBUTES'


def _a_third_version(engineering: Mapping[str, Any]) -> tuple[str, PackStore]:
    """The deployment's packs (``_packs``) with an agent's version 3 on the live connection, to reject: the rejecter
    (Oscar) and the store."""
    dana, oscar = dana_and_oscar(engineering)
    _packs(engineering, 'default', dana, oscar)
    _version(engineering, 'default', LIVE, 3, 'agent-01JE0000000000000000000003', 'agent', base_version=1)
    return oscar, PackStore(engineering['client'], ENGINEERING_TABLE, workspace=NO_OBJECTS)


class TestARejectionsReason:
    """(8.00.00, G90's rule on K3c's walk) The free text a rejection keeps: the address goes, the rest stays."""

    def test_the_address_leaves_the_reason_on_the_version_and_its_log_row(self, aws, engineering, worker_context):
        oscar, store = _a_third_version(engineering)
        typed = f'Asked by {ADDRESS.upper()}: too broad, see {ADDRESS}.'
        store.reject('default', LIVE, PACKAGE, 3, Actor(oscar, 'person', admin=True), typed)
        v3, logged = f'{COUNTER}#000003', f'KPACKLOG#{encode_package(PACKAGE)}#000003#rejected'
        # (the rejection's audit row since stream A4 keeps no reason; its log row as written before 8.00.00 did)
        assert 'reason' not in _rows(engineering, 'default', LIVE, audit=True)[logged]
        _old_log(engineering, 'default', LIVE, logged, by=oscar, version=3, reason=typed)
        before = _rows(engineering, 'default', LIVE)
        assert before[v3]['rejected_reason'] == before[logged]['reason'] == typed

        assert _erase(aws, worker_context)['status'] == 'completed'

        after = _rows(engineering, 'default', LIVE)
        cleaned = 'Asked by [removed]: too broad, see [removed].'
        assert (after[v3]['rejected_reason'], after[logged]['reason']) == (cleaned, cleaned)
        # The rejecter is another person, and a version row's own reason is never typed: both stay.
        assert (after[v3]['rejected_by'], after[logged]['by'], after[v3]['reason']) == (oscar, oscar, 'refresh')
        assert after[V2]['rejected_reason'] == before[V2]['rejected_reason'] == 'Too broad'
        assert _job(aws)['free_text_redacted'] == 2

    def test_a_rerun_finds_nothing_left_to_rewrite(self, aws, engineering, worker_context):
        from jobs.retention.test.test_engineering_erasure import SECOND_JOB
        oscar, store = _a_third_version(engineering)
        store.reject('default', LIVE, PACKAGE, 3, Actor(oscar, 'person', admin=True), f'Ask {ADDRESS}')
        _erase(aws, worker_context)
        once = _rows(engineering, 'default', LIVE)

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert _rows(engineering, 'default', LIVE) == once
        assert _job(aws, SECOND_JOB).get('free_text_redacted', 0) == 0


class TestATenetsDecisionsReason:
    """(8.00.00, stream A5) A tenets decision's reason, typed by the administrator who decided (tenets.py
    ``_decision``): the address leaves it on the version row and on a log row of before 8.00.00; the decision's audit row
    since, which holds no reason, is left as written."""

    def test_the_address_leaves_the_reason_on_the_version_and_an_old_log_row(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _packs(engineering, 'default', dana, oscar)
        tenets = TenetsStore(engineering['client'], ENGINEERING_TABLE)
        record = {'tenets': [{'id': 'T1', 'title': 'Fail closed', 'statement': 'An unknown state refuses.'}]}
        draft = tenets.draft('default', LIVE, record, author=Actor('understander-1', 'agent', connection=LIVE),
                             run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB')
        assert draft is not None
        typed = f'Not ours, ask {ADDRESS}.'
        tenets.reject('default', LIVE, draft.version, Actor(oscar, 'person', admin=True), typed)
        version, logged = f'TENETS#{draft.version:06d}', f'TENETSLOG#{draft.version:06d}#rejected'
        audit = _rows(engineering, 'default', LIVE, audit=True)[logged]
        assert 'reason' not in audit
        _old_log(engineering, 'default', LIVE, f'TENETSLOG#{draft.version:06d}#rejected_before', event='rejected',
                 by=oscar, reason=typed)
        assert _rows(engineering, 'default', LIVE)[version]['reason'] == typed

        assert _erase(aws, worker_context)['status'] == 'completed'

        after = _rows(engineering, 'default', LIVE)
        cleaned = 'Not ours, ask [removed].'
        assert (after[version]['reason'], after[f'TENETSLOG#{draft.version:06d}#rejected_before']['reason']) == (
            cleaned, cleaned)
        assert (after[version]['decided_by'], _rows(engineering, 'default', LIVE, audit=True)[logged]) == (oscar, audit)
        assert _job(aws)['free_text_redacted'] == 2


class TestAWorkspacesOwnErasure:
    def test_it_reaches_its_own_packs_and_never_the_deployment_s(self, aws, engineering, worker_context):
        dana, oscar = dana_and_oscar(engineering)
        _packs(engineering, WS, dana, oscar)
        _packs(engineering, 'default', dana, oscar)
        before = {scope: {connection: _rows(engineering, scope, connection) for connection in (LIVE, REMOVED)}
                  for scope in (WS, 'default')}
        _list_workspace(aws, WS, 'Acme')

        assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'

        _assert_erased(before[WS], {connection: _rows(engineering, WS, connection) for connection in (LIVE, REMOVED)})
        assert {connection: _rows(engineering, 'default', connection)
                for connection in (LIVE, REMOVED)} == before['default']
        assert workspace_job_row(aws)[CLEARED] == len(DANA_ON)


def test_the_walk_s_lists_are_the_grants_and_the_store_s():
    """The retention bundle holds no knowledge module: the attributes the walk reads and writes are the policy's, the
    partitions the grants name are the ones the walk builds, and the rows' person fields are the store's."""
    from engineering.knowledge import docs, store, tenets
    source = KNOWLEDGE_POLICY.read_text(encoding='utf-8')
    assert _ts_list(source, 'KNOWLEDGE_PERSON_ATTRIBUTES') == ['pk', 'sk', *engineering_knowledge.REPO_FIELDS,
                                                               *engineering_knowledge.TEXT_FIELDS]
    assert _ts_list(source, 'KNOWLEDGE_CONNECTION_ATTRIBUTES') == ['pk', 'sk']
    scopes = erasure.ERASURE_GRANT_SCOPES
    assert _ts_partitions('connections') == [f'CONNECTIONS#{scope}' for scope in scopes]
    assert _ts_partitions('repos') == [f'{engineering_knowledge.repo_partition(scope, "")}*' for scope in scopes]
    assert engineering_knowledge.repo_partition('default', LIVE) == store.repo_pk('default', LIVE)
    for field in ('author', 'approved_by', 'rejected_by', 'rejected_reason', 'reason'):
        assert field in store.PackVersion.__dataclass_fields__
    assert 'decided_by' in tenets.TenetsVersion.__dataclass_fields__
    assert 'accepted_by' in tenets.TenetsHead.__dataclass_fields__
    assert 'approved_by' in docs.RecordedRendering.__dataclass_fields__
