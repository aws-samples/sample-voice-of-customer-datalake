"""voc-retention: an erasure by email takes the person's id off the engineering agents' knowledge packs, in place
(8.00.00, G70's last part; TENETS.md D5; the owner's precedents: the actors walk's marker, engineering_actors.py).

A connection's partition in voc-engineering (``WS#<scope>#REPO#<connection>``, engineering/knowledge/store.py,
tenets.py, docs.py) keeps who acted on its knowledge, each as the person's Cognito ``sub`` (the Agents API's
``caller.subject``):

- a knowledge pack's version row (``KPACK#<package>#<version>``): ``author`` (an administrator's edit; a refresh's is
  the run's agent), ``approved_by`` and ``rejected_by``; its log rows (``KPACKLOG#…#approved`` / ``#rejected``): ``by``;
- beside them, the tenets' counter (``TENETS``: ``accepted_by``), versions (``TENETS#…``: ``decided_by``) and log rows
  (``TENETSLOG#…``: ``by``), and the agent docs' rendering rows (``KDOCS``, ``KDOCSLOG#…``: ``approved_by``).

Each of those values that is one of the person's subs becomes the erased marker (engineering_actors.py
``ERASED_ACTOR``, ``erased:person``), the same way the actors walk writes it on a run's rows: one UpdateItem per value,
conditioned on it still holding the value read (person_fields.py ``cleared``), so a row written again meanwhile is
left as it is now and a repeat changes nothing; counted in ``engineering_actors_cleared``. A rejection's reason is
free text an administrator typed (store.py ``reject``: the version row's ``rejected_reason``, its log row's ``reason``,
``TEXT_FIELDS``; since stream A5 a tenets decision's ``reason`` too, on its version row and on a log row of before
8.00.00: tenets.py ``_decision``): each that holds the erased address loses it (shared/erasure_redact.py ``LiteralRedactor``: the
literal, case-insensitive, becomes ``[removed]``, the words around it stay), conditioned on the text still being the
one read, counted in ``free_text_redacted`` (the free-text rule of G90). Nothing else moves: no new pack version is
published, no status, time, digest or sort key changes (a rendering's digest is of its content, never
of who approved it), and no object in voc-eng-workspace is written. Matched by the subs alone.

(8.00.00, stream A4) The log rows a decision writes since (``KPACKLOG#…``, a tenets decision's ``TENETSLOG#…``,
``KDOCSLOG#…``) are in the connection's knowledge audit partition, ``WS#<scope>#AUDIT#engineering#knowledge#<connection>``
(engineering/knowledge/store.py ``knowledge_log_pk``), under the audit-row guard: each names the person by their sub
alone, as every audit trail, and holds no typed text (a rejection's reason stays on the version row, redacted here),
so this walk neither reads nor writes them. It still rewrites the log rows written before, in the connection's
partition.

Two gaps are left, by the owner's decision (docs/source-policies.md): the pack's JSON in voc-eng-workspace
(``…/pack.json``) keeps the sub of a person's edited claim (``Note.author``), as written once (D1): the person's account
is removed by G120's erasure of the accounts, so the sub names no one the deployment can reach; and the learn records
built from manifests hold no sub, so they are left.

Which connections: every ``CONNECTION#<id>`` row of the scope's ``CONNECTIONS#<scope>`` partition in voc-agents (a
removed connection keeps its row, ``removed: true``, so its packs are reached too), read a page a step for its keys
alone; an id off the connection id's shape is skipped. Which scopes: the actors walk's (engineering_actors.py
``actor_scopes``), so each job walks each scope's packs once (D8). Each connection's partition is read whole, a page a
step, strongly consistent, projected to its keys and ``REPO_FIELDS``. A job with no sub to match reads nothing here.

The grants (lib/stacks/retention-engineering-knowledge.ts, ``RetentionKnowledgePolicy``): a Query of the scopes'
connection partitions in voc-agents for the keys only; a Query of the connections' partitions in voc-engineering for
the keys, ``REPO_FIELDS`` and ``TEXT_FIELDS`` only, ``SPECIFIC_ATTRIBUTES``; an UpdateItem there of the same, asking for
nothing back.

The cursor (person_walks.py's ``knowledge`` part): ``{scope, from, listed, connections, at}``: the scope's index in
``actor_scopes``, where the connections' Query resumes and whether every page is read, the listed connections still to
walk (a page at most), and where the first one's partition Query resumes. One of the wrong shape fails the job
(ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from jobs.retention import engineering_actors, person_fields, workspaces
from jobs.retention.engineering_lineage import STORE_AGENTS, STORE_ENGINEERING
from shared.agents_store import CONNECTION_ID_RE
from shared.engineering_agent_runs import CONNECTION_ROW_PREFIX
from shared.engineering_agents_partitions import connections_pk
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.project_walk import checked_key, merged, query_page, sort_key
from shared.retention import ENGINEERING_ACTORS_COUNTER, FREE_TEXT_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.ws_repo import WorkspaceScope

__all__ = ['knowledge_start', 'knowledge_step']

#: The attributes of a connection's rows that name a person (the module docstring). LOCKSTEP with
#: lib/stacks/retention-engineering-knowledge.ts ``KNOWLEDGE_PERSON_ATTRIBUTES`` (the keys beside them).
REPO_FIELDS: Final = ('author', 'approved_by', 'rejected_by', 'decided_by', 'accepted_by', 'by')
#: The free text a rejection keeps (store.py ``reject``): the version row's ``rejected_reason``, and its
#: ``KPACKLOG#…#rejected`` row's ``reason`` (a version row's own ``reason`` is ``refresh`` or ``edit``, never typed).
#: LOCKSTEP with ``KNOWLEDGE_PERSON_ATTRIBUTES`` too.
TEXT_FIELDS: Final = ('rejected_reason', 'reason')
_REJECTION_LOG_PREFIX: Final = 'KPACKLOG#'
_REJECTION_LOG_SUFFIX: Final = '#rejected'
#: (8.00.00, stream A5; D1's gap A4 left) A tenets decision's ``reason`` is typed too (tenets.py ``_decision``: an
#: administrator's accept or reject): on its version row (``TENETS#<version>``) and, a decision of before 8.00.00, on its
#: log row in the connection's partition (``TENETSLOG#…``; since then the log row, an audit row, holds none).
_TENETS_PREFIXES: Final = ('TENETS#', 'TENETSLOG#')
#: The rows one step reads of a scope's connections or of a connection's partition.
PAGE: Final = 100
_PART: Final = frozenset({'scope', 'from', 'listed', 'connections', 'at'})
_BAD_PART: Final = 'a carried knowledge packs walk is not one'


def projection(fields: tuple[str, ...]) -> dict[str, Any]:
    """A Query's projection to the keys and ``fields`` (the engineering notes walk's too, engineering_notes.py)."""
    names = {'#pk': 'pk', '#sk': 'sk', **{f'#f{n}': field for n, field in enumerate(fields)}}
    return {'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names}


_LIST_READ: Final = projection(())
_REPO_READ: Final = projection((*REPO_FIELDS, *TEXT_FIELDS))


def repo_partition(scope: str, connection: str) -> str:
    """A connection's partition in voc-engineering (engineering/knowledge/store.py ``repo_pk``)."""
    return f'WS#{scope}#REPO#{connection}'


