"""The agents' memory store: every edit a new version (D1) with its author (D4), a learned memory a draft until it
is approved, forget = archived and restorable; a person's memories erased only for a legal obligation (D5).

Rows in the ``voc-engineering`` table, one partition per scope (``model.Scope.partition``), each memory's rows
keyed under the connection it applies to (``''`` for a person's own memory), so one connection's memories of a
person are read, and counted, apart from another's::

    WS#<ws>#AMEM#REPO#<connection>          / MEM#<connection>#<id>   the memory: its status, latest and approved
    WS#<ws>#AMEM#ROLE#<connection>#<role>   / MEM#<connection>#<id>   version, the approved statement, its
    WS#<ws>#AMEM#PERSON#<user>              / MEM#<connection>#<id>   confirmations, a revision (the lock)
                                            / VER#<id>#<version:06d>  a version (create-only): statement, provenance
                                                                      (a run's with its task, when named),
                                                                      confidence, review date, author, approver
                                            / LOG#<id>#<revision:06d> approved, forgotten or restored: who and when
                                                                      (create-only)
                                            / CONF#<id>#<source hash> one confirmation per run or person (the first:
                                                                      its own source), at most MAX_CONFIRMATIONS
    WS#<ws>#AUDIT#engineering#memory#REPO#<connection>          / LOG#<id>#<revision:06d>   (8.00.00, stream A4) a
    WS#<ws>#AUDIT#engineering#memory#ROLE#<connection>#<role>   / LOG#<id>#<revision:06d>   person's decision on a
                                                                      repository or role memory since: who (their
                                                                      sub) and when, create-only, under the audit-row
                                                                      guard (``_log_pk``); every other log row
                                                                      stays in the memory's partition
    WS#<ws>#AMEM#PERSON#<user>              / REF#<partition>         a partition whose rows name the person (as an
                                                                      author, approver or confirmer), for erasure
    AUDIT#tombstone#agent_memory_person     / <sha256 of the user id> an erased person: legal basis, who, when (a later
                                                                      erasure after a lift: ``<sha256>#<lifted at>``)
    AUDIT#tombstone_lift#agent_memory_person / <a tombstone's key>    an admin's lift of it (shared/agent_memory_lifts.py)
    AUDIT#delete                            / <iso>#<random>          the erasure's delete record (shared/delete_audit
                                                                      field names): what, who, when, why

Who does what (the routes, shared/agents_engineering_memory_routes.py since 8.00.00, check that the caller may act on
the connection; this store checks the rest).
An agent is always a ``RunContext``: its connection, run, role and the people on its task, from the run's record.

- **Learn** (an agent): only into its run's connection, a role's lessons only for its own role, a person's memory
  only for a person on its task who is a signed-in user of this deployment (``is_user``) and was never erased; with
  a provenance of its own run or a review comment on the connection's host, at the memory layer's confidence for
  an automated write. Always a draft. The same statement on the same subject already in the scope is a
  confirmation of that memory instead; one that matches a forgotten memory is refused (a person can restore it).
- **Write** (a person): a repository or role memory is approved at once when an administrator writes it, else a
  draft; a person's own memory is theirs, approved at once.
- **Approve**: a repository's or a role's draft by an administrator, a person's by that person (an administrator
  never approves, nor reads, a person's memory). One transaction marks the version approved, moves the approved
  version up (never down, never onto a version written on an older one than the approved) and writes the log row.
- **Edit** (a person who may write the scope): a new version on the latest one, approved at once when its author
  may approve, else a draft.
- **Forget / restore** (whoever approves the scope): archived, out of every recall, and back.
- **Confirm**: an agent from its own run only, a person as themselves only, each source once; a memory stops
  counting at ``MAX_CONFIRMATIONS``. An approved repository or role memory confirmed ``PACK_CONFIRMATIONS`` times is
  proposed for the knowledge pack (``PackProposal``, returned, never written).
- **Recall** (``recall_for_task``): the run's connection's repository memories, its role's lessons there and the
  memories of the people on its task that apply to that connection; approved, live, bounded and fenced.
- **Remember the repository** (8.00.00, ``remember_repository``: a flow's memory write of scope ``repo``, the run's
  step as an ``agent`` actor of its connection): one ``repository_fact`` memory per topic, approved at once, each later
  run's entry its next version (``repository.py``). Never a person's memory, never a delete.
- **Erase a person** (an administrator, for a legal obligation: ``erase_person_memories``; since 7.84.00 also the
  platform's erasure by email, voc-retention's ``agent_memory`` phase; both through erasure.py): the tombstone first;
  then, only when any row of theirs is found, the delete record, every row naming them in other scopes de-identified
  (one random ``erased-…`` id for the whole erasure) and every row of their partition deleted. Nothing else is ever
  deleted.

Every read is bounded: a scope holds at most ``MAX_PER_SCOPE`` live and ``MAX_STORED_PER_SCOPE`` memories in all
per connection (a person's: per person and connection), and a memory at most ``MAX_CONFIRMATIONS`` + 1
confirmation rows. Only an erasure reads a partition whole.
"""
from __future__ import annotations

