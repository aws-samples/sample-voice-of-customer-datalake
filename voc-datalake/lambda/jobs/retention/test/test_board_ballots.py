"""voc-retention: an erasure by email reaches the prioritization board's ballots (7.170.00; TENETS.md D5).

End to end in moto, the user directory a stand-in that answers as Cognito does (test_engineering_erasure.py's). An
erasure deletes a ballot (the owner's choice, 2026-11-29; no de-identified copy is kept):

- the address resolves to its verified account's ``sub`` (directory.py), saved first under the job;
- every ballot of that ``sub`` (``BALLOT#{row}#user:{sub}``) on the deployment's board and on every listed workspace's
  is deleted, and the board's own read then counts without it on each: ``reviewer_count``, the means and the
  composite move, and a row left with no vote reads its legacy pre-ballot value again, as the read defines;
- another reviewer's ballot, a room vote (``anon:``) and a row's ``first_ballot_at`` and ``ballot_writes`` are left as
  they were;
- a row's ``lineage_ack.acknowledged_by`` naming the sub is removed (its ``acknowledged_at`` cut to the day), and
  ``CONFIG.updated_by`` of a setup the person saved (its ``updated_by_sub`` theirs) becomes "Team member" (its
  ``updated_at`` cut to the day); a setup saved before the sub was kept whose label matches their name is listed for
  review, never rewritten;
- the audit trail is one record pair per job, naming no board, no row, no person and no key; a rerun adds none;
- an unverified address matches nothing, counted on the deployment's job and, on a workspace's own job, read exactly
  as "no account" (no count, complete); a workspace's own erasure reaches that workspace's board only; a cut-short job
  is finished from the saved subs by the next erasure of the address; the walk is handed over after every page;
  a board answering its start key, a ballot gone before its delete and a delete refused for another reason each
  end as written;
- the phase does not apply without the user pool, or for an erasure by another field or of one source, and it runs in
  every retention suite against the conftest's directory that names nobody.
"""
from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from typing import Any, Final, cast
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import board_ballots, boards, handler, members, participants, runs
from jobs.retention.directory import cognito_directory
from jobs.retention.test.conftest import erasure_job, erasure_rows
from jobs.retention.test.settings_api import settings_handler
from jobs.retention.test.test_engineering_erasure import _UserPool
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared import identity_rows
from shared.digests import sha256_hex
from shared.retention import ERASURE_JOB_PK

ADDRESS: Final = 'avery.reviewer@example.com'
OTHER_ADDRESS: Final = 'blake.reviewer@example.com'
SECOND_JOB: Final = 'er_00000000c0df'
STAMP: Final = '2026-11-20T09:00:00+00:00'
DAY: Final = STAMP[:10]
TOMBSTONES: Final = 'AUDIT#tombstone#prioritization'
ROW_A, ROW_B = 'row_alpha', 'row_beta'
AXES: Final = ('impact', 'time_to_market', 'strategic_fit', 'confidence')
PERSON: Final = '00000000-0000-4000-8000-000000000001'
ERASED: Final = 'board_ballots_erased'


# ── Fixtures ──────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def pool(aws) -> Iterator[_UserPool]:
    """The user pool, the handler pointed at it (``USER_POOL_ID`` set, as every build since 7.170.00 sets it); after
    the conftest's ``aws``, whose pool names nobody. No voc-agents unless a test names its own (7.451.00: the walk
    reads it; the handler takes ``AGENTS_TABLE`` from the process environment, which lambda/agents/test's conftest
    sets in a whole-suite run; test_agent_people_fields.py's ``agents`` patches its own after this)."""
    del aws  # only its order matters: its patches first
    cognito = _UserPool()
    with patch.object(handler, 'USER_POOL_ID', _UserPool.POOL), patch.object(handler, 'AGENTS_TABLE', ''), \
            patch.object(handler, 'get_cognito_idp_client', return_value=cognito):
        yield cognito


def _account(pool: _UserPool, email: str, *, verified: bool = True, username: str | None = None,
             name: str | None = None) -> str:
    """A signed-in user of the deployment; their ``sub``."""
    attributes = [{'Name': 'email', 'Value': email}, {'Name': 'email_verified', 'Value': str(verified).lower()}]
    if name is not None:
        attributes.append({'Name': 'name', 'Value': name})
    user = pool.admin_create_user(UserPoolId=_UserPool.POOL, Username=username or email.split('@', 1)[0],
                                  UserAttributes=attributes)['User']
    return next(a['Value'] for a in user['Attributes'] if a['Name'] == 'sub')


def _board(ws: str | None) -> str:
    return 'PRIORITIZATION' if ws is None else f'WS#{ws}#PRIORITIZATION'


def _row(aws, ws: str | None, row_id: str, **extra: Any) -> None:
    aws['aggregates'].put_item(Item={'pk': _board(ws), 'sk': f'ROW#{row_id}', 'row_id': row_id,
                                     'project_id': 'proj_1', 'document_ids': ['doc_1'], 'created_at': STAMP,
                                     'updated_at': STAMP, **extra})


def _ballot(aws, ws: str | None, row_id: str, reviewer: str, scores: tuple[int, ...] = (4, 3, 5, 2),
            notes: str | None = 'Avery thinks the checkout matters most.') -> dict[str, Any]:
    item: dict[str, Any] = {'pk': _board(ws), 'sk': f'BALLOT#{row_id}#{reviewer}', 'row_id': row_id,
                            'reviewer': reviewer, 'updated_at': STAMP, **dict(zip(AXES, scores, strict=True))}
    if notes is not None:
        item['notes'] = notes
    aws['aggregates'].put_item(Item=item)
    return item


def _items(aws, ws: str | None) -> list[dict[str, Any]]:
    return aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(_board(ws)), ConsistentRead=True)['Items']


