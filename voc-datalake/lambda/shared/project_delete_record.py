"""A deployment project's delete record: whether a finished delete has its ``AUDIT#delete`` row, and the one late row
written when it has none (7.199.00; shared since the audit backfill, scripts/projects/backfill_project_delete_audit.py).

Since 7.199.00 a project's delete writes its row once, at the decision, under the deterministic key ``project#{id}``.
A delete finished before then wrote its row last and best effort, under ``{iso}#{uuid}``, at the end of the run that
finished it (whose start is the META's ``deleted_at``), or not at all. So a finished delete's row is looked for by its
key, then in a window of timestamped keys around that time; a missing one is written late, with the delete's own time
(``deleted_at``, in UTC, or ``unknown``), ``recorded_at`` the writing, and a reason saying who wrote it and why.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key

from shared.delete_audit import AUDIT_PK, record_delete_once
from shared.dynamo_paging import iter_query
from shared.logging import logger
from shared.timestamps import now_iso, parse_iso

__all__ = ['UNKNOWN_DELETE_TIME', 'finish_time', 'record_missing_project_delete']

#: Before 7.199.00 a project's row was written at the end of the run that finished its delete, whose start is the
#: META's ``deleted_at``: its ``{iso}#{uuid}`` key falls in this window around that time (a Lambda run is at most 15
#: minutes; the slack before it covers another run's clock).
_OLDER_ROW_SLACK, _OLDER_ROW_WINDOW = timedelta(minutes=5), timedelta(hours=1)
#: Every ``{iso}#{uuid}`` key (a year's digits), none of the deterministic ``{kind}#{id}`` ones (letters sort after).
_EVERY_TIMESTAMPED_KEY: Final = ('0', ':')
#: A late row's ``deleted_at`` when its META has no usable time (never written so): said, not guessed.
UNKNOWN_DELETE_TIME: Final = 'unknown'


def finish_time(meta: Mapping[str, Any], field: str = 'deleted_at') -> datetime | None:
    """The META's ``field`` (``deleted_at``, or the delete's start) in UTC (the keys' zone), or None when it is no
    usable time."""
    at = parse_iso(meta.get(field))
    if at is None:
        return None
    try:
        at = at.astimezone(UTC)
    except OverflowError:
        return None
    # A time at either end of the calendar has no window around it.
    earliest = datetime.min.replace(tzinfo=UTC) + _OLDER_ROW_SLACK
    latest = datetime.max.replace(tzinfo=UTC) - _OLDER_ROW_WINDOW
    return at if earliest <= at <= latest else None


def _older_row_keys(finished: datetime) -> tuple[str, str]:
    """The ``sk`` range an older delete's row falls in, around its delete's finish (UTC). A row written by a retry of
    an already finished delete before 7.198.00 (its own run's time, maybe days later) falls outside it: that delete
    gets one more row, labelled late, never none."""
    return now_iso(finished - _OLDER_ROW_SLACK), now_iso(finished + _OLDER_ROW_WINDOW)


def project_delete_recorded(table: Any, project_id: str, meta: Mapping[str, Any]) -> bool:
    """Whether the finished delete of the deployment's project (its tombstoned ``meta``) has its ``AUDIT#delete`` row:
    the deterministic one (``project#{id}``) by key, else an older delete's (``{iso}#{uuid}``) by a query of the audit
    partition bounded around the delete's finish (timestamped keys only, never the deterministic ones, which sort
    after every time), filtered to the project's own kind and id in the deployment. A META with no usable time
    (never written so) is looked up in every timestamped key, logged."""
    if table.get_item(Key={'pk': AUDIT_PK, 'sk': f'project#{project_id}'}, ConsistentRead=True).get('Item'):
        return True
    finished = finish_time(meta)
    if finished is None:
        logger.warning('A finished project delete has no deleted_at time: every older audit row is read',
                       extra={'project_id': project_id})
    older = iter_query(table, {
        'KeyConditionExpression': Key('pk').eq(AUDIT_PK)
        & Key('sk').between(*(_older_row_keys(finished) if finished else _EVERY_TIMESTAMPED_KEY)),
        'ConsistentRead': True,
        'FilterExpression': Attr('kind').eq('project') & Attr('target.project_id').eq(project_id)
        & Attr('target.workspace').not_exists()})
    return next(iter(older), None) is not None


def record_missing_project_delete(table: Any, project_id: str, meta: Mapping[str, Any], *,
                                  actor: Mapping[str, str] | None, reason: str) -> bool:
    """The finished delete's one missing ``AUDIT#delete`` row (``reason`` says it is late and why), with the delete's
    own ``deleted_at`` (``unknown`` without a usable one) and ``recorded_at`` now; nothing when the row is there, a
    concurrent writer's included (the key is deterministic, put only if absent). True when this call wrote it."""
    if project_delete_recorded(table, project_id, meta):
        return False
    finished = finish_time(meta)
    return record_delete_once(table, kind='project', record_id=project_id, target={'project_id': project_id},
                              actor=actor, reason=reason,
                              deleted_at=now_iso(finished) if finished else UNKNOWN_DELETE_TIME)
