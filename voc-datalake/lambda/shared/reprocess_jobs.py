"""
Category-reprocess job records — shared by the settings API (start / read /
cancel) and the worker Lambda (progress, completion).

Storage (aggregates table):
  * job rows   ``pk='JOB#category_reprocess'``, ``sk=job_id``
  * lock row   ``pk='JOB#category_reprocess'``, ``sk='LOCK'``, ``active_job_id``

``job_id`` is ``'rp_' + 12 hex`` where the hex is the creation time in
milliseconds, so job ids sort by creation and "latest" is one descending query.

The lock row makes "at most one queued/running job" atomic: a start claims it
with a conditional write, and a terminal transition releases it. A lock whose
job is terminal, missing, or has not checkpointed for STALE_AFTER_SECONDS
(the worker crashed or its async invoke was lost) is reclaimed by the next
start, which records the stale job as failed.

Exactly one worker owns a job at a time. Each invocation claims the job with a
compare-and-set on ``worker_token``: the first delivery requires no token, a
hand-over requires the predecessor's token (carried in the event). Every
checkpoint and terminal write is conditional on the claimant's token, so a
duplicate async delivery (Lambda retries, at-least-once) fails its claim — or
its first checkpoint — and exits without further work.

Slices and resume (TENETS.md D3, ``shared/reprocess_slices.py``): a job row
carries the slice it replays (``sources``, ``categories``, ``date_from`` /
``date_to``, ``date_basis``), the configuration the worker derived with
(``config``: config_version, categories digest, model id; ``config_changed`` when
a hand-over saw another one) and ``raw_fallback`` (raw-mode reviews replayed from
the stored text, with ``raw_fallback_sources``). A job that reaches the item
ceiling ends ``partial`` with a ``resume_from`` cursor; a resume is a NEW job
(``resumed_from``) that starts at that cursor, and the partial job records
``resumed_by`` so it is resumed once at a time (a resumer that ends failed or cancelled hands it back).

A workspace's jobs (since 7.13.00, TENETS.md D3): every function takes ``scope``. With one, the job rows and the
lock live in the workspace's own partition, ``WS#{ws}#JOB#category_reprocess`` (shared/ws_repo.py
``reprocess_job_pk``), read and written through the workspace layer (``ws_table``), so one live job per workspace,
beside the deployment's one and every other workspace's; a new row names its workspace (``workspace_id``, from the
scope the settings API resolved from the caller's membership), which the worker checks against the partition it read
it in. Without one (``scope`` None) every call is exactly the deployment's, on ``JOB#category_reprocess``.

The aggregates rebuild an admin starts (8.00.00, G135, shared/aggregates_rebuild_jobs.py) keeps its jobs (``ab_…``)
in the same partition and takes the same lock (``claim_lock_for``), so a scope runs one replay at a time: a rebuild
never recounts the counters a reprocess is still moving, and a reprocess waits for a rebuild (409 either way).
"""
import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Final, TypedDict

from boto3.dynamodb.conditions import Key

from shared import job_notices
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.reprocess_slices import ReprocessSlice
from shared.row_ids import id_check
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, reprocess_job_pk

#: A workspace job's row that does not name the workspace whose partition it was read in.
WRONG_WORKSPACE_ERROR: Final = 'The job row does not name the workspace it was read in'

JOB_PK = 'JOB#category_reprocess'
LOCK_SK = 'LOCK'
JOB_ID_PREFIX = 'rp_'
JOB_ID_PATTERN = re.compile(r'^rp_[0-9a-f]{12}\Z')

MODE_PROCESSED = 'processed'
MODE_RAW = 'raw'
# Re-infer the AI-sourced dimensions only (never a source / profile / manual value).
MODE_DIMENSIONS = 'dimensions'
MODES = (MODE_PROCESSED, MODE_RAW, MODE_DIMENSIONS)

STATUS_QUEUED = 'queued'
STATUS_RUNNING = 'running'
STATUS_COMPLETED = 'completed'
STATUS_FAILED = 'failed'
STATUS_CANCELLED = 'cancelled'
# Stopped with a ``resume_from`` cursor (terminal; resumable once): at the item ceiling, or by a model-check
# refusal (``NoModelAvailable``) after its first review.
STATUS_PARTIAL = 'partial'
#: The notice's ``job_type`` (shared/job_notices.py): the SPA's reprocess panels listen for it.
JOB_TYPE = 'category_reprocess'
ACTIVE_STATUSES = (STATUS_QUEUED, STATUS_RUNNING)

