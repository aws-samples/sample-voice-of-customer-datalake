"""The re-enrich pass's lease (8.00.00, G177; pending.py): one pass at a time.

One row in the deployment's registry partition, ``ENRICH_PENDING`` / ``LEASE`` (``token``, ``until``), never a
registry row (those are ``FEEDBACK#…``). The schedule's invocation claims it when none holds it or it lapsed, each
hand-over renews it with the pass's token, the pass's end deletes it (a DeleteItem held to the registry's partitions,
as the rows'); a pass that stopped unseen lets it lapse after ``LEASE_FOR``.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.enrichment_pending import REGISTRY_PARTITION
from shared.leases import LEASE_SK

#: How long a lease holds without a renewal (more than one invocation, 15 minutes).
LEASE_FOR: Final = timedelta(minutes=20)
_LEASE_KEY: Final = {'pk': REGISTRY_PARTITION, 'sk': LEASE_SK}
_LEASE_NAMES: Final = {'#token': 'token', '#until': 'until'}


def claim_lease(aggregates: Any, token: str, now: datetime, *, renew: bool) -> bool:
    """Hold the pass's lease until ``now + LEASE_FOR``: a new pass only when none holds it (or it lapsed), a hand-over
    only while its own token does. False when another pass holds it."""
    values: dict[str, str] = {':token': token, ':until': (now + LEASE_FOR).isoformat()}
    if renew:
        condition = '#token = :token'
    else:
        condition = 'attribute_not_exists(#token) OR #until < :now'
        values[':now'] = now.isoformat()
    try:
        aggregates.update_item(Key=dict(_LEASE_KEY), UpdateExpression='SET #token = :token, #until = :until',
                               ConditionExpression=condition, ExpressionAttributeNames=dict(_LEASE_NAMES),
                               ExpressionAttributeValues=values)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def release_lease(aggregates: Any, token: str) -> None:
    """Delete the lease row while ``token`` holds it (a lapsed one another pass took is left), so an idle registry
    partition holds no row at all (the migration into default refuses while it holds one)."""
    try:
        aggregates.delete_item(Key=dict(_LEASE_KEY), ConditionExpression='#token = :token',
                               ExpressionAttributeNames={'#token': 'token'}, ExpressionAttributeValues={':token': token})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
