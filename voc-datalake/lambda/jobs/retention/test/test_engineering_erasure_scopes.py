"""voc-retention's engineering phases over both scopes (docs/multi-workspace.md 3g3-c part 3, D5): once the engineering
scope is default's workspace id (``ENGINEERING_WORKSPACE``), M2 has copied the engineering rows under the id and left
the originals under the literal ``default`` until its cleanup, so an erasure reaches both: the lineage pass marks the
runs and issue claims of each scope, and the agents' memory erases the person in each. Without the setting the walk is
the one scope ``default``, as before (test_engineering_erasure.py, whose cursors and calls stay as they were)."""
from __future__ import annotations

import itertools
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.agent_memory import erasure as memory_erasure
from engineering.agent_memory.model import MemoryInput, Provenance, Scope
from engineering.knowledge.store import Actor
from jobs.retention import agent_memory, engineering_actors, engineering_lineage, engineering_objects, handler, runs
from jobs.retention.directory import cognito_directory
from jobs.retention.engineering_actors import ERASED_ACTOR
from jobs.retention.test import test_engineering_erasure as base
from jobs.retention.test.conftest import put_feedback
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    OTHER_ADDRESS,
    RUN_ERASED,
    _account,
    _claim,
    _erase,
    _memory_store,
    _meta,
    _rows,
    _run_row,
    _walker,
)
from jobs.retention.test.test_named_workspace_erasure import _audit, _job, _job_row, _partition
from jobs.retention.test.test_participant_erasure import _no_filter, recorded_calls
from jobs.retention.test.test_workspace_erasure import WS as OTHER_WS
from jobs.retention.test.test_workspace_erasure import put_workspace_feedback
from shared.digests import sha256_hex
from shared.retention import (
    AGENT_MEMORY_COUNTER,
    AGENT_MEMORY_NOT_ERASED_COUNTER,
    AGENT_MEMORY_REFUSED_COUNTER,
    ENGINEERING_RUNS_UNDER_WAY_COUNTER,
    SOURCE_FIELD,
)
from shared.ws_repo import scope_from_message

#: voc-engineering, voc-agents and a user pool, the handler pointed at them (test_engineering_erasure.py's fixture).
engineering = base.engineering

#: Default's workspace id, as ``-c engineeringWorkspace`` names it (made up).
SCOPE_ID: Final = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
RUN_COPY: Final = '01JD0000000000000000000005'
NOVEMBER_ROW: Final = f'RUN#2026-11-20T09:00:00Z#{RUN_COPY}'
#: The address's second default job (made up).
RERUN_JOB: Final = 'er_00000000d0e5'
REPO: Final = 'owner/harbor'


@pytest.fixture
def both_scopes() -> Iterator[None]:
    """The deployment with ``-c engineeringWorkspace=<SCOPE_ID>`` while M2's originals stay under ``default``."""
    with patch.object(engineering_lineage, 'ERASURE_SCOPES', engineering_lineage.erasure_scopes(SCOPE_ID)):
        yield


def _copied_run(engineering_tables: dict[str, Any], ids: list[str], started_by: str | None = None,
                status: str = 'done') -> dict[str, str]:
    """A run's ``META`` and its runs-list row under the id, as the runtime keys them once the scope is the id (and,
    given ``started_by``, the run's starter)."""
    table = engineering_tables['engineering']
    meta = {'pk': f'WS#{SCOPE_ID}#RUN#{RUN_COPY}', 'sk': 'META'}
    table.put_item(Item={**meta, 'run_id': RUN_COPY, 'status': status,
                         'feedback': {'ids': ids, 'count': len(ids), 'category': 'billing'},
                         **({'started_by': started_by} if started_by else {})})
    table.put_item(Item={'pk': f'WS#{SCOPE_ID}#RUNLIST#2026-11', 'sk': NOVEMBER_ROW, 'run_id': RUN_COPY})
    return meta


def _rerun(aws, address: str) -> dict[str, Any]:
    """Another default job (``RERUN_JOB``) of ``address``: its row as the settings API writes it (``_job``'s shape;
    the first job's row left as it ended), and its invoke event."""
    aws['aggregates'].put_item(Item={'pk': _partition(SCOPE_ID), 'sk': RERUN_JOB, 'job_id': RERUN_JOB,
                                     'status': 'queued', 'field': 'email', 'value_hash': sha256_hex(address),
                                     'legal_basis': base.BASIS, 'workspace_id': SCOPE_ID})
    return {'mode': 'erase', 'job_id': RERUN_JOB, 'value': address, 'workspace_id': SCOPE_ID}


