"""voc-retention: an erasure by email takes the person's name off the rows that only record who did something
(VBF-2, TENETS.md D5; docs/multi-workspace.md "Erasure").

Some rows keep, beside what they hold, who saved or started them. Of those, Radar's (voc-radar, each scope's fixed
rows, shared/radar_keys.py):

- ``SETTINGS#radar`` / ``config`` and ``brands`` (a workspace's ``WS#{ws}#SETTINGS#radar``): ``updated_by``, the
  saver's username, or their ``sub`` when the request named no username (api/radar_handler.py ``_put_signed``);
- ``RADARSCAN`` / ``LAST`` (a workspace's ``WS#{ws}#RADARSCAN``): ``requested_by``, the ``sub`` of who asked for the
  latest scan ("Scan now"), empty for a scheduled one (jobs/radar_scan/handler.py). ``LOCK`` names nobody.

Nothing reads either field back (the Radar page shows neither, api/radar_handler.py ``_SCAN_TEXT_FIELDS``), so the
erasure REMOVEs it, the row's other fields untouched, its times too (the page shows the scan's). Each REMOVE is one
UpdateItem conditioned on the field still naming the person, so a row saved again since its read (by anyone) is left
as it is now, and a repeat after a hand-over changes nothing.

The person is the address's verified account as the prioritization ballots' walk resolves it (board_ballots.py, which
calls ``clear_scope`` once per scope it walks, when that scope's board is done: the deployment's, then every workspace
the platform lists, or a workspace's own job's one): its ``sub`` (saved before anything is erased) and its username
(carried in that walk's cursor only, never saved). Both are unique in the user pool, so a namesake is never taken for
the person; the directory ``name`` is never compared. A row whose ``updated_by`` is the username of an account deleted
before an erasure of this walk reached it is not reached, a rerun after the deletion included (no account, no
username; the saved ``sub`` still matches: TENETS.md D5's gap, as for the ballots' legacy labels). Nor is a "Scan
now" the person started that is still running when the walk passes its scope: the scan puts ``LAST`` whole when it
ends (jobs/radar_scan/handler.py ``_record``), ``requested_by`` included, so the erasure is rerun once it has ended.

The audit trail (TENETS.md D4) is the walk's own: before the first REMOVE of a job, ``started`` puts the job's record
(board_ballots.py ``_started``: one record pair per job, naming nothing but the job and its legal basis), so a job
whose only change is a Radar field is recorded as one that changed something. The row itself keeps no marker and its
``updated_at`` stays: the field is gone, not replaced (D5 over D4: a marker would say that someone was erased there).

A scope's Radar rows are read by their keys, strongly consistent: three GetItems per scope, never a Query or a Scan.

Then (7.451.00, VBF-2 part b1) the scope's agents and workflows (voc-agents, in every build), one page a step
(``agents_start`` / ``agents_step``, the walk's cursor carrying the part): the scope's agents listing and each listed
agent's own partition (META, LOG#, RUN#), then its workflows listing and each workflow's (CURRENT, REV#), every row read
for its keys, its people fields (``_AGENT_FIELDS``) and the person keys of its nested maps (``_NESTED``: a run's
``decision``, a migration copy's ``migration_paused``) only. Each path that names the person is
cleared in its own update while it still holds the value read (``_cleared``), so one that moved meanwhile is left and
the others still go: an id is REMOVEd; a name a view shows (``_LABEL_PATHS``) becomes "Team member", so no view reads
a missing name as another state (a revision without a saver reads as the built-in template's).

An agent runs as its owner (``owner_sub``, and an engineering agent's ``owner_username``), and Run now still runs a
paused agent, so (7.462.00, part b2) an agent META whose ``owner_sub`` is the person (or, with no ``owner_sub``,
whose ``owner_username`` is) is turned off in one update while it still names them (``_turned_off``): ``enabled``
and ``paused`` false, ``owner_sub``, ``owner_username``, ``paused_at`` and ``paused_by`` REMOVEd (an agent that is
off is not paused, 7.52.00; no LOG row is written), counted in ``agents_turned_off`` when it was on. A stale
``owner_username`` beside another person's ``owner_sub`` is only REMOVEd: that agent runs as its owner and stays on.
The administrator who turns such an agent on again becomes its owner (api/agents_handler.py
``_owner_when_turned_on``; an engineering agent takes its enabler as before), and no run of an ownerless agent starts
meanwhile (Run now and a decided run's resume: 409 ``OWNER_FIRST``; shared/agents_store.py ``start_run`` holds its
lock to an agent with an owner). Not reached here: a run already under way when the erasure lands (a plain run's next
steps act as no one; an engineering run keeps the person as its ``actor`` / ``started_by`` until it ends); plan mode's
approvers (shared/plans_store.py); and a run journal's free text (``RUN#{run}``'s events).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared.agent_ids import AGENT_ID_RE, WORKFLOW_ID_RE
from shared.agents_store import (
    AGENTS_GSI_PK,
    AGENTS_INDEX,
    META_SK,
    WORKFLOWS_GSI_PK,
    agent_key,
    listing_pk,
    workflow_current_key,
)
from shared.aws import is_conditional_check_failure
from shared.document_comments import TEAM_MEMBER_NAME
from shared.ingest_tables import table_view
from shared.project_walk import checked_key, query_page
from shared.radar_keys import radar_settings_key, scan_key
from shared.retention import (
    AGENT_PEOPLE_FIELDS_COUNTER,
    AGENTS_TURNED_OFF_COUNTER,
    RADAR_PEOPLE_FIELDS_COUNTER,
    STORE_RADAR,
)
from shared.ws_repo import WorkspaceScope

__all__ = ['agents_start', 'agents_step', 'clear_scope']

#: Each Radar row of a scope that records a person: (the row's key, its field). Every field is matched against the
#: person's subs and their own username alike: both are unique in the pool, so a match is always this person.
_RADAR_ROWS: Final = (
    (lambda scope: radar_settings_key('config', workspace=scope), 'updated_by'),
    (lambda scope: radar_settings_key('brands', workspace=scope), 'updated_by'),
    (lambda scope: scan_key('LAST', workspace=scope), 'requested_by'),
)


def clear_scope(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
                people: Collection[str], usernames: Collection[str], started: Callable[[], None]) -> None:
    """Take the person (``people``: their subs; ``usernames``: their account's) off each of ``scope``'s Radar rows
    that names them, ``started`` called before each change (the job's record, put once); a cleared field counted
    (``radar_people_fields_cleared``). Without voc-radar, nothing."""
    radar = tables.get(STORE_RADAR)
    if radar is None or not people:
        return
    view = table_view(scope, radar)
    for key_of, field in _RADAR_ROWS:
        key = key_of(scope)
        item = view.get_item(key, ConsistentRead=True).get('Item') or {}
        value = item.get(field)
        if not _names_the_person(value, people, usernames):
            continue
        started()
        if _cleared(view, key, (field,), str(value)):
            workspaces.count(run, RADAR_PEOPLE_FIELDS_COUNTER)


# ── The agents and workflows (VBF-2 part b) ────────────────────────────────────────────────────────────────────────

#: The fields of an agent's or a workflow's partition that record a person (shared/agents_store.py): the agent's META
#: ``created_by`` / ``updated_by`` / ``paused_by``; its pause history (LOG#) ``by`` / ``username``; its runs (RUN#)
#: ``requested_by``; the workflow's CURRENT ``created_by`` / ``updated_by_username`` / ``archived_by`` and, copied
#: from its latest revision, ``saved_by`` / ``saved_by_username``, as each revision (REV#) holds them. Every row read
#: is matched against all of them: a match is a value equal to the person's ``sub`` or username, both unique in the
#: pool, so it is always this person.
_AGENT_FIELDS: Final = ('created_by', 'updated_by', 'paused_by', 'by', 'username', 'requested_by',
                        'updated_by_username', 'archived_by', 'saved_by', 'saved_by_username')
#: A run's ``requested_by`` is a ``sub`` or the heartbeat's literal ``heartbeat`` (agents/notices.py), never a
#: username: it is matched against the subs alone, so an account named ``heartbeat`` never takes the scheduled runs.
_SUB_ONLY: Final = frozenset({('requested_by',)})
#: The maps whose keys name a person, and those keys: a run's human decision (shared/agent_run_resume.py
#: ``decision_record``, on the RUN# row): who decided; and (7.452.00) a migration copy's ``migration_paused``
#: (scripts/workspaces/migration_agents.py ``_copied_off``, on default's copy of an agent that was on and paused): its
#: pauser, the ``paused_by`` it moved off, kept for 3g3-r to restore with the agent (not built yet).
_DECISION: Final = 'decision'
_MIGRATION_PAUSED: Final = 'migration_paused'
_NESTED: Final = ((_DECISION, ('by_sub', 'by_username')), (_MIGRATION_PAUSED, ('by',)))
#: The paths the views show as a name (the agent's pauser, its history's, a workflow's and a revision's saver, a
#: decision's maker): set to "Team member" (shared/document_comments.py ``TEAM_MEMBER_NAME``, as the prioritization
#: setup's editor), so a view never reads a missing name as something else (a revision without a saver is the
#: built-in template's, frontend WorkflowHistory.tsx). A workflow's ``archived_by`` too, though never served: the
#: archive writes it ``if_not_exists`` (shared/agents_store.py ``archive_workflow``), so a removed one would let a
#: repeat archive record another archiver against the first one's time. A copy's ``migration_paused.by`` too: the
#: pauser's name, kept to be restored as ``paused_by``. Every other path is an id, REMOVEd.
_LABEL_PATHS: Final = frozenset({('paused_by',), ('username',), ('updated_by_username',), ('saved_by_username',),
                                 ('archived_by',), (_DECISION, 'by_username'), (_MIGRATION_PAUSED, 'by')})
#: (7.462.00, part b2) Who an agent runs as, on its META (agents/principal.py ``agent_claims``): ``owner_sub``, and
#: an engineering agent's ``owner_username`` beside it (api/agents_handler.py ``_run_as``; read by
#: agents/heartbeat/engineering.py and engineering/readiness_aws.py). Not cleared one by one: an agent its owner's
#: erasure reaches is turned off with them (``_turned_off``); and whether it was on (``enabled``), for the count.
_OWNER_FIELDS: Final = ('owner_sub', 'owner_username', 'enabled')
#: Every path a partition's rows are read for (the projection), beside the keys: of a nested map only the keys that
#: name a person, never a decision's note.
_PROJECTED: Final = (*((field,) for field in (*_AGENT_FIELDS, *_OWNER_FIELDS)),
                     *((name, key) for name, keys in _NESTED for key in keys))
#: The listings walked in each scope, in order: (the gsi1 listing, the id attribute, the id's pattern, its key).
_LISTINGS: Final = (
    (AGENTS_GSI_PK, 'agent_id', AGENT_ID_RE, lambda row_id, scope: agent_key(row_id, workspace=scope)),
    (WORKFLOWS_GSI_PK, 'workflow_id', WORKFLOW_ID_RE,
     lambda row_id, scope: workflow_current_key(row_id, workspace=scope)),
)
#: The rows one step reads: of a listing, or of one agent's or workflow's partition.
AGENTS_PAGE: Final = 100
_BAD_AGENTS_PART: Final = 'a carried agents walk is not one'


def agents_start(tables: Mapping[str, Any]) -> dict[str, Any] | None:
    """The walk of a scope's agents and workflows, before its first step; None without voc-agents."""
    if tables.get(STORE_AGENTS) is None:
        return None
    return {'listing': 0, 'from': None, 'listed': False, 'ids': [], 'at': None}


def agents_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                people: Collection[str], usernames: Collection[str],
                started: Callable[[], None]) -> dict[str, Any] | None:
    """One page of the scope's agents-and-workflows walk from ``carried``: of the current listing (the ids it names),
    or of the first listed id's own partition, each row that names the person cleared (``started`` called first); the
    part for the next step, None once both listings are walked. A malformed part fails the job (ValueError)."""
    part = _checked_agents_part(carried)
    view = table_view(scope, tables[STORE_AGENTS])
    listing, id_field, _, key_of = _LISTINGS[part['listing']]
    if part['ids']:
        partition = key_of(part['ids'][0], scope)['pk']
        projection, names = _projection()
        rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=AGENTS_PAGE,
                                     ProjectionExpression=projection, ExpressionAttributeNames=names)
        for row in rows:
            _clear_agent_row(run, view, row, people, usernames, started)
        if following is not None:
            return {**part, 'at': following}
        return {**part, 'ids': part['ids'][1:], 'at': None}
    if not part['listed']:
        rows, following = query_page(view, listing_pk(listing, workspace=scope), part['from'],
                                     partition_attribute='gsi1pk', IndexName=AGENTS_INDEX, Limit=AGENTS_PAGE,
                                     ProjectionExpression='#id', ExpressionAttributeNames={'#id': id_field})
        ids = [str(row[id_field]) for row in rows if _LISTINGS[part['listing']][2].fullmatch(str(row.get(id_field)))]
        return {**part, 'ids': ids, 'from': following, 'listed': following is None}
    if part['listing'] + 1 < len(_LISTINGS):
        return {'listing': part['listing'] + 1, 'from': None, 'listed': False, 'ids': [], 'at': None}
    return None