def _ballots(aws, ws: str | None) -> dict[str, dict[str, Any]]:
    return {item['sk']: item for item in _items(aws, ws) if item['sk'].startswith('BALLOT#')}


def _tombstones(aws) -> dict[str, dict[str, Any]]:
    items = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(TOMBSTONES))['Items']
    return {item['sk']: item for item in items}


def _erase(aws, context, value: str = ADDRESS, job_id: str = JOB_ID, **row: Any) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, job_id, 'email', value, legal_basis=BASIS,
                                            started_by_sub='sub-admin', **row), context)


def _saved(aws) -> dict[str, Any] | None:
    return aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': f'BOARD_BALLOTS#{sha256_hex(ADDRESS)}'},
                                      ConsistentRead=True).get('Item')


def _ballots_walked_and_complete(aws) -> None:
    """The deployment's job row and its audit row each say the ballots were walked, with nothing left."""
    job, audit = erasure_rows(aws, JOB_ID)
    for row in (job, audit):
        assert (row[runs.BOARD_BALLOTS_WALKED], row[runs.BOARD_BALLOTS_COMPLETE]) == (True, True)


def _run(**extra: Any) -> dict[str, Any]:
    """The deployment's erasure by email's running state."""
    return {**runs.new_run({}, 'erase'), 'field': 'email', 'job_id': JOB_ID, 'legal_basis': BASIS, **extra}


def _cursor(**extra: Any) -> dict[str, Any]:
    """A carried cursor of one person, past the lookup."""
    return {'resolved': True, 'people': [PERSON], 'labels': [], 'ws': [], 'listing_done': False, 'at': {}, **extra}




@pytest.fixture
def board_read(monkeypatch) -> Iterator[Any]:
    """The board read's own module (api/projects_handler.py), imported as its bundle imports it (``lambda/api`` on the
    path, its tables named); every module the import added is dropped again afterwards, so no other test sees them."""
    import importlib
    import sys
    from pathlib import Path
    api_dir = str(Path(__file__).resolve().parents[3] / 'api')
    before = set(sys.modules)
    monkeypatch.syspath_prepend(api_dir)
    for name, value in (('AGGREGATES_TABLE', handler.AGGREGATES_TABLE), ('PROJECTS_TABLE', 'test-projects'),
                        ('FEEDBACK_TABLE', handler.FEEDBACK_TABLE), ('JOBS_TABLE', 'test-jobs')):
        monkeypatch.setenv(name, value or 'test-table')
    try:
        yield importlib.import_module('projects_handler')
    finally:
        for name in set(sys.modules) - before:
            sys.modules.pop(name, None)


def _team_scores(projects_handler: Any, items: list[dict[str, Any]]) -> dict[str, dict]:
    """The board read's own aggregate (api/projects_handler.py ``_split_prioritization_partition``,
    ``_legacy_scores_by_row`` and ``_aggregate_scores``): each row's per-axis means, ``reviewer_count``, spread and
    composite."""
    legacy, rows, ballots = projects_handler._split_prioritization_partition(items)
    by_row: dict[str, list[dict]] = {}
    for row_id, _reviewer, item in ballots:
        by_row.setdefault(row_id, []).append(item)
    return projects_handler._aggregate_scores(by_row, projects_handler._legacy_scores_by_row(legacy, rows))


def _seed(aws, pool: _UserPool) -> tuple[str, str]:
    """Avery (the address's account) and Blake, each with a ballot on two rows of the deployment's board and of two
    listed workspaces' boards, and a room vote on the deployment's board. Their subs."""
    avery, blake = _account(pool, ADDRESS, name='Avery Reviewer'), _account(pool, OTHER_ADDRESS)
    _list_workspace(aws, WS, 'Acme')
    _list_workspace(aws, WS_TWO, 'Larkspur')
    for ws in (None, WS, WS_TWO):
        for row_id in (ROW_A, ROW_B):
            _row(aws, ws, row_id, first_ballot_at=STAMP, ballot_writes=3)
            _ballot(aws, ws, row_id, f'user:{avery}')
            _ballot(aws, ws, row_id, f'user:{blake}', (2, 2, 2, 2), 'Blake: second.')
    _ballot(aws, None, ROW_A, 'anon:bal_0123456789abcdef', (5, 5, 5, 5), 'From the room.')
    return avery, blake


def _one_ballot(aws, pool: _UserPool, run: dict[str, Any]) -> tuple[str, Any, dict[str, Any] | None]:
    """Avery with one ballot on the deployment's board, and the phase's walk of ``run`` past its lookup: Avery's sub,
    the eraser and its cursor."""
    avery = _account(pool, ADDRESS)
    _row(aws, None, ROW_A)
    _ballot(aws, None, ROW_A, f'user:{avery}')
    eraser = board_ballots.BoardBallotEraser(run, {'aggregates': aws['aggregates']}, ADDRESS,
                                             cognito_directory(pool, _UserPool.POOL))
    return avery, eraser, eraser.step(None)


def after_room(aws) -> dict[str, Any]:
    return _ballots(aws, None)['BALLOT#row_alpha#anon:bal_0123456789abcdef']


def _job_pair(prefix: str = '') -> set[str]:
    return {f'{prefix}ballots#{JOB_ID}', f'{prefix}ballots#{JOB_ID}#done'}


# ── The erasure ───────────────────────────────────────────────────────────────────────────────────────────────────