import json
import secrets
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from datetime import UTC, date, datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from engineering.agent_memory.erasure import Erasure, erase_person_rows
from engineering.agent_memory.model import (
    LEARNED_CONFIDENCE_MIN,
    PACK_CONFIRMATIONS,
    PACK_DOCUMENT,
    SCOPE_KINDS,
    AgentMemoryError,
    MemoryInput,
    PackProposal,
    Provenance,
    RunContext,
    Scope,
    ScopeKind,
    check_confidence,
    check_feedback_ids,
    check_kind,
    check_subject,
    clean_statement,
    review_date,
    same_statement,
)
from engineering.agent_memory.recall import DEFAULT_MAX_CHARS, DEFAULT_MAX_MEMORIES, Candidate, Recall, assemble
from engineering.agent_memory.repository import (
    CREATED,
    REPOSITORY_FACT,
    RUN_AUTHOR_PREFIX,
    SUPERSEDED,
    UNCHANGED,
    RepositoryEntry,
    RepositorySaved,
)
from engineering.bus.schema import WS
from engineering.knowledge.notes import CitationRules
from engineering.knowledge.store import Actor
from engineering.rows import create_only as _put
from engineering.rows import get_row, partition_rows, transact_or_refuse
from engineering.rows import number_value as _number
from engineering.rows import text_value as _text
from shared.agent_memory_lifts import is_refused
from shared.digests import sha256_hex
from shared.ids import is_key_collision
from shared.legal_basis import required_legal_basis

#: A memory's status, as the memory layer names them: a draft (no approved version yet), active, or forgotten.
PROPOSED, ACTIVE, ARCHIVED = 'proposed', 'active', 'archived'
#: A version's status.
DRAFT, APPROVED = 'draft', 'approved'
FORGOTTEN, RESTORED = 'forgotten', 'restored'   # (FORGOTTEN: also the repository save's outcome, the same word)
#: Per scope and connection (a person's: per person and connection): live memories, and memories in all.
MAX_PER_SCOPE: Final = 200
MAX_STORED_PER_SCOPE: Final = 500
#: Distinct sources a memory counts, beyond the one it was learned from; past it, it is confirmed enough.
MAX_CONFIRMATIONS: Final = 20


class AgentMemoryNotFound(AgentMemoryError):
    kind = 'not_found'


class AgentMemoryForbidden(AgentMemoryError):
    kind = 'forbidden'


class AgentMemoryConflict(AgentMemoryError):
    kind = 'conflict'


_SCOPE_KIND_OF: Final[Mapping[str, ScopeKind]] = {kind: kind for kind in SCOPE_KINDS}


def _fraction(value: Any) -> float:
    """A low-level number attribute as a float, 0 when it is absent or not one."""
    return float(value['N']) if isinstance(value, dict) and 'N' in value else 0.0


_READ_ATTR: Final[Mapping[str, Callable[[Any], Any]]] = {'str': _text, 'int': _number, 'float': _fraction}


def _plain_fields(cls: type, item: Mapping[str, Any]) -> dict[str, Any]:
    """Each ``str``, ``int`` and ``float`` field of the dataclass ``cls``, read from the low-level item's attribute
    of the same name (``''``, 0 or 0.0 when it is absent)."""
    return {f.name: _READ_ATTR[str(f.type)](item.get(f.name)) for f in fields(cls) if str(f.type) in _READ_ATTR}


def _scope_of(item: Mapping[str, Any]) -> Scope:
    kind = _SCOPE_KIND_OF.get(_text(item.get('scope_kind')))
    if kind is None:
        raise AgentMemoryError('a stored memory names no scope')
    return Scope(kind, _text(item.get('connection')), _text(item.get('role')), _text(item.get('person')))


@dataclass(frozen=True)
class MemoryVersion:
    memory_id: str
    version: int
    status: str
    statement: str
    confidence: float
    review_by: str
    provenance: Provenance
    feedback_ids: tuple[str, ...]
    author: str
    author_kind: str
    base_version: int
    created_at: str
    approved_by: str = ''
    approved_at: str = ''
    #: (8.00.00) A run's repository memory's version: the step that wrote it and the run's commit (its provenance
    #: beside ``provenance.run_id``; ``''`` on every other version).
    prov_step: str = ''
    prov_commit: str = ''

    @classmethod
    def from_item(cls, item: Mapping[str, Any]) -> MemoryVersion:
        provenance = Provenance(_text(item.get('prov_run')), _text(item.get('prov_comment')),
                                _text(item.get('prov_person')), _text(item.get('prov_task')))
        return cls(**_plain_fields(cls, item), provenance=provenance,
                   feedback_ids=tuple(json.loads(_text(item.get('feedback_ids')) or '[]')))


@dataclass(frozen=True)
class AgentMemory:
    """A memory as it stands: ``statement``, ``confidence`` and ``review_by`` are its approved version's (``''``,
    0 and ``''`` before one is approved); ``latest_statement`` is its latest version's."""

    memory_id: str
    scope: Scope
    subject: str
    kind: str
    status: str
    latest_version: int
    approved_version: int
    statement: str
    latest_statement: str
    confidence: float
    review_by: str
    confirmations: int
    revision: int
    created_at: str
    updated_at: str

    @classmethod
    def from_item(cls, item: Mapping[str, Any]) -> AgentMemory:
        return cls(**_plain_fields(cls, item), scope=_scope_of(item))


@dataclass(frozen=True)
class Learned:
    memory: AgentMemory
    #: True when the statement was in the scope already: that memory was confirmed, none was created.
    confirmed: bool
    proposal: PackProposal | None = None


@dataclass(frozen=True)
class Confirmation:
    memory: AgentMemory
    #: False when this source had confirmed the memory already, or the memory counts no more sources.
    counted: bool
    proposal: PackProposal | None = None


def _check_ws(ws: str) -> None:
    if not WS.fullmatch(ws):
        raise AgentMemoryError('not a workspace id')


def _check_room(heads: Sequence[AgentMemory]) -> None:
    """A new memory fits its scope: at most ``MAX_PER_SCOPE`` live and ``MAX_STORED_PER_SCOPE`` in all."""
    if sum(head.status != ARCHIVED for head in heads) >= MAX_PER_SCOPE:
        raise AgentMemoryConflict(f'this scope holds {MAX_PER_SCOPE} memories already: forget some first')
    if len(heads) >= MAX_STORED_PER_SCOPE:
        raise AgentMemoryConflict(f'this scope holds {MAX_STORED_PER_SCOPE} memories, forgotten ones included: '
                                  'restore and edit a forgotten one instead')


