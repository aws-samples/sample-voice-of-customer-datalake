"""voc-adoption-rollup: how many of a scope's assistant conversations were last active in each month (handler.py's
``_scope_item``; docs/leadership-view.md "How it is counted"). A ``Select: COUNT`` Query per month: DynamoDB answers a
count, never a conversation or a person.

Since 8.00.00 (decision #4) a scope's count reads its own partition of ``gsi2-by-scope-kind-updated-at``
(``assistant`` for the deployment, ``WS#{ws}#assistant`` in a workspace: shared/conversations.py ``scope_kind``), so it
reads that scope's conversations alone, however many the other scopes hold. Until voc-retention has given every
conversation saved before 8.00.00 its ``scope_kind`` (jobs/retention/scope_kinds.py; its mark: shared/
review_citations.py ``scope_kinds_done``, read once a run) the count is read as before: the kind index's one
``assistant`` partition filtered on the scope's partitions (``USER#`` for the deployment, ``WS#{ws}#USER#`` in a
workspace), which reads every scope's conversations of the month.
"""
from __future__ import annotations

from typing import Any, Protocol

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import BotoCoreError, ClientError

from shared.aws import failure_code
from shared.conversations import ASSISTANT_KIND, USER_PARTITION_PREFIX, scope_kind
from shared.dynamo_paging import count_query
from shared.indexes import CONVERSATIONS_BY_KIND_INDEX, CONVERSATIONS_BY_SCOPE_KIND_INDEX
from shared.logging import logger
from shared.review_citations import scope_kinds_done
from shared.ws_repo import WorkspaceScope


class Deadline(Protocol):
    """The invocation's deadline (handler.py ``_Clock``)."""

    def has_time(self) -> bool: ...


def counts_per_scope(aggregates: Any) -> bool:
    """Whether the run counts each scope on its own partition of the per-scope index (voc-retention's walk is done). A
    mark that cannot be read counts as not done (the kind index's read, whose count is the same), logged."""
    try:
        return scope_kinds_done(aggregates)
    except (ClientError, BotoCoreError) as error:
        logger.warning("The conversations walk's mark could not be read; counted on the kind index",
                       extra={'error_type': failure_code(error)})
        return False


def _month_query(scope: WorkspaceScope | None, month: str, *, per_scope: bool) -> dict[str, Any]:
    """The count Query of the scope's assistant conversations last active in ``month`` (the module docstring)."""
    if per_scope:
        return {'IndexName': CONVERSATIONS_BY_SCOPE_KIND_INDEX,
                'KeyConditionExpression': Key('scope_kind').eq(scope_kind(scope)) & Key('updated_at').begins_with(month)}
    start = USER_PARTITION_PREFIX if scope is None else f'{scope.prefix}{USER_PARTITION_PREFIX}'
    return {'IndexName': CONVERSATIONS_BY_KIND_INDEX,
            'KeyConditionExpression': Key('kind').eq(ASSISTANT_KIND) & Key('updated_at').begins_with(month),
            'FilterExpression': Attr('pk').begins_with(start)}


def month_counts(table: Any, scope: WorkspaceScope | None, months: list[str], clock: Deadline, *,
                 per_scope: bool) -> tuple[list[tuple[str, int]], bool]:
    """How many of the scope's assistant conversations were last active in each month: a count, never a row.
    ``(counts, complete)``: the clock is checked before each month's count (8.00.00 review: the kind index's read of a
    large deployment could run the invocation past its timeout)."""
    counts: list[tuple[str, int]] = []
    for month in months:
        if not clock.has_time():
            return counts, False
        counts.append((month, count_query(table, _month_query(scope, month, per_scope=per_scope))))
    return counts, True
