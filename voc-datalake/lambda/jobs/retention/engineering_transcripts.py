"""voc-retention's ``engineering_transcripts`` mode: the engineering agents' transcripts expire, each delete recorded
first (8.00.00, G124; the owner's answer of 2026-12-27; TENETS.md D1, D5 and tenet 7).

An engineering agent's session writes its transcript in voc-eng-workspace, under its run, agent, commit and attempt:
``ws/<scope>/runs/<run>/<agent>/commits/<sha>/_transcripts/attempt-<n>/<chunk>.jsonl`` (engineering/runtime/harness/
transcript.py; engineering/workspace/layout.py), the model's words, the tools' calls and answers, repository and issue
text. The bucket is versioned and create-only, and nothing in it expired. Now a transcript lives ``DEFAULT_DAYS`` (365)
days, or what ``-c engineeringTranscriptDays=<n>`` says (``ENGINEERING_TRANSCRIPT_DAYS`` on the worker, set by
lib/stacks/retention-engineering-transcripts.ts with the engineering agents only). Nothing else of a run expires: its
manifest, findings, gate records, patches, checkpoints, Kiro sessions, seeds and reports stay as before.

**Never S3's lifecycle** (D5: a delete of a workspace artifact is recorded): once a day (an EventBridge rule, no fixed
cost: one invocation a day and the requests it makes) voc-retention walks every engineering scope (engineering_scopes.py:
the deployment's ``walked_scopes()``, then each workspace the platform lists) and, for each run of an ended run
(META's ``status`` ``done``, ``failed`` or ``stopped``; a run with no META too) started before the cutoff (now less
the lifetime), lists its objects' versions (``ListObjectVersions`` on its run prefix, ``MAX_VERSIONS`` a step) and
deletes every version of a transcript whose own time is past the cutoff, and its delete markers: first one
``AUDIT#delete`` row in voc-engineering for the page about to go (kind ``engineering_transcripts``, the scope and the
run, how many versions, the lifetime as the reason, the actor ``voc-retention``; shared/delete_audit.py
``record_delete_first``: nothing is deleted without its row), then one ``DeleteObjects`` naming each version. A failed
delete fails the run, named (``TranscriptDeleteFailed``); the next day's run finishes (each delete is idempotent).

**Each run once, not every day** (the cost stays one day's new runs): each scope keeps one row in voc-aggregates,
``JOB#retention`` / ``TRANSCRIPTS#<scope>``: ``through``, the runs list's sort key the walk has passed (runs are listed
by their start, ``RUN#<started_at>#<run>``), and ``pending``, the runs it passed that still hold a transcript to expire
later (one under way, or whose transcripts are younger than the cutoff), at most ``MAX_PENDING``; each day the pending
runs are visited again first, then the runs list from ``through`` up to the cutoff. Once ``pending`` is full the listing
waits (``through`` stays) until some of them are done. A run under way is never touched: it may still read its
transcripts (Learn reads a failed attempt's at the run's end).

The walk hands over to a fresh invocation with its cursor before the time runs short, at most ``MAX_GENERATIONS``
times a day. The grants are the erasure's own (lib/stacks/retention-engineering-objects.ts: ListBucketVersions under
``ws/<scope>/runs/*``, DeleteObjectVersion there; retention-engineering-actors.ts: the runs lists' and META's Query for
``status``; retention-worker.ts: PutItem of voc-engineering's ``AUDIT#delete``; voc-aggregates' GetItem and PutItem).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, Final

from jobs.retention import engineering_lineage, engineering_scopes
from jobs.retention.engineering_lineage import (
    FIRST_MONTH,
    STORE_ENGINEERING,
    checked_month,
    next_month,
    run_partition,
    runlist_partition,
)
from jobs.retention.members import STORE_MEMBERS
from shared.agents_store import META_SK
from shared.delete_audit import record_delete_first
from shared.engineering_people import ENDED
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_walk import checked_key, merged, query_page, sort_key
from shared.scoped_query import SK_EQUALS

__all__ = ['DAYS_ENV', 'DEFAULT_DAYS', 'KIND', 'MODE', 'TranscriptDeleteFailed', 'handle', 'lifetime_days']

MODE: Final = 'engineering_transcripts'
#: The worker's variable naming the lifetime in days (lib/stacks/retention-engineering-transcripts.ts).
DAYS_ENV: Final = 'ENGINEERING_TRANSCRIPT_DAYS'
DEFAULT_DAYS: Final = 365
MAX_DAYS: Final = 36_500
#: The delete record's kind, and its actor (no person: the deployment's own rule).
KIND: Final = 'engineering_transcripts'
ACTOR: Final = {'sub': 'voc-retention', 'kind': 'system'}
#: An artifact kind under a commit (engineering/workspace/layout.py ``ARTIFACTS``): the transcripts' folder.
TRANSCRIPTS: Final = '_transcripts'
#: The versions one step lists and deletes (DeleteObjects' own limit), the runs list rows one step reads.
MAX_VERSIONS: Final = 1000
PAGE: Final = 100
#: The runs a scope's row may keep to visit again, and the hand-overs one day's run makes at most.
MAX_PENDING: Final = 500
#: What a scope may carry and keep at most: the listing stops once ``MAX_PENDING`` are kept, after a page at most.
_MAX_KEPT: Final = MAX_PENDING + PAGE
MAX_GENERATIONS: Final = 200
STATE_PK: Final = 'JOB#retention'
STATE_PREFIX: Final = 'TRANSCRIPTS#'
_RUN: Final = {'mode': MODE}
_BAD: Final = 'a carried engineering transcripts walk is not one'
_LIST_READ: Final = {'ProjectionExpression': '#pk, #sk', 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'}}
_META_READ: Final = {'ProjectionExpression': '#pk, #sk, #status',
                     'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#status': 'status'}}
_PART: Final = frozenset({'pending', 'runs', 'kept', 'through', 'month', 'from', 'listed', 'at', 'young', 'checked'})


class TranscriptDeleteFailed(RuntimeError):
    """S3 answered a delete with errors: the run fails, named; the next day's run deletes what is left."""


