"""(8.00.00, G81) A retention run's exports list lives in rows of its own job partition, never in its hand-over's
payload (jobs/retention/run_lists.py, exports.py; TENETS.md D5).

Before, the workspaces whose exports an erasure had to clear travelled in every hand-over's payload, which Lambda caps
at 256 KB: about 8,000 workspace ids, then the hand-over failed and the erasure stopped part-way. Now 9,000 workspaces
survive several hand-overs and every one's exports are cleared, once; the payload names none of them; the renewal at
each hand-over is bounded and rotates; a workspace's own job keeps its list in its own partition, a retention window
in ``JOB#retention``; and every other list a hand-over carries is bounded, so a payload with all of them full stays far
below the cap.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.retention import exports, participants, registries, run_lists, runs
from jobs.retention.run_lists import RunList
from jobs.retention.test.export_lists import noted_workspaces
from shared.ws_repo import OutOfScopeError, WorkspaceScope

JOB_ID: Final = 'er_00000000c0d1'
#: The invoke payload's cap (Lambda's asynchronous invocation limit).
PAYLOAD_LIMIT: Final = 256 * 1024
MANY: Final = 9_000


def _ws(n: int) -> str:
    """A well-formed workspace id, the n-th in sort order."""
    return f'ws_01JC3Q8ZK6V7W9X2Y4A{n:07d}'


def _erasure_run(**extra: Any) -> dict[str, Any]:
    return {**runs.new_run({}, 'erase'), 'job_id': JOB_ID, 'field': 'email', **extra}


def _handed_over(run: dict[str, Any]) -> dict[str, Any]:
    """The run as its next invocation reads it: the hand-over's state, through JSON (the invoke payload)."""
    payload = json.loads(json.dumps({'run': runs.carried_state(run)}))
    return {**runs.new_run(payload, 'erase'), 'job_id': JOB_ID, 'field': 'email'}


def test_nine_thousand_workspaces_survive_several_hand_overs_and_each_is_cleared_once(aws):
    run = _erasure_run()
    with patch.object(exports, '_close', return_value=0) as closed:
        for n in range(MANY):
            exports.note_workspace(run, WorkspaceScope(_ws(n)), aws['aggregates'])
            exports.note_workspace(run, WorkspaceScope(_ws(n)), aws['aggregates'])   # again: noted once
    assert closed.call_count == MANY
    payload = json.dumps({'run': runs.carried_state(run)})
    assert len(payload) < 2_000
    assert 'ws_' not in payload

    cleared: list[str] = []
    budget = {'left': 0}

    def clear_one(_run: Any, scope: WorkspaceScope, *_args: Any) -> bool:
        if budget['left'] == 0:
            return False   # the time ran low: the next invocation resumes this workspace
        budget['left'] -= 1
        cleared.append(scope.ws)
        return True

    hand_overs = 0
    with patch.object(exports, '_clear_one', clear_one):
        while True:
            run = _handed_over(run)
            budget['left'] = 2_500
            if exports.clear(run, None, 'bucket', aws['aggregates'], lambda: True):
                break
            hand_overs += 1
    assert hand_overs == 3
    assert cleared == [_ws(n) for n in range(MANY)]
    assert not exports.pending(run)
    assert noted_workspaces(aws['aggregates'], run) == cleared


def test_a_later_invocation_meeting_a_noted_workspace_does_not_close_it_again(aws):
    run = _erasure_run()
    with patch.object(exports, '_close', return_value=0) as closed:
        exports.note_workspace(run, WorkspaceScope(_ws(1)), aws['aggregates'])
        exports.note_workspace(_handed_over(run), WorkspaceScope(_ws(1)), aws['aggregates'])
    assert closed.call_count == 1


def test_each_hand_over_renews_a_bounded_slice_and_rotates_past_the_last(aws):
    run = _erasure_run()
    with patch.object(exports, '_close', return_value=0):
        for n in range(5):
            exports.note_workspace(run, WorkspaceScope(_ws(n)), aws['aggregates'])
    renewed: list[list[str]] = []
    with patch.object(exports, 'RENEW_PER_HAND_OVER', 2), patch.object(exports, '_close', return_value=0) as closed:
        for _hand_over in range(4):
            closed.reset_mock()
            exports.renew(run, aws['aggregates'])
            renewed.append([call.args[1].ws for call in closed.call_args_list])
            run = _handed_over(run)
    assert renewed == [[_ws(0), _ws(1)], [_ws(2), _ws(3)], [_ws(4)], [_ws(0), _ws(1)]]


def test_a_renewal_never_retakes_the_lock_of_a_workspace_already_cleared(aws):
    """Its export lock was freed after its last sweep: renewing it would hold the workspace's exports an hour."""
    run = _erasure_run()
    with patch.object(exports, '_close', return_value=0):
        for n in range(3):
            exports.note_workspace(run, WorkspaceScope(_ws(n)), aws['aggregates'])
    run[exports.CLEARED_THROUGH] = _ws(1)
    with patch.object(exports, '_close', return_value=0) as closed:
        exports.renew(run, aws['aggregates'])
    assert [call.args[1].ws for call in closed.call_args_list] == [_ws(2)]
    run[exports.CLEARED] = True
    with patch.object(exports, '_close', return_value=0) as closed:
        exports.renew(run, aws['aggregates'])
    closed.assert_not_called()


