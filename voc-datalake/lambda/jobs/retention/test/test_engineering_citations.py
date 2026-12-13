"""voc-retention's erasure by email reaches the ended engineering runs that cite the person's erased reviews (7.589.00,
the engineering bucket's erasure, part B; TENETS.md D5): their objects go as a run's that names the person, before the
lineage pass removes the ids (engineering_citations.py, engineering_actors.py)."""
from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, Final, cast
from unittest.mock import patch

import pytest

from engineering.connectors.identity import WORKSPACE as ENGINEERING_WORKSPACE
from jobs.retention import (
    board_ballots,
    boards,
    engineering_actors,
    engineering_citations,
    engineering_lineage,
    engineering_objects,
    handler,
)
from jobs.retention.runs import AUDIT_PK
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.conftest import erasure_job, put_feedback
from jobs.retention.test.test_engineering_actor_erasure import _child_of, _restarted, _started
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    OTHER_ADDRESS,
    SECOND_JOB,
    _account,
    _erase,
    _meta,
    _run_row,
)
from jobs.retention.test.test_engineering_objects_erasure import _left, _put, _run_objects
from jobs.retention.test.test_radar_people_fields import _job

#: voc-engineering, voc-agents, the user pool and voc-eng-workspace (test_engineering_erasure.py's fixture).
engineering = erasure.engineering
RUN_CITES: Final = '01JE00000000000000000000C1'
RUN_OTHER: Final = '01JE00000000000000000000C2'
#: A parent run (its restart, ``_child_of``, ends in C5).
RUN_PARENT: Final = '01JE00000000000000000000P5'
STARTED: Final = int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp())
#: The other person's own erasure job (a job id of the worker's form).
OTHER_JOB: Final = 'er_0000000000c3'
#: An address the address guard refuses (shared/ops_alerts.py): no account can hold it.
QUOTED_ADDRESS: Final = "o'reviewer@example.com"
#: The address's third erasure job.
THIRD_JOB: Final = 'er_0000000000c4'
#: A workspace of the deployment (its own erasure jobs walk no engineering run).
WORKSPACE: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The engineering scope's own workspace, beside ``default`` (engineering_lineage.py ``ERASURE_SCOPES``).
SECOND_SCOPE: Final = 'ws_01JE0000000000000000000099'
UNDER_WAY: Final = 'engineering_runs_under_way'
COMPLETE: Final = 'engineering_runs_complete'


def _status(engineering, run_id: str, status: str) -> None:
    engineering['engineering'].update_item(Key={'pk': f'WS#default#RUN#{run_id}', 'sk': 'META'},
                                           UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                           ExpressionAttributeValues={':s': status})


def _reviews(aws) -> None:
    put_feedback(aws, 'fb_theirs', metadata={'email': ADDRESS})
    put_feedback(aws, 'fb_other', metadata={'email': OTHER_ADDRESS})


