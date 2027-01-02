"""voc-retention: an erasure by email takes the person off Radar's rows that record who saved or started them (VBF-2,
TENETS.md D5; jobs/retention/person_fields.py, walked in board_ballots.py's walk).

End to end in moto, the user directory a stand-in that answers as Cognito does (test_board_ballots.py's pool):

- ``updated_by`` on a scope's ``SETTINGS#radar`` ``config`` and ``brands`` (the saver's username, or their ``sub``) and
  ``requested_by`` on its ``RADARSCAN`` ``LAST`` (the requester's ``sub``) are REMOVEd, every other field as it was,
  on the deployment's rows and on every listed workspace's (default's copies are a workspace's) by the deployment's
  job, on its own workspace's only by a workspace's own job; counted in ``radar_people_fields_cleared``; a job whose
  only change is one of these puts the walk's record pair all the same;
- another person's, a namesake's (the directory ``name``) and a scheduled scan's empty field are left; a rerun finds
  nothing.

The walk's own cases (a row saved again meanwhile, a cursor from before VBF-2): test_person_fields.py.
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import handler, runs
from jobs.retention.test import test_board_ballots as ballots
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, STAMP, _account, _erase
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import JOB_ID, WS, WS_TWO
from shared.retention import ERASURE_JOB_PK

CLEARED: Final = 'radar_people_fields_cleared'
USERNAME: Final = 'avery'
#: Default's workspace id once the migration copied the deployment's Radar into it (made up).
DEFAULT_WS: Final = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
NOBODY: Final = {'config': None, 'brands': None, 'LAST': None}

#: The user pool, the handler pointed at it (test_board_ballots.py's fixture).
pool = ballots.pool


def settings_pk(ws: str | None) -> str:
    return 'SETTINGS#radar' if ws is None else f'WS#{ws}#SETTINGS#radar'


def scan_pk(ws: str | None) -> str:
    return 'RADARSCAN' if ws is None else f'WS#{ws}#RADARSCAN'


def radar_rows(aws, ws: str | None, saver: str, requester: str) -> None:
    """A scope's Radar settings saved by ``saver`` and its latest scan asked for by ``requester``."""
    table = aws['radar']
    table.put_item(Item={'pk': settings_pk(ws), 'sk': 'config', 'cadence': 'weekly', 'max_brands': 5,
                         'query_cap': 40, 'updated_at': STAMP, 'updated_by': saver})
    table.put_item(Item={'pk': settings_pk(ws), 'sk': 'brands', 'brands': [{'name': 'Harbor'}],
                         'updated_at': STAMP, 'updated_by': saver})
    table.put_item(Item={'pk': scan_pk(ws), 'sk': 'LAST', 'mode': 'manual', 'status': 'completed',
                         'started_at': STAMP, 'finished_at': STAMP, 'requested_by': requester})


def _rows(aws, ws: str | None) -> dict[str, dict[str, Any]]:
    keys = {'config': (settings_pk(ws), 'config'), 'brands': (settings_pk(ws), 'brands'), 'LAST': (scan_pk(ws), 'LAST')}
    return {name: aws['radar'].get_item(Key={'pk': pk, 'sk': sk}, ConsistentRead=True)['Item']
            for name, (pk, sk) in keys.items()}


def named(aws, ws: str | None) -> dict[str, Any]:
    """Who each of the scope's Radar rows names: ``{row: value}`` (None when it names nobody)."""
    return {name: row.get('requested_by' if name == 'LAST' else 'updated_by') for name, row in _rows(aws, ws).items()}


def _job(aws, job_id: str = JOB_ID) -> dict[str, Any]:
    """The deployment's erasure job row (also test_agent_people_fields.py's)."""
    return aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': job_id})['Item']


def erase_in_ws(aws, context) -> None:
    """``WS``'s own erasure by email of the address, ``WS`` and ``WS_TWO`` listed; it completes (also
    test_agent_people_fields.py's)."""
    _list_workspace(aws, WS, 'Acme')
    _list_workspace(aws, WS_TWO, 'Larkspur')
    assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), context)['status'] == 'completed'


