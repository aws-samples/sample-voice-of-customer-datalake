"""The erased addresses' record: which erasures by email named an address, and when each ran (8.00.00, review
retention-04 residual; TENETS.md D1, D5; docs/assistant-plan-mode.md → "Erasure").

An approved plan step's write (``approved_pending_json``, or a write step about to run) was approved before it runs:
voc-retention's plan walk rewrites a plan's text and declines a write still waiting for its approver
(jobs/retention/plan_steps.py), but an approved write is pinned to its fingerprint and never rewritten. So the
conductor checks it just before it runs (agents/conductor/plan_erasure.py): a write that names an address an erasure
by email ran on since the plan was approved does not run.

The record is put-only, in voc-aggregates' audit space, by voc-retention alone (the table's audit writer, the
audit-row guard: no role changes or removes an ``AUDIT#`` row): per address, ``AUDIT#erased_address#{address_hash}``
(the SHA-256 of the address trimmed and lower-cased, as the erasure matches it: jobs/retention/erasure_audit.py
``address_hash``; never the address), one row when a run starts (before its first phase) and one when it ends
(completed or failed, the first thing its end does: before its audit row, which can raise), and (REVIEW-3
retention-01) one each time a later invocation of the run claims its job (``alive``: each hand-over, each wait),
``{at}#{run_id}#{event}``, each naming the run and, for a workspace's own job, the workspace (``workspace_id``: it
erases that workspace's data only). Only an erasure by email without a source is recorded: the one that walks the
plans (jobs/retention/person_walks.py).

The check reads one address's partition at a time (one strongly consistent Query, a few rows: two per run that named
it and one per hand-over), never a Scan. A run counts for a plan unless it ended before the plan was approved, and a
workspace's run only for that workspace's plans. A run that never wrote its end (a killed invocation, an unexpected
error) ended at the latest ``LIVENESS`` after its last row: each invocation runs at most the worker's timeout, and the
one it hands over to starts within the worker's maximum event age (an older event is dropped) and writes its own
``alive`` row before it deletes anything; so a killed run stops counting for the plans approved after that, and never
refuses them for good.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.digests import sha256_hex
from shared.dynamo_paging import query_all
from shared.migration_freeze import aware_time
from shared.pii_redaction import email_addresses

__all__ = ['ALIVE', 'FINISHED', 'STARTED', 'address_key', 'addresses_in', 'erased_since', 'record']

PK_PREFIX: Final = 'AUDIT#erased_address#'
STARTED: Final = 'started'
FINISHED: Final = 'finished'
#: (REVIEW-3 retention-01) A later invocation of the run claimed its job: it may still delete.
ALIVE: Final = 'alive'
#: How long after a run's last row it may still delete: the worker's timeout (15 minutes, jobs/retention/handler.py
#: ``RUN_DEADLINE``) + the longest a handed-over event waits before it runs or is dropped (40 minutes,
#: lib/stacks/retention-invoke.ts ``RETENTION_MAX_EVENT_AGE_MINUTES``, whose next invocation writes its own row first)
#: + 5 minutes of margin (clocks, the put's own latency). LOCKSTEP: jobs/retention/test/test_erased_addresses_record.py.
LIVENESS: Final = timedelta(minutes=15 + 40 + 5)
#: The attributes a row keeps beside its key (and the ones the check reads).
FIELDS: Final = ('run_id', 'event', 'at', 'workspace_id')
#: An email address as free text holds one, matched two ways, both kept (a false match only fails a write that names
#: it): as the platform's email rule reads one (shared/pii_redaction.py ``email_addresses``: RFC 5322's local part, whole,
#: less a URL's syntax, so ``o'brien@x.com`` is found whole and ``?user=bo@x.org`` without its query, REVIEW-3
#: retention-01); and with every character RFC 5322 allows in a local part (its ``atext`` and the dot) and any domain,
#: so an address whose local part holds ``/ ? # & =`` is found too, where that match starts earlier.
_WIDE: Final = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


#: The run's latest row's time, and whether a row's time could not be read, beside its events (internal to
#: ``_erased``).
_LAST: Final = '_last'
_UNREAD: Final = '_unread'


def _partition(address_hash: str) -> str:
    return f'{PK_PREFIX}{address_hash}'


def address_key(address: str) -> str:
    """The address as an erasure matches it, hashed (jobs/retention/erasure_audit.py ``address_hash``)."""
    return sha256_hex(address.strip().lower())


def record(table: Any, address_hash: str, run_id: str, event: str, at: str, workspace_id: str | None) -> None:
    """Put one row of the record, once (a delivery again of the same event writes nothing: its key is the run's)."""
    item: dict[str, Any] = {'pk': _partition(address_hash), 'sk': f'{at}#{run_id}#{event}', 'run_id': run_id,
                            'event': event, 'at': at}
    if workspace_id:
        item['workspace_id'] = workspace_id
    try:
        table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def addresses_in(value: object) -> set[str]:
    """Every email address in ``value`` (a string, or any string inside a list or a map's keys and values, at any
    depth), trimmed and lower-cased."""
    found: set[str] = set()
    _collect(value, found)
    return found


def _collect(value: object, found: set[str]) -> None:
    if isinstance(value, str):
        found.update(match.lower() for match in (*email_addresses(value), *_WIDE.findall(value)))
    elif isinstance(value, Mapping):
        for key, item in value.items():
            _collect(key, found)
            _collect(item, found)
    elif isinstance(value, list | tuple):
        for item in value:
            _collect(item, found)


def erased_since(table: Any, addresses: Iterable[str], approved_at: datetime, workspace_id: str | None) -> bool:
    """Whether an erasure by email of any of ``addresses`` ran since ``approved_at`` for a plan of ``workspace_id``
    (None: the deployment's): a run of the address that had not ended before then (the module docstring)."""
    return any(_erased(table, address_key(address), approved_at, workspace_id) for address in sorted(set(addresses)))


def _erased(table: Any, address_hash: str, approved_at: datetime, workspace_id: str | None) -> bool:
    names = {f'#f{index}': name for index, name in enumerate(('pk', 'sk', *FIELDS))}
    rows = query_all(table, {
        'KeyConditionExpression': '#f0 = :pk', 'ExpressionAttributeValues': {':pk': _partition(address_hash)},
        'ExpressionAttributeNames': names, 'ProjectionExpression': ', '.join(names), 'ConsistentRead': True,
        # The conductor's grant (lib/stacks/agent-runtime.ts, projectedQuery) requires it: without it the Query is
        # denied.
        'Select': 'SPECIFIC_ATTRIBUTES',
    })
    runs: dict[str, dict[str, Any]] = {}
    for row in rows:
        run_id = row.get('run_id')
        if not isinstance(run_id, str):
            continue
        run = runs.setdefault(run_id, {})
        at = row.get('at')
        run[str(row.get('event'))] = at
        written = aware_time(at)
        if written is None:
            run[_UNREAD] = True
        elif run.get(_LAST) is None or written > run[_LAST]:
            run[_LAST] = written
        if row.get('workspace_id'):
            run['workspace_id'] = row['workspace_id']
    return any(_counts(run, approved_at, workspace_id) for run in runs.values())


def _counts(run: Mapping[str, Any], approved_at: datetime, workspace_id: str | None) -> bool:
    """A run counts for the plan unless it is another workspace's, or it ended before the plan was approved: at its
    ``finished`` row, or, without one, ``LIVENESS`` after its last row at the latest (a run with a row whose time
    cannot be read: counting, the safe side)."""
    if 'workspace_id' in run and run['workspace_id'] != workspace_id:
        return False
    ended = aware_time(run.get(FINISHED))
    if ended is None:
        last = run.get(_LAST)
        if run.get(_UNREAD) or not isinstance(last, datetime):
            return True
        ended = last + LIVENESS
    return ended >= approved_at
