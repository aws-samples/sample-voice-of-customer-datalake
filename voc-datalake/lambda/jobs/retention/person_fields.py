"""voc-retention: an erasure by email takes the person's name off the rows that only record who did something
(VBF-2, TENETS.md D5; docs/multi-workspace.md "Erasure").

Some rows keep, beside what they hold, who saved or started them. Of those, Radar's (voc-radar, each scope's fixed
rows, shared/radar_keys.py):

- ``SETTINGS#radar`` / ``config`` and ``brands`` (a workspace's ``WS#{ws}#SETTINGS#radar``): ``updated_by``, the
  saver's username, or their ``sub`` when the request named no username (api/radar_handler.py ``_put_signed``);
- ``RADARSCAN`` / ``LAST`` (a workspace's ``WS#{ws}#RADARSCAN``): ``requested_by``, the ``sub`` of who asked for the
  latest scan ("Scan now"), empty for a scheduled one (jobs/radar_scan/handler.py); and (8.00.00, G71) ``LOCK``'s
  ``requested_by`` while a "Scan now" runs.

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
username; the saved ``sub`` still matches: TENETS.md D5's gap, as for the ballots' legacy labels). A "Scan now" the
person started that is still running when the walk passes its scope (8.00.00, G71): its ``LOCK`` is cleared before
``LAST``, and the scan puts ``LAST`` with its requester only in one transaction with a check that the lock still names
them (jobs/radar_scan/handler.py ``_put_last``), so a scan that ends after the walk writes ``LAST`` without them, and
one that ended before it is cleared from ``LAST`` here.

The audit trail (TENETS.md D4) is the walk's own: before the first REMOVE of a job, ``started`` puts the job's record
(board_ballots.py ``_started``: one record pair per job, naming nothing but the job and its legal basis), so a job
whose only change is a Radar field is recorded as one that changed something. The row itself keeps no marker and its
``updated_at`` stays: the field is gone, not replaced (D5 over D4: a marker would say that someone was erased there).

A scope's Radar rows are read by their keys, strongly consistent: four GetItems per scope (since 8.00.00 its lock's too), never a Query or a Scan.

Then (7.451.00, VBF-2 part b1) the scope's agents and workflows (voc-agents, in every build), one page a step
(``agents_start`` / ``agents_step``, the walk's cursor carrying the part): the scope's agents listing and each listed
agent's own partition (META, LOG#, RUN#), then its workflows listing and each workflow's (CURRENT, REV#), every row read
for its keys, its people fields (``_AGENT_FIELDS``) and the person keys of its nested maps (``_NESTED``: a run's
``decision``, a migration copy's ``migration_paused``) only. Each path that names the person is
cleared in its own update while it still holds the value read (``cleared``), so one that moved meanwhile is left and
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
lock to an agent with an owner).

A decided run's journal (7.498.00): a person's decision on a run is journalled as one line that begins with their
username (shared/agent_run_resume.py ``decided_summary``, ``DECIDED_LEADS``: "Closed by {username}: …", "{username}
decided: …"), on the run's own journal partition (``RUN#{run}`` / ``EVT#…``, a workspace's ``WS#{ws}#RUN#{run}``, which
the 7.433.00 migration's copies are). So each ``RUN#`` row an agent's partition page holds with a ``decision`` has its
journal read: the first ``JOURNALS_A_STEP`` decided runs of the page in the same step, their first page each (at most
``JOURNAL_PAGE`` events), so one step reads at most that many journal pages beside its partition page; each event for
its keys, ``kind`` and ``summary`` only. A longer journal, and the page's other decided runs, go on in the steps after,
one journal page a step (the part's ``journals``, before the next partition page). A ``decision`` event whose line begins with the person's username names "Team member" there
instead, the rest of the line kept, in one update conditioned on the line read; counted in
``agent_people_fields_cleared``. Matched by the username only (the line holds no sub; a cursor from before VBF-2 has
no username and reads no journal), so a run decided before the account was deleted keeps the name, as a revision's
saver does. Every other event is left, its text too.

Plan mode's approvers, the personas' copiers and (7.499.00) the engineering runs' actors: person_walks.py, after this
walk (an ended engineering run's own rows in voc-engineering: engineering_actors.py). Not reached: a run already under
way when the erasure lands (a plain run's next steps act as no one; an engineering run keeps the person as its
``actor`` / ``started_by`` until it ends, counted in ``engineering_runs_under_way`` for a rerun then); and a name
another line of a run's journal quotes (since 8.00.00 the projects walk takes the erased address itself out of every
event's summary, with or without an account: journal_text.py).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared.agent_ids import AGENT_ID_RE, WORKFLOW_ID_RE
from shared.agent_run_resume import DECIDED_LEADS
from shared.agents_store import (
    AGENTS_GSI_PK,
    AGENTS_INDEX,
    MAX_EVENT_SUMMARY_CHARS,
    META_SK,
    WORKFLOWS_GSI_PK,
    agent_key,
    is_run_id,
    listing_pk,
    workflow_current_key,
)
from shared.aws import is_conditional_check_failure
from shared.document_comments import TEAM_MEMBER_NAME
from shared.ingest_tables import table_view
from shared.plans_store import EVENT_SK_PREFIX
from shared.project_walk import checked_key, merged, query_page, sort_key
from shared.radar_keys import radar_settings_key, scan_key
from shared.retention import (
    AGENT_PEOPLE_FIELDS_COUNTER,
    AGENTS_TURNED_OFF_COUNTER,
    RADAR_PEOPLE_FIELDS_COUNTER,
    STORE_RADAR,
)
from shared.scoped_query import SK_BEGINS
from shared.ws_repo import WorkspaceScope, agent_run_pk

__all__ = ['agents_start', 'agents_step', 'clear_scope', 'cleared']

#: Each Radar row of a scope that records a person: (the row's key, its field). Every field is matched against the
#: person's subs and their own username alike: both are unique in the pool, so a match is always this person.
_RADAR_ROWS: Final = (
    (lambda scope: radar_settings_key('config', workspace=scope), 'updated_by'),
    (lambda scope: radar_settings_key('brands', workspace=scope), 'updated_by'),
    # (8.00.00, G71) A running "Scan now"'s lock before its outcome: the scan's outcome keeps its requester only while
    # the lock names them (jobs/radar_scan/handler.py ``_put_last``).
    (lambda scope: scan_key('LOCK', workspace=scope), 'requested_by'),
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
        if cleared(view, key, (field,), str(value)):
            workspaces.count(run, RADAR_PEOPLE_FIELDS_COUNTER)


# ── The agents and workflows (VBF-2 part b) ────────────────────────────────────────────────────────────────────────

#: The fields of an agent's or a workflow's partition that record a person (shared/agents_store.py): the agent's META
#: ``created_by`` / ``updated_by`` / ``paused_by``; its pause history written before 8.00.00 (LOG#) ``by`` /
#: ``username`` (since stream A4 a pause's history row is in the agent's audit partition, ``AUDIT#agent#<id>``, the
#: person by their sub alone, as every audit trail: not walked, the guard lets no role change it); its runs (RUN#)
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
#: pauser, the ``paused_by`` it moved off, kept for M3's opening to restore with the agent
#: (scripts/workspaces/migrate_open_writes.py ``turn_agents_on``).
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
#: An agents walk's part (its listing, its next listing page, whether that listing is done, the ids still to walk and
#: where the first one's partition resumes), and (7.498.00) its decided runs' journals still to walk.
_AGENTS_PART: Final = frozenset({'listing', 'from', 'listed', 'ids', 'at'})
_JOURNALS: Final = 'journals'
#: (7.498.00) The events one step reads of one decided run's journal, and the decided runs of one partition page whose
#: journal's first page that step reads beside it (the others' wait in the part's ``journals``, one page a step).
JOURNAL_PAGE: Final = 100
JOURNALS_A_STEP: Final = 10
#: A run's row in its agent's partition (``RUN#{run}``) and its journal's partition (the same words, the deployment's;
#: an event's sort key there: shared/plans_store.py ``EVENT_SK_PREFIX``).
_RUN_ROW: Final = re.compile(r'\ARUN#(.*)\Z', re.DOTALL)
#: The journal Query's projection: the keys, the event's kind and its line.
_JOURNAL_READ: Final = {'ProjectionExpression': '#pk, #sk, #kind, #summary',
                        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#kind': 'kind', '#summary': 'summary'}}
#: The kind of event a person's decision is journalled as (api/agents_handler.py's decision route; the runtime's own
#: lines of that kind name nobody, and never begin with a username).
_DECISION_EVENT: Final = 'decision'


def agents_start(tables: Mapping[str, Any]) -> dict[str, Any] | None:
    """The walk of a scope's agents and workflows, before its first step; None without voc-agents."""
    if tables.get(STORE_AGENTS) is None:
        return None
    return {'listing': 0, 'from': None, 'listed': False, 'ids': [], 'at': None}


