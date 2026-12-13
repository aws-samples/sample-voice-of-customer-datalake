"""``shared/deployment_freeze.py`` (M3-2, 7.551.00): the freeze read the write refusals share. At most one read per
30 seconds, a freeze set inside the window seen once it ends; a failed read fails closed and is not kept. The
cut-over's mark and the default slug's guard are read only while the freeze stands (one answer with the freeze row,
the same 30 seconds): under the freeze a write in the deployment's scope and in default's workspace (the mark's or
the guard's) is refused, a failed mark or guard read refusing a write in any workspace. Without the freeze the guard
is not read and the freeze refuses nothing; the mark is read to tell the move (the route split, slice A of (e4),
7.566.00): after the close a moved write naming no workspace answers a non-retryable 409, a shared one goes on, and
the moved answer is kept for the container's life."""
from __future__ import annotations

import time
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from shared import deployment_freeze
from shared.deployment_freeze import (
    DEPLOYMENT_MOVING_CODE,
    DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS,
    DeploymentMoving,
    FreezeCache,
    FreezeState,
    MarkUnreadable,
    MovedIntoDefault,
    WorkspaceRequired,
)
from shared.exceptions import ServiceUnavailableError
from shared.migration_mark import MalformedMark
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import Clock as _Clock
from shared.test.freeze_fixtures import Reads as _Reads
from shared.test.freeze_fixtures import cache_over
from shared.workspace import WorkspaceContext

#: The module's cache over a test's answers (shared/test/freeze_fixtures.py).
freeze = freeze_fixtures.freeze

#: The workspace the mark names (default's, after M3's cut-over mark), and another.
MARKED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


def _denied() -> ClientError:
    return ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'GetItem')


def _cache(*answers: bool | Exception, clock: _Clock | None = None, mark: str | Exception | None = None
           ) -> tuple[FreezeCache, _Reads, _Reads]:
    reads, marks = _Reads(*answers), _Reads(mark)
    return cache_over(reads, marks, clock), reads, marks


def test_the_cache_keeps_wall_time_as_the_streams_copy_does():
    """M3's wait assumes 30 seconds of wall time; a monotonic clock is not guaranteed across a sandbox's freeze and
    restore, and the stream's copy reads Date.now()."""
    assert FreezeCache(lambda: False, read_mark=lambda: None, read_guard=lambda: None)._clock is time.time


def test_the_30_seconds_are_one_number_across_the_readers_and_m3s_wait():
    """M3's wait (scripts/workspaces/migrate_cutover.py ``CACHE_SECONDS``, migration_people.py
    ``FREEZE_CACHE_SECONDS``) assumes the readers' cache: this module's and the chat stream's (``FREEZE_CACHE_MS``)."""
    import re

    from shared.test.repo_paths import repo_root

    def declared(path: str, pattern: str) -> int:
        found = re.search(pattern, (repo_root() / path).read_text(encoding='utf-8'), re.MULTILINE)
        assert found is not None, path
        return int(found.group(1).replace('_', ''))

    stream = declared('lambda/stream/src/assistant/runtime/deployment-freeze.ts',
                      r'^export const FREEZE_CACHE_MS = ([\d_]+);$')
    cutover = declared('scripts/workspaces/migrate_cutover.py', r'^CACHE_SECONDS: Final = (\d+)$')
    people = declared('scripts/workspaces/migration_people.py', r'^FREEZE_CACHE_SECONDS: Final = (\d+)$')
    assert (deployment_freeze.CACHE_SECONDS, stream / 1000, cutover, people) == (30.0, 30.0, 30, 30)


def test_a_clock_that_goes_back_reads_the_row_again():
    clock = _Clock()
    cache, reads, _marks = _cache(False, True, clock=clock)
    assert cache.state().frozen is False
    clock.now -= 1       # the wall clock stepped back (an NTP correction): the answer is not trusted
    assert cache.state().frozen is True
    assert reads.count == 2


def test_the_cache_reads_at_most_once_in_30_seconds_and_sees_a_freeze_set_inside_the_window_after_it():
    clock = _Clock()
    cache, reads, _marks = _cache(False, True, clock=clock)
    assert cache.state().frozen is False
    clock.now += 10      # the freeze row is written now (the second answer), inside the window
    assert cache.state().frozen is False
    clock.now += 19.999
    assert cache.state().frozen is False
    assert reads.count == 1
    clock.now += 0.001   # 30 seconds after the first read
    assert cache.state().frozen is True
    assert reads.count == 2
    assert deployment_freeze.CACHE_SECONDS == 30.0