def test_a_run_that_noted_nothing_reads_no_list(aws):
    run = _erasure_run()
    assert not exports.pending(run)
    with patch.object(RunList, 'page') as page:
        exports.renew(run, aws['aggregates'])
        assert exports.clear(run, None, 'bucket', aws['aggregates'], lambda: True) is True
    page.assert_not_called()


def test_a_workspace_job_keeps_its_list_in_its_own_partition_and_a_window_in_its_own(aws):
    ws = _ws(7)
    listing = RunList.of(_erasure_run(workspace_id=ws), aws['aggregates'], exports.EXPORTS_LIST)
    assert listing.partition == f'WS#{ws}#JOB#erasure'
    assert listing.add(ws, datetime.now(UTC)) is True
    assert listing.add(ws, datetime.now(UTC)) is False
    row = aws['aggregates'].get_item(Key={'pk': listing.partition, 'sk': f'{listing.prefix}{ws}'})['Item']
    assert set(row) == {'pk', 'sk', 'ttl'}
    assert not str(row['sk']).startswith('er_')   # no job listing reads it
    window = RunList.of(runs.new_run({}, 'retention'), aws['aggregates'], 'any')
    assert window.partition == run_lists.WINDOW_PARTITION == registries.OWED_KEY['pk']
    deployment = RunList.of(_erasure_run(), aws['aggregates'], 'any')
    assert deployment.partition == 'JOB#erasure'


def test_a_workspace_jobs_list_cannot_name_another_workspaces_partition(aws):
    listing = RunList.of(_erasure_run(workspace_id=_ws(7)), aws['aggregates'], exports.EXPORTS_LIST)
    stray = RunList(listing.view, f'WS#{_ws(8)}#JOB#erasure', listing.prefix)
    with pytest.raises(OutOfScopeError):
        stray.add(_ws(8), datetime.now(UTC))


def test_a_list_row_of_the_wrong_shape_fails_the_run(aws):
    listing = RunList.of(_erasure_run(), aws['aggregates'], exports.EXPORTS_LIST)
    aws['aggregates'].put_item(Item={'pk': listing.partition, 'sk': listing.prefix})
    with pytest.raises(ValueError, match='wrong shape'):
        listing.page(None, 10)


def test_a_carried_list_from_before_the_upgrade_moves_into_rows(aws):
    run = _erasure_run()
    run[exports.ERASED_WORKSPACES] = [_ws(2), _ws(1)]
    assert exports.pending(run)
    with patch.object(exports, '_close', return_value=0) as closed:
        exports.renew(run, aws['aggregates'])
    assert exports.ERASED_WORKSPACES not in run
    assert noted_workspaces(aws['aggregates'], run) == [_ws(1), _ws(2)]
    assert [call.args[1].ws for call in closed.call_args_list] == [_ws(1), _ws(2)]


def test_a_hand_over_payload_stays_bounded_with_every_carried_list_full():
    """Every list a hand-over still carries has a cap: with each at it (the participants' cursor too, at
    ``MAX_SAVED`` people to erase, as many refused and as many kept; the run's sources at the owed list's cap), the
    payload, about 200 KB, stays under Lambda's 256 KB, and no longer grows with the deployment's workspaces."""
    run = _erasure_run()
    run['erased_sources'] = [f'web_site{n:04d}_app{n:04d}' for n in range(registries.MAX_OWED_SOURCES)]
    run['review_files'] = [f'raw/csv_upload/2026/12/27/{"f" * 60}{n:04d}.csv' for n in range(runs.MAX_REVIEW_FILES)]
    run[runs.UNCHECKED_FILES] = [f'ws/{_ws(n)}/projects/p_{n:04d}/product_docs/raw/{"d" * 40}.md'
                                 for n in range(runs.MAX_REVIEW_FILES)]
    run[runs.LINEAGE_WORKSPACES] = [_ws(n) for n in range(runs.MAX_LINEAGE_WORKSPACES)]
    run[runs.HOLDING_RUNS] = [f'01JE{n:022d}' for n in range(runs.MAX_HOLDING_RUNS)]
    run[registries.OWED_SOURCES] = list(run['erased_sources'])
    run[registries.OWED_VERSION] = 1
    run[exports.NOTED] = True
    run[exports.CLEARED_THROUGH] = run[exports.RENEWED_THROUGH] = _ws(1)
    person = f'{_ws(1)}#p_{"0" * 26}'
    cursor = {'to_erase': [person] * participants.MAX_SAVED, 'refused': [person] * participants.MAX_SAVED,
              'refused_kept': [person] * participants.MAX_SAVED}
    payload = json.dumps({'mode': 'erase', 'job_id': JOB_ID, 'value': 'x' * 1_000, 'phase': 'participants',
                          'cursor': cursor, 'run': runs.carried_state(run)})
    assert len(payload.encode()) < PAYLOAD_LIMIT
