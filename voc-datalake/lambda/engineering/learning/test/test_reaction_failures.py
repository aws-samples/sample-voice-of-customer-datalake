"""People's reactions as failures (learning/reaction_failures.py, 8.00.00), pure: a recorded read's verdict by rule
(rejected, heavily edited, lightly edited, open), charged to the fixer or builder whose patch the run's committer
pushed, most severe first, inside the coach's cap of three. Fictional handles, files and texts throughout."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.board.model import Task
from engineering.learning.reaction_failures import (
    HEAVY_EDIT_PERCENT,
    heavily_edited,
    verdict,
    with_reaction_failures,
    writer_agents,
    writer_failures,
)
from engineering.learning.reactions import Recorded, checked
from engineering.learning.retrospective import MAX_COACHED, build_retrospective, evidence
from engineering.learning.test.fixtures import RUN, SHA, WS, task_item, tasks
from engineering.learning.test.test_reactions import found
from engineering.learning.test.test_retrospective import record

READ_AT = '2026-11-16T09:00:00.000000Z'


def patch_of(agent: str, attempt: int = 1) -> str:
    """A patch ``agent`` of the run submitted (runtime/outputs.py ``submitted_patch``'s layout)."""
    return f'ws/{WS}/runs/{RUN}/{agent}/commits/{SHA}/_patches/attempt-{attempt}/work.diff'


def push_item(task_id: str, patch: str, at: str = '2026-11-13T08:50:00+00:00') -> dict[str, Any]:
    """A done committer task naming the patch it pushed."""
    item = task_item(task_id, 'committer', 'done')
    return {**item, 'spec': {'S': json.dumps({'patch': patch})}, 'updated_at': {'S': at}}


def pushed(*items: dict[str, Any]) -> Any:
    """The fixture run's record with ``items`` (committer tasks) on its board."""
    return record(tasks=tuple(Task.from_item(item) for item in (*tasks(), *items)))


def read(**changes: Any) -> Recorded:
    kept = checked(found(**changes))
    assert kept is not None
    return Recorded(read_at=READ_AT, asked_by='schedule', found=kept)


CLOSED: dict[str, Any] = {'state': 'closed', 'merged_at': '', 'merge_commit': '', 'reverted': False,
                          'revert_commit': ''}
MERGED: dict[str, Any] = {'reverted': False, 'revert_commit': ''}


def edits(commits: int, changed: int, files_read: int) -> dict[str, Any]:
    return {**MERGED, 'edits_after_merge': {'people_commits': commits,
                                            'files': [f'src/f{n}.py' for n in range(changed)],
                                            'paths_read': files_read, 'paths_total': files_read}}


def test_a_pull_request_closed_without_its_merge_is_rejected() -> None:
    found_verdict = verdict(read(**CLOSED))
    assert found_verdict is not None
    assert (found_verdict.how, found_verdict.read_at) == ('pr_rejected', READ_AT)
    assert found_verdict.why == 'People closed the pull request without merging it.'


def test_a_reverted_merge_is_rejected_too() -> None:
    found_verdict = verdict(read())   # (the reads' fixture: merged, then reverted)
    assert found_verdict is not None
    assert found_verdict.how == 'pr_rejected'
    assert 'reverted its merge (commit ' + 'b' * 40 in found_verdict.why


def test_people_changing_half_the_files_after_the_merge_is_a_heavy_edit() -> None:
    found_verdict = verdict(read(**edits(2, 2, 4)))
    assert found_verdict is not None
    assert found_verdict.how == 'heavy_edit'
    assert found_verdict.why == ('2 commit(s) by people changed 2 of the 4 pull request files read within 14 days of '
                                 'its merge.')
    assert 'drew' not in found_verdict.why   # (no handle, no body)
    assert 'casey' not in found_verdict.why


@pytest.mark.parametrize(('changes', 'why'), [
    (edits(1, 1, 4), 'lightly edited: one file of four'),
    (edits(0, 0, 4), 'merged and left alone'),
    ({**edits(1, 1, 4), 'state': 'open', 'merged_at': '', 'merge_commit': ''}, 'still open'),
])
def test_no_failure_for_a_light_edit_an_untouched_merge_or_an_open_pull_request(changes: dict[str, Any],
                                                                                why: str) -> None:
    assert verdict(read(**changes)) is None, why


def test_the_heavy_edit_rule_is_a_share_of_the_files_read_with_at_least_one_commit() -> None:
    assert HEAVY_EDIT_PERCENT == 50
    assert [heavily_edited(1, 1, 2), heavily_edited(3, 1, 3), heavily_edited(1, 20, 20), heavily_edited(0, 2, 2),
            heavily_edited(1, 0, 0)] == [True, False, True, False, False]
    assert verdict(None) is None


def test_the_failure_is_charged_to_the_fixer_whose_patch_the_committer_pushed() -> None:
    run = pushed(push_item('t-push', patch_of('fixer-3', 2)))
    assert writer_agents(run) == ('fixer-3',)
    [failure] = writer_failures(run, verdict(read(**CLOSED)))
    assert (failure.key, failure.kind, failure.attempt.agent, failure.attempt.version) == (
        't-slug#2#pr_rejected', 'pr_rejected', 'fixer-3', 'fixer@1')
    text = evidence(failure, run)
    assert 'What people did with the pull request: People closed the pull request without merging it.' in text.outputs


def test_one_failure_per_writer_role_newest_push_first() -> None:
    run = pushed(push_item('t-push-1', patch_of('fixer-4'), '2026-11-13T08:40:00+00:00'),
                 push_item('t-push-2', patch_of('fixer-3', 2), '2026-11-13T08:55:00+00:00'))
    assert writer_agents(run) == ('fixer-3', 'fixer-4')
    assert [failure.attempt.agent for failure in writer_failures(run, verdict(read(**CLOSED)))] == ['fixer-3']


@pytest.mark.parametrize('patch', [
    patch_of('final-go-7'),                                              # not a fixer's or builder's
    patch_of('builder-6'),                                               # no attempt of its that ended done
    f'ws/{WS}/runs/01JD0000000000000000000009/fixer-3/commits/{SHA}/_patches/attempt-2/work.diff',   # another run's
    f'ws/{WS}/runs/{RUN}/fixer-3/commits/{SHA}/_gate/attempt-2/record.json',                         # not a patch
    'not a key',
])
def test_a_push_of_nobodys_done_work_charges_no_one(patch: str) -> None:
    run = pushed(push_item('t-push', patch))
    assert writer_failures(run, verdict(read(**CLOSED))) == ()


def test_no_committer_push_no_verdict_no_failure() -> None:
    assert writer_failures(record(), verdict(read(**CLOSED))) == ()
    assert writer_failures(pushed(push_item('t-push', patch_of('fixer-3', 2))), None) == ()


def test_a_reaction_failure_comes_first_and_the_coach_still_takes_at_most_three() -> None:
    run = pushed(push_item('t-push', patch_of('fixer-3', 2)))
    base = build_retrospective(run)
    assert [failure.key for failure in base.to_coach] == ['t-slug#2#no_go', 't-units#1#failed', 't-feature#1#crashed']
    retro = with_reaction_failures(base, verdict(read(**CLOSED)))
    # The fixer's rejection first; the first per role and kind; the builder's crash past the cap of three.
    assert [failure.key for failure in retro.to_coach] == ['t-slug#2#pr_rejected', 't-slug#2#no_go',
                                                           't-units#1#failed']
    assert (len(retro.to_coach), retro.failure_count) == (MAX_COACHED, base.failure_count + 1)
    assert retro.failures[0].key == 't-slug#2#pr_rejected'


def test_a_light_edit_leaves_the_retrospective_as_it_was() -> None:
    base = build_retrospective(pushed(push_item('t-push', patch_of('fixer-3', 2))))
    assert with_reaction_failures(base, verdict(read(**edits(1, 1, 4)))) is base
