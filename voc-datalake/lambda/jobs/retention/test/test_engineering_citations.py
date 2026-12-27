"""voc-retention's erasure by email reaches the ended engineering runs that cite the person's erased reviews (7.589.00,
the engineering bucket's erasure, part B; TENETS.md D5): their objects go as a run's that names the person, before the
lineage pass removes the ids (engineering_citations.py, engineering_actors.py)."""
from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, Final, cast
from unittest.mock import patch

import pytest

from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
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
from jobs.retention.test.people_records_support import walked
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
#: Since when a carried actors walk began (G71's late pass; engineering_late.py ``SINCE``).
WALK_SINCE: Final = '2026-11-01T00:00:00Z'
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
#: (7.591.00) A reached run held back by a live child it restarted, counted apart from the runs under way.
HELD: Final = 'engineering_runs_held_by_child'
COMPLETE: Final = 'engineering_runs_complete'


def _status(engineering, run_id: str, status: str) -> None:
    _set_status(engineering, {'pk': f'WS#default#RUN#{run_id}', 'sk': 'META'}, status)


def _citing_run(aws, engineering, ids: list[str], *, run_id: str = RUN_CITES, status: str | None = None) -> dict:
    """An ended run of the engineering scope citing ``ids`` (or one ``status`` instead), its objects put once each:
    the objects, by name (test_engineering_objects_erasure.py ``_run_objects``)."""
    _run_row(engineering, run_id, STARTED, ids)
    if status is not None:
        _status(engineering, run_id, status)
    objects = _run_objects(run_id)
    _put(aws, objects, versions=1)
    return objects


def _run_state(aws, engineering, objects: dict, run_id: str = RUN_CITES) -> tuple[str, list[str] | str]:
    """Where a citing run stands, for its test to assert on: ``kept`` (every object still there), ``reached`` (its
    manifest alone), else what is left; and its META's cited ids as stored (a list), or what stands there instead
    (no feedback, no ids, or another value), so no missing or empty value reads as an empty list."""
    left = _left(aws)
    where = ('kept' if set(left) == set(objects.values()) else 'reached' if left == {objects['manifest']: 1}
             else repr(sorted(left)))
    feedback = _meta(engineering, run_id).get('feedback')
    ids = feedback.get('ids', '(no ids)') if isinstance(feedback, dict) else '(no feedback)'
    return where, list(ids) if isinstance(ids, list) else repr(ids)


def _erased_then(aws, context, engineering, objects: dict, *args: str,
                 **kwargs: str) -> tuple[str, str, list[str] | str]:
    """An erasure by email (``_erase``'s arguments) and then where the citing run stands (``_run_state``), for its test
    to assert on in one line: ``(the job's status, kept | reached | what is left, the run's cited ids)``."""
    status = str(_erase(aws, context, *args, **kwargs).get('status'))
    return (status, *_run_state(aws, engineering, objects))


def _another_then_the_rerun(aws, context, engineering, objects: dict) -> list[tuple[str, str, list[str] | str]]:
    """Another person's erasure, then the address's rerun, each followed by where the citing run stands
    (``_erased_then``): what a run left for the rerun should show, kept by the first and reached by the second."""
    return [_erased_then(aws, context, engineering, objects, OTHER_ADDRESS, job_id=OTHER_JOB),
            _erased_then(aws, context, engineering, objects, job_id=SECOND_JOB)]


def _set_status(engineering, key: dict[str, str], status: str) -> None:
    """A run's META (by its key) set to ``status``."""
    engineering['engineering'].update_item(Key=key, UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                           ExpressionAttributeValues={':s': status})


def _reviews(aws) -> None:
    put_feedback(aws, 'fb_theirs', metadata={'email': ADDRESS})
    put_feedback(aws, 'fb_other', metadata={'email': OTHER_ADDRESS})


