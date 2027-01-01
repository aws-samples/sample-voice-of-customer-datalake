"""A reaction read after a run's retrospective, carried to the next run of that role (8.00.00; docs/autonomous-
engineering.md, "People's reactions on the host").

A run's reactions are read days after it ended (its one schedule, ``reactions_read.py``), and its retrospective, the
one ``RETRO#coach`` choice of at most three failures (``loop.py``), ran at its end. That choice is never re-opened and
no row of the ended run is changed (D1). So a people's reaction failure (``reaction_failures.py``: ``pr_rejected``,
``heavy_edit``) that the run's ``RETRO#coach`` does not name is carried, as a learning record of its own, to the next
run of the same role on the same connection, whose retrospective weighs it beside its own failures, inside its own
cap of three:

    WS#<ws>#REACTFAIL#<connection>#<role> / FAIL#<origin run>#<how>    the failure: the origin run, its writer's task
                                                                       and attempt, the read it is of and the rule's
                                                                       sentence (counts and states: no handle, no text
                                                                       of the host's); written once, never changed
    WS#<ws>#REACTFAIL#<connection>#<role> / TAKEN#<origin run>#<how>   the run that took it to the coach; written once

``carry`` writes the first (create-only: carried twice is one record), when the reactions action records a read
(``LearningLoop.carry_reactions``) and again at the end of a retrospective, so a read recorded while the retrospective
was choosing is not lost. ``pending`` answers a role's carried failures no other run took (the newest
``MAX_PENDING_READ`` of them, oldest first, read past taken rows up to ``MAX_PENDING_PAGES`` Query pages: one Query a
page and one GetItem per row; past that bound a warning says failures were left unweighed). ``take`` is a run's
claim (create-only, or already this run's), made only while the run's ``RETRO#coach`` is being chosen, so each
carried failure is taken by one run. The taking run learns from it on its own last attempt of that role
(``carried``: the lesson's provenance is the run that learns it), its evidence read from the origin run's record
(only read). None of it is customer data, and none is ever deleted.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final

from engineering.bus.schema import ID, ULID
from engineering.coach.failure import Evidence
from engineering.connectors.identity import AGENT_ROLES
from engineering.learning.reaction_failures import REACTION_HOWS, WRITER_ROLES, ReactionHow
from engineering.learning.retrospective import (
    Attempt,
    FailedAttempt,
    HostReactions,
    RunRecord,
    evidence,
    is_role_scope,
    run_attempts,
)
from engineering.rows import RoleStore, amount_attr, get_row, put_once, string_attr
from shared.logging import logger

FAIL_PREFIX: Final = 'FAIL#'
TAKEN_PREFIX: Final = 'TAKEN#'
#: A role's carried failures one retrospective weighs, at most (the newest its own run did not take), and the rows of
#: each page it reads for them.
MAX_PENDING_READ: Final = 10
#: The pages a retrospective reads past taken rows, at most (so 50 rows, each with one GetItem of its claim).
MAX_PENDING_PAGES: Final = 5
#: Who writes a carried failure (D4): the learning loop, trusted code.
WRITER: Final = 'reactions'
MAX_WHY: Final = 400
_LATE_KEY: Final = re.compile(r'late#(?P<origin>[0-9A-HJKMNP-TV-Z]{26})#(?P<role>[a-z][a-z-]{0,39})'
                              r'#(?P<how>pr_rejected|heavy_edit)\Z')


class LateReactionError(ValueError):
    """A carried failure's key part off its shape."""


def late_pk(ws: str, connection: str, role: str) -> str:
    """A role's carried failures on a connection: one partition, read only by the retrospectives of that role's runs."""
    if not is_role_scope(ws, connection, role):
        raise LateReactionError('a carried failure belongs to a workspace, a connection and an agent role')
    return f'WS#{ws}#REACTFAIL#{connection}#{role}'


@dataclass(frozen=True)
class LateKey:
    """A carried failure as the taking run's ``RETRO#coach`` names it (``FailedAttempt.key``)."""

    origin: str
    role: str
    how: ReactionHow


