"""An export's work objects go once nothing reads them (jobs/workspace_export/handler.py).

Before this a completed export, or an ordinary failure, left every generation's ``work/cd-{gen}`` (central-directory
records naming the objects' keys) and every handed-over ``work/tail-{gen}`` (zip bytes: feedback content) in S3 until
the 10-day ``voc-export=true`` lifecycle rule took them. Now a hand-over deletes the previous generation's tail (it is
inside its own), a completion deletes every work object once the zip is whole, and a failure deletes them too.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

from botocore.exceptions import ClientError

from jobs.workspace_export import handler
from jobs.workspace_export.test.conftest import Budget, World, queue, seed
from jobs.workspace_export.test.test_handler import ZIP_KEY, _handed_over, _row, _run


def _work(world: World) -> list[str]:
    return sorted(key for key in world.s3.objects if '/work/' in key)


def test_a_completed_export_leaves_no_work_object(world):
    seed(world)
    results = _run(world, queue(world), checks=7)
    assert (len(results) >= 3, results[-1]['status']) == (True, 'completed')
    assert (ZIP_KEY in world.s3.objects, _work(world)) == (True, [])


def test_each_hand_over_keeps_only_its_own_tail(world):
    seed(world)
    event: dict[str, Any] = queue(world)
    tails: list[list[str]] = []
    for _ in range(3):
        world.invoke.reset_mock()
        if handler.handle_event(event, Budget(6))['status'] != 'continued':
            break
        tails.append([key for key in _work(world) if '/work/tail-' in key])
        [(_, event)] = [call.args for call in world.invoke.call_args_list]
    assert len(tails) >= 2
    assert all(len(kept) <= 1 for kept in tails)


def test_an_ordinary_failure_deletes_its_work_objects(world):
    following = _handed_over(world)
    assert _work(world)  # generation 0 left its work objects
    fault = ClientError({'Error': {'Code': 'InternalError', 'Message': 'x'}}, 'Query')
    with patch.object(handler.ExportRun, '_write_entities', side_effect=fault):
        assert handler.handle_event(following, Budget())['status'] == 'failed'
    assert (_row(world)['status'], _work(world), world.s3.aborted) == ('failed', [], ['upload-1'])
