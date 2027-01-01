"""voc-retention: an erasure by email reaches what a person typed on an engineering skill's decision and the
administrators' names and typed reasons on the engineering settings', the setup guide's and the repository
connections' rows, in place (8.00.00, stream R3D; TENETS.md D1, D5; the treatment engineering_actors.py gives a run's
``NOTE#`` rows).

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

The administrators' rows of voc-agents (the setup guide's, the engineering settings' and the repository connections')
keep who made each change by name (their username, or their sub without one) or by sub, and what they typed: the setup
guide's row (shared/agents_engineering_setup_routes.py, ``SETTINGS#engineering_setup``, a workspace's
``WS#<ws>#SETTINGS#engineering_setup``) its ``updated_by`` and its history of before 8.00.00 (``LOG#…``) ``by``; the
engineering settings' partition (``SETTINGS#engineering``, a workspace's ``WS#<ws>#SETTINGS#engineering``) the hard
cap's and the roles' models' rows ``updated_by`` and ``by:<role>``, the Fable switch's ``by``, the Kiro key's
``stored_by`` and ``removed_by``, and the history of before 8.00.00 ``by``; the connections' partition
(``CONNECTIONS#<scope>``) each connection's ``created_by``, ``updated_by``, ``removed_by``, a fork's ``owner_name`` and a
fine-grained token's ``token_owner_name``, the GitHub Apps' rows the same, a change's typed reason on its note row
(``NOTE#…``, ``note``: connectors/connections.py ``reason_note``, stream R3A) and the audit rows of before 8.00.00
(``LOG#…``, ``by`` a sub, ``by_name`` and ``reason``); and each connection's CI attestations' versions
(``CONNECTIONS#<scope>#CI#<connection>``, ``by``, ``by_name``, ``reason``). Every row of those partitions is read for
``ADMIN_FIELDS``: each name that is one of the person's subs or usernames becomes the erased marker, and each
``reason`` or ``note`` holding the erased address loses it, as above. Those partitions are denied to every writer but
the Agents API (lib/stacks/engineering-runtime-grants.ts ``denyHardCapWrites``); this role's copy of the Deny lets it
update those attributes alone (``hardCapDenyStatementsButNames``), none of which decides anything: never the hard cap,
a model, a switch, a key, a connection's repository or credential, or an attestation's state. The Kiro key's listing
lock names who asked by sub since 8.00.00 (shared/engineering_kiro_key.py); a lock of before it keeps their name in its
``listing`` map until the next listing replaces the row (not rewritten here: that map is the lock).

Which scopes: the actors walk's (engineering_actors.py ``actor_scopes``: a workspace's own job its own scope, D8).
Which skills: the shared skill (connection ``''``) and every connection the scope lists (engineering_knowledge.py
``connection_page``, a removed one too), each of ``SKILL_ROLES``, then (a listed connection) its CI attestations. Each partition is read a page a step, strongly
consistent, projected to its keys and the fields above, its sort keys from ``LOG#`` to ``NOTE$`` only (the old log
rows and the note rows: never a version's record). Load: per scope, one Query per page of the setup guide's, the
engineering settings' and the connections' partitions (a few rows each; the connections' grows with its changes, a page
of 100 a step), one per 100 connections, and one per page of each of the 14 roles' partitions of each connection and of
the shared skill, and of each connection's attestations (most answer nothing), once per erasure by email; the updates
only where a value names the person.

The grants (lib/stacks/retention-engineering-knowledge.ts): the skills' partitions in the knowledge walk's Query and
UpdateItem of voc-engineering (``SKILL_FIELDS`` beside its attributes), and the Query and UpdateItem of the
administrators' partitions of voc-agents (``grantAdministratorRows``: ``ADMIN_FIELDS``), asking for
nothing back. IAM cannot pin the sort key: the update may set those attributes on any row there; the code sets only a
value read, rewritten as above.

The cursor (person_walks.py's ``notes`` part): ``{scope, admin, from, listed, connections, role, at}``: the scope's
index in ``actor_scopes``, how many of its administrators' partitions (``admin_partitions``) are walked, where the
connections' listing resumes and whether it is done, the connections still to walk (the shared skill's ``''`` first; a
page at most), the first one's role index in ``SKILL_ROLES`` (``len(SKILL_ROLES)``: its CI attestations) and where the
current partition's Query resumes. One of the wrong shape fails the job
(ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final, TypeGuard

from jobs.retention import engineering_actors, engineering_knowledge, person_fields, workspaces
from jobs.retention.engineering_lineage import STORE_AGENTS, STORE_ENGINEERING
from shared import engineering_settings_rows as settings_rows
from shared.engineering_agents_partitions import connections_pk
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
#: What it reads of the administrators' rows and rewrites (the module docstring): the names, then the typed texts.
#: LOCKSTEP with lib/stacks/retention-engineering-knowledge.ts ``ADMIN_ROW_ATTRIBUTES`` (after its key).
ADMIN_NAME_FIELDS: Final = ('by', 'by_name', 'created_by', 'updated_by', 'removed_by', 'stored_by', 'owner_name',
                            'token_owner_name')
ADMIN_TEXT_FIELDS: Final = ('reason', 'note')
#: A role's model's setter on the roles' models row (engineering/settings.py ``save_role_model``: ``by:<role>``).
ROLE_MODEL_NAMES: Final = tuple(f'by:{role}' for role in SKILL_ROLES)
ADMIN_FIELDS: Final = (*ADMIN_NAME_FIELDS, *ADMIN_TEXT_FIELDS, *ROLE_MODEL_NAMES)
#: The sort keys a skill partition's Query reads: its old log rows (``LOG#…``) and its note rows (``NOTE#LOG#…``),
#: which sort between ``HEAD`` and the versions (``VER#…``) and the coach's guards (``RUN#…``).
_SKILL_RANGE: Final = sort_key('#sk BETWEEN :low AND :high', {':low': 'LOG#', ':high': 'NOTE$'})
_NOTE_PREFIX: Final = 'NOTE#'
_LOG_PREFIX: Final = 'LOG#'
#: The settings whose partitions hold administrators' rows (shared/engineering_settings_rows.py ``setting_partition``):
#: the setup guide's and the engineering settings'.
_SETTINGS: Final = ('engineering_setup', 'engineering')
#: The walk's index of a connection's CI attestations, past its skills' roles.
CI_ROLE: Final = len(SKILL_ROLES)
PAGE: Final = engineering_knowledge.PAGE
_PART: Final = frozenset({'scope', 'admin', 'from', 'listed', 'connections', 'role', 'at'})
_BAD_PART: Final = 'a carried engineering notes walk is not one'


_SKILL_READ: Final = merged(_SKILL_RANGE, engineering_knowledge.projection(SKILL_FIELDS))
_ADMIN_READ: Final = engineering_knowledge.projection(ADMIN_FIELDS)


def skill_partition(scope: str, connection: str, role: str) -> str:
    """A skill's partition in voc-engineering (engineering/skills/store.py ``_pk``)."""
    return f'WS#{scope}#SKILL#{connection}#{role}'


