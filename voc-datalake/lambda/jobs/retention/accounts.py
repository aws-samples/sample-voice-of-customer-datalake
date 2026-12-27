"""voc-retention: an erasure by email deletes the person's accounts, through the users API (8.00.00, G120 and G79;
TENETS.md D5; docs/source-policies.md "The person's accounts").

The deployment's erasure by email without a source ends its people phases with ``accounts``: after every phase that
resolves the address to the person's account (their ballots, the agents' memory, their own conversations and memories,
the people fields: directory.py), so those find the account first, and before the exports. A workspace's own erasure
never runs it: an account is the deployment's (TENETS.md D8), and deleting it is the deployment's admins' erasure.

The phase never deletes an account itself: it records the job's intent first (``AUDIT#tombstone#accounts`` /
``{job}``, the job and its legal basis, never the person), then invokes ``voc-users-api`` by name
(``USERS_FUNCTION``, one synchronous call) with the job's id and the address (shared/erasure_accounts.py), which checks
that this running job stands behind the request and deletes the app pool's account under ``DELETE /users``' own rules
(never the last administrator, the last platform admin or a workspace's last admin) and the board pool's account. Then
the address's remembered accounts (shared/identity_rows.py) are forgotten: the erasure has reached what they named.

Counted on the job: ``accounts_deleted`` (both pools) and ``accounts_refused`` (an app account the users API's rules kept:
an admin deletes it from Administration -> Users once the rule no longer holds, or runs the erasure again). A users
API answer that is not ``done`` fails the job (it is run again).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.copies import tombstone_record
from jobs.retention.runs import email_without_source
from shared import identity_rows
from shared.aws import is_conditional_check_failure
from shared.retention import ACCOUNTS_DELETED_COUNTER, ACCOUNTS_REFUSED_COUNTER
from shared.timestamps import now_iso

__all__ = ['AccountsRefused', 'applies', 'erase_accounts', 'invoke_users']

#: The tombstones' source and partition (``AUDIT#tombstone#accounts``).
SOURCE: Final = 'accounts'

#: One synchronous invoke: ``(function name, payload) -> the function's answer``.
Invoke = Callable[[str, dict[str, Any]], Mapping[str, Any]]


class AccountsRefused(RuntimeError):
    """The users API did not take the request (no running job stood behind it, or it failed): the job fails."""


def applies(run: Mapping[str, Any], users_function: str) -> bool:
    """The deployment's erasure by email without a source, with the users API named."""
    return bool(users_function) and email_without_source(run) and workspaces.named(run) is None


def erase_accounts(run: dict[str, Any], aggregates: Any, value: str, users_function: str, invoke: Invoke) -> None:
    """The job's record, the users API's delete of the address's accounts, the counts, then the address's remembered
    accounts forgotten (the module docstring)."""
    _record(run, aggregates)
    answer = invoke(users_function, {identity_rows.ACCOUNTS_EVENT_KEY: {'job_id': run.get('job_id'), 'value': value}})
    if answer.get('status') != 'done':
        raise AccountsRefused('The users API did not delete the erased person\'s accounts')
    workspaces.count(run, ACCOUNTS_DELETED_COUNTER, _count(answer.get('app_deleted')) + _count(answer.get('board_deleted')))
    workspaces.count(run, ACCOUNTS_REFUSED_COUNTER, _count(answer.get('app_refused')))
    identity_rows.forget(aggregates, value, [row['sub'] for row in identity_rows.remembered(aggregates, value)])


def _count(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def _record(run: Mapping[str, Any], aggregates: Any) -> None:
    """The job's record, put only if new (a rerun of the phase keeps the first)."""
    job = run.get('job_id') or run['run_id']
    item = tombstone_record(run, SOURCE, str(job), SOURCE, now_iso(), action='erasing')
    try:
        aggregates.put_item(Item={**item, 'kind': 'accounts'}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def invoke_users(client: Any) -> Invoke:
    """A synchronous invoke through ``client`` (the Lambda client): the answer's JSON object; a function error raises."""
    def call(function: str, payload: dict[str, Any]) -> Mapping[str, Any]:
        response = client.invoke(FunctionName=function, InvocationType='RequestResponse',
                                 Payload=json.dumps(payload).encode('utf-8'))
        body = json.loads(response['Payload'].read() or b'{}')
        if response.get('FunctionError') or not isinstance(body, dict):
            raise AccountsRefused('The users API failed on the erased person\'s accounts')
        return body
    return call
