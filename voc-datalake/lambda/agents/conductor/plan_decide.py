"""The plan conductor's ``decide``: settle what changed, then tell the state machine what to do next.

One pass (docs/assistant-plan-mode.md → "Runtime", "Failure, cancel and delete"):

1. an approved plan starts (``running``); a cancelled / expired / finished plan ends the execution;
2. settle until nothing changes: a step left ``running`` (its result was lost) fails; a paused step
   older than 30 minutes fails; each ``waiting`` step is polled; a ready ``wait`` step starts waiting;
   a pending step after a failed / skipped / cancelled one is skipped;
3. directive: ``execute`` up to 3 ready write/think steps (the state machine runs them through
   ``plan_execution``), else ``wait`` while anything is outstanding or still pending, else ``finish``.
   A pending step always has a next transition (start, skip, execute), so a plan never finishes
   around one: a wait whose start lost a race, or that the settle cap left unstarted, is started
   by the next decide.

The conductor never runs a write itself, and it never trusts a step: every transition is conditional.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any, Final

from agents import plan_identity, plan_waits
from agents.conductor import plan_state
from agents.conductor.plan_state import PlanState
from shared import agents_store, project_request_scope
from shared import plans_store as ps
from shared.agent_runs_scope import runs_in
from shared.agents_store import iso
from shared.timestamps import parse_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

MAX_PARALLEL_STEPS: Final = 3          # the state machine's Map concurrency
MAX_SETTLE_PASSES: Final = 25          # > the 20-step plan limit: one change per pass at worst
APPROVAL_TIMEOUT: Final = timedelta(minutes=30)
# Poll every 30 s for the first hour, then every 2 min, so a 24 h plan stays far below the
# Step Functions history limit (25,000 events) — a paused step is always polled every 30 s.
FAST_WAIT_SECONDS: Final = 30
SLOW_WAIT_SECONDS: Final = 120
FAST_PHASE: Final = timedelta(hours=1)
OUTSTANDING: Final = (ps.STEP_RUNNING, ps.STEP_WAITING, ps.STEP_NEEDS_APPROVAL)
# Not finished: a plan with one of these steps waits for the next decide instead of finishing.
UNFINISHED: Final = (*OUTSTANDING, ps.STEP_PENDING)
UNSUCCESSFUL: Final = (ps.STEP_FAILED, ps.STEP_SKIPPED, ps.STEP_CANCELLED)
# A done think step's result opens with this much in the plan summary (≤ 4 thinks fit MAX_SUMMARY_CHARS).
SUMMARY_EXCERPT_CHARS: Final = 240
STOPPED_STEP_ERROR: Final = 'The plan stopped before this step ran.'


def _finish_directive(status: str) -> dict:
    return {'kind': 'finish', 'status': status}


def _fail(state: PlanState, step_id: str, error: str, when: tuple[str, ...]) -> bool:
    # A wait's error comes from a job row: redacted and bounded like every step error (plans_store.error_text).
    error = ps.error_text(error)
    done = ps.finish_step(plan_state.table(), state.plan_id, step_id, ps.STEP_FAILED, now=state.now,
                          when=when, error=error)
    if done is not None:
        plan_state.journal(state.plan_id, 'step_failed', error, now=state.now, step_id=step_id, meta=state.meta)
    return done is not None


def _older_than(value: object, state: PlanState, age: timedelta) -> bool:
    moment = parse_iso(value)
    return moment is not None and state.now - moment >= age


def _wait_workspace(state: PlanState, wait: Mapping[str, Any]) -> WorkspaceScope | None:
    """Where a wait's row is: for a source or a scraper run, the plan's own workspace (its META's ``workspace_id``, the
    workspace its approval named and its approver was a member of, api/agents_handler.py ``_approval_workspace``),
    where a workspace's run writes it; for a project job the plan's workspace once the projects seam resolves it (the
    step sends the plan's workspace as its header, so its job's row is there: ``plan_waits.SEAM_KINDS``, 3h-S8), the
    deployment's before; None for a plan of the deployment and for every other kind. ValueError
    (shared/ws_repo.py ``scope_from_message``) when the META's field names no workspace: never read deployment-wide
    instead."""
    kind = wait.get('for')
    in_workspace = kind in plan_waits.WORKSPACE_KINDS or (kind in plan_waits.SEAM_KINDS
                                                          and project_request_scope.RESOLVE)
    if kind in plan_waits.RUN_SCOPE_KINDS and WORKSPACE_FIELD in state.meta:
        # An agent run (3g3-r2c): in the plan's workspace only when a run may be there (``_poll_wait`` refused any
        # other before this read).
        return scope_from_message(state.meta)
    if not in_workspace or WORKSPACE_FIELD not in state.meta:
        return None
    return scope_from_message(state.meta)


def _runs_wait_refused(state: PlanState, wait: Mapping[str, Any]) -> bool:
    """Whether the plan's wait on an agent run is refused: a plan approved in a workspace no run may be in
    (shared/agent_runs_scope.py ``runs_in``: all but the engineering scope's own, 3g3-r2c). A META naming no workspace
    id is refused too (``scope_from_message``'s ValueError), never read deployment-wide instead."""
    if wait.get('for') not in plan_waits.RUN_SCOPE_KINDS or WORKSPACE_FIELD not in state.meta:
        return False
    try:
        return not runs_in(scope_from_message(state.meta))
    except ValueError:
        return True


def _approver_gate(state: PlanState) -> tuple[dict | None, bool]:
    """``(stop directive, polls)`` of one decide (since 7.29.00), checked once before its settle when a wait step is
    waiting or may start in it: the approver may still act for the plan (agents/plan_identity.py ``require_approver``: still enabled,
    the same person, and for a workspace plan still a member of that active workspace; no group listing). A refused
    approver stops the plan (``stop``, as before a write) and nothing is read; a directory or table that cannot
    answer leaves the waits unpolled this time (``polls`` False), every other transition as it is."""
    if not any(state.definitions.get(step_id, {}).get('kind') == 'wait'
               and state.status(step_id) in (ps.STEP_WAITING, ps.STEP_PENDING) for step_id in state.order):
        return None, True
    try:
        plan_identity.require_approver(state.meta)
    except plan_identity.ApproverRefused as refused:
        return stop(state.plan_id, f'The plan stopped: {refused}'), False
    except plan_identity.DirectoryUnavailable:
        return None, False
    return None, True


def _past_timeout(state: PlanState, step_id: str) -> bool:
    row, wait = state.rows[step_id], state.definitions[step_id].get('wait') or {}
    return _older_than(row.get('started_at'), state, timedelta(minutes=plan_waits.timeout_minutes(wait)))


def _time_out(state: PlanState, step_id: str) -> bool:
    """A wait past its timeout fails (nothing read); True when that changed it."""
    wait = state.definitions[step_id].get('wait') or {}
    return _past_timeout(state, step_id) and _fail(
        state, step_id, plan_waits.timeout_error(wait, state.outputs(think=False)), (ps.STEP_WAITING,))


def _poll_wait(state: PlanState, step_id: str) -> bool:
    """One look at a waiting step's row (the approver passed this decide's ``_approver_gate``)."""
    wait = state.definitions[step_id].get('wait') or {}
    if _past_timeout(state, step_id):
        return _time_out(state, step_id)
    if _runs_wait_refused(state, wait):
        return _fail(state, step_id, plan_waits.AGENT_RUN_NOT_IN_WORKSPACE, (ps.STEP_WAITING,))
    try:
        workspace = _wait_workspace(state, wait)
    except ValueError:
        return _fail(state, step_id, 'The plan names no workspace it may wait in.', (ps.STEP_WAITING,))
    result = plan_waits.poll(wait, state.outputs(think=False), workspace=workspace)
    if result.status == plan_waits.WAIT_DONE:
        return ps.finish_step(plan_state.table(), state.plan_id, step_id, ps.STEP_DONE, now=state.now,
                              when=(ps.STEP_WAITING,), outputs=result.outputs) is not None
    if result.status == plan_waits.WAIT_FAILED:
        return _fail(state, step_id, result.error or 'The job failed.', (ps.STEP_WAITING,))
    return False


def _start_wait(state: PlanState, step_id: str) -> bool:
    return ps.update_step(plan_state.table(), state.plan_id, step_id, ps.Change(
        {'status': ps.STEP_WAITING, 'started_at': iso(state.now)}, (ps.STEP_PENDING,)), now=state.now) is not None


def _skip(state: PlanState, step_id: str) -> bool:
    blocker = next(dep for dep in state.after(step_id) if state.status(dep) in UNSUCCESSFUL)
    return ps.finish_step(plan_state.table(), state.plan_id, step_id, ps.STEP_SKIPPED, now=state.now,
                          when=(ps.STEP_PENDING,), error=f'Skipped: step {blocker} did not complete.') is not None


def _unapproved_error(row: Mapping[str, Any]) -> str:
    """A pause nobody resolved in time: a failed step's retry keeps the step's own error."""
    minutes = int(APPROVAL_TIMEOUT.total_seconds() // 60)
    if ps.is_retry(row):
        prefix = f'No one approved the retry within {minutes} minutes:'
        return f"{prefix} {row.get('error') or ''}"[:ps.MAX_ERROR_CHARS].strip()
    return f'No one approved the paused write within {minutes} minutes.'


def _settle_step(state: PlanState, step_id: str, *, polls: bool) -> bool:
    """At most one transition for one step; True when it changed something. ``polls`` False: no wait is polled, but a
    wait past its timeout still fails."""
    status, row = state.status(step_id), state.rows[step_id]
    if status == ps.STEP_RUNNING:
        return _fail(state, step_id, 'The step stopped before it reported a result.', (ps.STEP_RUNNING,))
    if status == ps.STEP_NEEDS_APPROVAL and _older_than(row.get('pending_since'), state, APPROVAL_TIMEOUT):
        return _fail(state, step_id, _unapproved_error(row), (ps.STEP_NEEDS_APPROVAL,))
    if status == ps.STEP_WAITING:
        return _poll_wait(state, step_id) if polls else _time_out(state, step_id)
    if status != ps.STEP_PENDING:
        return False
    if any(state.status(dep) in UNSUCCESSFUL for dep in state.after(step_id)):
        return _skip(state, step_id)
    if state.definitions[step_id].get('kind') == 'wait' and state.dependencies_done(step_id):
        return _start_wait(state, step_id)
    return False


def _settle(state: PlanState, *, polls: bool = True) -> PlanState:
    for _ in range(MAX_SETTLE_PASSES):
        changed = [step_id for step_id in state.order if _settle_step(state, step_id, polls=polls)]
        reloaded = plan_state.load(state.plan_id, state.now)
        if reloaded is None:
            return state
        state = reloaded
        if not changed:
            break
    return state


def _step_line(state: PlanState, step_id: str) -> str | None:
    """One summary line: an unsuccessful step's error, or the start of a done think step's result."""
    title = state.definitions.get(step_id, {}).get('title') or step_id
    status = state.status(step_id)
    if status in UNSUCCESSFUL:
        return f"{step_id} ({title}) {status}: {state.rows[step_id].get('error') or ''}".strip()
    outputs = state.rows[step_id].get('outputs')
    if status != ps.STEP_DONE or state.definitions.get(step_id, {}).get('kind') != 'think' or not isinstance(outputs, dict):
        return None
    text = ' '.join(' '.join(str(value).split()) for value in outputs.values())
    excerpt = text if len(text) <= SUMMARY_EXCERPT_CHARS else f'{text[:SUMMARY_EXCERPT_CHARS].rstrip()}...'
    return f'{step_id} ({title}): {excerpt}' if excerpt else None


def _summary(state: PlanState) -> str:
    done = [s for s in state.order if state.status(s) == ps.STEP_DONE]
    lines = [f'{len(done)} of {len(state.order)} steps done.']
    lines.extend(line for step_id in state.order if (line := _step_line(state, step_id)) is not None)
    return '\n'.join(lines)


def _finish(state: PlanState) -> dict:
    complete = all(state.status(step_id) == ps.STEP_DONE for step_id in state.order)
    status = ps.PLAN_COMPLETED if complete else ps.PLAN_COMPLETED_WITH_ERRORS
    if ps.finish_plan(plan_state.table(), state.plan_id, status, now=state.now, summary=_summary(state)) is None:
        reloaded = plan_state.load(state.plan_id)
        return _finish_directive(str((reloaded.meta if reloaded else {}).get('status') or ps.PLAN_CANCELLED))
    plan_state.journal(state.plan_id, 'plan_finished', f'Plan {status}', now=state.now, meta=state.meta)
    return _finish_directive(status)


def _wait_seconds(state: PlanState) -> int:
    paused = any(state.status(step_id) == ps.STEP_NEEDS_APPROVAL for step_id in state.order)
    if paused or not _older_than(state.meta.get('started_at'), state, FAST_PHASE):
        return FAST_WAIT_SECONDS
    return SLOW_WAIT_SECONDS


def _directive(state: PlanState) -> dict:
    ready = [step_id for step_id in state.order
             if state.status(step_id) == ps.STEP_PENDING and state.dependencies_done(step_id)
             and state.definitions[step_id].get('kind') != 'wait']
    if ready:
        return {'kind': 'execute', 'steps': ready[:MAX_PARALLEL_STEPS]}
    if any(state.status(step_id) in UNFINISHED for step_id in state.order):
        return {'kind': 'wait', 'wait_seconds': _wait_seconds(state)}
    return _finish(state)


def _start(state: PlanState) -> PlanState:
    """An approved plan (not stale) → ``running``; the state as it now is. A plan past START_TTL never starts,
    whatever its expiry's write did (shared/plans_store.py ``stale``)."""
    meta = ps.expire_if_stale(plan_state.table(), state.meta, now=state.now)
    if meta.get('status') != ps.PLAN_APPROVED or ps.stale(meta, now=state.now):
        return plan_state.load(state.plan_id, state.now) or state
    started = ps.update_meta(plan_state.table(), state.plan_id, ps.Change(
        {'status': ps.PLAN_RUNNING, 'started_at': iso(state.now)}, (ps.PLAN_APPROVED,)), now=state.now)
    if started is not None:
        plan_state.journal(state.plan_id, 'plan_running', 'Plan started', now=state.now, meta=state.meta)
    return plan_state.load(state.plan_id, state.now) or state


def decide(plan_id: str) -> dict:
    state = plan_state.load(plan_id)
    if state is None:
        return _finish_directive(ps.PLAN_FAILED)
    if state.meta.get('status') == ps.PLAN_APPROVED:
        state = _start(state)
    status = str(state.meta.get('status') or ps.PLAN_FAILED)
    if status != ps.PLAN_RUNNING:
        if status == ps.PLAN_CANCELLED:
            ps.close_open_steps(plan_state.table(), plan_id, now=state.now)
        return _finish_directive(status)
    stopped, polls = _approver_gate(state)
    if stopped is not None:
        return stopped
    return _directive(_settle(state, polls=polls))


def stop(plan_id: str, summary: str) -> dict:
    """End an active plan as ``failed`` (an internal error, a refused approver); open steps are skipped."""
    table, now = plan_state.table(), agents_store.utc_now()
    if ps.finish_plan(table, plan_id, ps.PLAN_FAILED, now=now, summary=summary) is not None:
        ps.close_open_steps(table, plan_id, now=now, status=ps.STEP_SKIPPED, error=STOPPED_STEP_ERROR)
        plan_state.journal(plan_id, 'plan_failed', summary, now=now)
    return _finish_directive(ps.PLAN_FAILED)
