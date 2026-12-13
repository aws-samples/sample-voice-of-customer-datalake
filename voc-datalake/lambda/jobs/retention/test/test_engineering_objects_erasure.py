"""voc-retention's erasure by email deletes the objects of the ended engineering runs it reaches (7.582.00, the owner's
"Build it first"; TENETS.md D5): every version of each, in voc-eng-workspace (engineering_objects.py), before the run's
values are cleared (engineering_actors.py), its manifest kept."""
from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import MagicMock, patch

import pytest

from engineering.connectors.identity import WORKSPACE as ENGINEERING_WORKSPACE
from jobs.retention import engineering_actors, engineering_lineage, engineering_objects, handler
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.conftest import BUCKET
from jobs.retention.test.people_records_support import walked
from jobs.retention.test.test_engineering_actor_erasure import (
    ERASED,
    NOVEMBER,
    RUN_ENDED,
    _child_of,
    _ended_by,
    _naming,
    _restarted,
    _rows,
    _started,
)
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    ENGINEERING_BUCKET,
    JOB_ID,
    OTHER_ADDRESS,
    RETENTION_WORKER,
    SECOND_JOB,
    _account,
    _erase,
)
from jobs.retention.test.test_engineering_erasure_scopes import NOVEMBER_ROW, RUN_COPY, SCOPE_ID
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job

#: voc-engineering, voc-agents, the user pool and voc-eng-workspace (test_engineering_erasure.py's fixture).
engineering = erasure.engineering
ERASED_OBJECTS: Final = 'engineering_objects_erased'
#: A reached run's own prefix (the carried states' tests).
OWN: Final = engineering_objects.run_prefix('default', RUN_ENDED)


def _records(aws, job_id: str = JOB_ID) -> list[dict[str, Any]]:
    """The job ``job_id``'s own record rows (board_ballots.py ``_record``: ``kind`` ``board_ballots``, ``erasing``,
    the job's id): never another job's."""
    return [row for row in aws['aggregates'].scan()['Items']
            if row.get('kind') == 'board_ballots' and row.get('action') == 'erasing' and row.get('job_id') == job_id]
#: The walk's clock (its last month).
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
RUN_OTHER: Final = '01JE00000000000000000000R9'
RUN_LIVE: Final = '01JE00000000000000000000W1'
#: A second restart of RUN_ENDED, landing during the walk.
LATE_CHILD: Final = '01JE00000000000000000000K2'


def _run_objects(run_id: str) -> dict[str, str]:
    """A run's objects as the runtime lays them out (engineering/workspace/layout.py, reports/store.py)."""
    run, reports = (engineering_objects.run_prefix(ENGINEERING_WORKSPACE, run_id),
                    engineering_objects.reports_prefix(ENGINEERING_WORKSPACE, run_id))
    return {
        'transcript': f'{run}fixer-0/commits/abc123/_transcripts/attempt-1/0001.jsonl',
        'kiro': f'{run}fixer-0/commits/abc123/_kiro/attempt-1/session.tgz',
        'triage': f'{run}triage-0/commits/abc123/_triage/attempt-1/triage.json',
        'patch': f'{run}fixer-0/commits/abc123/_patches/attempt-1/patch.diff',
        'manifest': f'{run}_manifest/v0001.json',
        'report': f'{reports}goal/run/v0001.json',
    }


def _put(aws, keys: dict[str, str], versions: int = 2) -> None:
    """Each key with ``versions`` versions (create-only in the bucket, so each a new write after a delete)."""
    for key in keys.values():
        for n in range(versions):
            aws['s3'].put_object(Bucket=ENGINEERING_BUCKET, Key=key, Body=f'v{n} of {key}'.encode())


def _left(aws, prefix: str = f'ws/{ENGINEERING_WORKSPACE}/') -> dict[str, int]:
    """Every key under ``prefix`` with its versions and delete markers still in the bucket."""
    page = aws['s3'].list_object_versions(Bucket=ENGINEERING_BUCKET, Prefix=prefix)
    counts: dict[str, int] = {}
    for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]:
        counts[entry['Key']] = counts.get(entry['Key'], 0) + 1
    return counts