def test_two_calls_at_the_same_instant_read_once():
    """The window's lower edge: a second call at the read's own instant is inside it, not a clock that
    went back (LOCKSTEP with the stream's deployment-freeze.test.ts)."""
    cache, reads, _marks = _cache(False, True, clock=_Clock())
    assert (cache.state().frozen, cache.state().frozen, reads.count) == (False, False, 1)


def test_a_failed_read_raises_and_is_not_kept():
    cache, reads, _marks = _cache(_denied(), True, clock=_Clock())
    with pytest.raises(ClientError):
        cache.state()
    assert cache.state().frozen is True
    assert reads.count == 2


# ── The cut-over's mark, read with the freeze ───────────────────────────────────────────────────────────────────


def test_while_frozen_the_mark_is_read_once_with_the_freeze_and_kept_the_same_30_seconds():
    clock = _Clock()
    cache, reads, marks = _cache(True, clock=clock, mark=MARKED)
    held = FreezeState(frozen=True, marked=MARKED, guarded=freeze_fixtures.GUARDED)   # the guard read with them
    assert cache.state() == held
    clock.now += 29.999
    assert cache.state() == held
    assert (reads.count, marks.count) == (1, 1)
    clock.now += 0.001
    assert cache.state() == held
    assert (reads.count, marks.count) == (2, 2)


def test_without_the_freeze_the_mark_is_read_to_tell_the_move_and_the_move_is_sticky():
    """The route split (slice A, 7.566.00): with no freeze the mark tells whether the deployment has moved; once seen,
    with no freeze, the mark is not read again for the container's life (nothing removes a mark after writes open),
    and the freeze row still is, every 30 seconds. The mark's workspace is kept with it (slice B, 7.567.00: default
    is told by it)."""
    clock = _Clock()
    cache, reads, marks = _cache(False, clock=clock, mark=MARKED)
    assert cache.state() == FreezeState(frozen=False, marked=MARKED, moved=True)
    for _ in range(3):
        clock.now += 3600
        assert cache.state() == FreezeState(frozen=False, marked=MARKED, moved=True)
    assert (reads.count, marks.count) == (4, 1)


def test_once_moved_a_freeze_written_later_is_seen_and_refuses(freeze):
    """Sticky keeps the freeze read: moved, then a freeze appears (a new M3 run, or M4), then the deployment's write is
    refused with the freeze's 503, and once it lifts the container says moved again without reading the mark."""
    clock = _Clock()
    reads = freeze(False, True, False, mark=MARKED, clock=clock)
    assert deployment_freeze.deployment_moved() is True
    clock.now += 30
    with pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_SHARED)
    clock.now += 30
    assert deployment_freeze.deployment_moved() is True
    assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=MARKED, moved=True)
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (3, 2)   # the second mark read was the freeze's own


def test_without_the_freeze_and_no_mark_the_deployment_has_not_moved_kept_30_seconds():
    clock = _Clock()
    cache, reads, marks = _cache(False, clock=clock, mark=None)
    assert cache.state() == FreezeState(frozen=False, moved=False)
    clock.now += 29.999
    assert cache.state().moved is False
    assert (reads.count, marks.count) == (1, 1)
    clock.now += 0.001
    assert cache.state().moved is False
    assert (reads.count, marks.count) == (2, 2)


def test_a_malformed_mark_with_no_freeze_counts_as_moved():
    cache, _reads, _marks = _cache(False, clock=_Clock(), mark=MalformedMark())
    assert cache.state() == FreezeState(frozen=False, marked=None, moved=True)   # moved, naming no workspace


def test_move_state_is_the_caches_answer_and_none_when_it_cannot_be_read(freeze):
    """For a reader that only says less: no log, no count, None for a failed read (the caller fails closed)."""
    freeze(_denied())
    with patch.object(deployment_freeze, '_logged') as logged:
        assert deployment_freeze.move_state() is None
    logged.assert_not_called()
    freeze(False, mark=None)
    assert deployment_freeze.move_state() == FreezeState(frozen=False, moved=False)