def lifetime_days(environ: Mapping[str, str]) -> int:
    """The transcripts' lifetime the worker was deployed with (``DEFAULT_DAYS`` when unset); ValueError for one that is
    not a whole number of days from 1 to ``MAX_DAYS`` (the stack refuses those at synth)."""
    raw = str(environ.get(DAYS_ENV) or DEFAULT_DAYS)
    if not raw.isdigit() or not 1 <= int(raw) <= MAX_DAYS:
        raise ValueError(f'{DAYS_ENV} must be a whole number of days from 1 to {MAX_DAYS}')
    return int(raw)


def _stamp(moment: datetime) -> str:
    """A moment as a runs list row's sort key spells a run's start (engineering/runtime/runs.py ``runlist_key``)."""
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def _run_id(listed: str) -> str:
    return listed.rsplit('#', 1)[-1]


def _month_of(listed: str) -> str:
    """The month a runs list row's run started in (``RUN#<yyyy-mm>…``)."""
    return listed[4:11]


def _is_transcript(key: str, scope: str, run_id: str) -> bool:
    """Whether ``key`` is one of the run's transcripts (``ws/<scope>/runs/<run>/<agent>/commits/<sha>/_transcripts/…``)."""
    parts = key.split('/')
    return (len(parts) > 8 and parts[:4] == ['ws', scope, 'runs', run_id] and parts[5] == 'commits'
            and parts[7] == TRANSCRIPTS)


