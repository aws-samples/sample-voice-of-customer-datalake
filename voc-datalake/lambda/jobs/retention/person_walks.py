"""voc-retention: the walks an erasure by email makes in each scope once that scope's Radar rows are done, a page a step,
to take the person off the rows that record who did something (VBF-2, TENETS.md D5; board_ballots.py runs them in its
walk, each scope's part carrying the current one): the scope's agents and workflows (``fields``: person_fields.py
``agents_step``, their decided runs' journals among them), then (7.498.00) its personas' copiers (``personas``) and
plan mode's approvers (``plans``: plan_approvers.py; a workspace's own job's since 8.00.00), then (8.00.00, the
deployment's scope only) the flag rows the person edited (``flags``: flag_editors.py), then (8.00.00, W7b) the person's own
conversations and personal memories, deleted (``own``: person_own_data.py), and (7.499.00, with voc-engineering) the ended
engineering runs' starters and actors, set to the erased marker (``engineering``: engineering_actors.py, the owner's
decision of 2026-12-08; a run still under way left and counted), then (8.00.00, G70, with voc-engineering and
voc-agents) the knowledge packs' people, the same marker in place (``knowledge``: engineering_knowledge.py), then
(8.00.00, stream R3D) a skill decision's typed note and the administrators' names and typed reasons (``notes``:
engineering_notes.py), where the
job walks engineering runs (engineering_actors.py ``actor_scopes``: the job's own scope, and, 8.00.00 per workspace,
for the deployment's job each listed workspace's own). The engineering walk is here, not in engineering_lineage.py's
phase, because it needs the person's subs, which only this walk carries (resolved and saved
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

The plans (voc-agents, shared/plans_store.py): plan_approvers.py (the deployment's job by the person's listings and
their cap row; since 8.00.00 a workspace's own job by its agents registry too).

The audit trail is board_ballots.py's: ``started`` puts the job's record before the first change.

The cursor: a scope's part is ``{fields: …}``, ``{personas: {from, listed, ids, at, library}}``, ``{plans: …}``
(plan_approvers.py's part), ``{flags: …}`` (flag_editors.py's), ``{own: …}`` or ``{engineering: …}``
(engineering_actors.py's part) or ``{knowledge: …}`` (engineering_knowledge.py's) or ``{notes: …}``
(engineering_notes.py's); one of the wrong shape fails the
job (ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from datetime import datetime
from typing import Any, Final, TypeGuard, Unpack

from jobs.retention import (
    engineering_actors,
    engineering_knowledge,
    engineering_notes,
    flag_editors,
    person_fields,
    person_own_data,
    plan_approvers,
    workspaces,
)
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.ingest_tables import table_view
from shared.project_keys import project_pk
from shared.project_walk import checked_ids, checked_key, is_project_id, merged, query_page, registry_page, sort_key
from shared.retention import PERSONA_COPIERS_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.ws_repo import WorkspaceScope

__all__ = ['carries', 'scope_start', 'scope_step']

#: A scope's part, in the order walked: its agents and workflows (the name board_ballots.py's cursor gave it in
#: 7.451.00), its personas, its plans (the deployment's scope only) and (7.499.00) the engineering runs (where the run
#: walks them, with voc-engineering: engineering_actors.py ``actors_start``).
FIELDS_PART: Final = 'fields'
PERSONAS_PART: Final = 'personas'
PLANS_PART: Final = 'plans'
#: (8.00.00, G69) the flag rows the person edited, the deployment's scope only (flag_editors.py)
FLAGS_PART: Final = 'flags'
#: (8.00.00, W7b) the person's own conversations and personal memories, deleted (person_own_data.py)
OWN_PART: Final = 'own'
ENGINEERING_PART: Final = 'engineering'
#: (8.00.00, G70) the knowledge packs' people, last, so a part carried from before keeps its place
KNOWLEDGE_PART: Final = 'knowledge'
#: (8.00.00, stream R3D) a skill decision's typed note and the administrators' names (engineering_notes.py), after it
NOTES_PART: Final = 'notes'
_ORDER: Final = (FIELDS_PART, PERSONAS_PART, PLANS_PART, FLAGS_PART, OWN_PART, ENGINEERING_PART, KNOWLEDGE_PART,
                 NOTES_PART)
#: voc-projects in the walk's tables (handler.py ``_tables``, which names it by this literal; project_people.py's
#: ``STORE_PROJECTS`` is its phase's name, ``workspace_projects``, not this key).
STORE_PROJECTS: Final = 'projects'
#: The rows one step reads of a persona partition or of the person's plans listing.
PERSONAS_PAGE: Final = 100
_PERSONA_PREFIX: Final = 'PERSONA#'
_COPIED_FROM: Final = 'copied_from'
_COPIED_BY: Final = 'copied_by'
_PERSONA_READ: Final = {'ProjectionExpression': '#pk, #sk, #copy.#by',
                        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#copy': _COPIED_FROM, '#by': _COPIED_BY}}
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
               **tools: Unpack[engineering_actors.ActorTools]) -> dict[str, Any] | None:
    """One step of the scope's current walk (``carried``: one part, ``carries``); the scope's next part, None once its
    last walk is done. ``tools`` (engineering_actors.py ``ActorTools``): ``clock``, the wall clock the engineering
    runs' last month is read from; ``objects``, the engineering runs' object erasure; ``text`` (8.00.00, G70), the
    erased address's free-text rule, for the engineering runs' conversations, the knowledge packs' rejection
    reasons and (G90) the plans' text. A part of the wrong shape fails the job (ValueError)."""
    name, part = next(iter(carried.items()), ('', None))
    if len(carried) != 1 or name not in _ORDER:
        raise ValueError(_BAD_PART)
    if name == FIELDS_PART:
        moved = person_fields.agents_step(run, tables, scope, part, people, usernames, started)
    elif name == PERSONAS_PART:
        moved = _personas_step(run, tables, scope, part, people, started)
    elif name == PLANS_PART:
        moved = plan_approvers.plans_step(run, tables, scope, part, people, started, tools.get('text'))
    elif name == FLAGS_PART:
        moved = flag_editors.flags_step(run, tables, scope, part, people, started)
    elif name == OWN_PART:
        moved = person_own_data.own_step(run, tables, scope, part, people, started)
    elif name == ENGINEERING_PART:
        moved = engineering_actors.actors_step(run, tables, scope, part, people, started, **tools)
    elif name == KNOWLEDGE_PART:
        moved = engineering_knowledge.knowledge_step(run, tables, scope, part, people, started, tools.get('text'))
    else:
        moved = engineering_notes.notes_step(run, tables, scope, part, people, usernames, started, tools.get('text'))
    return ({name: moved} if moved is not None
            else _following(run, tables, scope, _ORDER.index(name), tools.get('clock', workspaces.utc_now)))


def _following(run: Mapping[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
               after: int, clock: Callable[[], datetime] = workspaces.utc_now) -> dict[str, Any] | None:
    """The first walk after the ``after``-th that applies to the scope, as its part; None when none does (the
    engineering runs' only where the run walks them, engineering_actors.py ``walks_here``: its own scope, and for the
    deployment's job each listed workspace's, 8.00.00 per workspace)."""
    starts = (lambda: person_fields.agents_start(tables), lambda: _personas_start(tables),
              lambda: plan_approvers.plans_start(tables, scope), lambda: flag_editors.flags_start(tables, scope),
              lambda: person_own_data.own_start(tables),
              lambda: engineering_actors.actors_start(run, tables, scope, clock),
              lambda: engineering_knowledge.knowledge_start(run, tables, scope),
              lambda: engineering_notes.notes_start(run, tables, scope))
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
