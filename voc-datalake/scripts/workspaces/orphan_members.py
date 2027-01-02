"""Remove the workspace memberships of users whose Cognito account is gone (docs/multi-workspace.md, "Invites").

Since 6.11.00 deleting a user (``DELETE /users/{username}``) removes their memberships before the account goes. A
user deleted before then, or straight in the Cognito console, left their rows: ``WS#{ws}`` / ``MEMBER#{sub}`` and
``USER#{sub}`` / ``WS#{ws}`` in voc-workspaces. This script, for one deployment:

1. reads every membership row's key (one keys-only, paged Scan of voc-workspaces, filtered to those two row kinds:
   the control plane's own table, read once per run);
2. asks the user pool, per sub, whether its account is still there (``ListUsers`` filtered on the sub, one call
   each; a sub that cannot be a Cognito sub is reported and never touched);
3. with ``--apply``, removes each orphan's memberships through the users API's own writer
   (shared/workspace_members.py ``plan_user_removal`` then ``remove_user_memberships``): per workspace a
   ``member_removed`` audit row first (``via: user_deleted``, actor ``script:orphan-members``, with a platform admin's
   standing, so a workspace whose last admin was the orphan is left without one, ``left_without_admin``, for a
   platform admin to name one), then one transaction deleting the two rows.

It removes nothing else: no account, no conversation, no customer data. When no member has an account in the pool
(the wrong ``--user-pool-id``, a pool of another deployment) it stops with exit 2 and writes nothing: every
membership would read as an orphan. DRY RUN BY DEFAULT: it prints each orphan sub and its workspaces, and a summary.
Idempotent: a second run finds nothing.

Usage (from voc-datalake/):
    .venv/bin/python scripts/workspaces/orphan_members.py --table b-voc-workspaces-<account>-<region> \
        --user-pool-id <the deployment's user pool id> [--region <region>] [--apply]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # script_paths, beside this script

# `lambda/`, so the keys and the writer are the ones the workspaces and users APIs use.
import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
from shared.exceptions import ConflictError, NotFoundError
from shared.workspace import is_workspace_id
from shared.workspace_members import (
    MEMBER_PREFIX,
    account_by_sub,
    member_sub,
    plan_user_removal,
    remove_user_memberships,
)

ACTOR = 'script:orphan-members'
#: The two row kinds a membership is (shared/workspace_members.py, "The rows"), read by key alone.
_MEMBERSHIP_ROWS: Mapping[str, Any] = {
    'ProjectionExpression': '#pk, #sk',
    'FilterExpression': 'begins_with(#sk, :member) OR (begins_with(#pk, :user) AND begins_with(#sk, :ws))',
    'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
    'ExpressionAttributeValues': {':member': MEMBER_PREFIX, ':user': 'USER#', ':ws': 'WS#'},
}


def _scan_keys(table: Any) -> Iterator[tuple[str, str]]:
    """Each membership row's ``(pk, sk)``, every page of a keys-only Scan."""
    request: dict[str, Any] = dict(_MEMBERSHIP_ROWS)
    while True:
        response = table.scan(**request)
        for item in response.get('Items', []):
            pk, sk = item.get('pk'), item.get('sk')
            if isinstance(pk, str) and isinstance(sk, str):
                yield pk, sk
        cursor = response.get('LastEvaluatedKey')
        if not cursor:
            return
        request['ExclusiveStartKey'] = cursor


def memberships_by_sub(table: Any) -> dict[str, set[str]]:
    """Every sub that holds a membership row, with the workspace ids its rows name (``MEMBER#`` and ``USER#``)."""
    found: dict[str, set[str]] = {}
    for pk, sk in _scan_keys(table):
        if sk.startswith(MEMBER_PREFIX) and pk.startswith('WS#'):
            sub, ws = sk.removeprefix(MEMBER_PREFIX), pk.removeprefix('WS#')
        elif pk.startswith('USER#') and sk.startswith('WS#'):
            sub, ws = pk.removeprefix('USER#'), sk.removeprefix('WS#')
        else:
            continue
        if is_workspace_id(ws):
            found.setdefault(sub, set()).add(ws)
    return found


def _is_sub(value: str) -> bool:
    try:
        member_sub(value)
    except NotFoundError:
        return False
    return True


def find_orphans(found: Mapping[str, set[str]], cognito: Any,
                 user_pool_id: str) -> tuple[dict[str, set[str]], int, int]:
    """The subs of ``found`` with no account in the pool, how many have one, and how many cannot be a sub."""
    orphans: dict[str, set[str]] = {}
    with_account = malformed = 0
    for sub in sorted(found):
        if not _is_sub(sub):
            malformed += 1
        elif account_by_sub(cognito, user_pool_id, sub) is None:
            orphans[sub] = found[sub]
        else:
            with_account += 1
    return orphans, with_account, malformed


def remove_orphan(table: Any, sub: str, workspaces: set[str]) -> int:
    """Remove ``sub``'s memberships (audited, the users API's writer); the number removed."""
    removal = plan_user_removal(table, sub, caller_is_platform_admin=lambda: True, also_in=workspaces)
    return remove_user_memberships(table, removal, ACTOR)


def main(argv: Sequence[str] | None = None, *, cognito: Any = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n')[0])
    parser.add_argument('--table', required=True, help='the voc-workspaces table name')
    parser.add_argument('--user-pool-id', required=True, help="the deployment's Cognito user pool id")
    parser.add_argument('--region', default=None)
    parser.add_argument('--apply', action='store_true', help='write (default: a dry run)')
    args = parser.parse_args(argv)

    import boto3

    table = boto3.resource('dynamodb', region_name=args.region).Table(args.table)
    pool = cognito if cognito is not None else boto3.client('cognito-idp', region_name=args.region)
    found = memberships_by_sub(table)
    orphans, with_account, malformed = find_orphans(found, pool, args.user_pool_id)
    if malformed:
        print(f'{malformed} membership sub(s) cannot be a Cognito sub: left as they are')
    if orphans and not with_account:
        print("No member has an account in this user pool: is it the deployment's? Nothing removed.")
        return 2
    removed = changed = 0
    for sub, workspaces in orphans.items():
        print(f'{"remove" if args.apply else "would remove"} {sub} from {len(workspaces)} workspace(s): '
              f'{", ".join(sorted(workspaces))}')
        if not args.apply:
            continue
        try:
            removed += remove_orphan(table, sub, workspaces)
        except ConflictError as exc:
            changed += 1
            print(f'  skipped: {exc}')
    outcome = (f'{removed} membership(s) removed, {changed} changed meanwhile (run again)' if args.apply
               else 'dry run (--apply removes them)')
    print(f'{len(found)} member(s), {len(orphans)} without an account: {outcome}')
    return 1 if changed else 0


if __name__ == '__main__':
    raise SystemExit(main())
