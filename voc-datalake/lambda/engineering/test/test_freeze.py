"""The engineering agents' writes under M3's freeze and after the move into default (3g3-c Option A's rest, slice 2;
engineering/freeze.py ``write_refusal``): the board API's ops and the broker's code-host writes, on the shared
reader's one rule (shared/deployment_freeze.py), the reads going on."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from engineering.board.api import READ_OPS
from engineering.board.test.table import engineering_table
from engineering.board.test.test_api import COORDINATOR, FIXER, Bus, _api, call
from engineering.connectors import handler as broker_handler
from engineering.connectors.identity import Caller
from engineering.freeze import write_refusal
from shared import deployment_freeze
from shared.deployment_freeze_routes import ENGINEERING_MOVED_MESSAGE
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING, Reads, cache_over

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: ``freeze(*answers, mark=..., guard=...)``: shared/test/freeze_fixtures.py's cache over those answers.
freeze = freeze_fixtures.freeze


def _body(answer: dict[str, Any] | None) -> tuple[int, dict[str, Any]] | None:
    return None if answer is None else (answer['statusCode'], json.loads(answer['body']))


def test_before_the_move_nothing_is_refused(freeze):
    freeze(False, mark=None)
    assert write_refusal() is None
    assert write_refusal(WS) is None


def test_under_the_freeze_the_deployments_scope_answers_the_retryable_503(freeze):
    freeze(True, mark=WS)
    answer = write_refusal()
    assert answer is not None
    assert (answer['statusCode'], answer['headers']['Retry-After']) == (503, '60')
    assert json.loads(answer['body']) == MOVING


def test_under_the_freeze_defaults_scope_is_refused_too(freeze):
    """Once the scope is default's id (M3's step 7 deploy), its writes are default's: refused while the freeze stands
    (default is the workspace the mark names), as every write in default is."""
    freeze(True, mark=WS)
    assert _body(write_refusal(WS)) == (503, MOVING)


def test_after_the_move_the_deployments_scope_is_moved_and_defaults_goes_on(freeze):
    """Between the close and the step 7 deploy the scope is still ``default``: its writes would land in the old keys
    M2 copied, so they answer the 409 ``moved_into_default``; once the scope is default's id they go on."""
    freeze(False, mark=WS)
    moved = _body(write_refusal())
    assert moved is not None
    status, body = moved
    assert (status, body['code'], body['error']) == (409, 'moved_into_default', ENGINEERING_MOVED_MESSAGE)
    assert write_refusal(WS) is None


def test_a_freeze_that_cannot_be_read_refuses(freeze):
    freeze(RuntimeError('throttled'))
    assert _body(write_refusal()) == (503, MOVING)


@pytest.fixture
def board():
    with engineering_table() as client:
        yield _api(client, Bus())


#: Every op the board answers (engineering/board/api.py ``operate`` and ``_direct``) that writes voc-engineering.
BOARD_WRITES = ('post', 'claim', 'renew', 'progress', 'move', 'launch', 'set_direction', 'flow', 'step', 'steer')


@pytest.mark.parametrize('op', [*BOARD_WRITES, 'an op the board does not know'])
def test_each_board_write_is_refused_under_the_freeze_before_it_is_read(board, freeze, op):
    freeze(True, mark=WS)
    assert call(board, COORDINATOR, op=op) == (503, MOVING)


def test_a_board_post_under_the_freeze_writes_no_task(board, freeze):
    freeze(True, mark=WS)
    assert call(board, COORDINATOR, op='post', role='fixer', title='Fix the page size', spec={'issue': 7})[0] == 503
    freeze(False, mark=None)
    status, body = call(board, COORDINATOR, op='tasks')
    assert (status, body['tasks']) == (200, [])


