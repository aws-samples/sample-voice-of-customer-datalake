"""List, and with ``--apply`` close the way in of, the board-pool accounts confirmed before the deployment took
5.45.00 (8.00.00; docs/feature-requests.md, "No auto-confirm").

Before 5.45.00 the board pool's PreSignUp trigger confirmed any admitted address itself, so an account could be
made for an address its maker did not own. Its maker may still hold two ways in: a session from then (a refresh
token, 30 days), and, for an account made by calling Cognito's SignUp directly, a password of their own (the pool
allows a password first factor; the SPA's own sign-ins set a random password from an emailed code and never keep
it). Since 5.45.00 an account is confirmed only by the code Cognito emails to the address, and the SPA signs a
person in only by a code emailed to the address (an Email OTP with ``-c emailFrom``, which also marks the address
verified; else a password-reset code). This script, once per deployment, for the accounts confirmed before
``--before`` (the day the deployment first ran 5.45.00 or later; Cognito records no other trace of how an account
was confirmed):

1. lists each such account by its Cognito username (a generated id: never the address);
2. with ``--apply``, for each: replaces its password with a random one nobody is given (``AdminSetUserPassword``,
   permanent, so the account stays CONFIRMED), then signs it out of every device (``AdminUserGlobalSignOut``: its
   refresh tokens are revoked, its ID and access tokens end within the hour). Its next sign-in is then the emailed
   code, which only the mailbox's owner receives;
3. writes the record of the run (``--record``, JSON: when, the pool, the cutoff, each username and its outcome).

It never resets an account to unconfirmed, never changes an attribute and never deletes one: an owner keeps
signing in with the next code as before, and their supports and requests stay (customer data, D1). The password is
never printed, recorded or kept. Why no verification email instead (8.00.00's first proposal): Cognito's
verify-attribute flow (``GetUserAttributeVerificationCode``) needs the person's own access token, and the admin
route to it (clearing ``email_verified``) would stop the code pool's password-reset sign-in, which Cognito sends
only to a verified address: a lockout. DRY RUN BY DEFAULT. Running it again does the same again (harmless).
CloudTrail records each call too.

Usage (from voc-datalake/; the operator's credentials need ``cognito-idp:ListUsers``,
``cognito-idp:AdminSetUserPassword`` and ``cognito-idp:AdminUserGlobalSignOut`` on the board pool, and
``cloudformation:DescribeStacks`` without ``--user-pool-id``):
    .venv/bin/python scripts/ops/board_legacy_accounts.py --before 2026-10-29 [--stack VocCoreStack] [--region R]
    .venv/bin/python scripts/ops/board_legacy_accounts.py --before 2026-10-29 --apply --record run.json
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from botocore.exceptions import ClientError

# `scripts/`, for `operator_common`.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from operator_common import stack_output

#: The core stack's output naming the board pool (lib/stacks/core-stack.ts).
POOL_OUTPUT: Final = 'BoardUserPoolId'
#: Only an account in this status could have been confirmed by the trigger (an admin's new one is FORCE_CHANGE_PASSWORD,
#: a sign-up waiting for its code UNCONFIRMED).
CONFIRMED: Final = 'CONFIRMED'
#: ListUsers' page size limit.
PAGE: Final = 60
#: The board pool's password policy (lib/stacks/core-board-auth.ts): at least 16 characters with a lower-case and an
#: upper-case letter, a digit and a symbol. The random part alone is far longer; the suffix holds every class.
REQUIRED_CHAR_CLASSES: Final = 'aA1!'


@dataclass(frozen=True)
class Account:
    username: str
    created: str
    outcome: str = 'listed'


@dataclass
class Report:
    scanned: int = 0
    accounts: list[Account] = field(default_factory=list)
    failed: int = 0


def cutoff(day: str) -> datetime:
    """``--before`` as the start of that day in UTC; exits on anything but ``YYYY-MM-DD``."""
    try:
        return datetime.strptime(day, '%Y-%m-%d').replace(tzinfo=UTC)
    except ValueError:
        raise SystemExit(f'--before must be a day as YYYY-MM-DD, not {day!r}') from None


def pool_users(client: Any, pool_id: str) -> Iterator[dict[str, Any]]:
    """Every user of the pool, page by page (only the fields ListUsers returns without attributes)."""
    token: str | None = None
    while True:
        page = client.list_users(UserPoolId=pool_id, Limit=PAGE, AttributesToGet=[],
                                 **({'PaginationToken': token} if token else {}))
        yield from page.get('Users', [])
        token = page.get('PaginationToken')
        if not token:
            return


def _created(user: dict[str, Any]) -> datetime | None:
    created = user.get('UserCreateDate')
    if not isinstance(created, datetime):
        return None
    return created if created.tzinfo is not None else created.replace(tzinfo=UTC)


def legacy_accounts(users: Iterator[dict[str, Any]], before: datetime, report: Report) -> list[Account]:
    """The confirmed accounts created before *before*, oldest first; counts every user it read."""
    found: list[tuple[datetime, str]] = []
    for user in users:
        report.scanned += 1
        created = _created(user)
        if user.get('UserStatus') == CONFIRMED and created is not None and created < before:
            found.append((created, str(user['Username'])))
    return [Account(username, created.isoformat()) for created, username in sorted(found)]


def unknown_password() -> str:
    """A password nobody is given: 43 random URL-safe characters, then one of each class the pool requires."""
    return secrets.token_urlsafe(32) + REQUIRED_CHAR_CLASSES


def sign_out(client: Any, pool_id: str, account: Account) -> Account:
    """One account's password replaced by one nobody knows, then signed out of every device; its outcome, never
    raising for one account's refusal."""
    try:
        client.admin_set_user_password(UserPoolId=pool_id, Username=account.username, Password=unknown_password(),
                                       Permanent=True)
        client.admin_user_global_sign_out(UserPoolId=pool_id, Username=account.username)
    except ClientError as error:
        code = str(error.response.get('Error', {}).get('Code', 'unknown'))
        outcome = 'gone' if code == 'UserNotFoundException' else f'failed: {code}'
        return Account(account.username, account.created, outcome)
    return Account(account.username, account.created, 'signed_out')


