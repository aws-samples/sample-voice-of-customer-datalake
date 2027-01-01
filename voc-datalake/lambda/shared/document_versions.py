"""Stable version identities and titles for managed project documents.

Managed documents may be generated repeatedly with the same user-supplied title.
Their version is therefore a stored identity, not a frontend position derived from
whatever documents still exist.  This module owns both sides of that contract:

* legacy rows are deterministically assigned versions for reads and bootstrap;
* new rows atomically commit the series counter, document, and project count.

Version counters live in a separate partition in the projects table so they do
not consume the bounded project-document queries used by generation and scoring.

Every read and write takes a workspace (plumbing since 7.27.00: no route passes
one yet, docs/multi-workspace.md, the project plan 3b). Without one (None) the
requests are exactly the deployment's; in one, every key is the workspace's
(shared/project_keys.py: ``WS#{ws}#PROJECT#{id}``, its version partition
``WS#{ws}#DOCUMENT_VERSIONS#PROJECT#{id}``) and every call goes through the
workspace layer: partition reads through shared/project_tables.py, single items
through shared/workspace_config.py ``get_scoped_item`` and shared/ingest_tables.py
``table_view``, transactions through shared/project_writes.py
``transact_project_writes``, each refusing a key outside the workspace before
DynamoDB.
"""

from __future__ import annotations

import re
import time
import unicodedata
from collections.abc import Callable, Container, Iterable, Iterator, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import uuid4

from botocore.exceptions import ClientError

from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT, cancellation_codes
from shared.aws import is_conditional_check_failure as _conditional_failure
from shared.digests import sha256_hex
from shared.exceptions import ConflictError, ServiceError, ValidationError
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_keys import (
    legacy_assignment_key,
    legacy_assignment_prefix,
    project_pk,
    version_allocation_key,
    version_counter_key,
)
from shared.project_tables import iter_project_rows, iter_version_rows
from shared.project_writes import (
    NEW_ROW_CONDITION,
    PROJECT_WRITABLE_ATTRIBUTE_NAMES,
    PROJECT_WRITABLE_ATTRIBUTE_VALUES,
    PROJECT_WRITABLE_CONDITION,
    is_project_tombstone,
    transact_project_writes,
)
from shared.project_writes import project_meta_key as _project_meta_key
from shared.project_writes import (
    project_writable_condition as _project_writable_condition,
)
from shared.timestamps import now_iso
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

VERSIONED_DOCUMENT_TYPES = frozenset({'prd', 'prfaq', 'prototype'})
# What a merge may produce (`POST /projects/{id}/merge`, the merge job), and which of those are
# versioned documents; a `custom` merge is a plain DOC# item.
MERGE_OUTPUT_TYPES = ('prd', 'prfaq', 'custom')
MERGE_VERSIONED_DOCUMENT_TYPES = frozenset({'prd', 'prfaq'})
VERSION_SUFFIX_RE = re.compile(r'\s+\(v([1-9]\d*)\)\Z', re.IGNORECASE)
# Type labels a display title may end with (`'X — PRD'`); not part of the series key.
DOCUMENT_TYPE_TITLE_LABELS: dict[str, tuple[str, ...]] = {
    'prd': ('PRD',),
    'prfaq': ('PR/FAQ', 'PR-FAQ', 'PRFAQ'),
}
_TYPE_SUFFIX_RES: dict[str, re.Pattern[str]] = {
    document_type: re.compile(
        # whitespace, an em dash / en dash / hyphen, the label, end of title
        r'\s+[\u2014\u2013-]\s*(?:' + '|'.join(re.escape(label) for label in labels) + r')\Z',
        re.IGNORECASE,
    )
    for document_type, labels in DOCUMENT_TYPE_TITLE_LABELS.items()
}
VERSION_WRITE_ATTEMPTS = 4
VERSION_WRITE_BACKOFF_SECONDS = 0.025
LEGACY_MIGRATION_LEASE_SECONDS = 5
LEGACY_MIGRATION_WAIT_SECONDS = 15
LEGACY_MIGRATION_POLL_MAX_SECONDS = 0.25
#: (7.613.00, the flaky-test item) The migration lease's clock, epoch seconds: None reads the wall clock at each call
#: (``time.time``, which a test may patch); a test that runs whole routes on a worker that may be starved holds it
#: (the cross-workspace grid), so a step slower than the lease never loses a lease it holds. Only the lease's own
#: reads (``_epoch``) take it; the rows' own times do not.
_LEASE_CLOCK: Callable[[], float] | None = None

_TRANSIENT_TRANSACTION_REASONS = frozenset({
    TRANSACTION_CONFLICT,
    'ThrottlingError',
    'ProvisionedThroughputExceeded',
})
_PERMANENT_TRANSACTION_REASONS = frozenset({
    CONDITION_FAILED,
    'ItemCollectionSizeLimitExceeded',
    'ValidationError',
})
_TRANSIENT_ERROR_CODES = frozenset({
    'ProvisionedThroughputExceededException',
    'ThrottlingException',
    'TransactionConflictException',
})


def _epoch() -> int:
    """The migration lease's now, whole epoch seconds: ``_LEASE_CLOCK`` when a caller holds it, else the wall clock."""
    return int((_LEASE_CLOCK or time.time)())


def _project_accepts_writes(table, project_id: str, *, workspace: WorkspaceScope | None) -> bool:
    meta = _get_item(table, _project_meta_key(project_id, workspace=workspace), workspace=workspace)
    return bool(meta) and not is_project_tombstone(meta)


def split_versioned_title(title: object) -> tuple[str, int | None]:
    """Return a clean base title and an optional terminal ``(vN)`` suffix.

    User input may include a suffix copied from a displayed title.  New writes
    ignore that requested number and allocate the next one; legacy reads use it
    as historical evidence.  Internal ``v2`` text is never stripped.  Every
    trailing suffix goes (``'Plan (v2) (v3)'`` is the base ``'Plan'``, version 3),
    so the base is a fixed point and a title stays in the series it names.
    """
    if not isinstance(title, str):
        raise ValidationError('Document title must be a string')
    base_title = ' '.join(unicodedata.normalize('NFKC', title).split())
    version: int | None = None
    while match := VERSION_SUFFIX_RE.search(base_title):
        if version is None:
            version = int(match.group(1))
        base_title = base_title[:match.start()].rstrip()
    if not base_title:
        raise ValidationError('Document title is required')
    return base_title, version


