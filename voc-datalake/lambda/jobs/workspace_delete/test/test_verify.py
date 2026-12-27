"""The hard delete's verify pass checks every sweep positively, and reports what is left per sweep (8.00.00, G109; the
owner's decision): each prefix and partition a sweep of ``SWEEPS`` named must hold nothing, read one by one (not only
that a list or a registry is gone), and the job row and the platform's completed audit row carry ``verified``, every
sweep named with what was found left (counts, never a key)."""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test.conftest import (
    IMPORT_BUCKET,
    OTHER,
    WS,
    Budget,
    World,
    job_row,
    project_id_of,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_requested_delete,
    seed_workspace,
)
from shared import agents_on
from shared.metric_keys import WORKSPACE_COUNTER_ATTRIBUTE, workspace_counter_partition
from shared.participants_keys import participants_index_pk
from shared.project_keys import project_pk
from shared.ws_repo import WorkspaceScope

SCOPE: Final = WorkspaceScope(WS)
BY_NAME: Final = {sweep.name: sweep for sweep in sweeps.SWEEPS}
CHECKS: Final = dict(handler.VERIFY_CHECKS)


@pytest.fixture
def seeded(world: World) -> World:
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    request_job(world)
    return world


def _delete(world: World) -> handler.DeleteRun:
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    return handler.DeleteRun(SCOPE, row, handler.RunState(phase='credentials'), Budget())


def _run(world: World, *names: str) -> None:
    """Run the named sweeps, in order, to their end in one invocation."""
    delete = _delete(world)
    for name in names:
        delete.run.phase, delete.run.cursor = name, None
        delete._sweep(BY_NAME[name])


def _check(world: World, name: str) -> int:
    """What the check ``name`` finds left, every step of it from a fresh invocation."""
    delete, start, found = _delete(world), None, 0
    while True:
        left, start = CHECKS[name](delete, start)
        found += left
        if start is None:
            return found


def _completed_row(world: World) -> dict[str, Any]:
    [completed] = [row for row in world.workspaces.query(
        KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': 'AUDIT#workspace-deletes'})['Items']
        if row['kind'] == 'completed']
    return completed


# ── Every sweep is checked ─────────────────────────────────────────────────────────────────────────────────────

def test_every_sweep_has_a_check_and_every_check_reports_under_a_sweep():
    names = [sweep.name for sweep in sweeps.SWEEPS]
    reported = {handler.VERIFY_PART_OF.get(name, name) for name, _step in handler.VERIFY_CHECKS}
    assert reported == set(names)
    assert len(CHECKS) == len(handler.VERIFY_CHECKS), 'a check named twice'
    assert set(handler.VERIFY_PART_OF.values()) <= set(names)


def test_the_report_names_every_sweep_and_folds_a_part_into_its_sweep():
    report = handler.verified_by_sweep({'feedback': 2, 'projects': 1, 'persona_library': 3, 'control_rows': 0})
    assert list(report) == [sweep.name for sweep in sweeps.SWEEPS]
    assert (report['feedback'], report['projects'], report['control_rows'], report['memory']) == (2, 4, 0, 0)


# ── Positive checks: what a sweep named, not only its list or registry ──────────────────────────────────────────

def test_a_row_written_late_into_a_partition_an_owner_list_named_is_found_after_the_list_is_gone(seeded):
    """The conversations list is deleted last; before 8.00.00 the check read only the list, so a partition it had
    named and that holds a row again (a write that raced the fence) passed."""
    _run(seeded, 'conversations')
    assert _check(seeded, 'conversations') == 0
    seeded.conversations.put_item(Item={'pk': f'WS#{WS}#USER#sub-ada', 'sk': 'CONV#late', 'kind': 'assistant'})

    assert _check(seeded, 'conversations') == 1


def test_a_row_written_late_into_a_listed_projects_partition_is_found_after_the_registry_is_gone(seeded):
    _run(seeded, 'projects')
    assert _check(seeded, 'projects') == 0
    seeded.jobs.put_item(Item={'pk': project_pk(project_id_of(WS), workspace=SCOPE), 'sk': 'JOB#late',
                               'status': 'running'})

    assert _check(seeded, 'projects') == 1


def test_a_counter_row_on_the_workspaces_counter_index_that_no_listing_named_is_found(seeded):
    """A counter row no item, setting or metric type names (written after the counters sweep read the index) is on
    the every-counter index: the check reads it there."""
    _run(seeded, 'feedback', 'counters')
    assert _check(seeded, 'counters') == 0
    seeded.aggregates.put_item(Item={'pk': f'WS#{WS}#METRIC#daily_tag#late', 'sk': '2026-12-01', 'count': 1,
                                     WORKSPACE_COUNTER_ATTRIBUTE: workspace_counter_partition(SCOPE)})

    assert _check(seeded, 'counters') == 1


def test_a_participant_token_still_listed_is_found(seeded):
    seeded.participants.put_item(Item={'pk': participants_index_pk(workspace=SCOPE), 'sk': f'TOKEN#{"a" * 64}'})
    assert _check(seeded, 'participant_tokens') == 1
    _run(seeded, 'participant_tokens')
    assert _check(seeded, 'participant_tokens') == 0


def test_the_agents_on_row_naming_the_workspace_is_found_and_another_workspaces_is_not_touched(seeded):
    seeded_on = [agents_on.registry_key(ws) for ws in (WS, OTHER)]
    for key, ws in zip(seeded_on, (WS, OTHER), strict=True):
        seeded.agents.put_item(Item={**key, 'workspace_id': ws})

    assert _check(seeded, 'agents_on') == 1
    assert _check(seeded, 'agents_on') == 0
    assert ['Item' in seeded.agents.get_item(Key=key) for key in seeded_on] == [False, True]


# ── The report on the rows ─────────────────────────────────────────────────────────────────────────────────────

def test_a_completed_delete_reports_every_sweep_checked_and_empty_on_its_row_and_its_audit_row(world):
    event = seed_requested_delete(world)
    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    expected = dict.fromkeys((sweep.name for sweep in sweeps.SWEEPS), 0)
    assert job_row(world)['verified'] == expected
    assert _completed_row(world)['verified'] == expected


def test_a_failed_verify_reports_what_is_left_per_sweep_on_the_job_row(world):
    """A staged file put back before every pass: the job fails after its two rounds, its row naming the import
    bucket's sweep with the count it found, every other sweep at 0, and no key anywhere in the report."""
    event = seed_requested_delete(world)
    real = handler.DeleteRun._verify

    def verify_after_a_new_file(run: handler.DeleteRun) -> None:
        world.s3.put_object(Bucket=IMPORT_BUCKET, Key=f'ws/{WS}/s3_import/again.csv', Body=b'again')
        real(run)

    with patch.object(handler.DeleteRun, '_verify', verify_after_a_new_file):
        assert run_to_the_end(world, event)[-1]['status'] == 'failed'

    verified = job_row(world)['verified']
    assert verified['import_objects'] >= 1
    assert {name for name, left in verified.items() if left} == {'import_objects'}
    assert set(verified) == {sweep.name for sweep in sweeps.SWEEPS}
    assert 'again.csv' not in str(job_row(world))
