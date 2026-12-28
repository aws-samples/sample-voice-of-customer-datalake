"""Scorecards: how each skill version does, run by run (docs/autonomous-engineering.md, "The learning loop").

One row per skill version per run, written once by the run's retrospective and never updated (D1: there is no
counter to update in place; a version's history is its rows), in the ``voc-engineering`` table::

    WS#<ws>#SCORE#<connection>#<role>#<version> / RUN#<run>   voc-scorecard/1: tasks done, failed and needing a
                                                              person, re-posts, review rounds, attempts, cost,
                                                              session seconds; who wrote it and when (D4)

``<version>`` is the session rows' label (``<role>@<n>``; ``none`` for a role with no skill yet, ``unlabelled`` for a
label off that shape). One connection's rows are its own partition, so its scorecards are read only as the
connection is (the administrators' routes, engineering/skills/views.py, check that access; this store does not). A retried retrospective finds its row
written and leaves it (``written`` False).

``version_card`` aggregates one version's latest runs with ONE bounded Query of its partition (newest run first, at
most ``MAX_RUNS``), and their human edits with a second (below), never a whole-table read; ``compare`` reads a few
versions, two Queries each.

**The human edits** (7.10.00): what people's reactions on the host say a person had to do for a run (reviews requesting
changes, commits editing the pull request's files after its merge, a revert: ``reactions.human_edits``), as separate
create-only rows beside the version's scorecards, never a scorecard row changed::

    WS#<ws>#SCORE#<connection>#<role>#<version> / HUMAN#<run>#<read_at>   voc-scorecard-human/1

written by the reactions read (``reactions_read.py``) for each version that took part in the run, only when a read
says something other than the run's read before it. ``version_card`` sums, for the runs it read, each run's newest
such row (a second bounded Query, newest first, at most ``MAX_HUMAN_ROWS``).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

from engineering.bus.schema import ULID, WS
from engineering.connectors.identity import AGENT_ROLES
from engineering.learning.retrospective import NO_VERSION, OFF_SHAPE_VERSION, VERSION_LABEL, RunRecord, ScoreLine
from engineering.rows import amount_attr, put_once, string_attr, text_value
from engineering.workspace.layout import CONNECTION

SCHEMA: Final = 'voc-scorecard/1'
#: A version's runs one card reads, at most (one Query page: each row is well under 1 KB).
MAX_RUNS: Final = 200
DEFAULT_RUNS: Final = 50
#: The versions one comparison reads (one Query each).
MAX_COMPARED: Final = 10
#: Who writes a scorecard row (D4): the run's retrospective, trusted code.
WRITER: Final = 'retrospective'
#: Who writes a human edits row: the reactions read, trusted code.
HUMAN_WRITER: Final = 'reactions'
#: The scorecard row's counts, each a whole number (proposals/wire.py reads them by name).
SCORE_COUNTS: Final = ('tasks_done', 'tasks_failed', 'needs_human', 'reposts', 'review_rounds', 'attempts', 'seconds')
_RUN_KEY: Final = re.compile(r'RUN#(?P<run>[0-9A-HJKMNP-TV-Z]{26})\Z')
HUMAN_SCHEMA: Final = 'voc-scorecard-human/1'
HUMAN_PREFIX: Final = 'HUMAN#'
#: The human edits' rows one card reads, at most (newest first; each run's newest counts).
MAX_HUMAN_ROWS: Final = 400
_HUMAN_KEY: Final = re.compile(r'HUMAN#(?P<run>[0-9A-HJKMNP-TV-Z]{26})#[0-9T:.Z-]{1,40}\Z')
_HUMAN_COUNTS: Final = ('changes_requested', 'people_commits_after_merge', 'reverted')


class ScorecardError(ValueError):
    """A scorecard read or write refused (a key part off its shape, a bound)."""


def _label(version: str) -> str:
    if version in (NO_VERSION, OFF_SHAPE_VERSION) or VERSION_LABEL.fullmatch(version):
        return version
    raise ScorecardError('a version is <role>@<n>, none or unlabelled')


def score_pk(ws: str, connection: str, role: str, version: str) -> str:
    """A version's partition: every run it took part in, one row each."""
    if not WS.fullmatch(ws) or not CONNECTION.fullmatch(connection):
        raise ScorecardError('a scorecard belongs to a workspace and a connection')
    if role not in AGENT_ROLES:
        raise ScorecardError('a scorecard is an agent role\'s')
    return f'WS#{ws}#SCORE#{connection}#{role}#{_label(version)}'