def _to_the_end(event: dict[str, Any], context: Any, invoke_mock: Any) -> int:
    """The job's invocations, each handed over to the next as the worker does (``invoke_mock``'s payload) once its
    first three time checks have passed (a step or so an invocation), until one hands over no more (at most 400); how many ran."""
    for count in range(1, 401):
        invoke_mock.reset_mock()
        context.get_remaining_time_in_millis.side_effect = itertools.chain([900_000] * 3, itertools.repeat(0))
        handler.handle_event(event, context)
        if not invoke_mock.call_count:
            return count
        event = invoke_mock.call_args.args[1]
    raise AssertionError('the job never ended')


def _set_done(engineering_tables: dict[str, Any], meta: dict[str, str]) -> None:
    """The run under way ends (its META's ``status`` done)."""
    engineering_tables['engineering'].update_item(Key=meta, UpdateExpression='SET #status = :done',
                                                  ExpressionAttributeNames={'#status': 'status'},
                                                  ExpressionAttributeValues={':done': 'done'})


def _rerun_row(aws) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key={'pk': _partition(SCOPE_ID), 'sk': RERUN_JOB})['Item']


def _copied_objects(aws) -> dict[str, str]:
    """The copied run's objects in voc-eng-workspace under the scope's id: a transcript and its kept manifest."""
    prefix = engineering_objects.run_prefix(SCOPE_ID, RUN_COPY)
    keys = {'transcript': f'{prefix}fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl',
            'manifest': f'{prefix}_manifest/v1.json'}
    for key in keys.values():
        aws['s3'].put_object(Bucket=base.ENGINEERING_BUCKET, Key=key, Body=b'{}')
    return keys


def _versions_under(aws, prefix: str) -> dict[str, int]:
    """Every key under ``prefix`` in voc-eng-workspace with its versions and delete markers still in the bucket (one
    page: the tests' few keys)."""
    page = aws['s3'].list_object_versions(Bucket=base.ENGINEERING_BUCKET, Prefix=prefix)
    counts: dict[str, int] = {}
    for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]:
        counts[entry['Key']] = counts.get(entry['Key'], 0) + 1
    return counts


def _left_under(aws, scope: str) -> dict[str, int]:
    """Every key under the scope's own folder of voc-eng-workspace, with its versions and delete markers."""
    return _versions_under(aws, f'ws/{scope}/')


def _ids(engineering_tables: dict[str, Any], meta: dict[str, str]) -> list[str]:
    """The copied run's ``feedback.ids`` as stored."""
    return engineering_tables['engineering'].get_item(Key=meta)['Item']['feedback']['ids']


def _copied_claim(engineering_tables: dict[str, Any], feedback_id: str) -> dict[str, str]:
    key = {'pk': f'ISSUE_RUN#{SCOPE_ID}', 'sk': f'{REPO}#12'}
    engineering_tables['agents'].put_item(Item={**key, 'feedback_id': feedback_id, 'engineering_run_id': RUN_COPY,
                                                'agent_run_id': 'run_y', 'stage': 'act'})
    return key


def _reviews(aws: dict[str, Any]) -> None:
    put_feedback(aws, 'fb_erased', metadata={'email': ADDRESS})
    put_feedback(aws, 'fb_kept', metadata={'email': OTHER_ADDRESS})


