"""voc-retention: an erasure by email reaches every workspace's engineering data (8.00.00 per workspace; TENETS.md D5
and D8; jobs/retention/engineering_scopes.py).

Since 8.00.00 every workspace has its own engineering agents, keyed by its id. In moto, with the deployment's scope
``default`` and two listed workspaces A and B, each holding a person's ended run (they started it; its objects; one
citing their review) and a memory of theirs:

- the deployment's erasure by email reaches all three scopes: each run's starter cleared, its objects gone (the
  manifest kept), the erased review's id out of the run citing it, each memory erased; the counters count each one,
  and the same handed over at every step;
- A's own erasure reaches A's alone (its memory refusal A's own), and leaves B's and the deployment's as they were;
- a walk stepped by hand through JSON hand-overs, one listing row a page, takes every scope once, in order: the
  lineage marks' and the memory's.
"""
from __future__ import annotations

import json
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.agent_memory import erasure as memory_erasure
from jobs.retention import agent_memory, engineering_lineage, engineering_scopes, handler, runs, workspaces
from jobs.retention.directory import cognito_directory
from jobs.retention.engineering_actors import ERASED_ACTOR
from jobs.retention.test import test_engineering_erasure as base
from jobs.retention.test.conftest import put_feedback
from jobs.retention.test.test_engineering_erasure import ADDRESS, _account, _erase, _rows
from jobs.retention.test.test_engineering_erasure_scopes import _left_under, _remember, _to_the_end
from jobs.retention.test.test_named_workspace_erasure import _job, _job_row
from jobs.retention.test.test_participant_erasure import _matches, recorded_calls
from jobs.retention.test.test_workspace_erasure import JOB_ID, WS, WS_TWO, put_workspace_feedback
from shared.platform_workspaces import LISTING_PK
from shared.retention import (
    AGENT_MEMORY_COUNTER,
    AGENT_MEMORY_REFUSED_COUNTER,
    ENGINEERING_ACTORS_COUNTER,
    ENGINEERING_MARK_COUNTER,
    ENGINEERING_OBJECTS_COUNTER,
    ERASURE_JOB_PK,
)

#: voc-engineering, voc-agents, a user pool and voc-eng-workspace, the handler pointed at them.
engineering = base.engineering

WS_A: Final = WS
WS_B: Final = WS_TWO
DEPLOYMENT: Final = 'default'
SCOPES: Final = (DEPLOYMENT, WS_A, WS_B)
#: One ended run per scope (made-up ULIDs).
RUNS: Final = {DEPLOYMENT: '01JF1000000000000000000001', WS_A: '01JF1000000000000000000002',
               WS_B: '01JF1000000000000000000003'}


#: The engineering erasure's partitions (beside ``ISSUE_RUN#`` and the audit rows): a runs list, a run, the memory.
_ENGINEERING_PARTS: Final = ('#RUNLIST#', '#RUN#', '#AMEM#')


def _listed(aws: dict[str, Any], *ids: str) -> None:
    """The platform's listing rows of ``ids`` (shared/platform_workspaces.py: sorted by name, then id)."""
    for n, ws in enumerate(ids):
        aws['workspaces'].put_item(Item={'pk': LISTING_PK, 'sk': f'Team {n}#{ws}', 'workspace_id': ws,
                                         'created_at': '2026-11-01T00:00:00+00:00'})


def _run(engineering_tables: dict[str, Any], scope: str, started_by: str, ids: list[str]) -> dict[str, str]:
    """An ended run of ``scope`` the person started, citing ``ids``, and its runs-list row (runtime/runs.py's keys)."""
    run_id = RUNS[scope]
    meta = {'pk': f'WS#{scope}#RUN#{run_id}', 'sk': 'META'}
    engineering_tables['engineering'].put_item(Item={**meta, 'run_id': run_id, 'status': 'done',
                                                     'started_by': started_by,
                                                     'feedback': {'ids': ids, 'count': len(ids), 'category': 'billing'}})
    engineering_tables['engineering'].put_item(Item={'pk': f'WS#{scope}#RUNLIST#2026-11',
                                                     'sk': f'RUN#2026-11-20T09:00:00Z#{run_id}', 'run_id': run_id})
    return meta


def _objects(aws: dict[str, Any], scope: str) -> str:
    """A transcript and the kept manifest of the scope's run in voc-eng-workspace; the manifest's key."""
    prefix = f'ws/{scope}/runs/{RUNS[scope]}/'
    manifest = f'{prefix}_manifest/v1.json'
    for key in (f'{prefix}fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl', manifest):
        aws['s3'].put_object(Bucket=base.ENGINEERING_BUCKET, Key=key, Body=b'{}')
    return manifest