@dataclass(frozen=True)
class VersionCard:
    """One version's latest runs, summed: ``pass_rate`` is tasks done over the tasks it ended (done, failed or
    needing a person), None when it ended none."""

    connection: str
    role: str
    version: str
    runs: int
    tasks_done: int
    tasks_failed: int
    needs_human: int
    reposts: int
    review_rounds: int
    attempts: int
    cost_usd: Decimal
    seconds: int
    #: The newest run read, and whether the bound was reached (older runs may have been left out).
    latest_run: str
    more: bool
    #: The time the runs read span: the oldest one's start, the newest one's end.
    since: str = ''
    until: str = ''
    #: Who wrote the newest row, and when (D4).
    latest_written_by: str = ''
    latest_written_at: str = ''
    #: The human edits of the runs read (7.10.00): how many of them people's reactions say needed a person's edit,
    #: and the changes requested, people's commits after the merge (no bot's, no agent's) and the reverts in all;
    #: ``human_more`` when the bound on their rows was reached (an older run's may have been left out).
    runs_with_human_edits: int = 0
    changes_requested: int = 0
    people_commits_after_merge: int = 0
    reverts: int = 0
    human_more: bool = False
    #: (8.00.00) The runs read whose row names where the version came from (``skill_scope``): every run of a card made
    #: since 8.00.00. A shared version's label is a shipped skill's before 7.50.00, so a run without one is not sure.
    scoped_runs: int = 0

    @property
    def pass_rate(self) -> float | None:
        ended = self.tasks_done + self.tasks_failed + self.needs_human
        return None if ended == 0 else self.tasks_done / ended


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _version_row(run: RunRecord, role: str, version: str, sk: str, schema: str) -> dict[str, Any]:
    """The attributes every row of a version's partition starts with, for ``run`` (a ULID, else ``ScorecardError``)."""
    if not ULID.fullmatch(run.run_id):
        raise ScorecardError('a run id is a ULID')
    return {'pk': {'S': score_pk(run.ws, run.connection, role, version)}, 'sk': {'S': sk},
            'schema': {'S': schema}, 'connection': {'S': run.connection}, 'role': {'S': role},
            'version': {'S': version}, 'run_id': {'S': run.run_id}}