def _restarted_by_another(engineering: Any) -> tuple[str, str, Any]:
    """``RUN_ENDED`` started by the person (dana) and ended, then restarted by another person (oscar), its child
    ended: ``(dana, oscar, the run store)``."""
    dana = _account(engineering, ADDRESS, username='dana')
    oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
    store = _started(engineering, RUN_ENDED, dana)
    store.end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)
    _restarted(store, RUN_ENDED, oscar, NOVEMBER + 120)
    return dana, oscar, store


def _erased_to_the_end(eraser: Any, prefix: str) -> tuple[bool, int]:
    """Every page under ``prefix``, two versions a page (at most 50 steps): ``(more left, versions deleted)``."""
    deleted, after, more, steps = 0, None, True, 0
    with patch.object(engineering_objects, 'MAX_VERSIONS', 2):
        while more and steps < 50:
            count, after, more = eraser.step(prefix, after)
            deleted, steps = deleted + count, steps + 1
    return more, deleted


class TestAReachedRun:
    def test_every_version_of_its_objects_goes_but_its_manifest(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_ENDED, dana).end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)
        objects = _run_objects(RUN_ENDED)
        _put(aws, objects)
        aws['s3'].delete_object(Bucket=ENGINEERING_BUCKET, Key=objects['kiro'])   # a delete marker too

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 2}
        assert _job(aws)[ERASED_OBJECTS] == 2 * (len(objects) - 1)   # (each version that held data)
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == ERASED

    def test_another_persons_run_keeps_every_object(self, aws, engineering, worker_context):
        _account(engineering, ADDRESS, username='dana')
        oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
        _started(engineering, RUN_OTHER, oscar).end(RUN_OTHER, 'done', now=NOVEMBER + 60, actor=oscar)
        theirs = _run_objects(RUN_OTHER)
        _put(aws, theirs)
        before = _left(aws)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == before
        assert ERASED_OBJECTS not in _job(aws)

    def test_a_run_naming_them_only_deep_in_its_rows_is_reached(self, aws, engineering, worker_context):
        """Named on none of META's paths, only by a signal: the read past META finds it (detect), its objects go."""
        dana = _account(engineering, ADDRESS, username='dana')
        oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
        store = _started(engineering, RUN_ENDED, oscar)
        store.record_signal(RUN_ENDED, 'pause', actor=dana, now=NOVEMBER + 30)
        store.end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=oscar)
        objects = _run_objects(RUN_ENDED)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _naming(_rows(engineering, RUN_ENDED), dana) == []

    def test_a_run_under_way_keeps_every_object_and_is_counted(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_LIVE, dana)
        objects = _run_objects(RUN_LIVE)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert set(_left(aws)) == set(objects.values())
        assert _job(aws).get('engineering_runs_under_way') == 1