@pytest.mark.usefixtures('both_scopes')
class TestWithTheScopeSet:
    def test_an_erased_id_leaves_the_run_meta_under_the_id(self, aws, engineering, worker_context):
        _reviews(aws)
        meta = _copied_run(engineering, ['fb_erased', 'fb_kept'])

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _ids(engineering, meta) == ['fb_kept']

    def test_an_erased_id_leaves_the_run_meta_m2_left_under_default(self, aws, engineering, worker_context):
        _reviews(aws)
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()),
                 ['fb_erased', 'fb_kept'])

        _erase(aws, worker_context)

        assert _meta(engineering, RUN_ERASED)['feedback']['ids'] == ['fb_kept']

    def test_an_erased_id_leaves_the_issue_claim_under_the_id(self, aws, engineering, worker_context):
        put_feedback(aws, 'fb_issue', metadata={'email': ADDRESS})
        key = _copied_claim(engineering, 'fb_issue')

        _erase(aws, worker_context)

        claim = engineering['agents'].get_item(Key=key)['Item']
        assert 'feedback_id' not in claim
        assert claim['erased_evidence']['count'] == 1

    def test_an_erased_id_leaves_the_issue_claim_m2_left_under_default(self, aws, engineering, worker_context):
        put_feedback(aws, 'fb_issue', metadata={'email': ADDRESS})
        key = _claim(engineering, 12, 'fb_issue')

        _erase(aws, worker_context)

        assert 'feedback_id' not in engineering['agents'].get_item(Key=key)['Item']

    def test_the_persons_memory_under_the_id_is_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)

        _erase(aws, worker_context)

        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []

    def test_the_persons_memory_m2_left_under_default_is_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS)
        _remember(engineering, 'default', dana)

        _erase(aws, worker_context)

        assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []

    def test_another_persons_memory_stays_in_either_scope(self, aws, engineering, worker_context):
        _account(engineering, ADDRESS)
        oscar = _account(engineering, OTHER_ADDRESS)
        for scope in ('default', SCOPE_ID):
            _remember(engineering, scope, oscar)

        _erase(aws, worker_context)

        assert all(_rows(engineering, memory_erasure.person_partition(scope, oscar)) != []
                   for scope in ('default', SCOPE_ID))

    def test_the_deployments_job_walks_the_runs_once_with_default_listed(self, aws, engineering, worker_context):
        """7.593.00: the deployment's board walk lists default's workspace too, but walks the engineering runs in its
        own scope only (engineering_actors.py ``walks_here``), so a run under way naming the person is counted once."""
        dana = _account(engineering, ADDRESS)
        _copied_run(engineering, [], started_by=dana, status='running')
        aws['workspaces'].put_item(Item={'pk': 'WORKSPACES', 'sk': f'default#{SCOPE_ID}', 'workspace_id': SCOPE_ID,
                                         'name': 'Default', 'slug': 'default', 'status': 'active'})

        result = _erase(aws, worker_context)

        assert (result['status'], _audit(aws).get(ENGINEERING_RUNS_UNDER_WAY_COUNTER)) == ('completed', 1)

    def test_the_walk_reads_the_ids_scope_after_defaults(self, aws, engineering):
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_erased'})
        _copied_run(engineering, ['fb_erased'])
        _run, walker = _walker(aws, engineering)
        scopes, cursor = [], walker.step(None)
        for _step in range(20):
            if cursor is None:
                break
            scopes.append((cursor.get('scope', 0), cursor['part']))
            cursor = walker.step(json.loads(json.dumps(cursor)))

        assert cursor is None
        assert list(dict.fromkeys(scopes)) == [(0, 'runs'), (1, 'claims'), (1, 'runs')]
        assert engineering['engineering'].get_item(
            Key={'pk': f'WS#{SCOPE_ID}#RUN#{RUN_COPY}', 'sk': 'META'})['Item']['feedback']['ids'] == []


def _remember(engineering_tables: dict[str, Any], scope: str, person: str) -> None:
    """A memory of ``person``'s own under the engineering scope ``scope``, through the store."""
    _memory_store(engineering_tables, {person}).write_agent_memory(
        scope, Scope('person', person=person),
        MemoryInput('pull request size', 'preference', 'Keep my pull requests small.', Provenance(person=person)),
        by=Actor(person, 'person'), review_texts=())


def reaching_past(calls: list[tuple[str, str, list[str]]], ws: str) -> list[tuple[str, str, list[str]]]:
    """The calls of ``ws``'s own erasure (``recorded_calls``) that reach past it into the engineering data: on
    voc-engineering or voc-agents, any but a keyed call of ``ws``'s own partitions (``WS#{ws}#…``: since 8.00.00 per
    workspace its own engineering runs, runs lists and memory, and 7.451.00's attribution erasure of its agents and
    workflows; and its own issues' run claims, ``ISSUE_RUN#{ws}``; and the memory's refusal partition, whose row a
    workspace's job keys by its own id, ``{ws}#<hash>``: erasure.py ``tombstone_sks``), so an unkeyed one (a Scan, a
    PartiQL statement) counts; and any call whose table could not be read (``'None'``). (8.01.00, G70) And its own
    connections' listing, ``CONNECTIONS#{ws}`` (the knowledge packs' walk)."""
    own = (f'WS#{ws}#', f'ISSUE_RUN#{ws}', memory_erasure.TOMBSTONE_PK, f'CONNECTIONS#{ws}')

    def owned(pk: str) -> bool:
        return pk.startswith(own[0]) or pk in own[1:]

    return [call for call in calls if call[1] == 'None' or (
        call[1] in (base.ENGINEERING_TABLE, base.AGENTS_TABLE) and (not call[2] or not all(owned(pk) for pk in call[2])))]


def _walk_all(walker: engineering_lineage.EngineeringLineage) -> None:
    """Every step of ``walker``'s walk, each cursor through JSON as a hand-over carries it."""
    cursor = walker.step(None)
    for _step in range(40):
        if cursor is None:
            return
        cursor = walker.step(json.loads(json.dumps(cursor)))
    raise AssertionError('the walk did not end')


def _tombstone(aws: dict[str, Any], sk: str, source: str = 'web') -> None:
    aws['aggregates'].put_item(Item={'pk': f'AUDIT#tombstone#{source}', 'sk': sk, 'source': source})