def _seed(aws: dict[str, Any], engineering_tables: dict[str, Any]) -> tuple[str, dict[str, dict[str, str]], dict[str, str]]:
    """The person (their verified account), in every scope a run they started, its objects and a memory of theirs;
    A's run also cites their review in A, the deployment's their review in the deployment. The sub, the runs' keys and
    the manifests."""
    _listed(aws, WS_A, WS_B)
    dana = _account(engineering_tables, ADDRESS)
    put_feedback(aws, 'fb_deployment', metadata={'email': ADDRESS})
    put_workspace_feedback(aws, WS_A, 'fb_a', metadata={'email': ADDRESS})
    cited = {DEPLOYMENT: ['fb_deployment', 'fb_kept'], WS_A: ['fb_a', 'fb_kept'], WS_B: ['fb_kept']}
    metas = {scope: _run(engineering_tables, scope, dana, cited[scope]) for scope in SCOPES}
    manifests = {scope: _objects(aws, scope) for scope in SCOPES}
    for scope in SCOPES:
        _remember(engineering_tables, scope, dana)
    return dana, metas, manifests


def _meta(engineering_tables: dict[str, Any], key: dict[str, str]) -> dict[str, Any]:
    return engineering_tables['engineering'].get_item(Key=key)['Item']


def _deployment_job(aws: dict[str, Any]) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']


def _assert_reached(aws, engineering_tables, dana, metas, manifests, scope: str) -> None:
    assert _meta(engineering_tables, metas[scope])['started_by'] == ERASED_ACTOR, scope
    assert _left_under(aws, scope) == {manifests[scope]: 1}, scope
    assert _rows(engineering_tables, memory_erasure.person_partition(scope, dana)) == [], scope


def _assert_untouched(aws, engineering_tables, dana, metas, scope: str) -> None:
    assert _meta(engineering_tables, metas[scope])['started_by'] == dana, scope
    assert len(_left_under(aws, scope)) == 2, scope
    assert _rows(engineering_tables, memory_erasure.person_partition(scope, dana)) != [], scope


class TestTheDeploymentsErasure:
    def test_it_reaches_the_deployments_and_every_listed_workspaces_engineering_data(self, aws, engineering,
                                                                                    worker_context):
        dana, metas, manifests = _seed(aws, engineering)

        assert _erase(aws, worker_context)['status'] == 'completed'

        for scope in SCOPES:
            _assert_reached(aws, engineering, dana, metas, manifests, scope)
        assert _meta(engineering, metas[DEPLOYMENT])['feedback']['ids'] == ['fb_kept']
        assert _meta(engineering, metas[WS_A])['feedback']['ids'] == ['fb_kept']
        assert _meta(engineering, metas[WS_B])['feedback']['ids'] == ['fb_kept']

    def test_the_counters_count_each_scope(self, aws, engineering, worker_context):
        """One starter cleared and one transcript erased per scope, the two runs citing an erased review marked, the
        person erased from the memory once (whatever the scopes it was in)."""
        _seed(aws, engineering)

        assert _erase(aws, worker_context)['status'] == 'completed'

        job = _deployment_job(aws)
        assert (job[ENGINEERING_ACTORS_COUNTER], job[ENGINEERING_OBJECTS_COUNTER], job[ENGINEERING_MARK_COUNTER],
                job[AGENT_MEMORY_COUNTER]) == (3, 3, 2, 1)

    def test_handed_over_at_every_step_it_reaches_every_scope_the_same(self, aws, engineering, worker_context,
                                                                       invoke_mock):
        dana, metas, manifests = _seed(aws, engineering)

        with patch.object(workspaces, 'ID_PAGE', 1):
            invocations = _to_the_end(base.erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=base.BASIS),
                                      worker_context, invoke_mock)

        assert invocations > 1
        for scope in SCOPES:
            _assert_reached(aws, engineering, dana, metas, manifests, scope)
        job = _deployment_job(aws)
        assert (job['status'], job[ENGINEERING_ACTORS_COUNTER], job[ENGINEERING_MARK_COUNTER]) == ('completed', 3, 2)

    def test_the_default_workspaces_id_among_its_scopes_is_walked_once(self, aws, engineering, worker_context):
        """Listed, but already a deployment scope (``walked_scopes``: M2's copies under default's id): its run is
        cleared once (the counter one per scope)."""
        dana, metas, manifests = _seed(aws, engineering)

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', (DEPLOYMENT, WS_A)):
            assert _erase(aws, worker_context)['status'] == 'completed'

        for scope in SCOPES:
            _assert_reached(aws, engineering, dana, metas, manifests, scope)
        assert _deployment_job(aws)[ENGINEERING_ACTORS_COUNTER] == 3

    def test_every_engineering_call_over_the_workspaces_is_one_the_grants_allow(self, aws, engineering,
                                                                               worker_context):
        """LOCKSTEP with lib/utils/migration-default.ts ``erasureScopesOf`` (``default`` and any one workspace id): each
        call the deployment's erasure makes on the engineering erasure's keys (the issue claims, the runs lists and
        runs, the memory and its audit rows; the people fields' agents and workflows are person_fields.py's, pinned
        apart) over A and B falls under a key the retention role is granted for that action."""
        _seed(aws, engineering)
        grants = base._engineering_grants()

        with recorded_calls(aws, engineering['client']) as calls:
            assert _erase(aws, worker_context)['status'] == 'completed'

        reached = [(table, action, key) for action, table, keys in calls
                   if table in (base.ENGINEERING_TABLE, base.AGENTS_TABLE) for key in keys
                   if key.startswith(('ISSUE_RUN#', 'AUDIT#')) or any(part in key for part in _ENGINEERING_PARTS)]
        assert {key.split('#')[1] for _table, _action, key in reached if key.startswith('WS#')} >= {DEPLOYMENT, WS_A,
                                                                                                    WS_B}
        assert [(table, action, key) for table, action, key in reached
                if not any(_matches(pattern, key) for pattern in grants.get((table, action), []))] == []