class TestTheChildrensSeeds:
    def test_an_ended_childs_seeds_go_with_its_parents_objects(self, aws, engineering, worker_context):
        """The child names the person as its restarter, so its own objects go too; the parent's walk takes its
        seeds first (the parent is listed before it)."""
        dana = _account(engineering, ADDRESS, username='dana')
        _ended_by(engineering, RUN_ENDED, dana)
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, _child_of(RUN_ENDED))}parent-task/seed.json'
        _put(aws, {'seed': seed}, versions=1)

        _erase(aws, worker_context)

        assert seed not in _left(aws)

    def test_an_ended_childs_seeds_go_through_its_parent_when_the_child_names_nobody_erased(self, aws, engineering,
                                                                                           worker_context):
        """The person started the parent; another person restarted it, so the child itself is not reached: its seeds,
        the parent's steering, go through the parent's ``CHILD#`` rows, and the child's other objects stay."""
        _dana, _oscar, _store = _restarted_by_another(engineering)   # (the child ends too)
        child = _child_of(RUN_ENDED)
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, child)}parent-task/seed.json'
        own = f'{engineering_objects.run_prefix(ENGINEERING_WORKSPACE, child)}fixer-0/commits/abc/_transcripts/a/1.jsonl'
        _put(aws, {'seed': seed, 'own': own}, versions=1)

        _erase(aws, worker_context)

        left = _left(aws)
        assert (seed in left, own in left) == (False, True)

    def test_a_child_under_way_keeps_its_seeds_and_holds_its_parent_for_a_rerun(self, aws, engineering,
                                                                                 worker_context):
        """A parent another person restarted: the child, still running, names nobody erased, and reads its seeds. The
        parent is left naming the person and counted under way (the erasure not complete), so a rerun once the child
        ends reaches the parent again and its child's seeds (round 1's commit and quality reviews)."""
        dana, _oscar, _store = _restarted_by_another(engineering)
        child = _child_of(RUN_ENDED)
        engineering['engineering'].update_item(Key={'pk': f'WS#{ENGINEERING_WORKSPACE}#RUN#{child}', 'sk': 'META'},
                                               UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                               ExpressionAttributeValues={':s': 'active'})
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, child)}parent-task/seed.json'
        _put(aws, {'seed': seed}, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert seed in _left(aws)
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == dana
        # (7.582.00's landing review) Counted apart from the runs under way, the live child that holds it named, so an
        # admin knows which run to wait for or stop; the erasure not complete until it ends.
        job = _job(aws)
        assert (job.get('engineering_runs_held_by_child'), job.get('engineering_runs_under_way'),
                job.get('engineering_runs_complete')) == (1, None, False)
        assert job.get('engineering_runs_holding') == {'count': 1, 'keys': [child], 'more': False}
        engineering['engineering'].update_item(Key={'pk': f'WS#{ENGINEERING_WORKSPACE}#RUN#{child}', 'sk': 'META'},
                                               UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                               ExpressionAttributeValues={':s': 'done'})

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert seed not in _left(aws)
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == ERASED


class TestARestartDuringTheWalk:
    def test_a_child_restarted_after_the_children_were_listed_has_its_seeds_walked_before_the_clear(
            self, aws, engineering, worker_context):
        """(7.582.00's landing review) The parent's ``CHILD#`` rows are read, then its children's seeds go; a restart
        that lands after that read (here, as the last seed goes) leaves a new child whose seeds hold the parent's
        steering. The children are listed again just before the clear, and the new one's seeds go first."""
        _dana, oscar, store = _restarted_by_another(engineering)
        first, late = _child_of(RUN_ENDED), LATE_CHILD
        seeds = {name: f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, child)}parent-task/seed.json'
                 for name, child in (('first', first), ('late', late))}
        _put(aws, {'first': seeds['first']}, versions=1)
        step = engineering_objects.EngineeringObjects.step

        def restart_landing(self: Any, prefix: str, after: Any) -> tuple[int, dict[str, str] | None, bool]:
            if prefix == engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, first) and late not in str(_rows(
                    engineering, RUN_ENDED)):
                _restarted(store, RUN_ENDED, oscar, NOVEMBER + 180, child=late)
                _put(aws, {'late': seeds['late']}, versions=1)
            return step(self, prefix, after)

        with patch.object(engineering_objects.EngineeringObjects, 'step', restart_landing):
            assert _erase(aws, worker_context)['status'] == 'completed'

        left = _left(aws)
        assert (seeds['first'] in left, seeds['late'] in left) == (False, False)
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == ERASED


class TestTheJobsRecord:
    def test_the_jobs_record_is_put_before_the_first_delete(self, aws, engineering, worker_context):
        """D5: the erasure's record before its first change (round 1's tenets and commit reviews), here a person whose
        only trace is an ended engineering run: the objects' first page finds it already put."""
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_ENDED, dana).end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)
        _put(aws, _run_objects(RUN_ENDED), versions=1)
        seen: list[int] = []
        step = engineering_objects.EngineeringObjects.step

        def recorded_first(self: Any, prefix: str, after: Any) -> tuple[int, dict[str, str] | None, bool]:
            seen.append(len(_records(aws)))
            return step(self, prefix, after)

        with patch.object(engineering_objects.EngineeringObjects, 'step', recorded_first):
            assert _erase(aws, worker_context)['status'] == 'completed'

        assert seen
        assert seen[0] == 1   # (this job's own record, put once, before the first delete)


