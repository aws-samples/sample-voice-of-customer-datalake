"""(8.01.00, G173) A person's go on a committing step of an AI-assisted run, written by the board's own role.

``POST /agents/engineering/<run_id>/go`` with ``{step, reason?}`` (the Agents API checked the person is an
administrator acting for themselves and, on a fine-grained token connection, the token's owner): one go per committing
step (``flow/dial_steps.py``), recorded create-only as the run's ``STEP#<step>#go`` row (who, when and why: D1, D4),
which the conductor reads (``flow/record.py`` ``board_state``). A step's go is taken only while the run's plan has the
step waiting for it (``conductor.AWAITING_GO``), never ahead of its turn; a go already given is answered as it stands.

Each step's go also writes the run's own go (``GO#person``, ``BoardStore.person_go``) when it is not there yet: the
broker still waits for it before an AI-assisted run's push and pull request (defence in depth), so the first step's go
gives it too. Written first, so a step's go that lands always has the run's beside it; a retry after a failure in
between writes the step's.
"""
from __future__ import annotations

from typing import Final

from engineering.board.flow_guard import FlowGuard
from engineering.board.store import MAX_GO_REASON, BoardError, BoardStore, PersonGo
from engineering.flow.conductor import AWAITING_GO
from engineering.flow.record import GO_KIND, step_sk
from engineering.quality_gate.text import redact
from engineering.rows import get_row, run_pk, string_attr

#: The longest step id a go names (a flow's step ids are shorter: ``shared/workflow_schema.py``).
MAX_STEP_ID: Final = 128


def _held(store: BoardStore, ws: str, run_id: str, step: str) -> PersonGo | None:
    """The step's go as it stands, None when none was given."""
    item = get_row(store.client, store.table, {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': step_sk(step, GO_KIND)}})
    if item is None:
        return None
    return PersonGo(by=string_attr(item, 'by'), at=string_attr(item, 'at'), created=False,
                    reason=string_attr(item, 'reason'), step=step)


def step_go(store: BoardStore, flows: FlowGuard | None, ws: str, run_id: str, step: str, *, actor: str,
            reason: str = '') -> PersonGo:
    """A person's go on ``step`` of the run (module doc). ``BoardError``: ``invalid`` for a step the run's flow does not
    have (or a run without a flow), ``conflict`` for a step that does not wait for a go now or a run that is not live,
    ``unavailable`` where the board reads no flow."""
    if not step or len(step) > MAX_STEP_ID or '#' in step:
        raise BoardError('invalid', f'"step" is the id of a step of the run\'s flow, at most {MAX_STEP_ID} characters')
    if len(reason) > MAX_GO_REASON:
        raise BoardError('invalid', f'a reason is at most {MAX_GO_REASON} characters')
    held = _held(store, ws, run_id, step)
    if held is not None:
        return held
    if flows is None:
        raise BoardError('unavailable', "the run's flow cannot be read from here: retry")
    plan = flows.plan(run_id)
    if plan is None:
        raise BoardError('invalid', 'this run follows no flow: its go is the whole run\'s (send no step)')
    state = plan.steps.get(step)
    if state is None:
        raise BoardError('invalid', f"the run's flow has no step {step!r}")
    if state.status != AWAITING_GO:
        raise BoardError('conflict', f'step {step} does not wait for a go: it is {state.status} (read the run again)')
    # The run's own go first (the broker's check), whoever gave it: a person's go is never replaced.
    store.person_go(ws, run_id, actor=actor, reason=reason)
    at = store.now().isoformat()
    kept = redact(reason.strip()) if reason.strip() else ''
    if not flows.record.record(ws, run_id, step, GO_KIND, actor=actor, at=at, reason=kept):
        return _held(store, ws, run_id, step) or PersonGo(by=actor, at=at, created=False, reason=kept, step=step)
    return PersonGo(by=actor, at=at, created=True, reason=kept, step=step)
