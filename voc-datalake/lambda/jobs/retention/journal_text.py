"""voc-retention: an erasure by email takes the address out of the agents' run journals (8.01.00, G90; TENETS.md D5).

An agent run journals what each node did as one line per event (voc-agents, ``RUN#{run}`` / ``EVT#…``, a workspace's
``WS#{ws}#RUN#{run}``; shared/agents_store.py), a node's summary among them, which can quote a person's address (a
review it read, a reply it drafted). The journal is the run's history, so it stays: the address itself is taken out of
each event's ``summary`` (shared/erasure_redact.py: the literal, case-insensitive, becomes ``[removed]``; the line
around it stays), in one UpdateItem conditioned on the line read (an event changed meanwhile is read again, at most
``MAX_TRIES`` times, then the job fails, ``RowKeptChanging``: a rerun finishes, every step is idempotent). Each event
changed counts once in ``free_text_redacted``. Nothing records which event: the job's own row and audit carry the
count, as the people fields' walk does for a decision line (person_fields.py, which renames a decider's username at
the head of a line: matched by an account, this by the address, with or without one).

How the events are found, without a Scan, per scope the projects walk walks (project_people.py: the deployment's, then
each listed workspace's, or a workspace job's own), after its comment series: the scope's agents listing
(``gsi1-by-agents-listing``, ``AGENTS`` / ``WS#{ws}#AGENTS``, their ids), each agent's ``RUN#`` rows (their keys) and
each run's journal events (their keys and ``summary``), a page a step. IAM: the people fields' statements already
allow these reads and the ``summary`` update (lib/stacks/retention-people-fields.ts). Load: one Query per page of
agents, of each agent's runs and of each run's journal; an erasure by email reads every run's journal once.

The cursor's part (``PART``): the listing's next page and whether it is done, the agent ids still to walk and where the
first one's runs resume, the run ids still to read and where the first one's journal resumes.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.deidentify import MAX_TRIES, RowKeptChanging
from jobs.retention.engineering_lineage import STORE_AGENTS
from shared.agent_ids import AGENT_ID_RE
from shared.agents_store import AGENTS_GSI_PK, AGENTS_INDEX, MAX_EVENT_SUMMARY_CHARS, agent_key, is_run_id, listing_pk
from shared.aws import is_conditional_check_failure
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.plans_store import EVENT_SK_PREFIX
from shared.project_walk import ID_PAGE, checked_ids, checked_key, merged, query_page, sort_key
from shared.retention import FREE_TEXT_COUNTER
from shared.scoped_query import SK_BEGINS, SK_EQUALS
from shared.ws_repo import WorkspaceScope, agent_run_pk

__all__ = ['DONE', 'PART', 'applies', 'step']

#: The projects walk's cursor part of one scope's journals, and its mark once they are done.
PART: Final = 'run_journals'
DONE: Final = 'run_journals_done'
#: The events one step reads of a journal.
JOURNAL_PAGE: Final = 100
_RUN_SK_PREFIX: Final = 'RUN#'
_START: Final = {'from': None, 'listed': False, 'agents': [], 'at': None, 'runs': [], 'journal_at': None}
_KEYS: Final = {'ProjectionExpression': '#pk, #sk', 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'}}
_EVENTS: Final = {'ProjectionExpression': '#pk, #sk, #summary',
                  'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#summary': 'summary'}}


def applies(tables: Mapping[str, Any]) -> bool:
    """Whether the run reaches voc-agents (it is configured on the worker in every build)."""
    return tables.get(STORE_AGENTS) is not None


def step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
         redactor: LiteralRedactor) -> dict[str, Any] | None:
    """One step of the scope's journals from ``carried`` (None: the start): a journal page of the first listed run,
    else a page of the first listed agent's runs, else the listing's next page; the part for the next step, None once
    every journal is read. A part of the wrong shape fails the job (ValueError)."""
    part = _checked(carried)
    view = table_view(scope, tables[STORE_AGENTS])
    if part['runs']:
        return _runs_step(run, view, scope, part, redactor)
    if part['agents']:
        return _agents_step(view, scope, part)
    return None if part['listed'] else _listing_step(view, scope, part)


def _is_agent_id(value: str) -> bool:
    return AGENT_ID_RE.fullmatch(value) is not None


def _runs_step(run: dict[str, Any], view: Any, scope: WorkspaceScope | None, part: dict[str, Any],
               redactor: LiteralRedactor) -> dict[str, Any]:
    """A journal page of the first listed run; that run off the list once its journal is read."""
    runs = checked_ids(part['runs'], is_run_id, 'runs')
    following = _journal_page(run, view, scope, runs[0], part['journal_at'], redactor)
    if following is None:
        return {**part, 'runs': runs[1:], 'journal_at': None}
    return {**part, 'journal_at': following}


def _agents_step(view: Any, scope: WorkspaceScope | None, part: dict[str, Any]) -> dict[str, Any]:
    """A page of the first listed agent's ``RUN#`` rows (their keys): their run ids to read; that agent off the list
    once its runs are listed."""
    agents = checked_ids(part['agents'], _is_agent_id, 'agents')
    rows, following = query_page(view, agent_key(agents[0], workspace=scope)['pk'], part['at'], ConsistentRead=True,
                                 Limit=ID_PAGE, **merged(sort_key(SK_BEGINS, {':sk': _RUN_SK_PREFIX}), _KEYS))
    found = [str(row['sk']).removeprefix(_RUN_SK_PREFIX) for row in rows]
    moved = {**part, 'runs': [each for each in found if is_run_id(each)]}
    if following is not None:
        return {**moved, 'at': following}
    return {**moved, 'agents': agents[1:], 'at': None}


def _listing_step(view: Any, scope: WorkspaceScope | None, part: dict[str, Any]) -> dict[str, Any]:
    """The scope's next page of agents (the listing index, their ids)."""
    rows, following = query_page(view, listing_pk(AGENTS_GSI_PK, workspace=scope), part['from'],
                                 partition_attribute='gsi1pk', IndexName=AGENTS_INDEX, Limit=ID_PAGE,
                                 ProjectionExpression='#id', ExpressionAttributeNames={'#id': 'agent_id'})
    ids = [str(row['agent_id']) for row in rows if _is_agent_id(str(row.get('agent_id')))]
    return {**part, 'agents': ids, 'from': following, 'listed': following is None}