class TestFailingClosed:
    def test_without_the_bucket_a_reached_run_fails_the_job_and_keeps_its_values(self, aws, engineering,
                                                                               worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_ENDED, dana).end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)

        with patch.object(handler, 'ENGINEERING_WORKSPACE_BUCKET', ''):
            result = _erase(aws, worker_context)

        assert result['status'] == 'failed'
        assert _job(aws)['error'] == ('Run failed (EngineeringBucketUnset): '
                                      + engineering_actors.EngineeringBucketUnset.what_to_do)
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == dana   # (a rerun finds it)

    def test_a_failed_delete_fails_the_job_and_a_rerun_finishes(self, aws, engineering, worker_context):
        """The objects go before the values: a job that fails among them leaves the run naming the person."""
        dana = _account(engineering, ADDRESS, username='dana')
        _started(engineering, RUN_ENDED, dana).end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)
        objects = _run_objects(RUN_ENDED)
        _put(aws, objects, versions=1)
        refusing = MagicMock(side_effect=RuntimeError('engineering object versions could not be deleted'))

        with patch.object(engineering_objects.EngineeringObjects, 'step', refusing):
            assert _erase(aws, worker_context)['status'] == 'failed'
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == dana

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'
        assert _left(aws) == {objects['manifest']: 1}
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == ERASED


class TestThePager:
    @pytest.mark.usefixtures('engineering')   # (voc-eng-workspace, versioned)
    def test_a_page_at_a_time_ends_with_the_kept_manifest_spread_over_pages(self, aws):
        """Many manifest versions and many objects, two versions a page: every other object goes, the walk ends."""
        prefix = engineering_objects.run_prefix(ENGINEERING_WORKSPACE, RUN_ENDED)
        keys = {f'm{n}': f'{prefix}_manifest/v{n:04d}.json' for n in range(3)}
        keys |= {f'o{n}': f'{prefix}fixer-{n}/commits/abc/_transcripts/attempt-1/0001.jsonl' for n in range(3)}
        _put(aws, keys)
        eraser = engineering_objects.EngineeringObjects(aws['s3'], ENGINEERING_BUCKET)

        more, deleted = _erased_to_the_end(eraser, prefix)

        assert (more, deleted) == (False, 6)
        assert _left(aws) == {key: 2 for name, key in keys.items() if name.startswith('m')}

    def test_a_listing_that_answers_where_it_started_fails_named(self):
        s3 = MagicMock()
        s3.list_object_versions.return_value = {'Versions': [], 'IsTruncated': True}
        eraser = engineering_objects.EngineeringObjects(s3, ENGINEERING_BUCKET)
        with pytest.raises(engineering_objects.ObjectsKeptChanging):
            eraser.step(engineering_objects.run_prefix(ENGINEERING_WORKSPACE, RUN_ENDED), None)

    @pytest.mark.parametrize('carried', [
        'no', {'prefixes': [OWN], 'after': None, 'extra': 1}, {'prefixes': [OWN], 'after': {'key': 'ws/y/k', 'version': 'v'}},
        {'prefixes': [OWN], 'after': f'{OWN}k'},
        {'prefixes': [], 'after': {'key': f'{OWN}k', 'version': 'v'}},
        {'prefixes': [OWN] * (engineering_objects.MAX_PREFIXES + 1), 'after': None},
        # (security's round 1) a forged hand-over: a scope's whole runs, another run's, another scope's seeds
        {'prefixes': ['ws/default/runs/'], 'after': None}, {'prefixes': ['ws/default/'], 'after': None},
        {'prefixes': [engineering_objects.run_prefix('default', RUN_OTHER)], 'after': None},
        {'prefixes': [engineering_objects.seed_prefix('other', RUN_OTHER)], 'after': None},
        {'prefixes': ['ws/default/runs/x/_seed/'], 'after': None},
    ], ids=repr)
    def test_a_carried_state_of_the_wrong_shape_is_refused(self, carried: Any):
        with pytest.raises(ValueError, match='bad'):
            engineering_objects.checked_objects(carried, 'bad', scope='default', run_id=RUN_ENDED)

    def test_a_carried_state_of_the_run_and_its_childrens_seeds_is_kept(self):
        seeds = engineering_objects.seed_prefix('default', RUN_OTHER)
        state = {'prefixes': [*engineering_objects.run_prefixes('default', RUN_ENDED), seeds],
                 'after': {'key': f'{OWN}_manifest/v1.json', 'version': 'v'}}
        assert engineering_objects.checked_objects(dict(state), 'bad', scope='default', run_id=RUN_ENDED) == state

    @pytest.mark.usefixtures('engineering')
    def test_keys_before_the_manifest_split_versions_and_a_marker_go_and_the_count_leaves_the_marker(self, aws):
        """(quality's round 1) keys sorting before ``_manifest/``, a deleted key's versions over a page boundary after
        the last kept key, and a delete marker: all gone but the manifest, the walk ended, the marker not counted."""
        prefix = engineering_objects.run_prefix(ENGINEERING_WORKSPACE, RUN_ENDED)
        keys = {'early': f'{prefix}0-first/x.json', 'kiro': f'{prefix}Kiro/s.tgz',
                'manifest': f'{prefix}_manifest/v1.json', 'late': f'{prefix}zz-late/x.json'}
        _put(aws, keys, versions=3)
        aws['s3'].delete_object(Bucket=ENGINEERING_BUCKET, Key=keys['late'])   # a delete marker over its 3 versions
        eraser = engineering_objects.EngineeringObjects(aws['s3'], ENGINEERING_BUCKET)

        more, deleted = _erased_to_the_end(eraser, prefix)

        assert (more, deleted) == (False, 9)   # (3 keys x 3 versions; the marker not counted)
        assert _left(aws) == {keys['manifest']: 3}