def _assert_walk_leaves_copies(aws: dict[str, Any], engineering: dict[str, Any], meta: dict[str, Any],
                               claim: dict[str, Any]) -> None:
    """Walk the whole sweep, then the copied run keeps only ``fb_kept`` and the copied claim has lost its id."""
    _walk_all(_walker(aws, engineering)[1])

    assert _ids(engineering, meta) == ['fb_kept']
    assert 'feedback_id' not in engineering['agents'].get_item(Key=claim)['Item']


@pytest.mark.usefixtures('both_scopes')
class TestBothErasOfTombstones:
    """3g3-c part 4: once the scope is default's id, a cited id is erased by the deployment's tombstone (``{id}``,
    every erasure before the cut-over) or by default's (``{ws}#{id}``, after it), never by another workspace's."""

    def test_an_id_erased_before_the_cut_over_leaves_the_copied_run_and_claim(self, aws, engineering):
        _tombstone(aws, 'fb_old')
        meta = _copied_run(engineering, ['fb_old', 'fb_kept'])
        claim = _copied_claim(engineering, 'fb_old')

        _assert_walk_leaves_copies(aws, engineering, meta, claim)

    def test_an_id_erased_after_the_cut_over_in_default_leaves_the_run_and_claim(self, aws, engineering):
        _tombstone(aws, f'{SCOPE_ID}#fb_new')
        meta = _copied_run(engineering, ['fb_new', 'fb_kept'])
        claim = _copied_claim(engineering, 'fb_new')
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()), ['fb_new'])

        _assert_walk_leaves_copies(aws, engineering, meta, claim)
        assert _meta(engineering, RUN_ERASED)['feedback']['ids'] == []   # the `default` original M2 left too

    def test_an_id_erased_in_another_workspace_stays(self, aws, engineering):
        _tombstone(aws, f'{OTHER_WS}#fb_other')
        meta = _copied_run(engineering, ['fb_other'])
        claim = _copied_claim(engineering, 'fb_other')

        _walk_all(_walker(aws, engineering)[1])

        assert _ids(engineering, meta) == ['fb_other']
        assert engineering['agents'].get_item(Key=claim)['Item']['feedback_id'] == 'fb_other'

    def test_another_workspaces_tombstone_still_never_removes_a_deployment_runs_id(self, aws, engineering,
                                                                                    worker_context):
        """test_engineering_erasure.py's D8 case, with the setting: only default's workspace is the scope's."""
        put_feedback(aws, 'fb_kept', metadata={'email': OTHER_ADDRESS})
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()), ['fb_erased'])
        put_workspace_feedback(aws, OTHER_WS, 'fb_erased', metadata={'email': ADDRESS})

        _erase(aws, worker_context)

        assert aws['aggregates'].get_item(Key={'pk': 'AUDIT#tombstone#web', 'sk': f'{OTHER_WS}#fb_erased'}).get('Item')
        assert _meta(engineering, RUN_ERASED)['feedback']['ids'] == ['fb_erased']


class TestWhileTheScopeIsStillDefault:
    def test_a_workspace_tombstone_is_ignored_and_no_second_lookup_is_made(self, aws, engineering):
        """Without ``ENGINEERING_WORKSPACE`` (the scope ``default``) only the deployment's ``{id}`` tombstones apply:
        a ``{ws}#{id}`` one, even of default's would-be id, removes nothing, and ``_erased`` looks up once."""
        _tombstone(aws, f'{SCOPE_ID}#fb_ws')
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()), ['fb_ws'])

        lineage = engineering_lineage.EngineeringLineage
        with patch.object(lineage, '_tombstones', autospec=True, side_effect=lineage._tombstones) as lookups:
            _walk_all(_walker(aws, engineering)[1])

        assert _meta(engineering, RUN_ERASED)['feedback']['ids'] == ['fb_ws']
        assert lookups.call_count >= 1
        assert all(call.args[3] is None for call in lookups.call_args_list)   # (self, sources, ids, scope)
        assert engineering_lineage.scope_workspace() is None