def setting_partition(scope: str, which: str) -> str:
    """Setting ``which``'s partition in voc-agents of engineering scope ``scope``: the deployment's for ``default``, the
    workspace's own for a workspace id (shared/engineering_settings_rows.py and shared/workspace_settings.py build them)."""
    if scope == DEFAULT_ENGINEERING_SCOPE:
        return settings_rows.setting_partition(which, None)
    return settings_key(scope, which)['pk']


def attestations_partition(scope: str, connection: str) -> str:
    """A connection's CI attestations' partition in voc-agents (engineering/connectors/attestations.py
    ``attestation_pk``)."""
    return f'{connections_pk(scope)}#CI#{connection}'


def admin_partitions(scope: str) -> tuple[str, ...]:
    """The administrators' partitions of ``scope`` walked whole, in order: the setup guide's, the engineering
    settings', the connections'."""
    return (*(setting_partition(scope, which) for which in _SETTINGS), connections_pk(scope))


def notes_start(run: Mapping[str, Any], tables: Mapping[str, Any],
                scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The first part in ``scope`` (its administrators' partitions, then the shared skill) where the knowledge packs' walk
    starts too
    (engineering_knowledge.py ``walks_engineering``), else None."""
    return _scope_start(0) if engineering_knowledge.walks_engineering(run, tables, scope) else None


def _scope_start(index: int) -> dict[str, Any]:
    return {'scope': index, 'admin': 0, 'from': None, 'listed': False, 'connections': [SHARED_SKILL], 'role': 0,
            'at': None}


def notes_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
               people: Collection[str], usernames: Collection[str], started: Callable[[], None],
               text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step from ``carried``: a page of one of the scope's administrators' partitions, of the first connection's
    current role's skill partition or CI attestations, or of the scope's connections, or none (the next scope); the part
    for the next step, None once every scope is walked (at once with nobody to match). ``text``: the erased address's
    free-text rule (none: no text changes). A part of the wrong shape, or one carried where the run walks no engineering
    scope, fails the job (ValueError)."""
    scopes, part = engineering_knowledge.scoped_part(run, scope, lambda count: _checked(carried, count), _BAD_PART)
    if not people and not usernames:
        return None   # (nothing here names anyone this walk looks for)
    walked, changes = scopes[part['scope']], _Changes(run, started, people, text or LiteralRedactor(''))
    names = frozenset(people) | frozenset(usernames)
    admins = admin_partitions(walked)
    if part['admin'] < len(admins) or (part['connections'] and part['role'] == CI_ROLE):
        view = table_view(None, tables[STORE_AGENTS])
        partition = admins[part['admin']] if part['admin'] < len(admins) else attestations_partition(
            walked, part['connections'][0])
        rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE, **_ADMIN_READ)
        for row in rows:
            changes.admin_row(view, row, names)
        if following is not None:
            return {**part, 'at': following}
        return {**part, 'admin': part['admin'] + 1, 'at': None} if part['admin'] < len(admins) else _next_role(part)
    if part['connections']:
        view = table_view(None, tables[STORE_ENGINEERING])
        partition = skill_partition(walked, part['connections'][0], SKILL_ROLES[part['role']])
        rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE, **_SKILL_READ)
        for row in rows:
            changes.skill_row(view, row)
        return {**part, 'at': following} if following is not None else _next_role(part)
    return engineering_knowledge.listed_or_next(tables, scopes, part, _scope_start)