class TestACopyUnderDefaultsId:
    """Before M3's step 7 (-c migrationDefault, 3g3-c slice 2b) the walk takes the copies M2 made under default's id
    too: a copied run's objects go there, and that workspace's exports, which may hold copies of them, are swept."""

    def test_its_objects_go_and_its_workspaces_exports_are_swept(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS, username='dana')
        engineering['engineering'].put_item(Item={'pk': f'WS#{SCOPE_ID}#RUN#{RUN_COPY}', 'sk': 'META',
                                                  'run_id': RUN_COPY, 'status': 'done', 'started_by': dana})
        engineering['engineering'].put_item(Item={'pk': f'WS#{SCOPE_ID}#RUNLIST#2026-11', 'sk': NOVEMBER_ROW,
                                                  'run_id': RUN_COPY})
        transcript = f'{engineering_objects.run_prefix(SCOPE_ID, RUN_COPY)}fixer-0/commits/abc/_transcripts/a/1.jsonl'
        _put(aws, {'transcript': transcript}, versions=1)
        _list_workspace(aws, SCOPE_ID, 'Default')
        export = f'ws/{SCOPE_ID}/exports/exp_1/workspace.zip'
        aws['s3'].put_object(Bucket=BUCKET, Key=export, Body=b'zip')

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)), \
                patch.object(engineering_lineage, 'MIGRATION_DEFAULT', SCOPE_ID):
            assert _erase(aws, worker_context)['status'] == 'completed'

        assert transcript not in _left(aws, f'ws/{SCOPE_ID}/')
        assert aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=export).get('Versions', []) == []


