"""Plan mode: the ``voc-agents`` rows of an approved ``voc-plan/1`` plan (docs/assistant-plan-mode.md).

Shared by the agents API (``api/agents_handler.py``: approve a plan, read it, cancel it, resolve a
paused step) and the conductor (``agents/conductor/plan.py``: walk it), so both read and write the
same rows the same way.

Rows (``voc-agents``). Where a plan's rows are (8.00.00, review cdk-08 #2: ``PlanAt``): a plan approved in a workspace
is keyed in that workspace's layer, ``WS#{ws}#PLAN#{plan_id}`` (shared/ws_repo.py ``plan_pk``), listed on
``WS#{ws}#PLANS#{approver_sub}``; the deployment's plans, and those a workspace approved before 8.00.00 (their META
naming it), stay at ``PLAN#{plan_id}``, listed on ``PLANS#{approver_sub}``. A request reads the workspace's own key
first, then ``PLAN#{id}`` only while its META names that workspace (``find_plan``); new plans are always written to
their layer. Below, ``PLAN#{plan_id}`` is either key.

- plan   ``PLAN#{plan_id}`` / ``META``: the approved plan (``plan_json``, canonical), its
         ``fingerprint`` (sha256 of the canonical JSON), the approver (``approver_sub`` +
         ``approver_username``, never returned by a view), ``status``, ``conversation_id``,
         ``created_at``/``started_at``/``finished_at``, ``model_calls``, ``event_seq``, ``summary``.
         ``gsi1pk=PLANS#{approver_sub}``, ``gsi1sk={created_at}#{plan_id}`` on the existing
         ``gsi1-by-agents-listing`` index: the caller's plans, newest first (no new GSI). ``workspace_id``: the
         workspace its approval named; since 8.00.00 every route reads and acts on a plan only in that scope
         (``in_scope``: a request naming another workspace, or none, finds no plan), and the listing filters by it.
         ``test_run``: an e2e approval's run id (its request's ``voc-e2e/<run id>`` User-Agent token, shared/e2e_tag.py;
         never a body field), so the conductor's and every ``voc-plan-step`` line of the plan carry it (8.00.00); an
         operational log tag, never served by a view nor exported.
- step   ``PLAN#{plan_id}`` / ``STEP#{step_id}``: ``index`` (plan order), ``kind``, ``pack``,
         ``title``, ``after``, ``status``, ``outputs`` (name → text), ``error``, ``pending_json``
         (a write waiting for the approver) with its ``pending_fingerprint`` (the approve route is
         conditional on it: the approver approves exactly the write their card showed),
         ``approved_pending_json`` (the write the approver accepted), ``fingerprint`` (of the
         executed write), ``retry_offered`` (the step failed once and was offered its one retry:
         ``offer_retry``, a ``pending_json`` with ``retry: true``), timestamps.
- event  ``PLAN#{plan_id}`` / ``EVT#{seq:08d}``: the journal, like a run's ``RUN#…/EVT#…``.
- cap    ``PLANCAP#{approver_sub}`` / ``META``: ``active``, the approver's plans that hold a slot. Creating
         a plan adds 1 in the SAME transaction as its rows, on the condition ``active < MAX_ACTIVE_PLANS``
         (so concurrent approvals can never pass the cap); every terminal transition of a plan whose
         META has ``holds_slot`` subtracts 1 in the same transaction as that transition, while the row is there
         and counts one (8.00.00, G69: an erasure deletes the row, jobs/retention/person_walks.py, so a plan that
         ends afterwards gives its slot back to no row and ends all the same; a take on no row starts it at 1).
- hidden ``gsi1pk=PLANSHIDDEN#{approver_sub}`` (8.00.00, G69): a plan its approver or an admin took off the list
         (``hide_plan``) keeps a listing key of its own, off ``list_plans``' partition, so an erasure finds it.
- listed ``WS#{ws}#AGENT_REGISTRY`` / ``PLAN#{plan_id}`` (W6, 7.617.00): a plan approved in a workspace, put in its
         create's transaction, so that workspace's export and hard delete find it (``registry_row``); each checks
         the plan's META names that workspace before it reads or writes any of its rows (``in_workspace``).
- listed ``PLAN#deployment_registry`` / ``PLAN#{plan_id}`` (8.00.00, review retention-04 residual): a plan of the
         deployment (approved with no workspace), put in its create's transaction, so the deployment's erasure by email
         reaches every one of its plans, whoever approved it (``deployment_registry_row``; jobs/retention/
         plan_approvers.py). Plans approved before it are listed by voc-retention's layout backfill
         (``DEPLOYMENT_PLANS_BACKFILL_MARK``).

Every transition is a conditional write on the row's current status, so the API (cancel,
approve, decline) and the runtime (start, record, finish) can never write over each other.
Nothing here logs a subject, an e-mail, a goal or an argument: ids and counts only.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import secrets
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import BotoCoreError, ClientError

from shared import agents_store, deployment_freeze, methodology
from shared.agents_store import AGENTS_INDEX, META_SK, iso
from shared.aws import (
    CONDITION_FAILED,
    cancellation_codes,
    consistent_item,
    is_conditional_check_failure,
    update_unless_condition_fails,
)
from shared.dynamo_paging import iter_query
from shared.dynamo_values import plain
from shared.e2e_tag import TEST_RUN_KEY, carried_run_id
from shared.exceptions import ServiceError
from shared.logging import logger
from shared.memory_policy import redact_personal_data
from shared.plan_canonical import canonical_json
from shared.plan_env import ENV_FIELD
from shared.plan_schema import PLAN_LIMITS, PLAN_STATUSES, PLAN_STEP_STATUSES, is_plan_id
from shared.timestamps import parse_iso
from shared.ws_repo import (
    WORKSPACE_FIELD,
    agent_registry_pk,
    is_workspace_key,
    plan_pk,
    plans_listing_pk,
    scope_from_key,
    scope_from_message,
)

STEP_SK_PREFIX: Final = 'STEP#'
EVENT_SK_PREFIX: Final = 'EVT#'
CALLER_INDEX_PREFIX: Final = 'PLANS#'
#: (8.00.00, G69) A hidden plan's listing key's prefix (``hide_plan``): its approver's, off ``list_plans``' partition.
HIDDEN_INDEX_PREFIX: Final = 'PLANSHIDDEN#'
CAP_PREFIX: Final = 'PLANCAP#'
#: A plan's own partition key's prefix (``plan_key``).
PLAN_PK_PREFIX: Final = 'PLAN#'
#: A plan's sort key in its workspace's agents registry (``registry_row``): the same prefix.
REGISTRY_SK_PREFIX: Final = PLAN_PK_PREFIX
# Plans one user may have approved and not yet finished at once (a 409 beyond that).
MAX_ACTIVE_PLANS: Final = 3

PLAN_APPROVED: Final = 'approved'
PLAN_RUNNING: Final = 'running'
PLAN_COMPLETED: Final = 'completed'
PLAN_COMPLETED_WITH_ERRORS: Final = 'completed_with_errors'
PLAN_FAILED: Final = 'failed'
PLAN_CANCELLED: Final = 'cancelled'
PLAN_EXPIRED: Final = 'expired'
ACTIVE_PLAN_STATUSES: Final = (PLAN_APPROVED, PLAN_RUNNING)
TERMINAL_PLAN_STATUSES: Final = (PLAN_COMPLETED, PLAN_COMPLETED_WITH_ERRORS, PLAN_FAILED, PLAN_CANCELLED,
                                 PLAN_EXPIRED)

STEP_PENDING: Final = 'pending'
STEP_RUNNING: Final = 'running'
STEP_WAITING: Final = 'waiting'
STEP_DONE: Final = 'done'
STEP_FAILED: Final = 'failed'
STEP_SKIPPED: Final = 'skipped'
STEP_NEEDS_APPROVAL: Final = 'needs_approval'
STEP_CANCELLED: Final = 'cancelled'
OPEN_STEP_STATUSES: Final = (STEP_PENDING, STEP_WAITING, STEP_NEEDS_APPROVAL)
FINISHED_STEP_STATUSES: Final = (STEP_DONE, STEP_FAILED, STEP_SKIPPED, STEP_CANCELLED)

# An approved plan that has not started by then never will (PLAN_LIMITS.startTtlHours).
START_TTL: Final = timedelta(hours=PLAN_LIMITS['startTtlHours'])
# A stored output feeds later steps (a think step's text may fill a {{free}} field); a view shows less.
MAX_STORED_OUTPUT_CHARS: Final = 8000
MAX_VIEW_OUTPUT_CHARS: Final = 500
MAX_ERROR_CHARS: Final = 500
MAX_SUMMARY_CHARS: Final = 2000
MAX_EVENT_SUMMARY_CHARS: Final = 500
DEFAULT_LIST_LIMIT: Final = 20
MAX_LIST_LIMIT: Final = 50

DECLINED_ERROR: Final = 'Declined by the approver.'
RETRY_DECLINED: Final = 'The retry was declined.'
#: (8.00.00, retention-04 #2) A waiting write that named a person an erasure reached, declined by the erasure
#: (jobs/retention/plan_steps.py), never rewritten: an approval is for the exact write.
ERASED_DECLINED_ERROR: Final = 'Declined: the waiting write named a person whose data was erased.'
STEP_CHANGED_ERROR: Final = 'This step changed; review it again'
# The paused write's attributes, removed together once it is resolved.
PENDING_FIELDS: Final = ('pending_json', 'pending_fingerprint', 'pending_since')
CANCELLED_ERROR: Final = 'The plan was cancelled.'


@dataclass(frozen=True)
class Approver:
    """The signed-in user who approved the plan; the plan runs as them (``voc:acting_subject``)."""

    sub: str
    username: str


def _check_statuses() -> None:
    """The statuses named here are exactly the contract's (``plan_contract.json``)."""
    plan = {*ACTIVE_PLAN_STATUSES, *TERMINAL_PLAN_STATUSES}
    steps = {STEP_RUNNING, *OPEN_STEP_STATUSES, *FINISHED_STEP_STATUSES}
    if not plan <= set(PLAN_STATUSES) or steps != set(PLAN_STEP_STATUSES):
        raise RuntimeError('plans_store statuses disagree with plan_contract.json')