class TestARunCitingThePersonsReviews:
    def test_its_objects_go_and_the_lineage_pass_then_removes_the_id(self, aws, engineering, worker_context):
        """It names nobody erased; it cites a review this erasure deletes: reached, its objects gone but its manifest,
        then the lineage pass marks its META."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs', 'fb_other'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_other']

    def test_a_run_citing_only_another_persons_erased_review_keeps_every_object(self, aws, engineering,
                                                                                worker_context):
        """The other person's review was erased by their own erasure (its tombstone, another value_hash): it is not
        this person's, so the run citing it alone is not reached by this person's erasure."""
        _reviews(aws)
        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'
        _run_row(engineering, RUN_OTHER, STARTED, ['fb_other'])
        objects = _run_objects(RUN_OTHER)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert set(_left(aws)) == set(objects.values())

    def test_a_rerun_reaches_a_run_citing_a_review_an_earlier_job_of_the_address_deleted(self, aws, engineering,
                                                                                    worker_context):
        """The review went with the first job (nothing to delete the second time): the second job finds its tombstone
        by the first job's audit row (the same value_hash) and reaches the run the first left (written here after)."""
        _reviews(aws)
        _erase(aws, worker_context)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}

    def test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended(self, aws, engineering,
                                                                                      worker_context):
        """Left as it is while under way: every object kept, counted under way (the erasure not complete) and its ids
        left by the lineage pass, so the rerun once it ends still finds it by them."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        _status(engineering, RUN_CITES, 'running')
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert set(_left(aws)) == set(objects.values())
        assert (_job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, False)
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert 'erased_evidence' not in _meta(engineering, RUN_CITES)

        _status(engineering, RUN_CITES, 'done')
        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True

    def test_a_run_under_way_keeps_its_ids_through_another_persons_erasure(self, aws, engineering, worker_context):
        """The first job left the run (under way) and is not complete: another person's erasure between leaves the
        person's id (no job of the address has completed the engineering runs), so the rerun once the run ends still
        finds it by it (the second GO review's finding)."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        _status(engineering, RUN_CITES, 'running')
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)
        assert _erase(aws, worker_context)['status'] == 'completed'
        assert _job(aws).get(COMPLETE) is False
        _status(engineering, RUN_CITES, 'done')

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert set(_left(aws)) == set(objects.values())

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []

    def test_a_workspace_job_of_the_address_settles_nothing(self, aws, engineering, worker_context):
        """A workspace's own erasure of the address walks the ballots, never the engineering runs: its row's
        ``engineering_runs_complete`` (true) does not settle the address, so the run the deployment's job left under way
        keeps its ids through that job and another person's (the fourth GO review's finding)."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        _status(engineering, RUN_CITES, 'running')
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)
        assert _erase(aws, worker_context)['status'] == 'completed'
        _status(engineering, RUN_CITES, 'done')
        theirs = aws['aggregates'].query(KeyConditionExpression='pk = :pk',
                                         ExpressionAttributeValues={':pk': AUDIT_PK})['Items'][0]['value_hash']
        aws['aggregates'].put_item(Item={'pk': AUDIT_PK, 'sk': '2026-11-30T09:00:00+00:00#0000000000ws',
                                         'run_id': '0000000000ws', 'mode': 'erase', 'status': 'completed',
                                         'workspace_id': WORKSPACE, 'engineering_runs_complete': True,
                                         'field': 'email', 'value_hash': theirs,
                                         'started_at': '2999-01-01T00:00:00+00:00',
                                         'finished_at': '2999-01-01T00:01:00+00:00'})   # (after the first job)

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'
        assert _left(aws) == {objects['manifest']: 1}

    def test_an_earlier_completed_job_settles_none_of_a_later_jobs_ids(self, aws, engineering, worker_context):
        """The address's first erasure completed; the person's later review is cited by a run under way, which the
        second job leaves: the first job's row (it ended before the second began) settles nothing of the second's, so
        the id stays for the third, which reaches the run once it ends (the fifth GO review's finding)."""
        _reviews(aws)
        assert _erase(aws, worker_context)['status'] == 'completed'
        put_feedback(aws, 'fb_later', metadata={'email': ADDRESS})
        _run_row(engineering, RUN_CITES, STARTED, ['fb_later'])
        _status(engineering, RUN_CITES, 'running')
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'
        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_later']
        _status(engineering, RUN_CITES, 'done')
        assert _erase(aws, worker_context, job_id=THIRD_JOB)['status'] == 'completed'
        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []

    def test_an_erasure_by_email_of_one_source_keeps_the_ids_for_the_whole_one(self, aws, engineering,
                                                                               worker_context):
        """One limited to a source deletes the review but walks no engineering run: the run keeps its id, and the
        address's erasure of every source reaches it and then takes it (the fifth GO review's finding)."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)
        one_source = erasure_job(aws, OTHER_JOB, 'email', ADDRESS, legal_basis='GDPR art. 17', source='web',
                                 started_by_sub='sub-admin')

        assert handler.handle_event(one_source, worker_context)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert set(_left(aws)) == set(objects.values())
        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'
        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []

    def test_a_job_that_failed_before_its_walk_leaves_the_ids_for_the_rerun(self, aws, engineering, worker_context):
        """The first job deleted the review (its tombstone written) and failed before it walked the engineering runs:
        another person's erasure between leaves the run's id (the first job's address has walked no run), and the
        rerun reaches the run and then takes the id (the third GO review's finding)."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)
        with patch.object(engineering_actors, 'actors_start', side_effect=RuntimeError('stopped before the walk')):
            assert _erase(aws, worker_context)['status'] == 'failed'
        assert aws['aggregates'].get_item(Key={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_theirs'}).get('Item')

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert set(_left(aws)) == set(objects.values())

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []

    def test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun(self, aws, engineering,
                                                                                 worker_context):
        """Reached by a citation alone, its child still running (it reads its seeds): the parent is counted under way
        and its ids left by the lineage pass, so the rerun once the child ends reaches it and the child's seeds go (the
        GO review's finding)."""
        oscar = _account(engineering, OTHER_ADDRESS, username='oscar')
        _reviews(aws)
        store = _started(engineering, RUN_PARENT, oscar)
        store.end(RUN_PARENT, 'done', now=STARTED + 60, actor=oscar)
        parent = {'pk': f'WS#{ENGINEERING_WORKSPACE}#RUN#{RUN_PARENT}', 'sk': 'META'}
        engineering['engineering'].update_item(Key=parent, UpdateExpression='SET feedback = :f',
                                               ExpressionAttributeValues={':f': {'ids': ['fb_theirs'], 'count': 1}})
        _restarted(store, RUN_PARENT, oscar, STARTED + 120)
        child = {'pk': f'WS#{ENGINEERING_WORKSPACE}#RUN#{_child_of(RUN_PARENT)}', 'sk': 'META'}
        engineering['engineering'].update_item(Key=child, UpdateExpression='SET #s = :s',
                                               ExpressionAttributeNames={'#s': 'status'},
                                               ExpressionAttributeValues={':s': 'active'})
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, _child_of(RUN_PARENT))}parent-task/seed.json'
        _put(aws, {'seed': seed}, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert seed in _left(aws)
        assert (_job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, False)
        assert _meta(engineering, RUN_PARENT)['feedback']['ids'] == ['fb_theirs']
        engineering['engineering'].update_item(Key=child, UpdateExpression='SET #s = :s',
                                               ExpressionAttributeNames={'#s': 'status'},
                                               ExpressionAttributeValues={':s': 'done'})

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert seed not in _left(aws)
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True
        assert _meta(engineering, RUN_PARENT)['feedback']['ids'] == []

    def test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome(self, aws, engineering,
                                                                                      worker_context):
        """No account: the ballots phase walks the engineering runs alone (no board), reaches the citing run, and the
        phase and the engineering walk read as done."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        job = _job(aws)
        assert (job.get('board_ballots_walked'), job.get(COMPLETE), job.get(UNDER_WAY)) == (True, True, None)
        assert _left(aws) == {objects['manifest']: 1}

    def test_an_address_the_guard_refuses_still_reaches_the_runs_citing_its_reviews(self, aws, engineering,
                                                                                     worker_context):
        """An address no account can hold (an apostrophe: ``guard_address`` refuses it) still had its reviews erased:
        the deployment's job walks the runs for it all the same, so the run citing one loses its objects and the job
        reads complete only after that walk (the sixth GO review's finding)."""
        put_feedback(aws, 'fb_quoted', metadata={'email': QUOTED_ADDRESS})
        _run_row(engineering, RUN_CITES, STARTED, ['fb_quoted'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context, QUOTED_ADDRESS)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []
        assert _job(aws).get(COMPLETE) is True

    def test_an_address_with_an_account_reaches_a_run_that_only_cites_its_review(self, aws, engineering,
                                                                                worker_context):
        """The verified account's walk matches people and citations both: a run naming nobody, citing the review."""
        _account(engineering, ADDRESS, username='dana')
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        objects = _run_objects(RUN_CITES)
        _put(aws, objects, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}

    def test_the_audit_is_read_once_across_runs_and_scopes(self, aws, engineering, worker_context):
        """Two citing runs in ``default`` and one in the engineering scope's workspace: the person's state is read at
        the first and carried to the walk's end."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        _run_row(engineering, RUN_OTHER, STARTED, ['fb_theirs'])
        pk = f'WS#{SECOND_SCOPE}#RUN#{RUN_CITES}'
        engineering['engineering'].put_item(Item={'pk': pk, 'sk': 'META', 'run_id': RUN_CITES, 'status': 'done',
                                                  'feedback': {'ids': ['fb_theirs'], 'count': 1}})
        engineering['engineering'].put_item(Item={'pk': f'WS#{SECOND_SCOPE}#RUNLIST#2026-11',
                                                  'sk': f'RUN#2026-11-21T09:00:00Z#{RUN_CITES}', 'run_id': RUN_CITES})
        read = engineering_citations.person_state

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default', SECOND_SCOPE)), \
                patch.object(engineering_citations, 'person_state', wraps=read) as spy:
            assert _erase(aws, worker_context)['status'] == 'completed'

        assert spy.call_count == 1


class TestThePersonsState:
    def test_this_run_and_the_audited_runs_of_the_same_hash_and_their_sources(self, aws):
        rows = [{'run_id': 'r_same', 'value_hash': 'h', 'erased_sources': ['web', 'feature_requests']},
                {'run_id': 'r_else', 'value_hash': 'other', 'erased_sources': ['email']}]
        for n, row in enumerate(rows):
            aws['aggregates'].put_item(Item={'pk': AUDIT_PK, 'sk': f'2026-11-2{n}#x', **row})

        state = engineering_citations.person_state(aws['aggregates'], {'run_id': 'r_now', 'value_hash': 'h',
                                                                       'erased_sources': ['csv']})

        assert state == {'runs': ['r_now', 'r_same'], 'sources': ['csv', 'web']}

    @pytest.mark.parametrize('carried', ['no', {'runs': []}, {'runs': [], 'sources': [], 'extra': 1},
                                         {'runs': ['\x00'], 'sources': []}, {'runs': 'r', 'sources': []}], ids=repr)
    def test_a_carried_state_of_the_wrong_shape_is_refused(self, carried: Any):
        with pytest.raises(ValueError, match='citations state'):
            engineering_citations.checked_state(carried)

    def test_a_meta_without_ids_cites_nothing(self, aws):
        state = {'runs': ['r_now'], 'sources': ['web']}
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_x', 'run_id': 'r_now'})

        assert engineering_citations.cites(aws['aggregates'], state, []) is False
        assert engineering_citations.cites(aws['aggregates'], {**state, 'sources': []}, ['fb_x']) is False

    @pytest.mark.parametrize(('written_by', 'reached'), [('r_now', True), ('r_else', False)])
    def test_the_engineering_scope_workspaces_tombstone_counts_by_its_run(self, aws, written_by: str, reached: bool):
        """With the engineering scope a workspace, its tombstones (``{ws}#{id}``) count, by the run that wrote them."""
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': f'{SECOND_SCOPE}#fb_x',
                                         'run_id': written_by})

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default', SECOND_SCOPE)):
            found = engineering_citations.cites(aws['aggregates'], {'runs': ['r_now'], 'sources': ['web']}, ['fb_x'])

        assert found is reached


def test_a_workspace_jobs_cursor_never_walks_the_engineering_runs():
    """A ``cited_only`` cursor is the deployment's job's alone: a workspace's (named) is refused."""
    walk = cast(board_ballots.BoardBallotEraser, SimpleNamespace(_run={}, _people=frozenset(), _usernames=frozenset()))

    with pytest.raises(ValueError, match='board ballot person is not one'):
        board_ballots.BoardBallotEraser._cited_only_step(walk, {'at': {}}, [], 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def test_the_email_field_is_the_boards_one():
    """engineering_lineage.py's erasure by email is the field boards.py erases by (its own constant: no import)."""
    assert engineering_lineage._EMAIL_FIELD == boards.ERASE_FIELD