class TestAnErasureByEmailErasesTheBallots:
    def test_the_person_s_ballots_on_every_board_are_erased(self, aws, pool, worker_context):
        """Deleted on the deployment's board and on every listed workspace's: no copy, nothing naming the sub."""
        avery, blake = _seed(aws, pool)

        assert _erase(aws, worker_context)['status'] == 'completed'

        for ws in (None, WS, WS_TWO):
            ballots = _ballots(aws, ws)
            assert not any(f'user:{avery}' in sk for sk in ballots)
            assert avery not in json.dumps(_items(aws, ws), default=str)
            # Only Blake's two (and, on the deployment's board, the room vote) are left: nothing put in their place.
            left = {f'BALLOT#{row_id}#user:{blake}' for row_id in (ROW_A, ROW_B)}
            if ws is None:
                left.add('BALLOT#row_alpha#anon:bal_0123456789abcdef')
            assert set(ballots) == left
        job, audit = erasure_rows(aws, JOB_ID)
        assert (job[ERASED], audit[ERASED]) == (6, 6)

    def test_other_reviewers_ballots_room_votes_and_the_rows_marks_are_left_as_they_were(
            self, aws, pool, worker_context):
        _avery, blake = _seed(aws, pool)
        before = {ws: _ballots(aws, ws) for ws in (None, WS, WS_TWO)}

        _erase(aws, worker_context)

        for ws in (None, WS, WS_TWO):
            after = _ballots(aws, ws)
            for sk, item in before[ws].items():
                if f'user:{blake}' in sk or '#anon:' in sk:
                    assert after[sk] == item
            rows = [item for item in _items(aws, ws) if item['sk'].startswith('ROW#')]
            # The freeze mark and the delete's fence (shared/prioritization_keys.py) are the row's, never the erasure's.
            assert [(row['first_ballot_at'], int(row['ballot_writes'])) for row in rows] == [(STAMP, 3), (STAMP, 3)]
        assert after_room(aws)['notes'] == 'From the room.'

    def test_one_record_pair_per_job_naming_no_board_row_person_or_key_and_a_rerun_adds_none(
            self, aws, pool, worker_context):
        """The audit trail must not say which boards the person voted on, nor which rows: one record before the job's
        first change and one at the phase's end, the job row keeping the totals."""
        avery, _blake = _seed(aws, pool)

        _erase(aws, worker_context)

        stones = _tombstones(aws)
        assert set(stones) == _job_pair()
        for stone in stones.values():
            assert stone['legal_basis'] == BASIS
            assert stone['job_id'] == JOB_ID
            for absent in ('row_id', 'workspace_id', 'ballots', 'lineage_acks', 'configs'):
                assert absent not in stone
            text = json.dumps(stone, default=str)
            for named in (ADDRESS, avery, ROW_A, ROW_B, WS, WS_TWO, 'PRIORITIZATION'):
                assert named not in text
        after = {ws: _items(aws, ws) for ws in (None, WS, WS_TWO)}

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert {ws: _items(aws, ws) for ws in (None, WS, WS_TWO)} == after
        assert set(_tombstones(aws)) == _job_pair()
        second = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': SECOND_JOB})['Item']
        assert ERASED not in second
        assert second['board_ballots_complete'] is True

    def test_a_lineage_ack_loses_its_acknowledger_and_the_setup_its_editor_their_times_cut_to_the_day(
            self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, name='Avery Reviewer', username='avery')
        _row(aws, None, ROW_A, lineage_ack={'document_ids': ['doc_1'], 'acknowledged_at': STAMP,
                                            'acknowledged_by': avery})
        _row(aws, WS, ROW_A, lineage_ack={'document_ids': ['doc_1'], 'acknowledged_by': avery})
        other = {'document_ids': ['doc_1'], 'acknowledged_at': STAMP, 'acknowledged_by': 'sub-someone-else'}
        _row(aws, None, ROW_B, lineage_ack=other)
        _list_workspace(aws, WS, 'Acme')
        _list_workspace(aws, WS_TWO, 'Larkspur')
        aws['aggregates'].put_item(Item={'pk': _board(None), 'sk': 'CONFIG', 'axes': [], 'config_version': 2,
                                         'updated_at': STAMP, 'updated_by': 'Avery Reviewer', 'updated_by_sub': avery})
        aws['aggregates'].put_item(Item={'pk': _board(WS), 'sk': 'CONFIG', 'axes': [], 'config_version': 1,
                                         'updated_by': 'avery', 'updated_by_sub': avery})
        aws['aggregates'].put_item(Item={'pk': _board(WS_TWO), 'sk': 'CONFIG', 'axes': [], 'config_version': 1,
                                         'updated_at': STAMP, 'updated_by': 'Blake'})

        _erase(aws, worker_context)

        rows = {(ws, item['sk']): item for ws in (None, WS, WS_TWO) for item in _items(aws, ws)}
        # A missing acknowledged_by marks an erased acknowledger; the mark (about the set) stays.
        assert rows[(None, f'ROW#{ROW_A}')]['lineage_ack'] == {'document_ids': ['doc_1'], 'acknowledged_at': DAY}
        assert rows[(WS, f'ROW#{ROW_A}')]['lineage_ack'] == {'document_ids': ['doc_1']}
        assert rows[(None, f'ROW#{ROW_B}')]['lineage_ack'] == other
        assert (rows[(None, 'CONFIG')]['updated_by'], rows[(None, 'CONFIG')]['updated_at']) == ('Team member', DAY)
        assert rows[(WS, 'CONFIG')]['updated_by'] == 'Team member'
        assert 'updated_at' not in rows[(WS, 'CONFIG')]
        assert (rows[(WS_TWO, 'CONFIG')]['updated_by'], rows[(WS_TWO, 'CONFIG')]['updated_at']) == ('Blake', STAMP)
        assert set(_tombstones(aws)) == _job_pair()

    def test_a_workspace_s_own_erasure_reaches_that_workspace_s_board_only(self, aws, pool, worker_context):
        avery, _blake = _seed(aws, pool)
        before = {ws: _ballots(aws, ws) for ws in (None, WS_TWO)}

        assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'

        assert not any(f'user:{avery}' in sk for sk in _ballots(aws, WS))
        assert len(_ballots(aws, WS)) == 2   # Blake's two, nothing in Avery's place
        for ws in (None, WS_TWO):
            assert _ballots(aws, ws) == before[ws]
        row = workspace_job_row(aws)
        assert (row[ERASED], row[runs.BOARD_BALLOTS_COMPLETE]) == (2, True)
        # The audit pair in the workspace's form; the saved row in the workspace's own job partition.
        stones = _tombstones(aws)
        assert set(stones) == _job_pair(f'{WS}#')
        assert {stone['workspace_id'] for stone in stones.values()} == {WS}
        assert aws['aggregates'].get_item(
            Key={'pk': f'WS#{WS}#JOB#erasure', 'sk': f'BOARD_BALLOTS#{sha256_hex(ADDRESS)}'}).get('Item') is not None

    def test_a_cut_short_job_is_finished_from_the_saved_subs_by_the_next_erasure_even_once_the_account_is_gone(
            self, aws, pool, worker_context):
        avery, _blake = _seed(aws, pool)
        with patch.object(board_ballots.BoardBallotEraser, '_board_page', side_effect=RuntimeError('cut')):
            assert _erase(aws, worker_context)['status'] == 'failed'
        saved = _saved(aws)
        assert saved is not None
        assert saved['people'] == {avery}
        assert ADDRESS not in json.dumps(saved, default=str)
        failed, _audit = erasure_rows(aws, JOB_ID)
        assert (failed[runs.BOARD_BALLOTS_WALKED], failed[runs.BOARD_BALLOTS_COMPLETE]) == (False, False)
        pool.admin_delete_user(UserPoolId=_UserPool.POOL, Username='avery.reviewer')

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        for ws in (None, WS, WS_TWO):
            assert not any(f'user:{avery}' in sk for sk in _ballots(aws, ws))
        emptied = _saved(aws)
        assert emptied is not None
        assert 'people' not in emptied

    def test_a_hand_over_after_every_page_carries_the_walk_and_finishes_it(self, aws, pool):
        avery, _blake = _seed(aws, pool)
        run = _run()
        tables = {'aggregates': aws['aggregates'], members.STORE_MEMBERS: aws['workspaces']}
        directory = cognito_directory(pool, _UserPool.POOL)
        froms: list[Any] = []
        with patch.object(board_ballots, 'BOARD_PAGE', 1):
            cursor = board_ballots.BoardBallotEraser(run, tables, ADDRESS, directory).step(None)
            assert cursor is not None
            for _step in range(200):
                carried = runs.new_run({'run': runs.carried_state(run)}, 'erase')
                carried.update(field='email', job_id=JOB_ID, legal_basis=BASIS)
                cursor = board_ballots.BoardBallotEraser(carried, tables, ADDRESS, directory).step(
                    json.loads(json.dumps(cursor)))
                run = carried
                if cursor is None:
                    break
                part = cursor.get(board_ballots.DEPLOYMENT) or cursor.get('at') or {}
                if part.get('from'):
                    froms.append(part['from'])
        assert cursor is None
        assert run[runs.BOARD_BALLOTS_WALKED] is True
        # A page of one row: the walk went on from a key, on the deployment's board and in the workspaces'.
        assert any(key['pk'] == 'PRIORITIZATION' for key in froms)
        assert any(key['pk'] == f'WS#{WS}#PRIORITIZATION' for key in froms)
        for ws in (None, WS, WS_TWO):
            assert not any(f'user:{avery}' in sk for sk in _ballots(aws, ws))
        assert int(run[ERASED]) == 6
        assert set(_tombstones(aws)) == _job_pair()

    def test_a_delete_refused_for_another_reason_fails_the_job(self, aws, pool):
        avery, eraser, cursor = _one_ballot(aws, pool, _run())
        assert cursor is not None
        throttled = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}},
                                'DeleteItem')
        with patch.object(board_ballots.BoardBallotEraser, '_delete', side_effect=throttled), \
                pytest.raises(ClientError):
            eraser.step(cursor)
        assert f'BALLOT#{ROW_A}#user:{avery}' in _ballots(aws, None)

    def test_a_ballot_saved_since_it_was_read_is_deleted_all_the_same_and_counted(self, aws, pool):
        run = _run()
        avery, eraser, cursor = _one_ballot(aws, pool, run)
        real = board_ballots.BoardBallotEraser._delete

        def raced(self: Any, *args: Any) -> None:
            # The reviewer saves a new score between the read and the write: it is theirs, and goes too.
            _ballot(aws, None, ROW_A, f'user:{avery}', (1, 1, 1, 1), 'Changed my mind.')
            real(self, *args)

        with patch.object(board_ballots.BoardBallotEraser, '_delete', raced):
            while cursor is not None:
                cursor = eraser.step(cursor)
        assert _ballots(aws, None) == {}
        assert int(run[ERASED]) == 1

    def test_a_ballot_gone_before_its_delete_is_left_gone_uncounted_and_the_job_recorded(self, aws, pool):
        run = _run()
        avery, eraser, cursor = _one_ballot(aws, pool, run)

        real = board_ballots.BoardBallotEraser._delete

        def vanish(self: Any, *args: Any) -> None:
            # The row is deleted (with its ballots) between the read and the write; then the real, conditioned delete.
            aws['aggregates'].delete_item(Key={'pk': 'PRIORITIZATION', 'sk': f'BALLOT#{ROW_A}#user:{avery}'})
            real(self, *args)

        with patch.object(board_ballots.BoardBallotEraser, '_delete', vanish):
            while cursor is not None:
                cursor = eraser.step(cursor)
        assert _ballots(aws, None) == {}
        assert ERASED not in run
        # The job's record came before its first write; its outcome at the phase's end.
        stones = _tombstones(aws)
        assert set(stones) == _job_pair()
        assert (stones[f'ballots#{JOB_ID}']['action'], stones[f'ballots#{JOB_ID}#done']['action']) == (
            'erasing', 'erased')


