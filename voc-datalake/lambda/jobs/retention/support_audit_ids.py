"""voc-retention: an erasure by email replaces the email-derived id a +1's delete record kept (8.00.00, G104; TENETS.md
D4, D5; docs/feature-requests.md "Erasure").

A +1's id derives from its supporter's address (shared/feature_requests_store.py ``support_id_for``: sha256 of the
request id and the lower-cased address), and until 8.00.00 the record of a +1's delete kept it
(``AUDIT#delete`` in voc-feature-requests, ``kind: feature_request_support``, ``target.support_id``; a workspace's
record also copied into its own ``AUDIT#WS#{ws}`` in voc-workspaces, shared/delete_audit.py ``workspace_twin``). The +1
itself is gone, so the boards phase never meets it, but anyone who reads the record and knows the address can
recompute the id and tell that this person once supported, then withdrew from, that request. Since 8.00.00 a new
record names the +1 by a reference keyed by the deployment's digest key (``support_ref``); an erasure by email replaces
each older record that names the erased address's id:

1. a tombstone first, ``AUDIT#tombstone#feature_requests`` / ``audit#{new reference}`` (a workspace's in its form),
   ``action: deidentified``, ``kind: delete_record_id``: the request id, the job and its legal basis, never the old id;
   put only if new (a retry finds it);
2. the record: ``SET target.support_ref, id_replaced_at, id_replaced_by REMOVE target.support_id``, conditioned on the
   record still naming the old id (a record already replaced is left as it is and not counted). The new reference is
   the one the boards phase would give the +1 (``erased_support_id``: the erasure's own secret, the request and the old
   id), so nothing recomputes it;
3. a workspace's record's copy, the same change at its own key, while it still names the old id (a copy never written
   is left so); the workspace's exports closed first (exports.py: its audit is in its export).

The audit-row guard lets this one change through and no other (lib/utils/audit-row-guard.ts ``AUDIT_ID_REPLACERS``:
an UpdateItem on those two partitions, of ``REPLACED_ATTRIBUTES`` only). Counted in ``audit_ids_replaced``.

Which records: the deployment's erasure every one (the deployment's and every workspace's records share the one
partition, as the boards phase's Scan reaches every place's rows); a workspace's own erasure only those whose target
names it (D8). A record naming a malformed workspace is skipped and counted (``unscoped_rows_skipped``).

Load: the deployment's ``AUDIT#delete`` partition of voc-feature-requests read whole, once an erasure by email, one
strongly consistent Query page of ``PAGE`` rows a step, filtered to the +1 records that still name an id (a Scale note:
the partition holds every board delete record and grows with them); per replaced record one PutItem and one or two
UpdateItems. The ids an erasure cannot recompute are not reached: a +1 whose id was random (given before ids derived
from the address, or without one), which never named the address.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from boto3.dynamodb.conditions import Attr
from botocore.exceptions import ClientError

from jobs.retention import exports, workspaces
from jobs.retention.boards import BOARDS_SOURCE, ERASE_FIELD, STORE_BOARDS, erasure_key_id
from jobs.retention.boards import applies as boards_apply
from jobs.retention.copies import tombstone_record
from jobs.retention.members import STORE_MEMBERS
from shared.aws import is_conditional_check_failure
from shared.delete_audit import AUDIT_PK, workspace_of, workspace_twin
from shared.feature_requests_store import erased_support_id, support_id_for
from shared.ingest_tables import DeploymentTable
from shared.project_walk import checked_key, query_page
from shared.retention import AUDIT_IDS_REPLACED_COUNTER, UNSCOPED_ROW_COUNTER
from shared.timestamps import now_iso
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['SupportAuditIds', 'applies']

#: The delete record kind of a +1 (shared/feature_requests_routes.py ``delete_support_route``).
SUPPORT_RECORD_KIND: Final = 'feature_request_support'
#: The rows one step reads of the partition.
PAGE: Final = 100
#: The attributes the change writes, keys included (LOCKSTEP with lib/utils/audit-row-guard.ts
#: ``AUDIT_ID_REPLACEMENT_ATTRIBUTES``, which denies an update of any other).
REPLACED_ATTRIBUTES: Final = ('pk', 'sk', 'target', 'id_replaced_at', 'id_replaced_by')
_TOMBSTONE_KIND: Final = 'delete_record_id'
_BAD_STATE: Final = 'The delete records\' id replacement was handed an unreadable cursor'
_UPDATE: Final = 'SET #t.#ref = :ref, id_replaced_at = :at, id_replaced_by = :by REMOVE #t.#old'
_NAMES: Final = {'#t': 'target', '#ref': 'support_ref', '#old': 'support_id'}


def applies(run: Mapping[str, Any]) -> bool:
    """An erasure by email the boards phase walks (a name never derived a +1's id)."""
    return boards_apply(run) and run.get('field') == ERASE_FIELD


class SupportAuditIds:
    """One page a step (``step``), from the start (no cursor) to None once the partition is read."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str) -> None:
        self._run, self._aggregates = run, tables['aggregates']
        self._requests = DeploymentTable(tables[STORE_BOARDS])
        self._workspaces = tables.get(STORE_MEMBERS)
        self._address = value.strip().lower()
        self._only = workspaces.named(run)

    def step(self, cursor: object) -> dict[str, Any] | None:
        if cursor is not None and not isinstance(cursor, Mapping):
            raise ValueError(_BAD_STATE)
        start = checked_key((cursor or {}).get('from'))
        if not self._address:
            return None
        rows, following = query_page(
            self._requests, AUDIT_PK, start, ConsistentRead=True, Limit=PAGE,
            FilterExpression=Attr('kind').eq(SUPPORT_RECORD_KIND) & Attr('target.support_id').exists())
        for row in rows:
            self._replace(row)
        return None if following is None else {'from': following}

    def _replace(self, row: Mapping[str, Any]) -> None:
        target = row.get('target')
        if not isinstance(target, Mapping):
            return
        request_id, old = str(target.get('request_id') or ''), str(target.get('support_id') or '')
        if not request_id or old != support_id_for(request_id, self._address):
            return
        ws = workspace_of(row)
        if self._only is not None and ws != self._only:
            return   # a workspace's own erasure: its own records only (D8)
        try:
            scope = scope_from_message({WORKSPACE_FIELD: ws}) if ws is not None else None
        except ValueError:
            workspaces.count(self._run, UNSCOPED_ROW_COUNTER)
            return
        ref = erased_support_id(erasure_key_id(self._run), request_id, old)
        if scope is not None:
            exports.note_workspace(self._run, scope, self._aggregates)
        self._tombstone(request_id, ref, scope)
        # The workspace's copy first (8.00.00 review): the deployment's record, once replaced, is no longer read, so a
        # copy left after it would keep the id for good; a copy replaced already is a failed condition, read as done.
        twin = workspace_twin(row) if scope is not None and self._workspaces is not None else None
        if twin is not None:
            self._update(self._workspaces, {'pk': twin['pk'], 'sk': twin['sk']}, old, ref)
        if self._update(self._requests.table, {'pk': AUDIT_PK, 'sk': str(row['sk'])}, old, ref):
            workspaces.count(self._run, AUDIT_IDS_REPLACED_COUNTER)

    def _tombstone(self, request_id: str, ref: str, scope: WorkspaceScope | None) -> None:
        """The replacement's record, put only if new (a retry of the same job finds the first)."""
        item = {**tombstone_record(self._run, BOARDS_SOURCE, f'audit#{ref}', STORE_BOARDS, now_iso(), scope,
                                   action='deidentified'),
                'kind': _TOMBSTONE_KIND, 'feature_request_id': request_id}
        try:
            self._aggregates.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

    def _update(self, table: Any, key: Mapping[str, str], old: str, ref: str) -> bool:
        """The change at ``key`` while the row is there and still names ``old``; whether it was made."""
        try:
            table.update_item(
                Key=dict(key), UpdateExpression=_UPDATE, ConditionExpression='attribute_exists(pk) AND #t.#old = :old',
                ExpressionAttributeNames=dict(_NAMES),
                ExpressionAttributeValues={':ref': ref, ':old': old, ':at': now_iso(),
                                           ':by': str(self._run.get('job_id') or self._run['run_id'])},
                ReturnValues='NONE')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            return False
        return True