def knowledge_start(run: Mapping[str, Any], tables: Mapping[str, Any],
                    scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The walk's first part in ``scope``: where the run walks engineering runs there (engineering_actors.py
    ``actor_scopes``), with voc-engineering and voc-agents; else None."""
    return _scope_start(0) if walks_engineering(run, tables, scope) else None


def walks_engineering(run: Mapping[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None) -> bool:
    """Whether the run walks engineering runs in ``scope`` (engineering_actors.py ``actor_scopes``) with voc-engineering
    and voc-agents: where this walk and (8.00.00, stream R3D) the skills' notes walk (engineering_notes.py) start."""
    return bool(engineering_actors.actor_scopes(run, scope)) and tables.get(STORE_ENGINEERING) is not None \
        and tables.get(STORE_AGENTS) is not None


def _scope_start(index: int) -> dict[str, Any]:
    return {'scope': index, 'from': None, 'listed': False, 'connections': [], 'at': None}


def knowledge_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                   people: Collection[str], started: Callable[[], None],
                   text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step from ``carried``: a page of the first listed connection's partition, a page of the scope's
    connections, or none (the next scope); the part for the next step, None once every scope is walked (at once with
    no sub to match). ``text``: the erased address's free-text rule, for a rejection's reason (none: no text changes).
    A part of the wrong shape, or one carried where the run walks no engineering scope, fails the job (ValueError)."""
    scopes, part = scoped_part(run, scope, lambda count: _checked(carried, count), _BAD_PART)
    if not people:
        return None   # (nothing here names anyone this walk looks for)
    if part['connections']:
        return _connection_step(run, table_view(None, tables[STORE_ENGINEERING]), scopes[part['scope']], part, people,
                                started, text or LiteralRedactor(''))
    return listed_or_next(tables, scopes, part, _scope_start)


def scoped_part(run: Mapping[str, Any], scope: WorkspaceScope | None, checked: Callable[[int], dict[str, Any]],
                bad: str) -> tuple[tuple[str, ...], dict[str, Any]]:
    """The engineering scopes the run walks in ``scope`` and the carried part ``checked`` reads against their count;
    ValueError (``bad``) where the run walks none (a part carried there is no walk's)."""
    scopes = engineering_actors.actor_scopes(run, scope)
    if not scopes:
        raise ValueError(bad)
    return scopes, checked(len(scopes))


def listed_or_next(tables: Mapping[str, Any], scopes: tuple[str, ...], part: dict[str, Any],
                   start: Callable[[int], dict[str, Any]]) -> dict[str, Any] | None:
    """A part with no connection left to walk: a page more of its scope's connections (``connection_page``), else the
    next scope's first part (``start``), None past the last."""
    if not part['listed']:
        ids, following = connection_page(tables, scopes[part['scope']], part['from'])
        return {**part, 'connections': ids, 'from': following, 'listed': following is None}
    if part['scope'] + 1 >= len(scopes):
        return None
    return start(part['scope'] + 1)


def connection_page(tables: Mapping[str, Any], walked: str,
                    start: Mapping[str, Any] | None) -> tuple[list[str], dict[str, Any] | None]:
    """A page of the ids of scope ``walked``'s connections (every ``CONNECTION#<id>`` row of its ``CONNECTIONS#<scope>``
    partition in voc-agents, a removed one's too, read for its keys alone; an id off the connection id's shape
    skipped) from ``start``, and the key the next page starts from (None at the end). (8.00.00, stream R3D) The skills'
    notes walk reads the same list (engineering_notes.py)."""
    rows, following = query_page(table_view(None, tables[STORE_AGENTS]), connections_pk(walked), start,
                                 Limit=PAGE, **merged(sort_key(SK_BEGINS, {':sk': CONNECTION_ROW_PREFIX}), _LIST_READ))
    ids = [str(row.get('sk') or '').removeprefix(CONNECTION_ROW_PREFIX) for row in rows]
    return [found for found in ids if CONNECTION_ID_RE.fullmatch(found)], following


def _connection_step(run: dict[str, Any], view: Any, walked: str, part: dict[str, Any], people: Collection[str],
                     started: Callable[[], None], text: LiteralRedactor) -> dict[str, Any]:
    """A page of the first listed connection's partition, each value naming the person set to the marker, each
    rejection's reason holding the address rewritten without it."""
    connection = part['connections'][0]
    rows, following = query_page(view, repo_partition(walked, connection), part['at'], ConsistentRead=True,
                                 Limit=PAGE, **_REPO_READ)
    for row in rows:
        _clear(run, view, row, people, started)
        _redact(run, view, row, text, started)
    if following is not None:
        return {**part, 'at': following}
    return {**part, 'connections': part['connections'][1:], 'at': None}


def _clear(run: dict[str, Any], view: Any, row: Mapping[str, Any], people: Collection[str],
           started: Callable[[], None]) -> None:
    """Each of ``REPO_FIELDS`` of ``row`` that is one of the person's subs set to the marker while it still holds the
    value read (``started`` called first: the job's record before its first change; each counted)."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    for field in REPO_FIELDS:
        value = row.get(field)
        if not isinstance(value, str) or value not in people:
            continue
        started()
        if person_fields.cleared(view, key, (field,), value, engineering_actors.ERASED_ACTOR):
            workspaces.count(run, ENGINEERING_ACTORS_COUNTER)


def _redact(run: dict[str, Any], view: Any, row: Mapping[str, Any], text: LiteralRedactor,
            started: Callable[[], None]) -> None:
    """(G90's rule, the K3c note) Each of ``TEXT_FIELDS`` of ``row`` that holds the erased address rewritten without
    it while it still holds the text read (``started`` called first; each counted in ``free_text_redacted``); a row's
    ``reason`` only where a person typed it: a rejection's log row, a tenets decision's version and (before 8.00.00) log
    rows."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    typed_reason = (key['sk'].startswith(_REJECTION_LOG_PREFIX) and key['sk'].endswith(_REJECTION_LOG_SUFFIX)) \
        or key['sk'].startswith(_TENETS_PREFIXES)
    for field in TEXT_FIELDS:
        value = row.get(field)
        if (field == 'reason' and not typed_reason) or not isinstance(value, str) or not text.holds(value):
            continue
        started()
        if person_fields.cleared(view, key, (field,), value, text.text(value)[0]):
            workspaces.count(run, FREE_TEXT_COUNTER)


def _checked(carried: object, scopes: int) -> dict[str, Any]:
    """A carried part, checked (the module docstring's cursor; ``scope`` an index among ``scopes``); ValueError
    otherwise."""
    return checked_listing(carried, scopes, _PART, _BAD_PART)


def checked_listing(carried: object, scopes: int, keys: frozenset[str], bad: str, *, limit: int = PAGE,
                    extra: Callable[[str], bool] = lambda _found: False) -> dict[str, Any]:
    """A carried part of exactly ``keys``, its listing's fields checked: ``scope`` an index among ``scopes``,
    ``listed`` a bool, ``connections`` at most ``limit`` connection ids (or ids ``extra`` admits), ``from`` and ``at``
    Query keys; those fields answered, the others for the caller to check. ValueError (``bad``) otherwise."""
    if not isinstance(carried, Mapping) or frozenset(carried) != keys:
        raise ValueError(bad)
    index, connections = carried['scope'], carried['connections']
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < scopes:
        raise ValueError(bad)
    if not isinstance(carried['listed'], bool):
        raise ValueError(bad)
    if not isinstance(connections, list) or len(connections) > limit or not all(
            isinstance(found, str) and (CONNECTION_ID_RE.fullmatch(found) or extra(found)) for found in connections):
        raise ValueError(bad)
    return {'scope': index, 'from': checked_key(carried['from']), 'listed': carried['listed'],
            'connections': list(connections), 'at': checked_key(carried['at'])}