def series_base_title(title: object, document_type: str) -> str:
    """The base title with its ``(vN)`` and any own-type label suffix removed.

    The project wizard labels a PRD and a PR/FAQ generated together
    (``'X — PRD'`` / ``'X — PR/FAQ'``) so the two can be told apart, while a
    single-type generation (wizard or assistant) asks for plain ``'X'``.  Both
    are the same series, so the series identity drops a trailing
    `` — <label>`` naming *this* document's type — never another type's.
    Mirrored by ``documentSeriesKey`` in the frontend's generatedDocTitle.ts.
    """
    base_title, _ = split_versioned_title(title)
    pattern = _TYPE_SUFFIX_RES.get(document_type)
    match = pattern.search(base_title) if pattern else None
    if match and match.start() > 0:
        return base_title[:match.start()].rstrip()
    return base_title


def normalized_base_title(title: object, document_type: str) -> str:
    """Stable series key, within *document_type*, for a base or versioned title."""
    return series_base_title(title, document_type).casefold()


def canonical_document_title(base_title: str, version: object) -> str:
    """The one display title every surface consumes, including version one."""
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ValueError('Document version must be a positive integer')
    clean_base, _ = split_versioned_title(base_title)
    return f'{clean_base} (v{version})'


def _creation_order(document: dict[str, Any]) -> tuple[str, str, str]:
    """The stable ``created_at``/``document_id``/``sk`` order documents are ranked in."""
    return (
        str(document.get('created_at') or ''),
        str(document.get('document_id') or ''),
        str(document.get('sk') or ''),
    )


