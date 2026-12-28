"""The keys and index partitions of a processed feedback item in voc-feedback, on either path
(docs/multi-workspace.md).

* In a workspace (a ``WorkspaceScope``): the workspace layer's builders (shared/ws_repo.py ``feedback_key``,
  ``date_pk``, ``category_pk``, ``urgency_pk``, ``feedback_id_pk``, ``channel_pk``), every partition ``WS#{ws}#…``.
* Deployment-wide (``scope`` None): the keys the deployment always had, ``SOURCE#{source}`` / ``FEEDBACK#{id}``,
  ``DATE#``, ``CATEGORY#``, ``URGENCY#``, the two index partitions written since gsi4 and gsi5 were re-keyed off
  the raw ``feedback_id`` and ``source_channel``: ``gsi4pk`` ``FEEDBACK#{feedback_id}`` and ``gsi5pk``
  ``CHANNEL#{channel}``, and (8.00.00) the review-date index's ``gsi6pk`` ``RDATE#{yyyy-mm-dd}``. The
  deployment-wide path is kept for a deployment not on workspaces yet (not migrated): a deployment born on
  workspaces, or one that moved into default, writes none of it (8.00.00).

One place for both, so the processor, the in-place refreshes (shared/source_updates.py) and the readers of gsi4 and
gsi5 build the same partition (shared/test/test_ws_raw_access.py counts this module's deployment-wide keys).
"""
from __future__ import annotations

from typing import Final

from shared.ws_repo import (
    WorkspaceScope,
    category_pk,
    channel_pk,
    date_pk,
    feedback_id_pk,
    feedback_key,
    review_date_pk,
    urgency_pk,
)

__all__ = [
    'CHANNEL_INDEX_PARTITION',
    'FEEDBACK_ID_INDEX_PARTITION',
    'REVIEW_DATE_INDEX_PARTITION',
    'REVIEW_DATE_INDEX_SORT',
    'category_partition',
    'channel_partition',
    'date_partition',
    'feedback_id_partition',
    'item_key',
    'partition_source',
    'review_date_partition',
    'source_partition',
    'urgency_partition',
]

#: gsi4-by-feedback-id's partition attribute (lib/stacks/core-stack.ts).
FEEDBACK_ID_INDEX_PARTITION: Final = 'gsi4pk'
#: gsi5-by-channel's partition attribute (lib/stacks/core-stack.ts); its sort key is ``gsi1sk``.
CHANNEL_INDEX_PARTITION: Final = 'gsi5pk'
#: gsi6-by-review-date's partition and sort attributes (lib/stacks/core-stack.ts; keys only, 8.00.00).
REVIEW_DATE_INDEX_PARTITION: Final = 'gsi6pk'
REVIEW_DATE_INDEX_SORT: Final = 'gsi6sk'


def item_key(scope: WorkspaceScope | None, source: str, feedback_id: str) -> dict[str, str]:
    """``{pk, sk}``: ``SOURCE#{source}`` / ``FEEDBACK#{id}``, or the workspace's ``WS#{ws}#SOURCE#{source}``."""
    if scope is not None:
        return feedback_key(scope, source, feedback_id)
    return {'pk': source_partition(None, source), 'sk': f'FEEDBACK#{feedback_id}'}


def source_partition(scope: WorkspaceScope | None, source: str) -> str:
    """The base table's partition of a source's items (``item_key``'s ``pk``): ``SOURCE#{source}``, or
    ``WS#{ws}#SOURCE#{source}`` (a feedback form's stats read its brand's partition)."""
    return scope.key('SOURCE', source) if scope is not None else f'SOURCE#{source}'


def partition_source(pk: object) -> str | None:
    """The source a base-table partition names (``source_partition``'s inverse): ``web`` for ``SOURCE#web`` or
    ``WS#{ws}#SOURCE#web``; None for any other key. Before 8.00.00 (or an item the re-key has not copied yet) the name
    may be the brand the item was filed under, not its ``source_platform``: read that attribute first."""
    if not isinstance(pk, str):
        return None
    rest = pk.split('#', 2)[2] if pk.startswith('WS#') and pk.count('#') >= 2 else pk
    prefix = source_partition(None, '')
    if not rest.startswith(prefix):
        return None
    return rest.removeprefix(prefix) or None


def date_partition(scope: WorkspaceScope | None, day: str) -> str:
    """gsi1 (by date): ``DATE#{yyyy-mm-dd}``, or ``WS#{ws}#DATE#…``."""
    return date_pk(scope, day) if scope is not None else f'DATE#{day}'


def category_partition(scope: WorkspaceScope | None, category: str) -> str:
    """gsi2 (by category): ``CATEGORY#{category}``, or ``WS#{ws}#CATEGORY#…``."""
    return category_pk(scope, category) if scope is not None else f'CATEGORY#{category}'


def urgency_partition(scope: WorkspaceScope | None, urgency: str) -> str:
    """gsi3 (by urgency): ``URGENCY#{urgency}``, or ``WS#{ws}#URGENCY#…``."""
    return urgency_pk(scope, urgency) if scope is not None else f'URGENCY#{urgency}'


def feedback_id_partition(scope: WorkspaceScope | None, feedback_id: str) -> str:
    """gsi4 (by feedback id, ``gsi4pk``): ``FEEDBACK#{feedback_id}``, or ``WS#{ws}#FEEDBACK#…``."""
    return feedback_id_pk(scope, feedback_id) if scope is not None else f'FEEDBACK#{feedback_id}'


def channel_partition(scope: WorkspaceScope | None, channel: str) -> str:
    """gsi5 (by channel, ``gsi5pk``): ``CHANNEL#{channel}``, or ``WS#{ws}#CHANNEL#…``."""
    return channel_pk(scope, channel) if scope is not None else f'CHANNEL#{channel}'


def review_date_partition(scope: WorkspaceScope | None, day: str) -> str:
    """gsi6 (by review date, ``gsi6pk``, 8.00.00): ``RDATE#{yyyy-mm-dd}``, or ``WS#{ws}#RDATE#…``: the day the
    customer wrote the review (shared/review_date_index.py ``review_day``)."""
    return review_date_pk(scope, day) if scope is not None else f'RDATE#{day}'
