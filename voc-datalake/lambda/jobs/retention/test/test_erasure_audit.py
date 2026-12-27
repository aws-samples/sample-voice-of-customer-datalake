"""voc-retention: the engineering phases' reading of earlier erasures (8.00.00, G72 and G73; jobs/retention/
erasure_audit.py, TENETS.md D5).

- G72: an earlier erasure of the same address typed in another case is the same person's, by the address's hash
  (its own ``address_hash``, or for a run before 8.00.00 its job row's ``restart_hash``): its citations are the
  person's (engineering_citations.py ``person_state``) and its unsettled ids settle with a later complete walk of the
  address (engineering_lineage.py ``_unsettled``).
- G73: an erasure puts a ``started`` row before its first phase, in its own partition (``AUDIT#retention`` keeps one
  row per run), and each claim sets its job row's ``claimed_at``; a run killed before its audit row is read, once its
  last claim plus the worker's timeout is past, as one that ended then with its walk not complete.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import engineering_citations, engineering_lineage, erasure_audit, handler
from jobs.retention.runs import AUDIT_PK
from jobs.retention.test.conftest import erasure_job
from shared.digests import sha256_hex
from shared.erasure_jobs import job_key

NOW: Final = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
UPPER: Final = 'Ada@Example.com'
LOWER: Final = 'ada@example.com'
OLD_JOB: Final = 'er_0000000000a1'
KILLED_JOB: Final = 'er_0000000000a2'


def _end_row(run_id: str, value: str, *, started: str, finished: str, complete: bool, job_id: str | None = None,
             address: bool = True) -> dict[str, Any]:
    """An erasure by email's audit row (runs.py ``write_audit``); ``address`` False: one from before 8.00.00."""
    return {'pk': AUDIT_PK, 'sk': f'{finished}#{run_id}', 'run_id': run_id, 'mode': 'erase', 'status': 'completed',
            'field': 'email', 'value_hash': sha256_hex(value), 'erased_sources': ['web'], 'started_at': started,
            'finished_at': finished, 'engineering_runs_complete': complete,
            **({'job_id': job_id} if job_id else {}),
            **({erasure_audit.ADDRESS_HASH: sha256_hex(value.strip().lower())} if address else {})}


def _job_row(aws: dict[str, Any], job_id: str, **fields: Any) -> None:
    aws['aggregates'].put_item(Item={**job_key(job_id, None), 'job_id': job_id, 'status': 'running', **fields})


def _lineage(aws: dict[str, Any], run: dict[str, Any] | None = None,
             now: datetime = NOW) -> engineering_lineage.EngineeringLineage:
    """A lineage pass of another person's erasure, over voc-aggregates alone (its settle rule's reads)."""
    return engineering_lineage.EngineeringLineage(
        run or {'run_id': 'r_now', 'mode': 'erase'},
        {engineering_lineage.STORE_ENGINEERING: None, engineering_lineage.STORE_AGENTS: None,
         'aggregates': aws['aggregates']}, lambda: now)


class TestTheAddressHash:
    def test_an_email_is_trimmed_and_lower_cased(self):
        assert erasure_audit.address_hash('email', f'  {UPPER} ') == sha256_hex(LOWER)

    def test_lower_cased_never_case_folded(self):
        """As the erasure matches (shared/retention.py ``erase_filter``): ß and ss stay two addresses."""
        assert erasure_audit.address_hash('email', 'STRAßE@x.com') != erasure_audit.address_hash('email', 'strasse@x.com')

    def test_another_field_has_none(self):
        assert erasure_audit.address_hash('id', UPPER) is None

    def test_two_runs_of_one_address_in_two_cases_are_the_same(self):
        upper = {'value_hash': sha256_hex(UPPER), erasure_audit.ADDRESS_HASH: sha256_hex(LOWER)}
        lower = {'value_hash': sha256_hex(LOWER), erasure_audit.ADDRESS_HASH: sha256_hex(LOWER)}

        assert erasure_audit.same_address(upper, lower)
        assert not erasure_audit.same_address(upper, {'value_hash': sha256_hex('bo@example.com')})
        assert not erasure_audit.same_address({}, {})