_check_statuses()


# --------------------------------------------------------------------------
# Ids, keys, fingerprint.
# --------------------------------------------------------------------------

def new_plan_id() -> str:
    """``pl_<12 hex>`` (``plan_schema.is_plan_id``); never an agent id (``ag_…``)."""
    return f'pl_{secrets.token_hex(6)}'


@dataclass(frozen=True)
class PlanAt:
    """(8.00.00, review cdk-08 #2) Where a plan's rows are: its id and the workspace whose layer keys them
    (``keyed_in``: ``WS#{ws}#PLAN#{id}``, ws_repo.py ``plan_pk``), or None for ``PLAN#{id}``: the deployment's plans
    and those a workspace approved before 8.00.00 (their META names it). Every function of this module that takes a
    plan takes one of these, or a plan id alone, which is ``PLAN#{id}``."""

    plan_id: str
    keyed_in: str | None = None

    @property
    def pk(self) -> str:
        if self.keyed_in is None:
            return f'{PLAN_PK_PREFIX}{self.plan_id}'
        return plan_pk(scope_from_message({WORKSPACE_FIELD: self.keyed_in}), self.plan_id)


#: A plan as this module's functions take it: where its rows are, or its id alone (``PLAN#{id}``).
PlanRef = str | PlanAt


def at(plan: PlanRef) -> PlanAt:
    """``plan`` as a ``PlanAt``: a plan id alone is ``PLAN#{id}``."""
    return plan if isinstance(plan, PlanAt) else PlanAt(plan)


def at_of(meta: Mapping[str, Any]) -> PlanAt:
    """Where the plan of a stored row (its META, a step, an event) is: its own partition key read back."""
    partition, plan_id = str(meta.get('pk') or ''), str(meta.get('plan_id') or '')
    return PlanAt(plan_id, scope_from_key(partition).ws) if is_workspace_key(partition) else PlanAt(plan_id)


def plan_key(plan: PlanRef) -> dict[str, str]:
    return {'pk': at(plan).pk, 'sk': META_SK}


def step_key(plan: PlanRef, step_id: str) -> dict[str, str]:
    return {'pk': at(plan).pk, 'sk': f'{STEP_SK_PREFIX}{step_id}'}


def cap_key(sub: str) -> dict[str, str]:
    return {'pk': f'{CAP_PREFIX}{sub}', 'sk': META_SK}


def plan_fingerprint(plan: Mapping[str, Any]) -> str:
    """sha256 hex of the plan's canonical JSON: what the approver approved, byte for byte."""
    return hashlib.sha256(canonical_json(plan).encode('utf-8')).hexdigest()


def _service_error(what: str, exc: Exception) -> ServiceError:
    logger.exception(f'Plans store: {what} failed', extra={'error_type': type(exc).__name__})  # noqa: LOG004 — only called from an except handler, which supplies the traceback
    return ServiceError(f'Could not {what}. Please retry.')


def clip(value: object, limit: int) -> str:
    text = value if isinstance(value, str) else str(value)
    return text[:limit]


# --------------------------------------------------------------------------
# Create and read.
# --------------------------------------------------------------------------

def _step_row(plan: PlanAt, index: int, step: Mapping[str, Any]) -> dict[str, Any]:
    return {
        **step_key(plan, step['id']), 'plan_id': plan.plan_id, 'step_id': step['id'], 'index': index,
        'kind': step['kind'], 'pack': step['pack'], 'title': step['title'],
        'after': list(step.get('after') or []), 'status': STEP_PENDING, 'outputs': {},
    }


class PlanCapReached(Exception):
    """The approver already has MAX_ACTIVE_PLANS plans that have not finished."""


def _take_slot(table: Any, sub: str, stamp: str) -> dict:
    """The transaction item that takes one of the approver's MAX_ACTIVE_PLANS slots (or cancels it all)."""
    return {'Update': {
        'TableName': table.name, 'Key': cap_key(sub),
        'UpdateExpression': 'ADD #active :one SET #updated = :now',
        'ConditionExpression': 'attribute_not_exists(#active) OR #active < :max',
        'ExpressionAttributeNames': {'#active': 'active', '#updated': 'updated_at'},
        'ExpressionAttributeValues': {':one': 1, ':max': MAX_ACTIVE_PLANS, ':now': stamp},
    }}