def parse_late_key(key: str) -> LateKey | None:
    """``late#<origin run>#<role>#<how>`` parsed; None for any other key (a failure of the run's own)."""
    match = _LATE_KEY.fullmatch(key)
    how = None if match is None else _how(match.group('how'))
    if match is None or how is None or match.group('role') not in AGENT_ROLES:
        return None
    return LateKey(match.group('origin'), match.group('role'), how)


@dataclass(frozen=True)
class LateFailure:
    """A carried failure: the origin run, the writer's role, task and attempt there, how, why and the read it is of."""

    origin: str
    role: str
    how: ReactionHow
    why: str
    task_id: str
    attempt: int
    read_at: str


def _how(value: str) -> ReactionHow | None:
    return 'pr_rejected' if value == 'pr_rejected' else 'heavy_edit' if value == 'heavy_edit' else None


def _failure(item: dict[str, Any]) -> LateFailure | None:
    """A ``FAIL#`` row read back, None for one off its shape."""
    origin, role, task_id = string_attr(item, 'origin_run'), string_attr(item, 'role'), string_attr(item, 'task_id')
    how = _how(string_attr(item, 'failure'))
    if how is None or not ULID.fullmatch(origin) or role not in AGENT_ROLES or not ID.fullmatch(task_id):
        return None
    return LateFailure(origin=origin, role=role, how=how, why=string_attr(item, 'why')[:MAX_WHY], task_id=task_id,
                       attempt=int(amount_attr(item, 'attempt')), read_at=string_attr(item, 'read_at'))


@dataclass(frozen=True)
class LateReactions(RoleStore):
    def partition(self, ws: str, connection: str, role: str) -> str:
        return late_pk(ws, connection, role)

    def carry(self, ws: str, connection: str, origin: str, failure: FailedAttempt, read_at: str) -> bool:
        """``failure`` (a people's reaction failure of run ``origin``, which its ``RETRO#coach`` does not name) as a
        create-only ``FAIL#`` row of its role; False when it was carried already, or is no reaction failure."""
        if failure.how not in REACTION_HOWS or failure.origin:
            return False
        role = failure.attempt.role
        item = {**self._key(ws, connection, role, f'{FAIL_PREFIX}{origin}#{failure.how}'),
                'kind': {'S': 'late_reaction'}, 'origin_run': {'S': origin}, 'role': {'S': role},
                'failure': {'S': failure.how}, 'why': {'S': failure.why[:MAX_WHY]},
                'task_id': {'S': failure.attempt.task.task_id}, 'attempt': {'N': str(failure.attempt.attempt)},
                'read_at': {'S': read_at}, 'by': {'S': WRITER}, 'at': {'S': self.now().isoformat()}}
        return put_once(self.client, self.table, item)

    def get(self, ws: str, connection: str, key: LateKey) -> LateFailure | None:
        row = get_row(self.client, self.table, self._key(ws, connection, key.role,
                                                         f'{FAIL_PREFIX}{key.origin}#{key.how}'))
        return None if row is None else _failure(row)

    def _taken_by(self, ws: str, connection: str, found: LateFailure) -> str:
        row = get_row(self.client, self.table, self._key(ws, connection, found.role,
                                                         f'{TAKEN_PREFIX}{found.origin}#{found.how}'))
        return '' if row is None else string_attr(row, 'taken_by')

    def pending_failures(self, ws: str, run: RunRecord) -> list[FailedAttempt]:
        """Earlier runs' reaction failures carried to ``run``'s writer roles (those it has an attempt of), each on its
        own last attempt of the role."""
        attempts = run_attempts(run)
        found = (carried(attempts, late) for role in sorted({attempt.role for attempt in attempts} & WRITER_ROLES)
                 for late in self.pending(ws, run.connection, role, run.run_id))
        return [failure for failure in found if failure is not None]

    def pending(self, ws: str, connection: str, role: str, by_run: str) -> list[LateFailure]:
        """The role's carried failures no other run took (``by_run``'s own claims answered too; never one of its own
        pull request), at most ``MAX_PENDING_READ`` of them, the newest first found and answered oldest first. A page
        of taken rows is read past, up to ``MAX_PENDING_PAGES`` pages; one left unread past that bound is logged, so a
        failure never weighed is never silent."""
        found: list[LateFailure] = []
        start: dict[str, Any] | None = None
        for _page in range(MAX_PENDING_PAGES):
            answer = self.client.query(
                TableName=self.table, ConsistentRead=True, ScanIndexForward=False, Limit=MAX_PENDING_READ,
                KeyConditionExpression='pk = :pk AND begins_with(sk, :p)',
                ExpressionAttributeValues={':pk': {'S': late_pk(ws, connection, role)}, ':p': {'S': FAIL_PREFIX}},
                **({'ExclusiveStartKey': start} if start else {}))
            rows: list[dict[str, Any]] = answer.get('Items', [])
            found += [failure for failure in map(_failure, rows) if failure is not None and failure.origin != by_run
                      and self._taken_by(ws, connection, failure) in ('', by_run)]
            start = answer.get('LastEvaluatedKey')
            if len(found) >= MAX_PENDING_READ or not start:
                return list(reversed(found[:MAX_PENDING_READ]))
        logger.warning('learning: carried reaction failures past the read bound are not weighed by this run',
                       extra={'role': role, 'connection': connection,
                              'rows_read': MAX_PENDING_PAGES * MAX_PENDING_READ})
        return list(reversed(found))

    def take(self, ws: str, connection: str, failure: FailedAttempt, by_run: str) -> bool:
        """``by_run``'s claim of a carried ``failure`` (create-only): True when it is this run's (now or already)."""
        key = self._key(ws, connection, failure.attempt.role, f'{TAKEN_PREFIX}{failure.origin}#{failure.how}')
        if put_once(self.client, self.table, {**key, 'kind': {'S': 'late_reaction_taken'},
                                              'taken_by': {'S': by_run}, 'at': {'S': self.now().isoformat()}}):
            return True
        row = get_row(self.client, self.table, key)
        return row is not None and string_attr(row, 'taken_by') == by_run


