"""A workspace's agents and workflows in its export (7.80.00, docs/multi-workspace.md, the project plan 3g3-a).

* ``agents_workflows``: voc-agents' registry of the workspace's partitions, ``WS#{ws}#AGENT_REGISTRY`` (shared/ws_repo.py
  ``agent_registry_pk``: one row per agent and per workflow, and since 3g3-c per engineering setting, written in the
  same transaction as its first row (a setting's: in each save's); a page
  of at most ``REGISTRY_PAGE`` rows, strongly consistent), then each listed partition by its listed row kinds only,
  each by its own key condition (a kind a later release adds is never read until it is listed here):

  - an agent's ``WS#{ws}#AGENT#{id}``: its ``META`` (``AGENT_FIELDS``), its pause and resume history, ``LOG#``
    (``LOG_FIELDS``: the rows written before 8.00.00 in that partition, and since stream A4's those in the agent's
    audit partition, ``WS#{ws}#AUDIT#agent#{id}``, shared/ws_repo.py ``agent_history_pk``, read last), and (W6c,
    7.617.00) its runs, ``RUN#{run}`` (``RUN_FIELDS``);
  - (W6c) a run's journal, ``WS#{ws}#RUN#{run}`` (listed ``RUN#{run}``, put by the run's start): its events, ``EVT#``
    (``RUN_EVENT_FIELDS``), and its crew's transcript, ``MATE#`` (``MATE_FIELDS``), the messages the run's roles
    exchanged;
  - a workflow's ``WS#{ws}#WORKFLOW#{id}``: its ``CURRENT`` row (``CURRENT_FIELDS``) and every saved revision, ``REV#``
    (``REVISION_FIELDS``);
  - (3g3-c) the engineering agents' hard cap, ``WS#{ws}#SETTINGS#engineering``: its ``HARD_CAP`` row
    (``HARD_CAP_FIELDS``), and the setup guide's progress, ``WS#{ws}#SETTINGS#engineering_setup``: its ``config`` row
    (``SETUP_FIELDS``), each with its history, ``LOG#`` (``SETTINGS_LOG_FIELDS``: the rows written before 8.00.00 in
    that partition, and since stream A3's those in the setting's audit partition,
    ``WS#{ws}#AUDIT#engineering#settings#{which}``, shared/ws_repo.py ``engineering_settings_history_pk``, read last:
    the one kind read outside its listed partition); since 8.00.00 (W7d) in the same
    partition its roles' model choices, ``ROLE_MODELS`` (engineering/settings.py: an attribute per role that has one,
    ``model:<role>`` with ``at:<role>`` and ``by:<role>``, kept only for the catalog's roles, ``ROLE_MODEL_FIELDS``),
    and its judgement seats' Fable switch, ``JUDGEMENT_FABLE`` (``FABLE_FIELDS``). Never its Kiro key's state, its
    models listing's lock or its engineering audit (``KIRO_KEY``, ``KIRO_MODELS``, rows written before 8.00.00 under
    ``AUDIT#`` sort keys; since then ``WS#{ws}#AUDIT#engineering``, in no registry: entities.py ``NOT_EXPORTED``
    ``engineering_kiro_key``). An administrator's name on them (``updated_by``, a history row's ``by``) is a member's,
    the workspace's own collaboration data.

  Each row with only the fields it lists: what the agents API serves of it, plus its key. So never an index key
  (``gsi1pk``, ``gsi1sk``), the run lock (``active_run_id``), a counter (``runs_*``, ``scheduled_*``, ``month_*``), the
  heartbeat's trigger state or skip reason, an engineering agent's settings (``engineering``, left out of its row since
  8.00.00 gave every workspace its own engineering agents; their own rows are engineering.py's), nor
  a saver's or archiver's sub on a workflow (``saved_by``, ``created_by``, ``archived_by``, which the API never
  serves). An agent's ``owner_sub``, ``created_by``, ``updated_by`` and ``paused_by`` and a history row's ``by`` are
  members' ids, the workspace's own collaboration data, as the project entities carry them.

A registry row of another shape (a later release's) is skipped and counted (``agents.registry_rows_skipped``); a
plan's (``PLAN#{id}``, W6b) is the ``plans`` entity's (plans.py), and the default agent's seed marker (``SEED#…``,
8.00.00) is skipped silently. Since W1 (7.617.00) a workspace's runs are written
in it, so since W6c they are exported: a run's row with the fields its view serves, its state (``context``, its
steps and loop rounds, the branches done and pending), who started it and its decision; never its index keys, its
execution's ARN, its counters' sequence, its model profile, its polling and resume bookkeeping (``RUN_LEFT_OUT``).

The cursor carries the registry's key (``reg``, ``reg_done``), the listed entries still to do (``todo``, one page of
at most ``REGISTRY_PAGE``), which listed row kind it is in (``part``) and the Query's key (``start``), each checked as
it is read (``check_cursor``: a malformed one fails the job as a malformed run state).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.pages import Page, items, last_key, listed_kind_page, sort_key, start
from shared import plans_store
from shared.agent_ids import AGENT_ID_RE, RUN_ID_RE, WORKFLOW_ID_RE
from shared.agent_seed import WORKSPACE_SEED_SK_PREFIX
from shared.workflow_engineering import ENGINEERING_ROLES
from shared.ws_repo import (
    ENGINEERING_SETTINGS,
    WorkspaceScope,
    WorkspaceTable,
    agent_history_pk,
    agent_pk,
    agent_registry_pk,
    agent_run_pk,
    engineering_settings_history_pk,
    engineering_settings_pk,
    workflow_pk,
)

__all__ = ['ENTITIES', 'RUN_LEFT_OUT', 'SKIPPED', 'AgentsSource', 'check_cursor']

ENTITIES: Final = ('agents_workflows',)
#: The registry rows one page reads at most (the cursor carries them).
REGISTRY_PAGE: Final = 100
#: The count of the registry rows of a shape this release does not list.
SKIPPED: Final = 'agents_registry_skipped'
#: An agent: the agents API's view of it (shared/agents_store.py ``agent_view``, without its derived ``stats``) and
#: its key.
AGENT_FIELDS: Final = (
    'pk', 'sk', 'agent_id', 'name', 'description', 'enabled', 'owner_sub', 'scope', 'instructions', 'personas',
    'triggers', 'models', 'output', 'workflow_id', 'budget', 'status', 'created_by', 'created_at', 'updated_by',
    'updated_at', 'paused', 'paused_at', 'paused_by', 'gate_decider',
)
#: A pause or resume history row (``set_paused``): who, when, what and through what (a row written before 8.00.00
#: also keeps the person's ``username``; since stream A4 a row names them by their sub, ``by``, alone).
LOG_FIELDS: Final = ('pk', 'sk', 'event', 'at', 'via', 'by', 'username')
#: (W6c) A run: the agents API's ``run_view`` fields as stored (with its ``needs_human`` stop and its ``decision``),
#: who started it, the workspace it ran in, its state (``context``, ``steps``, ``loop_rounds``, the branches done and
#: pending), and its key.
RUN_FIELDS: Final = (
    'pk', 'sk', 'run_id', 'agent_id', 'status', 'trigger', 'trigger_detail', 'requested_by', 'started_at',
    'finished_at', 'project_id', 'current_node_id', 'model_calls', 'error', 'workflow_id', 'workflow_revision', 'kind',
    'engineering_run_id', 'issue', 'prd', 'feedback_count', 'expansion', 'needs_human', 'decision', 'workspace_id',
    'context', 'steps', 'loop_rounds', 'pending_nodes', 'done_nodes',
    # (8.00.00) The AI judge's last record, the gates it decided, its another-round decisions and calls.
    'judge', 'judge_decisions', 'judge_rounds', 'judge_calls',
)
#: What a run's writers set that the export leaves out, each decided: the active listing's keys, the journal's and the
#: transcript's sequence counters, the execution's ARN, the starter's model profile, the conductor's polling and the
#: resume it carries between a stop and a decision, the web search's running count.
RUN_LEFT_OUT: Final = frozenset({'gsi1pk', 'gsi1sk', 'event_seq', 'mate_seq', 'execution_arn', 'model_profile',
                                 'poll_attempts', 'resume', 'resume_count', 'web_queries'})
#: (W6c) A run's journal event: what happened, when, at which node, by which role, with its technical line.
RUN_EVENT_FIELDS: Final = ('pk', 'sk', 'run_id', 'seq', 'at', 'kind', 'summary', 'node_id', 'role', 'ref', 'detail',
                           'methodology', 'judge')
#: (W6c) One message of the run's crew transcript: which role, at which node, which way, and its text.
MATE_FIELDS: Final = ('pk', 'sk', 'seq', 'at', 'role', 'node_id', 'direction', 'text')
#: A workflow's current row: the API's ``workflow_view`` fields as stored, and its key.
CURRENT_FIELDS: Final = (
    'pk', 'sk', 'workflow_id', 'slug', 'name', 'description', 'revision', 'definition', 'derived_from', 'created_at',
    'updated_at', 'updated_by_username', 'status',
)
#: A saved revision: the API's ``_revision_view`` fields as stored, and its key.
REVISION_FIELDS: Final = ('pk', 'sk', 'workflow_id', 'revision', 'name', 'definition', 'saved_at', 'saved_by_username')
#: The engineering hard cap's row (engineering/settings.py ``HardCap``): what the agents API serves of it, and its key.
HARD_CAP_FIELDS: Final = ('pk', 'sk', 'hard_cap', 'updated_at', 'updated_by')
#: The setup guide's row (shared/agents_engineering_setup_routes.py ``setup_view``), and its key.
SETUP_FIELDS: Final = ('pk', 'sk', 'steps', 'intro', 'revision', 'updated_at', 'updated_by')
#: An engineering setting's history row: what changed (since W7d a role's model, ``role_model``), who and when.
SETTINGS_LOG_FIELDS: Final = ('pk', 'sk', 'hard_cap', 'steps', 'intro', 'revision', 'role_model', 'by', 'at')
#: (W7d) The roles' model choices' row (engineering/settings.py ``ROLE_MODELS_KEY``): each catalog role's choice, when
#: and by whom (``model:``, ``at:``, ``by:`` before the role's id, shared/workflow_engineering.py ``ENGINEERING_ROLES``),
#: and its key; an attribute of any other name (a role the catalog no longer has, a later field) is left out.
ROLE_MODEL_PREFIXES: Final = ('model:', 'at:', 'by:')
ROLE_MODEL_FIELDS: Final = ('pk', 'sk', *(f'{prefix}{role}' for role in ENGINEERING_ROLES for prefix in ROLE_MODEL_PREFIXES))
#: (W7d) The judgement seats' Fable switch (engineering/judgement_fable.py ``Setting``): on or off, who set it and when.
FABLE_FIELDS: Final = ('pk', 'sk', 'on', 'by', 'at')
_Kinds = tuple[tuple[dict[str, Any], tuple[str, ...]], ...]
_HISTORY: Final = sort_key('begins_with(#sk, :sk)', {':sk': 'LOG#'})
#: The registry rows of the workspace's seed markers (shared/agent_seed.py ``marker_key``, 8.00.00: ``SEED#<automation>``,
#: put by its own seeding or copied by the move into default from the deployment's ``AGENTSEED…``): whether a seed ran,
#: nothing a person made, so each is skipped silently (never counted as a row of another shape).
SEED_SK_PREFIX: Final = WORKSPACE_SEED_SK_PREFIX
#: (8.00.00, stream A3) A setting's history written since, in its audit partition: its entry's last kind (after the
#: others, so a cursor carried across the release keeps naming the kind it named), read there (``_partition``).
_AUDIT_HISTORY: Final = (_HISTORY, SETTINGS_LOG_FIELDS)
#: (8.00.00, stream A4) An agent's pause and resume history written since, in its audit partition: the agent entry's
#: last kind, the same way (``_partition``).
_AGENT_AUDIT_HISTORY: Final = (_HISTORY, LOG_FIELDS)
#: Each listed partition's row kinds, in order: the sort condition and its values, and the fields kept.
_KINDS: Final[Mapping[str, _Kinds]] = {
    'AGENT': ((sort_key('#sk = :sk', {':sk': 'META'}), AGENT_FIELDS),
              (sort_key('begins_with(#sk, :sk)', {':sk': 'LOG#'}), LOG_FIELDS),
              (sort_key('begins_with(#sk, :sk)', {':sk': 'RUN#'}), RUN_FIELDS),
              _AGENT_AUDIT_HISTORY),
    'RUN': ((sort_key('begins_with(#sk, :sk)', {':sk': 'EVT#'}), RUN_EVENT_FIELDS),
            (sort_key('begins_with(#sk, :sk)', {':sk': 'MATE#'}), MATE_FIELDS)),
    'WORKFLOW': ((sort_key('#sk = :sk', {':sk': 'CURRENT'}), CURRENT_FIELDS),
                 (sort_key('begins_with(#sk, :sk)', {':sk': 'REV#'}), REVISION_FIELDS)),
    # (W7d: the roles' models and the Fable switch after the history, so a cursor carried across the release keeps
    # naming the kind it named)
    'ENGINEERING#engineering': ((sort_key('#sk = :sk', {':sk': 'HARD_CAP'}), HARD_CAP_FIELDS),
                             (_HISTORY, SETTINGS_LOG_FIELDS),
                             (sort_key('#sk = :sk', {':sk': 'ROLE_MODELS'}), ROLE_MODEL_FIELDS),
                             (sort_key('#sk = :sk', {':sk': 'JUDGEMENT_FABLE'}), FABLE_FIELDS),
                             _AUDIT_HISTORY),
    'ENGINEERING#engineering_setup': ((sort_key('#sk = :sk', {':sk': 'config'}), SETUP_FIELDS),
                                   (_HISTORY, SETTINGS_LOG_FIELDS), _AUDIT_HISTORY),
}
#: A registry row this release lists (its ``sk``): an agent's, a workflow's or (W6c) a run's journal, by the ids' own
#: shapes (shared/agent_ids.py, which the layer checks before it builds their keys), so the two cannot drift apart; or
#: an engineering setting's (3g3-c), by its name.
_LISTED: Final = re.compile(f'(AGENT)#({AGENT_ID_RE.pattern})|(WORKFLOW)#({WORKFLOW_ID_RE.pattern})'
                            f'|(ENGINEERING)#({"|".join(ENGINEERING_SETTINGS)})|(RUN)#({RUN_ID_RE.pattern})')


def _entry(value: object) -> tuple[str, str]:
    """``(kind, id)`` of a listed registry entry; ValueError for anything else."""
    found = _LISTED.fullmatch(value) if isinstance(value, str) else None
    if found is None:
        raise ValueError('an agents cursor names an entry that is not an agent, a workflow, a setting or a run')
    kind = found.group(1) or found.group(3) or found.group(5) or found.group(7)
    return kind, found.group(2) or found.group(4) or found.group(6) or found.group(8)


def _row_kinds(kind: str, row_id: str) -> _Kinds:
    """The listed row kinds of an entry's partition."""
    return _KINDS[f'{kind}#{row_id}' if kind == 'ENGINEERING' else kind]