def test_a_malformed_mark_is_logged_and_counted_when_the_cache_first_records_it(freeze):
    """A malformed mark (moved, naming no workspace) refuses default's shared stores' writes until it is fixed and the
    functions recycled (slice B, 7.567.00): the cache logs and counts it when it first records it, so the operator
    knows; a well-formed mark is not logged."""
    freeze(False, mark=MalformedMark())
    with patch.object(deployment_freeze, '_logged') as logged:
        assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)
    logged.assert_called_once()
    assert logged.call_args.kwargs == {'metric': 'DeploymentFreezeUnreadable', 'error_type': 'MalformedMark'}
    assert 'names no workspace' in logged.call_args.args[0]
    freeze(False, mark=MARKED)
    with patch.object(deployment_freeze, '_logged') as logged:
        assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=MARKED, moved=True)
    logged.assert_not_called()


def test_a_malformed_mark_is_not_logged_again_once_recorded(freeze):
    """Once per container: every ``GET /me/workspaces`` and shared-store write asks ``move_state``, so a log per
    answer would repeat for the container's life. After the first answer neither a second ``move_state`` nor
    ``deployment_moved`` (with or without a reason) logs it again, an hour on too, the mark not read again."""
    clock = _Clock()
    reads = freeze(False, mark=MalformedMark(), clock=clock)
    with patch.object(deployment_freeze, '_logged') as logged:
        assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)
    logged.assert_called_once()
    clock.now += 3600
    with patch.object(deployment_freeze, '_logged') as logged:
        assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)
        assert deployment_freeze.deployment_moved() is True
        assert deployment_freeze.deployment_moved(reason='write') is True
    logged.assert_not_called()
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (2, 1)


def test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read(freeze):
    """The answer is kept before the mark is logged: a log that raises (the metrics' import or ``add_metric``) is
    itself logged (the standard library's ``exception``) and never raises, so ``move_state`` still answers moved to no
    workspace (never the unknown None a reader that only says less would let a write through on) and a write is the
    move's 409 at once. The count is tried again at the next fresh read (30 seconds on), once it succeeds never again,
    and the mark is read once."""
    clock = _Clock()
    reads = freeze(False, mark=MalformedMark(), clock=clock)
    calls: list[str] = []

    def logged(message: str, **_kwargs: object) -> None:
        calls.append(message)
        if len(calls) == 1:
            raise RuntimeError('the metrics could not be loaded')

    with patch.object(deployment_freeze, '_logged', side_effect=logged), \
            patch('logging.Logger.exception') as failed:
        assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)
        with pytest.raises(WorkspaceRequired):
            deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED)
        assert deployment_freeze.deployment_moved() is True
        for _ in range(2):
            clock.now += deployment_freeze.CACHE_SECONDS
            with pytest.raises(WorkspaceRequired):
                deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED)
    malformed = deployment_freeze._MARK_MALFORMED
    assert calls.count(malformed) == 2   # the one that raised, then the one that counted; never a third
    failed.assert_called_once()
    assert reads.marks is not None
    assert reads.marks.count == 1


def test_move_state_answers_none_when_the_malformed_marks_log_raises_then_the_move_once_counted(freeze):
    """7.575.00's review: the log that raises leaves no state cached, so ``move_state`` says it cannot tell (None,
    its caller failing closed), and the next call answers the kept move once its log is counted."""
    reads = freeze(False, mark=MalformedMark())
    failing_once = [RuntimeError('the metrics could not be loaded'), None]
    with patch.object(deployment_freeze, '_logged', side_effect=failing_once) as logged:
        answers = [deployment_freeze.move_state(), deployment_freeze.move_state()]
    assert answers == [None, FreezeState(frozen=False, marked=None, moved=True)]
    assert [entry.args[0] for entry in logged.call_args_list] == [deployment_freeze._MARK_MALFORMED] * 2
    assert (reads.marks.count if reads.marks is not None else None) == 1


def test_a_failed_mark_read_with_no_freeze_is_unknown_and_not_kept():
    clock = _Clock()
    reads, marks = _Reads(False), _Reads(_denied(), None)
    cache = cache_over(reads, marks, clock)
    assert cache.state() == FreezeState(frozen=False, moved=None)
    assert cache.state() == FreezeState(frozen=False, moved=False)   # read again at once, not kept
    assert (reads.count, marks.count) == (2, 2)


def test_under_the_freeze_the_deployment_has_not_moved():
    cache, _reads, _marks = _cache(True, clock=_Clock(), mark=MARKED)
    assert cache.state().moved is False


def test_a_failed_mark_read_raises_mark_unreadable_and_is_not_kept():
    clock = _Clock()
    reads, marks = _Reads(True), _Reads(_denied(), MARKED)
    cache = cache_over(reads, marks, clock)
    with pytest.raises(MarkUnreadable) as unreadable:
        cache.state()
    assert isinstance(unreadable.value.__cause__, ClientError)
    # the next call reads them again (the guard too: shared/test/freeze_fixtures.py's GUARDED)
    assert cache.state() == FreezeState(frozen=True, marked=MARKED, guarded=freeze_fixtures.GUARDED)
    assert (reads.count, marks.count) == (2, 2)