class TestAnEarlierErasureInAnotherCase:
    """G72: "Ada@Example.com" erased first, "ada@example.com" now."""

    def test_its_run_is_the_persons_by_its_address_hash(self, aws):
        aws['aggregates'].put_item(Item=_end_row('r_old', UPPER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=False,
                                                 job_id=OLD_JOB))
        run = {'run_id': 'r_now', 'value_hash': sha256_hex(LOWER), erasure_audit.ADDRESS_HASH: sha256_hex(LOWER),
               'erased_sources': ['app']}

        state = engineering_citations.person_state(aws['aggregates'], run)

        assert sorted(state['runs']) == ['r_now', 'r_old']
        assert sorted(state['sources']) == ['app', 'web']

    def test_a_run_before_8_01_is_matched_by_its_job_rows_restart_hash(self, aws):
        aws['aggregates'].put_item(Item=_end_row('r_old', UPPER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=False,
                                                 job_id=OLD_JOB, address=False))
        _job_row(aws, OLD_JOB, restart_hash=sha256_hex(LOWER))
        run = {'run_id': 'r_now', 'value_hash': sha256_hex(LOWER), erasure_audit.ADDRESS_HASH: sha256_hex(LOWER)}

        assert 'r_old' in engineering_citations.person_state(aws['aggregates'], run)['runs']

    def test_a_run_before_7_550_with_no_restart_hash_is_not(self, aws):
        """Named in the module docstring: its job row kept no hash of the address."""
        aws['aggregates'].put_item(Item=_end_row('r_old', UPPER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=False,
                                                 job_id=OLD_JOB, address=False))
        _job_row(aws, OLD_JOB)
        run = {'run_id': 'r_now', 'value_hash': sha256_hex(LOWER), erasure_audit.ADDRESS_HASH: sha256_hex(LOWER)}

        assert engineering_citations.person_state(aws['aggregates'], run)['runs'] == ['r_now']

    def test_its_ids_settle_with_a_later_complete_walk_of_the_other_case(self, aws):
        """The earlier run did not complete the engineering runs; a later one of the address in the other case did,
        having started after it ended: the earlier run's tombstones are settled (before 8.00.00 they were not)."""
        aws['aggregates'].put_item(Item=_end_row('r_old', UPPER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=False,
                                                 job_id=OLD_JOB, address=False))
        _job_row(aws, OLD_JOB, restart_hash=sha256_hex(LOWER))
        aws['aggregates'].put_item(Item=_end_row('r_later', LOWER, started='2026-12-02T09:00:00+00:00',
                                                 finished='2026-12-02T09:05:00+00:00', complete=True))

        assert _lineage(aws)._unsettled({'r_old'}, 'default') == set()

    def test_a_walk_of_another_address_settles_nothing(self, aws):
        aws['aggregates'].put_item(Item=_end_row('r_old', UPPER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=False))
        aws['aggregates'].put_item(Item=_end_row('r_later', 'bo@example.com', started='2026-12-02T09:00:00+00:00',
                                                 finished='2026-12-02T09:05:00+00:00', complete=True))

        assert _lineage(aws)._unsettled({'r_old'}, 'default') == {'r_old'}


def _started_row(aws: dict[str, Any], run_id: str, job_id: str, value: str, started: str) -> None:
    erasure_audit.write_started(aws['aggregates'], {
        'run_id': run_id, 'started_at': started, 'mode': 'erase', 'job_id': job_id, 'field': 'email',
        'value_hash': sha256_hex(value), erasure_audit.ADDRESS_HASH: sha256_hex(value.strip().lower())})