class TestARunCitingThePersonsReviews:
    def test_its_objects_go_and_the_lineage_pass_then_removes_the_id(self, aws, engineering, worker_context):
        """It names nobody erased; it cites a review this erasure deletes: reached, its objects gone but its manifest,
        then the lineage pass marks its META."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs', 'fb_other'])

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_other']

    def test_a_run_citing_only_another_persons_erased_review_keeps_every_object(self, aws, engineering,
                                                                                worker_context):
        """The other person's review was erased by their own erasure (its tombstone, another value_hash): it is not
        this person's, so the run citing it alone is not reached by this person's erasure."""
        _reviews(aws)
        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'
        objects = _citing_run(aws, engineering, ['fb_other'], run_id=RUN_OTHER)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert set(_left(aws)) == set(objects.values())

    def test_a_rerun_reaches_a_run_citing_a_review_an_earlier_job_of_the_address_deleted(self, aws, engineering,
                                                                                    worker_context):
        """The review went with the first job (nothing to delete the second time): the second job finds its tombstone
        by the first job's audit row (the same value_hash) and reaches the run the first left (written here after)."""
        _reviews(aws)
        _erase(aws, worker_context)
        objects = _citing_run(aws, engineering, ['fb_theirs'])

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _left(aws) == {objects['manifest']: 1}

    def test_a_run_under_way_citing_it_is_counted_kept_and_reached_by_a_rerun_once_ended(self, aws, engineering,
                                                                                      worker_context):
        """Left as it is while under way: every object kept, counted under way (the erasure not complete) and its ids
        left by the lineage pass, so the rerun once it ends still finds it by them."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'], status='running')

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert set(_left(aws)) == set(objects.values())
        assert (_job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, False)
        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']
        assert 'erased_evidence' not in _meta(engineering, RUN_CITES)

        _status(engineering, RUN_CITES, 'done')
        assert _erased_then(aws, worker_context, engineering, objects, job_id=SECOND_JOB) == (
            'completed', 'reached', [])
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True

    def test_a_run_under_way_keeps_its_ids_through_another_persons_erasure(self, aws, engineering, worker_context):
        """The first job left the run (under way) and is not complete: another person's erasure between leaves the
        person's id (no job of the address has completed the engineering runs), so the rerun once the run ends still
        finds it by it (the second GO review's finding)."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'], status='running')
        assert _erase(aws, worker_context)['status'] == 'completed'
        assert _job(aws).get(COMPLETE) is False
        _status(engineering, RUN_CITES, 'done')

        assert _another_then_the_rerun(aws, worker_context, engineering, objects) == [
            ('completed', 'kept', ['fb_theirs']), ('completed', 'reached', [])]
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True

    def test_a_workspace_job_of_the_address_settles_nothing(self, aws, engineering, worker_context):
        """A workspace's own erasure of the address walks the ballots, never the engineering runs: its row's
        ``engineering_runs_complete`` (true) does not settle the address, so the run the deployment's job left under way
        keeps its ids through that job and another person's (the fourth GO review's finding)."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'], status='running')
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
        objects = _citing_run(aws, engineering, ['fb_later'], status='running')

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'
        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_later']
        _status(engineering, RUN_CITES, 'done')
        assert _erased_then(aws, worker_context, engineering, objects, job_id=THIRD_JOB) == (
            'completed', 'reached', [])

    def test_an_erasure_by_email_of_one_source_keeps_the_ids_for_the_whole_one(self, aws, engineering,
                                                                               worker_context):
        """One limited to a source deletes the review but walks no engineering run: the run keeps its id, and the
        address's erasure of every source reaches it and then takes it (the fifth GO review's finding)."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'])
        one_source = erasure_job(aws, OTHER_JOB, 'email', ADDRESS, legal_basis='GDPR art. 17', source='web',
                                 started_by_sub='sub-admin')

        assert handler.handle_event(one_source, worker_context)['status'] == 'completed'

        assert _run_state(aws, engineering, objects) == ('kept', ['fb_theirs'])
        assert _erased_then(aws, worker_context, engineering, objects, job_id=SECOND_JOB) == (
            'completed', 'reached', [])

    def test_a_job_that_failed_before_its_walk_leaves_the_ids_for_the_rerun(self, aws, engineering, worker_context):
        """The first job deleted the review (its tombstone written) and failed before it walked the engineering runs:
        another person's erasure between leaves the run's id (the first job's address has walked no run), and the
        rerun reaches the run and then takes the id (the third GO review's finding)."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'])
        with patch.object(engineering_actors, 'actors_start', side_effect=RuntimeError('stopped before the walk')):
            assert _erase(aws, worker_context)['status'] == 'failed'
        assert aws['aggregates'].get_item(Key={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_theirs'}).get('Item')

        assert _another_then_the_rerun(aws, worker_context, engineering, objects) == [
            ('completed', 'kept', ['fb_theirs']), ('completed', 'reached', [])]

    def test_a_cited_parent_whose_child_is_under_way_keeps_its_ids_for_the_rerun(self, aws, engineering,
                                                                                 worker_context):
        """Reached by a citation alone, its child still running (it reads its seeds): the parent is counted held by
        its child (7.591.00; not under way) and its ids left by the lineage pass, so the rerun once the child ends reaches it and the child's seeds go (the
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
        _set_status(engineering, child, 'active')
        seed = f'{engineering_objects.seed_prefix(ENGINEERING_WORKSPACE, _child_of(RUN_PARENT))}parent-task/seed.json'
        _put(aws, {'seed': seed}, versions=1)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert seed in _left(aws)
        assert (_job(aws).get(HELD), _job(aws).get(UNDER_WAY), _job(aws).get(COMPLETE)) == (1, None, False)
        assert _meta(engineering, RUN_PARENT)['feedback']['ids'] == ['fb_theirs']
        _set_status(engineering, child, 'done')

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert seed not in _left(aws)
        assert _job(aws, SECOND_JOB).get(COMPLETE) is True
        assert _meta(engineering, RUN_PARENT)['feedback']['ids'] == []

    def test_an_address_no_account_holds_walks_the_runs_alone_and_records_its_outcome(self, aws, engineering,
                                                                                      worker_context):
        """No account: the ballots phase walks the engineering runs alone (no board), reaches the citing run, and the
        phase and the engineering walk read as done."""
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'])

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
        objects = _citing_run(aws, engineering, ['fb_quoted'])

        assert _erased_then(aws, worker_context, engineering, objects, QUOTED_ADDRESS) == (
            'completed', 'reached', [])
        assert _job(aws).get(COMPLETE) is True

    def test_an_address_with_an_account_reaches_a_run_that_only_cites_its_review(self, aws, engineering,
                                                                                worker_context):
        """The verified account's walk matches people and citations both: a run naming nobody, citing the review."""
        _account(engineering, ADDRESS, username='dana')
        _reviews(aws)
        objects = _citing_run(aws, engineering, ['fb_theirs'])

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

    def test_a_meta_without_ids_cites_nothing_and_reads_no_tombstone(self, aws):
        """No ids, or a person who erased from no source: no citation, and no tombstone read for it."""
        state = {'runs': ['r_now'], 'sources': ['web']}

        with patch.object(engineering_citations, 'batch_get_all', return_value=[]) as read:
            assert engineering_citations.cites(aws['aggregates'], state, [], 'default') is False
            assert engineering_citations.cites(aws['aggregates'], {**state, 'sources': []}, ['fb_x'], 'default') is False

        read.assert_not_called()

    @pytest.mark.parametrize(('written_by', 'reached'), [('r_now', True), ('r_else', False)])
    def test_the_engineering_scope_workspaces_tombstone_counts_by_its_run(self, aws, written_by: str, reached: bool):
        """With the engineering scope a workspace, its tombstones (``{ws}#{id}``) count, by the run that wrote them."""
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': f'{SECOND_SCOPE}#fb_x',
                                         'run_id': written_by})

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default', SECOND_SCOPE)):
            found = engineering_citations.cites(aws['aggregates'], {'runs': ['r_now'], 'sources': ['web']}, ['fb_x'],
                                                'default')

        assert found is reached

    @pytest.mark.parametrize(('written_in', 'reached'), [(SECOND_SCOPE, True), (None, False)])
    def test_another_workspaces_run_counts_its_own_tombstones_only(self, aws, written_in: str | None, reached: bool):
        """(8.00.00 per workspace) A run of another workspace's scope is looked up under that workspace's tombstones
        (``{ws}#{id}``) alone, never the deployment's (D8)."""
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web',
                                         'sk': 'fb_x' if written_in is None else f'{written_in}#fb_x',
                                         'run_id': 'r_now'})

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)):
            found = engineering_citations.cites(aws['aggregates'], {'runs': ['r_now'], 'sources': ['web']}, ['fb_x'],
                                                SECOND_SCOPE)

        assert found is reached