def _partition(scope: WorkspaceScope, kind: str, row_id: str, part: int) -> str:
    """The partition a listed entry's row kind ``part`` is read in, built by the workspace layer's own builders: the
    entry's own, but a setting's last kind, its audit partition (stream A3), and an agent's last kind, its history's
    audit partition (stream A4)."""
    audit = part == len(_row_kinds(kind, row_id)) - 1
    if kind == 'ENGINEERING' and audit:
        return engineering_settings_history_pk(scope, row_id)
    if kind == 'AGENT':
        return agent_history_pk(scope, row_id) if audit else agent_pk(scope, row_id)
    if kind == 'WORKFLOW':
        return workflow_pk(scope, row_id)
    if kind == 'RUN':
        return agent_run_pk(scope, row_id)
    return engineering_settings_pk(scope, row_id)


def check_cursor(cursor: Mapping[str, Any]) -> None:
    """A carried ``agents_workflows`` cursor's own fields (handler.py ``RunState.from_event``): ``todo`` a list of
    listed entries (at most a page), ``part`` a row kind of the first one; ValueError otherwise. Every key the cursor
    names is checked again by the workspace layer before a Query is sent."""
    todo, part = cursor.get('todo') or [], cursor.get('part') or 0
    if not isinstance(todo, list) or len(todo) > REGISTRY_PAGE:
        raise ValueError('an agents cursor carries no list of entries')
    entries = [_entry(entry) for entry in todo]
    if (isinstance(part, bool) or not isinstance(part, int) or part < 0
            or (entries and part >= len(_row_kinds(*entries[0])))):
        raise ValueError('an agents cursor names no row kind')