def may_approve(scope: Scope, actor: Actor) -> bool:
    """A repository's or a role's memory: an administrator; a person's: that person (never an agent)."""
    if actor.kind != 'person':
        return False
    return actor.id == scope.person if scope.kind == 'person' else actor.admin


def _approver(scope: Scope, actor: Actor, what: str) -> None:
    if not may_approve(scope, actor):
        who = 'the person it is about' if scope.kind == 'person' else 'an administrator'
        raise AgentMemoryForbidden(f'only {who} {what} a {scope.kind} memory')


def _writer(scope: Scope, actor: Actor) -> None:
    if actor.kind != 'person':
        raise AgentMemoryForbidden('an agent learns a memory; only a person writes or edits one')
    if scope.kind == 'person' and actor.id != scope.person:
        raise AgentMemoryForbidden("a person's memory is written and edited only by that person")


def _log_pk(ws: str, scope: Scope) -> str:
    """(8.00.00, stream A4) A repository or role scope's audit partition for its people's decisions' log rows:
    ``WS#<ws>#AUDIT#engineering#memory#REPO#<connection>`` or ``…#memory#ROLE#<connection>#<role>``."""
    if scope.kind == 'person':
        raise AgentMemoryError("a person's own memory keeps its log in its own partition")
    _check_ws(ws)
    return scope.partition(ws).replace(f'WS#{ws}#AMEM#', f'WS#{ws}#AUDIT#engineering#memory#', 1)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return f'amem_{secrets.token_hex(8)}'