def run(client: Any, pool_id: str, before: datetime, *, apply: bool,
        out: Callable[[str], None] = print) -> Report:
    """List the legacy accounts, and with ``apply`` sign each out (see the module docstring)."""
    report = Report()
    listed = legacy_accounts(pool_users(client, pool_id), before, report)
    for account in listed:
        out(f'legacy account: {account.username} (created {account.created})')
    report.accounts = [sign_out(client, pool_id, account) for account in listed] if apply else listed
    report.failed = sum(account.outcome.startswith('failed') for account in report.accounts)
    return report


def record(report: Report, pool_id: str, before: datetime, path: Path, now: datetime | None = None) -> None:
    """The run's record: when, the pool, the cutoff and each account's username and outcome (no address)."""
    payload = {
        'run_at': (now or datetime.now(UTC)).isoformat(),
        'user_pool_id': pool_id,
        'before': before.isoformat(),
        'scanned': report.scanned,
        'accounts': [asdict(account) for account in report.accounts],
    }
    path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')


def summary(report: Report, apply: bool) -> str:
    """One line for the end of the run."""
    if not apply:
        return f'{report.scanned} accounts read: {len(report.accounts)} legacy (dry run; --apply signs them out)'
    signed = sum(account.outcome == 'signed_out' for account in report.accounts)
    return (f'{report.scanned} accounts read: {len(report.accounts)} legacy, {signed} signed out, '
            f'{report.failed} failed')


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """The command line: a dry run unless ``--apply``."""
    parser = argparse.ArgumentParser(description='List the board accounts confirmed before 5.45.00, and close their way in.')
    parser.add_argument('--before', required=True,
                        help='YYYY-MM-DD: the day this deployment first ran 5.45.00 or later')
    parser.add_argument('--apply', action='store_true',
                        help='void its password and sign it out everywhere (default: dry run)')
    parser.add_argument('--record', type=Path, help='where --apply writes the JSON record '
                        '(default: board-legacy-accounts-<UTC time>.json here)')
    parser.add_argument('--user-pool-id', help=f'the board pool (default: the stack output {POOL_OUTPUT})')
    parser.add_argument('--stack', default='VocCoreStack', help='core stack holding that output')
    parser.add_argument('--region', help='AWS region (default: the configured one)')
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Resolve the pool, run once, record an applied run, print the summary."""
    options = parse_args(argv)
    before = cutoff(options.before)
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    aws = boto3.session.Session(region_name=options.region)
    pool_id = options.user_pool_id or stack_output(aws.client('cloudformation'), options.stack, POOL_OUTPUT,
                                                   'pass --user-pool-id')
    report = run(aws.client('cognito-idp'), pool_id, before, apply=options.apply)
    if options.apply:
        path = options.record or Path(f"board-legacy-accounts-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json")
        record(report, pool_id, before, path)
        print(f'record: {path}')
    print(summary(report, options.apply))
    return 1 if report.failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