class TestTheGrants:
    def test_the_stacks_prefixes_are_the_ones_the_walk_deletes_under(self):
        """lib/stacks/retention-engineering-objects.ts ``engineeringObjectPrefixes`` (LOCKSTEP): a run's prefix (its
        children's seeds under their own) and its reports' prefix, each scope's, as the walk builds them."""
        source = RETENTION_WORKER.with_name('retention-engineering-objects.ts').read_text()
        found = re.search(r'return \[`ws/\$\{scope\}/runs/\*`, `ws/\$\{scope\}/reports/\*`\];', source)
        assert found is not None
        assert engineering_objects.run_prefix('S', 'R') == 'ws/S/runs/R/'
        assert engineering_objects.reports_prefix('S', 'R') == 'ws/S/reports/R/'
        assert engineering_objects.seed_prefix('S', 'C').startswith(engineering_objects.run_prefix('S', 'C'))


class TestHandedOverEveryStep:
    def test_one_row_and_one_version_a_page_resumes_every_stage_of_the_objects(self, aws, engineering):
        """(quality's round 1) every stage handed over as the worker carries it (JSON): the runs list, the META, each
        prefix, the ``CHILD#`` pages and each object version; every object goes but the manifests, and the parent ends
        cleared."""
        dana, _oscar, _store = _restarted_by_another(engineering)
        objects = _run_objects(RUN_ENDED)
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, _child_of(RUN_ENDED))}parent-task/seed.json'
        _put(aws, {**objects, 'seed': seed})
        run: dict[str, Any] = {}
        tables = {'engineering': engineering['engineering'], 'aggregates': aws['aggregates']}

        def step(part: dict[str, Any]) -> dict[str, Any] | None:
            return engineering_actors.actors_step(run, tables, None, part, {dana}, lambda: None, clock=lambda: NOW,
                                                  objects=erasure.walk_objects())

        with patch.object(engineering_actors, 'PAGE', 1), patch.object(engineering_objects, 'MAX_VERSIONS', 1):
            parts = walked(engineering_actors.actors_start({'engineering': engineering['engineering']}, None), step,
                           cap=2000)

        states = [part['objects'] for part in parts if part.get('mode') == 'objects']
        assert any(state['after'] is not None for state in states)   # (a prefix resumed past a kept key)
        assert any(not state['children'] and state['from'] is not None for state in states)   # (a CHILD# page)
        assert _left(aws) == {objects['manifest']: 2}
        assert _rows(engineering, RUN_ENDED)['META']['started_by'] == ERASED


class TestAForgedSeed:
    def test_a_carried_seed_of_a_run_this_one_never_restarted_fails_the_job_and_keeps_it(self, aws, engineering):
        """(commit's round 2) a hand-over naming the seeds of another ended run of the scope: the reached run's own
        ``CHILD#`` row for it is read first, and without one the step fails (ValueError), nothing of the other run
        deleted."""
        dana = _account(engineering, ADDRESS, username='dana')
        oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
        _started(engineering, RUN_ENDED, dana).end(RUN_ENDED, 'done', now=NOVEMBER + 60, actor=dana)
        _started(engineering, RUN_OTHER, oscar).end(RUN_OTHER, 'done', now=NOVEMBER + 90, actor=oscar)
        theirs = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, RUN_OTHER)}task/seed.json'
        _put(aws, {'theirs': theirs}, versions=1)
        listed = next(row['sk'] for row in engineering['engineering'].scan()['Items']
                      if str(row['sk']).endswith(RUN_ENDED) and str(row['pk']).startswith('WS#default#RUNLIST#'))
        part = {**engineering_actors._scope_start(0), 'month': '2026-11', 'listed': True, 'runs': [listed],
                'mode': 'objects', 'objects': {'children': True, 'from': None, 'held': False, 'after': None,
                                               'prefixes': [engineering_objects.seed_prefix(ENGINEERING_WORKSPACE,
                                                                                            RUN_OTHER)]}}
        tables = {'engineering': engineering['engineering'], 'aggregates': aws['aggregates']}

        with pytest.raises(ValueError, match='engineering actors walk'):
            engineering_actors.actors_step({}, tables, None, part, {dana}, lambda: None, clock=lambda: NOW,
                                           objects=erasure.walk_objects())

        assert theirs in _left(aws)