# ── What the board's read says after the erasure ──────────────────────────────────────────────────────────────────

class TestTheBoardsReadAfterwards:
    def test_deleting_moves_reviewer_count_the_means_and_the_composite_on_every_board(
            self, aws, pool, worker_context, board_read):
        """The read computes the team's scores from the ballots each time: once the person's are gone, every board's
        read says the scores of the rest, and an erasure again changes nothing."""
        _seed(aws, pool)
        before = {ws: _team_scores(board_read, _items(aws, ws)) for ws in (None, WS, WS_TWO)}
        assert (before[None][ROW_A]['reviewer_count'], before[None][ROW_A]['impact']) == (3, 3.67)
        assert (before[WS][ROW_A]['reviewer_count'], before[WS][ROW_A]['impact']) == (2, 3.0)

        _erase(aws, worker_context)

        after = {ws: _team_scores(board_read, _items(aws, ws)) for ws in (None, WS, WS_TWO)}
        # The deployment's board: Blake's 2s and the room's 5s are left, two reviewers, each axis's mean 3.5.
        assert after[None][ROW_A]['reviewer_count'] == 2
        assert {axis: after[None][ROW_A][axis] for axis in AXES} == dict.fromkeys(AXES, 3.5)
        # Elsewhere Blake alone: one reviewer, his 2s, the composite his own.
        for ws, row_id in ((None, ROW_B), (WS, ROW_A), (WS, ROW_B), (WS_TWO, ROW_A), (WS_TWO, ROW_B)):
            assert after[ws][row_id]['reviewer_count'] == 1
            assert {axis: after[ws][row_id][axis] for axis in AXES} == dict.fromkeys(AXES, 2.0)
            assert after[ws][row_id]['composite'] != before[ws][row_id]['composite']

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert {ws: _team_scores(board_read, _items(aws, ws)) for ws in (None, WS, WS_TWO)} == after

    def test_a_row_left_with_no_vote_reads_its_legacy_value_again(self, aws, pool, worker_context, board_read):
        """The read's own rule (``_aggregate_scores``): a pre-ballot value counts while no ballot of its row is a vote.
        Deleting the row's only vote brings it back; a row with neither reads as never scored."""
        avery = _account(pool, ADDRESS)
        default_row = board_read._default_row_id('proj_1')
        _row(aws, None, default_row, is_default=True)
        _row(aws, None, ROW_B)
        _ballot(aws, None, default_row, f'user:{avery}')
        _ballot(aws, None, ROW_B, f'user:{avery}')
        aws['aggregates'].put_item(Item={'pk': _board(None), 'sk': 'SCORES',
                                         'scores': {'doc_1': dict.fromkeys(AXES, 1)}})
        assert _team_scores(board_read, _items(aws, None))[default_row]['impact'] == 4.0

        _erase(aws, worker_context)

        after = _team_scores(board_read, _items(aws, None))
        assert (after[default_row]['reviewer_count'], after[default_row]['impact']) == (1, 1.0)
        assert ROW_B not in after


