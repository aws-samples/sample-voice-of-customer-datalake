"""An erasure by email's refused participants are tried again by the worker (8.00.00; docs/source-policies.md).

A person ``erase_person`` keeps refusing within a pass (a consistent read still finds them after two "not found"), or
whose guard's index row is kept, is saved and counted, and the walk goes on. Once the walk has ended, the worker tries
the pass's refusals again, at most ``participants.RETRY_ROUNDS`` more passes: a pass's refusals come off the counters
when it starts, so the job's counts are the last pass's, and a refusal that clears leaves the job complete. Before
8.00.00 a refused person was tried again only by the next erasure of the address.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from jobs.retention import participants, runs, workspaces
from jobs.retention.test.conftest import erasure_rows
from jobs.retention.test.test_participant_erasure import (
    ADDRESS,
    A,
    _erase,
    _run,
    _seed,
    _tables,
    people,
)
from jobs.retention.test.test_workspace_erasure import JOB_ID, WS
from shared.exceptions import NotFoundError
from shared.participants_store import get_person
from shared.retention import INDEX_KEPT_COUNTER, NOT_ERASED_COUNTER, PARTICIPANT_COUNTER

__all__ = ['people']  # the participants' table this file's cases use

#: The walk's cursor once everything is walked: only the end loop is left.
WALKED = {'ws': [], 'listing_done': True, 'at': {}, workspaces.DEPLOYMENT_DONE: True, 'to_erase': [],
          'asks_done': True}


def test_the_walks_refusals_are_tried_again_once_it_ends_their_counts_coming_off(aws, people):
    ids = _seed(aws, people)
    entry, kept = f"deployment#{ids['deployment']}", f'{WS}#{ids[WS]}'
    run = {**_run(), NOT_ERASED_COUNTER: 1, INDEX_KEPT_COUNTER: 1}
    eraser = participants.ParticipantEraser(run, _tables(aws, people), ADDRESS)

    following = eraser.step({**WALKED, 'refused': [entry, kept], 'refused_kept': [kept]})

    assert following is not None
    assert (following['to_erase'], following['refused'], following['refused_kept'], following['retry_rounds']) == (
        [entry, kept], [], [], 1)
    assert (run[NOT_ERASED_COUNTER], run[INDEX_KEPT_COUNTER]) == (0, 0)


def test_the_retry_passes_are_bounded(aws, people):
    ids = _seed(aws, people)
    eraser = participants.ParticipantEraser(_run(), _tables(aws, people), ADDRESS)
    refused = [f"deployment#{ids['deployment']}"]

    last = eraser.step({**WALKED, 'refused': refused, 'retry_rounds': participants.RETRY_ROUNDS - 1})

    assert last is not None
    assert last['retry_rounds'] == participants.RETRY_ROUNDS
    assert eraser.step({**WALKED, 'refused': refused, 'retry_rounds': participants.RETRY_ROUNDS}) is None


def test_a_refused_index_row_is_kept_apart_so_its_own_counter_comes_off(aws, people):
    """A pass that refuses a person for a kept index row names them in ``refused_kept``."""
    ids = _seed(aws, people)
    entry = f"deployment#{ids['deployment']}"
    eraser = participants.ParticipantEraser(_run(), _tables(aws, people), ADDRESS)

    with patch.object(participants.ParticipantEraser, '_erase', return_value=INDEX_KEPT_COUNTER):
        following = eraser.step({**WALKED, 'to_erase': [entry], 'refused': []})

    assert following is not None
    assert (following['refused'], following['refused_kept']) == ([entry], [entry])


def test_a_refusal_that_clears_on_a_retry_pass_leaves_the_job_complete(aws, people, worker_context):
    """A person still found after two "not found" in the walk, erased on the retry pass: the job counts no refusal and
    reads complete."""
    ids = _seed(aws, people)
    real, refusals = participants.erase_person, iter([NotFoundError('Person not found')] * 2)

    def refuses_once(table: Any, person_id: str, **kwargs: Any) -> Any:
        if person_id == ids[WS]:
            error = next(refusals, None)
            if error is not None:
                raise error
        return real(table, person_id, **kwargs)

    with patch.object(participants, 'erase_person', side_effect=refuses_once):
        result = _erase(aws, worker_context)

    assert result['status'] == 'completed'
    assert get_person(people, ids[WS], workspace=A) is None
    job, audit = erasure_rows(aws, JOB_ID)
    assert (job[PARTICIPANT_COUNTER], int(job.get(NOT_ERASED_COUNTER) or 0)) == (3, 0)
    assert (job[runs.PARTICIPANTS_COMPLETE], audit[runs.PARTICIPANTS_COMPLETE]) == (True, True)


@pytest.mark.parametrize('rounds', [-1, participants.RETRY_ROUNDS + 1, True, '1'])
def test_a_malformed_carried_retry_count_fails_the_step(aws, people, rounds):
    eraser = participants.ParticipantEraser(_run(), _tables(aws, people), ADDRESS)

    with pytest.raises(ValueError, match=r'^a carried participant is not one$'):
        eraser.step({**WALKED, 'refused': [], 'retry_rounds': rounds})