def test_the_boards_reads_are_exactly_the_ops_that_write_nothing():
    """The ops the freeze lets through, by name, none of them one of the writes (``BOARD_WRITES``: the flow guard's
    ``flow`` and ``step``, and ``steer``, whose relay the router records). A new op is refused until it is named here,
    by the board's rule, whichever it is."""
    assert frozenset({'tasks', 'inbox', 'knowledge', 'knowledge_packages', 'skill', 'memory', 'direction'}) == READ_OPS
    assert not READ_OPS & set(BOARD_WRITES)


@pytest.mark.parametrize('op', [['post'], {'op': 'post'}, 7, None], ids=['a list', 'an object', 'a number', 'none'])
def test_an_op_that_is_not_a_name_answers_400_and_is_refused_under_the_freeze(board, freeze, op):
    """A body whose ``op`` is not a string is the board's 400, as before; under the freeze it is refused first."""
    freeze(False, mark=None)
    assert call(board, FIXER, op=op)[0] == 400
    freeze(True, mark=WS)
    assert call(board, FIXER, op=op) == (503, MOVING)


def test_the_boards_reads_go_on_under_the_freeze(board, freeze):
    freeze(True, mark=WS)
    status, _body_read = call(board, FIXER, op='inbox')
    assert status == 200


def _event(operation: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
    return {'body': json.dumps({'operation': operation, 'args': args or {}})}


@pytest.mark.parametrize('operation', sorted(broker_handler.WRITING_OPERATIONS))
def test_each_broker_write_is_refused_under_the_freeze_and_nothing_reaches_the_host(freeze, operation):
    freeze(True, mark=WS)
    broker = MagicMock()
    named, answer = broker_handler._answer(_event(operation), Caller('fixer', 'r1', 1), broker)
    assert (named, answer['statusCode'], json.loads(answer['body'])) == (operation, 503, MOVING)
    assert broker.method_calls == []


def test_a_board_write_after_the_move_is_moved_and_writes_no_task(board, freeze):
    """After the move with the scope still ``default``, the board answers its own 409 ``moved_into_default`` (not an
    error), and nothing lands in the old keys."""
    freeze(False, mark=WS)
    status, body = call(board, COORDINATOR, op='post', role='fixer', title='Fix the page size', spec={'issue': 7})
    assert (status, body['code']) == (409, 'moved_into_default')
    freeze(False, mark=None)
    assert call(board, COORDINATOR, op='tasks') == (200, {'tasks': []})


def test_a_broker_write_after_the_move_is_moved(freeze):
    freeze(False, mark=WS)
    _named, answer = broker_handler._answer(_event(broker_handler.POST_COMMENT), Caller('fixer', 'r1', 1),
                                            MagicMock())
    assert (answer['statusCode'], json.loads(answer['body'])['code']) == (409, 'moved_into_default')


@pytest.mark.parametrize('operation', sorted(set(broker_handler._OPERATIONS) - broker_handler.WRITING_OPERATIONS))
def test_the_brokers_reads_are_never_refused_by_the_freeze(freeze, operation):
    reads = freeze(True, mark=WS)
    _named, answer = broker_handler._answer(_event(operation), Caller('fixer', 'r1', 1), MagicMock())
    assert answer['statusCode'] != 503
    assert reads.count == 0


def test_the_brokers_writes_are_exactly_its_code_host_writes():
    """Every operation is a read or one of the writes, by name; a new operation is placed on purpose."""
    reads = {broker_handler.READ, broker_handler.REACTIONS, broker_handler.HEAD}
    assert set(broker_handler._OPERATIONS) == reads | broker_handler.WRITING_OPERATIONS
    assert not reads & broker_handler.WRITING_OPERATIONS


def test_the_board_reads_the_freeze_only_for_a_write(board, monkeypatch):
    reads, marks = Reads(True), Reads(WS)
    monkeypatch.setattr(deployment_freeze, 'FREEZE', cache_over(reads, marks))
    call(board, FIXER, op='inbox')
    call(board, FIXER, op='tasks')
    assert reads.count == 0
    call(board, FIXER, op='claim', task_id='t1')
    assert reads.count == 1