# ── Who the address names ─────────────────────────────────────────────────────────────────────────────────────────

class TestWhoTheAddressNames:
    def test_a_legacy_setup_label_is_compared_stripped_and_cut_and_listed_and_odd_values_are_left_alone(
            self, aws, pool, worker_context):
        """A setup saved before its editor's sub was kept: its label is compared as the setup stores it; a match of the
        person's username is rewritten (8.00.00, G102: a username is unique), a match of their name only is listed for
        review, never rewritten (a name cannot be tied to the person)."""
        long_name = 'A' * 127 + ' Reviewer'
        avery = _account(pool, ADDRESS, name=long_name, username='  avery ')
        _row(aws, None, ROW_A, lineage_ack={'document_ids': ['doc_1'], 'acknowledged_by': {'sub': avery}})
        _row(aws, None, ROW_B, lineage_ack='not a map')
        aws['aggregates'].put_item(Item={'pk': _board(None), 'sk': 'CONFIG', 'axes': [], 'updated_by': 'avery'})
        _list_workspace(aws, WS, 'Acme')
        _list_workspace(aws, WS_TWO, 'Larkspur')
        # The setup's label is the name cut to 128 characters (api/projects_handler.py ``_setup_editor_label``).
        aws['aggregates'].put_item(Item={'pk': _board(WS), 'sk': 'CONFIG', 'axes': [], 'updated_by': long_name[:128]})
        aws['aggregates'].put_item(Item={'pk': _board(WS_TWO), 'sk': 'CONFIG', 'axes': [], 'updated_by': {'n': 1}})
        _ballot(aws, None, ROW_A, f'user:{avery}')

        assert _erase(aws, worker_context)['status'] == 'completed'

        rows = {(ws, item['sk']): item for ws in (None, WS, WS_TWO) for item in _items(aws, ws)}
        assert rows[(None, 'CONFIG')]['updated_by'] == 'Team member'
        assert rows[(WS, 'CONFIG')]['updated_by'] == long_name[:128]
        assert rows[(WS_TWO, 'CONFIG')]['updated_by'] == {'n': 1}
        job, _audit = erasure_rows(aws, JOB_ID)
        assert job['files_needing_review']['keys'] == [f'ws/{WS}/prioritization/config']
        assert rows[(None, f'ROW#{ROW_A}')]['lineage_ack']['acknowledged_by'] == {'sub': avery}
        assert rows[(None, f'ROW#{ROW_B}')]['lineage_ack'] == 'not a map'

    def test_a_same_named_colleague_s_setup_label_is_left_and_only_the_erased_person_s_changes(
            self, aws, pool, worker_context):
        """A setup saved since its editor's sub is kept (``updated_by_sub``) is matched by that sub alone: a colleague
        of the very same name keeps their label, on every board the deployment's erasure walks."""
        avery = _account(pool, ADDRESS, name='Avery Reviewer')
        namesake = _account(pool, OTHER_ADDRESS, name='Avery Reviewer', username='avery.two')
        _list_workspace(aws, WS, 'Acme')
        _list_workspace(aws, WS_TWO, 'Larkspur')
        _ballot(aws, WS_TWO, ROW_A, f'user:{avery}')   # Avery reached the namesake's board too
        mine = {'pk': _board(WS), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'Avery Reviewer',
                'updated_by_sub': avery}
        theirs = {'pk': _board(WS_TWO), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP,
                  'updated_by': 'Avery Reviewer', 'updated_by_sub': namesake}
        for item in (mine, theirs):
            aws['aggregates'].put_item(Item=item)

        assert _erase(aws, worker_context)['status'] == 'completed'

        rows = {(ws, item['sk']): item for ws in (WS, WS_TWO) for item in _items(aws, ws)}
        assert rows[(WS, 'CONFIG')] == {**{k: v for k, v in mine.items() if k != 'updated_by_sub'},
                                        'updated_by': 'Team member', 'updated_at': DAY}
        assert rows[(WS_TWO, 'CONFIG')] == theirs
        # A setup that names its editor by sub is judged by it: neither is listed for review.
        job, _audit = erasure_rows(aws, JOB_ID)
        assert 'files_needing_review' not in job

    def test_the_person_s_own_legacy_label_is_listed_and_not_rewritten(self, aws, pool, worker_context):
        """Their ballot on the same board ties nothing to the label: a name saved before editors were recorded is never
        rewritten. It stays until an admin clears it or the next save keeps the editor's sub."""
        avery = _account(pool, ADDRESS, name='Avery Reviewer')
        _ballot(aws, None, ROW_A, f'user:{avery}')
        _row(aws, None, ROW_B, lineage_ack={'document_ids': ['doc_1'], 'acknowledged_by': avery})
        setup = {'pk': _board(None), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'Avery Reviewer'}
        aws['aggregates'].put_item(Item=setup)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert next(i for i in _items(aws, None) if i['sk'] == 'CONFIG') == setup
        job, audit = erasure_rows(aws, JOB_ID)
        for row in (job, audit):
            assert row['files_needing_review']['keys'] == ['prioritization/config']

    def test_the_person_s_own_legacy_username_label_becomes_team_member(self, aws, pool, worker_context):
        """8.00.00 (G102): a legacy label that is the person's username (unique in the user pool) is theirs: it reads
        "Team member", its time cut to the day, and is not listed; a colleague's username label stays."""
        _account(pool, ADDRESS, name='Avery Reviewer')
        _account(pool, OTHER_ADDRESS, username='blake.two')
        _list_workspace(aws, WS, 'Acme')
        setup = {'pk': _board(None), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'avery.reviewer'}
        theirs = {'pk': _board(WS), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'blake.two'}
        for item in (setup, theirs):
            aws['aggregates'].put_item(Item=item)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert next(i for i in _items(aws, None) if i['sk'] == 'CONFIG') == {
            **setup, 'updated_by': 'Team member', 'updated_at': DAY}
        assert next(i for i in _items(aws, WS) if i['sk'] == 'CONFIG') == theirs
        job, _audit = erasure_rows(aws, JOB_ID)
        assert 'files_needing_review' not in job

    def test_a_namesake_s_legacy_label_is_left_and_listed_for_review(self, aws, pool, worker_context):
        """A namesake's legacy label (another account of the same name saved it, on a board the erased person never
        touched) is left as it is, but never silently: the setup is on the job's review list by its route, as a whole
        file is, for an admin to check whether it is this person."""
        avery = _account(pool, ADDRESS, name='Avery Reviewer')
        _account(pool, OTHER_ADDRESS, name='Avery Reviewer', username='avery.two')
        _list_workspace(aws, WS, 'Acme')
        _list_workspace(aws, WS_TWO, 'Larkspur')
        _ballot(aws, None, ROW_A, f'user:{avery}')
        theirs = {'pk': _board(WS), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'Avery Reviewer'}
        aws['aggregates'].put_item(Item=theirs)
        aws['aggregates'].put_item(Item={'pk': _board(WS_TWO), 'sk': 'CONFIG', 'axes': [], 'updated_by': 'Blake'})

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert next(i for i in _items(aws, WS) if i['sk'] == 'CONFIG') == theirs
        job, audit = erasure_rows(aws, JOB_ID)
        for row in (job, audit):
            assert row['files_needing_review']['keys'] == [f'ws/{WS}/prioritization/config']

    def test_the_pool_s_account_and_remembered_accounts_are_all_carried_and_erased(self, aws, pool, worker_context):
        """8.00.00 review (retention-01): the address names the pool's account and accounts the users API remembered
        (a deleted and re-created user: other subs and usernames). Every one is carried from step to step and every
        ballot of theirs is erased; the cursor's bounds are sized for them, so the job does not fail its second step."""
        avery = _account(pool, ADDRESS, name='Avery Reviewer')
        gone = ['00000000-0000-4000-8000-0000000000a1', '00000000-0000-4000-8000-0000000000a2']
        for number, sub in enumerate(gone):
            identity_rows.remember(aws['aggregates'], ADDRESS, sub, f'u-avery-{number}')
        _row(aws, None, ROW_A)
        for sub in (avery, *gone):
            _ballot(aws, None, ROW_A, f'user:{sub}')
        setup = {'pk': _board(None), 'sk': 'CONFIG', 'axes': [], 'updated_at': STAMP, 'updated_by': 'u-avery-1'}
        aws['aggregates'].put_item(Item=setup)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _ballots(aws, None) == {}
        assert next(i for i in _items(aws, None) if i['sk'] == 'CONFIG')['updated_by'] == 'Team member'
        job, _audit = erasure_rows(aws, JOB_ID)
        assert job[ERASED] == 3

    def test_the_cursor_s_bounds_hold_every_account_the_directory_can_take(self):
        """The pool's one verified account and every remembered one (``identity_rows.MAX_REMEMBERED``): a username and
        a name each."""
        assert board_ballots.MAX_USERNAMES == identity_rows.MAX_REMEMBERED + 1
        assert board_ballots.MAX_LABELS == 2 * board_ballots.MAX_USERNAMES

    def test_a_workspace_s_own_erasure_lists_only_its_own_board_s_legacy_setup(self, aws, pool, worker_context):
        """D8: a workspace's own job walks its board only, so it lists that board's matching legacy setup, under the
        workspace's own prefix, and no other board's; neither setup is rewritten."""
        _account(pool, ADDRESS, name='Avery Reviewer')
        _list_workspace(aws, WS, 'Acme')
        _list_workspace(aws, WS_TWO, 'Larkspur')
        setups = {ws: {'pk': _board(ws), 'sk': 'CONFIG', 'axes': [], 'updated_by': 'Avery Reviewer'} for ws in (WS, WS_TWO)}
        for item in setups.values():
            aws['aggregates'].put_item(Item=item)

        assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'

        for ws, item in setups.items():
            assert next(i for i in _items(aws, ws) if i['sk'] == 'CONFIG') == item
        assert workspace_job_row(aws)['files_needing_review']['keys'] == [f'ws/{WS}/prioritization/config']

    def test_an_unverified_address_matches_nothing_and_is_counted_on_the_deployment_s_job(
            self, aws, pool, worker_context):
        sub = _account(pool, ADDRESS, verified=False, username=ADDRESS)
        _row(aws, None, ROW_A)
        kept = _ballot(aws, None, ROW_A, f'user:{sub}')

        _erase(aws, worker_context)

        assert _ballots(aws, None) == {kept['sk']: kept}
        assert _tombstones(aws) == {}
        job, audit = erasure_rows(aws, JOB_ID)
        assert (job['board_ballots_accounts_not_erased'], audit['board_ballots_accounts_not_erased']) == (1, 1)
        assert (job[runs.BOARD_BALLOTS_WALKED], job[runs.BOARD_BALLOTS_COMPLETE]) == (True, False)
        assert sub not in json.dumps(job, default=str)

    def test_a_workspace_s_own_erasure_reads_an_unverified_deployment_account_as_no_account(
            self, aws, pool, worker_context):
        """The directory is the deployment's: a workspace's job must not tell, by a count or by "not complete", that a
        deployment account holds the address. The deployment's own erasure owns that case."""
        _account(pool, ADDRESS, verified=False, username=ADDRESS)

        handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)

        row = workspace_job_row(aws)
        assert 'board_ballots_accounts_not_erased' not in row
        assert (row[runs.BOARD_BALLOTS_WALKED], row[runs.BOARD_BALLOTS_COMPLETE]) == (True, True)

    def test_the_job_and_audit_rows_say_the_ballots_were_walked_and_complete(self, aws, pool, worker_context):
        _seed(aws, pool)

        _erase(aws, worker_context)

        _ballots_walked_and_complete(aws)

    def test_the_erasure_job_view_shows_the_ballot_flags(self):
        assert {runs.BOARD_BALLOTS_WALKED, runs.BOARD_BALLOTS_COMPLETE} <= set(settings_handler().ERASURE_VIEW_FIELDS)