@dataclass(frozen=True)
class ScorecardStore:
    #: A low-level DynamoDB client on ``voc-engineering``.
    client: Any
    table: str
    now: Callable[[], datetime] = _utc_now

    def write(self, run: RunRecord, line: ScoreLine) -> bool:
        """The version's row for the run, created once (``attribute_not_exists``); False when it was written already
        (a retried retrospective), never written over."""
        item = _version_row(run, line.role, line.version, f'RUN#{run.run_id}', SCHEMA) | {
            'run_status': {'S': run.status[:40]},
            'run_started_at': {'S': run.started_at[:40]}, 'run_ended_at': {'S': run.ended_at[:40]},
            'cost_usd': {'N': str(line.cost_usd)}, 'written_by': {'S': WRITER},
            'written_at': {'S': self.now().isoformat()},
            **{name: {'N': str(getattr(line, name))} for name in SCORE_COUNTS},
            # (8.00.00) where the version came from, as its sessions recorded it: a card is sure of its scope only
            # when every run it reads names one (``VersionCard.scoped_runs``)
            **({'skill_scope': {'S': line.scope[:20]}} if line.scope else {})}
        return put_once(self.client, self.table, item)

    def version_card(self, ws: str, connection: str, role: str, version: str, *,
                     runs: int = DEFAULT_RUNS) -> VersionCard:
        """The version's latest ``runs`` runs (1 to ``MAX_RUNS``), summed, from one Query of its partition."""
        if isinstance(runs, bool) or not 0 < runs <= MAX_RUNS:
            raise ScorecardError(f'a card reads 1-{MAX_RUNS} runs')
        answer = self.client.query(
            TableName=self.table, ConsistentRead=True, Limit=runs, ScanIndexForward=False,
            KeyConditionExpression='pk = :pk AND begins_with(sk, :run)',
            ExpressionAttributeValues={':pk': {'S': score_pk(ws, connection, role, version)}, ':run': {'S': 'RUN#'}})
        items = [item for item in answer.get('Items', []) if _RUN_KEY.fullmatch(string_attr(item, 'sk'))]

        def total(name: str) -> int:
            return sum(int(amount_attr(item, name)) for item in items)

        latest = _RUN_KEY.fullmatch(string_attr(items[0], 'sk')) if items else None
        newest, oldest = (items[0], items[-1]) if items else ({}, {})
        human, human_more = self._human(score_pk(ws, connection, role, version),
                                        {string_attr(item, 'run_id') for item in items})
        return VersionCard(connection=connection, role=role, version=version, runs=len(items),
                           runs_with_human_edits=sum(any(row.values()) for row in human),
                           changes_requested=sum(row['changes_requested'] for row in human),
                           people_commits_after_merge=sum(row['people_commits_after_merge'] for row in human),
                           reverts=sum(row['reverted'] for row in human), human_more=human_more,
                           tasks_done=total('tasks_done'), tasks_failed=total('tasks_failed'),
                           needs_human=total('needs_human'), reposts=total('reposts'),
                           review_rounds=total('review_rounds'), attempts=total('attempts'), seconds=total('seconds'),
                           cost_usd=sum((amount_attr(item, 'cost_usd') for item in items), Decimal(0)),
                           latest_run=latest.group('run') if latest else '', more=len(answer.get('Items', [])) == runs,
                           since=text_value(oldest.get('run_started_at')),
                           until=text_value(newest.get('run_ended_at')),
                           latest_written_by=text_value(newest.get('written_by')),
                           latest_written_at=text_value(newest.get('written_at')),
                           scoped_runs=sum(1 for item in items if string_attr(item, 'skill_scope')))

    def _human(self, pk: str, runs: set[str]) -> tuple[list[dict[str, int]], bool]:
        """Each of ``runs``' newest human edits row (one Query, newest first, at most ``MAX_HUMAN_ROWS``), and whether
        the bound was reached."""
        answer = self.client.query(
            TableName=self.table, ConsistentRead=True, Limit=MAX_HUMAN_ROWS, ScanIndexForward=False,
            KeyConditionExpression='pk = :pk AND begins_with(sk, :human)',
            ExpressionAttributeValues={':pk': {'S': pk}, ':human': {'S': HUMAN_PREFIX}})
        rows: list[dict[str, Any]] = answer.get('Items', [])
        newest: dict[str, dict[str, int]] = {}
        for row in rows:
            key = _HUMAN_KEY.fullmatch(string_attr(row, 'sk'))
            run = key.group('run') if key else ''
            if run in runs and run not in newest:   # (newest first: a run's first row is its latest read)
                newest[run] = {name: int(amount_attr(row, name)) for name in _HUMAN_COUNTS}
        return list(newest.values()), len(rows) == MAX_HUMAN_ROWS

    def write_human(self, run: RunRecord, role: str, version: str, read_at: str, *, changes_requested: int,
                    people_commits_after_merge: int, reverted: bool) -> bool:
        """A version's human edits for ``run`` as one read found them (``read_at``), created once
        (``attribute_not_exists``); False when that row was written already. Never a scorecard row changed."""
        item = _version_row(run, role, version, f'{HUMAN_PREFIX}{run.run_id}#{read_at[:40]}', HUMAN_SCHEMA) | {
            'read_at': {'S': read_at[:40]},
            'changes_requested': {'N': str(changes_requested)},
            'people_commits_after_merge': {'N': str(people_commits_after_merge)},
            'reverted': {'N': '1' if reverted else '0'}, 'written_by': {'S': HUMAN_WRITER},
            'written_at': {'S': self.now().isoformat()}}
        return put_once(self.client, self.table, item)

    def compare(self, ws: str, connection: str, role: str, versions: Sequence[str]) -> list[VersionCard]:
        """A few versions of one role side by side, each over its latest ``DEFAULT_RUNS`` runs (at most
        ``MAX_COMPARED`` versions, one Query each)."""
        if not 0 < len(versions) <= MAX_COMPARED or len(set(versions)) != len(versions):
            raise ScorecardError(f'a comparison reads 1-{MAX_COMPARED} versions, each once')
        return [self.version_card(ws, connection, role, version) for version in versions]