class AgentsSource:
    """One workspace's agents and workflows, through its view of voc-agents."""

    def __init__(self, scope: WorkspaceScope, agents: WorkspaceTable) -> None:
        self.scope = scope
        self._agents = agents

    def page(self, _entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page: the next registry page's entries (no rows), or one page of a listed partition's row kind."""
        check_cursor(cursor)
        todo = list(cursor.get('todo') or [])
        here = {'reg': cursor.get('reg'), 'reg_done': bool(cursor.get('reg_done'))}
        if not todo:
            return self._registry_page(cursor)
        kind, row_id = _entry(todo[0])
        kinds = _row_kinds(kind, row_id)
        part = int(cursor.get('part') or 0)
        partition = _partition(self.scope, kind, row_id, part)
        condition, fields = kinds[part]
        page = self._agents.query('pk', partition, ConsistentRead=True, **condition, **start(cursor.get('start')))
        return listed_kind_page(page, fields, here, todo, part, len(kinds))

    def _registry_page(self, cursor: Mapping[str, Any]) -> Page:
        """The next registry page's listed entries to do (a row of another shape skipped and counted), or the end."""
        if cursor.get('reg_done'):
            return Page([], None)
        page = self._agents.query('pk', agent_registry_pk(self.scope), Limit=REGISTRY_PAGE, ConsistentRead=True,
                                  **start(cursor.get('reg')))
        listed = [str(item['sk']) for item in items(page) if _LISTED.fullmatch(str(item.get('sk', '')))]
        # (W6b) a plan's row is the plans entity's (plans.py), never skipped here; (8.00.00) a seed marker is
        # bookkeeping, neither exported nor counted
        known = sum(1 for item in items(page) if str(item.get('sk', '')).startswith(
            (plans_store.REGISTRY_SK_PREFIX, SEED_SK_PREFIX)))
        skipped = len(items(page)) - len(listed) - known
        following = last_key(page)
        tally = {SKIPPED: skipped} if skipped else {}
        return Page([], {'reg': following, 'reg_done': following is None, 'todo': listed, 'part': 0, 'start': None},
                    tally)
