"""A retention run's long lists, kept in rows of its own job partition, never in its hand-over's payload (8.01.00, G81;
TENETS.md D5).

A run hands over to a fresh invocation with its state in the invoke payload, which Lambda caps at 256 KB. A list that
grows with the deployment (the workspaces whose exports an erasure still has to clear: exports.py) would pass that cap
(about 8,000 workspace ids) and fail the hand-over, so the erasure would stop part-way. Such a list lives in rows:

* where: the run's job partition of voc-aggregates (``job_partition``: the deployment's ``JOB#erasure``, a
  workspace's own ``WS#{ws}#JOB#erasure`` through the workspace layer), or a retention window's (it has no job row)
  ``JOB#retention``, the partition of its owed lineage (registries.py ``OWED_KEY``);
* one row per member: ``sk`` ``RUNLIST#{run_id}#{list}#{member}`` (never ``er_``, so no job listing reads one),
  holding its key and a ``ttl`` ``LIST_LIFETIME`` ahead (the job's saved rows' 30 days: participants.py, runs.py
  ``REKEY_LIFETIME``), ids only, nothing of the erased value; put only while absent, so a duplicate add is a no-op and
  says so;
* read back in ``sk`` order, a bounded page at a time, from a member the caller carries as its cursor (a member is
  small and fixed in shape: a workspace id), with a strongly consistent Query, so a row put earlier in the same
  invocation is read.

voc-retention holds no delete in these partitions (TENETS.md D5: the job rows are kept): a row is never deleted, its
``ttl`` removes it after the run. Its writes are the role's existing PutItem and Query on voc-aggregates.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.erased_items import MODE_RETENTION
from shared.erasure_jobs import job_partition
from shared.ingest_tables import table_view
from shared.retention import JOB_WORKSPACE_FIELD
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

LIST_PREFIX: Final = 'RUNLIST#'
#: How long a list's row outlives its last write (the table's TTL removes it, usually within a few days after).
LIST_LIFETIME: Final = timedelta(days=30)
#: A retention window's lists (it has no job row): the partition of its owed lineage (registries.py ``OWED_KEY``).
WINDOW_PARTITION: Final = 'JOB#retention'
#: The most members one ``page`` reads.
MAX_PAGE: Final = 500


def job_scope(run: Mapping[str, Any]) -> WorkspaceScope | None:
    """The workspace whose partition holds the run's job row (``run['workspace_id']``, set by the handler from its
    invoke event before the claim; ``job_workspace_id`` for a default's job run as the deployment's scope), or None
    for the deployment's ``JOB#erasure``. (runs.py re-exports it: the job row's and the lists' one rule.)"""
    if run.get(JOB_WORKSPACE_FIELD):
        return scope_from_message({WORKSPACE_FIELD: run[JOB_WORKSPACE_FIELD]})
    return scope_from_message(run) if run.get(WORKSPACE_FIELD) else None


@dataclass(frozen=True)
class RunList:
    """One list of one run: its table view, its partition and its rows' ``sk`` prefix."""

    view: Any
    partition: str
    prefix: str

    @classmethod
    def of(cls, run: Mapping[str, Any], aggregates: Any, name: str) -> RunList:
        """The list ``name`` of ``run`` (its ``run_id``, the same across its hand-overs): an erasure's in its job
        partition, seen through its workspace when the job is a workspace's; a window's in ``WINDOW_PARTITION``."""
        if run.get('mode') == MODE_RETENTION:
            scope, partition = None, WINDOW_PARTITION
        else:
            scope = job_scope(run)
            partition = job_partition(scope)
        return cls(table_view(scope, aggregates), partition, f"{LIST_PREFIX}{run['run_id']}#{name}#")

    def add(self, member: str, now: datetime) -> bool:
        """Put ``member`` in the list; True when it was not there yet (a put only while absent)."""
        item = {'pk': self.partition, 'sk': f'{self.prefix}{member}',
                'ttl': int((now + LIST_LIFETIME).timestamp())}
        try:
            self.view.put_item(item, ConditionExpression='attribute_not_exists(pk)')
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True

    def page(self, after: str | None, limit: int) -> tuple[list[str], bool]:
        """At most ``limit`` members after ``after`` (None: from the first), in order, and whether more may follow."""
        if not 1 <= limit <= MAX_PAGE:
            raise ValueError(f'a list page reads 1 to {MAX_PAGE} members')
        options: dict[str, Any] = {
            'sort_condition': 'begins_with(#sk, :prefix)', 'ExpressionAttributeNames': {'#sk': 'sk'},
            'ExpressionAttributeValues': {':prefix': self.prefix}, 'Limit': limit, 'ConsistentRead': True}
        if after is not None:
            options['ExclusiveStartKey'] = {'pk': self.partition, 'sk': f'{self.prefix}{after}'}
        answer = self.view.query('pk', self.partition, **options)
        members = [_member(row, self.prefix) for row in answer.get('Items') or []]
        return members, bool(answer.get('LastEvaluatedKey'))


def _member(row: Mapping[str, Any], prefix: str) -> str:
    """A row's member, its ``sk`` past the list's prefix; a row of another shape fails the run (ValueError), never
    read as another member."""
    sort_key = row.get('sk')
    if not isinstance(sort_key, str) or not sort_key.startswith(prefix) or len(sort_key) == len(prefix):
        raise ValueError('a run list row of the wrong shape')
    return sort_key[len(prefix):]
