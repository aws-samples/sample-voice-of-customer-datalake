"""(8.00.00) voc-adoption-rollup hands the day's remaining scopes over to a new invocation of itself once its deadline
is reached, so the deployment (which may take a whole invocation) never leaves the workspaces unrolled, nor one
workspace the others (docs/leadership-view.md). On moto (the world of test_adoption_rollup_job.py)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from jobs.adoption_rollup import conversation_counts, handler
from jobs.adoption_rollup.handler import CONTINUE_MODE, MAX_HAND_OVERS, Rollup, RollupIncomplete, handle_event
from jobs.adoption_rollup.test.test_adoption_rollup_job import ACME, BIRCH, _rollup, _written
from jobs.adoption_rollup.test.test_adoption_rollup_job import tables as tables  # the shared moto world (a fixture)
from shared.migration_freeze import FREEZE_KEY


def _complete(tables: dict[str, Any]) -> dict[str, bool]:
    return {item['pk']: item['complete'] for item in _written(tables).values()}


def test_a_deployment_that_takes_its_whole_invocation_leaves_the_workspaces_to_the_next_one(tables):
    handed: list[dict[str, Any]] = []
    with patch.object(handler, 'RESERVE_SECONDS', 0.0):
        handle_event({'mode': 'scheduled'}, _rollup(tables, remaining=lambda: 0.0, hand_over=handed.append))
    assert handed == [{'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': 1}]

    outcome = handle_event(handed[0], _rollup(tables))

    assert outcome == {'scopes': 2, 'written': 2, 'partial': 0, 'kept': 0}
    assert _complete(tables) == {'ADOPTION#ROLLUP': False, f'WS#{ACME}#ADOPTION#ROLLUP': True,
                                 f'WS#{BIRCH}#ADOPTION#ROLLUP': True}


def test_a_hand_over_rolls_up_the_workspaces_from_its_cursor_and_reads_no_freeze(tables):
    tables['workspaces'].put_item(Item=dict(FREEZE_KEY))   # would leave the deployment: a hand-over never asks
    with patch.object(handler, 'deployment_branch_closed') as closed:
        outcome = handle_event({'mode': CONTINUE_MODE, 'from': BIRCH, 'hand_overs': 3}, _rollup(tables))
    closed.assert_not_called()
    assert outcome['scopes'] == 1
    assert set(_written(tables)) == {f'WS#{BIRCH}#ADOPTION#ROLLUP'}


def test_a_scope_cut_short_that_was_not_the_first_is_rolled_up_whole_by_the_next_invocation(tables):
    real = handler._scope_item

    def cut_short(rollup: Any, scope: Any, clock: Any) -> dict[str, Any]:
        item = real(rollup, scope, clock)
        return {**item, 'complete': False} if scope is not None and scope.ws == ACME else item

    handed: list[dict[str, Any]] = []
    with patch.object(handler, '_scope_item', cut_short):
        outcome = handle_event({}, _rollup(tables, hand_over=handed.append))
    assert set(_written(tables)) == {'ADOPTION#ROLLUP'}   # ACME's partial figures are not written
    assert (outcome['handed_over'], handed) == (ACME, [{'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': 1}])


@pytest.mark.parametrize('event', [
    {'mode': CONTINUE_MODE, 'from': 'not-a-workspace', 'hand_overs': 1},
    {'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': 0},
    {'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': MAX_HAND_OVERS + 1},
    {'mode': CONTINUE_MODE, 'from': ACME},
], ids=['no-workspace', 'count-zero', 'count-over-the-cap', 'no-count'])
def test_a_malformed_hand_over_rolls_up_nothing(tables, event):
    with pytest.raises(ValueError, match='hand-over'):
        handle_event(event, _rollup(tables))
    assert _written(tables) == {}


def test_past_the_cap_it_stops_and_says_so(tables):
    handed = MagicMock()
    with patch.object(handler, 'RESERVE_SECONDS', 0.0), pytest.raises(RollupIncomplete) as raised:
        handle_event({'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': MAX_HAND_OVERS},
                     _rollup(tables, remaining=lambda: 0.0, hand_over=handed))
    assert raised.value.scopes == {'hand_over': 'TooManyHandOvers'}
    handed.assert_not_called()
    assert set(_written(tables)) == {f'WS#{ACME}#ADOPTION#ROLLUP'}   # the first of its invocation, written


def test_a_hand_over_aws_refuses_fails_the_run(tables):
    refused = MagicMock(side_effect=ClientError({'Error': {'Code': 'TooManyRequestsException'}}, 'Invoke'))
    with patch.object(handler, 'RESERVE_SECONDS', 0.0), pytest.raises(RollupIncomplete) as raised:
        handle_event({}, _rollup(tables, remaining=lambda: 0.0, hand_over=refused))
    assert raised.value.scopes == {'hand_over': 'TooManyRequestsException'}


class _SpentAfter(handler._Clock):
    """A clock with time for ``checks`` checks, then none (the rollup's own deadline is not consulted)."""

    def __init__(self, rollup: Rollup, checks: int) -> None:
        super().__init__(rollup)
        self.left = checks

    def has_time(self) -> bool:
        self.left -= 1
        return self.left >= 0


def test_a_deadline_reached_after_the_projects_reads_no_conversation_or_agent_run(tables):
    """8.00.00 review (metrics-feedback-02): the conversation counts (each month reads every scope's conversations)
    and the agent runs were read with no clock check, so a deployment that used its time on its projects ran the
    invocation past its timeout: no item, no hand-over. Now they wait for the clock and the item is incomplete."""
    with patch.object(conversation_counts, 'count_query') as counted, patch.object(handler, 'iter_query') as listed:
        rollup = _rollup(tables)
        item = handler._scope_item(rollup, None, _SpentAfter(rollup, 1))
    counted.assert_not_called()
    listed.assert_not_called()
    assert (item['projects_read'], item['complete']) == (1, False)


def test_the_hand_over_is_an_async_invoke_of_the_function_itself(monkeypatch):
    monkeypatch.setenv('AWS_LAMBDA_FUNCTION_NAME', 'voc-adoption-rollup-123456789012-us-east-1')
    with patch.object(handler, 'invoke_lambda_async') as invoke:
        handler._invoke_itself({'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': 1})
    invoke.assert_called_once_with('voc-adoption-rollup-123456789012-us-east-1',
                                   {'mode': CONTINUE_MODE, 'from': ACME, 'hand_overs': 1})