class TestARunKilledBeforeItsAuditRow:
    """G73: its started row and its job row's last claim bound it."""

    def test_while_it_may_still_run_its_ids_stay(self, aws):
        _started_row(aws, 'r_killed', KILLED_JOB, LOWER, '2026-12-27T11:40:00+00:00')
        _job_row(aws, KILLED_JOB, claimed_at=(NOW - timedelta(minutes=10)).isoformat())
        aws['aggregates'].put_item(Item=_end_row('r_later', LOWER, started=NOW.isoformat(),
                                                 finished=NOW.isoformat(), complete=True))

        assert _lineage(aws)._unsettled({'r_killed'}, 'default') == {'r_killed'}

    def test_past_its_bound_a_complete_walk_that_started_after_settles_it(self, aws):
        _started_row(aws, 'r_killed', KILLED_JOB, LOWER, '2026-12-27T11:00:00+00:00')
        claimed = NOW - timedelta(minutes=40)
        _job_row(aws, KILLED_JOB, claimed_at=claimed.isoformat())
        later = (claimed + erasure_audit.INVOCATION_LIMIT + timedelta(minutes=1)).isoformat()
        aws['aggregates'].put_item(Item=_end_row('r_later', UPPER, started=later, finished=NOW.isoformat(),
                                                 complete=True))

        assert _lineage(aws)._unsettled({'r_killed'}, 'default') == set()

    def test_past_its_bound_a_walk_that_started_before_the_bound_does_not(self, aws):
        """It may have walked before the killed run's last deletes."""
        _started_row(aws, 'r_killed', KILLED_JOB, LOWER, '2026-12-27T11:00:00+00:00')
        claimed = NOW - timedelta(minutes=40)
        _job_row(aws, KILLED_JOB, claimed_at=claimed.isoformat())
        early = (claimed + timedelta(minutes=5)).isoformat()
        aws['aggregates'].put_item(Item=_end_row('r_later', LOWER, started=early, finished=NOW.isoformat(),
                                                 complete=True))

        assert _lineage(aws)._unsettled({'r_killed'}, 'default') == {'r_killed'}

    def test_a_job_row_gone_leaves_it_unbounded(self, aws):
        _started_row(aws, 'r_killed', KILLED_JOB, LOWER, '2026-12-01T11:00:00+00:00')
        aws['aggregates'].put_item(Item=_end_row('r_later', LOWER, started=NOW.isoformat(),
                                                 finished=NOW.isoformat(), complete=True))

        assert _lineage(aws)._unsettled({'r_killed'}, 'default') == {'r_killed'}

    def test_its_end_stands_over_its_start(self, aws):
        _started_row(aws, 'r_ended', KILLED_JOB, LOWER, '2026-12-01T09:00:00+00:00')
        aws['aggregates'].put_item(Item=_end_row('r_ended', LOWER, started='2026-12-01T09:00:00+00:00',
                                                 finished='2026-12-01T09:05:00+00:00', complete=True))

        [row] = erasure_audit.erasure_runs(aws['aggregates'], 10, 'too many').values()

        assert row['status'] == 'completed'

    def test_the_started_rows_are_capped_as_the_audits(self, aws):
        for n in range(2):
            _started_row(aws, f'r_{n}', KILLED_JOB, LOWER, f'2026-12-0{n + 1}T09:00:00+00:00')

        assert len(erasure_audit.erasure_runs(aws['aggregates'], 2, 'too many')) == 2
        with pytest.raises(RuntimeError, match='too many'):
            erasure_audit.erasure_runs(aws['aggregates'], 1, 'too many')

    def test_the_bound_is_the_workers_timeout(self):
        assert erasure_audit.INVOCATION_LIMIT == handler.RUN_DEADLINE


class _Killed(BaseException):
    """The invocation's end mid-phase (a timeout or an out-of-memory: nothing the handler catches)."""


class TestTheWorkerWritesItsStart:
    def test_a_run_writes_its_started_row_and_one_audit_row(self, aws, worker_context):
        event = erasure_job(aws, 'er_00000000b2b2', 'email', f' {UPPER}', legal_basis='GDPR art. 17')

        assert handler.handle_event(event, worker_context)['status'] == 'completed'

        [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(AUDIT_PK))['Items']
        [started] = aws['aggregates'].query(
            KeyConditionExpression=Key('pk').eq(erasure_audit.STARTED_PK))['Items']
        assert started['run_id'] == audit['run_id']
        assert started['status'] == erasure_audit.STARTED
        assert started['job_id'] == 'er_00000000b2b2'
        assert audit[erasure_audit.ADDRESS_HASH] == started[erasure_audit.ADDRESS_HASH] == sha256_hex(LOWER)
        assert UPPER not in repr(started)   # (never the value)
        assert LOWER not in repr(started)
        job = aws['aggregates'].get_item(Key=job_key('er_00000000b2b2', None))['Item']
        assert isinstance(job.get(erasure_audit.CLAIMED_AT), str)

    def test_a_run_killed_in_its_first_phase_is_known_by_its_start(self, aws, worker_context):
        event = erasure_job(aws, 'er_00000000b3b3', 'email', LOWER, legal_basis='GDPR art. 17')

        with patch.object(handler, '_walk_phases', side_effect=_Killed), pytest.raises(_Killed):
            handler.handle_event(event, worker_context)

        assert aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(AUDIT_PK))['Items'] == []
        [run] = erasure_audit.erasure_runs(aws['aggregates'], 10, 'too many').values()
        assert run['status'] == erasure_audit.STARTED
        assert erasure_audit.last_end(run) is not None
        assert erasure_audit.effective(run, datetime.now(UTC) + erasure_audit.INVOCATION_LIMIT * 2) is not None