@pytest.mark.parametrize(('frozen', 'mark', 'workspace', 'refused'), [
    (True, MARKED, MARKED, True),       # a write in the marked workspace
    (True, MARKED, OTHER, False),       # another workspace's
    (True, MARKED, None, True),         # the deployment's scope, as before
    (True, None, MARKED, False),        # frozen, no mark yet: a workspace's write goes on
    (True, None, None, True),
    (False, MARKED, MARKED, False),     # no freeze: the freeze refuses nothing (the mark tells the move only)
    (False, MARKED, None, False),
])
def test_refusal_by_the_freeze_and_the_mark(freeze, frozen, mark, workspace, refused):
    reads = freeze(frozen, mark=mark)
    assert (deployment_freeze.refusal(workspace) is not None) is refused
    assert reads.marks is not None
    assert reads.marks.count == 1


@pytest.mark.parametrize('mark', [MARKED, MalformedMark()], ids=['marked', 'malformed'])
def test_with_no_freeze_and_a_mark_a_write_naming_no_workspace_is_refused_by_the_split(freeze, mark):
    """The route split (slice A of (e4), 7.566.00), flipping 7.551.00's "goes on": after the close (a mark, no
    freeze; a malformed mark too) a moved write naming no workspace answers the non-retryable 409
    ``workspace_required``, a route ignoring the header ``moved_into_default``, a shared one goes on. The freeze's
    own check refuses nothing then (``refuse_while_frozen`` stays the freeze's), and the mark is read once."""
    reads = freeze(False, mark=mark)
    assert deployment_freeze.refuse_while_frozen() is None
    assert deployment_freeze.refusal(None) is None
    with pytest.raises(WorkspaceRequired) as required:
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED)
    assert (required.value.status_code, required.value.code, required.value.headers) == (409, 'workspace_required', {})
    assert required.value.message == 'This deployment has moved into its default workspace: open a workspace first.'
    with pytest.raises(MovedIntoDefault) as even:
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED_EVEN)
    assert even.value.code == 'moved_into_default'
    assert even.value.message == deployment_freeze.MOVED_INTO_DEFAULT_MESSAGE
    assert 'open a workspace' not in even.value.message
    with pytest.raises(MovedIntoDefault) as grouped:
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED_EVEN, message='Its own sentence.')
    assert (grouped.value.code, grouped.value.message) == ('moved_into_default', 'Its own sentence.')
    assert deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_SHARED) is None
    assert deployment_freeze.deployment_moved() is True
    assert reads.marks is not None
    assert reads.marks.count == 1


def test_an_unknown_route_class_reads_as_moved(freeze):
    freeze(False, mark=MARKED)
    with pytest.raises(WorkspaceRequired) as required:
        deployment_freeze.refuse_after_the_move('something-else')
    assert required.value.code == 'workspace_required'


def test_before_the_move_nothing_is_refused_by_the_split(freeze):
    freeze(False, mark=None)
    classes = (deployment_freeze.ROUTE_MOVED, deployment_freeze.ROUTE_MOVED_EVEN, deployment_freeze.ROUTE_SHARED)
    for route_class in classes:
        assert deployment_freeze.refuse_after_the_move(route_class) is None
    assert deployment_freeze.refuse_row_routed(None) is None
    assert deployment_freeze.read_may_write(None) is True
    assert deployment_freeze.deployment_moved() is False


def test_under_the_freeze_the_deployments_scope_answers_the_freezes_503_whatever_its_class(freeze):
    """``refuse_after_the_move`` holds the freeze's own check (one read for both): under the freeze every class of
    the deployment's scope answers the retryable 503, never the 409; a workspace's row-routed write goes on."""
    freeze(True, mark=MARKED)
    classes = (deployment_freeze.ROUTE_MOVED, deployment_freeze.ROUTE_MOVED_EVEN, deployment_freeze.ROUTE_SHARED)
    for route_class in classes:
        with pytest.raises(DeploymentMoving):
            deployment_freeze.refuse_after_the_move(route_class)
    assert deployment_freeze.deployment_moved() is False
    with pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_row_routed(None)
    assert deployment_freeze.refuse_row_routed(OTHER) is None