def _journal_page(run: dict[str, Any], view: Any, scope: WorkspaceScope | None, run_id: str,
                  at: Mapping[str, Any] | None, redactor: LiteralRedactor) -> dict[str, Any] | None:
    """One page of the run's journal events from ``at``, the address taken out of each summary that holds it; the key
    the next page starts from, None at its end."""
    partition = f'RUN#{run_id}' if scope is None else agent_run_pk(scope, run_id)
    rows, following = query_page(view, partition, at, ConsistentRead=True, Limit=JOURNAL_PAGE,
                                 **merged(sort_key(SK_BEGINS, {':sk': EVENT_SK_PREFIX}), _EVENTS))
    for row in rows:
        if _redact_event(view, row, redactor):
            workspaces.count(run, FREE_TEXT_COUNTER)
    return following


def _redact_event(view: Any, row: Mapping[str, Any], redactor: LiteralRedactor) -> bool:
    """The event's summary rewritten without the address while it is still the line read (read again when it changed,
    at most ``MAX_TRIES`` times); whether it was rewritten (False: it holds no address, or is gone)."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    current: Mapping[str, Any] = row
    for _try in range(MAX_TRIES):
        line = current.get('summary')
        if not isinstance(line, str) or not redactor.holds(line):
            return False
        if _rewritten(view, key, line, redactor.text(line, MAX_EVENT_SUMMARY_CHARS)[0]):
            return True
        rows, _ = query_page(view, key['pk'], None, ConsistentRead=True,
                             **merged(sort_key(SK_EQUALS, {':sk': key['sk']}), _EVENTS))
        if not rows:
            return False
        current = rows[0]
    if redactor.holds(current.get('summary')):
        raise RowKeptChanging('A journal event kept changing while an address was being erased from it')
    return False


def _rewritten(view: Any, key: dict[str, str], line: str, new: str) -> bool:
    """SET the event's ``summary`` to ``new`` while it is still ``line``; False when it changed or went meanwhile."""
    try:
        view.update_item(key, UpdateExpression='SET #summary = :new', ConditionExpression='#summary = :read',
                         ExpressionAttributeNames={'#summary': 'summary'},
                         ExpressionAttributeValues={':new': new, ':read': line})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    return True


def _checked(carried: object) -> dict[str, Any]:
    """A carried part (None: the start), checked: its keys, a flag and Query keys (``step`` checks the id pages);
    ValueError otherwise (a malformed run state)."""
    if carried is None:
        return dict(_START)
    if not isinstance(carried, Mapping) or set(carried) != set(_START) or not isinstance(carried['listed'], bool):
        raise ValueError('a carried journals walk is not one')
    return {**carried, 'from': checked_key(carried['from']), 'at': checked_key(carried['at']),
            'journal_at': checked_key(carried['journal_at'])}