COUNTERS = ('scanned', 'updated', 'unchanged', 'skipped_manual', 'failed')
# Progress counted BESIDE the outcomes (a review lands in exactly one outcome):
# raw-mode reviews whose archived raw item was unreadable or absent, replayed from
# the stored text instead (audit R1).
PROGRESS_COUNTERS = ('raw_fallback',)
ALL_COUNTERS = COUNTERS + PROGRESS_COUNTERS
# The distinct sources a job saw a raw fallback for, kept on the row (bounded).
MAX_FALLBACK_SOURCES = 50

# A job's `days` window is the platform's: 0 (ALL_TIME_DAYS) = all time, up to
# MAX_FEEDBACK_WINDOW_DAYS — both imported from shared/api.py, never restated.

# The worker checkpoints every page and re-invokes itself before ~12 minutes,
# so an active job silent for this long has no live worker.
STALE_AFTER_SECONDS = 20 * 60

MAX_ERROR_CHARS = 500

# Cost ceiling: each examined review can cost one model call, so a job stops
# (as 'partial', with ``stopped_at_ceiling`` and a ``resume_from`` cursor) once it
# has scanned this many.
MAX_REPROCESS_ITEMS = 50000


def new_job_id(now: datetime, prefix: str = JOB_ID_PREFIX) -> str:
    """``rp_`` (or ``prefix``: the aggregates rebuild's ``ab_``) + creation time in ms as 12 hex digits (sortable,
    unique per ms)."""
    return f"{prefix}{int(now.timestamp() * 1000):012x}"


def new_worker_token() -> str:
    """A per-invocation claim token (never shown in the API)."""
    return uuid.uuid4().hex


is_job_id: Final = id_check(JOB_ID_PATTERN)


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, Decimal)):
        return int(value)
    return 0


_VIEW_OPTIONAL = (
    'finished_at', 'error', 'sources', 'categories', 'date_from', 'date_to', 'resumed_from', 'resumed_by',
)


def _config_view(config: object) -> dict | None:
    if not isinstance(config, dict):
        return None
    version = config.get('config_version')
    return {
        'config_version': _as_int(version) if version is not None else None,
        'categories_sha16': config.get('categories_sha16'),
        'model_id': config.get('model_id'),
        'prompt_version': config.get('prompt_version'),
    }


def job_view(item: dict) -> dict:
    """The API's ``Job`` shape (internal fields such as the cursor stay private)."""
    view = {
        'job_id': item.get('sk'),
        'status': item.get('status'),
        'mode': item.get('mode'),
        'days': _as_int(item.get('days')),
        'include_manual': item.get('include_manual') is True,
        **{name: _as_int(item.get(name)) for name in ALL_COUNTERS},
        'raw_fallback_sources': [s for s in item.get('raw_fallback_sources') or [] if isinstance(s, str)],
        'date_basis': item.get('date_basis') or 'processed',
        'started_by': item.get('started_by', ''),
        'created_at': item.get('created_at'),
        'updated_at': item.get('updated_at'),
        'stopped_at_ceiling': item.get('stopped_at_ceiling') is True,
        'resumable': item.get('status') == STATUS_PARTIAL and bool(item.get('resume_from'))
        and not item.get('resumed_by'),
        'config': _config_view(item.get('config')),
        'config_changed': item.get('config_changed') is True,
    }
    for optional in _VIEW_OPTIONAL:
        if item.get(optional):
            view[optional] = item[optional]
    return view


def job_partition(scope: WorkspaceScope | None = None) -> str:
    """The partition of ``scope``'s jobs and lock: the deployment's ``JOB#category_reprocess`` or the workspace's
    ``WS#{ws}#JOB#category_reprocess``."""
    return JOB_PK if scope is None else reprocess_job_pk(scope)


class ScopeOption(TypedDict, total=False):
    """The ``scope=`` keyword of this module's functions, as ``scope_option`` builds it."""

    scope: WorkspaceScope