class TestAWorkspacesOwnErasure:
    def test_it_reaches_its_own_engineering_data_and_leaves_the_others(self, aws, engineering, worker_context):
        dana, metas, manifests = _seed(aws, engineering)

        result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=WS_A), worker_context)

        assert result['status'] == 'completed'
        _assert_reached(aws, engineering, dana, metas, manifests, WS_A)
        assert _meta(engineering, metas[WS_A])['feedback']['ids'] == ['fb_kept']
        for scope in (DEPLOYMENT, WS_B):
            _assert_untouched(aws, engineering, dana, metas, scope)
        assert _meta(engineering, metas[DEPLOYMENT])['feedback']['ids'] == ['fb_deployment', 'fb_kept']
        job = _job_row(aws, WS_A)
        assert (job[ENGINEERING_ACTORS_COUNTER], job[ENGINEERING_OBJECTS_COUNTER], job[ENGINEERING_MARK_COUNTER]) == (
            1, 1, 1)

    def test_its_memory_refusal_is_its_own_scopes(self, aws, engineering, worker_context):
        """The deployment-wide refusal is the deployment's erasure's: A's job refuses the person to A's memory alone
        (erasure.py ``tombstone_sks``), so B's memory may learn them again (D8)."""
        dana, _metas, _manifests = _seed(aws, engineering)

        handler.handle_event(_job(aws, 'email', ADDRESS, ws=WS_A), worker_context)

        refused = {row['sk'] for row in _rows(engineering, memory_erasure.TOMBSTONE_PK)}
        assert refused == {memory_erasure.tombstone_sks(WS_A, dana)[1]}
        store = base._memory_store(engineering, {dana})
        assert store._erased(WS_A, dana)
        assert not store._erased(WS_B, dana)


# ── The walk's order across hand-overs ────────────────────────────────────────────────────────────────────────────

def _through_json(cursor: dict[str, Any] | None) -> dict[str, Any] | None:
    return None if cursor is None else json.loads(json.dumps(cursor))


def _first_seen(scopes: list[str]) -> list[str]:
    """``scopes`` with each run of repeats folded into one: the order the walk took them in."""
    return [scope for n, scope in enumerate(scopes) if n == 0 or scopes[n - 1] != scope]