class _Walk:
    """One invocation's walk (the module docstring)."""

    def __init__(self, tables: Mapping[str, Any], s3: Any, bucket: str, days: int, clock: Callable[[], datetime],
                 counts: dict[str, int]) -> None:
        self._engineering = tables[STORE_ENGINEERING]
        self._view = table_view(None, self._engineering)
        self._aggregates = tables['aggregates']
        self._listing = tables.get(STORE_MEMBERS)
        self._s3, self._bucket, self._days, self._clock = s3, bucket, days, clock
        self._cutoff = clock() - timedelta(days=days)
        self.counts = counts

    # ── The scopes ────────────────────────────────────────────────────────────────────────────────────────────────

    def step(self, cursor: Mapping[str, Any]) -> dict[str, Any] | None:
        """One step from ``cursor`` (``{position, part}``; ``part`` None at a scope's start); None once every scope
        is walked."""
        fixed = engineering_lineage.walked_scopes()
        position = cursor.get('position')
        if not isinstance(position, Mapping):
            raise ValueError(_BAD)
        scope = engineering_scopes.current(_RUN, fixed, position, erasure=True)
        part = self._start(scope) if cursor.get('part') is None else _checked(cursor['part'])
        moved = self._scope_step(scope, part)
        if moved is not None:
            return {'position': dict(position), 'part': moved}
        self._save(scope, part)
        following = engineering_scopes.following(dict(_RUN), fixed, position, self._listing, self._clock,
                                                 erasure=True)
        return None if following is None else {'position': following, 'part': None}

    def _state_key(self, scope: str) -> dict[str, str]:
        return {'pk': STATE_PK, 'sk': f'{STATE_PREFIX}{scope}'}

    def _start(self, scope: str) -> dict[str, Any]:
        """A scope's part from its row: the runs to visit again, and where its runs list resumes."""
        row = self._aggregates.get_item(Key=self._state_key(scope), ConsistentRead=True).get('Item') or {}
        through = row.get('through') if isinstance(row.get('through'), str) else None
        # (never cut: each was passed by the runs list, so a run dropped here would never be visited again)
        pending = _sort_keys([sk for sk in row.get('pending') or [] if isinstance(sk, str)], _MAX_KEPT)
        month = _month_of(through) if through else FIRST_MONTH
        return {'pending': pending, 'runs': [], 'kept': [], 'through': through,
                'month': max(month, FIRST_MONTH), 'from': None, 'listed': False, 'at': None, 'young': False,
                'checked': False}

    def _save(self, scope: str, part: Mapping[str, Any]) -> None:
        """The scope's row once its walk is done: where its runs list was passed, the runs to visit again."""
        item: dict[str, Any] = {**self._state_key(scope), 'pending': list(part['kept']),
                                'updated_at': self._clock().isoformat()}
        if part['through']:
            item['through'] = part['through']
        self._aggregates.put_item(Item=item)

    # ── One scope ─────────────────────────────────────────────────────────────────────────────────────────────────

    def _scope_step(self, scope: str, part: dict[str, Any]) -> dict[str, Any] | None:
        """A step of the scope's walk: of the first run to visit, or a page of its runs list; None once both are done."""
        if part['pending'] or part['runs']:
            return self._visit(scope, part)
        if part['listed']:
            return None
        return self._list(scope, part)

    def _list(self, scope: str, part: dict[str, Any]) -> dict[str, Any]:
        """A page of the month's runs list after ``through``, the runs started before the cutoff; the next month at its
        end, and the listing done past the cutoff's month or once the scope keeps ``MAX_PENDING`` runs already."""
        if len(part['kept']) >= MAX_PENDING:
            return {**part, 'listed': True}
        after = part['through'] if part['through'] and _month_of(part['through']) == part['month'] else None
        condition = sort_key('#sk > :sk', {':sk': after}) if after else {}
        rows, following = query_page(self._view, runlist_partition(scope, part['month']), part['from'], Limit=PAGE,
                                     **merged(condition, _LIST_READ))
        limit = f'RUN#{_stamp(self._cutoff)}'
        listed = [str(row.get('sk') or '') for row in rows]
        early = [sk for sk in listed if sk.startswith('RUN#') and sk < limit]
        if len(early) < len(listed):   # (a run started past the cutoff: so is every later one)
            return {**part, 'runs': early, 'listed': True, 'from': None}
        if following is not None:
            return {**part, 'runs': early, 'from': following}
        if part['month'] < self._cutoff.strftime('%Y-%m'):
            return {**part, 'runs': early, 'month': next_month(part['month']), 'from': None}
        return {**part, 'runs': early, 'listed': True, 'from': None}

    def _visit(self, scope: str, part: dict[str, Any]) -> dict[str, Any]:
        """One step of the first run to visit: its META (a run under way is kept for later), then a page of its
        objects' versions, its expired transcripts deleted once recorded."""
        from_list = not part['pending']
        listed = part['runs'][0] if from_list else part['pending'][0]
        run_id = _run_id(listed)
        if not part['checked']:
            rows, _ = query_page(self._view, run_partition(scope, run_id), None, ConsistentRead=True, Limit=1,
                                 **merged(sort_key(SK_EQUALS, {':sk': META_SK}), _META_READ))
            if rows and rows[0].get('status') not in ENDED:
                return _visited(part, from_list, keep=True)   # (under way: it may still read them)
            return {**part, 'checked': True}
        request: dict[str, Any] = {'Bucket': self._bucket, 'Prefix': f'ws/{scope}/runs/{run_id}/',
                                   'MaxKeys': MAX_VERSIONS}
        if part['at']:
            request.update(KeyMarker=part['at']['key'], VersionIdMarker=part['at']['version'])
        page = self._s3.list_object_versions(**request)
        expired, young = self._expired(page, scope, run_id)
        if expired:
            self._delete(scope, run_id, expired)
        young = part['young'] or young
        if page.get('IsTruncated'):
            at = part['at'] if expired else {'key': str(page.get('NextKeyMarker') or ''),
                                             'version': str(page.get('NextVersionIdMarker') or '')}
            return {**part, 'at': at, 'young': young}
        if expired:
            return {**part, 'young': young}   # (what it deleted is gone: listed once more, from the same start)
        return _visited(part, from_list, keep=young)

    def _expired(self, page: Mapping[str, Any], scope: str, run_id: str) -> tuple[list[dict[str, Any]], bool]:
        """The page's transcript versions and delete markers past the cutoff (each ``{Key, VersionId, data}``), and
        whether any transcript version is younger (kept for a later day)."""
        expired: list[dict[str, Any]] = []
        young = False
        for name, data in (('Versions', True), ('DeleteMarkers', False)):
            for version in page.get(name) or []:
                key, modified = str(version.get('Key') or ''), version.get('LastModified')
                if not _is_transcript(key, scope, run_id) or not isinstance(modified, datetime):
                    continue
                if modified < self._cutoff:
                    expired.append({'Key': key, 'VersionId': str(version.get('VersionId') or ''), 'data': data})
                elif data:
                    young = True
        return expired, young

    def _delete(self, scope: str, run_id: str, expired: Sequence[Mapping[str, Any]]) -> None:
        """The page's expired versions deleted, its ``AUDIT#delete`` row first (raising when it cannot be written)."""
        held = sum(1 for version in expired if version['data'])
        record_delete_first(self._engineering, kind=KIND, target={'scope': scope, 'run_id': run_id}, actor=ACTOR,
                            count=held, reason=f'engineering transcripts past their {self._days}-day lifetime')
        answer = self._s3.delete_objects(Bucket=self._bucket, Delete={'Quiet': True, 'Objects': [
            {'Key': version['Key'], 'VersionId': version['VersionId']} for version in expired]})
        if answer.get('Errors'):
            raise TranscriptDeleteFailed(f'{len(answer["Errors"])} transcript version(s) could not be deleted')
        self.counts['versions'] = self.counts.get('versions', 0) + held


