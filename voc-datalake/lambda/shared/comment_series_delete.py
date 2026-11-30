"""A deployment project's comment threads, deleted with the project (TENETS.md D5; the owner's answer, 7.200.00).

A deployment's series keeps its threads in ``DCOMMENTS#{project}#{series}`` (``C#{comment}`` rows, and the review
link's pointer, ``SHARE``) and is named in the deployment's series registry, ``COMMENT_SERIES_IDS`` /
``{project}#{series}`` (shared/project_keys.py), through which an erasure by email finds every thread
(jobs/retention/project_people.py). Until 7.200.00 a project's delete left both; now it deletes them, each series:

1. its ``AUDIT#delete`` row first, once (``record_delete_once``: kind ``comment_series``, the project and series ids,
   ``threads_deleted``, the threads it is about to delete as its first attempt counted them), so nothing goes without
   its record;
2. every row of its comment partition;
3. its registry row LAST, so a delete stopped before finds the series again on its retry (an erasure meanwhile still
   reaches what is left).

The project's delete sets its fence before any of this (api/projects.py ``delete_project``), and since 7.200.00 a
deployment thread is put only in a transaction that checks the project is live (shared/document_comments.py
``put_thread``): a thread committed before the fence is in the partition this reads, one after is refused, so no
thread outlives its registry row. A reply only updates a thread that exists (``append_reply``).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared.delete_audit import record_delete_once
from shared.document_comments import COMMENT_SK_PREFIX
from shared.dynamo_paging import iter_query
from shared.project_keys import (
    DEPLOYMENT_SERIES_REGISTRY_PK,
    comments_pk,
    deployment_series_registry_key,
    series_registry_ids,
)

__all__ = ['delete_deployment_series', 'deployment_series_ids']

#: The kind of a deleted series' ``AUDIT#delete`` row (its key ``comment_series#{project}#{series}``).
SERIES_DELETE_KIND: Final = 'comment_series'
#: The row's count of the threads its delete was about to remove (as the first attempt counted them; a form's delete
#: says ``test_responses_deleted`` the same way, api/feedback_form_handler.py).
THREADS_DELETED: Final = 'threads_deleted'


def deployment_series_ids(table: Any, project_id: str) -> set[str]:
    """The series the deployment's series registry names for ``project_id``: a strongly consistent Query of its rows
    with the ``{project}#`` sort-key prefix (the project's rows only, paged)."""
    query = {'KeyConditionExpression': Key('pk').eq(DEPLOYMENT_SERIES_REGISTRY_PK)
             & Key('sk').begins_with(f'{project_id}#'), 'ConsistentRead': True, 'ProjectionExpression': 'sk'}
    found = set()
    for row in iter_query(table, query):
        # The ``{project}#`` prefix holds this project's rows only (an id never holds a ``#``).
        ids = series_registry_ids(row.get('sk'))
        if ids is not None:
            found.add(ids[1])
    return found


def delete_deployment_series(table: Any, project_id: str, series_ids: Iterable[str], *,
                             actor: Mapping[str, str] | None, reason: str | None = None) -> int:
    """Delete each of the deployment project's series (its record, its comment partition, its registry row: the
    module's order) and answer how many threads went."""
    deleted = 0
    for series_id in sorted(set(series_ids)):
        deleted += _delete_series(table, project_id, series_id, actor=actor, reason=reason)
    return deleted


def _delete_series(table: Any, project_id: str, series_id: str, *, actor: Mapping[str, str] | None,
                   reason: str | None) -> int:
    partition = comments_pk(project_id, series_id, workspace=None)
    keys = [{'pk': row['pk'], 'sk': row['sk']} for row in iter_query(table, {
        'KeyConditionExpression': Key('pk').eq(partition), 'ConsistentRead': True, 'ProjectionExpression': 'pk, sk'})]
    threads = sum(1 for key in keys if str(key['sk']).startswith(COMMENT_SK_PREFIX))
    record_delete_once(table, kind=SERIES_DELETE_KIND, record_id=f'{project_id}#{series_id}',
                       target={'project_id': project_id, 'series_id': series_id}, actor=actor, reason=reason,
                       counts={THREADS_DELETED: threads})
    with table.batch_writer() as batch:  # 25 rows a call: the project's DELETE runs on the API's 30 s path
        for key in keys:
            batch.delete_item(Key=key)
    table.delete_item(Key=deployment_series_registry_key(project_id, series_id))
    return threads