def _projection() -> tuple[str, dict[str, str]]:
    """The partition Query's ``ProjectionExpression`` and its names: the keys, every people field, and of each nested
    map its person keys only (nested paths, so a decision's note is never read)."""
    names = {'#pk': 'pk', '#sk': 'sk'}
    paths = ['#pk', '#sk']
    maps = {name: f'#m{n}' for n, (name, _) in enumerate(_NESTED)}
    for n, path in enumerate(_PROJECTED):
        names[f'#f{n}'] = path[-1]
        if len(path) == 1:
            paths.append(f'#f{n}')
        else:
            names[maps[path[0]]] = path[0]
            paths.append(f'{maps[path[0]]}.#f{n}')
    return ', '.join(paths), names


def _names_the_person(value: object, people: Collection[str], usernames: Collection[str]) -> bool:
    return isinstance(value, str) and bool(value) and (value in people or value in usernames)


def _matched_paths(row: Mapping[str, Any], people: Collection[str],
                   usernames: Collection[str]) -> dict[tuple[str, ...], str]:
    """The row's attribute paths that name the person, and the value read at each (a sub-only path by the subs)."""
    found: dict[tuple[str, ...], object] = {(field,): row.get(field) for field in _AGENT_FIELDS}
    for name, keys in _NESTED:
        nested = row.get(name)
        if isinstance(nested, Mapping):
            found.update({(name, key): nested.get(key) for key in keys})
    return {path: str(value) for path, value in found.items()
            if _names_the_person(value, people, () if path in _SUB_ONLY else usernames)}


