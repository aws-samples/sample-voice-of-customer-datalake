"""voc-retention: the retention audit's erasure runs as the engineering phases read them (8.00.00, G72 and G73;
TENETS.md D4 and D5).

The engineering phases ask two things of an earlier erasure (engineering_citations.py ``person_state``,
engineering_lineage.py ``_unsettled``): was it of the same address, and can it still be running.

**The address (G72).** A job's ``value_hash`` is the SHA-256 of the value as typed, so an erasure of "A@x" and a later
one of "a@x", which erase the same items (shared/retention.py ``erase_filter`` matches ``strip().lower()``), had two.
Since 8.00.00 an erasure by email keeps, on its run and its audit rows, ``address_hash``: the hash of the address as
the erasure matches it, trimmed and lower-cased (``address_hash``; never ``casefold``, which would make one erasure of
addresses ``lower`` keeps apart, ß and ss among them: api/settings_handler.py ``_restart_hash``). An earlier run's
audit row has none: its job row's ``restart_hash`` (7.550.00, the value lower-cased: the same hash for an address typed
without spaces around it) stands for it, read by its key (``job_id`` and the row's workspace, one ``BatchGetItem`` a
hundred rows). Two runs are of the same address when they share one hash (``same_address``: the value's or the
address's). Not matched: an erasure before 7.550.00 typed in another case (its job row has no ``restart_hash``), and
one typed with spaces around it before 8.00.00.

**The start (G73).** An erasure's tombstones name the run that wrote them (``run_id``), and its audit row is written
when it ends (runs.py ``write_audit``). An invocation killed before that row left tombstones no row explained, so its
ids stayed on the engineering runs for good. Since 8.00.00 an erasure first puts a ``started`` row (``write_started``:
in its own partition, ``STARTED_PK`` / ``{started_at}#{run_id}``, ``status`` ``started``, written once, before its
first phase and so before any tombstone; apart from ``AUDIT#retention``, whose one row per run its readers count),
naming its job; and each invocation's claim of its job sets the job row's ``claimed_at`` before it
deletes anything (runs.py ``claim_erasure_job``). No invocation runs past ``INVOCATION_LIMIT`` (the function's
timeout), and a run's next invocation claims again before it deletes, so a run known by its start alone deletes
nothing after its job's ``claimed_at`` plus that limit (``last_end``). Past it the run is read as ended then, its walk
not complete (``effective``): a job of the address that completes the engineering runs, having started after that
time, settles its ids, as for any run whose walk did not complete. Before it the run may be under way: its ids stay.

The rows are read once a phase's invocation: the audit's partition and the started rows' (``erasure_runs``, one
strongly consistent Query each, at most ``engineering_lineage.MAX_AUDIT_ROWS`` rows each), a run's end standing over
its start, then the job rows the rows above need, by key. Their attributes: ``AUDIT_FIELDS``, the job rows'
``JOB_FIELDS``.
The worker's grants on voc-aggregates (GetItem, PutItem, UpdateItem, Query, BatchGetItem) were the table's already;
the audit-row guard names the worker the writer of ``AUDIT#retention``.

**The erased addresses (8.00.00, review retention-04 residual).** An erasure by email without a source also puts its
start, each later invocation's claim and its end in the erased addresses' record (``record_address``, shared/erased_addresses.py), which the conductor
reads before an approved plan write runs (agents/conductor/plan_erasure.py).
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention.runs import (
    ADDRESS_HASH,
    AS_DEPLOYMENT_OF,
    AUDIT_PK,
    EMAIL_FIELD,
    ENGINEERING_RUNS_COMPLETE,
    ENGINEERING_RUNS_WALKED,
    job_scope,
)
from shared import erased_addresses
from shared.aws import is_conditional_check_failure
from shared.batch_get import batch_get_all
from shared.dynamo_paging import query_all
from shared.erased_addresses import address_key
from shared.erasure_jobs import job_key
from shared.migration_freeze import aware_time
from shared.retention import JOB_WORKSPACE_FIELD
from shared.start_outcome import STARTED
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD

__all__ = ['ADDRESS_HASH', 'address_hash', 'effective', 'erasure_runs', 'hashes', 'record_address',
           'same_address', 'write_started']

STARTED_PK: Final = 'AUDIT#retention_started'
#: The job row's time of its latest claim (runs.py ``claim_erasure_job``), and its lower-cased value's hash (7.550.00).
CLAIMED_AT: Final = 'claimed_at'
RESTART_HASH: Final = 'restart_hash'
#: The longest one invocation runs: the worker's timeout (lib/stacks/retention-worker.ts, Lambda's 15-minute cap; the
#: handler's ``RUN_DEADLINE``, which a test holds equal).
INVOCATION_LIMIT: Final = timedelta(minutes=15)
#: What a started row keeps beside its key, status and start (each when the run has it): what its end's row keeps of
#: the same, never the erased value.
_STARTED_FIELDS: Final = ('mode', 'job_id', 'field', 'source', 'value_hash', ADDRESS_HASH, 'legal_basis',
                          WORKSPACE_FIELD, JOB_WORKSPACE_FIELD, AS_DEPLOYMENT_OF)
#: The attributes ``erasure_runs`` reads of each audit row.
AUDIT_FIELDS: Final = ('run_id', 'status', 'value_hash', ADDRESS_HASH, 'job_id', 'field', 'source', WORKSPACE_FIELD,
                       JOB_WORKSPACE_FIELD, AS_DEPLOYMENT_OF, 'started_at', 'finished_at', ENGINEERING_RUNS_COMPLETE,
                       ENGINEERING_RUNS_WALKED, 'erased_sources')
#: The attributes read of a job row.
JOB_FIELDS: Final = ('pk', 'sk', RESTART_HASH, CLAIMED_AT)
#: An erasure job's id (handler.py ``JOB_ID_RE``).
_JOB_ID: Final = re.compile(r'\Aer_[0-9a-f]{12}\Z')


class ErasureJobsUnreadable(RuntimeError):
    """The job rows of earlier erasures could not be read (a ``BatchGetItem`` left keys unprocessed): the job fails,
    named, and a rerun reads them again."""


def address_hash(field: object, value: str) -> str | None:
    """An erasure by email's address hash (the module docstring); None for any other field."""
    return address_key(value) if field == EMAIL_FIELD else None