def agents_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                people: Collection[str], usernames: Collection[str],
                started: Callable[[], None]) -> dict[str, Any] | None:
    """One page of the scope's agents-and-workflows walk from ``carried``: of a decided run's journal still to walk
    (7.498.00), of the current listing (the ids it names), or of the first listed id's own partition with the first
    journal page of each decided run on it, each row that names the person cleared (``started`` called first); the
    part for the next step, None once both listings are walked. A malformed part fails the job (ValueError)."""
    part = _checked_agents_part(carried)
    view = table_view(scope, tables[STORE_AGENTS])
    if _JOURNALS in part:
        first, *rest = part[_JOURNALS]
        following = _journal_page(run, view, scope, first['run'], first['at'], usernames, started)
        return _carrying(part, rest if following is None else [{**first, 'at': following}, *rest])
    listing, id_field, _, key_of = _LISTINGS[part['listing']]
    if part['ids']:
        partition = key_of(part['ids'][0], scope)['pk']
        projection, names = _projection()
        rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=AGENTS_PAGE,
                                     ProjectionExpression=projection, ExpressionAttributeNames=names)
        for row in rows:
            _clear_agent_row(run, view, row, people, usernames, started)
        journals = _decided_journals(run, view, scope, rows, usernames, started)
        if following is not None:
            return _carrying({**part, 'at': following}, journals)
        return _carrying({**part, 'ids': part['ids'][1:], 'at': None}, journals)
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
    cleared_paths = 0
    if owner is not None and _turned_off(view, key, *owner):
        if row.get('enabled') is True:
            workspaces.count(run, AGENTS_TURNED_OFF_COUNTER)
        # (the turn-off REMOVEd it with the pause: cleared, so counted, its own update saved)
        cleared_paths += matched.pop(('paused_by',), None) is not None
    cleared_paths += sum(cleared(view, key, path, value, TEAM_MEMBER_NAME if path in _LABEL_PATHS else None)
                         for path, value in matched.items())
    workspaces.count(run, AGENT_PEOPLE_FIELDS_COUNTER, cleared_paths)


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