# ── The walk's bounds ─────────────────────────────────────────────────────────────────────────────────────────────

class TestTheWalk:
    def test_a_board_answering_the_key_it_started_from_fails_the_job(self):
        from shared.project_walk import StuckQuery
        stuck = MagicMock()
        key = {'pk': 'PRIORITIZATION', 'sk': 'ROW#a'}
        stuck.query.return_value = {'Items': [], 'LastEvaluatedKey': key}
        eraser = board_ballots.BoardBallotEraser(_run(), {'aggregates': stuck}, ADDRESS, lambda _a: [])
        with pytest.raises(StuckQuery):
            eraser.step({**_cursor(), board_ballots.DEPLOYMENT: {'from': key}})

    @pytest.mark.parametrize(('run', 'cursor', 'error'), [
        # A deployment's cursor that says neither: it would skip the deployment's board.
        ({}, {}, "neither the deployment's board nor its end"),
        ({}, {'deployment': 'not a map'}, 'a carried board ballot person'),
        ({'workspace_id': WS}, {'deployment': {}, 'ws': [WS], 'listing_done': True}, "the deployment's board"),
        ({'workspace_id': WS}, {'ws': [WS_TWO], 'listing_done': True}, 'another workspace'),
    ])
    def test_a_carried_walk_of_the_wrong_shape_fails_the_job(self, aws, run, cursor, error):
        eraser = board_ballots.BoardBallotEraser(_run(**run), {'aggregates': aws['aggregates']}, ADDRESS,
                                                 lambda _a: [])
        with pytest.raises(ValueError, match=error):
            eraser.step({'resolved': True, 'people': [PERSON], 'labels': [], 'at': {}, **cursor})

    @pytest.mark.parametrize('cursor', [
        {'resolved': False}, {'resolved': True, 'people': ['not-a-sub'], 'labels': []},
        {'resolved': True, 'people': 'x', 'labels': []},
        {'resolved': True, 'people': [], 'labels': [f'label {n}' for n in range(board_ballots.MAX_LABELS + 1)]},
        {'resolved': True, 'people': [], 'labels': [7]},
    ])
    def test_a_carried_cursor_of_the_wrong_shape_fails_the_job(self, aws, cursor):
        eraser = board_ballots.BoardBallotEraser(_run(), {'aggregates': aws['aggregates']}, ADDRESS, lambda _a: [])
        with pytest.raises(ValueError, match='a carried board ballot person'):
            eraser.step(cursor)

    @pytest.mark.parametrize('value', ['not an address', '', '   '])
    def test_an_address_no_account_can_hold_reads_nothing(self, aws, value):
        calls: list[Any] = []

        def directory(address: str) -> list[Any]:
            calls.append(address)
            return []

        run = _run()
        assert board_ballots.BoardBallotEraser(run, {'aggregates': aws['aggregates']}, value, directory).step(
            None) is None
        assert calls == []
        assert run[runs.BOARD_BALLOTS_WALKED] is True