def _clear_agent_row(run: dict[str, Any], view: Any, row: Mapping[str, Any], people: Collection[str],
                     usernames: Collection[str], started: Callable[[], None]) -> None:
    """An agent META the person owns turned off first (``_turned_off``; counted in ``agents_turned_off`` when it was
    on); then each of the row's paths that names the person cleared, in its own update while it still does: a shown
    name set to "Team member", an id REMOVEd; each counted (``agent_people_fields_cleared``). A stale
    ``owner_username`` beside another person's ``owner_sub`` is only REMOVEd: that agent runs as its owner."""
    matched = _matched_paths(row, people, usernames)
    owner = _owner_read(row, people, usernames)
    if owner is None and row.get('sk') == META_SK and _names_the_person(row.get('owner_username'), (), usernames):
        matched[('owner_username',)] = str(row['owner_username'])
    if not matched and owner is None:
        return
    started()
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    cleared = 0
    if owner is not None and _turned_off(view, key, *owner):
        if row.get('enabled') is True:
            workspaces.count(run, AGENTS_TURNED_OFF_COUNTER)
        # (the turn-off REMOVEd it with the pause: cleared, so counted, its own update saved)
        cleared += matched.pop(('paused_by',), None) is not None
    cleared += sum(_cleared(view, key, path, value, TEAM_MEMBER_NAME if path in _LABEL_PATHS else None)
                   for path, value in matched.items())
    workspaces.count(run, AGENT_PEOPLE_FIELDS_COUNTER, cleared)