def _carrying(part: Mapping[str, Any], journals: list[dict[str, Any]]) -> dict[str, Any]:
    """``part`` carrying ``journals``, the decided runs' journals still to walk (none: no ``journals`` at all)."""
    return {**{name: value for name, value in part.items() if name != _JOURNALS},
            **({_JOURNALS: journals} if journals else {})}


def _decided_journals(run: dict[str, Any], view: Any, scope: WorkspaceScope | None, rows: list[dict[str, Any]],
                      usernames: Collection[str], started: Callable[[], None]) -> list[dict[str, Any]]:
    """The first journal page of each of the first ``JOURNALS_A_STEP`` decided runs among ``rows`` (a ``RUN#`` row with a
    ``decision``) walked; the runs whose journals go on, each with the key its next page starts from (None: from its
    start, a decided run past that cap). Without a username, none is read."""
    if not usernames:
        return []
    decided = []
    for row in rows:
        listed = _RUN_ROW.match(str(row.get('sk') or ''))
        if listed and isinstance(row.get(_DECISION), Mapping) and is_run_id(listed[1]):
            decided.append(listed[1])
    going_on: list[dict[str, Any]] = []
    for run_id in decided[:JOURNALS_A_STEP]:
        following = _journal_page(run, view, scope, run_id, None, usernames, started)
        if following is not None:
            going_on.append({'run': run_id, 'at': following})
    return going_on + [{'run': run_id, 'at': None} for run_id in decided[JOURNALS_A_STEP:]]