def scope_option(scope: WorkspaceScope | None) -> ScopeOption:
    """``scope=`` for the calls of a workspace's job (this module's functions take it by name); nothing for the
    deployment's, whose calls (the settings API's, the worker's) stay exactly as they were before workspaces (their
    tests pin those calls, and some double this module's functions with the pre-workspace signatures)."""
    return ScopeOption() if scope is None else ScopeOption(scope=scope)


def _key(sk: str, scope: WorkspaceScope | None) -> dict[str, str]:
    """A job row's (or the lock's, ``sk`` ``LOCK``) key in ``scope``'s partition."""
    return {'sk': sk, 'pk': job_partition(scope)}


def names_its_scope(job: dict, scope: WorkspaceScope | None) -> bool:
    """Whether a job row read in ``scope``'s partition names that scope: a workspace's row its workspace
    (``workspace_id``), a deployment row none."""
    named = job.get(WORKSPACE_FIELD)
    return named is None if scope is None else named == scope.ws


def get_job(table: Any, job_id: str, scope: WorkspaceScope | None = None) -> dict | None:
    return table_view(scope, table).get_item(_key(job_id, scope), ConsistentRead=True).get('Item')


def get_latest_job(table: Any, scope: WorkspaceScope | None = None, prefix: str = JOB_ID_PREFIX) -> dict | None:
    """The scope's newest job whose id starts ``prefix`` (a reprocess job's ``rp_``; the aggregates rebuild's
    ``ab_``, which shares the partition and the lock: shared/aggregates_rebuild_jobs.py)."""
    if scope is None:
        # The deployment's query, exactly as before workspaces (its boto3 key condition is pinned by its tests).
        response = table.query(
            KeyConditionExpression=Key('pk').eq(JOB_PK) & Key('sk').begins_with(prefix),
            ScanIndexForward=False,
            Limit=1,
            ConsistentRead=True,
        )
    else:
        response = table_view(scope, table).query(
            'pk', job_partition(scope), sort_condition='begins_with(sk, :job)',
            ExpressionAttributeValues={':job': prefix}, ScanIndexForward=False, Limit=1, ConsistentRead=True)
    items = response.get('Items') or []
    return items[0] if items else None


def is_stale(job: dict, now: datetime) -> bool:
    updated_at = job.get('updated_at')
    if not isinstance(updated_at, str):
        return True
    try:
        last = datetime.fromisoformat(updated_at)
    except ValueError:
        return True
    return (now - last).total_seconds() > STALE_AFTER_SECONDS


def _claim_lock(table: Any, job_id: str, now: datetime, scope: WorkspaceScope | None = None) -> bool:
    try:
        table_view(scope, table).update_item(
            _key(LOCK_SK, scope),
            UpdateExpression='SET active_job_id = :id, updated_at = :now',
            ConditionExpression='attribute_not_exists(active_job_id)',
            ExpressionAttributeValues={':id': job_id, ':now': now_iso(now)},
        )
    except Exception as e:
        if is_conditional_check_failure(e):
            return False
        raise
    else:
        return True


def release_lock(table: Any, job_id: str, scope: WorkspaceScope | None = None) -> None:
    """Release the lock if (and only if) ``job_id`` holds it."""
    try:
        table_view(scope, table).update_item(
            _key(LOCK_SK, scope),
            UpdateExpression='REMOVE active_job_id',
            ConditionExpression='active_job_id = :id',
            ExpressionAttributeValues={':id': job_id},
        )
    except Exception as e:
        if not is_conditional_check_failure(e):
            raise


def _reclaim_lock_if_dead(table: Any, now: datetime, scope: WorkspaceScope | None = None) -> bool:
    """Free a lock whose holder can no longer make progress. True if freed."""
    lock = table_view(scope, table).get_item(_key(LOCK_SK, scope), ConsistentRead=True).get('Item') or {}
    holder = lock.get('active_job_id')
    if not isinstance(holder, str):
        return True  # released between our claim and this read
    job = get_job(table, holder, scope)
    if job and job.get('status') in ACTIVE_STATUSES:
        if not is_stale(job, now):
            return False
        finish_job(table, holder, STATUS_FAILED, error='Job stopped making progress', now=now, scope=scope,
                   job_type=_job_type_of(job))
    release_lock(table, holder, scope)
    return True


