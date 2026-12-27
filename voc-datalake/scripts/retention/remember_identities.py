#!/usr/bin/env python3
"""Remember which account each address of the app user pool names (8.01.00, G64; docs/source-policies.md "Who an
erasure by email finds").

An erasure by email reaches the rows keyed by a person's Cognito ``sub`` or username (their ballots, the agents'
memory, their own conversations and memories, the people fields) through the address, which the user pool resolves
while the account is there. Since 8.01.00 the users API remembers the account each address names when it creates one
and before it deletes one (lambda/shared/identity_rows.py: ``IDENTITY#{sha256 of the address}`` / ``{sub}`` in
voc-aggregates, no address stored), so a later erasure by that address still finds a deleted account's rows. An
account made before 8.01.00 is remembered only when the users API deletes it; one deleted in the Cognito console is
never. This script remembers every account the pool holds now, once, after the upgrade:

1. pages the pool's accounts (``ListUsers``, 60 a page: the address, the sub and the username, nothing else);
2. with ``--apply``, puts each account's row (``identity_rows.remember``: idempotent, a second run refreshes ``at``).

An account with no address or no sub is skipped and counted. It deletes nothing and changes no account. DRY RUN BY
DEFAULT: it counts what it would remember.

Usage (from voc-datalake/):
    .venv/bin/python scripts/retention/remember_identities.py --user-pool-id <the app pool id> \
        [--aggregates-table <voc-aggregates>] [--stack VocCoreStack] [--region <region>] [--apply]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # operator_common, which puts lambda/ on the path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from operator_common import stack_output
from shared import identity_rows

#: The core stack's output naming voc-aggregates (core-stack.ts).
TABLE_OUTPUT: Final = 'AggregatesTableName'
#: ListUsers' page size (its maximum).
PAGE: Final = 60


@dataclass
class Tally:
    accounts: int = 0
    remembered: int = 0
    skipped: int = 0


def accounts(cognito: Any, user_pool_id: str) -> Iterator[tuple[str, str, str]]:
    """Each account's ``(address, sub, username)``, every page; '' for one it lacks."""
    request: dict[str, Any] = {'UserPoolId': user_pool_id, 'Limit': PAGE, 'AttributesToGet': ['email', 'sub']}
    while True:
        page = cognito.list_users(**request)
        for user in page.get('Users', []):
            values = _attributes(user.get('Attributes', []))
            yield values.get('email', ''), values.get('sub', ''), str(user.get('Username') or '')
        token = page.get('PaginationToken')
        if not token:
            return
        request['PaginationToken'] = token


def _attributes(raw: object) -> dict[str, str]:
    if not isinstance(raw, list):
        return {}
    return {str(entry['Name']): str(entry.get('Value') or '') for entry in raw
            if isinstance(entry, Mapping) and isinstance(entry.get('Name'), str)}


def remember_all(cognito: Any, user_pool_id: str, aggregates: Any, *, apply: bool) -> Tally:
    """Count (and with ``apply`` remember) every account of the pool."""
    tally = Tally()
    for address, sub, username in accounts(cognito, user_pool_id):
        tally.accounts += 1
        if not address.strip() or not sub:
            tally.skipped += 1
            continue
        if apply:
            identity_rows.remember(aggregates, address, sub, username)
        tally.remembered += 1
    return tally


def main(argv: Sequence[str] | None = None, *, cognito: Any = None, aggregates: Any = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('--user-pool-id', required=True, help="the deployment's app user pool id")
    parser.add_argument('--aggregates-table', help='the voc-aggregates table (else the stack output)')
    parser.add_argument('--stack', default='VocCoreStack', help=f'the core stack, whose {TABLE_OUTPUT} names the table')
    parser.add_argument('--region', default=None)
    parser.add_argument('--apply', action='store_true', help='write the rows (default: a dry run)')
    args = parser.parse_args(argv)

    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=args.region)
    pool = cognito if cognito is not None else session.client('cognito-idp')
    if aggregates is None:
        name = args.aggregates_table or stack_output(
            session.client('cloudformation'), args.stack, TABLE_OUTPUT, 'pass --aggregates-table')
        aggregates = session.resource('dynamodb').Table(name)
    tally = remember_all(pool, args.user_pool_id, aggregates, apply=args.apply)
    verb = 'remembered' if args.apply else 'would remember (--apply writes them)'
    print(f'{tally.accounts} account(s): {tally.remembered} {verb}, {tally.skipped} with no address or sub skipped')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
