"""voc-retention: an erasure by email reaches what a person typed on an engineering skill's decision and who changed
the setup guide before 8.00.00, in place (8.00.00, stream R3D; TENETS.md D1, D5; the treatment engineering_actors.py
gives a run's ``NOTE#`` rows).

A skill's log rows are audit rows since 8.00.00 (engineering/skills/store.py ``_log``: no role may change one), so what
the administrator typed on a decision (a version's acceptance, rejection, roll-back, benchmark) is a note row of the
scope's skill partition in voc-engineering, ``WS#<scope>#SKILL#<connection>#<role>`` / ``NOTE#LOG#<version>#<event>``
(``note``); a log row written before then is in that partition too (``LOG#…``), its ``comment`` inline and who by
``by`` (a person's sub, or an agent's id). Each ``note`` and old ``comment`` that holds the erased address loses it
(shared/erasure_redact.py ``LiteralRedactor``, the free-text rule: the literal, case-insensitive, becomes
``[removed]``, the words around it kept), counted in ``free_text_redacted``; an old row's ``by`` that is one of the
person's subs becomes the erased marker (engineering_actors.py ``ERASED_ACTOR``), counted in
``engineering_actors_cleared``. Every change is one UpdateItem conditioned on the value still being the one read
(person_fields.py ``cleared``), so a row written again meanwhile is left and a rerun changes nothing. Nothing else
moves: no version, status, sort key or audit row.

The setup guide (shared/agents_engineering_setup_routes.py) keeps, in the scope's ``SETTINGS#engineering_setup``
partition of voc-agents (a workspace's ``WS#<ws>#SETTINGS#engineering_setup``), its row's ``updated_by`` (the name the
guide shows: the administrator's username, or their sub without one) and, for the changes made before 8.00.00, their
history rows (``LOG#…``, moved to an audit partition since: shared/engineering_settings_rows.py) with ``by``, the same
name. Each that is one of the person's subs or usernames becomes the erased marker, as above.

Left out, by IAM: the connections' note rows (``CONNECTIONS#<scope>`` / ``NOTE#…``, connectors/connections.py
``reason_note``) and the hard cap's history of before 8.00.00 (``SETTINGS#engineering`` / ``LOG#…``): every role but
the Agents API is denied any write on those partitions (lib/stacks/engineering-runtime-grants.ts
``denyHardCapWrites``, this role too), so no erasure rewrites them until the owner decides how
(docs/source-policies.md).

Which scopes: the actors walk's (engineering_actors.py ``actor_scopes``: a workspace's own job its own scope, D8).
Which skills: the shared skill (connection ``''``) and every connection the scope lists (engineering_knowledge.py
``connection_page``, a removed one too), each of ``SKILL_ROLES``. Each partition is read a page a step, strongly
consistent, projected to its keys and the fields above, its sort keys from ``LOG#`` to ``NOTE$`` only (the old log
rows and the note rows: never a version's record). Load: per scope, one Query per page of the setup guide's partition
(a few rows), one per 100 connections, and one per page of each of the 14 roles' partitions of each connection and of
the shared skill (most answer nothing), once per erasure by email; the updates only where a value names the person.

The grants (lib/stacks/retention-engineering-knowledge.ts): the skills' partitions in the knowledge walk's Query and
UpdateItem of voc-engineering (``SKILL_FIELDS`` beside its attributes), and the setup guide's partitions' Query and
UpdateItem of voc-agents (``SETUP_FIELDS``), asking for nothing back. IAM cannot pin the sort key: the update may set
those attributes on any row there; the code sets only a value read, rewritten as above.

The cursor (person_walks.py's ``notes`` part): ``{scope, setup, from, listed, connections, role, at}``: the scope's
index in ``actor_scopes``, whether its setup guide's partition is walked, where the connections' listing resumes and
whether it is done, the connections still to walk (the shared skill's ``''`` first; a page at most), the first one's
role index in ``SKILL_ROLES`` and where the current partition's Query resumes. One of the wrong shape fails the job
(ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from jobs.retention import engineering_actors, engineering_knowledge, person_fields, workspaces
from jobs.retention.engineering_lineage import STORE_AGENTS, STORE_ENGINEERING
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.project_walk import merged, query_page, sort_key
from shared.retention import ENGINEERING_ACTORS_COUNTER, FREE_TEXT_COUNTER
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

__all__ = ['notes_start', 'notes_step']

#: The agent roles a skill is kept for. LOCKSTEP with engineering/connectors/identity.py ``AGENT_ROLES`` (the
#: retention bundle carries no connectors module: test_engineering_notes_erasure.py holds them equal).
SKILL_ROLES: Final = ('builder', 'coach', 'commit-reviewer', 'committer', 'coordinator', 'final-go', 'fixer',
                      'gate-runner', 'hunter', 'mapper', 'plan-reviewer', 'pr-author', 'pr-reviewer', 'understander')
#: The shared skill every connection's agents fall back to (engineering/skills/store.py ``SHARED``).
SHARED_SKILL: Final = ''
#: What the walk reads and writes of a skill partition's rows: a note row's ``note``, an old log row's ``comment`` and
#: ``by``. LOCKSTEP with lib/stacks/retention-engineering-knowledge.ts ``SKILL_NOTE_ATTRIBUTES``.
SKILL_FIELDS: Final = ('note', 'comment', 'by')
#: What it reads and writes of the setup guide's rows: its row's ``updated_by``, an old history row's ``by``.
#: LOCKSTEP with ``SETUP_GUIDE_ATTRIBUTES`` there.
SETUP_FIELDS: Final = ('by', 'updated_by')
#: The sort keys a skill partition's Query reads: its old log rows (``LOG#…``) and its note rows (``NOTE#LOG#…``),
#: which sort between ``HEAD`` and the versions (``VER#…``) and the coach's guards (``RUN#…``).
_SKILL_RANGE: Final = sort_key('#sk BETWEEN :low AND :high', {':low': 'LOG#', ':high': 'NOTE$'})
_NOTE_PREFIX: Final = 'NOTE#'
_LOG_PREFIX: Final = 'LOG#'
_SETUP_SETTING: Final = 'engineering_setup'
#: The deployment's setup guide partition (shared/engineering_settings_rows.py ``setting_partition``).
_DEPLOYMENT_SETUP: Final = 'SETTINGS#engineering_setup'
PAGE: Final = engineering_knowledge.PAGE
_PART: Final = frozenset({'scope', 'setup', 'from', 'listed', 'connections', 'role', 'at'})
_BAD_PART: Final = 'a carried engineering notes walk is not one'


_SKILL_READ: Final = merged(_SKILL_RANGE, engineering_knowledge.projection(SKILL_FIELDS))
_SETUP_READ: Final = engineering_knowledge.projection(SETUP_FIELDS)


def skill_partition(scope: str, connection: str, role: str) -> str:
    """A skill's partition in voc-engineering (engineering/skills/store.py ``_pk``)."""
    return f'WS#{scope}#SKILL#{connection}#{role}'