def _job_type_of(job: Mapping[str, Any]) -> str:
    """The notice type of a lock holder's job: its row's ``kind`` (an aggregates rebuild's ``aggregates_rebuild``,
    shared/aggregates_rebuild_jobs.py, whose panel listens for it), else a reprocess job's (its rows name none)."""
    kind = job.get('kind')
    return kind if isinstance(kind, str) and kind else JOB_TYPE


def claim_lock_for(table: Any, job_id: str, now: datetime, scope: WorkspaceScope | None = None) -> bool:
    """Take the scope's one lock for ``job_id``, freeing a dead holder's first; False while a live job holds it (a
    reprocess job's or, since 8.00.00, an aggregates rebuild's: one replay of a scope at a time)."""
    return _claim_lock(table, job_id, now, scope) or (
        _reclaim_lock_if_dead(table, now, scope) and _claim_lock(table, job_id, now, scope)
    )


@dataclass(frozen=True)
class Resume:
    """Where a resumed job starts: the partial job's id and its ``resume_from`` cursor."""
    job_id: str
    cursor: dict


def start_job(
    table: Any, *, mode: str, days: int, include_manual: bool, started_by: str, now: datetime,
    job_slice: ReprocessSlice | None = None, started_by_sub: str = '', resume: Resume | None = None,
    scope: WorkspaceScope | None = None,
) -> dict | None:
    """Create a queued job holding the lock (``scope``'s: the workspace's, or the deployment's). None when another
    job of that scope is active.

    With ``resume`` the new job starts at the partial job's cursor, and the partial
    job is marked ``resumed_by`` (``ResumeRefused`` when it was already resumed).
    """
    job_id = new_job_id(now)
    if not claim_lock_for(table, job_id, now, scope):
        return None
    stamp = now_iso(now)
    item = {
        'pk': job_partition(scope),
        'sk': job_id,
        'status': STATUS_QUEUED,
        'mode': mode,
        'days': days,
        'include_manual': include_manual,
        **dict.fromkeys(COUNTERS, 0),
        'started_by': started_by,
        'created_at': stamp,
        'updated_at': stamp,
        **(job_slice.fields() if job_slice else {}),
    }
    if started_by_sub:
        item['started_by_sub'] = started_by_sub
    if resume is not None:
        item['resumed_from'] = resume.job_id
        item['cursor'] = resume.cursor
    if scope is not None:
        # The workspace the job replays, set last: the scope the settings API resolved from the caller's membership.
        item[WORKSPACE_FIELD] = scope.ws
    marked = False
    try:
        if resume is not None:
            _mark_resumed(table, resume.job_id, job_id, scope)
            marked = True
        table_view(scope, table).put_item(item, ConditionExpression='attribute_not_exists(sk)')
    except Exception:
        release_lock(table, job_id, scope)  # first: nothing after it may keep the lock held
        if marked and resume is not None:
            # The new job row was never written: hand the partial job back, or it would stay resumed by nothing.
            # Guarded here as well, so the original error is always the one re-raised.
            try:
                _reopen_resumed(table, {'sk': job_id, 'resumed_from': resume.job_id}, scope)
            except Exception:  # a failed hand-back must not replace the start's own error
                logger.exception('Partial reprocess job not handed back after a failed start')
        raise
    return item


class ResumeRefused(Exception):
    """The partial job is not resumable any more (resumed already, or not partial)."""


def _mark_resumed(table: Any, partial_job_id: str, new_job_id_: str, scope: WorkspaceScope | None = None) -> None:
    """Record ``resumed_by`` on the partial job, once; ``ResumeRefused`` otherwise."""
    try:
        table_view(scope, table).update_item(
            _key(partial_job_id, scope),
            UpdateExpression='SET resumed_by = :new',
            ConditionExpression='attribute_exists(sk) AND #status = :partial AND attribute_not_exists(resumed_by)',
            ExpressionAttributeNames={'#status': 'status'},
            ExpressionAttributeValues={':new': new_job_id_, ':partial': STATUS_PARTIAL},
        )
    except Exception as e:
        if is_conditional_check_failure(e):
            raise ResumeRefused from e
        raise