def test_with_an_unreadable_mark_the_rows_are_read_once_per_check(freeze):
    """The freeze's and the move's checks share one read: a mark that cannot be read (not kept) is not read twice."""
    reads = freeze(False, mark=_denied())
    with pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED)
    assert deployment_freeze.read_may_write(None) is False
    assert reads.marks is not None
    assert (reads.count, reads.marks.count) == (2, 2)


def test_a_failed_mark_read_with_no_freeze_refuses_a_moved_write_with_the_503_and_a_shared_one_goes_on(freeze):
    reads = freeze(False, mark=_denied())
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics, \
            pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED)
    logger.warning.assert_called_once_with(
        "The cut-over's mark could not be read with no freeze: the write naming no workspace is refused",
        extra={'error_type': 'ClientError', 'reason': 'write'})   # the mark read's own error
    metrics.add_metric.assert_called_once_with(name='DeploymentFreezeUnreadable', unit='Count', value=1)
    assert deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_SHARED) is None
    assert deployment_freeze.deployment_moved() is None
    assert reads.marks is not None
    # not kept: each of the three calls reads again (the shared class's call holds the freeze's own check, so it
    # reads the rows too, once)
    assert reads.marks.count == 3


def test_the_moves_refusal_is_logged_and_counted(freeze):
    freeze(False, mark=MARKED)
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics, \
            pytest.raises(MovedIntoDefault):
        deployment_freeze.refuse_after_the_move(deployment_freeze.ROUTE_MOVED_EVEN)
    logger.info.assert_called_once_with(
        "A write in the deployment's old keys refused: the deployment has moved into its default workspace", extra={})
    metrics.add_metric.assert_called_once_with(name='DeploymentMovedWriteRefused', unit='Count', value=1)


@pytest.mark.parametrize(('mark', 'workspace', 'refused'), [
    (MARKED, None, 'moved_into_default'),   # a deployment's route after the move
    (MARKED, OTHER, None),                  # a workspace's route goes on
    (None, None, None),                     # before the move
], ids=['deployment-moved', 'workspace', 'not-moved'])
def test_a_row_routed_path_after_the_move(freeze, mark, workspace, refused):
    freeze(False, mark=mark)
    if refused is None:
        assert deployment_freeze.refuse_row_routed(workspace) is None
        return
    with pytest.raises(MovedIntoDefault) as answer:
        deployment_freeze.refuse_row_routed(workspace)
    assert answer.value.code == refused


@pytest.mark.parametrize(('mark', 'workspace', 'shared', 'may'), [
    (MARKED, None, False, False),       # the logo, the agents' and boards' seeds in the deployment's scope: moved
    (MARKED, None, True, True),         # the brief's status and a plan's expiry: shared
    (MARKED, OTHER, False, True),       # a workspace's own
    (None, None, False, True),          # before the move
    (_denied(), None, False, False),    # the mark unreadable: skipped
    (_denied(), None, True, True),
], ids=['moved', 'shared', 'workspace', 'not-moved', 'unreadable', 'unreadable-shared'])
def test_a_reads_own_write_after_the_move(freeze, mark, workspace, shared, may):
    freeze(False, mark=mark)
    assert deployment_freeze.read_may_write(workspace, shared=shared) is may


def test_the_recall_marks_nothing_used_in_the_deployments_moved_memories(freeze):
    """The memory recall (api/memory_handler.py ``_may_mark_used``) asks ``read_may_write`` with reason ``recall``:
    after the move a recall naming no workspace marks nothing used in the deployment's memories, which moved."""
    freeze(False, mark=MARKED)
    assert deployment_freeze.read_may_write(None, reason='recall') is False
    assert deployment_freeze.read_may_write(OTHER, reason='recall') is True
    freeze(False, mark=_denied())
    with patch('shared.logging.logger') as logger:
        assert deployment_freeze.read_may_write(None, reason='recall') is False
    logger.warning.assert_called_once_with(
        "The cut-over's mark could not be read with no freeze: the recall marks nothing used",
        extra={'error_type': 'ClientError', 'reason': 'recall'})


def test_the_codes_are_the_projects_and_the_sentence_is_one():
    from shared.project_request_scope import WORKSPACE_REQUIRED_CODE
    assert deployment_freeze.WORKSPACE_REQUIRED_CODE == WORKSPACE_REQUIRED_CODE == 'workspace_required'
    assert deployment_freeze.MOVED_INTO_DEFAULT_CODE == 'moved_into_default'