def _refused_cited_only(here: dict[str, Any], people: list[str], only: str | None) -> None:
    """``_cited_only_step`` refuses the cursor before any step of the walk. The eraser is a stand-in with the fields
    the step reads (its ``__init__`` builds the directory and saved rows these checks never reach), and the walk's
    next step is stubbed, so a cursor let through returns a next part and the test fails at ``pytest.raises``."""
    walk = cast(board_ballots.BoardBallotEraser, SimpleNamespace(
        _run={} if only is None else {'workspace_id': only}, _people=frozenset(), _usernames=frozenset(), _tables={}, _started=lambda: None,
        _clock=lambda: None, _objects=None, _recorded=False, _workspaces=None))
    walk_ns = cast(Any, walk)
    walk_ns._cited_listed_step = lambda here, recorded: board_ballots.BoardBallotEraser._cited_listed_step(
        walk, here, recorded)
    with patch.object(board_ballots.person_walks, 'scope_step', return_value={'next': 1}), \
            pytest.raises(ValueError, match='board ballot person is not one'):
        board_ballots.BoardBallotEraser._cited_only_step(walk, here, people)


def test_a_workspace_jobs_cursor_never_walks_the_listing():
    """(8.00.00 per workspace) A workspace's own ``cited_only`` cursor walks its own runs only: one carrying the
    listed workspaces' walk is refused."""
    _refused_cited_only({board_ballots.CITED_LISTED: {}}, [], 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def test_the_email_field_is_the_boards_one():
    """engineering_lineage.py's erasure by email is the field boards.py erases by (runs.py's constant, its one home)."""
    assert engineering_lineage.EMAIL_FIELD == boards.ERASE_FIELD


def _lineage(aws) -> engineering_lineage.EngineeringLineage:
    """A lineage pass of an erasure, over voc-aggregates alone (its cap's read)."""
    return engineering_lineage.EngineeringLineage(
        {'run_id': 'r_now', 'mode': 'erase'},
        {engineering_lineage.STORE_ENGINEERING: None, engineering_lineage.STORE_AGENTS: None,
         'aggregates': aws['aggregates']})


def _read_at_the_cap(read: Any) -> Any:
    """``read()``, a read at its cap that must not be refused: a refusal fails the test here, at its own line."""
    try:
        return read()
    except RuntimeError as refused:
        pytest.fail(f'refused at the cap: {refused}')


class TestTheLandingFix:
    """Part B's landing review (voc-lead's 15:56): a workspace's own erasure by email has no engineering walk, and an
    audit row without the walk's flag (before 7.526.00) has none to wait for."""

    @pytest.mark.parametrize('flags', [{'board_ballots_complete': False}, {}], ids=['before-7.526', 'before-7.170'])
    def test_an_audit_row_without_the_flag_has_no_walk_to_wait_for(self, aws, engineering, worker_context,
                                                                    flags: dict[str, bool]):
        """A row with no ``engineering_runs_complete`` (before 7.526.00, whatever its ballots said): its ids go with
        another person's erasure, as before 7.589.00."""
        put_feedback(aws, 'fb_other', metadata={'email': OTHER_ADDRESS})
        aws['aggregates'].put_item(Item={'pk': AUDIT_PK, 'sk': '2026-11-10T09:00:00+00:00#r_old00000000',
                                         'run_id': 'r_old00000000', 'mode': 'erase', 'status': 'completed',
                                         'field': 'email', 'value_hash': 'h_old', 'erased_sources': ['web'],
                                         'started_at': '2026-11-10T08:59:00+00:00',
                                         'finished_at': '2026-11-10T09:00:00+00:00', **flags})
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_old', 'source': 'web',
                                         'mode': 'erase', 'run_id': 'r_old00000000'})
        _run_row(engineering, RUN_CITES, STARTED, ['fb_old'])

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == []

    def test_a_source_limited_erasure_keeps_its_ids_through_another_persons(self, aws, engineering, worker_context):
        """Read back from its audit row (its ``source``): a deployment erasure by email of one source walks no
        engineering run, so another person's erasure after it leaves its ids."""
        _reviews(aws)
        _run_row(engineering, RUN_CITES, STARTED, ['fb_theirs'])
        one_source = erasure_job(aws, SECOND_JOB, 'email', ADDRESS, legal_basis='GDPR art. 17', source='web',
                                 started_by_sub='sub-admin')
        assert handler.handle_event(one_source, worker_context)['status'] == 'completed'

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_theirs']

    def test_a_workspace_jobs_row_settles_by_its_own_walk(self):
        """(8.00.00 per workspace) Every workspace's own job walks its own engineering runs: its row settles by its flag
        once it says it walked them (``engineering_runs_walked``), and reads as one that walked none without it."""
        row = {'field': 'email', 'workspace_id': WORKSPACE, 'engineering_runs_complete': True}

        assert engineering_lineage._walk_complete(row) is False
        assert engineering_lineage._walk_complete({**row, 'engineering_runs_walked': True}) is True
        assert engineering_lineage._walk_complete({**row, 'engineering_runs_walked': True,
                                                   'engineering_runs_complete': False}) is False
        assert engineering_lineage._walk_complete({**row, 'as_deployment_of': WORKSPACE}) is True

    def test_a_workspace_jobs_walk_settles_its_own_scopes_tombstones_only(self):
        """(8.00.00 per workspace, ``covers``) The deployment's job walked every scope; a workspace's own job its own."""
        deployment, own = {'field': 'email'}, {'field': 'email', 'workspace_id': WORKSPACE}

        with patch.object(engineering_lineage, 'ERASURE_SCOPES', ('default',)):
            assert engineering_lineage.covers(deployment, 'default')
            assert engineering_lineage.covers(deployment, WORKSPACE)
            assert engineering_lineage.covers(own, WORKSPACE)
            assert not engineering_lineage.covers(own, 'default')
            assert not engineering_lineage.covers(own, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')


class TestTheRulesPartBAdds:
    """voc-eval's pre-judge of 7.589.00 (13:33): the rules no registered test pinned, one test each."""

    def test_a_writer_with_no_audit_row_keeps_its_ids(self, aws, engineering, worker_context):
        """A tombstone whose run wrote no audit row (under way, or killed before it wrote one) is not settled: another
        person's erasure leaves its id on the run that cites it (engineering_lineage.py ``_unsettled``)."""
        put_feedback(aws, 'fb_other', metadata={'email': OTHER_ADDRESS})
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_ghost', 'source': 'web',
                                         'mode': 'erase', 'run_id': 'r_no_row0000'})
        _run_row(engineering, RUN_CITES, STARTED, ['fb_ghost'])

        assert _erase(aws, worker_context, OTHER_ADDRESS, job_id=OTHER_JOB)['status'] == 'completed'

        assert _meta(engineering, RUN_CITES)['feedback']['ids'] == ['fb_ghost']

    def test_the_persons_state_refuses_an_audit_past_its_caps(self, aws):
        """At ``MAX_AUDIT_ROWS`` audit rows, or ``MAX_RUNS`` runs of the address, the state is read; one past either,
        it is not: the job fails, named, never a partial person."""
        for n in range(2):
            aws['aggregates'].put_item(Item={'pk': AUDIT_PK, 'sk': f'2026-11-2{n}#x', 'run_id': f'r_{n}',
                                             'value_hash': 'h', 'erased_sources': ['web']})
        run = {'run_id': 'r_now', 'value_hash': 'h', 'erased_sources': ['web']}   # (with the two: three runs)

        with patch.object(engineering_lineage, 'MAX_AUDIT_ROWS', 2):
            assert len(_read_at_the_cap(lambda: engineering_citations.person_state(aws['aggregates'], run))['runs']) == 3
        with patch.object(engineering_lineage, 'MAX_AUDIT_ROWS', 1), \
                pytest.raises(RuntimeError, match='reads the citations of'):
            engineering_citations.person_state(aws['aggregates'], run)
        with patch.object(engineering_citations, 'MAX_RUNS', 3):
            assert len(_read_at_the_cap(lambda: engineering_citations.person_state(aws['aggregates'], run))['runs']) == 3
        with patch.object(engineering_citations, 'MAX_RUNS', 2), pytest.raises(RuntimeError, match='more erasures'):
            engineering_citations.person_state(aws['aggregates'], run)

    def test_the_lineage_pass_refuses_an_audit_past_its_cap(self, aws):
        """Its read of the audit rows for the writers' walks: at ``MAX_AUDIT_ROWS`` read, one past it the job fails,
        named."""
        for n in range(2):
            aws['aggregates'].put_item(Item={'pk': AUDIT_PK, 'sk': f'2026-11-2{n}#x', 'run_id': f'r_{n}'})
        lineage = _lineage(aws)

        with patch.object(engineering_lineage, 'MAX_AUDIT_ROWS', 2):
            assert _read_at_the_cap(lambda: lineage._unsettled({'r_0'}, 'default')) == set()   # (r_0's row: no such walk)
        lineage = _lineage(aws)
        with patch.object(engineering_lineage, 'MAX_AUDIT_ROWS', 1), \
                pytest.raises(RuntimeError, match='reads the walks of'):
            lineage._unsettled({'r_0'}, 'default')

    def test_a_carried_persons_state_is_checked_again_on_resume(self, aws, engineering):
        """A hand-over's ``cites`` of the wrong shape fails the step (ValueError), never read as the person's."""
        part = {**engineering_actors._scope_start(0, WALK_SINCE), 'month': '2026-11', 'listed': True, 'runs': [],
                engineering_actors.CITES: {'runs': 'r_now', 'sources': []}}
        tables = {'engineering': engineering['engineering'], 'aggregates': aws['aggregates']}

        with pytest.raises(ValueError, match='citations state'):
            engineering_actors.actors_step({}, tables, None, part, set(), lambda: None,
                                           objects=erasure.walk_objects())

    def test_a_run_reached_by_a_citation_alone_is_never_cleared(self, aws, engineering):
        """No person to match: once its objects go, the walk takes the next run, never the clear pass (nothing of it
        names anyone it could clear)."""
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_x', 'source': 'web', 'mode': 'erase',
                                         'run_id': 'r_now'})
        objects = _citing_run(aws, engineering, ['fb_x'])
        run = {'run_id': 'r_now', 'value_hash': 'h', 'erased_sources': ['web']}
        tables = {'engineering': engineering['engineering'], 'aggregates': aws['aggregates']}
        parts = walked(engineering_actors.actors_start(run, tables, None),
                       lambda part: engineering_actors.actors_step(run, tables, None, part, set(), lambda: None,
                                                                   objects=erasure.walk_objects()), cap=200)

        assert _left(aws) == {objects['manifest']: 1}
        assert engineering_actors.CLEAR not in [part.get('mode') for part in parts]

    def test_a_cited_only_cursor_naming_people_is_refused(self):
        """For an address no account holds there is no person: a cursor naming one is refused."""
        _refused_cited_only({'at': {}}, ['sub-ada'], None)

    def test_a_cited_only_cursor_with_no_place_in_the_walk_is_refused(self):
        _refused_cited_only({'at': None}, [], None)