def _visited(part: Mapping[str, Any], from_list: bool, *, keep: bool) -> dict[str, Any]:
    """The part past its first run to visit: kept to visit again (``keep``), the runs list passed it (a listed one)."""
    listed = part['runs'][0] if from_list else part['pending'][0]
    moved = {**part, 'kept': [*part['kept'], listed] if keep else list(part['kept']), 'at': None, 'young': False,
             'checked': False}
    if from_list:
        moved.update(runs=part['runs'][1:], through=listed)
    else:
        moved['pending'] = part['pending'][1:]
    return moved


def _sort_keys(value: object, cap: int) -> list[str]:
    if not isinstance(value, list) or len(value) > cap or not all(
            isinstance(sk, str) and sk.startswith('RUN#') and len(sk) <= 128 for sk in value):
        raise ValueError(_BAD)
    return list(value)


def _checked(carried: object) -> dict[str, Any]:
    """A carried scope part (the module docstring's cursor), checked; ValueError otherwise."""
    if not isinstance(carried, Mapping) or frozenset(carried) != _PART:
        raise ValueError(_BAD)
    through, at = carried['through'], carried['at']
    if through is not None and (not isinstance(through, str) or not through.startswith('RUN#')):
        raise ValueError(_BAD)
    if at is not None and (not isinstance(at, Mapping) or frozenset(at) != {'key', 'version'}
                           or not all(isinstance(value, str) for value in at.values())):
        raise ValueError(_BAD)
    if not all(isinstance(carried[flag], bool) for flag in ('listed', 'young', 'checked')):
        raise ValueError(_BAD)
    return {'pending': _sort_keys(carried['pending'], _MAX_KEPT), 'runs': _sort_keys(carried['runs'], PAGE),
            'kept': _sort_keys(carried['kept'], _MAX_KEPT), 'through': through,
            'month': checked_month(carried['month'], _BAD), 'from': checked_key(carried['from']),
            'listed': carried['listed'], 'at': None if at is None else dict(at), 'young': carried['young'],
            'checked': carried['checked']}