def attach_attempt(attempts: Sequence[Attempt], role: str) -> Attempt | None:
    """The taking run's own last attempt of ``role`` (its board order), the one a carried failure is learned on."""
    return next((attempt for attempt in reversed(attempts) if attempt.role == role), None)


def carried(attempts: Sequence[Attempt], found: LateFailure) -> FailedAttempt | None:
    """``found`` as the taking run's failure: on its own last attempt of the role (None when it has none)."""
    attempt = attach_attempt(attempts, found.role)
    return None if attempt is None else FailedAttempt(attempt, found.how, why=found.why, origin=found.origin)


def origin_note(run_id: str, origin: str) -> str:
    """The evidence's line saying where a carried failure comes from."""
    return (f'Learned in run {run_id} from people\'s reactions to the pull request of run {origin}, read after that '
            'run\'s retrospective had chosen its failures.')


#: The failed attempt's transcript added to its evidence (the loop's ``with_transcript`` on its excerpts).
type Transcribed = Callable[[Evidence, RunRecord, FailedAttempt], Evidence]


def carried_evidence(key: LateKey, stored: LateFailure, run_id: str, origin: RunRecord | None,
                     reactions: HostReactions, transcribed: Transcribed) -> Evidence:
    """What the coach reads of a carried failure: the origin run's writer attempt as the retrospective tells it (its
    task, its moves, the rule's sentence), the origin's reactions and its transcript, and where it comes from; the
    rule's sentence and the origin alone when that run or attempt can no longer be read."""
    note = origin_note(run_id, key.origin)
    writer = None if origin is None else next(
        (attempt for attempt in run_attempts(origin)
         if (attempt.task.task_id, attempt.attempt) == (stored.task_id, stored.attempt)), None)
    if origin is None or writer is None:
        return Evidence(task=f'The {key.role} work of run {key.origin}.',
                        outputs=tuple(text for text in (stored.why, note) if text))
    found = FailedAttempt(writer, key.how, why=stored.why)
    base = evidence(found, origin, tuple(reactions(origin)))
    return transcribed(replace(base, outputs=(*base.outputs, note)), origin, found)
