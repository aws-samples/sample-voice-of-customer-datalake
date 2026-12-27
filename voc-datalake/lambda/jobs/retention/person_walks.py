"""voc-retention: the walks an erasure by email makes in each scope once that scope's Radar rows are done, a page a step,
to take the person off the rows that record who did something (VBF-2, TENETS.md D5; board_ballots.py runs them in its
walk, each scope's part carrying the current one): the scope's agents and workflows (``fields``: person_fields.py
``agents_step``, their decided runs' journals among them), then (7.498.00) its personas' copiers (``personas``) and,
in the deployment's scope only, plan mode's approvers (``plans``), then (8.00.00, W7b) the person's own
conversations and personal memories, deleted (``own``: person_own_data.py), and (7.499.00, with voc-engineering) the ended
engineering runs' starters and actors, set to the erased marker (``engineering``: engineering_actors.py, the owner's
decision of 2026-12-08; a run still under way left and counted), then (8.01.00, G70, with voc-engineering and
voc-agents) the knowledge packs' people, the same marker in place (``knowledge``: engineering_knowledge.py), where the
job walks engineering runs
(engineering_actors.py ``actor_scopes``: the job's own scope, and, 8.00.00 per workspace, for the deployment's job each
listed workspace's own). The engineering walk is here, not in
engineering_lineage.py's phase, because it needs the person's subs, which only this walk carries (resolved and saved
by board_ballots.py), and this walk's audit record (``started``); it reads the runs as that phase does (the months'
runs lists), with the clock board_ballots.py hands on (``clock``).

The personas (voc-projects). A persona copied from a project or the company library keeps ``copied_from``
(shared/persona_copy.py ``copied_from``), whose ``copied_by`` is the copier's Cognito sub (shared/persona_copy_routes.py:
the caller's subject); the library's admins read it (shared/company_personas.py ``without_copier`` hides it from every
other reader) and a workspace's export copies it (jobs/workspace_export/project_fields.py). Every persona of the scope
is read: each project its registry lists (``PROJECT_IDS``, a workspace's ``WS#{ws}#PROJECT_IDS``, a deleted project's
too, whose rows stay until its delete sweeps them: shared/project_walk.py ``registry_page``), its ``PERSONA#`` rows a page
a step, then the persona library's (``company_personas``, which no registry lists), each row read for its keys and
``copied_from.copied_by`` only. A ``copied_by`` that is one of the person's subs is REMOVEd in one update conditioned on
it still being that sub, the rest of ``copied_from`` kept (where the copy came from and when: an admin's view then
names no copier); counted in ``persona_copiers_cleared``. Matched by the subs alone: ``copied_by`` is never a username.
project_people.py walks the same rows for the address; this walk has the subs (board_ballots.py resolves and saves them
after that phase), and its grants are the people fields policy's.

The plans (voc-agents, shared/plans_store.py). An approved plan's ``PLAN#{plan}`` / ``META`` keeps its approver
(``approver_sub``, ``approver_username``, never returned by a view) and lists it on the listing index by ``gsi1pk``
``PLANS#{sub}``; the approver's cap row ``PLANCAP#{sub}`` / ``META`` counts their active plans under their sub. Neither
key has a workspace prefix, so only the deployment's job walks them, once, in its own scope (a workspace's own job does
not: a plan approved in a workspace is the deployment's row, and its erasure the deployment's). For each of the
person's subs: the listing ``PLANS#{sub}`` a page a step, each plan on it losing ``approver_sub``,
``approver_username`` and ``gsi1pk`` in one update while ``approver_sub`` is still that sub (so it is off their list;
counted once a plan in ``agent_people_fields_cleared``). An active plan then stops at its next step: the conductor
refuses a plan with no approver (agents/plan_identity.py ``require_approver``) and its end gives no slot back (it
names no approver). Not reached (TENETS.md D5's gaps): the cap row ``PLANCAP#{sub}``, a sub in its key and a count,
is left as it is: the person may approve again after the erasure, and plans_store.py's ``_take_slot`` and
``_release_slot`` (an unconditioned ``ADD``) need the row to stay, so an expired or deleted row would make the count
wrong for good (``active`` -1, or a slot held by a row the expiry removes); taking it off safely needs those writes to
tolerate a vanished row first, a follow-up. Nor a plan the person took off their list (``hidden_at``: the hide REMOVEs
its ``gsi1pk``, plans_store.py ``hide_plan``), which keeps its approver and ``hidden_by``: no index or registry names it
(the fix is a hidden plan keeping a key of its own the erasure can list); nor a plan's goal and steps, the person's own
words (as a board request's text).

The audit trail is board_ballots.py's: ``started`` puts the job's record before the first change.

The cursor: a scope's part is ``{fields: …}``, ``{personas: {from, listed, ids, at, library}}``, ``{plans: {person,
from}}`` (``person``: the index of the sub being walked among the person's subs, sorted) or ``{engineering: …}``
(engineering_actors.py's part) or ``{knowledge: …}`` (engineering_knowledge.py's); one of the wrong shape fails the
job (ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from datetime import datetime
from typing import Any, Final, TypeGuard

from jobs.retention import (
    engineering_actors,
    engineering_knowledge,
    engineering_objects,
    person_fields,
    person_own_data,
    workspaces,
)
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared.agents_store import AGENTS_INDEX, META_SK
from shared.aws import update_unless_condition_fails
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.plan_schema import is_plan_id
from shared.plans_store import CALLER_INDEX_PREFIX, PLAN_PK_PREFIX
from shared.project_keys import project_pk
from shared.project_walk import checked_ids, checked_key, is_project_id, merged, query_page, registry_page, sort_key
from shared.retention import AGENT_PEOPLE_FIELDS_COUNTER, PERSONA_COPIERS_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.ws_repo import WorkspaceScope

__all__ = ['carries', 'scope_start', 'scope_step']

#: A scope's part, in the order walked: its agents and workflows (the name board_ballots.py's cursor gave it in
#: 7.451.00), its personas, its plans (the deployment's scope only) and (7.499.00) the engineering runs (where the run
#: walks them, with voc-engineering: engineering_actors.py ``actors_start``).
FIELDS_PART: Final = 'fields'
PERSONAS_PART: Final = 'personas'
PLANS_PART: Final = 'plans'
#: (8.00.00, W7b) the person's own conversations and personal memories, deleted (person_own_data.py)
OWN_PART: Final = 'own'
ENGINEERING_PART: Final = 'engineering'
#: (8.01.00, G70) the knowledge packs' people, last, so a part carried from before keeps its place
KNOWLEDGE_PART: Final = 'knowledge'
_ORDER: Final = (FIELDS_PART, PERSONAS_PART, PLANS_PART, OWN_PART, ENGINEERING_PART, KNOWLEDGE_PART)
#: voc-projects in the walk's tables (handler.py ``_tables``, which names it by this literal; project_people.py's
#: ``STORE_PROJECTS`` is its phase's name, ``workspace_projects``, not this key).
STORE_PROJECTS: Final = 'projects'
#: The rows one step reads of a persona partition or of the person's plans listing.
PERSONAS_PAGE: Final = 100
PLANS_PAGE: Final = 100
_PERSONA_PREFIX: Final = 'PERSONA#'
_COPIED_FROM: Final = 'copied_from'
_COPIED_BY: Final = 'copied_by'
_PERSONA_READ: Final = {'ProjectionExpression': '#pk, #sk, #copy.#by',
                        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#copy': _COPIED_FROM, '#by': _COPIED_BY}}
_PLAN_PREFIX: Final = PLAN_PK_PREFIX
_BAD_PART: Final = 'a carried person walk is not one'


def scope_start(run: Mapping[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
                clock: Callable[[], datetime] = workspaces.utc_now) -> dict[str, Any] | None:
    """A scope's first part once its Radar rows are done; None when none of its walks applies (the engineering runs'
    only where the run walks them: engineering_actors.py ``walks_here``)."""
    return _following(run, tables, scope, -1, clock)


def carries(carried: object) -> TypeGuard[Mapping[str, Any]]:
    """Whether a scope's carried part is one of these walks' (else it is its board's)."""
    return isinstance(carried, Mapping) and any(name in carried for name in _ORDER)


def scope_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: Mapping[str, Any],
               people: Collection[str], usernames: Collection[str], started: Callable[[], None],
               clock: Callable[[], datetime] = workspaces.utc_now,
               objects: engineering_objects.EngineeringObjects | None = None,
               text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step of the scope's current walk (``carried``: one part, ``carries``); the scope's next part, None once its
    last walk is done. ``clock``: the wall clock the engineering runs' last month is read from; ``objects``: the
    engineering runs' object erasure (engineering_actors.py); ``text`` (8.01.00, G70): the erased address's free-text
    rule, for the engineering runs' conversations. A part of the wrong shape fails the job (ValueError)."""
    name, part = next(iter(carried.items()), ('', None))
    if len(carried) != 1 or name not in _ORDER:
        raise ValueError(_BAD_PART)
    if name == FIELDS_PART:
        moved = person_fields.agents_step(run, tables, scope, part, people, usernames, started)
    elif name == PERSONAS_PART:
        moved = _personas_step(run, tables, scope, part, people, started)
    elif name == PLANS_PART:
        moved = _plans_step(run, tables, scope, part, people, started)
    elif name == OWN_PART:
        moved = person_own_data.own_step(run, tables, scope, part, people, started)
    elif name == ENGINEERING_PART:
        moved = engineering_actors.actors_step(run, tables, scope, part, people, started, clock, objects, text)
    else:
        moved = engineering_knowledge.knowledge_step(run, tables, scope, part, people, started)
    return ({name: moved} if moved is not None
            else _following(run, tables, scope, _ORDER.index(name), clock))


def _following(run: Mapping[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
               after: int, clock: Callable[[], datetime] = workspaces.utc_now) -> dict[str, Any] | None:
    """The first walk after the ``after``-th that applies to the scope, as its part; None when none does (the
    engineering runs' only where the run walks them, engineering_actors.py ``walks_here``: its own scope, and for the
    deployment's job each listed workspace's, 8.00.00 per workspace)."""
    starts = (lambda: person_fields.agents_start(tables), lambda: _personas_start(tables),
              lambda: _plans_start(tables, scope), lambda: person_own_data.own_start(tables),
              lambda: engineering_actors.actors_start(run, tables, scope, clock),
              lambda: engineering_knowledge.knowledge_start(run, tables, scope))
    for index in range(after + 1, len(_ORDER)):
        start = starts[index]()
        if start is not None:
            return {_ORDER[index]: start}
    return None


# ── The personas' copiers ─────────────────────────────────────────────────────────────────────────────────────────

def _personas_start(tables: Mapping[str, Any]) -> dict[str, Any] | None:
    return None if tables.get(STORE_PROJECTS) is None else {'from': None, 'listed': False, 'ids': [], 'at': None,
                                                             'library': False}


def _personas_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                   people: Collection[str], started: Callable[[], None]) -> dict[str, Any] | None:
    """One page: of the first listed project's personas (the library last, as a project), else of the scope's project
    registry; None once the library is walked."""
    part = _checked_personas_part(carried)
    view = table_view(scope, tables[STORE_PROJECTS])
    if part['ids']:
        rows, following = query_page(view, project_pk(part['ids'][0], workspace=scope), part['at'], ConsistentRead=True,
                                     Limit=PERSONAS_PAGE,
                                     **merged(sort_key(SK_BEGINS, {':sk': _PERSONA_PREFIX}), _PERSONA_READ))
        for row in rows:
            _clear_copier(run, view, row, people, started)
        if following is not None:
            return {**part, 'at': following}
        return {**part, 'ids': part['ids'][1:], 'at': None}
    if not part['listed']:
        page = registry_page(view, scope, part['from'])
        return {**part, 'ids': page.ids, 'from': page.following, 'listed': page.following is None}
    if not part['library']:
        return {**part, 'ids': [COMPANY_PERSONAS_CONTAINER], 'library': True}
    return None


def _clear_copier(run: dict[str, Any], view: Any, row: Mapping[str, Any], people: Collection[str],
                  started: Callable[[], None]) -> None:
    """The persona's ``copied_from.copied_by`` REMOVEd while it is still the person's sub read (counted)."""
    provenance = row.get(_COPIED_FROM)
    copier = provenance.get(_COPIED_BY) if isinstance(provenance, Mapping) else None
    if not isinstance(copier, str) or copier not in people:
        return
    started()
    if person_fields.cleared(view, {'pk': str(row['pk']), 'sk': str(row['sk'])}, (_COPIED_FROM, _COPIED_BY), copier):
        workspaces.count(run, PERSONA_COPIERS_COUNTER)


def _checked_personas_part(carried: object) -> dict[str, Any]:
    """A carried personas walk part, checked: the registry's next page, whether it is listed, the project ids still to
    walk (a page at most, the library's id once), where the first one's personas resume, whether the library is
    listed."""
    if not isinstance(carried, Mapping) or set(carried) != {'from', 'listed', 'ids', 'at', 'library'}:
        raise ValueError(_BAD_PART)
    if not isinstance(carried['listed'], bool) or not isinstance(carried['library'], bool):
        raise ValueError(_BAD_PART)
    ids = checked_ids(carried['ids'], is_project_id, 'a carried personas walk')
    return {'from': checked_key(carried['from']), 'listed': carried['listed'], 'ids': ids,
            'at': checked_key(carried['at']), 'library': carried['library']}


# ── Plan mode's approvers ─────────────────────────────────────────────────────────────────────────────────────────

def _plans_start(tables: Mapping[str, Any], scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The plans walk, in the deployment's scope only, with voc-agents."""
    if scope is not None or tables.get(STORE_AGENTS) is None:
        return None
    return {'person': 0, 'from': None}


def _plans_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                people: Collection[str], started: Callable[[], None]) -> dict[str, Any] | None:
    """One page of the current sub's plans listing, each plan on it taken off them; at the listing's end the next sub;
    None once every sub is walked."""
    if scope is not None:
        raise ValueError(_BAD_PART)   # (a workspace's part never names the deployment's plans)
    subs = sorted(people)
    part = _checked_plans_part(carried, len(subs))
    if part['person'] == len(subs):
        return None
    sub = subs[part['person']]
    view = table_view(scope, tables[STORE_AGENTS])   # (the deployment's: ``scope`` is None)
    rows, following = query_page(view, f'{CALLER_INDEX_PREFIX}{sub}', part['from'], partition_attribute='gsi1pk',
                                 IndexName=AGENTS_INDEX, Limit=PLANS_PAGE, ProjectionExpression='#pk, #sk',
                                 ExpressionAttributeNames={'#pk': 'pk', '#sk': 'sk'})
    for row in rows:
        pk, sk = str(row.get('pk') or ''), row.get('sk')
        if sk != META_SK or not pk.startswith(_PLAN_PREFIX) or not is_plan_id(pk.removeprefix(_PLAN_PREFIX)):
            continue
        started()
        if _approver_removed(view, {'pk': pk, 'sk': META_SK}, sub):
            workspaces.count(run, AGENT_PEOPLE_FIELDS_COUNTER)
    if following is not None:
        return {**part, 'from': following}
    return {'person': part['person'] + 1, 'from': None}


def _approver_removed(view: Any, key: dict[str, str], sub: str) -> bool:
    """The plan's approver and listing key REMOVEd while ``approver_sub`` is ``sub``; False when it no longer is."""
    return update_unless_condition_fails(
        view, key=key, UpdateExpression='REMOVE #sub, #username, #listed', ConditionExpression='#sub = :sub',
        ExpressionAttributeNames={'#sub': 'approver_sub', '#username': 'approver_username', '#listed': 'gsi1pk'},
        ExpressionAttributeValues={':sub': sub})


def _checked_plans_part(carried: object, subs: int) -> dict[str, Any]:
    """A carried plans walk part, checked: the index of the sub being walked (at most ``subs``, the end), the key its
    listing's next page starts from."""
    if not isinstance(carried, Mapping) or set(carried) != {'person', 'from'}:
        raise ValueError(_BAD_PART)
    person = carried['person']
    if not isinstance(person, int) or isinstance(person, bool) or not 0 <= person <= subs:
        raise ValueError(_BAD_PART)
    return {'person': person, 'from': checked_key(carried['from'])}