def _owner_read(row: Mapping[str, Any], people: Collection[str],
                usernames: Collection[str]) -> tuple[str, str] | None:
    """An agent META's owner field that names the person, and the value read there: ``owner_sub`` by the subs (it is
    one), else, on an agent with no ``owner_sub``, ``owner_username`` by the username; None for another row or
    another owner (an ``owner_sub`` naming someone else wins over a stale ``owner_username``: the agent runs as it)."""
    if row.get('sk') != META_SK:
        return None
    owner_sub = row.get('owner_sub')
    if _names_the_person(owner_sub, people, ()):
        return 'owner_sub', str(owner_sub)
    if not owner_sub and _names_the_person(row.get('owner_username'), (), usernames):
        return 'owner_username', str(row['owner_username'])
    return None


def _turned_off(view: Any, key: dict[str, str], field: str, value: str) -> bool:
    """The agent at ``key`` turned off and ownerless while its ``field`` still holds ``value``, the owner read: SET
    ``enabled`` and ``paused`` false, REMOVE ``owner_sub``, ``owner_username``, ``paused_at``, ``paused_by`` (an agent
    that is off is not paused, 7.52.00), no row made; False when its owner moved meanwhile (another's now: by
    ``owner_username``, only while the agent still has no ``owner_sub``: missing, null or empty)."""
    names = {'#enabled': 'enabled', '#paused': 'paused', '#owner': 'owner_sub', '#owner_name': 'owner_username',
             '#paused_at': 'paused_at', '#paused_by': 'paused_by'}
    values: dict[str, Any] = {':false': False, ':read': value}
    condition = '#owner = :read'
    if field != 'owner_sub':
        condition = ('#owner_name = :read AND (attribute_not_exists(#owner) OR attribute_type(#owner, :null) '
                     'OR #owner = :empty)')
        values.update({':null': 'NULL', ':empty': ''})
    try:
        view.update_item(key, UpdateExpression=('SET #enabled = :false, #paused = :false '
                                                'REMOVE #owner, #owner_name, #paused_at, #paused_by'),
                         ConditionExpression=condition, ExpressionAttributeNames=names,
                         ExpressionAttributeValues=values)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    return True