def write_started(aggregates_table: Any, run: Mapping[str, Any]) -> None:
    """Put the run's started row, once (a delivery again of the same start writes nothing: its key is the run's)."""
    item = {'pk': STARTED_PK, 'sk': f"{run['started_at']}#{run['run_id']}", 'run_id': run['run_id'],
            'status': STARTED, 'started_at': run['started_at'],
            **{name: run[name] for name in _STARTED_FIELDS if run.get(name)}}
    try:
        aggregates_table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
    record_address(aggregates_table, run, erased_addresses.STARTED, str(run['started_at']))


def record_address(aggregates_table: Any, run: Mapping[str, Any], event: str, at: str) -> None:
    """For an erasure by email without a source (the one that walks the plans), the erased addresses' record of its
    start, a later invocation's claim (``alive``) or its end (shared/erased_addresses.py: the address's hash, the run,
    a workspace's own job's workspace), which the conductor reads before an approved plan write runs; nothing for any
    other run."""
    hashed = run.get(ADDRESS_HASH)
    if run.get('field') != EMAIL_FIELD or run.get('source') or not isinstance(hashed, str) or not hashed:
        return
    workspace = run.get(WORKSPACE_FIELD)
    erased_addresses.record(aggregates_table, hashed, str(run['run_id']), event, at,
                            workspace if isinstance(workspace, str) else None)


def erasure_runs(aggregates_table: Any, max_rows: int, too_many: str) -> dict[str, dict[str, Any]]:
    """Every run of the retention audit by its ``run_id`` (its end's row over its start's), each with its address
    (``address_hash``, else its job row's ``restart_hash`` for an erasure by email) and, a run known by its start
    alone, its job row's ``claimed_at``. More than ``max_rows`` rows in either partition fail the job (RuntimeError
    ``too_many``)."""
    found: dict[str, dict[str, Any]] = {}
    for partition in (AUDIT_PK, STARTED_PK):   # (the ends first: a run's end stands over its start)
        for row in _rows(aggregates_table, partition, max_rows, too_many):
            run_id = row.get('run_id')
            if isinstance(run_id, str) and run_id not in found:
                found[run_id] = dict(row)
    _with_jobs(aggregates_table, found.values())
    return found