def normalize_document_versions(documents: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return document copies with deterministic managed version metadata.

    Persisted versions win.  Unique legacy ``(vN)`` suffixes are reserved next;
    remaining rows receive the lowest unused positive versions in stable
    ``created_at``/``document_id``/``sk`` order.  Input order is preserved.
    """
    output = [dict(document) for document in documents]
    groups: dict[tuple[str, str], list[_VersionCandidate]] = {}

    for index, document in enumerate(output):
        document_type = _managed_document_type(document)
        if document_type is None:
            continue
        raw_base = document.get('base_title') or document.get('title') or 'Untitled'
        try:
            base_title, suffix_version = split_versioned_title(raw_base)
        except ValidationError:
            base_title, suffix_version = 'Untitled', None
        normalized = normalized_base_title(base_title, document_type)
        persisted_version = _positive_int(document.get('version'))
        candidate = _VersionCandidate(
            index=index,
            base_title=base_title,
            claimed_version=persisted_version or suffix_version,
            rank=_creation_order(document),
        )
        groups.setdefault((document_type, normalized), []).append(candidate)

    for candidates in groups.values():
        ordered = sorted(candidates, key=lambda candidate: candidate.rank)
        display_base = ordered[0].base_title
        used: set[int] = set()
        assigned: dict[int, int] = {}

        for candidate in ordered:
            claim = candidate.claimed_version
            if claim is not None and claim not in used:
                assigned[candidate.index] = claim
                used.add(claim)

        unassigned = [candidate for candidate in ordered if candidate.index not in assigned]
        free = _lowest_free_versions(used, 1, len(unassigned), len(unassigned) + len(used))
        for position, candidate in enumerate(unassigned):
            assigned[candidate.index] = free[position]

        for candidate in candidates:
            version = assigned[candidate.index]
            output[candidate.index].update({
                'base_title': display_base,
                'version': version,
                'title': canonical_document_title(display_base, version),
            })

    return output


def _lowest_free_versions(taken: Container[int], start: int, count: int, limit: int) -> list[int]:
    """The *count* lowest versions from *start* up that *taken* does not hold, looking at *limit* numbers at most.

    Callers pass ``limit = count + len(taken)``: of that many consecutive numbers at most ``len(taken)`` are
    taken, so *count* free ones are always among them. Running past the limit is a broken fill: it fails at
    once instead of counting forever.
    """
    free = [version for version in range(start, start + limit) if version not in taken][:count]
    if len(free) < count:
        raise ServiceError(f'Document version fill found {len(free)} of {count} free versions in {limit} numbers')
    return free


def persist_legacy_document_versions(
    table,
    project_id: str,
    documents: Iterable[dict[str, Any]],
    *,
    workspace: WorkspaceScope | None,
) -> list[dict[str, Any]]:
    """Persist deterministic identity for legacy managed documents once.

    A short per-series lease serializes concurrent migrations.  Assignment rows
    are written before document rows, so a retry after partial failure recovers
    the same version even if an older sibling was deleted in the meantime.
    The series counter is raised before any canonical document is exposed.
    ``workspace``: the scope of the project (and of ``documents``' rows).
    """
    source = [dict(document) for document in documents]
    output = normalize_document_versions(source)
    groups: dict[tuple[str, str], list[int]] = {}

    for index, document in enumerate(source):
        document_type = _managed_document_type(document)
        if document_type is None:
            continue
        raw_base = document.get('base_title') or document.get('title') or 'Untitled'
        try:
            normalized = normalized_base_title(raw_base, document_type)
        except ValidationError:
            normalized = normalized_base_title('Untitled', document_type)
        groups.setdefault((document_type, normalized), []).append(index)

    for (document_type, normalized), indices in groups.items():
        originals = [source[index] for index in indices]
        if not any(_requires_legacy_persistence(document) for document in originals):
            continue
        planned = _persist_legacy_series(
            table, project_id, document_type, normalized, originals, workspace=workspace,
        )
        for position, index in enumerate(indices):
            output[index] = planned[position]

    return output


def _persist_legacy_series(
    table,
    project_id: str,
    document_type: str,
    normalized: str,
    documents: list[dict[str, Any]],
    *,
    workspace: WorkspaceScope | None,
) -> list[dict[str, Any]]:
    counter_key = version_counter_key(project_id, document_type, normalized, workspace=workspace)
    assignments = _query_legacy_assignments(table, project_id, counter_key, workspace=workspace)
    counter = _get_item(table, counter_key, workspace=workspace)
    counter_floor = _positive_int(counter.get('last_version')) or 0
    planned = _plan_legacy_series(
        documents, assignments, counter.get('base_title'), counter_floor,
    )
    high_water = max(document['version'] for document in planned)
    owner = uuid4().hex

    acquired_floor = _acquire_legacy_migration(
        table,
        project_id,
        counter_key,
        document_type,
        normalized,
        str(planned[0]['base_title']),
        high_water,
        owner,
        workspace=workspace,
    )
    try:
        # A previous worker may have completed assignments while this worker
        # waited for the lease. Re-plan from those durable claims before writes.
        assignments = _query_legacy_assignments(table, project_id, counter_key, workspace=workspace)
        counter = _get_item(table, counter_key, workspace=workspace)
        planned = _plan_legacy_series(
            documents, assignments, counter.get('base_title'), acquired_floor,
        )
        high_water = max(document['version'] for document in planned)
        _raise_locked_high_water(table, counter_key, high_water, owner, workspace=workspace)

        assignment_by_document = {
            str(item.get('source_document_sk') or ''): item
            for item in assignments
        }
        for position, original in enumerate(documents):
            canonical = planned[position]
            identity = str(original.get('sk') or '')
            if not identity:
                raise ServiceError('Legacy managed document has no sort key')
            existing = assignment_by_document.get(identity)
            if (
                existing is not None
                and _positive_int(existing.get('version')) != canonical['version']
            ):
                raise ServiceError('Conflicting legacy document version assignment')
            _persist_legacy_identity(
                table,
                project_id,
                counter_key,
                document_type,
                normalized,
                owner,
                original,
                canonical,
                existing,
                workspace=workspace,
            )
        return planned
    finally:
        _release_legacy_migration(table, counter_key, owner, workspace=workspace)


def _plan_legacy_series(
    documents: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
    counter_base: object,
    counter_floor: int,
) -> list[dict[str, Any]]:
    ordered = sorted(documents, key=_creation_order)
    first_base = ordered[0].get('base_title') or ordered[0].get('title') or 'Untitled'
    try:
        display_base, _ = split_versioned_title(counter_base or first_base)
    except ValidationError:
        display_base = 'Untitled'

    historical, used_by = _historical_legacy_versions(assignments)
    assigned = _assign_persisted_legacy_versions(ordered, historical, used_by)
    _assign_unpersisted_legacy_versions(ordered, assigned, used_by, counter_floor)

    planned = []
    for document in documents:
        canonical = dict(document)
        version = assigned[str(document.get('sk') or '')]
        canonical.update({
            'base_title': display_base,
            'version': version,
            'title': canonical_document_title(display_base, version),
        })
        planned.append(canonical)
    return planned


def _historical_legacy_versions(
    assignments: list[dict[str, Any]],
) -> tuple[dict[str, int], dict[int, str]]:
    """Durable assignment rows → (identity → version, version → identity)."""
    historical: dict[str, int] = {}
    used_by: dict[int, str] = {}
    for assignment in assignments:
        identity = str(assignment.get('source_document_sk') or '')
        version = _positive_int(assignment.get('version'))
        if not identity or version is None:
            continue
        claimed_by = used_by.get(version)
        if claimed_by is not None and claimed_by != identity:
            raise ServiceError('Duplicate persisted legacy document versions detected')
        historical[identity] = version
        used_by[version] = identity
    return historical, used_by


def _assign_persisted_legacy_versions(
    ordered: list[dict[str, Any]],
    historical: dict[str, int],
    used_by: dict[int, str],
) -> dict[str, int]:
    """Honour assignment rows first, then versions already on the documents."""
    assigned: dict[str, int] = {}
    for document in ordered:
        identity = str(document.get('sk') or '')
        mapped = historical.get(identity)
        persisted = _positive_int(document.get('version'))
        if mapped is not None:
            if persisted is not None and persisted != mapped:
                raise ServiceError('Legacy document version conflicts with its assignment')
            assigned[identity] = mapped
            continue
        if persisted is None:
            continue
        claimed_by = used_by.get(persisted)
        if claimed_by is not None and claimed_by != identity:
            raise ServiceError('Duplicate persisted document versions detected')
        assigned[identity] = persisted
        used_by[persisted] = identity
    return assigned


def _unassigned_documents(
    ordered: list[dict[str, Any]], assigned: dict[str, int],
) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield ``(identity, document)`` for each document not yet in *assigned*.

    Checked lazily, so a document assigned while iterating is honoured.
    """
    for document in ordered:
        identity = str(document.get('sk') or '')
        if identity not in assigned:
            yield identity, document


def _legacy_suffix_version(
    document: dict[str, Any], counter_floor: int, used_by: dict[int, str],
) -> int | None:
    """The document's unused legacy ``(vN)`` title suffix above the floor, if any."""
    raw_title = document.get('title') or document.get('base_title')
    try:
        _, suffix_version = split_versioned_title(raw_title)
    except ValidationError:
        return None
    if suffix_version is None or suffix_version <= counter_floor or suffix_version in used_by:
        return None
    return suffix_version


def _assign_unpersisted_legacy_versions(
    ordered: list[dict[str, Any]],
    assigned: dict[str, int],
    used_by: dict[int, str],
    counter_floor: int,
) -> None:
    """Version the documents with no persisted version, in two passes.

    First reserve unused legacy ``(vN)`` title suffixes above the counter
    floor; then give every still-unassigned document the lowest free version
    above the floor.
    """
    for identity, document in _unassigned_documents(ordered, assigned):
        suffix_version = _legacy_suffix_version(document, counter_floor, used_by)
        if suffix_version is not None:
            assigned[identity] = suffix_version
            used_by[suffix_version] = identity

    # Each identity once, in order: two rows under one identity (no sort key) share one version.
    unassigned = list(dict.fromkeys(identity for identity, _document in _unassigned_documents(ordered, assigned)))
    free = _lowest_free_versions(used_by, counter_floor + 1, len(unassigned), len(unassigned) + len(used_by))
    for position, identity in enumerate(unassigned):
        assigned[identity] = free[position]
        used_by[free[position]] = identity


def _requires_legacy_persistence(document: dict[str, Any]) -> bool:
    version = _positive_int(document.get('version'))
    base_title = document.get('base_title')
    if version is None or not isinstance(base_title, str) or not base_title.strip():
        return True
    return document.get('title') != canonical_document_title(base_title, version)


def _query_legacy_assignments(
    table, project_id: str, counter_key: dict[str, str], *, workspace: WorkspaceScope | None,
) -> list[dict[str, Any]]:
    return list(iter_version_rows(table, project_id, workspace=workspace,
                                  sort_prefix=legacy_assignment_prefix(counter_key), ConsistentRead=True))


def _migration_backoff_seconds(attempt: int) -> float:
    # Any cap of 4 or more is equivalent: 0.025 s * 2**4 already exceeds the 0.25 s ceiling.
    exponent = min(attempt, 4)  # pragma: no mutate  a larger cap is clamped by the ceiling
    return min(
        VERSION_WRITE_BACKOFF_SECONDS * (2 ** exponent),
        LEGACY_MIGRATION_POLL_MAX_SECONDS,
    )


def _legacy_migration_active(counter: dict[str, Any]) -> bool:
    owner = counter.get('migration_owner')
    expires_at = counter.get('migration_expires_at')
    return (
        isinstance(owner, str)
        and bool(owner)
        and isinstance(expires_at, (int, Decimal))
        and not isinstance(expires_at, bool)
        and int(expires_at) >= _epoch()
    )


def _wait_for_legacy_migration(
    table, counter_key: dict[str, str], *, workspace: WorkspaceScope | None,
) -> dict[str, Any]:
    deadline = time.monotonic() + LEGACY_MIGRATION_WAIT_SECONDS
    attempt = 0
    while True:
        counter = _get_item(table, counter_key, workspace=workspace)
        if not _legacy_migration_active(counter):
            return counter
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ServiceError(
                'Document versions are being initialized. Please retry.'
            )
        time.sleep(min(_migration_backoff_seconds(attempt), remaining))
        attempt += 1


def _acquire_legacy_migration(
    table,
    project_id: str,
    counter_key: dict[str, str],
    document_type: str,
    normalized: str,
    display_base: str,
    high_water: int,
    owner: str,
    *,
    workspace: WorkspaceScope | None,
) -> int:
    table_name = getattr(table, 'name', None)
    if not isinstance(table_name, str) or not table_name:
        raise ValueError('Projects table name is required for legacy migration')

    deadline = time.monotonic() + LEGACY_MIGRATION_WAIT_SECONDS
    attempt = 0
    while True:
        try:
            counter = _get_item(table, counter_key, workspace=workspace)
            now_epoch = _epoch()
            expires_at = now_epoch + LEGACY_MIGRATION_LEASE_SECONDS
            now = now_iso()
            observed = _positive_int(counter.get('last_version')) if counter else None
            stored_normalized = counter.get('normalized_base_title') if counter else None
            if stored_normalized not in (None, normalized):
                raise ServiceError('Document version counter title mismatch')

            if not counter:
                counter_write = {
                    'Put': {
                        'TableName': table_name,
                        'Item': {
                            **counter_key,
                            'document_type': document_type,
                            'base_title': display_base,
                            'normalized_base_title': normalized,
                            'last_version': high_water,
                            'migration_owner': owner,
                            'migration_expires_at': expires_at,
                            'updated_at': now,
                        },
                        'ConditionExpression': NEW_ROW_CONDITION,
                    },
                }
            else:
                expression_values: dict[str, Any] = {
                    ':last': max(observed or high_water, high_water),
                    ':base': str(counter.get('base_title') or display_base),
                    ':normalized': normalized,
                    ':owner': owner,
                    ':expires': expires_at,
                    ':now_epoch': now_epoch,
                    ':now': now,
                }
                last_condition = 'attribute_not_exists(#last)'
                if observed is not None:
                    last_condition = '#last = :observed'
                    expression_values[':observed'] = observed
                counter_write = {
                    'Update': {
                        'TableName': table_name,
                        'Key': counter_key,
                        'UpdateExpression': (
                            'SET #last = :last, base_title = :base, '
                            'normalized_base_title = :normalized, #owner = :owner, '
                            '#expires = :expires, updated_at = :now'
                        ),
                        'ConditionExpression': (
                            f'{last_condition} AND '
                            '(attribute_not_exists(#owner) OR '
                            'attribute_not_exists(#expires) OR #expires < :now_epoch)'
                        ),
                        'ExpressionAttributeNames': {
                            '#last': 'last_version',
                            '#owner': 'migration_owner',
                            '#expires': 'migration_expires_at',
                        },
                        'ExpressionAttributeValues': expression_values,
                    },
                }

            transact_project_writes(table, [
                _project_writable_condition(table_name, project_id, workspace=workspace),
                counter_write,
            ], workspace=workspace)
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code == 'TransactionCanceledException' and not _project_accepts_writes(
                table, project_id, workspace=workspace,
            ):
                raise ServiceError(
                    'Project deletion has started; document versions cannot change.'
                ) from error
            retryable = (
                _conditional_failure(error)
                or code == 'TransactionCanceledException'
                or _transient(error)
            )
            if not retryable:
                raise
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ServiceError(
                    'Document versions are being initialized. Please retry.'
                ) from error
            time.sleep(min(_migration_backoff_seconds(attempt), remaining))
            attempt += 1
        else:
            return observed or 0


def _raise_locked_high_water(
    table, counter_key: dict[str, str], high_water: int, owner: str, *, workspace: WorkspaceScope | None,
) -> None:
    for attempt in range(VERSION_WRITE_ATTEMPTS):
        try:
            counter = _get_item(table, counter_key, workspace=workspace)
            observed = _positive_int(counter.get('last_version')) or 0
            now_epoch = _epoch()
            if (
                counter.get('migration_owner') != owner
                or int(counter.get('migration_expires_at') or 0) < now_epoch
            ):
                raise ServiceError(
                    'Document version migration lease was lost. Please retry.'
                )
            if observed >= high_water:
                return
            table_view(workspace, table).update_item(
                counter_key,
                UpdateExpression='SET #last = :last, updated_at = :now',
                ConditionExpression=(
                    '#owner = :owner AND #expires >= :now_epoch '
                    'AND #last = :observed'
                ),
                ExpressionAttributeNames={
                    '#last': 'last_version',
                    '#owner': 'migration_owner',
                    '#expires': 'migration_expires_at',
                },
                ExpressionAttributeValues={
                    ':last': high_water,
                    ':observed': observed,
                    ':owner': owner,
                    ':now_epoch': now_epoch,
                    ':now': now_iso(),
                },
            )
        except ClientError as error:
            retryable = _conditional_failure(error) or _transient(error)
            if retryable and attempt + 1 < VERSION_WRITE_ATTEMPTS:
                time.sleep(_migration_backoff_seconds(attempt))
                continue
            if retryable:
                raise ServiceError(
                    'Could not reserve legacy document versions. Please retry.'
                ) from error
            raise
        else:
            return


def _renew_legacy_migration(
    table, counter_key: dict[str, str], owner: str, *, workspace: WorkspaceScope | None,
) -> None:
    for attempt in range(VERSION_WRITE_ATTEMPTS):
        now_epoch = _epoch()
        try:
            table_view(workspace, table).update_item(
                counter_key,
                UpdateExpression='SET #expires = :expires, updated_at = :now',
                ConditionExpression='#owner = :owner AND #expires >= :now_epoch',
                ExpressionAttributeNames={
                    '#owner': 'migration_owner',
                    '#expires': 'migration_expires_at',
                },
                ExpressionAttributeValues={
                    ':owner': owner,
                    ':now_epoch': now_epoch,
                    ':expires': now_epoch + LEGACY_MIGRATION_LEASE_SECONDS,
                    ':now': now_iso(),
                },
            )
        except ClientError as error:
            if _conditional_failure(error):
                raise ServiceError(
                    'Document version migration lease was lost. Please retry.'
                ) from error
            transient = _transient(error)
            if transient and attempt + 1 < VERSION_WRITE_ATTEMPTS:
                time.sleep(_migration_backoff_seconds(attempt))
                continue
            if transient:
                raise ServiceError(
                    'Could not renew document version migration. Please retry.'
                ) from error
            raise
        else:
            return


def _legacy_assignment_item(
    counter_key: dict[str, str],
    document_type: str,
    normalized: str,
    original: dict[str, Any],
    canonical: dict[str, Any],
) -> dict[str, Any]:
    source_sk = str(original.get('sk') or '')
    return {
        **legacy_assignment_key(counter_key, source_sk),
        'source_document_sk': source_sk,
        'document_id': str(original.get('document_id') or ''),
        'document_type': document_type,
        'normalized_base_title': normalized,
        'base_title': canonical['base_title'],
        'version': canonical['version'],
        'title': canonical['title'],
    }


def _legacy_document_update(
    table_name: str,
    original: dict[str, Any],
    canonical: dict[str, Any],
) -> dict[str, Any] | None:
    expected = {
        'base_title': canonical['base_title'],
        'version': canonical['version'],
        'title': canonical['title'],
    }
    if all(original.get(key) == value for key, value in expected.items()):
        return None

    names = {
        '#base': 'base_title',
        '#version': 'version',
        '#title': 'title',
    }
    values: dict[str, Any] = {
        ':base': expected['base_title'],
        ':version': expected['version'],
        ':title': expected['title'],
    }
    conditions = ['attribute_exists(pk)', 'attribute_exists(sk)']
    for alias, attribute in (
        ('#base', 'base_title'), ('#version', 'version'), ('#title', 'title'),
    ):
        if attribute in original:
            observed_key = f':observed_{attribute}'
            conditions.append(f'{alias} = {observed_key}')
            values[observed_key] = original[attribute]
        else:
            conditions.append(f'attribute_not_exists({alias})')

    return {
        'Update': {
            'TableName': table_name,
            'Key': {'pk': original['pk'], 'sk': original['sk']},
            'UpdateExpression': 'SET #base = :base, #version = :version, #title = :title',
            'ConditionExpression': ' AND '.join(conditions),
            'ExpressionAttributeNames': names,
            'ExpressionAttributeValues': values,
        },
    }


def _persist_legacy_identity(
    table,
    project_id: str,
    counter_key: dict[str, str],
    document_type: str,
    normalized: str,
    owner: str,
    original: dict[str, Any],
    canonical: dict[str, Any],
    existing_assignment: dict[str, Any] | None,
    *,
    workspace: WorkspaceScope | None,
) -> None:
    table_name = getattr(table, 'name', None)
    if not isinstance(table_name, str) or not table_name:
        raise ValueError('Projects table name is required for legacy migration')

    assignment_required = (
        not original.get('version_allocation_id') and existing_assignment is None
    )
    document_update = _legacy_document_update(table_name, original, canonical)
    if not assignment_required and document_update is None:
        return

    _renew_legacy_migration(table, counter_key, owner, workspace=workspace)
    now_epoch = _epoch()
    transaction: list[dict[str, Any]] = [
        _project_writable_condition(table_name, project_id, workspace=workspace),
        {
            'ConditionCheck': {
                'TableName': table_name,
                'Key': counter_key,
                'ConditionExpression': '#owner = :owner AND #expires >= :now_epoch',
                'ExpressionAttributeNames': {
                    '#owner': 'migration_owner',
                    '#expires': 'migration_expires_at',
                },
                'ExpressionAttributeValues': {
                    ':owner': owner,
                    ':now_epoch': now_epoch,
                },
            },
        },
    ]
    if assignment_required:
        transaction.append({
            'Put': {
                'TableName': table_name,
                'Item': _legacy_assignment_item(
                    counter_key, document_type, normalized, original, canonical,
                ),
                'ConditionExpression': NEW_ROW_CONDITION,
            },
        })
    if document_update is not None:
        transaction.append(document_update)

    for attempt in range(VERSION_WRITE_ATTEMPTS):
        try:
            transact_project_writes(table, transaction, workspace=workspace)
        except ClientError as error:
            if _legacy_identity_settled(
                table, counter_key, original, canonical, assignment_required, workspace=workspace,
            ):
                return
            transient = _transient(error)
            if transient and attempt + 1 < VERSION_WRITE_ATTEMPTS:
                time.sleep(_migration_backoff_seconds(attempt))
                continue
            if transient:
                raise ServiceError(
                    'Could not persist legacy document versions. Please retry.'
                ) from error
            if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
                raise ServiceError(
                    'Legacy document changed or its migration lease was lost. '
                    'Please retry.'
                ) from error
            raise
        else:
            return


def _legacy_identity_settled(
    table,
    counter_key: dict[str, str],
    original: dict[str, Any],
    canonical: dict[str, Any],
    assignment_required: bool,
    *,
    workspace: WorkspaceScope | None,
) -> bool:
    """After a refused write: is the document gone, or already in its canonical state?"""
    source_key = {'pk': original['pk'], 'sk': original['sk']}
    current = _get_item(table, source_key, workspace=workspace)
    if not current:
        return True
    identity_matches = all(
        current.get(key) == canonical[key]
        for key in ('base_title', 'version', 'title')
    )
    assignment_matches = not assignment_required
    if assignment_required:
        assignment = _get_item(
            table,
            legacy_assignment_key(
                counter_key, str(original.get('sk') or '')
            ),
            workspace=workspace,
        )
        assignment_matches = (
            assignment.get('source_document_sk') == original.get('sk')
            and _positive_int(assignment.get('version')) == canonical['version']
        )
    return identity_matches and assignment_matches


def _release_legacy_migration(
    table, counter_key: dict[str, str], owner: str, *, workspace: WorkspaceScope | None,
) -> None:
    try:
        table_view(workspace, table).update_item(
            counter_key,
            UpdateExpression=(
                'SET updated_at = :now REMOVE #owner, #expires'
            ),
            ConditionExpression='#owner = :owner',
            ExpressionAttributeNames={
                '#owner': 'migration_owner',
                '#expires': 'migration_expires_at',
            },
            ExpressionAttributeValues={
                ':owner': owner,
                ':now': now_iso(),
            },
        )
    except ClientError as error:
        if _conditional_failure(error):
            return
        logger.warning(
            'Document version migration lease release failed; lease will expire',
            extra={
                'error_code': error.response.get('Error', {}).get('Code', 'Unknown'),
            },
        )


def versioned_document_id(
    project_id: object,
    document_type: object,
    allocation_id: object,
) -> str:
    """Return the validated deterministic id for one allocation.

    The stable allocation id is the authority for retries: every attempt for the
    same project, managed type, and allocation resolves to the same document key.
    """
    if not isinstance(project_id, str) or not project_id.strip():
        raise ValueError('A project id is required for document persistence')
    if not isinstance(document_type, str) or document_type not in VERSIONED_DOCUMENT_TYPES:
        raise ValueError(f'{document_type!r} is not a version-managed document type')
    if not isinstance(allocation_id, str) or not allocation_id.strip():
        raise ValueError('A stable document allocation id is required')

    digest = sha256_hex(f'{project_id}|{document_type}|{allocation_id}')[:20]
    return f'{document_type}_{digest}'


def _document_key(
    project_id: str,
    document_type: str,
    allocation_id: str,
    *,
    workspace: WorkspaceScope | None,
) -> dict[str, str]:
    document_id = versioned_document_id(project_id, document_type, allocation_id)
    return {
        'pk': project_pk(project_id, workspace=workspace),
        'sk': f'{document_type.upper()}#{document_id}',
    }


def _allocation_item(
    project_id: str,
    document_type: str,
    allocation_id: str,
    document: dict[str, Any],
    *,
    workspace: WorkspaceScope | None,
) -> dict[str, Any]:
    document_key = _document_key(project_id, document_type, allocation_id, workspace=workspace)
    document_id = versioned_document_id(project_id, document_type, allocation_id)
    version = _positive_int(document.get('version'))
    base_title = document.get('base_title')
    title = document.get('title')
    created_at = document.get('created_at')
    if (
        document.get('pk') != document_key['pk']
        or document.get('sk') != document_key['sk']
        or document.get('document_id') != document_id
        or version is None
        or not isinstance(base_title, str)
        or not base_title
        or not isinstance(title, str)
        or not title
        or not isinstance(created_at, str)
        or not created_at
    ):
        raise ServiceError('Stored generated document allocation is incomplete')
    return {
        **version_allocation_key(project_id, document_type, allocation_id, workspace=workspace),
        'allocation_id': allocation_id,
        'document_id': document_id,
        'document_pk': document_key['pk'],
        'document_sk': document_key['sk'],
        'document_type': document_type,
        'base_title': base_title,
        'version': version,
        'title': title,
        'created_at': created_at,
    }


def _assert_allocation_reference(
    allocation: dict[str, Any],
    project_id: str,
    document_type: str,
    allocation_id: str,
    *,
    workspace: WorkspaceScope | None,
) -> None:
    document_key = _document_key(project_id, document_type, allocation_id, workspace=workspace)
    expected = {
        **version_allocation_key(project_id, document_type, allocation_id, workspace=workspace),
        'allocation_id': allocation_id,
        'document_id': versioned_document_id(
            project_id, document_type, allocation_id,
        ),
        'document_pk': document_key['pk'],
        'document_sk': document_key['sk'],
        'document_type': document_type,
    }
    if any(allocation.get(key) != value for key, value in expected.items()):
        raise ServiceError('Document allocation history conflict detected')


def _assert_allocation_item(
    allocation: dict[str, Any], expected: dict[str, Any],
) -> None:
    if any(allocation.get(key) != value for key, value in expected.items()):
        raise ServiceError('Document allocation history conflict detected')


def _ensure_allocation_history(
    table,
    project_id: str,
    document_type: str,
    allocation_id: str,
    document: dict[str, Any],
    *,
    workspace: WorkspaceScope | None,
) -> None:
    expected = _allocation_item(
        project_id, document_type, allocation_id, document, workspace=workspace,
    )
    allocation_key = {
        'pk': expected['pk'],
        'sk': expected['sk'],
    }
    existing = _get_item(table, allocation_key, workspace=workspace)
    if existing:
        _assert_allocation_item(existing, expected)
        return

    table_name = getattr(table, 'name', None)
    if not isinstance(table_name, str) or not table_name:
        raise ValueError('Projects table name is required for allocation history')
    try:
        transact_project_writes(table, [
            _project_writable_condition(table_name, project_id, workspace=workspace),
            {
                'Put': {
                    'TableName': table_name,
                    'Item': expected,
                    'ConditionExpression': NEW_ROW_CONDITION,
                },
            },
        ], workspace=workspace)
    except ClientError as error:
        winner = _get_item(table, allocation_key, workspace=workspace)
        if winner:
            _assert_allocation_item(winner, expected)
            return
        if not _project_accepts_writes(table, project_id, workspace=workspace):
            raise ServiceError(
                'Project deletion has started; allocation history cannot change.'
            ) from error
        code = error.response.get('Error', {}).get('Code')
        if _conditional_failure(error) or code == 'TransactionCanceledException':
            raise ServiceError(
                'Could not identify the stored document allocation history'
            ) from error
        raise


def get_versioned_document_by_allocation(
    table,
    project_id: str,
    document_type: str,
    allocation_id: str,
    *,
    workspace: WorkspaceScope | None,
) -> dict[str, Any] | None:
    """Return a committed allocation and reject replay after its deletion (``workspace``'s project when given)."""
    document_key = _document_key(project_id, document_type, allocation_id, workspace=workspace)
    allocation = _get_item(
        table, version_allocation_key(project_id, document_type, allocation_id, workspace=workspace),
        workspace=workspace,
    )
    if allocation:
        _assert_allocation_reference(
            allocation, project_id, document_type, allocation_id, workspace=workspace,
        )
        document = _existing_document(table, document_key, allocation_id, workspace=workspace)
        if document is None:
            raise ServiceError(
                'Document allocation was previously deleted and cannot be replayed'
            )
        _assert_allocation_item(
            allocation,
            _allocation_item(
                project_id, document_type, allocation_id, document, workspace=workspace,
            ),
        )
        return document

    document = _existing_document(table, document_key, allocation_id, workspace=workspace)
    if document is None:
        return None
    _ensure_allocation_history(
        table, project_id, document_type, allocation_id, document, workspace=workspace,
    )
    return document


def preserve_versioned_document_allocation(
    table,
    project_id: str,
    document: dict[str, Any],
    *,
    workspace: WorkspaceScope | None,
) -> None:
    """Durably preserve a generated managed document's allocation before delete (``workspace``'s project when
    given)."""
    document_type = _managed_document_type(document)
    allocation_id = document.get('version_allocation_id')
    if document_type is None or not isinstance(allocation_id, str) or not allocation_id:
        raise ServiceError('Stored document has no generated allocation to preserve')

    document_key = _document_key(project_id, document_type, allocation_id, workspace=workspace)
    if (
        document.get('pk') != document_key['pk']
        or document.get('sk') != document_key['sk']
        or document.get('document_id')
        != versioned_document_id(project_id, document_type, allocation_id)
    ):
        raise ServiceError('Stored generated document allocation is inconsistent')

    current = _existing_document(table, document_key, allocation_id, workspace=workspace)
    if current is None:
        raise ServiceError(
            'Document disappeared before its allocation history was preserved'
        )
    _ensure_allocation_history(
        table, project_id, document_type, allocation_id, current, workspace=workspace,
    )


def _raise_refusal(table, project_id: str, error: ClientError, transaction: Sequence[dict[str, Any]], checks: int, *,
                   workspace: WorkspaceScope | None) -> None:
    """The refusal a cancelled version write is, raised: one of its last ``checks`` entries (the caller's
    ``ConditionCheck`` entries) failed, a ConflictError (409); the project being deleted, a ServiceError; else nothing."""
    # (the caller's entries come first in a cancellation's reasons; a workspace layer's own follow them)
    if checks and CONDITION_FAILED in cancellation_codes(error)[len(transaction) - checks:len(transaction)]:
        raise ConflictError(STALE_SERIES_MESSAGE) from error
    if (
        error.response.get('Error', {}).get('Code') == 'TransactionCanceledException'
        and not _project_accepts_writes(table, project_id, workspace=workspace)
    ):
        raise ServiceError('Project deletion has started; documents cannot be created.') from error


def persist_versioned_document(
    table,
    project_id: str,
    document_type: str,
    requested_title: object,
    allocation_id: str,
    item_fields: dict[str, Any],
    *,
    expected_last_version: int | None = None,
    workspace: WorkspaceScope | None,
    checks: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """Atomically persist one version-managed document and return its item.

    ``workspace``: the project's scope (its counter, allocation and legacy-series rows in the workspace's version
    partition, through the workspace layer; since 7.27.00). ``item_fields``' own index keys (``gsi1pk``) must be that
    scope's (shared/project_keys.py ``document_listing``): the layer refuses another scope's.

    ``allocation_id`` must be stable across retries (job id for generated and
    merged documents). It produces a deterministic document key, while the
    allocation record remains after deletion so delayed retries cannot recreate
    a generated document at a later version.

    ``expected_last_version`` (an edit from a client that loaded the series at
    that version) makes a series that moved on a ConflictError instead of the
    next version on top: the counter write is conditioned on it, and a moved
    counter is not retried. A replay of an allocation that already landed still
    returns its document (checked first).

    ``checks``: ``ConditionCheck`` entries (boto3's client shape) the same transaction holds (REVIEW-3 documents-01:
    the row a save's version is made from, unchanged by an erasure since it was read); one that fails is the
    ConflictError of ``conflict`` (409), never retried.
    """
    document_id = versioned_document_id(project_id, document_type, allocation_id)
    requested_base, _ = split_versioned_title(requested_title)
    requested_normalized = normalized_base_title(requested_base, document_type)
    table_name = getattr(table, 'name', None)
    if not isinstance(table_name, str) or not table_name:
        raise ValueError('Projects table name is required for document persistence')

    document_key = _document_key(project_id, document_type, allocation_id, workspace=workspace)
    existing = get_versioned_document_by_allocation(
        table, project_id, document_type, allocation_id, workspace=workspace,
    )
    if existing is not None:
        return existing

    counter_key = version_counter_key(project_id, document_type, requested_normalized, workspace=workspace)
    # Always discover legacy managed rows before a fresh allocation. During a
    # rolling deployment, an old writer can add an unversioned sibling after the
    # counter already exists; persisting it first keeps its visible version
    # stable and advances the counter before this allocation chooses its number.
    # Replay already returned above, so committed retries avoid this full query.
    legacy_documents = _query_project_documents(table, project_id, workspace=workspace)
    if any(
        _managed_document_type(document) is not None
        and _requires_legacy_persistence(document)
        for document in legacy_documents
    ):
        persist_legacy_document_versions(table, project_id, legacy_documents, workspace=workspace)
    series_base, series_high_water = _series_state(
        legacy_documents, document_type, requested_normalized, requested_base,
    )

    for attempt in range(VERSION_WRITE_ATTEMPTS):
        counter = _wait_for_legacy_migration(table, counter_key, workspace=workspace)
        observed_version = _positive_int(counter.get('last_version')) if counter else None

        if observed_version is None:
            display_base = series_base
            _require_expected_version(expected_last_version, series_high_water)
            candidate_version = series_high_water + 1
            counter_write = {
                'Put': {
                    'TableName': table_name,
                    'Item': {
                        **counter_key,
                        'document_type': document_type,
                        'base_title': display_base,
                        'normalized_base_title': requested_normalized,
                        'last_version': candidate_version,
                        'updated_at': item_fields['created_at'],
                    },
                    'ConditionExpression': NEW_ROW_CONDITION,
                },
            }
        else:
            display_base = str(counter.get('base_title') or requested_base)
            # A counter can trail its series' documents when two stored series
            # now share one identity (pre-fix '<t> — PRD' and '<t>' PRDs each
            # counted their own v1); continue past every version in use.
            series_head = max(observed_version, series_high_water)
            _require_expected_version(expected_last_version, series_head)
            candidate_version = series_head + 1
            counter_write = {
                'Update': {
                    'TableName': table_name,
                    'Key': counter_key,
                    'UpdateExpression': 'SET #last = :next, updated_at = :now',
                    'ConditionExpression': (
                        '#last = :observed '
                        'AND normalized_base_title = :normalized '
                        'AND (attribute_not_exists(#owner) '
                        'OR attribute_not_exists(#expires) '
                        'OR #expires < :now_epoch)'
                    ),
                    'ExpressionAttributeNames': {
                        '#last': 'last_version',
                        '#owner': 'migration_owner',
                        '#expires': 'migration_expires_at',
                    },
                    'ExpressionAttributeValues': {
                        ':next': candidate_version,
                        ':observed': observed_version,
                        ':normalized': requested_normalized,
                        ':now_epoch': _epoch(),
                        ':now': item_fields['created_at'],
                    },
                },
            }

        item = {
            **item_fields,
            **document_key,
            'document_id': document_id,
            'document_type': document_type,
            'base_title': display_base,
            'version': candidate_version,
            'title': canonical_document_title(display_base, candidate_version),
            'version_allocation_id': allocation_id,
        }
        allocation = _allocation_item(
            project_id, document_type, allocation_id, item, workspace=workspace,
        )
        transaction = [
            counter_write,
            {
                'Put': {
                    'TableName': table_name,
                    'Item': allocation,
                    'ConditionExpression': NEW_ROW_CONDITION,
                },
            },
            {
                'Put': {
                    'TableName': table_name,
                    'Item': item,
                    'ConditionExpression': NEW_ROW_CONDITION,
                },
            },
            {
                'Update': {
                    'TableName': table_name,
                    'Key': _project_meta_key(project_id, workspace=workspace),
                    'UpdateExpression': (
                        'SET document_count = if_not_exists(document_count, :zero) + :one, '
                        'updated_at = :now'
                    ),
                    'ConditionExpression': PROJECT_WRITABLE_CONDITION,
                    'ExpressionAttributeNames': dict(
                        PROJECT_WRITABLE_ATTRIBUTE_NAMES,
                    ),
                    'ExpressionAttributeValues': {
                        **PROJECT_WRITABLE_ATTRIBUTE_VALUES,
                        ':one': 1,
                        ':zero': 0,
                        ':now': item_fields['created_at'],
                    },
                },
            },
            *({'ConditionCheck': dict(check)} for check in checks),
        ]

        try:
            transact_project_writes(table, transaction, workspace=workspace)
        except ClientError as error:
            replay = get_versioned_document_by_allocation(
                table, project_id, document_type, allocation_id, workspace=workspace,
            )
            if replay is not None:
                return replay
            _raise_refusal(table, project_id, error, transaction, len(checks), workspace=workspace)
            retryable = _allocation_retryable(
                table, counter_key, observed_version, error, expected_last_version, workspace=workspace,
            )
            if retryable and attempt + 1 < VERSION_WRITE_ATTEMPTS:
                time.sleep(VERSION_WRITE_BACKOFF_SECONDS * (2 ** attempt))
                continue
            if retryable:
                logger.exception(
                    'Document version allocation exhausted retries',
                    extra={'project_id': project_id, 'document_type': document_type},
                )
                raise ServiceError('Could not allocate a document version. Please retry.') from error
            raise
        else:
            return item

    raise ServiceError('Could not allocate a document version. Please retry.')


@dataclass(frozen=True, slots=True)
class _VersionCandidate:
    """One managed document reduced to deterministic versioning inputs."""

    index: int
    base_title: str
    claimed_version: int | None
    rank: tuple[str, str, str]


def managed_document_type(document: dict[str, Any]) -> str | None:
    """The managed type (prd / prfaq / prototype) of a stored document, else None.

    Legacy rows carry no ``document_type`` and are recognised by sort-key prefix.
    """
    return _managed_document_type(document)


def _managed_document_type(document: dict[str, Any]) -> str | None:
    document_type = document.get('document_type')
    if document_type in VERSIONED_DOCUMENT_TYPES:
        return str(document_type)
    sk = str(document.get('sk'))
    if sk.startswith('PRD#'):
        return 'prd'
    if sk.startswith('PRFAQ#'):
        return 'prfaq'
    if sk.startswith('PROTOTYPE#'):
        return 'prototype'
    return None


def _positive_int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, Decimal):
        if value != value.to_integral_value():
            return None
        parsed = int(value)
        return parsed if parsed > 0 else None
    # isdecimal, not isdigit: a superscript or circled digit is a "digit" that int() cannot parse.
    if isinstance(value, str) and value.isdecimal():
        parsed = int(value)
        return parsed if parsed > 0 else None
    return None


def _get_item(table, key: dict[str, str], *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The strongly consistent row at ``key`` ({} when absent), through ``workspace``'s view when given."""
    return get_scoped_item(table, key, workspace, ConsistentRead=True)


def _existing_document(
    table, key: dict[str, str], allocation_id: str, *, workspace: WorkspaceScope | None,
) -> dict[str, Any] | None:
    item = _get_item(table, key, workspace=workspace)
    if not item:
        return None
    if item.get('version_allocation_id') != allocation_id:
        raise ServiceError('Document id collision detected')
    return item


def _query_project_documents(table, project_id: str, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    rows = iter_project_rows(
        table, project_id, workspace=workspace, ConsistentRead=True,
        ProjectionExpression='pk, sk, document_id, #type, #title, base_title, #version, created_at',
        ExpressionAttributeNames={'#type': 'document_type', '#title': 'title', '#version': 'version'},
    )
    return [item for item in rows if _managed_document_type(item) is not None]


def _series_state(
    documents: list[dict[str, Any]],
    document_type: str,
    normalized: str,
    fallback_base: str,
) -> tuple[str, int]:
    normalized_documents = normalize_document_versions(documents)
    matching = [
        document for document in normalized_documents
        if _managed_document_type(document) == document_type
        and normalized_base_title(document['base_title'], document_type) == normalized
    ]
    if not matching:
        return fallback_base, 0
    # normalize_document_versions gives every managed row a base title and an int version.
    return str(matching[0]['base_title']), max(document['version'] for document in matching)


def _counter_moved(table, key: dict[str, str], observed: int | None, *, workspace: WorkspaceScope | None) -> bool:
    current = _get_item(table, key, workspace=workspace)
    current_version = _positive_int(current.get('last_version')) if current else None
    return current_version != observed


STALE_SERIES_MESSAGE = 'The document was changed by someone else; reload it and try again'


def series_head_version(table, project_id: str, document_type: str, requested_title: str, *,
                        workspace: WorkspaceScope | None) -> int:
    """The series' head as ``persist_versioned_document`` judges ``expected_last_version`` against it: its
    counter, or every version in use past it (0 for a series with none), read in ``workspace`` when given (since
    7.37.00) like the other readers here, as its callers (Revise from comments, a prototype's Back to vN and draft
    Apply) pass it."""
    requested_base, _ = split_versioned_title(requested_title)
    normalized = normalized_base_title(requested_base, document_type)
    _, high_water = _series_state(_query_project_documents(table, project_id, workspace=workspace), document_type,
                                  normalized, requested_base)
    counter = _get_item(table, version_counter_key(project_id, document_type, normalized, workspace=workspace),
                        workspace=workspace)
    observed = _positive_int(counter.get('last_version')) if counter else None
    return high_water if observed is None else max(observed, high_water)


def _require_expected_version(expected: int | None, current: int) -> None:
    """A ConflictError when the caller loaded the series at another version than its head."""
    if expected is not None and expected != current:
        raise ConflictError(STALE_SERIES_MESSAGE)


def _allocation_retryable(
    table, counter_key: dict[str, str], observed: int | None, error: ClientError, expected: int | None, *,
    workspace: WorkspaceScope | None,
) -> bool:
    """Whether a refused allocation is worth another attempt.

    A moved counter normally is (take the next number). Not when the caller named
    the version it loaded: another save took the next version while this one was in
    flight, and landing on top of it is exactly the overwrite the check prevents.
    """
    migration_active = _legacy_migration_active(_get_item(table, counter_key, workspace=workspace))
    counter_moved = _counter_moved(table, counter_key, observed, workspace=workspace)
    if counter_moved and expected is not None:
        raise ConflictError(STALE_SERIES_MESSAGE) from error
    return counter_moved or migration_active or _transient(error)


def _transient(error: ClientError) -> bool:
    code = error.response.get('Error', {}).get('Code')
    if code in _TRANSIENT_ERROR_CODES:
        return True
    if code != 'TransactionCanceledException':
        return False
    # Python DynamoDB responses may omit cancellation reasons (no code at all: transient). The retry
    # budget is bounded and each attempt first checks for a committed replay.
    reason_codes = {found for found in cancellation_codes(error) if found is not None}
    if reason_codes & _PERMANENT_TRANSACTION_REASONS:
        return False
    return not reason_codes or bool(reason_codes & _TRANSIENT_TRANSACTION_REASONS)