def setup_partition(scope: str) -> str:
    """The setup guide's partition in voc-agents of engineering scope ``scope``: the deployment's for ``default``, the
    workspace's own for a workspace id."""
    return _DEPLOYMENT_SETUP if scope == DEFAULT_ENGINEERING_SCOPE else settings_key(scope, _SETUP_SETTING)['pk']


def notes_start(run: Mapping[str, Any], tables: Mapping[str, Any],
                scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The first part in ``scope`` (its setup guide, then the shared skill) where the knowledge packs' walk starts too
    (engineering_knowledge.py ``walks_engineering``), else None."""
    return _scope_start(0) if engineering_knowledge.walks_engineering(run, tables, scope) else None


def _scope_start(index: int) -> dict[str, Any]:
    return {'scope': index, 'setup': False, 'from': None, 'listed': False, 'connections': [SHARED_SKILL], 'role': 0,
            'at': None}


def notes_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
               people: Collection[str], usernames: Collection[str], started: Callable[[], None],
               text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step from ``carried``: a page of the setup guide's partition, of the first connection's current role's
    skill partition, or of the scope's connections, or none (the next scope); the part for the next step, None once
    every scope is walked (at once with nobody to match). ``text``: the erased address's free-text rule (none: no text
    changes). A part of the wrong shape, or one carried where the run walks no engineering scope, fails the job
    (ValueError)."""
    scopes, part = engineering_knowledge.scoped_part(run, scope, lambda count: _checked(carried, count), _BAD_PART)
    if not people and not usernames:
        return None   # (nothing here names anyone this walk looks for)
    walked, changes = scopes[part['scope']], _Changes(run, started, people, text or LiteralRedactor(''))
    if not part['setup']:
        view = table_view(None, tables[STORE_AGENTS])
        rows, following = query_page(view, setup_partition(walked), part['at'], ConsistentRead=True, Limit=PAGE,
                                     **_SETUP_READ)
        for row in rows:
            changes.setup_row(view, row, frozenset(people) | frozenset(usernames))
        return {**part, 'at': following} if following is not None else {**part, 'setup': True, 'at': None}
    if part['connections']:
        view = table_view(None, tables[STORE_ENGINEERING])
        partition = skill_partition(walked, part['connections'][0], SKILL_ROLES[part['role']])
        rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE, **_SKILL_READ)
        for row in rows:
            changes.skill_row(view, row)
        return {**part, 'at': following} if following is not None else _next_role(part)
    return engineering_knowledge.listed_or_next(tables, scopes, part, _scope_start)