def handed_back_job(table: Any, job: dict, scope: WorkspaceScope | None = None) -> str | None:
    """The partial job a cancelled or failed resumer ``job`` handed back, while it is resumable; else None."""
    parent_id = job.get('resumed_from')
    if job.get('status') not in (STATUS_FAILED, STATUS_CANCELLED) or not isinstance(parent_id, str) or not parent_id:
        return None
    return parent_id if resume_point(get_job(table, parent_id, scope)) is not None else None


def resume_point(job: dict | None) -> Resume | None:
    """The resume a partial, not-yet-resumed job offers; None for any other job."""
    if not job or job.get('status') != STATUS_PARTIAL or job.get('resumed_by'):
        return None
    cursor = job.get('resume_from')
    if not isinstance(cursor, dict) or not cursor:
        return None
    return Resume(job_id=str(job.get('sk')), cursor=dict(cursor))


def _transition(
    table: Any, job_id: str, updates: dict, *,
    worker_token: str | None = None, claim_from: str | None = None, claiming: bool = False,
    scope: WorkspaceScope | None = None,
) -> dict | None:
    """SET ``updates`` on an ACTIVE job; None when the condition refused the write.

    ``worker_token`` requires the job to be held by that token; ``claiming``
    requires it to be held by ``claim_from`` (or by nobody when that is None).
    """
    names = {'#status': 'status'}
    values: dict = {}
    sets = []
    for index, (field, value) in enumerate(updates.items()):
        names[f'#f{index}'] = field
        values[f':v{index}'] = value
        sets.append(f'#f{index} = :v{index}')
    condition = 'attribute_exists(sk) AND #status IN (:queued, :running)'
    values[':queued'] = STATUS_QUEUED
    values[':running'] = STATUS_RUNNING
    if worker_token is not None or claiming:
        names['#token'] = 'worker_token'
    if worker_token is not None:
        condition += ' AND #token = :held_by'
        values[':held_by'] = worker_token
    if claiming:
        if claim_from is None:
            condition += ' AND attribute_not_exists(#token)'
        else:
            condition += ' AND #token = :claim_from'
            values[':claim_from'] = claim_from
    try:
        response = table_view(scope, table).update_item(
            _key(job_id, scope),
            UpdateExpression='SET ' + ', '.join(sets),
            ConditionExpression=condition,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ReturnValues='ALL_NEW',
        )
    except Exception as e:
        if is_conditional_check_failure(e):
            return None
        raise
    return response.get('Attributes')


def update_active(table: Any, job_id: str, updates: dict, worker_token: str,
                  scope: WorkspaceScope | None = None) -> dict | None:
    """SET ``updates`` on an active job this worker owns (``worker_token``); None when it ended or another delivery
    owns it. A job kind with progress of its own (the aggregates rebuild) checkpoints through it."""
    return _transition(table, job_id, updates, worker_token=worker_token, scope=scope)


def claim_job(
    table: Any, job_id: str, worker_token: str, *, previous_token: str | None = None,
    now: datetime | None = None, scope: WorkspaceScope | None = None,
) -> dict | None:
    """Mark the job running and owned by ``worker_token``.

    Compare-and-set: succeeds only while the job is active and held by
    ``previous_token`` (the handing-over worker's), or by nobody for the first
    delivery. None when refused — another delivery owns the job, or it ended.
    """
    return _transition(
        table, job_id,
        {'status': STATUS_RUNNING, 'worker_token': worker_token, 'updated_at': now_iso(now)},
        claiming=True, claim_from=previous_token, scope=scope,
    )


def checkpoint(
    table: Any, job_id: str, counters: dict, cursor: dict | None, worker_token: str,
    now: datetime | None = None, scope: WorkspaceScope | None = None,
) -> dict | None:
    """Persist progress. None when the job is no longer active (cancelled) or
    another delivery has claimed it — the caller must stop either way."""
    updates: dict[str, Any] = progress_updates(counters)
    updates['updated_at'] = now_iso(now)
    updates['cursor'] = cursor or {}
    return _transition(table, job_id, updates, worker_token=worker_token, scope=scope)


