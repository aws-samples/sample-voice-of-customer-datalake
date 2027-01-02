"""(8.00.00) The board's record of a map the PR review flow's compatibility rule read (``shared/review_flows.py``
``PR_PAGES_REVIEW``): in a run started on a pull request (META's ``review``), a saved PR review flow's map by
``pr_pages`` takes the pull request's changed files (``pr_files/<n>``), and its ``fan_out`` row names the source
that ran, the rule and why (tenet 2), its copy of the flow unchanged; the same flow's map in a run started on a commit
is as Y11 built it."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import boto3
from moto import mock_aws

from engineering.board.test.table import RUN, TABLE, create_table
from engineering.board.test.test_board_ops import Board, call
from engineering.board.test.test_flow_ops import COORDINATOR, WS, board_on, post
from engineering.flow.record import FAN_OUT, FLOW_SK, copied_definition
from engineering.flow.test.test_conductor_review_rule import SAVED_V2
from engineering.rows import get_row, run_pk, run_rows
from engineering.runtime.runs import RunCaps, RunStore
from shared.review_flows import PR_PAGES_REVIEW, PR_PAGES_REVIEW_REASON
from shared.workflow_schema import encode_definition, validate_definition

COMMIT = 'a' * 40
REVIEW = {'host': 'github', 'number': 7, 'commit': COMMIT, 'base': 'main'}


def _board(review: Mapping[str, Any] | None) -> Board:
    client = create_table()
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    RunStore(table).start(RUN, caps=RunCaps(max_tasks=20), now=1_700_000_000, flow='wf_review', repo='example-org/shop',
                          connection='repo-1', commit=COMMIT, actor='admin-1', review=review,
                          flow_definition=encode_definition(SAVED_V2), flow_revision=2)
    return board_on(client)


def _map(answer: Mapping[str, Any]) -> dict[str, Any]:
    return next(item for item in answer['flow']['steps'] if item['step'] == 'map')


def test_a_saved_pr_review_maps_the_reviewed_pull_requests_files_and_its_record_names_the_rule() -> None:
    with mock_aws():
        board = _board(REVIEW)
        status, answer = call(board, COORDINATOR, op='flow')
        item = _map(answer)
        assert (status, item['rule'], item['settings']['shard_by']) == (200, PR_PAGES_REVIEW, 'pr_files')
        assert call(board, COORDINATOR, op='step', step='map', action='fan_out', shards=['pr_pages/1'])[0] == 409
        status, answer = call(board, COORDINATOR, op='step', step='map', action='fan_out',
                              shards=['pr_files/1', 'pr_files/2'])
        assert (status, answer['recorded'], answer['shards']) == (200, True, ['pr_files/1', 'pr_files/2'])
        [row] = [row for row in run_rows(board.client, TABLE, WS, RUN, 'STEP#') if row['record']['S'] == FAN_OUT]
        assert (row['source']['S'], row['rule']['S'], row['reason']['S']) == (
            'pr_files', PR_PAGES_REVIEW, PR_PAGES_REVIEW_REASON)
        spec = {'title': 'Review each page', 'spec': {'instructions': 'Review your group of files.'}}
        status, body = post(board, role='pr-reviewer', flow_step='review', shard='pr_files/1', **spec)
        assert (status, body['task']['shard']) == (200, 'pr_files/1')
        # (the run's copy of its flow is as it was saved: the rule is the conductor's read, never a rewrite, D1; the
        # start writes the stored form of what the server's rules passed, runs._flow_copy, so the saved flow as
        # validated is what the copy holds)
        copy = get_row(board.client, TABLE, {'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': FLOW_SK}})
        assert copy is not None
        assert copied_definition(copy) == validate_definition(SAVED_V2).definition


def test_the_same_flow_started_on_a_commit_stops_at_its_map_as_y11_built_it() -> None:
    with mock_aws():
        board = _board(None)
        status, answer = call(board, COORDINATOR, op='flow')
        assert (status, _map(answer)['status'], 'rule' in _map(answer)) == (200, 'stopped', False)
        assert call(board, COORDINATOR, op='step', step='map', action='fan_out', shards=['pr_files/1'])[0] == 409
        assert not [row for row in run_rows(board.client, TABLE, WS, RUN, 'STEP#') if row['record']['S'] == FAN_OUT]