def _next_role(part: dict[str, Any]) -> dict[str, Any]:
    """The part past the current partition of the first connection: its next role, then (a listed connection, never the
    shared skill) its CI attestations, else the next connection's first role."""
    last = CI_ROLE if part['connections'][0] != SHARED_SKILL else CI_ROLE - 1
    if part['role'] < last:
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

    def admin_row(self, view: Any, row: Mapping[str, Any], names: Collection[str]) -> None:
        """An administrators' row: each of its names that is the person's (a sub or a username), each typed text."""
        for field in (*ADMIN_NAME_FIELDS, *ROLE_MODEL_NAMES):
            self._mark(view, row, field, names)
        for field in ADMIN_TEXT_FIELDS:
            self._redact(view, row, field)


def _checked(carried: object, scopes: int) -> dict[str, Any]:
    """A carried part, checked (the module docstring's cursor; ``scope`` an index among ``scopes``, the shared skill's
    ``''`` among the connections); ValueError otherwise."""
    part = engineering_knowledge.checked_listing(carried, scopes, _PART, _BAD_PART, limit=PAGE + 1,
                                                 extra=lambda found: found == SHARED_SKILL)
    role = carried['role'] if isinstance(carried, Mapping) else None   # (checked_listing refused any other)
    admin = carried['admin'] if isinstance(carried, Mapping) else None
    if not _index(role, CI_ROLE) or not _index(admin, len(_SETTINGS) + 1):
        raise ValueError(_BAD_PART)
    if role == CI_ROLE and part['connections'][:1] == [SHARED_SKILL]:
        raise ValueError(_BAD_PART)   # (the shared skill has no attestations)
    return {**part, 'admin': admin, 'role': role}


def _index(value: object, last: int) -> TypeGuard[int]:
    """Whether ``value`` is an int from 0 to ``last``."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= last