@pytest.mark.usefixtures('both_scopes')
class TestDefaultsOwnErasure:
    """3g3-c part 4: the scope's own workspace's erasure (default's) walks the engineering phases; (8.00.00 per
    workspace) another workspace's walks its own engineering data only."""

    def _erased_with_a_copied_run(self, aws, engineering, worker_context,
                                  status: str = 'done') -> tuple[dict[str, str], dict[str, str]]:
        """A copied run citing the person's review (``status``) and its objects, then default's erasure of the person:
        the run's key and its objects."""
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'], status=status)
        objects = _copied_objects(aws)
        self._erase_a_remembered_person(aws, engineering, worker_context)
        return meta, objects

    @staticmethod
    def _erase_a_remembered_person(aws, engineering, worker_context) -> None:
        """Default's own erasure by email of a person with feedback in default and memory there: it completes and
        the person's memory is gone."""
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)

        result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=SCOPE_ID), worker_context)

        assert result['status'] == 'completed'
        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []

    def test_defaults_erasure_by_email_removes_its_erased_id_and_the_persons_memory(self, aws, engineering,
                                                                                     worker_context):
        """Default's tombstone is keyed by the scope's id (``{ws}#{id}``) and its id leaves the run: what the tests
        below build on (each also pins the run's objects)."""
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'])

        self._erase_a_remembered_person(aws, engineering, worker_context)

        assert aws['aggregates'].get_item(Key={'pk': 'AUDIT#tombstone#web', 'sk': f'{SCOPE_ID}#fb_default'}).get('Item')
        assert _ids(engineering, meta) == ['fb_kept']

    def test_defaults_erasure_reaches_a_run_citing_the_persons_review_in_the_scopes_workspace(
            self, aws, engineering, worker_context):
        """7.593.00 ((e4), train 59): after the move default's own job walks the engineering runs as the deployment's
        does, so a run under the scope's id that only cites the review it deletes loses its objects (its manifest kept)
        and the id, and the job reads the engineering runs complete."""
        meta, objects = self._erased_with_a_copied_run(aws, engineering, worker_context)

        assert (_left_under(aws, SCOPE_ID), _ids(engineering, meta),
                _job_row(aws, SCOPE_ID).get(runs.ENGINEERING_RUNS_COMPLETE)) == (
            {objects['manifest']: 1}, ['fb_kept'], True)

    def test_defaults_erasure_reaches_a_run_the_person_started_in_the_scopes_workspace(self, aws, engineering,
                                                                                       worker_context):
        """The same for a run that names the person (its starter): its objects go, then its values are cleared."""
        dana = _account(engineering, OTHER_ADDRESS, username='dana')
        meta = _copied_run(engineering, [], started_by=dana)
        objects = _copied_objects(aws)

        result = handler.handle_event(_job(aws, 'email', OTHER_ADDRESS, ws=SCOPE_ID), worker_context)

        assert (result['status'], _left_under(aws, SCOPE_ID),
                engineering['engineering'].get_item(Key=meta)['Item'].get('started_by')) == (
            'completed', {objects['manifest']: 1}, ERASED_ACTOR)

    def test_defaults_erasure_holds_the_ids_of_a_run_it_left_under_way(self, aws, engineering, worker_context):
        """A run still under way keeps its objects through the walk, so default's job does not read the engineering
        runs complete and the run keeps the person's id for the rerun once it ends (as the deployment's job holds it)."""
        meta, objects = self._erased_with_a_copied_run(aws, engineering, worker_context, status='running')

        assert (_left_under(aws, SCOPE_ID), _ids(engineering, meta),
                _job_row(aws, SCOPE_ID).get(runs.ENGINEERING_RUNS_COMPLETE)) == (
            dict.fromkeys(objects.values(), 1), ['fb_default', 'fb_kept'], False)

    def test_defaults_rerun_reaches_the_run_once_it_ended_and_takes_the_id(self, aws, engineering, worker_context):
        """The run the first job left under way ends: the address's next default job reaches it (its objects go, its
        manifest kept) and takes the held id, the walk complete."""
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'], status='running')
        objects = _copied_objects(aws)
        self._erase_a_remembered_person(aws, engineering, worker_context)
        _set_done(engineering, meta)

        result = handler.handle_event(_rerun(aws, ADDRESS), worker_context)

        assert (result['status'], _left_under(aws, SCOPE_ID),
                _ids(engineering, meta),
                _rerun_row(aws).get(runs.ENGINEERING_RUNS_COMPLETE)) == (
            'completed', {objects['manifest']: 1}, ['fb_kept'], True)

    def test_a_default_row_without_the_walk_settles_none_of_the_held_ids(self, aws, engineering, worker_context):
        """A default job of the address whose row says the engineering runs complete but never walked them (before
        7.593.00, or begun while the scope was still ``default``: no ``engineering_runs_walked``) settles nothing, so
        the id the first job held stays through another person's erasure."""
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'], status='running')
        self._erase_a_remembered_person(aws, engineering, worker_context)
        _set_done(engineering, meta)
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#retention', 'sk': '2999-01-01T00:00:00+00:00#0000000000ol',
                                         'run_id': '0000000000ol', 'mode': 'erase', 'status': 'completed',
                                         'workspace_id': SCOPE_ID, runs.ENGINEERING_RUNS_COMPLETE: True,
                                         'field': 'email', 'value_hash': sha256_hex(ADDRESS),
                                         'started_at': '2999-01-01T00:00:00+00:00',
                                         'finished_at': '2999-01-01T00:01:00+00:00'})

        result = handler.handle_event(_rerun(aws, OTHER_ADDRESS), worker_context)

        assert (result['status'], _ids(engineering, meta)) == ('completed', ['fb_default', 'fb_kept'])

    def test_a_job_handed_over_at_every_step_still_holds_the_ids_of_a_run_under_way(self, aws, engineering,
                                                                                     worker_context, invoke_mock):
        """The walk's marker is carried (runs.py ``ENGINEERING_RUNS_WALKED``): default's job handed over after each
        step still writes it on its rows, so the run it left under way keeps the person's id."""
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'], status='running')
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        _account(engineering, ADDRESS)

        invocations = _to_the_end(_job(aws, 'email', ADDRESS, ws=SCOPE_ID), worker_context, invoke_mock)

        assert (invocations > 1, _job_row(aws, SCOPE_ID).get(runs.ENGINEERING_RUNS_WALKED),
                _ids(engineering, meta)) == (
            True, True, ['fb_default', 'fb_kept'])

    def test_defaults_erasure_limited_to_a_source_holds_its_ids(self, aws, engineering, worker_context):
        """Limited to a source, default's job walks no engineering run, so (as the deployment's) it completes nothing:
        the run citing the review it deleted keeps the id for the address's next full erasure."""
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'])

        result = handler.handle_event(_job(aws, 'email', ADDRESS, source='web', ws=SCOPE_ID), worker_context)

        assert (result['status'], _ids(engineering, meta)) == ('completed', ['fb_default', 'fb_kept'])

    def test_a_default_job_whose_walk_was_skipped_holds_its_ids(self, aws, engineering, worker_context):
        """A job that straddles the step-7 deploy: its ballots phase passed the engineering part while the scope was
        still ``default`` (``walks_here`` false then), its lineage pass runs after. Its row has no walk's marker, so it
        reads as one that walked none: the run citing the review it deleted keeps the id for the rerun."""
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        _account(engineering, ADDRESS)
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'])

        with patch.object(engineering_actors, 'walks_here', return_value=False):
            result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=SCOPE_ID), worker_context)

        assert (result['status'], _ids(engineering, meta)) == ('completed', ['fb_default', 'fb_kept'])

    def test_a_job_walks_the_runs_in_its_own_scope_only_and_only_one_that_walks_them(self):
        """``walks_here`` (8.00.00 per workspace): the deployment's job in the deployment's scope and in every listed
        workspace's scope but default's (its scopes hold default's id already), default's in default's, another
        workspace's in its own; never a workspace's job in another's scope."""
        deployment, defaults, others = ({}, {'workspace_id': SCOPE_ID}, {'workspace_id': OTHER_WS})
        scope, other = (scope_from_message({'workspace_id': ws}) for ws in (SCOPE_ID, OTHER_WS))

        assert [engineering_actors.walks_here(run, here) for run, here in (
            (deployment, None), (deployment, scope), (deployment, other), (defaults, scope), (defaults, None),
            (others, other), (others, scope), (others, None))] == [True, False, True, True, False, True, False, False]
        assert engineering_actors.actor_scopes(others, other) == (OTHER_WS,)
        assert engineering_actors.actor_scopes(defaults, scope) == ('default', SCOPE_ID)

    def test_defaults_erasure_of_an_address_no_account_holds_reaches_a_run_citing_its_review(
            self, aws, engineering, worker_context):
        """No account holds the address: default's job walks the engineering runs alone, as the deployment's does, so
        the run citing its review loses its objects and the id."""
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        meta = _copied_run(engineering, ['fb_default', 'fb_kept'])
        objects = _copied_objects(aws)

        result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=SCOPE_ID), worker_context)

        assert (result['status'], _left_under(aws, SCOPE_ID),
                _ids(engineering, meta),
                _job_row(aws, SCOPE_ID).get(runs.ENGINEERING_RUNS_COMPLETE)) == (
            'completed', {objects['manifest']: 1}, ['fb_kept'], True)

    def test_defaults_erasure_says_nothing_of_the_deployments_directory_or_memory(self, aws, engineering,
                                                                                  worker_context):
        """Default's own job erases the person's memory but counts neither the memory's outcome nor an account held
        unverified (agent_memory.py, as board_ballots.py): its admins learn nothing of the deployment's accounts (red
        with the counts kept on every job)."""
        self._erase_a_remembered_person(aws, engineering, worker_context)

        job = _job_row(aws, SCOPE_ID)
        assert job[runs.AGENT_MEMORY_WALKED] is True   # (the phase ran and wrote this row)
        assert [name for name in (AGENT_MEMORY_COUNTER, AGENT_MEMORY_REFUSED_COUNTER, AGENT_MEMORY_NOT_ERASED_COUNTER)
                if name in job] == []

    def test_defaults_erasure_does_not_count_an_account_held_unverified(self, aws, engineering, worker_context):
        """An account found by its username that holds the address unverified is skipped on default's job and not
        counted there (the deployment's own erasure counts it): logged for the operators with the job id alone (red
        with the count kept on every job)."""
        put_workspace_feedback(aws, SCOPE_ID, 'fb_default', metadata={'email': ADDRESS})
        sub = _account(engineering, ADDRESS, verified=False, username=ADDRESS)

        with patch.object(agent_memory.logger, 'info') as info:
            result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=SCOPE_ID), worker_context)

        assert result['status'] == 'completed'
        job = _job_row(aws, SCOPE_ID)
        assert job[runs.AGENT_MEMORY_WALKED] is True
        assert AGENT_MEMORY_NOT_ERASED_COUNTER not in job
        skipped = [one for one in info.call_args_list if 'unverified' in str(one.args[0])]
        assert [one.kwargs for one in skipped] == [{'extra': {'job_id': base.JOB_ID}}]
        said = json.dumps([one.args for one in skipped])
        assert sub not in said
        assert ADDRESS not in said

    def test_a_run_on_defaults_job_row_counts_nothing_there_even_walked_as_the_deployment(self, aws, engineering):
        """Defensive (an erasure by email is never run as the deployment's scope): a run in 7.469.00's shape (no
        ``workspace_id``, its job row default's, ``job_workspace_id``) erases the person's memory and writes none of
        the memory's counts on that row: the gate reads the job's own row, not the walked scope (red when keyed on
        ``workspace_id``)."""
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)
        run = {**runs.new_run({}, 'erase'), 'field': 'email', 'job_id': base.JOB_ID, 'legal_basis': base.BASIS,
               'started_by_sub': 'sub-admin', runs.JOB_WORKSPACE_FIELD: SCOPE_ID, runs.AS_DEPLOYMENT_OF: SCOPE_ID}
        tables = {'aggregates': aws['aggregates'], 'engineering': engineering['engineering']}
        eraser = agent_memory.AgentMemoryEraser(run, tables, ADDRESS,
                                                cognito_directory(engineering['cognito'], engineering['pool']),
                                                client=engineering['client'])

        cursor = eraser.step(None)
        for _step in range(60):   # (8.01.00, G74: one page a step)
            if cursor is None:
                break
            cursor = eraser.step(json.loads(json.dumps(cursor)))

        assert cursor is None
        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []
        assert [name for name in (AGENT_MEMORY_COUNTER, AGENT_MEMORY_REFUSED_COUNTER, AGENT_MEMORY_NOT_ERASED_COUNTER)
                if name in run] == []

    def test_another_workspaces_erasure_reads_no_engineering_row_but_its_own(self, aws, engineering, worker_context):
        """(8.00.00 per workspace) Another workspace's own erasure walks its own engineering data only: never a row of
        the scope's id (default's copies), whose run and memory keep the person."""
        put_workspace_feedback(aws, OTHER_WS, 'fb_default', metadata={'email': ADDRESS})
        meta = _copied_run(engineering, ['fb_default'])
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)

        with recorded_calls(aws, engineering['client']) as calls:
            result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=OTHER_WS), worker_context)

        assert result['status'] == 'completed'
        assert reaching_past(calls, OTHER_WS) == []
        assert _ids(engineering, meta) == ['fb_default']
        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) != []

    def test_another_workspaces_erasure_of_an_address_no_account_holds_walks_no_engineering_run(
            self, aws, engineering, worker_context):
        """The walk alone (``CITED_ONLY``): another workspace's job of an address no account holds reads its own
        engineering rows only (8.00.00 per workspace), so the run under the scope's id keeps its objects and the id."""
        put_workspace_feedback(aws, OTHER_WS, 'fb_default', metadata={'email': ADDRESS})
        meta = _copied_run(engineering, ['fb_default'])
        objects = _copied_objects(aws)

        with recorded_calls(aws, engineering['client']) as calls:
            result = handler.handle_event(_job(aws, 'email', ADDRESS, ws=OTHER_WS), worker_context)

        assert (result['status'], reaching_past(calls, OTHER_WS), _left_under(aws, SCOPE_ID),
                _ids(engineering, meta)) == (
            'completed', [], dict.fromkeys(objects.values(), 1), ['fb_default'])

    @pytest.mark.usefixtures('engineering')
    def test_the_phases_of_defaults_job_and_of_another_workspaces(self, worker_context):
        def phases(ws: str) -> list[str]:
            run = {**runs.new_run({}, 'erase'), 'field': 'email', 'workspace_id': ws}
            return handler._phases(handler.Walk(handler._tables(), worker_context, {}, run, _no_filter, None,
                                                lambda: True))

        own, other = phases(SCOPE_ID), phases(OTHER_WS)
        assert own.index(handler.PHASE_AGENT_MEMORY) < own.index(handler.PHASE_WORKSPACE_LINEAGE) \
            < own.index(handler.PHASE_ENGINEERING_LINEAGE)
        # (8.00.00 per workspace) another workspace's job walks its own engineering data, in the same order
        assert other.index(handler.PHASE_AGENT_MEMORY) < other.index(handler.PHASE_WORKSPACE_LINEAGE) \
            < other.index(handler.PHASE_ENGINEERING_LINEAGE)

    @pytest.mark.usefixtures('engineering')
    def test_the_phases_of_defaults_whole_source_job_with_the_scope_set(self, worker_context):
        """Default's own whole-source job (7.475.00) with the scope default's id: its folders, its exports, the
        projects' lineage, then the engineering marks, last (3g3-c slice 2b's review); no agents' memory (an erasure by
        email's alone)."""
        run = {**runs.new_run({}, 'erase'), 'field': SOURCE_FIELD, 'workspace_id': SCOPE_ID}
        phases = handler._phases(handler.Walk(handler._tables(), worker_context, {}, run, _no_filter, None,
                                              lambda: True))

        assert handler.PHASE_AGENT_MEMORY not in phases
        assert phases.index(handler.PHASE_RAW) < phases.index(handler.PHASE_EXPORTS) \
            < phases.index(handler.PHASE_WORKSPACE_LINEAGE) < phases.index(handler.PHASE_ENGINEERING_LINEAGE)

    def test_a_run_carried_as_the_deployments_scope_has_work_whatever_workspace_it_still_names(self):
        """7.469.00's shape before its setup drops ``workspace_id``: ``as_deployment_of`` set and a workspace that is
        not the scope's still named. It is the deployment's scope's run (runs.py ``walk_scope`` None), so it has the
        lineage work (red without ``engineering_job``'s ``AS_DEPLOYMENT_OF`` clause)."""
        run = {'mode': runs.MODE_ERASE, 'workspace_id': OTHER_WS, runs.AS_DEPLOYMENT_OF: OTHER_WS}

        assert engineering_lineage.has_work(run)
        assert engineering_lineage.engineering_job(run)

    def test_has_work_for_a_workspaces_job_and_a_window_that_deleted_a_workspaces_item(self):
        """(8.00.00 per workspace) Every workspace's erasure has the lineage work in its own scope, and the
        deployment's window that deleted any workspace's item (its runs cite them)."""
        erase = runs.new_run({}, 'erase')
        assert engineering_lineage.has_work({**erase, 'workspace_id': SCOPE_ID})
        assert engineering_lineage.has_work({**erase, 'workspace_id': OTHER_WS})
        window = runs.new_run({}, 'retention')
        assert engineering_lineage.has_work({**window, runs.LINEAGE_WORKSPACES: [OTHER_WS, SCOPE_ID]})
        assert engineering_lineage.has_work({**window, runs.LINEAGE_ALL: True})
        assert engineering_lineage.has_work({**window, runs.LINEAGE_WORKSPACES: [OTHER_WS]})
        assert not engineering_lineage.has_work(window)

    def test_without_the_setting_no_workspace_job_is_the_scopes(self):
        """Without the setting the scope's id is an ordinary workspace: its job walks its own id alone."""
        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)):
            assert engineering_lineage.scope_workspace() is None
            assert engineering_lineage.fixed_scopes({'workspace_id': SCOPE_ID}) == (SCOPE_ID,)
            assert engineering_lineage.fixed_scopes({}) == ('default',)
            assert engineering_lineage.engineering_job({})


class TestTheScopes:
    def test_without_the_setting_the_walk_is_defaults_alone(self):
        assert engineering_lineage.ERASURE_SCOPES == engineering_lineage.erasure_scopes('default') == ('default',)

    def test_with_the_setting_it_is_default_then_the_id(self):
        assert engineering_lineage.erasure_scopes(SCOPE_ID) == ('default', SCOPE_ID)

    def test_the_memory_phase_walks_the_same_scopes(self):
        assert engineering_lineage.fixed_scopes({}) == engineering_lineage.ERASURE_SCOPES

    @pytest.mark.usefixtures('both_scopes')
    @pytest.mark.parametrize('scope', [2, -1, True, '1', None])
    def test_a_carried_scope_of_the_wrong_shape_fails_the_job(self, aws, engineering, scope):
        _run, walker = _walker(aws, engineering)
        with pytest.raises(ValueError, match='a carried'):
            walker.step({'part': 'claims', 'start': None, 'scope': scope})
