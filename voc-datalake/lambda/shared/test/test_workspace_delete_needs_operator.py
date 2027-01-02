"""shared/workspace_deletes.py ``needs_operator`` from the resume route (the owner's decision of 2026-12-09: an alarm
when a delete needs an operator): a stalled delete at the resume cap, which died without ending failed, is said when
its resume is refused; a last resume whose invoke fails is said too; any resume left says nothing. The job's own
failure at the cap is jobs/workspace_delete/test/test_discard.py's (moto)."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from shared import ops_alerts
from shared import workspace_deletes as deletes
from shared.exceptions import ConflictError, ServiceError
from shared.test.test_workspace_discard import World, world  # noqa: F401 (the moto world, a fixture)

FAULT = deletes.ClientError({'Error': {'Code': 'ServiceException'}}, 'Invoke')


def metric_lines(out: str) -> list[dict[str, Any]]:
    """The ``WorkspaceDeleteNeedsOperator`` EMF lines in captured stdout."""
    name = ops_alerts.WORKSPACE_DELETE_NEEDS_OPERATOR_METRIC
    return [json.loads(line) for line in out.splitlines() if line.startswith('{"_aws"') and name in line]


def _stopped_at(world: World, resumes: int, **fields: Any) -> None:  # noqa: F811
    world.discard()
    world.workspaces.put_item(Item={**world.job(), 'resumes': resumes, **fields})
    world.invoke.reset_mock()


def _resume(world: World) -> dict[str, Any]:  # noqa: F811
    return deletes.resume_delete(world.workspaces, world.default, 'pat', world.invoke, datetime.now(UTC))


def test_a_stalled_delete_at_the_cap_is_said_when_its_resume_is_refused(world, capsys):  # noqa: F811
    stale = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    _stopped_at(world, deletes.MAX_RESUMES, status='running', phase='memory', progress_at=stale)
    with pytest.raises(ConflictError, match='resumed 10 times'):
        _resume(world)
    lines = metric_lines(capsys.readouterr().out)
    assert len(lines) == 1
    [line] = lines
    assert line['service'] == deletes.WORKSPACE_DELETE_SERVICE
    # (8.00.00) by the deployment too, which is what the alarm reads beside the service: shared/model_pick.py's
    assert (line['_aws']['CloudWatchMetrics'][0]['Dimensions'], line['Deployment']) == (
        [['Deployment', 'service']], deletes.deployment_of())
    assert world.default not in json.dumps(line)  # the workspace is in the log line, never a dimension


@pytest.mark.parametrize(('resumes', 'said'), [(deletes.MAX_RESUMES - 1, True), (deletes.MAX_RESUMES - 2, False)],
                         ids=['the-last', 'one-more-left'])
def test_a_resume_whose_invoke_fails_is_said_only_when_it_was_the_last(world, capsys, resumes, said):  # noqa: F811
    _stopped_at(world, resumes, status='failed', phase='objects')
    world.invoke.side_effect = FAULT
    with pytest.raises(ServiceError):
        _resume(world)
    assert len(metric_lines(capsys.readouterr().out)) == int(said)


def test_a_resume_with_resumes_left_says_nothing(world, capsys):  # noqa: F811
    _stopped_at(world, 0, status='failed', phase='objects')
    _resume(world)
    assert metric_lines(capsys.readouterr().out) == []