def _checked_agents_part(carried: object) -> dict[str, Any]:
    """A carried agents walk part, checked (the listing's index, its next page, whether it is done, the ids still to
    walk, at most a page, each of its listing's id shape, and the row of the first one's partition to resume after)."""
    if not isinstance(carried, Mapping) or set(carried) != {'listing', 'from', 'listed', 'ids', 'at'}:
        raise ValueError(_BAD_AGENTS_PART)
    listing = carried['listing']
    if not isinstance(listing, int) or isinstance(listing, bool) or not 0 <= listing < len(_LISTINGS):
        raise ValueError(_BAD_AGENTS_PART)
    ids = carried['ids']
    pattern = _LISTINGS[listing][2]
    if not isinstance(ids, list) or len(ids) > AGENTS_PAGE or not all(
            isinstance(each, str) and pattern.fullmatch(each) for each in ids):
        raise ValueError(_BAD_AGENTS_PART)
    if not isinstance(carried['listed'], bool):
        raise ValueError(_BAD_AGENTS_PART)
    return {'listing': listing, 'from': checked_key(carried['from']), 'listed': carried['listed'], 'ids': list(ids),
            'at': checked_key(carried['at'])}


def _cleared(view: Any, key: dict[str, str], path: tuple[str, ...], value: str, label: str | None = None) -> bool:
    """The attribute ``path`` of the row at ``key`` REMOVEd (or, given ``label``, set to it) while it still holds
    ``value``, the one read; False when it no longer does (saved again meanwhile, or the row is gone: nothing is
    written then, and no row is made)."""
    names = {f'#p{depth}': part for depth, part in enumerate(path)}
    target = '.'.join(names)
    values: dict[str, str] = {':read': value}
    expression = f'REMOVE {target}'
    if label is not None:
        values[':label'] = label
        expression = f'SET {target} = :label'
    try:
        view.update_item(key, UpdateExpression=expression, ConditionExpression=f'{target} = :read',
                         ExpressionAttributeNames=names, ExpressionAttributeValues=values)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    return True
