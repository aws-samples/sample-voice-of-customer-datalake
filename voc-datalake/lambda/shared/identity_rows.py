"""Who an address belonged to, kept for erasure (8.00.00, G64; TENETS.md D5; docs/source-policies.md "Who an erasure
by email finds").

An erasure by email reaches the rows keyed by a signed-in person's Cognito ``sub`` or username (their ballots, the
agents' memory, their own conversations and memories, the people fields) by resolving the address in the user pool
(jobs/retention/directory.py). Once the account is deleted, the address resolves to no one, and those rows stayed. So
the users API remembers, for each account it creates or deletes, which ``sub`` and username the address named: one row
per account in voc-aggregates, ``IDENTITY#{sha256 of the lower-cased, trimmed address}`` / ``{sub}`` with ``sub``,
``username`` and ``at`` (no ``ttl``; the address itself never stored), written before the account is deleted
(api/users_handler.py, shared/erasure_accounts.py). The erasure takes every remembered account of the address beside the
pool's own answer, and deletes the address's rows once its accounts phase has run (jobs/retention/accounts.py).

Since 8.00.00 no person can change their own address (both clients write the name only, lib/stacks/core-auth.ts
``selfWritableAttributes``), and the accounts there at the upgrade are remembered once by
scripts/retention/remember_identities.py. Not remembered: an account created and deleted in the Cognito console, or
whose email an operator changed there, before that script ran (erase by the current address).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared.digests import sha256_hex
from shared.timestamps import now_iso

__all__ = ['ACCOUNTS_EVENT_KEY', 'IDENTITY_PREFIX', 'MAX_REMEMBERED', 'forget', 'identity_partition', 'remember', 'remembered']

IDENTITY_PREFIX: Final = 'IDENTITY#'
#: The one key of voc-retention's request to the users API to delete an erased person's accounts (jobs/retention/
#: accounts.py sends it, shared/erasure_accounts.py answers it), kept here so the worker imports nothing of the latter.
ACCOUNTS_EVENT_KEY: Final = 'voc_erasure_accounts'
#: At most this many accounts are read for one address (one Query page): one address has had a handful at most.
MAX_REMEMBERED: Final = 50


def identity_partition(address: str) -> str:
    """``IDENTITY#{sha256 of the address, trimmed and lower-cased}``."""
    return f'{IDENTITY_PREFIX}{sha256_hex(address.strip().lower())}'


def remember(aggregates: Any, address: str, sub: str, username: str) -> None:
    """Keep (or refresh) the row of the account ``sub`` the address named: an unconditioned put, idempotent."""
    if not address.strip() or not sub:
        return
    aggregates.put_item(Item={'pk': identity_partition(address), 'sk': sub, 'sub': sub, 'username': username,
                              'at': now_iso()})


def remembered(aggregates: Any, address: str) -> list[dict[str, str]]:
    """The accounts the address named, ``[{sub, username}]`` (strongly consistent, at most ``MAX_REMEMBERED``)."""
    page = aggregates.query(KeyConditionExpression=Key('pk').eq(identity_partition(address)), ConsistentRead=True,
                            Limit=MAX_REMEMBERED)
    return [{'sub': str(row['sub']), 'username': str(row.get('username') or '')}
            for row in page.get('Items', []) if _readable(row)]


def _readable(row: Mapping[str, Any]) -> bool:
    return isinstance(row.get('sub'), str) and bool(row['sub']) and isinstance(row.get('username', ''), str)


def forget(aggregates: Any, address: str, subs: list[str]) -> int:
    """Delete the address's rows of ``subs`` (voc-retention, once the erasure's accounts phase ran: nothing of the
    address is kept past its erasure); how many it named."""
    for sub in subs:
        aggregates.delete_item(Key={'pk': identity_partition(address), 'sk': sub})
    return len(subs)
