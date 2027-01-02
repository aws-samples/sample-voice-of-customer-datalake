"""voc-retention: an erasure by email takes the person off plan mode's plans (7.498.00, VBF-2; 8.00.00, G68 and G69;
TENETS.md D5, D8), the ``plans`` part of person_walks.py's walk, a page a step.

The rows (voc-agents, shared/plans_store.py): an approved plan's ``PLAN#{plan}`` / ``META`` keeps its approver
(``approver_sub``, ``approver_username``, never returned by a view) and lists it by ``gsi1pk`` ``PLANS#{sub}``; since
8.00.00 a plan taken off its list keeps ``gsi1pk`` ``PLANSHIDDEN#{sub}`` (``hide_plan``) and who took it off
(``hidden_by``); the approver's cap row ``PLANCAP#{sub}`` / ``META`` counts their active plans; a plan approved in a
workspace names it (``workspace_id``) and is listed in that workspace's agents registry (``WS#{ws}#AGENT_REGISTRY`` /
``PLAN#{plan}``). Since 8.00.00 (review cdk-08 #2) a plan approved in a workspace is keyed in its layer
(``WS#{ws}#PLAN#{plan}``, listed on ``WS#{ws}#PLANS#{sub}``): the deployment's job reaches it in that workspace's step
(each listed workspace is walked, board_ballots.py), by the registry; one approved there before stays at ``PLAN#``.

The deployment's job, for each of the person's subs (sorted): its listing ``PLANS#{sub}`` a page a step, then its hidden
listing ``PLANSHIDDEN#{sub}`` (a plan of any scope: the deployment's erasure reaches every workspace), each plan on them
losing ``approver_sub``, ``approver_username`` and ``gsi1pk`` in one update while ``approver_sub`` is still that sub,
and its ``hidden_by`` in another while it is that sub; then (G69) its cap row, tombstoned
(``AUDIT#tombstone#agent_plan_caps`` / ``{sha256 of the sub}#META``, no content) and deleted: the person may approve
again after the erasure and starts at one (plans_store.py ``_take_slot``), and a plan of theirs that ends meanwhile
gives its slot back to no row and ends all the same (``_release_slot``, conditioned on the row). An active plan whose
approver went stops at its next step: the conductor refuses a plan with no approver (agents/plan_identity.py
``require_approver``) and its end gives no slot back.

A workspace's own job (G68): its agents registry's ``PLAN#`` rows a page a step, each plan's ``META`` read strongly
consistent only once it names that workspace (plans_store.py ``workspace_plan``: a row naming another workspace's plan,
or one naming none, leaves that plan unread), and taken off the person the same way (its hidden ones too: the registry
keeps them). Its cap row is not the workspace's (it counts the person's plans in every scope): the deployment's
erasure deletes it.

Each plan the walk reaches (8.00.00, G90): the person's own, and every plan a workspace's registry lists, of any
approver, loses the erased address from its text, its goal, steps and journal (plan_text.py ``redact_plan``). Since
8.00.00 (review retention-04 residual) the deployment's job then walks the deployment's plans registry
(``PLAN#deployment_registry``, shared/plans_store.py ``deployment_registry_row``): every plan of the deployment,
whoever approved it, loses the address from its text the same way.

Counted: a plan changed once in ``agent_people_fields_cleared``; a cap row deleted in ``plan_caps_deleted``; each plan
row whose text changed in ``free_text_redacted``. Not reached: a plan an admin took off someone else's list keeps that
admin's ``hidden_by`` until the approver's own erasure (no listing names the admin; TENETS.md D5's gap); a
deployment plan approved before the deployment's registry, until voc-retention's layout backfill lists it
(layout_backfills.py ``deployment_plans``: the daily window starts it; the walk never Scans).

The cursor: the deployment's ``{person, from, listing}`` (``listing`` ``live``, ``hidden`` or ``cap``; a part carried
from 8.00.00 has none, read as ``live``) then ``{registry: {from, listed, ids}}``, a workspace's ``{from, listed,
ids}``; another shape fails the job (ValueError).

Load of the deployment's registry walk: one strongly consistent keys-only Query a page of 100 listed plans, then
plan_text.py's per plan (one paged Query of its partition, one update per row holding the address): every deployment
plan once per erasure by email, a single registry partition (one write per plan approval, a Scale note).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from jobs.retention import plan_text, workspaces
from jobs.retention.copies import tombstone_record
from jobs.retention.engineering_actors import LIVE
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared import plans_store
from shared.agents_store import AGENTS_INDEX, META_SK
from shared.digests import sha256_hex
from shared.erasure_redact import LiteralRedactor
from shared.indexes import KEYS_ONLY_READ, REGISTRY_KEYS_READ
from shared.ingest_tables import table_view
from shared.plan_schema import is_plan_id
from shared.project_walk import checked_ids, checked_key, merged, query_page, sort_key
from shared.retention import AGENT_PEOPLE_FIELDS_COUNTER, PLAN_CAPS_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope, agent_registry_pk

__all__ = ['plans_start', 'plans_step']

PLANS_PAGE: Final = 100
#: The tombstone source of a deleted cap row (no content: the key's sub hashed).
PLAN_CAP_SOURCE: Final = 'agent_plan_caps'
_HIDDEN: Final = 'hidden'
_CAP: Final = 'cap'
#: (8.00.00) The deployment's registry walk's part, after the person's listings and cap rows.
_REGISTRY: Final = 'registry'
_LISTINGS: Final = {LIVE: plans_store.CALLER_INDEX_PREFIX, _HIDDEN: plans_store.HIDDEN_INDEX_PREFIX}
_NEXT: Final = {LIVE: _HIDDEN, _HIDDEN: _CAP}
_KEYS: Final = KEYS_ONLY_READ
_REGISTRY_READ: Final = REGISTRY_KEYS_READ
_BAD_PART: Final = 'a carried plans walk is not one'


def plans_start(tables: Mapping[str, Any], scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The plans walk's first part, with voc-agents: the deployment's by the person's listings, a workspace's by its
    registry."""
    if tables.get(STORE_AGENTS) is None:
        return None
    if scope is None:
        return {'person': 0, 'from': None, 'listing': LIVE}
    return _registry_start()