def progress_updates(counters: dict) -> dict[str, Any]:
    """The counters (and the raw-fallback sources, when any) a checkpoint or finish writes."""
    updates: dict[str, Any] = {name: int(counters.get(name, 0)) for name in ALL_COUNTERS}
    sources = counters.get('raw_fallback_sources')
    if isinstance(sources, (list, set, tuple)) and sources:
        updates['raw_fallback_sources'] = sorted(str(s) for s in sources)[:MAX_FALLBACK_SOURCES]
    return updates


def record_config(table: Any, job: dict, config: dict, worker_token: str,
                  scope: WorkspaceScope | None = None) -> dict | None:
    """Record the configuration this invocation derives with (R4).

    The first invocation stores ``config``; a later one (a hand-over) that derives
    with another configuration keeps the first and sets ``config_changed`` with
    ``last_config``. None when the job is no longer this worker's.
    """
    stored = job.get('config')
    if not isinstance(stored, dict):
        updates: dict[str, Any] = {'config': config}
    elif stored == config:
        return job
    else:
        updates = {'config_changed': True, 'last_config': config}
    return _transition(table, str(job.get('sk')), updates, worker_token=worker_token, scope=scope)


def finish_job(
    table: Any,
    job_id: str,
    status: str,
    *,
    counters: dict | None = None,
    error: str | None = None,
    worker_token: str | None = None,
    stopped_at_ceiling: bool = False,
    resume_from: dict | None = None,
    now: datetime | None = None,
    scope: WorkspaceScope | None = None,
    job_type: str = JOB_TYPE,
) -> dict | None:
    """Move an active job to a terminal status and release the lock (both ``scope``'s).

    With ``worker_token`` (the worker's own finish) the write — and so the lock
    release — happens only while that token still owns the job; without it
    (cancel, stale reclaim) any active job is finished. ``job_type`` names the job in its end notice (the
    aggregates rebuild's own, shared/aggregates_rebuild_jobs.py).
    """
    stamp = now_iso(now)
    updates: dict = {'status': status, 'updated_at': stamp, 'finished_at': stamp}
    if counters is not None:
        updates.update(progress_updates(counters))
    if error:
        updates['error'] = error[:MAX_ERROR_CHARS]
    if stopped_at_ceiling:
        updates['stopped_at_ceiling'] = True
    if resume_from:
        updates['resume_from'] = resume_from
    result = _transition(table, job_id, updates, worker_token=worker_token, scope=scope)
    if result is not None or worker_token is None:
        release_lock(table, job_id, scope)
    if result is not None and status in (STATUS_FAILED, STATUS_CANCELLED):
        _reopen_resumed(table, result, scope)
    if result is not None:
        # The starter's page re-reads the job now (best effort, docs/realtime.md); an older row has no sub.
        job_notices.notify(result.get('started_by_sub'), job_id, status, job_type=job_type)
    return result


def _reopen_resumed(table: Any, job: dict, scope: WorkspaceScope | None = None) -> None:
    """A resumer that ended failed or cancelled hands its partial job back: resumable again from its cursor.

    Only that resumer's own mark is removed (``resumed_by`` must name it), so a later resumer is never undone.
    The reviews it updated before it stopped are updated again on the next resume, which is idempotent.
    """
    partial_job_id = job.get('resumed_from')
    if not isinstance(partial_job_id, str) or not partial_job_id:
        return
    try:
        table_view(scope, table).update_item(
            _key(partial_job_id, scope), UpdateExpression='REMOVE resumed_by',
            ConditionExpression='resumed_by = :me', ExpressionAttributeValues={':me': job.get('sk')},
        )
    except Exception as e:
        if not is_conditional_check_failure(e):
            logger.warning('Partial reprocess job not reopened', extra={'job_id': partial_job_id}, exc_info=True)


def cancel_job(table: Any, job_id: str, now: datetime | None = None,
               scope: WorkspaceScope | None = None) -> dict | None:
    """Cancel an active job of ``scope``; an already-terminal job is returned unchanged.

    None when the job does not exist in that scope's partition (another workspace's id included).
    """
    cancelled = finish_job(table, job_id, STATUS_CANCELLED, now=now, scope=scope)
    return cancelled if cancelled is not None else get_job(table, job_id, scope)