def test_refuse_while_frozen_refuses_a_write_in_the_marked_workspace_and_counts_it(freeze):
    freeze(True, mark=MARKED)
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics, \
            pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_while_frozen(MARKED)
    logger.info.assert_called_once_with(
        "A write in a workspace refused (default's, or the freeze's reads could not clear it): the deployment is "
        'moving into its workspace', extra={})
    metrics.add_metric.assert_called_once_with(name='DeploymentWriteRefused', unit='Count', value=1)
    assert deployment_freeze.refuse_while_frozen(OTHER) is None


def test_a_failed_mark_read_refuses_a_write_in_any_workspace_logged_and_counted(freeze):
    reads = freeze(True, mark=_denied())
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics:
        assert deployment_freeze.refusal(OTHER) is not None
    logger.warning.assert_called_once_with(
        "The cut-over's mark could not be read: the write in a workspace is refused",
        extra={'error_type': 'ClientError', 'reason': 'write'})
    metrics.add_metric.assert_called_once_with(name='DeploymentFreezeUnreadable', unit='Count', value=1)
    with pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_while_frozen(OTHER)
    assert reads.count == 2   # the failure was not kept


# ── The default slug's guard, read with the freeze (the 30 seconds after the mark) ──────────────────────────────

#: The workspace the ``default`` slug's guard names (default's, before and after the mark).
GUARDED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'


@pytest.mark.parametrize(('mark', 'workspace', 'refused'), [
    (None, GUARDED, True),        # frozen, no mark yet (or a cache that has not seen it): default's write refused
    (GUARDED, GUARDED, True),     # frozen with the mark naming it
    (MARKED, GUARDED, True),      # a mark naming another workspace still leaves the guard's refused
    (MARKED, MARKED, True),
    (None, OTHER, False),         # another workspace's write goes on
    (GUARDED, OTHER, False),
    (None, None, True),           # the deployment's scope, as before
], ids=['no-mark', 'marked-it', 'marked-another-guarded', 'marked-another', 'other', 'other-marked', 'deployment'])
def test_while_frozen_the_guards_workspace_is_refused_with_or_without_the_mark(freeze, mark, workspace, refused):
    """A reader whose cache says "frozen, no mark" for 30 seconds after the mark's transaction made default active
    refuses default's writes all the same: the guard names default from M2's create-default on."""
    reads = freeze(True, mark=mark, guard=GUARDED)
    assert (deployment_freeze.refusal(workspace) is not None) is refused
    assert reads.guards is not None
    assert reads.guards.count == 1


def test_without_the_freeze_the_guard_is_never_read(freeze):
    reads = freeze(False, mark=MARKED, guard=GUARDED)
    assert deployment_freeze.refusal(GUARDED) is None
    assert reads.guards is not None
    assert reads.guards.count == 0


@pytest.mark.parametrize('guard', [None, 'failed'], ids=['names-no-workspace', 'read-failed'])
def test_a_faulty_guard_refuses_a_write_in_any_workspace_logged_and_counted(freeze, guard):
    """No guard naming a workspace under the freeze is a fault (a freeze row exists only once M2 made default): nothing
    tells which workspace is default, so every workspace's write is refused, and the failure is not kept."""
    reads = freeze(True, mark=None, guard=_denied() if guard == 'failed' else None)
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics:
        assert deployment_freeze.refusal(OTHER) is not None
    logger.warning.assert_called_once_with(
        "The default slug's guard could not be read or names no workspace: the write in a workspace is refused",
        extra={'error_type': 'ClientError' if guard == 'failed' else 'GuardUnreadable', 'reason': 'write'})
    metrics.add_metric.assert_called_once_with(name='DeploymentFreezeUnreadable', unit='Count', value=1)
    assert deployment_freeze.refusal(OTHER) is not None
    assert reads.count == 2   # the failure was not kept


def test_the_real_guard_read_is_its_three_attributes_strongly_consistent(monkeypatch):
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': GUARDED}}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    assert deployment_freeze._read_guard_row() == GUARDED
    names = {'#a0': 'pk', '#a1': 'sk', '#a2': 'workspace_id'}
    table.get_item.assert_called_once_with(Key={'pk': 'SLUG#default', 'sk': 'META'}, ConsistentRead=True,
                                           ProjectionExpression='#a0, #a1, #a2', ExpressionAttributeNames=names)


@pytest.mark.parametrize('item', [{}, {'pk': 'SLUG#default', 'sk': 'META'},
                                  {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'default'}],
                         ids=['no-row', 'no-workspace', 'not-an-id'])