def _rows(aggregates_table: Any, partition: str, max_rows: int, too_many: str) -> list[dict[str, Any]]:
    """``partition``'s rows, ``AUDIT_FIELDS`` only, strongly consistent; RuntimeError ``too_many`` past ``max_rows``."""
    names = {f'#a{n}': name for n, name in enumerate(('pk', *AUDIT_FIELDS))}
    rows = query_all(aggregates_table, {
        'KeyConditionExpression': '#a0 = :pk', 'ConsistentRead': True,
        'ProjectionExpression': ', '.join(name for name in names if name != '#a0'),
        'ExpressionAttributeNames': names, 'ExpressionAttributeValues': {':pk': partition}}, max_items=max_rows + 1)
    if len(rows) > max_rows:
        raise RuntimeError(too_many)
    return rows


def _needs_job(row: Mapping[str, Any]) -> bool:
    """Whether ``row`` is read with its job row: a run known by its start alone, or an erasure by email's end from
    before 8.00.00 (no ``address_hash``)."""
    return row.get('status') == STARTED or (row.get('field') == EMAIL_FIELD and not row.get(ADDRESS_HASH))


def _job_of(row: Mapping[str, Any]) -> dict[str, str] | None:
    """The key of ``row``'s job row (runs.py ``job_scope``: its job's workspace, else the deployment's), or None for a
    row naming no job id or no workspace id."""
    job_id, named = row.get('job_id'), row.get(JOB_WORKSPACE_FIELD) or row.get(WORKSPACE_FIELD)
    if not isinstance(job_id, str) or not _JOB_ID.fullmatch(job_id):
        return None
    if named and not is_workspace_id(named):   # (none named: the deployment's job partition, as job_scope reads it)
        return None
    return job_key(job_id, job_scope(row))


def _with_jobs(aggregates_table: Any, rows: Iterable[dict[str, Any]]) -> None:
    """Each row that needs it (``_needs_job``) given its job row's ``restart_hash`` (as its address, an erasure by
    email's) and ``claimed_at``: one strongly consistent ``BatchGetItem`` a hundred keys; a job row gone gives none."""
    wanted = [(row, key) for row in rows if _needs_job(row) and (key := _job_of(row)) is not None]
    keys = list({(key['pk'], key['sk']): key for _row, key in wanted}.values())
    if not keys:
        return
    names = {f'#j{n}': name for n, name in enumerate(JOB_FIELDS)}
    jobs = batch_get_all(aggregates_table, keys, failure=ErasureJobsUnreadable('Erasure jobs could not be read'),
                         read_options={'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names})
    by_key = {(str(job.get('pk')), str(job.get('sk'))): job for job in jobs}
    for row, key in wanted:
        job = by_key.get((key['pk'], key['sk'])) or {}
        restart = job.get(RESTART_HASH)
        if row.get('field') == EMAIL_FIELD and not row.get(ADDRESS_HASH) and isinstance(restart, str) and restart:
            row[ADDRESS_HASH] = restart
        if row.get('status') == STARTED and isinstance(job.get(CLAIMED_AT), str):
            row[CLAIMED_AT] = job[CLAIMED_AT]


def hashes(row: Mapping[str, Any]) -> frozenset[str]:
    """A run's hashes (its row's, or this run's): its value's and its address's."""
    return frozenset(value for value in (row.get('value_hash'), row.get(ADDRESS_HASH))
                     if isinstance(value, str) and value)


def same_address(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    """Whether two runs erased the same value: they share a hash (``hashes``)."""
    return bool(hashes(one) & hashes(other))


def last_end(row: Mapping[str, Any]) -> datetime | None:
    """The latest a run known by its start alone can still delete: its job row's ``claimed_at`` plus
    ``INVOCATION_LIMIT``; None when its job row (or its ``claimed_at``) could not be read."""
    claimed = aware_time(row.get(CLAIMED_AT))
    return None if claimed is None else claimed + INVOCATION_LIMIT


def effective(row: Mapping[str, Any], now: datetime) -> Mapping[str, Any] | None:
    """``row`` as the settle rule reads it: an ended run's row as it is; a run known by its start alone, once
    ``last_end`` is past, as one that ended then with its walk not complete (``finished_at`` that time,
    ``engineering_runs_complete`` false); None while it may still run, or when its end cannot be bounded."""
    if row.get('status') != STARTED:
        return row
    ended = last_end(row)
    now = now if now.tzinfo is not None else now.replace(tzinfo=UTC)   # (a clock without its zone reads as UTC)
    if ended is None or ended > now:
        return None
    return {**row, 'finished_at': ended.isoformat(), ENGINEERING_RUNS_COMPLETE: False}