# ── When the phase applies ────────────────────────────────────────────────────────────────────────────────────────

class TestWhenThePhaseApplies:
    def test_without_the_user_pool_the_phase_does_not_apply_and_nothing_is_read(self, aws, worker_context):
        _row(aws, None, ROW_A)
        kept = _ballot(aws, None, ROW_A, f'user:{PERSON}')

        with patch.object(handler, 'USER_POOL_ID', ''):
            _erase(aws, worker_context)

        assert _ballots(aws, None) == {kept['sk']: kept}
        job, audit = erasure_rows(aws, JOB_ID)
        assert runs.BOARD_BALLOTS_WALKED not in job
        assert runs.BOARD_BALLOTS_COMPLETE not in audit

    def test_every_suite_s_erasure_by_email_walks_the_phase_against_a_directory_that_names_nobody(
            self, aws, worker_context):
        """The conftest's ``aws`` hands the handler a user pool whose every lookup answers "no such user", so the
        phase runs in every retention suite: walked, complete, nothing changed."""
        _row(aws, None, ROW_A)
        kept = _ballot(aws, None, ROW_A, f'user:{PERSON}')

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _ballots(aws, None) == {kept['sk']: kept}
        _ballots_walked_and_complete(aws)
        assert _tombstones(aws) == {}

    @pytest.mark.parametrize(('field', 'value', 'source'), [
        ('author', 'Avery Reviewer', None), ('source_id', 'r-1', 'web'), ('csv_row_id', 'row-1', 'web'),
        ('email', ADDRESS, 'web'), ('source', 'web', 'web'),
    ])
    def test_an_erasure_by_another_field_or_of_one_source_never_reaches_the_ballots(
            self, aws, pool, worker_context, field, value, source):
        avery = _account(pool, ADDRESS, name='Avery Reviewer')
        _row(aws, None, ROW_A)
        kept = _ballot(aws, None, ROW_A, f'user:{avery}')
        handler.handle_event(erasure_job(aws, JOB_ID, field, value, legal_basis=BASIS, source=source), worker_context)

        assert _ballots(aws, None) == {kept['sk']: kept}
        job = aws['aggregates'].get_item(Key={'pk': ERASURE_JOB_PK, 'sk': JOB_ID})['Item']
        assert runs.BOARD_BALLOTS_WALKED not in job

    @pytest.mark.usefixtures('pool')
    def test_the_phase_comes_after_the_people_phases_and_before_exports_and_lineage(self, aws):
        class Walk:
            owed_only = False

            def __init__(self, run: Mapping[str, Any], tables: Mapping[str, Any]) -> None:
                self.run, self.tables = dict(run), dict(tables)

        tables = {'aggregates': aws['aggregates'], 'projects': aws['projects'],
                  members.STORE_MEMBERS: aws['workspaces'], participants.STORE_PARTICIPANTS: object(),
                  boards.STORE_BOARDS: aws['feature_requests']}
        deployment = handler._phases(cast(handler.Walk, Walk({'mode': 'erase', 'field': 'email'}, tables)))
        assert deployment.index(handler.PHASE_MEMBERS) < deployment.index(handler.PHASE_BOARD_BALLOTS)
        assert deployment.index(handler.PHASE_PARTICIPANTS) < deployment.index(handler.PHASE_BOARD_BALLOTS)
        assert deployment.index(handler.PHASE_BOARD_BALLOTS) < deployment.index(handler.PHASE_EXPORTS)
        assert deployment.index(handler.PHASE_BOARD_BALLOTS) < deployment.index(handler.PHASE_LINEAGE)
        workspace = handler._phases(cast(handler.Walk, Walk({'mode': 'erase', 'field': 'email', 'workspace_id': WS}, tables)))
        assert workspace.index(handler.PHASE_PARTICIPANTS) < workspace.index(handler.PHASE_BOARD_BALLOTS)
        assert workspace.index(handler.PHASE_BOARD_BALLOTS) < workspace.index(handler.PHASE_EXPORTS)

    def test_the_delete_grant_names_the_boards_partitions_the_phase_writes(self):
        """lib/stacks/retention-worker.ts ``BOARD_PARTITIONS`` (the boards' delete, one of the role's two new grants in
        a default build, beside the directory's ``AdminGetUser``): the deployment's board and one workspace id's, as
        shared/prioritization_keys.py and shared/scoped_keys.py key them."""
        from pathlib import Path

        from shared.prioritization_keys import PRIORITIZATION_PK
        source = (Path(__file__).resolve().parents[4] / 'lib' / 'stacks' / 'retention-worker.ts').read_text()
        from shared.prioritization_keys import PRIORITIZATION_BALLOTS_PK
        # (8.00.00, G164) and the ballots' own partitions, the board's kept this release for the ballots not moved yet
        assert (f"const BOARD_PARTITIONS = ['{PRIORITIZATION_PK}', "
                f"`WS#${{WORKSPACE_ID_PATTERN}}#{PRIORITIZATION_PK}`, '{PRIORITIZATION_BALLOTS_PK}',\n"
                f"  `WS#${{WORKSPACE_ID_PATTERN}}#{PRIORITIZATION_BALLOTS_PK}`];") in source
        assert '...BOARD_PARTITIONS,' in source