def plans_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
               people: Collection[str], started: Callable[[], None],
               text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step of the plans walk (the module docstring); its next part, None once it is done. ``text`` (8.00.00,
    G90): the erased address's free-text rule, each reached plan's text rewritten by it (none: no text changed)."""
    if scope is None:
        return _deployment_step(run, tables, scope, carried, people, started, text)
    return _workspace_step(run, tables, scope, carried, people, started, text)


# ── The deployment's: the person's listings, then their cap row ────────────────────────────────────────────────────

def _deployment_step(run: dict[str, Any], tables: Mapping[str, Any], scope: None, carried: object,
                     people: Collection[str], started: Callable[[], None],
                     text: LiteralRedactor | None) -> dict[str, Any] | None:
    if isinstance(carried, Mapping) and set(carried) == {_REGISTRY}:
        return _deployment_registry_step(run, tables[STORE_AGENTS], scope, carried[_REGISTRY], started, text)
    subs = sorted(people)
    part = _checked_deployment_part(carried, len(subs))
    if part['person'] == len(subs):
        # (8.00.00, review retention-04 residual) then every plan of the deployment, whoever approved it, by its
        # registry: only its text, and only when there is an address to take out of it
        return {_REGISTRY: _registry_start()} if text is not None and text.active else None
    sub = subs[part['person']]
    agents = tables[STORE_AGENTS]
    if part['listing'] == _CAP:
        _delete_cap(run, tables['aggregates'], agents, sub, started)
        return {'person': part['person'] + 1, 'from': None, 'listing': LIVE}
    # The deployment's view (``scope`` is None here): its listings hold the deployment's plans and those a workspace
    # approved before 8.00.00, both at PLAN#{id}; a workspace's plan keyed in its layer is reached by its registry walk.
    rows, following = query_page(table_view(scope, agents), f"{_LISTINGS[part['listing']]}{sub}", part['from'],
                                 partition_attribute='gsi1pk', IndexName=AGENTS_INDEX, Limit=PLANS_PAGE, **_KEYS)
    for row in rows:
        plan_id = _plan_id_of(str(row.get('pk') or ''))
        if row.get('sk') == META_SK and plan_id is not None:
            _take_off(run, agents, plan_id, {'approver_sub': sub, 'hidden_by': sub}, people, started)
            plan_text.redact_plan(run, agents, plan_id, text, started)
    if following is not None:
        return {**part, 'from': following}
    return {**part, 'from': None, 'listing': _NEXT[part['listing']]}


def _delete_cap(run: dict[str, Any], aggregates: Any, agents: Any, sub: str, started: Callable[[], None]) -> None:
    """The person's cap row tombstoned, then deleted (counted); nothing for a row that is not there."""
    if not plans_store.has_cap(agents, sub):
        return
    started()
    aggregates.put_item(Item=tombstone_record(run, PLAN_CAP_SOURCE, f'{sha256_hex(sub)}#{META_SK}', STORE_AGENTS,
                                              now_iso()))
    plans_store.delete_cap(agents, sub)
    workspaces.count(run, PLAN_CAPS_COUNTER)


# ── The deployment's registry: every deployment plan's text ───────────────────────────────────────────────────────