def _cap_refused(exc: ClientError) -> bool:
    """The create transaction was cancelled by its first item, the slot condition."""
    return cancellation_codes(exc)[:1] == [CONDITION_FAILED]


def registry_row(approval_workspace: str, plan_id: str, stamp: str) -> dict[str, Any]:
    """The plan's row in its workspace's agents registry (W6, 7.617.00: ``WS#{ws}#AGENT_REGISTRY`` /
    ``PLAN#{plan_id}``), put create-only with its plan, so the workspace's export and hard delete find its plans."""
    scope = scope_from_message({WORKSPACE_FIELD: approval_workspace})
    return {'pk': agent_registry_pk(scope), 'sk': f'{REGISTRY_SK_PREFIX}{plan_id}', 'plan_id': plan_id,
            'created_at': stamp}


#: (8.00.00) The deployment's plans registry, in the plans' own key space (``PLAN#``, no plan id's shape, no ``META``),
#: so the roles that read plans read it.
DEPLOYMENT_REGISTRY_PK: Final = f'{PLAN_PK_PREFIX}deployment_registry'


def deployment_registry_key(plan_id: str) -> dict[str, str]:
    """The key of the plan's row in the deployment's plans registry (``DEPLOYMENT_REGISTRY_PK`` / ``PLAN#{plan_id}``)."""
    return {'pk': DEPLOYMENT_REGISTRY_PK, 'sk': f'{REGISTRY_SK_PREFIX}{plan_id}'}


def deployment_registry_row(plan_id: str, stamp: str) -> dict[str, Any]:
    """The plan's row in the deployment's plans registry (``deployment_registry_key``), put create-only with its plan,
    so the deployment's erasure by email reaches it whoever approved it."""
    return {**deployment_registry_key(plan_id), 'plan_id': plan_id, 'created_at': stamp}


def in_workspace(meta: Mapping[str, Any] | None, ws: str) -> bool:
    """Whether a plan's ``META`` names workspace ``ws`` (W6): the one check the workspace's export and hard delete make
    before reading or writing any row of a plan its registry lists (``PLAN#*`` is every workspace's and the
    deployment's), so a row naming another workspace's plan, or one naming none, leaves that plan whole and unread."""
    return meta is not None and bool(ws) and meta.get('workspace_id') == ws


#: (W6b) The mark the plans' registry backfill writes at its end: since 8.00.00 (G113) voc-retention's own step
#: (lambda/jobs/retention/layout_backfills.py; scripts/workspaces/plans_registry_backfill.py stays a manual fallback),
#: and VocCoreStack's creation on a deployment born on workspaces (custom_resources/born_mark.py: it has no older
#: plan, its mark carries ``born``). Until it exists, plans approved in a workspace before 7.617.00 may be in no
#: registry, and the workspace's export and hard delete refuse (``PlansBackfillPending``). In the plans' own key space
#: (``PLAN#``, no plan id's shape, and no ``META``), so the roles that read plans read it.
BACKFILL_MARK: Final = {'pk': f'{PLAN_PK_PREFIX}registry_backfill', 'sk': 'MARK'}
#: (8.00.00, G113) The mark of the counters' ``ws_counter`` backfill (voc-retention, layout_backfills.py): every
#: workspace counter row written before 7.616.00 carries ``ws_counter``, so a workspace's hard delete finds each of its
#: counters through ``gsi2-by-workspace-counter``. Beside the plans' mark, in the plans' key space, because the
#: hard delete's role reads voc-aggregates only on a workspace's own keys and reads ``PLAN#*`` here already.
COUNTERS_BACKFILL_MARK: Final = {'pk': BACKFILL_MARK['pk'], 'sk': 'WS_COUNTER'}
#: (8.00.00, review cdk-01) The mark of the deployment counters' ``ws_counter`` backfill (voc-retention,
#: layout_backfills.py, step ``deployment_counters``): every deployment counter row written before 8.00.00 carries
#: ``COUNTERS``, so the aggregates rebuild lists the deployment's counters on ``gsi2-by-workspace-counter`` instead of
#: a Scan of voc-aggregates. Beside the other marks, where the rebuild's role reads it (one GetItem).
DEPLOYMENT_COUNTERS_BACKFILL_MARK: Final = {'pk': BACKFILL_MARK['pk'], 'sk': 'DEPLOYMENT_COUNTERS'}
#: (8.00.00, review retention-04 residual) The mark of the deployment plans' registry backfill (voc-retention,
#: layout_backfills.py, step ``deployment_plans``): every deployment plan approved before the deployment's registry
#: (``DEPLOYMENT_REGISTRY_PK``) is listed in it. Until it exists, the deployment's erasure by email may miss a
#: deployment plan someone else approved before then (docs/source-policies.md).
DEPLOYMENT_PLANS_BACKFILL_MARK: Final = {'pk': BACKFILL_MARK['pk'], 'sk': 'DEPLOYMENT_PLANS'}
#: The attribute a born deployment's mark carries (custom_resources/born_mark.py).
BORN_FIELD: Final = 'born'


class PlansBackfillPending(RuntimeError):
    """(8.00.00, G113) The plans backfill has not written its mark: a workspace's export and hard delete stop here,
    by this name, instead of leaving out a plan no registry lists yet (voc-retention writes the mark within a day or
    two of the upgrade; then export again, or resume the delete)."""


class CountersBackfillPending(RuntimeError):
    """(8.00.00, G113) The counters' ``ws_counter`` backfill has not written its mark: a workspace's hard delete stops
    here, by this name, instead of keeping a counter written before 7.616.00 (resume it once the mark is written)."""


def backfill_done(table: Any) -> bool:
    """Whether the plans' registry backfill has run to its end on this deployment (``BACKFILL_MARK``)."""
    return _get(table, BACKFILL_MARK, 'read the plans backfill mark') is not None


def counters_backfill_done(table: Any) -> bool:
    """Whether the counters' ``ws_counter`` backfill has run to its end (``COUNTERS_BACKFILL_MARK``), or the deployment
    was born on workspaces (the plans' mark with ``born``: created on 8.00.00 or later, it holds no counter row written
    before 7.616.00)."""
    return _marked_or_born(table, COUNTERS_BACKFILL_MARK, 'read the counters backfill mark')


def _marked_or_born(table: Any, mark: Mapping[str, str], what: str) -> bool:
    """Whether ``mark`` is written, or the plans' mark says the deployment was born on workspaces (``born``)."""
    if _get(table, mark, what) is not None:
        return True
    plans_mark = _get(table, BACKFILL_MARK, 'read the plans backfill mark')
    return plans_mark is not None and plans_mark.get(BORN_FIELD) is True


