"""The tables a plugin ingestor run reads and writes, on either of its two paths (docs/multi-workspace.md).

* A run in a workspace (its event names ``workspace_id``) sees every data-path table through the workspace layer,
  ``shared/ws_repo.py`` ``ws_table``: a key outside the workspace is refused before any call.
* A run without one (the API's Run now and reprocess, an S3 upload's trigger, the scheduled tick's own run) keeps
  the deployment-wide path it always had: the same calls on the table itself (``DeploymentTable``), with the
  deployment-wide keys the caller builds. That path is kept for a deployment not on workspaces yet (not migrated); a
  deployment born on workspaces or moved into default refuses such a run (plugins/_shared/base_ingestor.py, 8.00.00).

``DeploymentTable`` has ``WorkspaceTable``'s call shape (a key or item positional, the rest as boto3 keywords, and
``query`` building the key condition), so one ingestor body serves both paths. The one place either path opens a
table by name is here (``ingest_table``; shared/test/test_ws_raw_access.py counts it), voc-workspaces included
(the control plane: a ``DeploymentTable`` whose ``table`` the tick's fan-out pages itself). A workspace's export
(the workspaces API's export routes and the export job, phase 4) opens its views of voc-feedback and voc-aggregates
here too, always with a scope.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from typing import Any, overload

from shared.batch_get import BATCH_GET_ATTEMPTS, batch_get_all
from shared.dynamo_paging import iter_query
from shared.ws_repo import UnprocessedKeysError, WorkspaceScope, WorkspaceTable, partition_query, ws_table

__all__ = ['DeploymentTable', 'ingest_table', 'scoped_calls', 'table_view', 'update_with_key']


class DeploymentTable:
    """A table on the deployment-wide path: ``WorkspaceTable``'s call shape, no scope (``scope`` is None)."""

    scope = None

    def __init__(self, table: Any) -> None:
        self._table = table

    @property
    def table(self) -> Any:
        """The boto3 table itself, for a reader that pages with its own calls (voc-workspaces' ``PLUGIN#`` list)."""
        return self._table

    def get_item(self, key: Mapping[str, Any], **kwargs: Any) -> dict:
        return self._table.get_item(Key=dict(key), **kwargs)

    def put_item(self, item: Mapping[str, Any], **kwargs: Any) -> dict:
        return self._table.put_item(Item=dict(item), **kwargs)

    def update_item(self, key: Mapping[str, Any], **kwargs: Any) -> dict:
        return self._table.update_item(Key=dict(key), **kwargs)

    def delete_item(self, key: Mapping[str, Any], **kwargs: Any) -> dict:
        return self._table.delete_item(Key=dict(key), **kwargs)

    def batch_get_item(self, keys: Iterable[Mapping[str, Any]], **kwargs: Any) -> list[dict]:
        """Every item found for ``keys``, as ``WorkspaceTable.batch_get_item`` reads them (shared/batch_get.py:
        requests of up to 100 keys, the unprocessed ones asked again with a jittered backoff, then
        ``UnprocessedKeysError``); ``kwargs`` are its read options."""
        failure = UnprocessedKeysError(f'BatchGetItem left keys unprocessed after {BATCH_GET_ATTEMPTS} calls')
        return batch_get_all(self._table, [dict(key) for key in keys], failure=failure, read_options=kwargs)

    def query(self, partition_attribute: str, partition: str, *, sort_condition: str | None = None,
              **kwargs: Any) -> dict:
        """One page of a Query of ``partition``, the request built as ``WorkspaceTable.query`` builds it."""
        request = partition_query(partition_attribute, partition, sort_condition, kwargs)
        return self._table.query(**request)

    def iter_query(self, partition_attribute: str, partition: str, *, sort_condition: str | None = None,
                   max_items: int | None = None, **kwargs: Any) -> Iterator[dict[str, Any]]:
        """Every item of ``query`` across its pages (at most ``max_items``), as ``WorkspaceTable.iter_query``."""
        return iter_query(self._table, partition_query(partition_attribute, partition, sort_condition, kwargs),
                          max_items=max_items)


@overload
def ingest_table(scope: None, resource: Any, name: str, key: str = 'pk') -> DeploymentTable: ...


@overload
def ingest_table(scope: WorkspaceScope, resource: Any, name: str, key: str = 'pk') -> WorkspaceTable: ...


@overload
def ingest_table(scope: WorkspaceScope | None, resource: Any, name: str,
                 key: str = 'pk') -> WorkspaceTable | DeploymentTable: ...


def ingest_table(scope: WorkspaceScope | None, resource: Any, name: str,
                 key: str = 'pk') -> WorkspaceTable | DeploymentTable:
    """The table ``name`` for a run in ``scope`` (``ws_table``), or for a deployment-wide run (``scope`` None)."""
    return table_view(scope, resource.Table(name), key)


def update_with_key(view: WorkspaceTable | DeploymentTable, request: Mapping[str, Any]) -> dict:
    """An ``update_item`` request built the boto3 way (``Key=`` among its arguments: shared/source_updates.py,
    shared/feedback_category.py, the aggregator's counters) sent through ``view``, whose key is positional."""
    return _with_key(view.update_item, request, 'Key')


class ScopedUpdates:
    """``table`` in ``scope`` (``table_view``) with boto3's single-item call shape (``get_item(Key=…)``,
    ``put_item(Item=…)``, ``update_item(Key=…)``, ``delete_item(Key=…)``), for a writer built the boto3 way
    (shared/feedback_category.py ``apply_conditional_update``, the category reprocess's per-review updates, the
    participants stores since 7.31.00): the table itself deployment-wide, ``ws_table`` in a workspace, which refuses a
    key or an index partition outside it before DynamoDB."""

    def __init__(self, scope: WorkspaceScope | None, table: Any) -> None:
        self._view = table_view(scope, table)

    def get_item(self, **request: Any) -> dict:
        return _with_key(self._view.get_item, request, 'Key')

    def put_item(self, **request: Any) -> dict:
        return _with_key(self._view.put_item, request, 'Item')

    def update_item(self, **request: Any) -> dict:
        return update_with_key(self._view, request)

    def delete_item(self, **request: Any) -> dict:
        return _with_key(self._view.delete_item, request, 'Key')


def scoped_calls(table: Any, workspace: WorkspaceScope | None) -> Any:
    """The table itself without a workspace (every request the one sent before), else its boto3-shaped single-item
    calls through the workspace's view (``ScopedUpdates``), which refuses a key outside it: the participants stores
    (since 7.31.00), the comment threads and the review links (since 7.37.00)."""
    return table if workspace is None else ScopedUpdates(workspace, table)


def _with_key(call: Any, request: Mapping[str, Any], field: str) -> dict:
    """``call`` with the request's ``field`` (``Key`` or ``Item``) positional and the rest as keywords."""
    return call(request[field], **{name: value for name, value in request.items() if name != field})


def table_view(scope: WorkspaceScope | None, table: Any, key: str = 'pk') -> WorkspaceTable | DeploymentTable:
    """An already-open ``table`` on either path: seen through ``scope`` (``ws_table``: a key, item or update outside
    it is refused before DynamoDB), or deployment-wide (``scope`` None, the same calls on the table). The feedback
    processor's view of its module-level tables, one message at a time."""
    return DeploymentTable(table) if scope is None else ws_table(scope, table, key)