def test_a_guard_naming_no_workspace_reads_as_none(monkeypatch, item):
    table = MagicMock()
    table.get_item.return_value = {'Item': item} if item else {}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    assert deployment_freeze._read_guard_row() is None


def test_a_failed_freeze_read_refuses_a_write_in_a_workspace_too(freeze):
    """It cannot tell whether the freeze stands, nor so whether the mark names that workspace: fail closed."""
    reads = freeze(_denied())
    assert deployment_freeze.refusal(MARKED) is not None
    assert reads.marks is not None
    assert reads.marks.count == 0


def test_the_real_mark_read_is_the_marks_three_attributes_strongly_consistent(monkeypatch):
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': MARKED}}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    assert deployment_freeze._read_mark_row() == MARKED
    names = {'#a0': 'pk', '#a1': 'sk', '#a2': 'migrated_to'}
    table.get_item.assert_called_once_with(Key={'pk': 'MIGRATION#mark', 'sk': 'mark'}, ConsistentRead=True,
                                           ProjectionExpression='#a0, #a1, #a2', ExpressionAttributeNames=names)


def test_no_mark_row_is_no_mark(monkeypatch):
    table = MagicMock()
    table.get_item.return_value = {}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    assert deployment_freeze._read_mark_row() is None


@pytest.mark.parametrize('item', [
    {'pk': 'MIGRATION#mark', 'sk': 'mark'}, {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': ''},
    {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': 7},
    {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': 'default'},
    {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': MARKED.lower()},
    {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': MARKED[:-1]},
    {'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': f' {MARKED} '},
], ids=['no-workspace', 'blank', 'not-text', 'the-slug', 'lowercased', 'a-typo', 'padded'])
def test_a_mark_that_names_no_workspace_is_unreadable(monkeypatch, item):
    """Read as unreadable (every write in a workspace refused), never as no mark: a ``migrated_to`` that is not a
    well-formed workspace id (``is_workspace_id``) would never equal a header's, so it would refuse nothing."""
    table = MagicMock()
    table.get_item.return_value = {'Item': item}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    with pytest.raises(MalformedMark):
        deployment_freeze._read_mark_row()


def test_the_mark_is_the_cut_over_scripts_lockstep():
    from shared.migration_mark import MARK_KEY, MARK_READ_ATTRIBUTES
    assert (MARK_KEY, MARK_READ_ATTRIBUTES) == ({'pk': 'MIGRATION#mark', 'sk': 'mark'}, ('pk', 'sk', 'migrated_to'))


# ── The refusal ─────────────────────────────────────────────────────────────────────────────────────────────────


def test_refuse_while_frozen_raises_the_retryable_503_and_counts_it(freeze):
    freeze(True)
    with patch('shared.logging.metrics') as metrics, pytest.raises(DeploymentMoving) as refused:
        deployment_freeze.refuse_while_frozen()
    error = refused.value
    assert isinstance(error, ServiceUnavailableError)
    assert (error.status_code, error.code, error.details, error.headers) == (
        503, 'deployment_moving', {'retry_after': 60}, {'Retry-After': '60'})
    assert error.message == 'This deployment is moving into its workspace; please try again shortly.'
    assert (DEPLOYMENT_MOVING_CODE, DEPLOYMENT_MOVING_RETRY_AFTER_SECONDS) == ('deployment_moving', 60)
    metrics.add_metric.assert_called_once_with(name='DeploymentWriteRefused', unit='Count', value=1)


def test_refuse_while_frozen_lets_a_write_through_without_the_freeze(freeze):
    reads = freeze(False)
    assert deployment_freeze.refuse_while_frozen() is None
    assert reads.count == 1


def test_a_failed_read_refuses_the_write_logged_by_the_errors_type_and_reads_again_next_time(freeze):
    reads = freeze(_denied(), False)
    with patch('shared.logging.logger') as logger, patch('shared.logging.metrics') as metrics, \
            pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_while_frozen()
    logger.warning.assert_called_once_with(
        "The migration's freeze could not be read: the deployment's write is refused",
        extra={'error_type': 'ClientError', 'reason': 'write'})   # the reason, as the recall's line has its own
    assert [c.kwargs['name'] for c in metrics.add_metric.call_args_list] == [
        'DeploymentFreezeUnreadable', 'DeploymentWriteRefused']
    assert deployment_freeze.refuse_while_frozen() is None
    assert reads.count == 2


def test_the_real_read_is_the_freeze_rows_keys_strongly_consistent(monkeypatch):
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}}
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: table)
    assert deployment_freeze._read_freeze_row() is True
    table.get_item.assert_called_once_with(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True,
                                           ProjectionExpression='pk, sk')


def test_without_a_workspaces_table_the_write_is_refused(monkeypatch):
    monkeypatch.setattr('shared.tables.get_workspaces_table', lambda: None)
    monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(deployment_freeze._read_freeze_row,
                                                                 read_mark=deployment_freeze._read_mark_row,
                                                                 read_guard=deployment_freeze._read_guard_row))
    assert deployment_freeze.refusal() is not None
    assert deployment_freeze.refusal(MARKED) is not None
    with pytest.raises(DeploymentMoving):
        deployment_freeze.refuse_while_frozen()


@pytest.mark.parametrize(('headers', 'named'), [
    ({'X-Workspace-Id': 'ws_0123456789abcdef'}, 'ws_0123456789abcdef'),
    ({'X-Workspace-Id': ' ws_0123456789abcdef '}, 'ws_0123456789abcdef'),
    # Blank (as the stream's copy): it names no workspace, so the freeze governs the write. A route
    # that resolves the header answers it 400; one that ignores it would write the deployment's rows past the freeze.
    ({'x-workspace-id': ''}, None),
    ({'X-Workspace-Id': '   '}, None),
    ({'Content-Type': 'application/json'}, None),
    (None, None),
])
def test_names_a_workspace_counts_a_header_that_is_not_blank(headers, named):
    """The id trimmed, as the resolver trims it (shared/workspace.py), so it is compared with the mark's as sent."""
    assert deployment_freeze.named_workspace({'headers': headers}) == named
    assert deployment_freeze.names_a_workspace({'headers': headers}) is (named is not None)


def test_the_header_is_the_resolvers_lockstep():
    from shared.workspace import WORKSPACE_HEADER
    assert deployment_freeze.WORKSPACE_HEADER == WORKSPACE_HEADER


def test_the_seam_refuses_a_pending_deployment_write_with_its_switch_on_too(freeze, monkeypatch):
    """With ``RESOLVE`` on, a scope that resolves to the deployment's (no workspace named) is refused
    for a governed write, as with the switch off."""
    from shared import project_request_scope
    freeze(True)
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    with deployment_freeze.deployment_write_pending(), pytest.raises(DeploymentMoving):
        project_request_scope.project_scope({'headers': {}}, fresh=True)
    assert project_request_scope.project_scope({'headers': {}}, fresh=True) is project_request_scope.DEPLOYMENT


def _context(ws: str) -> WorkspaceContext:
    return WorkspaceContext(ws=ws, role='editor', name='Default', slug='default', platform_admin=False, sub='s1')


def test_the_seam_with_its_switch_on_refuses_a_pending_write_in_the_marked_workspace(freeze, monkeypatch):
    """With ``RESOLVE`` on the request's workspace is its own scope: a governed write resolved into the marked
    workspace answers the 503 there too (the middleware refused it by its header already; kept for a caller outside
    it), another workspace's goes on, and a read is never refused."""
    from shared import project_request_scope
    freeze(True, mark=MARKED)
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    resolved = {MARKED: _context(MARKED), OTHER: _context(OTHER)}
    monkeypatch.setattr(project_request_scope, 'request_workspace',
                        lambda event, _error, **_kw: resolved[event['headers']['X-Workspace-Id']])
    with deployment_freeze.deployment_write_pending():
        with pytest.raises(DeploymentMoving):
            project_request_scope.project_scope({'headers': {'X-Workspace-Id': MARKED}}, fresh=True)
        scope = project_request_scope.project_scope({'headers': {'X-Workspace-Id': OTHER}}, fresh=True)
        assert scope.workspace is not None
        assert scope.workspace.ws == OTHER
    read = project_request_scope.project_scope({'headers': {'X-Workspace-Id': MARKED}}, fresh=True)
    assert read.workspace is not None
    assert read.workspace.ws == MARKED


def test_a_pending_write_is_refused_only_inside_a_governed_request(freeze):
    reads = freeze(True, True)
    assert deployment_freeze.pending_deployment_write() is None   # outside a request: nothing read
    assert reads.count == 0
    with deployment_freeze.deployment_write_pending(), pytest.raises(DeploymentMoving):
        deployment_freeze.pending_deployment_write()
    assert deployment_freeze.pending_deployment_write() is None   # the mark ends with its request
    assert reads.count == 1