class DeploymentCountersBackfillPending(RuntimeError):
    """(8.00.00, review cdk-01) The deployment counters' ``ws_counter`` backfill has not written its mark: a rebuild of
    the deployment's counters stops here, by this name, instead of leaving a row written before 8.00.00 unzeroed
    (voc-retention writes the mark within a day or two of the upgrade; then start the rebuild again)."""


def deployment_counters_backfill_done(table: Any) -> bool:
    """Whether the deployment counters' backfill has run to its end (``DEPLOYMENT_COUNTERS_BACKFILL_MARK``), or the
    deployment was born on workspaces (the plans' mark with ``born``: created on 8.00.00 or later, every deployment
    counter row it holds was written with ``COUNTERS``)."""
    return _marked_or_born(table, DEPLOYMENT_COUNTERS_BACKFILL_MARK, 'read the deployment counters backfill mark')


def workspace_plan(table: Any, ws: str, plan_id: object) -> dict | None:
    """The ``META`` of the plan a registry row of workspace ``ws`` names, read strongly consistent, only when it names
    ``ws`` (``in_workspace``), else None: a malformed id is never read. The export and the hard delete call this
    before any other read or write of the plan's rows. (8.00.00, review cdk-08 #2) Both of a workspace plan's
    locations: its own layer's key first (``WS#{ws}#PLAN#{id}``), then, for a plan approved there before 8.00.00,
    ``PLAN#{id}``; the META read back names where its rows are (``at_of``)."""
    if not is_plan_id(plan_id) or not ws:
        return None
    return find_plan(table, str(plan_id), ws)


def find_plan(table: Any, plan_id: str, approval_workspace: str | None) -> dict | None:
    """(8.00.00, review cdk-08 #2) The ``META`` of the plan ``plan_id`` in the request's scope (``in_scope``), or None:
    in a workspace its layer's key (``WS#{ws}#PLAN#{id}``), else ``PLAN#{id}`` only when its META names that workspace
    (a plan approved there before 8.00.00); the deployment's at ``PLAN#{id}``, naming no workspace. A plan of another
    workspace is at neither of a request's keys, or names that other workspace: no plan here."""
    if approval_workspace:
        keyed = get_meta(table, PlanAt(plan_id, approval_workspace))
        if in_scope(keyed, approval_workspace):
            return keyed
    legacy = get_meta(table, plan_id)
    return legacy if in_scope(legacy, approval_workspace) else None


def listing_pk(keyed_in: str | None, prefix: str, sub: str) -> str:
    """An approver's listing partition (``CALLER_INDEX_PREFIX``) or hidden listing (``HIDDEN_INDEX_PREFIX``) where a
    plan's rows are keyed (``PlanAt.keyed_in``): ``PLANS#{sub}`` beside ``PLAN#{id}``, ``WS#{ws}#PLANS#{sub}`` in a
    workspace's layer."""
    if keyed_in is None:
        return f'{prefix}{sub}'
    return plans_listing_pk(scope_from_message({WORKSPACE_FIELD: keyed_in}), prefix.removesuffix('#'), sub)


def create_plan(table: Any, plan: Mapping[str, Any], *, approver: Approver, conversation_id: str | None,
                now: datetime, approval_workspace: str | None = None, test_run: str | None = None,
                env: Mapping[str, Any] | None = None) -> dict:
    """Store an approved plan and its steps in one transaction that also takes one of the approver's
    slots; the META row. PlanCapReached when MAX_ACTIVE_PLANS of theirs are still active. ``approval_workspace``:
    the id of the workspace the approval named (``workspace_id`` on META), which every step names to the domain
    Lambdas. An id, not a store's scope (renamed from ``workspace`` in 7.102.00, so the scope guards never read it as
    one; not ``workspace_id``, a keyword test_ws_raw_access.py keeps out of the request-facing modules).
    ``test_run``: the approval request's e2e run id (shared/e2e_tag.py ``e2e_run_id``), kept only when it is one.
    ``env``: the page context the approval sent (shared/plan_env.py ``validated_env``: window, language, date basis),
    kept as ``env`` for the conductor to hand each step (8.00.00)."""
    plan_id, stamp = new_plan_id(), iso(now)
    # (8.00.00, review cdk-08 #2) A workspace's plan is keyed in its layer, listed on its own listing there.
    where = PlanAt(plan_id, approval_workspace or None)
    meta: dict[str, Any] = {
        **plan_key(where), 'plan_id': plan_id, 'status': PLAN_APPROVED, 'goal': plan['goal'],
        'plan_json': canonical_json(plan), 'fingerprint': plan_fingerprint(plan),
        'approver_sub': approver.sub, 'approver_username': approver.username,
        'created_at': stamp, 'updated_at': stamp, 'model_calls': 0, 'event_seq': 0,
        'step_count': len(plan['steps']), 'holds_slot': True,
        'gsi1pk': listing_pk(where.keyed_in, CALLER_INDEX_PREFIX, approver.sub), 'gsi1sk': f'{stamp}#{plan_id}',
    }
    if conversation_id:
        meta['conversation_id'] = conversation_id
    if env:
        meta[ENV_FIELD] = dict(env)
    if approval_workspace:
        meta['workspace_id'] = approval_workspace
    run_id = carried_run_id(test_run)
    if run_id is not None:
        meta[TEST_RUN_KEY] = run_id
    rows = [meta, *(_step_row(where, index, step) for index, step in enumerate(plan['steps']))]
    rows.append(registry_row(approval_workspace, plan_id, stamp) if approval_workspace
                else deployment_registry_row(plan_id, stamp))
    try:
        table.meta.client.transact_write_items(TransactItems=[_take_slot(table, approver.sub, stamp), *(
            {'Put': {'TableName': table.name, 'Item': row, 'ConditionExpression': 'attribute_not_exists(pk)'}}
            for row in rows
        )])
    except ClientError as exc:
        if _cap_refused(exc):
            raise PlanCapReached(f'You already have {MAX_ACTIVE_PLANS} plans running; '
                                 'wait for one to finish or cancel it') from exc
        raise _service_error('store the plan', exc) from exc
    except BotoCoreError as exc:
        raise _service_error('store the plan', exc) from exc
    return meta


def _get(table: Any, key: Mapping[str, str], what: str) -> dict | None:
    try:
        item = consistent_item(table, key)
    except (ClientError, BotoCoreError) as exc:
        raise _service_error(what, exc) from exc
    return None if item is None else plain(item)


def get_meta(table: Any, plan: PlanRef) -> dict | None:
    return _get(table, plan_key(plan), 'read the plan')


def get_step(table: Any, plan: PlanRef, step_id: str) -> dict | None:
    return _get(table, step_key(plan, step_id), 'read the plan step')


def get_steps(table: Any, plan: PlanRef) -> list[dict]:
    """Every step row of the plan, in plan order."""
    kwargs: dict[str, Any] = {
        'KeyConditionExpression': Key('pk').eq(at(plan).pk) & Key('sk').begins_with(STEP_SK_PREFIX),
        'ConsistentRead': True,
    }
    try:
        items = [plain(item) for item in iter_query(table, kwargs)]
    except (ClientError, BotoCoreError) as exc:
        raise _service_error('read the plan steps', exc) from exc
    return sorted(items, key=lambda row: int(row.get('index') or 0))


