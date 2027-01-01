"""voc-retention: an erasure by email declines a plan step whose waiting write names the erased address (8.00.00,
review retention-04 #2; TENETS.md D1, D5), beside plan_text.py's rewrite of the plan's text.

A step paused for its approver (``status`` ``needs_approval``) keeps the write it would make in ``pending_json``: the
tool and its arguments, or a failed step's retry. plan_text.py never rewrites it, because an approval is pinned to its
fingerprint and covers that exact write. Left alone, the write stays approvable: once its approver (someone other than
the erased person) approves it, it runs and writes the erased address again. So the erasure declines it the way
``POST /agents/plans/{plan}/steps/{step}/decline`` does (api/agents_handler.py ``_resolve_paused_step``): the step
fails with ``ERASED_DECLINED_ERROR`` (a fixed text, never the address), its waiting write goes (``PENDING_FIELDS``), and
a ``step_declined`` journal event records it. The conductor then treats it as any declined step (its dependents are
skipped; agents/conductor/plan_decide.py).

The update is conditional on the step still waiting on the very write read, so a decline never lands on a pause that
replaced it, nor on a step its approver resolved meanwhile (the approve route is conditional on that write too; of the
two, one wins). Each declined step counts once in ``plan_steps_declined``.

Not declined here: a write its approver already approved (``approved_pending_json``, a ``pending`` step about to run):
since 8.00.00 the conductor checks it just before it runs, against the erased addresses' record this worker keeps
(agents/conductor/plan_erasure.py, shared/erased_addresses.py), and fails it instead. Every plan of the deployment is
reached through its registry (plan_approvers.py), but one approved before it until the layout backfill lists it.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from jobs.retention import workspaces
from shared import plans_store
from shared.agents_store import iso
from shared.aws import update_unless_condition_fails
from shared.erasure_redact import LiteralRedactor
from shared.retention import PLAN_STEPS_DECLINED_COUNTER

__all__ = ['READ_FIELDS', 'decline_if_erased']

#: The fields of a step row this module reads (beside plan_text.py's text fields).
READ_FIELDS: Final = ('status', 'pending_json')
#: The journal line of a declined step (no address, no argument).
EVENT_KIND: Final = 'step_declined'
EVENT_SUMMARY: Final = 'Step declined: its waiting write named a person whose data was erased'


def decline_if_erased(run: dict[str, Any], view: Any, agents: Any, plan: plans_store.PlanRef,
                      row: Mapping[str, Any], text: LiteralRedactor, started: Callable[[], None]) -> bool:
    """The step row declined when it waits on a write that holds the erased address (the module docstring); whether
    it was (False: not a waiting step, a write without the address, or one resolved or replaced meanwhile).
    ``view``: plan_text.py's deployment view of voc-agents (the step's update); ``agents``: the table itself (the
    journal's writer, plans_store.py ``append_event``, takes boto3's call shape)."""
    sort_key_value = str(row.get('sk') or '')
    if not sort_key_value.startswith(plans_store.STEP_SK_PREFIX):
        return False
    pending = row.get('pending_json')
    if row.get('status') != plans_store.STEP_NEEDS_APPROVAL or not isinstance(pending, str) or not _holds(text, pending):
        return False
    started()
    now = datetime.now(UTC)
    if not _declined(view, {'pk': str(row['pk']), 'sk': sort_key_value}, pending, now):
        return False
    step_id = sort_key_value.removeprefix(plans_store.STEP_SK_PREFIX)
    plans_store.append_event(agents, plan, EVENT_KIND, EVENT_SUMMARY, now=now, step_id=step_id)
    workspaces.count(run, PLAN_STEPS_DECLINED_COUNTER)
    return True


def _holds(text: LiteralRedactor, pending: str) -> bool:
    """Whether the waiting write holds the address: its JSON's values (a write's arguments, a retry's reason), or its
    text when it is not JSON."""
    decoded = plans_store.decode_json(pending)
    return text.holds(decoded) if decoded is not None else text.holds(pending)


def _declined(view: Any, key: dict[str, str], pending: str, now: datetime) -> bool:
    """The step failed with the erasure's reason and its waiting write removed, while it still waits on ``pending``;
    False when it no longer does (nothing written). Asks for nothing back."""
    stamp = iso(now)
    pending_names = {f'#{name}': name for name in plans_store.PENDING_FIELDS}
    names = {'#st': 'status', '#err': 'error', **pending_names}
    return update_unless_condition_fails(
        view, key,
        UpdateExpression=(f'SET #st = :failed, finished_at = :now, #err = :err, updated_at = :now '
                          f'REMOVE {", ".join(pending_names)}'),
        ConditionExpression='#st = :waiting AND #pending_json = :pending',
        ExpressionAttributeNames=names,
        ExpressionAttributeValues={':failed': plans_store.STEP_FAILED, ':now': stamp,
                                   ':err': plans_store.ERASED_DECLINED_ERROR,
                                   ':waiting': plans_store.STEP_NEEDS_APPROVAL, ':pending': pending})
