"""Short leases around a check and the write it decides (8.00.00, G157): one holder at a time per name.

Some refusals read before they write, so two requests at once could both pass them: the last enabled administrator
or platform admin demoted, disabled, deleted or revoked by two administrators at the same moment (users_handler.py,
the rules in shared/user_admin_guard.py), and two saves of the deployment's shared plugin secret, each replacing the
whole secret with what it read (shared/workspace_plugin_store.py ``SharedSecretStore``). Each takes the lease of its
name first, so the second request answers 409 ("try again") instead of acting on a check the first is about to make
untrue.

One row per name in voc-aggregates, ``LEASE#<name>`` / ``LEASE`` (a deployment-scope key: no workspace has one), never
deleted: taken with one conditional PutItem (no row, a released one, or one past its ``expires_epoch``), naming its
holder (a random token) and its expiry; released with a PutItem conditioned on that holder, which leaves the row
released (``expires_epoch`` 0). A holder that dies leaves its lease to expire after ``LEASE_SECONDS``, longer than any
API Lambda's timeout, so a lease is never taken over while its holder may still be writing. The row holds no person's
data: the holder is a random token, the times epoch seconds.
"""
from __future__ import annotations

import secrets
import time
from collections.abc import Callable
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.aws import is_conditional_check_failure
from shared.exceptions import ConflictError
from shared.logging import logger

__all__ = ['LEASE_PK_PREFIX', 'LEASE_SECONDS', 'lease_key', 'release', 'take']

#: The partition of a lease: ``LEASE#<name>`` (scripts/workspaces/migration_families.py places it: kept, never moved).
LEASE_PK_PREFIX: Final = 'LEASE#'
LEASE_SK: Final = 'LEASE'
#: How long a lease lasts when its holder never releases it: past every API Lambda's timeout (30 s, the scrapers API's
#: 120 s), so only a dead holder's lease is ever taken over.
LEASE_SECONDS: Final = 180
_HOLDER: Final = 'holder'
_EXPIRES: Final = 'expires_epoch'


def lease_key(name: str) -> dict[str, str]:
    """The lease row of ``name`` (a fixed name from the code, never a caller's text)."""
    if not name or '#' in name:
        raise ValueError('a lease name is a plain word')
    return {'pk': f'{LEASE_PK_PREFIX}{name}', 'sk': LEASE_SK}


def take(table: Any, name: str, *, busy: str, clock: Callable[[], float] = time.time) -> str:
    """Take the lease of ``name`` and answer its holder token (for ``release``); ``ConflictError(busy)`` (409) while
    another holder has it. Any other AWS error raises as boto3 raised it (the caller answers its own 500)."""
    now = int(clock())
    holder = secrets.token_hex(16)
    try:
        table.put_item(
            Item={**lease_key(name), _HOLDER: holder, _EXPIRES: now + LEASE_SECONDS, 'taken_epoch': now},
            ConditionExpression='attribute_not_exists(pk) OR #expires < :now',
            ExpressionAttributeNames={'#expires': _EXPIRES},
            ExpressionAttributeValues={':now': now})
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise ConflictError(busy) from error
        raise
    return holder


def release(table: Any, name: str, holder: str, *, clock: Callable[[], float] = time.time) -> None:
    """Give the lease of ``name`` back, only while ``holder`` still holds it (a holder whose lease expired and was
    taken over never touches its successor's). Best effort: a release that fails is logged, and the lease expires on
    its own after ``LEASE_SECONDS``."""
    now = int(clock())
    try:
        table.put_item(
            Item={**lease_key(name), _HOLDER: '', _EXPIRES: 0, 'released_epoch': now},
            ConditionExpression='#holder = :me',
            ExpressionAttributeNames={'#holder': _HOLDER},
            ExpressionAttributeValues={':me': holder})
    except (ClientError, BotoCoreError) as error:
        # (a refused condition: the lease expired and another holder has it now, which is theirs to release)
        if not is_conditional_check_failure(error):
            logger.warning('A lease was not released; it expires on its own', extra={'lease': name})