def _next_role(part: dict[str, Any]) -> dict[str, Any]:
    """The part past the current skill partition: the connection's next role, else the next connection's first."""
    if part['role'] + 1 < len(SKILL_ROLES):
        return {**part, 'role': part['role'] + 1, 'at': None}
    return {**part, 'connections': part['connections'][1:], 'role': 0, 'at': None}


class _Changes:
    """One step's rewrites: each value conditioned on the one read (person_fields.py ``cleared``), ``started`` called
    before the first (the job's record), each counted."""

    def __init__(self, run: dict[str, Any], started: Callable[[], None], people: Collection[str],
                 text: LiteralRedactor) -> None:
        self._run, self._started, self._people, self._text = run, started, people, text

    def _set(self, view: Any, row: Mapping[str, Any], field: str, read: str, value: str, counter: str) -> None:
        self._started()
        if person_fields.cleared(view, {'pk': str(row['pk']), 'sk': str(row['sk'])}, (field,), read, value):
            workspaces.count(self._run, counter)

    def _redact(self, view: Any, row: Mapping[str, Any], field: str) -> None:
        value = row.get(field)
        if isinstance(value, str) and self._text.holds(value):
            self._set(view, row, field, value, self._text.text(value)[0], FREE_TEXT_COUNTER)

    def _mark(self, view: Any, row: Mapping[str, Any], field: str, names: Collection[str]) -> None:
        value = row.get(field)
        if isinstance(value, str) and value in names:
            self._set(view, row, field, value, engineering_actors.ERASED_ACTOR, ENGINEERING_ACTORS_COUNTER)

    def skill_row(self, view: Any, row: Mapping[str, Any]) -> None:
        """A note row's ``note``; an old log row's ``comment`` and ``by`` (a person's sub)."""
        sort_key_read = str(row.get('sk') or '')
        if sort_key_read.startswith(_NOTE_PREFIX):
            self._redact(view, row, 'note')
        elif sort_key_read.startswith(_LOG_PREFIX):
            self._redact(view, row, 'comment')
            self._mark(view, row, 'by', self._people)

    def setup_row(self, view: Any, row: Mapping[str, Any], names: Collection[str]) -> None:
        """The guide's ``updated_by`` and an old history row's ``by`` (a username, or a sub)."""
        self._mark(view, row, 'updated_by', names)
        if str(row.get('sk') or '').startswith(_LOG_PREFIX):
            self._mark(view, row, 'by', names)


def _checked(carried: object, scopes: int) -> dict[str, Any]:
    """A carried part, checked (the module docstring's cursor; ``scope`` an index among ``scopes``, the shared skill's
    ``''`` among the connections); ValueError otherwise."""
    part = engineering_knowledge.checked_listing(carried, scopes, _PART, _BAD_PART, limit=PAGE + 1,
                                                 extra=lambda found: found == SHARED_SKILL)
    role = carried['role'] if isinstance(carried, Mapping) else None   # (checked_listing refused any other)
    setup = carried['setup'] if isinstance(carried, Mapping) else None
    if isinstance(role, bool) or not isinstance(role, int) or not 0 <= role < len(SKILL_ROLES) \
            or not isinstance(setup, bool):
        raise ValueError(_BAD_PART)
    return {**part, 'setup': setup, 'role': role}