@dataclass(frozen=True)
class AgentMemoryStore:
    #: A low-level DynamoDB client on ``voc-engineering``.
    client: Any
    table: str
    #: Whether a user id is a signed-in user of this deployment (its user directory): a person memory is never kept
    #: for anyone else, such as someone who exists only on the repository host.
    is_user: Callable[[str], bool]
    now: Callable[[], datetime] = _utc_now
    new_id: Callable[[], str] = _new_id

    # ── reads ────────────────────────────────────────────────────────────────
    def _key(self, ws: str, scope: Scope, sk: str) -> dict[str, Any]:
        _check_ws(ws)
        return {'pk': {'S': scope.partition(ws)}, 'sk': {'S': sk}}

    def _heads(self, ws: str, scope: Scope) -> list[AgentMemory]:
        """The memories of the scope that apply to its connection (bounded: ``MAX_STORED_PER_SCOPE``)."""
        _check_ws(ws)
        items = partition_rows(self.client, self.table, scope.partition(ws), f'MEM#{scope.connection}#',
                               max_items=MAX_STORED_PER_SCOPE)
        return [AgentMemory.from_item(item) for item in items]

    def _row(self, ws: str, scope: Scope, sk: str, what: str) -> dict[str, Any]:
        found = get_row(self.client, self.table, self._key(ws, scope, sk))
        if found is None:
            raise AgentMemoryNotFound(f'no such {what}')
        return found

    def _head(self, ws: str, scope: Scope, memory_id: str) -> AgentMemory:
        found = AgentMemory.from_item(self._row(ws, scope, f'MEM#{scope.connection}#{memory_id}', 'memory'))
        if found.scope != scope:
            raise AgentMemoryNotFound('no such memory')
        return found

    def _version(self, ws: str, scope: Scope, memory_id: str, version: int) -> MemoryVersion:
        return MemoryVersion.from_item(self._row(ws, scope, f'VER#{memory_id}#{version:06d}', 'version'))

    def agent_memory_history(self, ws: str, scope: Scope, memory_id: str, *, by: Actor) -> list[MemoryVersion]:
        """Every version of a memory, oldest first (D1: none is replaced). A person's are read by that person only."""
        _writer(scope, by)
        head = self._head(ws, scope, memory_id)
        return [self._version(ws, scope, memory_id, n) for n in range(1, head.latest_version + 1)]

    def agent_memories(self, ws: str, scope: Scope, *, by: Actor) -> list[AgentMemory]:
        """Every memory of the scope for its connection, forgotten ones included (bounded: ``MAX_STORED_PER_SCOPE``),
        for its approver (8.00.00, G204: the curation routes; an administrator never reads a person's)."""
        _approver(scope, by, 'reads')
        return self._heads(ws, scope)

    def agent_memory(self, ws: str, scope: Scope, memory_id: str, *, by: Actor) -> AgentMemory:
        """One memory as it stands, for its approver (``AgentMemoryNotFound`` for none)."""
        _approver(scope, by, 'reads')
        return self._head(ws, scope, memory_id)

    def _erased(self, ws: str, person: str) -> bool:
        """Whether an erasure refuses ``person`` to this scope's memory now: the deployment's tombstone (everywhere)
        or, since 8.00.00 per workspace, the scope's own (a workspace's own erasure, erasure.py), each unless an admin
        lifted it (shared/agent_memory_lifts.py: the tombstone, its lift, a later erasure's tombstone; key reads)."""
        _check_ws(ws)
        return is_refused(lambda pk, sk: get_row(self.client, self.table, {'pk': {'S': pk}, 'sk': {'S': sk}}),
                          ws, person)

    # ── checks ───────────────────────────────────────────────────────────────
    def _check_run(self, ws: str, scope: Scope, run: RunContext, *, learning: bool) -> None:
        """An agent acts only within its run: its connection, its own role's lessons, the people on its task. A
        learned person memory applies to the run's connection; a person's own one is read and confirmed only."""
        allowed = {run.connection} if learning or scope.kind != 'person' else {run.connection, ''}
        if scope.connection not in allowed:
            raise AgentMemoryForbidden('an agent remembers only for the connection its run is for')
        if scope.kind == 'role' and scope.role != run.role:
            raise AgentMemoryForbidden("an agent learns and confirms its own role's lessons only")
        if scope.kind == 'person':
            if scope.person not in run.people:
                raise AgentMemoryForbidden("an agent remembers only the people on its task")
            if not self.is_user(scope.person) or self._erased(ws, scope.person):
                raise AgentMemoryForbidden('a person memory is kept only for a signed-in user of this deployment')

    def _check_provenance(self, provenance: Provenance, by: Actor | RunContext, rules: CitationRules | None) -> None:
        if provenance.comment_url and (rules is None or not rules.valid(provenance.comment_url)):
            raise AgentMemoryError("a comment's provenance is a review comment on the connection's own host")
        if isinstance(by, RunContext):
            if provenance.person:
                raise AgentMemoryError("an agent's provenance is its run or a review comment, never a person")
            if provenance.run_id and provenance.run_id != by.run_id:
                raise AgentMemoryForbidden("an agent's provenance is its own run")
        elif provenance.run_id:
            raise AgentMemoryError("a person's provenance is themselves or a review comment, never a run")
        elif provenance.person and (provenance.person != by.id or not self.is_user(provenance.person)):
            raise AgentMemoryForbidden('a person speaks only for themselves, as a signed-in user of this deployment')

    # ── writes ───────────────────────────────────────────────────────────────
    def _transact(self, items: list[dict[str, Any]], conflict: str) -> None:
        transact_or_refuse(self.client, items, AgentMemoryConflict(conflict))

    def _reference(self, ws: str, scope: Scope, person: str) -> list[dict[str, Any]]:
        """The person's ``REF#`` row for ``scope``'s partition (an unconditional Put: the same row each time), so an
        erasure finds every partition naming them; none for their own partition, which an erasure deletes."""
        own = Scope('person', person=person)
        if own.partition(ws) == scope.partition(ws):
            return []
        if self._erased(ws, person):
            # Never a REF# row in an erased person's deleted partition: whatever path got here, they are refused.
            raise AgentMemoryForbidden('this person was erased: nothing is remembered of them again')
        return [{'Put': {'TableName': self.table, 'Item': {
            **self._key(ws, own, f'REF#{scope.partition(ws)}'), 'partition': {'S': scope.partition(ws)}}}}]

    def _log_key(self, ws: str, scope: Scope, by: Actor, sk: str) -> dict[str, Any]:
        """Where a log row goes: (8.00.00, stream A4) a person's decision on a repository or role memory in the
        scope's audit partition (``_log_pk``), as every audit trail, the person by their sub alone, so an erasure has
        nothing in it to rewrite; an agent's or the platform's (no person named) and any decision on a person's own
        memory in the memory's partition, as before (a person's own partition is deleted whole by their erasure, which
        keeps the person only as a hash: an audit row there would outlive it)."""
        if by.kind != 'person' or scope.kind == 'person':
            return self._key(ws, scope, sk)
        return {'pk': {'S': _log_pk(ws, scope)}, 'sk': {'S': sk}}

    def _log(self, ws: str, scope: Scope, memory_id: str, revision: int, event: str, by: Actor, at: str,
             version: int, reason: str = '') -> list[dict[str, Any]]:
        """The create-only log row (``reason``: why a memory was forgotten, a code such as the retention pass's
        ``past_review``; where it goes: ``_log_key``), and the actor's reference when a person writes it."""
        log = {**self._log_key(ws, scope, by, f'LOG#{memory_id}#{revision:06d}'), 'event': {'S': event},
               'by': {'S': by.id}, 'by_kind': {'S': by.kind}, 'at': {'S': at}, 'version': {'N': str(version)}}
        if reason:
            log['reason'] = {'S': reason}
        row = _put(log, self.table)
        return [row, *(self._reference(ws, scope, by.id) if by.kind == 'person' else [])]

    def _version_item(self, ws: str, scope: Scope, memory_id: str, version: int, *, approved: bool, statement: str,
                      confidence: float, review_by: str, provenance: Provenance, feedback_ids: Sequence[str],
                      by: Actor, base_version: int, at: str) -> dict[str, Any]:
        item: dict[str, Any] = {
            **self._key(ws, scope, f'VER#{memory_id}#{version:06d}'), 'memory_id': {'S': memory_id},
            'version': {'N': str(version)}, 'status': {'S': APPROVED if approved else DRAFT},
            'statement': {'S': statement}, 'confidence': {'N': repr(confidence)}, 'review_by': {'S': review_by},
            'prov_run': {'S': provenance.run_id}, 'prov_comment': {'S': provenance.comment_url},
            'prov_person': {'S': provenance.person}, 'prov_task': {'S': provenance.task_id}, 'feedback_ids': {'S': json.dumps(list(feedback_ids))},
            'author': {'S': by.id}, 'author_kind': {'S': by.kind}, 'base_version': {'N': str(base_version)},
            'created_at': {'S': at}}
        if approved:
            item.update({'approved_by': {'S': by.id}, 'approved_at': {'S': at}})
        return item

    def learn_agent_memory(self, ws: str, scope: Scope, memory: MemoryInput, *, run: RunContext,
                           review_texts: Iterable[str], rules: CitationRules | None = None) -> Learned:
        """An agent's learned memory, a draft (or a confirmation of the same statement already in the scope).
        ``review_texts``: the reviews the run cited (required: the review-quote check is never skipped);
        ``rules``: the connection's host, for a comment's provenance."""
        self._check_run(ws, scope, run, learning=True)
        self._check_provenance(memory.provenance, run, rules)
        if check_confidence(memory.confidence) < LEARNED_CONFIDENCE_MIN:
            raise AgentMemoryError(f'a learned memory needs a confidence of {LEARNED_CONFIDENCE_MIN} or more; '
                                   'this one is not kept')
        return self._create(ws, scope, memory, by=run.agent, review_texts=review_texts, learned=True)

    def write_agent_memory(self, ws: str, scope: Scope, memory: MemoryInput, *, by: Actor,
                           review_texts: Iterable[str], rules: CitationRules | None = None) -> Learned:
        """A person's memory: approved at once when they may approve the scope (an administrator for a repository
        or a role, the person for their own), else a draft."""
        _writer(scope, by)
        if not self.is_user(by.id) or self._erased(ws, by.id):
            raise AgentMemoryForbidden('only a signed-in user of this deployment writes a memory')
        self._check_provenance(memory.provenance, by, rules)
        # A person's memory is theirs to state: its confidence is 1.
        return self._create(ws, scope, replace(memory, confidence=1.0), by=by, review_texts=review_texts,
                            learned=False)

    def _create(self, ws: str, scope: Scope, memory: MemoryInput, *, by: Actor, review_texts: Iterable[str],
                learned: bool) -> Learned:
        subject, kind = check_subject(memory.subject), check_kind(scope, memory.kind)
        statement = clean_statement(memory.statement, review_texts)
        feedback_ids = check_feedback_ids(memory.feedback_ids)
        now = self.now()
        review_by = review_date(now.date(), memory.review_by).isoformat()
        heads = self._heads(ws, scope)
        for head in heads:
            said = [s for s in (head.statement, head.latest_statement) if s]
            if head.subject != subject or not any(same_statement(s, statement) for s in said):
                continue
            if head.status != ARCHIVED:
                confirmed = self._confirm(ws, head, memory.provenance, by)
                return Learned(confirmed.memory, True, confirmed.proposal)
            if learned:
                raise AgentMemoryConflict('this memory was forgotten: automation never learns it again '
                                          '(a person can restore it)')
        _check_room(heads)
        approved = not learned and may_approve(scope, by)
        memory_id, at = self.new_id(), now.isoformat()
        head_item, items = self._new_memory(
            ws, scope, memory_id, subject=subject, kind=kind, statement=statement,
            confidence=check_confidence(memory.confidence), review_by=review_by, provenance=memory.provenance,
            feedback_ids=feedback_ids, by=by, approved=approved, at=at)
        if approved:
            items += self._log(ws, scope, memory_id, 1, APPROVED, by, at, 1)
        elif by.kind == 'person':
            items += self._reference(ws, scope, by.id)
        self._transact(items, 'a memory with this id exists already: try again')
        return Learned(AgentMemory.from_item(head_item), False)

    def _new_memory(self, ws: str, scope: Scope, memory_id: str, *, subject: str, kind: str, statement: str,
                    confidence: float, review_by: str, provenance: Provenance, feedback_ids: Sequence[str], by: Actor,
                    approved: bool, at: str,
                    version_extra: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """A new memory's head and the transaction's create-only puts of it, its first version (``version_extra``
        added to that version's row) and its source's confirmation row."""
        head_item: dict[str, Any] = {
            **self._key(ws, scope, f'MEM#{scope.connection}#{memory_id}'), 'memory_id': {'S': memory_id},
            'scope_kind': {'S': scope.kind}, 'connection': {'S': scope.connection}, 'role': {'S': scope.role},
            'person': {'S': scope.person}, 'subject': {'S': subject}, 'kind': {'S': kind},
            'status': {'S': ACTIVE if approved else PROPOSED}, 'latest_version': {'N': '1'},
            'approved_version': {'N': '1' if approved else '0'}, 'latest_statement': {'S': statement},
            'statement': {'S': statement if approved else ''},
            'confidence': {'N': repr(confidence if approved else 0.0)},
            'review_by': {'S': review_by if approved else ''}, 'confirmations': {'N': '0'},
            'revision': {'N': '1'}, 'created_at': {'S': at}, 'updated_at': {'S': at}}
        version = self._version_item(ws, scope, memory_id, 1, approved=approved, statement=statement,
                                     confidence=confidence, review_by=review_by, provenance=provenance,
                                     feedback_ids=feedback_ids, by=by, base_version=0, at=at)
        items = [_put(head_item, self.table), _put({**version, **(version_extra or {})}, self.table),
                 # The source it was learned from never confirms it again.
                 _put(self._confirmation_item(ws, scope, memory_id, provenance, at), self.table)]
        return head_item, items

    # ── a run's repository memory (8.00.00) ──────────────────────────────────
    def remember_repository(self, ws: str, connection: str, entries: Sequence[RepositoryEntry], *, run_id: str,
                            step: str, commit: str, review_hashes: Sequence[str] = ()) -> list[RepositorySaved]:
        """(8.00.00, the owner's decision of 2026-12-26) A flow's memory write of scope ``repo``: each entry
        (``repository.repository_entries``) as the connection's ``repository_fact`` memory on its topic, approved at
        once by the run's step: a new memory, or the topic's memory's next version (the older ones kept, D1), or
        nothing (``unchanged``, ``forgotten``). Provenance on each version: the run, ``step`` and ``commit``. One
        bounded read of the scope, then one transaction an entry of create-only puts and (for a next version) the
        memory's update on the revision it was read at; never a delete. An entry refused (its statement's hygiene, the
        scope full, a race) is answered with why, and the others are still written. ``review_hashes``: the sentence
        hashes of the reviews the run cites (its META's, connectors/records.py ``cited_review_hashes``), so an entry
        that quotes one is refused as a learned memory is."""
        scope = Scope('repository', connection)
        by = Actor(f'{RUN_AUTHOR_PREFIX}{run_id}', 'agent', connection=connection)
        heads = self._heads(ws, scope)
        facts = {head.subject: head for head in heads if head.kind == REPOSITORY_FACT}
        extra = {'prov_step': {'S': step}, 'prov_commit': {'S': commit}}
        saved = []
        for entry in entries:
            try:
                saved.append(self._remember_fact(ws, scope, facts.get(entry.subject), entry, heads, by=by,
                                                 provenance=Provenance(run_id=run_id), extra=extra,
                                                 review_hashes=review_hashes))
            except AgentMemoryError as refused:
                found = facts.get(entry.subject)
                saved.append(RepositorySaved(found.memory_id if found else '', 0, entry.subject,
                                             f'not saved: {str(refused)[:200]}'))
        return saved

    def _remember_fact(self, ws: str, scope: Scope, head: AgentMemory | None, entry: RepositoryEntry,
                       heads: Sequence[AgentMemory], *, by: Actor, provenance: Provenance,
                       extra: Mapping[str, Any], review_hashes: Sequence[str]) -> RepositorySaved:
        subject = check_subject(entry.subject)
        statement = clean_statement(entry.statement, (), review_hashes=review_hashes)
        if head is not None and head.status == ARCHIVED:
            return RepositorySaved(head.memory_id, head.approved_version, subject, FORGOTTEN)
        if head is not None and head.approved_version == head.latest_version and same_statement(head.statement,
                                                                                                 statement):
            return RepositorySaved(head.memory_id, head.approved_version, subject, UNCHANGED)
        now = self.now()
        at, review_by = now.isoformat(), review_date(now.date(), None).isoformat()
        if head is None:
            _check_room(heads)
            memory_id = self.new_id()
            _head, items = self._new_memory(ws, scope, memory_id, subject=subject, kind=REPOSITORY_FACT,
                                            statement=statement, confidence=LEARNED_CONFIDENCE_MIN, review_by=review_by,
                                            provenance=provenance, feedback_ids=(), by=by, approved=True, at=at,
                                            version_extra=extra)
            self._transact([*items, *self._log(ws, scope, memory_id, 1, APPROVED, by, at, 1)],
                           'a memory with this id exists already: try again')
            return RepositorySaved(memory_id, 1, subject, CREATED)
        number, revision = head.latest_version + 1, head.revision + 1
        item = {**self._version_item(ws, scope, head.memory_id, number, approved=True, statement=statement,
                                     confidence=LEARNED_CONFIDENCE_MIN, review_by=review_by, provenance=provenance,
                                     feedback_ids=(), by=by, base_version=head.latest_version, at=at), **extra}
        row = MemoryVersion.from_item(item)
        self._transact([_put(item, self.table), self._head_update(ws, head, revision, at, approved=row, latest=row),
                        *self._log(ws, scope, head.memory_id, revision, APPROVED, by, at, number)],
                       'the memory changed meanwhile: the next run says it again')
        return RepositorySaved(head.memory_id, number, subject, SUPERSEDED)

    def _confirmation_item(self, ws: str, scope: Scope, memory_id: str, provenance: Provenance,
                           at: str) -> dict[str, Any]:
        return {**self._key(ws, scope, f'CONF#{memory_id}#{sha256_hex(provenance.source)[:24]}'),
                'source': {'S': provenance.source}, 'comment_url': {'S': provenance.comment_url}, 'at': {'S': at}}

    def _confirm(self, ws: str, head: AgentMemory, provenance: Provenance, by: Actor) -> Confirmation:
        scope = head.scope
        if head.confirmations >= MAX_CONFIRMATIONS:
            return Confirmation(head, False, self._proposal(ws, head))
        conf = self._confirmation_item(ws, scope, head.memory_id, provenance, self.now().isoformat())
        try:
            self.client.transact_write_items(TransactItems=[
                _put(conf, self.table),
                {'Update': {'TableName': self.table, 'Key': self._key(ws, scope, f'MEM#{scope.connection}#'
                                                                                   f'{head.memory_id}'),
                            'UpdateExpression': 'ADD confirmations :one',
                            'ConditionExpression': '#s <> :archived AND confirmations < :cap',
                            'ExpressionAttributeNames': {'#s': 'status'},
                            'ExpressionAttributeValues': {':one': {'N': '1'}, ':archived': {'S': ARCHIVED},
                                                          ':cap': {'N': str(MAX_CONFIRMATIONS)}}}},
                *(self._reference(ws, scope, by.id) if provenance.person else [])])
        except ClientError as exc:
            if is_key_collision(exc, put_index=0):
                return Confirmation(self._head(ws, scope, head.memory_id), False)
            if is_key_collision(exc, put_index=1):
                found = self._head(ws, scope, head.memory_id)
                if found.status == ARCHIVED:
                    raise AgentMemoryConflict('the memory was forgotten meanwhile') from exc
                return Confirmation(found, False)
            raise
        found = self._head(ws, scope, head.memory_id)
        return Confirmation(found, True, self._proposal(ws, found))

    def confirm_agent_memory(self, ws: str, scope: Scope, memory_id: str, *,
                             by: Actor | RunContext) -> Confirmation:
        """One more source saying a memory still holds: an agent's own run (from its ``RunContext``, within its
        run as ``learn_agent_memory`` is), or a person as themselves; each source counts once."""
        if isinstance(by, RunContext):
            self._check_run(ws, scope, by, learning=False)
            provenance, actor = Provenance(run_id=by.run_id), by.agent
        else:
            if by.kind != 'person' or not self.is_user(by.id) or self._erased(ws, by.id):
                raise AgentMemoryForbidden('an agent confirms from its run; a person as a signed-in user')
            if scope.kind == 'person' and by.id != scope.person:
                raise AgentMemoryForbidden("a person's memory is confirmed by its agents and by that person only")
            provenance, actor = Provenance(person=by.id), by
        head = self._head(ws, scope, memory_id)
        if head.status == ARCHIVED:
            raise AgentMemoryConflict('a forgotten memory is not confirmed: restore it first')
        return self._confirm(ws, head, provenance, actor)

    def _proposal(self, ws: str, head: AgentMemory) -> PackProposal | None:
        if head.scope.kind == 'person' or head.status != ACTIVE or head.confirmations < PACK_CONFIRMATIONS:
            return None
        version = self._version(ws, head.scope, head.memory_id, head.approved_version)
        confirmations = partition_rows(self.client, self.table, head.scope.partition(ws), f'CONF#{head.memory_id}#',
                                       max_items=MAX_CONFIRMATIONS + 1)
        urls = {version.provenance.comment_url, *(_text(item.get('comment_url')) for item in confirmations)}
        return PackProposal(connection=head.scope.connection, memory_id=head.memory_id, version=version.version,
                            document=PACK_DOCUMENT[head.kind], subject=head.subject, claim=head.statement,
                            confirmations=head.confirmations, citations=tuple(sorted(urls - {''})),
                            feedback_ids=version.feedback_ids)

    def approve_agent_memory(self, ws: str, scope: Scope, memory_id: str, version: int, *, by: Actor) -> AgentMemory:
        """The approver makes a draft version the memory's approved one (approving it again answers it as it is)."""
        _approver(scope, by, 'approves')
        head = self._head(ws, scope, memory_id)
        row = self._version(ws, scope, memory_id, version)
        if row.status == APPROVED:
            return head
        if head.status == ARCHIVED:
            raise AgentMemoryConflict('a forgotten memory is restored before a version of it is approved')
        if version < head.approved_version or row.base_version < head.approved_version:
            raise AgentMemoryConflict(f'version {version} was written on version {row.base_version}, and version '
                                      f'{head.approved_version} is approved since: edit that one instead')
        at, revision = self.now().isoformat(), head.revision + 1
        self._transact([
            {'Update': {'TableName': self.table, 'Key': self._key(ws, scope, f'VER#{memory_id}#{version:06d}'),
                        'UpdateExpression': 'SET #s = :approved, approved_by = :by, approved_at = :at',
                        'ConditionExpression': '#s = :draft', 'ExpressionAttributeNames': {'#s': 'status'},
                        'ExpressionAttributeValues': {':approved': {'S': APPROVED}, ':draft': {'S': DRAFT},
                                                      ':by': {'S': by.id}, ':at': {'S': at}}}},
            self._head_update(ws, head, revision, at, approved=row),
            *self._log(ws, scope, memory_id, revision, APPROVED, by, at, version),
        ], 'the memory changed meanwhile: read it again')
        return self._head(ws, scope, memory_id)

    def _head_update(self, ws: str, head: AgentMemory, revision: int, at: str, *, approved: MemoryVersion | None = None,
                     status: str = '', latest: MemoryVersion | None = None) -> dict[str, Any]:
        """The memory row's change, conditioned on the revision it was read at."""
        sets = ['revision = :rev', 'updated_at = :at']
        values: dict[str, Any] = {':rev': {'N': str(revision)}, ':was': {'N': str(head.revision)}, ':at': {'S': at}}
        if approved is not None:
            sets += ['approved_version = :av', 'statement = :st', 'confidence = :c', 'review_by = :rb']
            values.update({':av': {'N': str(approved.version)}, ':st': {'S': approved.statement},
                           ':c': {'N': repr(approved.confidence)}, ':rb': {'S': approved.review_by}})
            status = status or ACTIVE
        if latest is not None:
            sets += ['latest_version = :lv', 'latest_statement = :ls']
            values.update({':lv': {'N': str(latest.version)}, ':ls': {'S': latest.statement}})
        names: dict[str, str] = {}
        if status:
            sets.append('#s = :status')
            names['#s'] = 'status'
            values[':status'] = {'S': status}
        key = self._key(ws, head.scope, f'MEM#{head.scope.connection}#{head.memory_id}')
        update: dict[str, Any] = {'TableName': self.table, 'Key': key, 'UpdateExpression': 'SET ' + ', '.join(sets),
                                  'ConditionExpression': 'revision = :was', 'ExpressionAttributeValues': values}
        if names:
            update['ExpressionAttributeNames'] = names
        return {'Update': update}

    def edit_agent_memory(self, ws: str, scope: Scope, memory_id: str, *, base_version: int, by: Actor,
                          review_texts: Iterable[str], statement: str | None = None,
                          review_by: date | None = None) -> AgentMemory:
        """A person's edit: a new version on the latest one, ``base_version`` (the statement, else the base's, and
        the review date, else ``DEFAULT_REVIEW_DAYS`` ahead: an unchanged edit is a person's "still true").
        Approved at once when its author may approve the scope, else a draft."""
        _writer(scope, by)
        head = self._head(ws, scope, memory_id)
        if head.status == ARCHIVED:
            raise AgentMemoryConflict('a forgotten memory is restored before it is edited')
        if base_version != head.latest_version:
            raise AgentMemoryConflict(f'version {head.latest_version} is the latest now: edit that one')
        base = self._version(ws, scope, memory_id, base_version)
        text = clean_statement(base.statement if statement is None else statement, review_texts)
        now = self.now()
        at, number, revision = now.isoformat(), base_version + 1, head.revision + 1
        approved = may_approve(scope, by)
        item = self._version_item(ws, scope, memory_id, number, approved=approved, statement=text, confidence=1.0,
                                  review_by=review_date(now.date(), review_by).isoformat(),
                                  provenance=Provenance(person=by.id), feedback_ids=base.feedback_ids, by=by,
                                  base_version=base_version, at=at)
        row = MemoryVersion.from_item(item)
        items = [_put(item, self.table),
                 self._head_update(ws, head, revision, at, latest=row, approved=row if approved else None)]
        if approved:
            items += self._log(ws, scope, memory_id, revision, APPROVED, by, at, number)
        else:
            items += self._reference(ws, scope, by.id)
        self._transact(items, 'the memory changed meanwhile: read it again')
        return self._head(ws, scope, memory_id)

    def _set_status(self, ws: str, scope: Scope, memory_id: str, by: Actor, *, forget: bool,
                    reason: str = '') -> AgentMemory:
        _approver(scope, by, 'forgets' if forget else 'restores')
        head = self._head(ws, scope, memory_id)
        if (head.status == ARCHIVED) == forget:
            return head
        status = ARCHIVED if forget else (ACTIVE if head.approved_version else PROPOSED)
        at, revision = self.now().isoformat(), head.revision + 1
        self._transact([self._head_update(ws, head, revision, at, status=status),
                        *self._log(ws, scope, memory_id, revision, FORGOTTEN if forget else RESTORED, by, at,
                                   head.latest_version, reason)], 'the memory changed meanwhile: read it again')
        return self._head(ws, scope, memory_id)

    def forget_agent_memory(self, ws: str, scope: Scope, memory_id: str, *, by: Actor,
                            reason: str = '') -> AgentMemory:
        """Archived: out of every recall and never learned again by automation; restorable, never deleted.
        ``reason``: a code kept on the log row (the retention pass's, retention.py)."""
        return self._set_status(ws, scope, memory_id, by, forget=True, reason=reason)

    def restore_agent_memory(self, ws: str, scope: Scope, memory_id: str, *, by: Actor) -> AgentMemory:
        """A forgotten memory back as it was: active when it has an approved version, else a draft again."""
        return self._set_status(ws, scope, memory_id, by, forget=False)

    # ── recall ───────────────────────────────────────────────────────────────
    def approved_heads(self, ws: str, scopes: Sequence[Scope]) -> list[AgentMemory]:
        """Every approved, live memory of ``scopes`` (one bounded read each): what a recall ranks (8.00.00: a flow's
        memory step's too, ``runtime/flow_steps.py``)."""
        return [head for scope in scopes for head in self._heads(ws, scope)
                if head.status == ACTIVE and head.approved_version]

    def memories_by_id(self, ws: str, scope: Scope, memory_ids: Sequence[str]) -> dict[str, AgentMemory]:
        """(8.00.00) The memories of ``scope`` that ``memory_ids`` name, as they stand now (one bounded read; a
        memory gone, or of another scope, is left out): what a flow's memory step recorded, read again for a brief."""
        wanted = frozenset(memory_ids)
        return {head.memory_id: head for head in self._heads(ws, scope)
                if head.memory_id in wanted and head.scope == scope}

    def recall_for_task(self, ws: str, run: RunContext, *, max_memories: int = DEFAULT_MAX_MEMORIES,
                        max_chars: int = DEFAULT_MAX_CHARS,
                        kinds: frozenset[str] = frozenset({'repository', 'role'})) -> Recall:
        """The memories an agent's prompt takes for its task, as its run's record names it: the connection's
        repository memories, the run's role's lessons there, and the memories of the people on the task
        (signed-in users of this deployment) that apply to the connection (their own, and those learned in it);
        approved, live, bounded, flagged and fenced (``recall.assemble``). ``kinds``: the repository's and the
        role's scopes to read (a flow's ``memory.scopes``, 7.50.00); a person's are read for the people named."""
        connection = run.connection
        scopes = [scope for scope in (Scope('repository', connection), Scope('role', connection, run.role))
                  if scope.kind in kinds]
        for person in dict.fromkeys(run.people):
            if self.is_user(person):
                scopes += [Scope('person', '', person=person), Scope('person', connection, person=person)]
        candidates = [
            Candidate(head.memory_id, head.approved_version, head.scope.label, head.kind, head.subject, head.statement,
                      head.confidence, head.confirmations, head.review_by)
            for head in self.approved_heads(ws, scopes)]
        return assemble(candidates, self.now().date(), max_memories=max_memories, max_chars=max_chars)

    # ── erasure (D5) ─────────────────────────────────────────────────────────
    def erase_person_memories(self, ws: str, person: str, *, by: Actor, legal_basis: str) -> Erasure:
        """Erase a person, for a legal obligation (an erasure request): the tombstone first, and the delete record
        when any row of theirs is found (who, what, when, the legal basis; the person only as a hash), then every row naming them in
        another scope is de-identified (one random ``erased-…`` id for this erasure), then every row of their own
        partition is deleted. Re-running it after a failure finishes it."""
        if not (by.kind == 'person' and by.admin):
            raise AgentMemoryForbidden("only an administrator erases a person's memories")
        try:
            required_legal_basis(legal_basis)
        except ValueError as exc:
            raise AgentMemoryError(str(exc)) from exc
        _check_ws(ws)
        # The erasure itself is erasure.py's (7.84.00), which voc-retention's erasure by email runs too.
        return erase_person_rows(self.client, self.table, ws, person, actor={'sub': by.id, 'kind': 'admin'},
                                 legal_basis=legal_basis, now=self.now())