def handle(event: Mapping[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str, days: int,
           time_left: Callable[[], bool], reinvoke: Callable[[dict[str, Any]], None],
           clock: Callable[[], datetime]) -> dict[str, Any]:
    """One invocation of the mode: the walk from the event's cursor (none: a day's start) while time is left, then a
    hand-over (``reinvoke``) or the day's outcome. Without the bucket or voc-engineering, nothing."""
    if not bucket or tables.get(STORE_ENGINEERING) is None:
        return {'status': 'skipped', 'reason': 'no_engineering_agents'}
    generation = event.get('generation', 0)
    if isinstance(generation, bool) or not isinstance(generation, int) or not 0 <= generation <= MAX_GENERATIONS:
        raise ValueError(_BAD)
    counts = {'versions': int(event.get('versions') or 0)}
    first = engineering_scopes.first(engineering_lineage.walked_scopes())
    cursor: dict[str, Any] | None = dict(event['cursor']) if isinstance(event.get('cursor'), Mapping) else (
        None if first is None else {'position': first, 'part': None})
    walk = _Walk(tables, s3, bucket, days, clock, counts)
    while cursor is not None and time_left():
        cursor = walk.step(cursor)
    if cursor is None:
        logger.info('Engineering transcripts expired', extra={'versions': counts['versions'], 'days': days})
        return {'status': 'completed', **counts}
    if generation >= MAX_GENERATIONS:
        logger.error('Engineering transcripts: the day\'s walk stopped at its hand-over cap; the next day goes on',
                     extra={'versions': counts['versions']})
        return {'status': 'stopped', **counts}
    reinvoke({'mode': MODE, 'cursor': cursor, 'generation': generation + 1, **counts})
    return {'status': 'handed_over', **counts}
