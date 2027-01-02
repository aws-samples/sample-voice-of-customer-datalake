"""A workspace's plans in its export (W6b, 7.617.00, docs/multi-workspace.md "Export and delete").

* ``plans``: each plan the workspace's agents registry lists (``WS#{ws}#AGENT_REGISTRY`` / ``PLAN#{id}``, put in the
  plan's create transaction: shared/plans_store.py ``registry_row``; a page of at most ``REGISTRY_PAGE`` rows, strongly
  consistent). A plan's rows are keyed in the workspace's layer since 8.00.00 (``WS#{ws}#PLAN#{id}``, review cdk-08 #2),
  a plan it approved before at ``PLAN#{id}``, outside it, so each page of a plan first reads its ``META`` at both keys
  and goes on only while it names this workspace (``plans_store.workspace_plan``, the one check the hard delete makes
  too): a registry row naming another workspace's plan, or one naming none, is counted (``plans_not_this_workspaces``)
  and that plan never read. Then the plan's rows, where its META is, each kind by its own key condition: its ``META``
  (``META_FIELDS``), its steps, ``STEP#`` (``STEP_FIELDS``), and its journal, ``EVT#`` (``EVENT_FIELDS``).

Each row with only the fields listed for its kind, an allow-list (test_plans.py holds it, with ``LEFT_OUT``, to every
field the plan's writers set): what the plans API serves of it, its key, the approved plan itself (``plan_json``) and
a step's writes the approver saw and accepted (``pending_json``, ``approved_pending_json``), the workspace's own
record of what was approved. The approver is ``approver_sub``, a member's id, as an agent's ``owner_sub`` goes out;
never ``approver_username``, the listing index's keys, the slot flag, the journal's counter or an e2e approval's
``test_run`` (``LEFT_OUT``).

Plans approved before 7.617.00 have no registry row until the deployment's backfill has written its mark
(``plans_store.BACKFILL_MARK``; since 8.00.00, G113, voc-retention runs it on its own:
jobs/retention/layout_backfills.py, scripts/workspaces/plans_registry_backfill.py stays a manual fallback): until then
the registry's first page stops the export by name (refusals.py ``ExportRefused``, ``PLANS_BACKFILL_PENDING``) instead
of leaving such a plan out.

The cursor carries the registry's key (``reg``, ``reg_done``), the plans still to do (``todo``, at most a page), which
row kind of the first it is in (``part``) and the Query's key (``start``), each checked as it is read
(``check_cursor``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.pages import Page, items, last_key, listed_kind_page, start
from jobs.workspace_export.refusals import PLANS_BACKFILL_PENDING, ExportRefused
from shared import plans_store
from shared.plan_schema import is_plan_id
from shared.ws_repo import WorkspaceScope, WorkspaceTable, agent_registry_pk

__all__ = ['ENTITIES', 'LEFT_OUT', 'NOT_THIS_WORKSPACES', 'PlansSource', 'check_cursor']

ENTITIES: Final = ('plans',)
REGISTRY_PAGE: Final = 100
NOT_THIS_WORKSPACES: Final = 'plans_not_this_workspaces'
#: A plan's META: the API's ``plan_view`` fields as stored, the approved plan and its fingerprint, the approver's sub,
#: the workspace it was approved in, the page context its steps ran in, its counts, and its key.
META_FIELDS: Final = (
    'pk', 'sk', 'plan_id', 'status', 'goal', 'plan_json', 'fingerprint', 'approver_sub',
    'workspace_id', 'created_at', 'updated_at', 'started_at', 'finished_at', 'summary', 'model_calls', 'step_count',
    # 8.00.00: the approving page's window, language and date basis its steps ran in (shared/plan_env.py).
    'env',
)
#: A step: the API's ``step_view`` fields as stored, the write it paused on and the one approved, and its key.
STEP_FIELDS: Final = (
    'pk', 'sk', 'plan_id', 'step_id', 'index', 'kind', 'pack', 'title', 'after', 'status', 'outputs', 'error',
    'started_at', 'finished_at', 'updated_at', 'fingerprint', 'methodology', 'pending_json', 'pending_fingerprint',
    'pending_since', 'approved_pending_json', 'retry_offered',
)
#: A journal row: what happened, when, to which step.
EVENT_FIELDS: Final = ('pk', 'sk', 'plan_id', 'seq', 'at', 'kind', 'summary', 'step_id', 'methodology')
#: What the plan's writers set that the export leaves out, by row kind, each decided: the approver's name (the API
#: never serves it), the listing index's keys and the hide that takes a plan off it, the slot flag, the journal's
#: counter, an e2e approval's run id (``test_run``: a log tag for the deployment's sweeps, 8.00.00), and (8.00.00
#: review) the assistant conversation it was approved from (``conversation_id``: one member's conversation, which the
#: export never names, conversations.py).
LEFT_OUT: Final[Mapping[str, frozenset[str]]] = {
    'META': frozenset({'approver_username', 'conversation_id', 'gsi1pk', 'gsi1sk', 'holds_slot', 'event_seq',
                       'hidden_at', 'hidden_by', 'test_run'}),
    'STEP': frozenset(),
    'EVT': frozenset(),
}
#: The row kinds of a plan's partition, in order: the sort condition and the fields kept.
_KINDS: Final = (
    ('#sk = :sk', plans_store.META_SK, META_FIELDS),
    ('begins_with(#sk, :sk)', plans_store.STEP_SK_PREFIX, STEP_FIELDS),
    ('begins_with(#sk, :sk)', plans_store.EVENT_SK_PREFIX, EVENT_FIELDS),
)


def _kind_query(plan: plans_store.PlanAt, part: int) -> dict[str, Any]:
    """The strongly consistent Query of one row kind of a plan's partition (``WS#{ws}#PLAN#{id}``, or ``PLAN#{id}``
    for a plan the workspace approved before 8.00.00)."""
    condition, value, _fields = _KINDS[part]
    return {'KeyConditionExpression': f'#pk = :pk AND {condition}', 'ConsistentRead': True,
            'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
            'ExpressionAttributeValues': {':pk': plan.pk, ':sk': value}}


def check_cursor(cursor: Mapping[str, Any]) -> None:
    """A carried ``plans`` cursor's own fields: ``todo`` a list of plan ids (at most a page), ``part`` a row kind;
    ValueError otherwise."""
    todo, part = cursor.get('todo') or [], cursor.get('part') or 0
    if not isinstance(todo, list) or len(todo) > REGISTRY_PAGE or not all(is_plan_id(one) for one in todo):
        raise ValueError('a plans cursor carries no list of plans')
    if isinstance(part, bool) or not isinstance(part, int) or not 0 <= part < len(_KINDS):
        raise ValueError('a plans cursor names no row kind')


class PlansSource:
    """One workspace's plans: its registry through its view of voc-agents, each plan's rows through voc-agents itself
    once its META names the workspace."""

    def __init__(self, scope: WorkspaceScope, registry: WorkspaceTable, plans: Any) -> None:
        self.scope = scope
        self._registry = registry
        self._plans = plans

    def page(self, _entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page: the next registry page's plans (no rows), or one page of the first plan's row kind."""
        check_cursor(cursor)
        if self._plans is None:
            return Page([], None)
        todo = list(cursor.get('todo') or [])
        if not todo:
            return self._registry_page(cursor)
        here = {'reg': cursor.get('reg'), 'reg_done': bool(cursor.get('reg_done'))}
        part = int(cursor.get('part') or 0)
        # Each page reads the plan's META first (one GetItem, two for a plan keyed before 8.00.00): where its rows
        # are, and only while it names this workspace.
        meta = plans_store.workspace_plan(self._plans, self.scope.ws, todo[0])
        if meta is None:
            fresh = part == 0 and cursor.get('start') is None
            return Page([], {**here, 'todo': todo[1:], 'part': 0, 'start': None},
                        {NOT_THIS_WORKSPACES: 1} if fresh else {})
        page = self._plans.query(**_kind_query(plans_store.at_of(meta), part), **start(cursor.get('start')))
        return listed_kind_page(page, _KINDS[part][2], here, todo, part, len(_KINDS))

    def _registry_page(self, cursor: Mapping[str, Any]) -> Page:
        """The next registry page's plans to do, or the end; its first page refuses until the plans backfill's mark."""
        if cursor.get('reg_done'):
            return Page([], None)
        if cursor.get('reg') is None and not plans_store.backfill_done(self._plans):
            raise ExportRefused(PLANS_BACKFILL_PENDING)
        page = self._registry.query('pk', agent_registry_pk(self.scope), Limit=REGISTRY_PAGE, ConsistentRead=True,
                                    sort_condition='begins_with(#sk, :plan)', ExpressionAttributeNames={'#sk': 'sk'},
                                    ExpressionAttributeValues={':plan': plans_store.REGISTRY_SK_PREFIX},
                                    **start(cursor.get('reg')))
        listed = [str(item['sk']).removeprefix(plans_store.REGISTRY_SK_PREFIX) for item in items(page)]
        ids = [one for one in listed if is_plan_id(one)]
        following = last_key(page)
        tally = {NOT_THIS_WORKSPACES: len(listed) - len(ids)} if len(listed) > len(ids) else {}
        return Page([], {'reg': following, 'reg_done': following is None, 'todo': ids, 'part': 0, 'start': None},
                    tally)