def _journal_page(run: dict[str, Any], view: Any, scope: WorkspaceScope | None, run_id: str,
                  at: Mapping[str, Any] | None, usernames: Collection[str], started: Callable[[], None]) -> \
        dict[str, Any] | None:
    """One page of the run's journal events from ``at``, each decision line of the person's renamed; the key the next
    page starts from, None at its end."""
    partition = f'RUN#{run_id}' if scope is None else agent_run_pk(scope, run_id)
    rows, following = query_page(view, partition, at, ConsistentRead=True, Limit=JOURNAL_PAGE,
                                 **merged(sort_key(SK_BEGINS, {':sk': EVENT_SK_PREFIX}), _JOURNAL_READ))
    for row in rows:
        line = row.get('summary')
        renamed = _renamed(line, usernames) if row.get('kind') == _DECISION_EVENT else None
        if renamed is None:
            continue
        started()
        if cleared(view, {'pk': str(row['pk']), 'sk': str(row['sk'])}, ('summary',), str(line), renamed):
            workspaces.count(run, AGENT_PEOPLE_FIELDS_COUNTER)
    return following


def _renamed(line: object, usernames: Collection[str]) -> str | None:
    """A decision line that begins with one of ``usernames`` as its maker (``DECIDED_LEADS``), naming "Team member"
    there instead, the rest kept (cut to the journal's length); None for any other line."""
    if not isinstance(line, str):
        return None
    for lead in DECIDED_LEADS:
        for username in usernames:
            maker = lead.format(username)
            if line.startswith(maker):
                return (lead.format(TEAM_MEMBER_NAME) + line[len(maker):])[:MAX_EVENT_SUMMARY_CHARS]
    return None


def _checked_journals(carried: object) -> list[dict[str, Any]]:
    """A carried list of decided runs' journals still to walk (none: []), checked: at most a page of runs, each a run id
    and the key its next page starts from (None: its first page)."""
    if carried is None:
        return []
    if not isinstance(carried, list) or len(carried) > AGENTS_PAGE:
        raise ValueError(_BAD_AGENTS_PART)
    journals = []
    for entry in carried:
        if not isinstance(entry, Mapping) or set(entry) != {'run', 'at'} or not is_run_id(entry['run']):
            raise ValueError(_BAD_AGENTS_PART)
        journals.append({'run': str(entry['run']), 'at': checked_key(entry['at'])})
    return journals


def _checked_agents_part(carried: object) -> dict[str, Any]:
    """A carried agents walk part, checked (the listing's index, its next page, whether it is done, the ids still to
    walk, at most a page, each of its listing's id shape, and the row of the first one's partition to resume after;
    7.498.00: the decided runs' journals still to walk, ``_checked_journals``)."""
    if not isinstance(carried, Mapping) or frozenset(carried) - {_JOURNALS} != _AGENTS_PART:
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
    checked = {'listing': listing, 'from': checked_key(carried['from']), 'listed': carried['listed'],
               'ids': list(ids), 'at': checked_key(carried['at'])}
    return _carrying(checked, _checked_journals(carried.get(_JOURNALS)))


def cleared(view: Any, key: dict[str, str], path: tuple[str, ...], value: str, label: str | None = None) -> bool:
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