def _deployment_registry_step(run: dict[str, Any], agents: Any, scope: None, carried: object,
                              started: Callable[[], None], text: LiteralRedactor | None) -> dict[str, Any] | None:
    """One step of the deployment's registry walk (``PLAN#deployment_registry``, shared/plans_store.py): a listed
    plan's text rewritten (plan_text.py; a plan of the person's own was rewritten already and is left as it is), or
    the registry's next page."""
    part = _checked_workspace_part(carried)
    if part['ids']:
        plan_text.redact_plan(run, agents, part['ids'][0], text, started)
        return {_REGISTRY: {**part, 'ids': part['ids'][1:]}}
    if part['listed']:
        return None
    # The deployment's view (``scope`` is None here): the registry and its plans are the deployment's own keys.
    listed = _registry_page(table_view(scope, agents), plans_store.DEPLOYMENT_REGISTRY_PK, part['from'])
    return {_REGISTRY: listed}


def _registry_start() -> dict[str, Any]:
    return {'from': None, 'listed': False, 'ids': []}


def _registry_page(view: Any, partition: str, start: Any) -> dict[str, Any]:
    """One page of a plans registry (a workspace's or the deployment's): its plan ids, where the next page starts and
    whether it was the last."""
    rows, following = query_page(view, partition, start, Limit=PLANS_PAGE, ConsistentRead=True,
                                 **merged(sort_key(SK_BEGINS, {':sk': plans_store.REGISTRY_SK_PREFIX}), _REGISTRY_READ))
    ids = [plan_id for plan_id in (_plan_id_of(str(row.get('sk') or '')) for row in rows) if plan_id is not None]
    return {'from': following, 'listed': following is None, 'ids': ids}


# ── A workspace's: its registry's plans ───────────────────────────────────────────────────────────────────────────

def _workspace_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope, carried: object,
                    people: Collection[str], started: Callable[[], None],
                    text: LiteralRedactor | None) -> dict[str, Any] | None:
    part = _checked_workspace_part(carried)
    agents = tables[STORE_AGENTS]
    if part['ids']:
        plan_id = part['ids'][0]
        meta = plans_store.workspace_plan(agents, scope.ws, plan_id)
        if meta is not None:
            # (8.00.00, review cdk-08 #2) written where its META is: the workspace's layer, or PLAN#{id} before
            plan = plans_store.at_of(meta)
            read = {name: str(meta[name]) for name in ('approver_sub', 'hidden_by') if meta.get(name) in people}
            if read:
                _take_off(run, agents, plan, read, people, started)
            plan_text.redact_plan(run, agents, plan, text, started)
        return {**part, 'ids': part['ids'][1:]}
    if part['listed']:
        return None
    return _registry_page(table_view(scope, agents), agent_registry_pk(scope), part['from'])


# ── The writes ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _take_off(run: dict[str, Any], agents: Any, plan: plans_store.PlanRef, read: Mapping[str, str],
              people: Collection[str], started: Callable[[], None]) -> None:
    """The plan's approver (and its listing key) REMOVEd while ``approver_sub`` is the sub read, and its ``hidden_by``
    while it is (shared/plans_store.py ``erase_approver``, ``erase_hider``); counted once when either changed."""
    changed = False
    approver, hider = read.get('approver_sub'), read.get('hidden_by')
    if approver is not None and approver in people:
        started()
        changed = plans_store.erase_approver(agents, plan, approver)
    if hider is not None and hider in people:
        started()
        changed = plans_store.erase_hider(agents, plan, hider) or changed
    if changed:
        workspaces.count(run, AGENT_PEOPLE_FIELDS_COUNTER)


def _plan_id_of(key: str) -> str | None:
    """The plan id a ``PLAN#{id}`` key names, None for any other."""
    plan_id = key.removeprefix(plans_store.PLAN_PK_PREFIX)
    return plan_id if key.startswith(plans_store.PLAN_PK_PREFIX) and is_plan_id(plan_id) else None


def _checked_deployment_part(carried: object, subs: int) -> dict[str, Any]:
    """A carried deployment plans part, checked: the sub being walked (at most ``subs``, the end), its listing (``live``
    for a part carried from 8.00.00) and where its next page starts."""
    if not isinstance(carried, Mapping) or not {'person', 'from'} <= set(carried) <= {'person', 'from', 'listing'}:
        raise ValueError(_BAD_PART)
    person, listing = carried['person'], carried.get('listing', LIVE)
    if (not isinstance(person, int) or isinstance(person, bool) or not 0 <= person <= subs
            or listing not in (LIVE, _HIDDEN, _CAP)):
        raise ValueError(_BAD_PART)
    return {'person': person, 'from': checked_key(carried['from']), 'listing': listing}


def _checked_workspace_part(carried: object) -> dict[str, Any]:
    """A carried workspace plans part, checked: its registry's next page, whether it is listed, the plan ids still to
    read."""
    if not isinstance(carried, Mapping) or set(carried) != {'from', 'listed', 'ids'}:
        raise ValueError(_BAD_PART)
    if not isinstance(carried['listed'], bool):
        raise ValueError(_BAD_PART)
    return {'from': checked_key(carried['from']), 'listed': carried['listed'],
            'ids': checked_ids(carried['ids'], is_plan_id, 'a carried plans walk')}
