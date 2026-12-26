"""A paste is imported once (7.184.00, TENETS.md D5): ``POST /scrapers/manual/confirm`` claims the job with a
conditional write before it archives or queues anything, so a second confirm of the same job (a retry after a lost
answer, a second click, two racing) is refused with 409 and writes no second paste file. Before, it wrote the file
again (on a later UTC day under a new key) and queued messages every one of which was skipped as a duplicate, so
no item named that file. The 409 carries the first import (``imported``: its count and time) for the dialog to show.
A confirm that fails before it writes lets its claim go; one that may have written keeps it until it is stale; a review
the queue refused leaves the paste confirmable, so confirming it again sends it, and each confirm is its own run in
the import history."""
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from botocore.exceptions import ClientError
from test_manual_import_workspace import ADMIN_A, WS_A, _call
from test_manual_import_workspace import world as _workspace_world

import manual_import_handler as h
from shared.manual_import_jobs import job_key
from shared.ws_repo import WorkspaceScope

#: The workspace manual-import world (test_manual_import_workspace.py's fixture: moto tables, S3, a mocked queue).
world = _workspace_world
JOB = 'job-once'
REVIEWS = [{'text': 'Nice', 'date': '2026-03-01'}]


def _parsed_and_refused_once(world) -> None:
    """A parsed paste in workspace A whose first review the queue refuses (a throttle), the next taken."""
    _parsed(world)
    world.sqs.send_message.side_effect = [ClientError({'Error': {'Code': 'Throttling', 'Message': 'slow'}}, 'SendMessage'),
                                          {}]


def _parsed(world, **extra) -> None:
    """A parsed paste in workspace A, ready to confirm."""
    world.aggregates.put_item(Item={**job_key(JOB, WorkspaceScope(WS_A)), 'status': 'completed',
                                    'source_url': 'https://g2.com/x', 'source_origin': 'g2', 'raw_text': 't',
                                    'reviews': [], 'workspace_id': WS_A, **extra})


def _confirm(lambda_context) -> tuple[int, dict]:
    return _call(lambda_context, 'POST', '/scrapers/manual/confirm', claims=ADMIN_A, ws=WS_A,
                 body={'job_id': JOB, 'reviews': REVIEWS})


def test_a_second_confirm_is_refused_and_writes_no_second_file(world, lambda_context) -> None:
    _parsed(world)
    assert _confirm(lambda_context)[0] == 200
    status, body = _confirm(lambda_context)
    # (read with .get: a confirm no longer refused answers 200 without them, and must show in the comparison)
    assert (status, body.get('code'), body.get('imported', {}).get('count')) == (409, 'paste_imported', 1)
    assert body['imported']['at'].startswith(datetime.now(UTC).date().isoformat())
    assert 'paste the reviews again' in body['error']
    assert len(world.keys()) == 1
    assert world.sqs.send_message.call_count == 1


def _claimed(minutes_ago: int) -> str:
    return (datetime.now(UTC) - timedelta(minutes=minutes_ago)).isoformat()


def test_a_confirm_while_another_is_running_is_refused(world, lambda_context) -> None:
    _parsed(world, confirming_at=_claimed(1))
    status, body = _confirm(lambda_context)
    assert (status, body.get('code')) == (409, 'paste_importing')
    assert (world.keys(), world.sqs.send_message.call_count) == ([], 0)


def test_a_claim_past_its_time_is_taken_over(world, lambda_context) -> None:
    _parsed(world, confirming_at=_claimed(h.CLAIM_STALE_MINUTES + 1))
    assert _confirm(lambda_context)[0] == 200
    assert (len(world.keys()), world.sqs.send_message.call_count) == (1, 1)


def test_a_confirm_that_fails_before_it_writes_can_be_tried_again_at_once(world, lambda_context) -> None:
    _parsed(world)
    with patch.object(h, 'upload_profile', side_effect=RuntimeError('settings down')):
        assert _confirm(lambda_context)[0] == 500
    assert _confirm(lambda_context)[0] == 200
    assert len(world.keys()) == 1


def test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim(world, lambda_context) -> None:
    _parsed(world)
    with patch.object(h, 'stamp_file_archive', side_effect=RuntimeError('archive down')):
        assert _confirm(lambda_context)[0] == 500
    status, body = _confirm(lambda_context)
    assert (status, body.get('code'), world.sqs.send_message.call_count) == (409, 'paste_importing', 0)


def test_a_review_the_queue_refused_leaves_the_paste_confirmable(world, lambda_context) -> None:
    _parsed_and_refused_once(world)
    status, body = _confirm(lambda_context)
    assert (status, body['imported_count'], len(body['errors'])) == (200, 0, 1)
    assert _confirm(lambda_context)[0] == 200
    assert world.sqs.send_message.call_count == 2


def test_each_confirm_of_a_paste_the_queue_refused_once_is_its_own_run(world, lambda_context) -> None:
    _parsed_and_refused_once(world)
    _confirm(lambda_context)
    _confirm(lambda_context)
    status, history = _call(lambda_context, 'GET', '/scrapers/manual/history', claims=ADMIN_A, ws=WS_A)
    runs = history['runs']
    assert (status, len({run['run_id'] for run in runs}), sorted(run['counts']['failed'] for run in runs)) == (200, 2, [0, 1])