class TestTheDeploymentsErasure:
    def test_it_takes_the_person_off_the_deployments_radar_rows(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, USERNAME, avery)
        before = _rows(aws, None)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(aws, None) == NOBODY
        for name, row in _rows(aws, None).items():
            field = 'requested_by' if name == 'LAST' else 'updated_by'
            assert row == {key: value for key, value in before[name].items() if key != field}
        assert _job(aws).get(CLEARED) == 3

    def test_a_job_whose_only_change_is_radar_s_puts_the_job_s_record(self, aws, pool, worker_context):
        """D4: the walk's one record pair per job, naming nothing but the job (test_board_ballots.py's)."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, USERNAME, avery)

        _erase(aws, worker_context)

        assert set(ballots._tombstones(aws)) == ballots._job_pair()

    def test_a_saver_named_by_their_sub_is_taken_off_too(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, avery, avery)

        _erase(aws, worker_context)

        assert named(aws, None) == NOBODY

    def test_a_running_scan_now_s_lock_loses_its_requester(self, aws, pool, worker_context):
        """(8.00.00, G71) A "Scan now" still running names its requester on the lock; the erasure removes them there
        before ``LAST``, so the scan's outcome is then written without them (jobs/radar_scan/handler.py
        ``_put_last``)."""
        avery = _account(pool, ADDRESS, username=USERNAME)
        held_until = 4_102_444_800   # (2100-01-01: a lock still held)
        lock = {'pk': scan_pk(None), 'sk': 'LOCK', 'expires_at': held_until, 'requested_by': avery}
        aws['radar'].put_item(Item=lock)

        assert _erase(aws, worker_context)['status'] == 'completed'

        found = aws['radar'].get_item(Key={'pk': scan_pk(None), 'sk': 'LOCK'}, ConsistentRead=True)['Item']
        assert found == {key: value for key, value in lock.items() if key != 'requested_by'}
        assert _job(aws).get(CLEARED) == 1

    def test_it_reaches_every_listed_workspace_default_s_copies_included(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        for ws, name in ((WS, 'Acme'), (DEFAULT_WS, 'Default')):
            _list_workspace(aws, ws, name)
            radar_rows(aws, ws, USERNAME, avery)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(aws, WS) == NOBODY
        assert named(aws, DEFAULT_WS) == NOBODY
        assert _job(aws).get(CLEARED) == 6

    def test_another_person_a_namesake_and_a_scheduled_scan_are_left(self, aws, pool, worker_context):
        _account(pool, ADDRESS, username=USERNAME, name='Avery Reviewer')
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        radar_rows(aws, None, 'blake', blake)
        radar_rows(aws, WS, 'Avery Reviewer', '')
        _list_workspace(aws, WS, 'Acme')

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert named(aws, None) == {'config': 'blake', 'brands': 'blake', 'LAST': blake}
        assert named(aws, WS) == {'config': 'Avery Reviewer', 'brands': 'Avery Reviewer', 'LAST': ''}
        assert CLEARED not in _job(aws)

    def test_a_rerun_finds_nothing(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, USERNAME, avery)
        _erase(aws, worker_context)
        assert named(aws, None) == NOBODY

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        second = _job(aws, SECOND_JOB)
        assert CLEARED not in second
        assert second[runs.BOARD_BALLOTS_COMPLETE] is True


class TestAWorkspacesOwnErasure:
    def test_it_reaches_that_workspace_s_rows_only(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        for ws in (None, WS, WS_TWO):
            radar_rows(aws, ws, USERNAME, avery)

        erase_in_ws(aws, worker_context)

        assert named(aws, WS) == NOBODY
        for ws in (None, WS_TWO):
            assert named(aws, ws) == {'config': USERNAME, 'brands': USERNAME, 'LAST': avery}
        assert workspace_job_row(aws).get(CLEARED) == 3