class TestEachScopeOnceAcrossHandOvers:
    @pytest.fixture
    def listed(self, aws) -> None:
        _listed(aws, WS_A, WS_B)

    @pytest.mark.usefixtures('listed')
    def test_the_lineage_walk_takes_every_scope_once_in_order(self, aws, engineering):
        run = {**runs.new_run({}, 'erase'), 'erased_sources': ['web']}
        tables = {'engineering': engineering['engineering'], 'agents': engineering['agents'],
                  'aggregates': aws['aggregates'], 'workspace_members': aws['workspaces']}
        walker = engineering_lineage.EngineeringLineage(run, tables)
        walked: list[str] = []
        real = walker._scope_step

        def spied(scope: str, here: dict[str, Any]) -> dict[str, Any] | None:
            walked.append(scope)
            return real(scope, here)

        with patch.object(workspaces, 'ID_PAGE', 1), patch.object(walker, '_scope_step', spied):
            cursor = walker.step(None)
            for _step in range(200):
                if cursor is None:
                    break
                cursor = walker.step(_through_json(cursor))

        assert cursor is None
        assert _first_seen(walked) == list(SCOPES)

    @pytest.mark.usefixtures('listed')
    def test_the_memory_walk_takes_every_scope_once_in_order(self, aws, engineering):
        dana = _account(engineering, ADDRESS)
        run = {**runs.new_run({}, 'erase'), 'field': 'email', 'job_id': JOB_ID, 'legal_basis': base.BASIS,
               'started_by_sub': 'sub-admin'}
        tables = {'aggregates': aws['aggregates'], 'engineering': engineering['engineering'],
                  'workspace_members': aws['workspaces']}
        eraser = agent_memory.AgentMemoryEraser(run, tables, ADDRESS,
                                                cognito_directory(engineering['cognito'], engineering['pool']),
                                                client=engineering['client'])
        walked: list[str] = []
        real = agent_memory.erase_person_page

        def spied(client: Any, table: str, ws: str, person: str, **named: Any) -> memory_erasure.Page:
            assert person == dana
            if not walked or walked[-1] != ws:   # (8.01.00, G74: one page a step, a scope's pages in a row)
                walked.append(ws)
            return real(client, table, ws, person, **named)

        with patch.object(workspaces, 'ID_PAGE', 1), patch.object(agent_memory, 'erase_person_page', spied):
            cursor = eraser.step(None)
            for _step in range(50):
                if cursor is None:
                    break
                cursor = eraser.step(_through_json(cursor))

        assert cursor is None
        assert walked == list(SCOPES)
        assert run.get(AGENT_MEMORY_REFUSED_COUNTER) == 1   # (held in no scope: refused once, whatever the scopes)

    def test_a_carried_listed_position_naming_a_fixed_scope_is_refused(self):
        """A hand-over's listed page whose first workspace is one of the fixed scopes never walks it twice."""
        with patch.object(engineering_lineage, 'ERASURE_SCOPES', (DEPLOYMENT, WS_A)), \
                pytest.raises(ValueError, match='scope position'):
            engineering_scopes.current({'mode': 'erase'}, engineering_lineage.walked_scopes(),
                                       {engineering_scopes.LISTED: {'ws': [WS_A], 'listing_done': True, 'at': {}}},
                                       erasure=True)

    def test_a_workspaces_job_carries_no_position_past_its_own(self):
        """A workspace's own job walks its own id alone: a carried listed or named position is refused."""
        run = {'mode': 'erase', 'workspace_id': WS_A}
        fixed = engineering_lineage.fixed_scopes(run)
        assert fixed == (WS_A,)
        for position in ({engineering_scopes.LISTED: {'ws': [WS_B], 'listing_done': True, 'at': {}}},
                         {engineering_scopes.NAMED: 0}, {engineering_scopes.FIXED: 1}):
            with pytest.raises(ValueError, match='scope position'):
                engineering_scopes.current(run, fixed, position, erasure=True)

    def test_a_window_walks_the_workspaces_it_deleted_in_not_the_listing(self):
        """A retention window's lineage walks the workspaces whose items it deleted (``NAMED``), each once and never a
        fixed scope; past the run's list (``LINEAGE_ALL``) the listing."""
        run = {'mode': 'retention', runs.LINEAGE_WORKSPACES: [WS_B, WS_A, WS_B]}
        fixed = (DEPLOYMENT, WS_A)
        assert engineering_scopes.beyond(run, erasure=False) == engineering_scopes.NAMED
        position: dict[str, Any] | None = engineering_scopes.first(fixed)
        seen = []
        while position is not None:
            seen.append(engineering_scopes.current(run, fixed, position, erasure=False))
            position = engineering_scopes.following(run, fixed, position, None, workspaces.utc_now, erasure=False)
        assert seen == [DEPLOYMENT, WS_A, WS_B]
        assert engineering_scopes.beyond({**run, runs.LINEAGE_ALL: True}, erasure=False) == \
            engineering_scopes.LISTING
        with pytest.raises(engineering_scopes.ListingUnavailable):
            engineering_scopes.following({**run, runs.LINEAGE_ALL: True}, fixed, {engineering_scopes.FIXED: 1},
                                         None, workspaces.utc_now, erasure=False)