def stored_plan(meta: Mapping[str, Any]) -> dict[str, Any]:
    """The approved ``voc-plan/1`` document."""
    value = json.loads(str(meta.get('plan_json') or '{}'))
    return value if isinstance(value, dict) else {}


def plan_steps_by_id(meta: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {step['id']: step for step in stored_plan(meta).get('steps') or [] if isinstance(step, dict)}


#: How many index pages one listing reads at most (``list_plans``): each of ``MAX_LIST_LIMIT`` rows, the caller's plans
#: of every scope, so a person with many plans elsewhere still gets a bounded read (at most 500 rows).
MAX_LIST_PAGES: Final = 10


def in_scope(meta: Mapping[str, Any] | None, approval_workspace: str | None) -> bool:
    """Whether a plan's ``META`` is of the request's scope (8.00.00): the workspace its approval named
    (``workspace_id``), or the deployment's (no ``workspace_id``) for a request naming none. A plan of another
    workspace, or of the deployment seen from a workspace, is no plan here."""
    if meta is None:
        return False
    return meta.get('workspace_id') == approval_workspace if approval_workspace else 'workspace_id' not in meta


def _scope_filter(approval_workspace: str | None) -> Any:
    return (Attr('workspace_id').eq(approval_workspace) if approval_workspace
            else Attr('workspace_id').not_exists())


def list_plans(table: Any, sub: str, *, limit: int, approval_workspace: str | None = None) -> list[dict]:
    """The caller's newest plans (META rows) of one scope: those approved in ``approval_workspace``, or (None) the
    deployment's. (8.00.00, review cdk-08 #2) A workspace's are on its own listing (``WS#{ws}#PLANS#{sub}``), and those
    it approved before 8.00.00 on the person's listing beside ``PLAN#`` (``PLANS#{sub}``, which holds a person's
    plans of every scope then, so the scope is a filter), both read, merged newest first; each read page by page until
    ``limit`` plans or ``MAX_LIST_PAGES`` pages."""
    listings = [(f'{CALLER_INDEX_PREFIX}{sub}', _scope_filter(approval_workspace))]
    if approval_workspace:
        listings.insert(0, (listing_pk(approval_workspace, CALLER_INDEX_PREFIX, sub),
                            _scope_filter(approval_workspace)))
    try:
        found = [row for partition, scoped in listings for row in _listing(table, partition, scoped, limit)]
    except (ClientError, BotoCoreError) as exc:
        raise _service_error('list your plans', exc) from exc
    return sorted(found, key=lambda row: str(row.get('gsi1sk') or ''), reverse=True)[:limit]


def _listing(table: Any, partition: str, scoped: Any, limit: int) -> list[dict]:
    """One listing partition's newest META rows of the scope, at most ``limit`` and ``MAX_LIST_PAGES`` pages."""
    request = {'IndexName': AGENTS_INDEX, 'KeyConditionExpression': Key('gsi1pk').eq(partition),
               'FilterExpression': scoped, 'ScanIndexForward': False, 'Limit': MAX_LIST_LIMIT}
    return [plain(item) for item in iter_query(table, request, max_items=limit, max_pages=MAX_LIST_PAGES)]


# --------------------------------------------------------------------------
# Conditional transitions.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Change:
    """One conditional update: SET ``sets``, REMOVE ``remove``, ADD ``add`` — while status ∈ ``when``,
    every ``match`` attribute equals its value and no ``absent`` attribute exists."""

    sets: Mapping[str, Any]
    when: Iterable[str]
    remove: Iterable[str] = ()
    add: Mapping[str, int] | None = None
    match: Mapping[str, Any] | None = None
    absent: Iterable[str] = ()


def _expression(change: Change) -> tuple[str, dict[str, str], dict[str, Any]]:
    names: dict[str, str] = {'#st': 'status'}
    values: dict[str, Any] = {}
    parts: list[str] = []
    for index, (name, value) in enumerate(change.sets.items()):
        names[f'#s{index}'] = name
        values[f':s{index}'] = value
        parts.append(f'#s{index} = :s{index}')
    update = f'SET {", ".join(parts)}' if parts else ''
    removed = [f'#r{index}' for index, _ in enumerate(change.remove)]
    names.update({f'#r{index}': name for index, name in enumerate(change.remove)})
    if removed:
        update += f' REMOVE {", ".join(removed)}'
    added = []
    for index, (name, amount) in enumerate((change.add or {}).items()):
        names[f'#a{index}'] = name
        values[f':a{index}'] = amount
        added.append(f'#a{index} :a{index}')
    if added:
        update += f' ADD {", ".join(added)}'
    return update.strip(), names, values


def _conditional(change: Change) -> tuple[str, str, dict[str, str], dict[str, Any]]:
    """(update, condition, names, values) of one Change."""
    update, names, values = _expression(change)
    allowed = list(change.when)
    values.update({f':w{index}': status for index, status in enumerate(allowed)})
    condition = f'attribute_exists(pk) AND #st IN ({", ".join(f":w{index}" for index in range(len(allowed)))})'
    for index, (name, value) in enumerate((change.match or {}).items()):
        names[f'#m{index}'] = name
        values[f':m{index}'] = value
        condition += f' AND #m{index} = :m{index}'
    for index, name in enumerate(change.absent):
        names[f'#x{index}'] = name
        condition += f' AND attribute_not_exists(#x{index})'
    return update, condition, names, values


def _apply(table: Any, key: Mapping[str, str], change: Change) -> dict | None:
    """The updated row, or None when the row is missing or not in an allowed status."""
    update, condition, names, values = _conditional(change)
    try:
        return plain(table.update_item(
            Key=dict(key), UpdateExpression=update, ConditionExpression=condition,
            ExpressionAttributeNames=names, ExpressionAttributeValues=values, ReturnValues='ALL_NEW',
        )['Attributes'])
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return None
        raise _service_error('update the plan', exc) from exc
    except BotoCoreError as exc:
        raise _service_error('update the plan', exc) from exc


def update_meta(table: Any, plan: PlanRef, change: Change, *, now: datetime) -> dict | None:
    return _apply(table, plan_key(plan), dataclasses.replace(change, sets={**change.sets, 'updated_at': iso(now)}))


def update_step(table: Any, plan: PlanRef, step_id: str, change: Change, *, now: datetime) -> dict | None:
    return _apply(table, step_key(plan, step_id),
                  dataclasses.replace(change, sets={**change.sets, 'updated_at': iso(now)}))


def finish_step(table: Any, plan: PlanRef, step_id: str, status: str, *, now: datetime, when: Iterable[str],
                error: str | None = None, outputs: Mapping[str, str] | None = None) -> dict | None:
    """Move a step to a finished status (done / failed / skipped / cancelled)."""
    sets: dict[str, Any] = {'status': status, 'finished_at': iso(now)}
    if error:
        sets['error'] = clip(error, MAX_ERROR_CHARS)
    if outputs is not None:
        sets['outputs'] = dict(outputs)
    return update_step(table, plan, step_id, Change(sets, when, remove=PENDING_FIELDS), now=now)


def _release_slot(table: Any, sub: str, stamp: str) -> dict:
    """The transaction item that gives one slot back, only while the cap row is there and counts one (8.00.00, G69:
    an erasure deletes the row; an ``ADD`` on no row would make one at -1, a slot for good)."""
    return {'Update': {
        'TableName': table.name, 'Key': cap_key(sub), 'UpdateExpression': 'ADD #active :minus SET #updated = :now',
        'ConditionExpression': 'attribute_exists(#active) AND #active > :zero',
        'ExpressionAttributeNames': {'#active': 'active', '#updated': 'updated_at'},
        'ExpressionAttributeValues': {':minus': -1, ':now': stamp, ':zero': 0},
    }}


def _end_plan(table: Any, plan: PlanRef, sets: Mapping[str, Any], when: Iterable[str], *, now: datetime) -> dict | None:
    """Move an active plan to a terminal status and, in the same transaction, give back its slot.

    The META update is conditional on the status, so of two concurrent finishers exactly one
    succeeds and the slot is returned once. None when the plan was not in ``when``.
    """
    meta = get_meta(table, plan)
    allowed = tuple(when)
    if meta is None or meta.get('status') not in allowed:
        return None
    change = Change({**sets, 'updated_at': iso(now)}, allowed, remove=('holds_slot',))
    if not meta.get('holds_slot') or not meta.get('approver_sub'):
        return _apply(table, plan_key(plan), change)
    return _end_with_slot(table, plan, change, str(meta['approver_sub']), now)


#: How many times a plan's end and its slot's release are sent when a concurrent write to the approver's cap row (an
#: approval taking a slot at the same moment) cancels the transaction (``TransactionConflict``) or it is throttled.
END_ATTEMPTS: Final = 3


def _end_with_slot(table: Any, plan: PlanRef, change: Change, approver: str, now: datetime) -> dict | None:
    """The plan's end and its slot's release, one transaction. None when its META's status condition failed (another
    finisher ended it); the META alone when only the slot's condition failed (8.00.00, G69: no cap row counts it, an
    erasure deleted the row). Any other cancellation (a conflict on the cap row, a throttle) is sent again, up to
    ``END_ATTEMPTS`` times, then a ServiceError: never a plan left ``running`` holding its slot (8.00.00 review)."""
    update, condition, names, values = _conditional(change)
    for attempt in range(1, END_ATTEMPTS + 1):
        try:
            table.meta.client.transact_write_items(TransactItems=[
                {'Update': {'TableName': table.name, 'Key': plan_key(plan), 'UpdateExpression': update,
                            'ConditionExpression': condition, 'ExpressionAttributeNames': names,
                            'ExpressionAttributeValues': values}},
                _release_slot(table, approver, iso(now)),
            ])
        except ClientError as exc:
            if exc.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
                raise _service_error('finish the plan', exc) from exc
            codes = cancellation_codes(exc)
            if codes[:1] == [CONDITION_FAILED]:
                return None
            if codes[1:2] == [CONDITION_FAILED]:
                return _apply(table, plan_key(plan), change)
            if attempt == END_ATTEMPTS:
                raise _service_error('finish the plan', exc) from exc
            logger.info('Plans store: the end met a concurrent write; sending it again', extra={'reasons': codes})
        except BotoCoreError as exc:
            raise _service_error('finish the plan', exc) from exc
        else:
            return get_meta(table, plan)
    return None


def finish_plan(table: Any, plan: PlanRef, status: str, *, now: datetime, summary: str) -> dict | None:
    """Move an active plan to a terminal status (its slot given back); None when it already was terminal."""
    return _end_plan(table, plan, {'status': status, 'finished_at': iso(now),
                                      'summary': clip(summary, MAX_SUMMARY_CHARS)}, ACTIVE_PLAN_STATUSES, now=now)



def close_open_steps(table: Any, plan: PlanRef, *, now: datetime, status: str = STEP_CANCELLED,
                     error: str = CANCELLED_ERROR) -> None:
    """Every pending / waiting / paused step → ``status`` (a running step is left to finish)."""
    for step in get_steps(table, plan):
        if step.get('status') in OPEN_STEP_STATUSES:
            finish_step(table, plan, str(step['step_id']), status, now=now, when=OPEN_STEP_STATUSES, error=error)


def cancel_plan(table: Any, plan: PlanRef, *, now: datetime) -> dict | None:
    """Cancel an active plan: no new step starts; a running write finishes. None when already terminal."""
    meta = finish_plan(table, plan, PLAN_CANCELLED, now=now, summary=CANCELLED_ERROR)
    if meta is not None:
        close_open_steps(table, plan, now=now)
    return meta


def hide_plan(table: Any, plan: PlanRef, *, hidden_by: str, now: datetime) -> dict | None:
    """Take a FINISHED plan off its approver's list (the "Delete" on the Agents page).

    Never a delete: the META, steps and journal are kept (``hidden_at``/``hidden_by``
    record who removed it, and a direct read by id still answers). Leaving the caller
    index is what removes it from ``list_plans``. A finished plan already gave its
    slot back, so the cap is untouched. Idempotent: a second call keeps the first
    ``hidden_at``/``hidden_by``. None while the plan is active (or missing).
    """
    meta = get_meta(table, plan)
    if meta is not None and meta.get('hidden_at'):
        return meta  # only a finished plan is ever hidden
    approver = (meta or {}).get('approver_sub')
    if isinstance(approver, str) and approver:
        # (8.00.00, G69) Off its approver's list, onto their hidden listing: an erasure of the approver finds it.
        return update_meta(table, plan, Change(
            {'hidden_at': iso(now), 'hidden_by': hidden_by,
             'gsi1pk': listing_pk(at(plan).keyed_in, HIDDEN_INDEX_PREFIX, approver)},
            TERMINAL_PLAN_STATUSES, match={'approver_sub': approver}), now=now)
    return update_meta(table, plan, Change(
        {'hidden_at': iso(now), 'hidden_by': hidden_by}, TERMINAL_PLAN_STATUSES, remove=('gsi1pk', 'gsi1sk'),
    ), now=now)


# ── An erasure's writes (8.00.00, G68 and G69: jobs/retention/plan_approvers.py) ──────────────────────────────────

def erase_approver(table: Any, plan: PlanRef, sub: str) -> bool:
    """The plan's approver and listing key REMOVEd while ``approver_sub`` is ``sub``; False when it no longer is."""
    return update_unless_condition_fails(
        table, Key=plan_key(plan), UpdateExpression='REMOVE #sub, #username, #listed',
        ConditionExpression='#sub = :sub',
        ExpressionAttributeNames={'#sub': 'approver_sub', '#username': 'approver_username', '#listed': 'gsi1pk'},
        ExpressionAttributeValues={':sub': sub})


def erase_hider(table: Any, plan: PlanRef, sub: str) -> bool:
    """The plan's ``hidden_by`` REMOVEd while it is ``sub``; False when it no longer is."""
    return update_unless_condition_fails(
        table, Key=plan_key(plan), UpdateExpression='REMOVE #by', ConditionExpression='#by = :sub',
        ExpressionAttributeNames={'#by': 'hidden_by'}, ExpressionAttributeValues={':sub': sub})


def has_cap(table: Any, sub: str) -> bool:
    """Whether ``sub``'s cap row is there (its key alone read, strongly consistent)."""
    return bool(table.get_item(Key=cap_key(sub), ConsistentRead=True, ProjectionExpression='#pk',
                               ExpressionAttributeNames={'#pk': 'pk'}).get('Item'))


def delete_cap(table: Any, sub: str) -> None:
    """``sub``'s cap row deleted (an erasure's, after its tombstone): a later approval starts at one
    (``_take_slot``), and a plan that ends meanwhile gives its slot back to no row (``_release_slot``)."""
    table.delete_item(Key=cap_key(sub))


def stale(meta: Mapping[str, Any], *, now: datetime) -> bool:
    """Whether ``meta`` is an approved plan that has not started within START_TTL (never startable from then on)."""
    created = parse_iso(meta.get('created_at'))
    return meta.get('status') == PLAN_APPROVED and created is not None and now - created >= START_TTL


def expire_if_stale(table: Any, meta: dict, *, now: datetime, while_reading: bool = False) -> dict:
    """An approved plan that has not started within START_TTL is ``expired`` (written once, conditionally). The
    API's reads make this write too (GET /agents/plans and /agents/plans/<id>, ``while_reading``): under M3's freeze,
    which holds the deployment's ``PLAN#`` rows, they show the plan as it is and leave its expiry for later
    (shared/deployment_freeze.py ``read_may_write``). The conductor's call (agents/conductor/plan_decide.py ``_start``)
    always expires it, its role reading no freeze row, and refuses a stale plan whatever this wrote (``stale``). That
    is safe under the freeze because no stale approved plan exists under it: M1's quiescence counts any approved or
    running plan as busy (scripts/workspaces/migration_quiet.py ``PLAN_LIVE``) and is checked again under the freeze,
    and a plan's writes are refused while it stands whatever the header says, so no plan is approved meanwhile."""
    if not stale(meta, now=now):
        return meta
    # shared: a plan's rows are kept where they are after the move (shared/deployment_freeze_routes.py)
    if while_reading and not deployment_freeze.read_may_write(None, shared=True):
        return meta
    where = at_of(meta)
    expired = _end_plan(table, where, {
        'status': PLAN_EXPIRED, 'finished_at': iso(now),
        'summary': 'The plan did not start within 24 hours of its approval.'}, (PLAN_APPROVED,), now=now)
    if expired is None:
        return get_meta(table, where) or meta
    close_open_steps(table, where, now=now, error='The plan expired before this step ran.')
    return expired


class StepChanged(Exception):
    """The paused write is no longer the one the approver reviewed (its fingerprint differs)."""


def approve_step(table: Any, plan: PlanRef, step_id: str, *, fingerprint: str, now: datetime) -> dict | None:
    """The approver accepts the paused write they reviewed: the step runs again with EXACTLY those arguments.

    ``fingerprint`` is the one the approver's card showed. The update is conditional on it being the
    stored ``pending_fingerprint`` (and on the very ``pending_json`` read here), so a stale card never
    approves a write that replaced it. None when the step is not paused; StepChanged when it is paused
    on a different write.
    """
    step = get_step(table, plan, step_id)
    if step is None or step.get('status') != STEP_NEEDS_APPROVAL or not step.get('pending_json'):
        return None
    if step.get('pending_fingerprint') != fingerprint:
        raise StepChanged(STEP_CHANGED_ERROR)
    retry = is_retry(step)
    approved_write = retry_write(step) if retry else step['pending_json']
    # A retry of the exact write the step tried runs that write as its approved one; one as planned runs the plan's
    # step, so no earlier approved write is left on the row to run in its place.
    sets = {'status': STEP_PENDING, **({} if approved_write is None else {'approved_pending_json': approved_write})}
    removed = (*PENDING_FIELDS, 'error', *(('approved_pending_json',) if approved_write is None else ())) if retry \
        else PENDING_FIELDS
    approved = update_step(table, plan, step_id, Change(
        sets, (STEP_NEEDS_APPROVAL,), remove=removed,
        match={'pending_fingerprint': fingerprint, 'pending_json': step['pending_json']},
    ), now=now)
    if approved is None:
        current = get_step(table, plan, step_id) or {}
        if current.get('status') == STEP_NEEDS_APPROVAL:
            raise StepChanged(STEP_CHANGED_ERROR)
    return approved


def decline_step(table: Any, plan: PlanRef, step_id: str, *, now: datetime) -> dict | None:
    """The approver refuses the paused write, or the retry of a failed step: the step fails (a retry with its
    error), its dependents are skipped."""
    step = get_step(table, plan, step_id) or {}
    if not is_retry(step):
        return finish_step(table, plan, step_id, STEP_FAILED, now=now, when=(STEP_NEEDS_APPROVAL,),
                           error=DECLINED_ERROR)
    error = with_suffix(str(step.get('error') or ''), RETRY_DECLINED)
    # Conditional on the very offer read here: a decline never lands on a pause that replaced it.
    return update_step(table, plan, step_id, Change(
        {'status': STEP_FAILED, 'finished_at': iso(now), 'error': error}, (STEP_NEEDS_APPROVAL,),
        remove=PENDING_FIELDS, match={'pending_json': step['pending_json']}), now=now)


def error_text(error: object, default: str = 'The step failed.') -> str:
    """A step's error as it is stored, journalled and summed up: no e-mail, phone, card number or credential-shaped
    token (``shared/memory_policy.py``), trimmed, at most MAX_ERROR_CHARS; ``default`` when there is none."""
    text = error.strip() if isinstance(error, str) else ''
    return clip(redact_personal_data(text or default).strip(), MAX_ERROR_CHARS)


def with_suffix(error: str, suffix: str) -> str:
    """``error`` then ``suffix``, the error cut so the suffix always fits MAX_ERROR_CHARS."""
    room = MAX_ERROR_CHARS - len(suffix) - 1
    return f'{error[:room]} {suffix}'.strip()


# --------------------------------------------------------------------------
# A failed step's one retry: a pause like a write's, approved through the same routes.
# --------------------------------------------------------------------------

def is_retry(step: Mapping[str, Any]) -> bool:
    """The step is paused on the retry of its failure (not on a write that differs from the plan)."""
    pending = decode_json(step.get('pending_json'))
    return isinstance(pending, dict) and pending.get('retry') is True


def retry_write(step: Mapping[str, Any]) -> str | None:
    """The approved write a retry's approval stores: the exact write the offer pinned (``write_fingerprint``, the
    canonical one of its tool + args), encoded as an approved pending write; None for a retry as planned."""
    pending = decode_json(step.get('pending_json'))
    if not isinstance(pending, dict) or not isinstance(pending.get('write_fingerprint'), str):
        return None
    return json.dumps({'tool': pending.get('tool'), 'args': pending.get('args'),
                       'fingerprint': pending['write_fingerprint']}, sort_keys=True)


def retry_fingerprint(step_id: str, pending: Mapping[str, Any]) -> str:
    """sha256 of the canonical retry offer and its step: never a write's fingerprint (that has no ``retry``)."""
    return hashlib.sha256(canonical_json({'step_id': step_id, **pending}).encode()).hexdigest()


@dataclass(frozen=True)
class RetryOffer:
    """What a retry runs again: ``tool`` with ``args``, the exact write (``write_fingerprint``, the canonical
    fingerprint of tool + args) when it is pinned, else the step as planned."""

    tool: str
    args: Mapping[str, Any]
    write_fingerprint: str | None = None


def retry_pending(offer: RetryOffer, error: str) -> dict[str, Any]:
    """The offer as ``pending_json`` holds it."""
    pending: dict[str, Any] = {'retry': True, 'tool': offer.tool, 'args': dict(offer.args),
                               'reason': clip(error, MAX_ERROR_CHARS), 'pinned': offer.write_fingerprint is not None}
    if offer.write_fingerprint is not None:
        pending['write_fingerprint'] = offer.write_fingerprint
    return pending


def offer_retry(table: Any, plan: PlanRef, step_id: str, *, offer: RetryOffer, error: str, now: datetime,
                when: Iterable[str]) -> dict | None:
    """Pause a failed step (still ``when``, never offered one before) on its one retry: ``needs_approval`` with the
    offer, ``error`` as its reason. ``retry_offered`` stays on the row and the update requires its absence, so a
    second failure ends it, and a second record of the same one finds no step to pause (the conductor then leaves the
    pause as it is: plan_execution.py ``UNCHANGED``)."""
    pending = retry_pending(offer, error)
    return update_step(table, plan, step_id, Change(
        {'status': STEP_NEEDS_APPROVAL, 'pending_json': json.dumps(pending, sort_keys=True),
         'pending_fingerprint': retry_fingerprint(step_id, pending), 'pending_since': iso(now),
         'error': pending['reason'], 'retry_offered': True}, when, absent=('retry_offered',)), now=now)


def launch_plan(table: Any, meta: Mapping[str, Any], *, now: datetime) -> None:
    """Start ``voc-agent-run`` for an approved plan (``{run_kind: 'plan', plan_id}``, execution name = plan id).

    A duplicate start is refused by Step Functions (the name is taken), which is the idempotency we want.
    On any other failure the plan is failed, so it never sits ``approved`` with no runner.
    """
    plan_id = str(meta['plan_id'])
    where = at_of(meta)
    # (8.00.00, review cdk-08 #2) A workspace's plan names its workspace, so its states carry it as their run_scope
    # and the conductor reads its rows there (agents/conductor/handler.py ``plan_at``).
    scope = {} if where.keyed_in is None else {WORKSPACE_FIELD: where.keyed_in}
    try:
        # The agents store owns the one Step Functions client of this Lambda (tests patch it there).
        agents_store.stepfunctions_client().start_execution(
            stateMachineArn=agents_store.state_machine_arn(), name=plan_id,
            input=json.dumps({'run_kind': 'plan', 'plan_id': plan_id, **scope}),
        )
    except (ClientError, BotoCoreError) as exc:
        if isinstance(exc, ClientError) and exc.response.get('Error', {}).get('Code') == 'ExecutionAlreadyExists':
            return
        finish_plan(table, where, PLAN_FAILED, now=now, summary='The plan could not be started.')
        raise _service_error('start the plan', exc) from exc
    append_event(table, where, 'plan_started', 'Plan approved and queued', now=now)


def append_event(table: Any, plan: PlanRef, kind: str, summary: str, *, now: datetime,
                 step_id: str | None = None, methodology_block: object = None) -> None:
    """One journal row (best effort: a lost event never stops a plan); ``methodology_block`` is bounded."""
    where = at(plan)
    try:
        counter = table.update_item(Key=plan_key(where), UpdateExpression='ADD event_seq :one',
                                    ConditionExpression='attribute_exists(pk)',
                                    ExpressionAttributeValues={':one': 1}, ReturnValues='UPDATED_NEW')
        seq = int(counter['Attributes']['event_seq'])
        item: dict[str, Any] = {'pk': where.pk, 'sk': f'{EVENT_SK_PREFIX}{seq:08d}', 'plan_id': where.plan_id,
                                'seq': seq, 'at': iso(now), 'kind': kind,
                                'summary': clip(summary, MAX_EVENT_SUMMARY_CHARS)}
        if step_id:
            item['step_id'] = step_id
        block = methodology.compact(methodology_block)
        if block is not None:
            item['methodology'] = block
        # A fresh key (the counter's new value): conditioned so a put can never replace a plan's row (the retention
        # worker's grant cannot pin the sort key, lib/stacks/retention-people-fields.ts).
        table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
    except (ClientError, BotoCoreError, KeyError, TypeError, ValueError):
        logger.warning('Plan event not recorded', extra={'plan_id': where.plan_id, 'kind': kind})


# --------------------------------------------------------------------------
# Views (never the approver's sub, username or e-mail).
# --------------------------------------------------------------------------

def decode_json(value: object) -> Any:
    if not isinstance(value, str) or not value:
        return None
    try:
        return json.loads(value)
    except ValueError:
        return None


def _pending_view(step: Mapping[str, Any]) -> dict[str, Any] | None:
    pending = decode_json(step.get('pending_json'))
    if not isinstance(pending, dict) or step.get('status') != STEP_NEEDS_APPROVAL:
        return None
    return {'tool': pending.get('tool'), 'args': pending.get('args'), 'reason': pending.get('reason'),
            'fingerprint': step.get('pending_fingerprint') or pending.get('fingerprint'),
            'retry': pending.get('retry') is True, 'pinned': pending.get('pinned') is True}


def step_view(step: Mapping[str, Any]) -> dict[str, Any]:
    raw_outputs = step.get('outputs')
    outputs: dict[str, Any] = raw_outputs if isinstance(raw_outputs, dict) else {}
    # A think step's output is its result text (shown in full on the plan card); other outputs are ids.
    limit = MAX_STORED_OUTPUT_CHARS if step.get('kind') == 'think' else MAX_VIEW_OUTPUT_CHARS
    view: dict[str, Any] = {
        'id': step.get('step_id'), 'title': step.get('title'), 'pack': step.get('pack'), 'kind': step.get('kind'),
        'after': list(step.get('after') or []), 'status': step.get('status'),
        'outputs': {str(name): clip(value, limit) for name, value in outputs.items()},
    }
    for name in ('started_at', 'finished_at', 'error'):
        if step.get(name):
            view[name] = step[name]
    block = methodology.compact(step.get('methodology'))
    if block is not None:
        view['methodology'] = block
    pending = _pending_view(step)
    if pending is not None:
        view['pending'] = pending
    return view


def plan_summary_view(meta: Mapping[str, Any]) -> dict[str, Any]:
    return {key: meta.get(key) for key in ('plan_id', 'status', 'goal', 'created_at', 'updated_at')}


def plan_view(meta: Mapping[str, Any], steps: list[dict]) -> dict[str, Any]:
    view = plan_summary_view(meta)
    for name in ('started_at', 'finished_at', 'conversation_id', 'summary'):
        if meta.get(name):
            view[name] = meta[name]
    view['steps'] = [step_view(step) for step in steps]
    return view
