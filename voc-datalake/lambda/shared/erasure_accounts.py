"""The erased person's accounts, deleted by the users API for an erasure job (8.01.00, G120 and G79; TENETS.md D5;
docs/source-policies.md "The person's accounts").

voc-retention's ``accounts`` phase (jobs/retention/accounts.py) invokes ``voc-users-api`` by name with
``{EVENT_KEY: {job_id, value}}``; the handler's first line routes the event here (api/users_handler.py), so the
person's accounts are deleted by the one function that deletes accounts, under its own rules (shared/user_admin_guard.py),
never by the erasure's role. The event carries no right of its own: it is honoured only for a running erasure job of
the deployment (``JOB#erasure`` / ``{job_id}``: ``status`` running, ``field`` email, no source, no workspace) whose
stored hash is the value's, so only an erasure an administrator started, with its legal basis, deletes an account.

Which accounts:

- the app user pool's (``USER_POOL_ID``): the account whose VERIFIED email the address is (``AdminGetUser`` of the address as
  typed, then lower-cased: the pool signs in by email), and each account the address is remembered for
  (shared/identity_rows.py) that still exists, whatever its email is now. Each is deleted as ``DELETE /users/{username}``
  deletes one, its refusals first: never the last enabled administrator (``last_admin``), never the last enabled
  platform admin (``last_platform_admin``), never the last admin of a workspace (``last_workspace_admin``: the erasure is
  no platform admin), never while another change to the administrators holds their lease (``busy``). Then a platform
  admin's revoke is recorded (``AUDIT#platform-admins``), the account's workspace memberships removed (each audited, its
  actor ``erasure:{job}``), the account remembered for the address (``identity_rows.remember``), and the account
  deleted. A refused account stays as it is, and is counted for the admin (Administration -> Users deletes it once
  another admin exists);
- the board pool's (``BOARD_USER_POOL_ID``, the feedback boards' and review links' sign-in): the account whose email
  the address is (it holds no role and nothing else), deleted.

The answer names counts and reason codes only, never a sub, a username or the address.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import identity_rows, leases, user_admin_guard, workspace_members
from shared.audit_rows import put_new_audit_row
from shared.digests import sha256_hex
from shared.exceptions import ConflictError
from shared.logging import logger
from shared.platform_admin import PLATFORM_ADMIN_GROUP
from shared.project_access import ADMIN_GROUP
from shared.retention import ERASURE_JOB_PK
from shared.timestamps import now_iso

__all__ = ['EVENT_KEY', 'handle', 'is_erasure_event']

#: The event's one key (the handler routes it before API Gateway's resolver).
EVENT_KEY: Final = identity_rows.ACCOUNTS_EVENT_KEY
#: The administrators' lease (api/users_handler.py ``ADMIN_CHANGE_LEASE``: one change to the admins at a time).
ADMIN_CHANGE_LEASE: Final = 'admin_membership'
PLATFORM_ADMIN_AUDIT_PK: Final = 'AUDIT#platform-admins'
_NO_SUCH_USER: Final = 'UserNotFoundException'


def is_erasure_event(event: object) -> bool:
    """Whether ``event`` is voc-retention's accounts request (never an API Gateway event)."""
    return isinstance(event, Mapping) and isinstance(event.get(EVENT_KEY), Mapping) and 'httpMethod' not in event


class _Pools:
    """The two pools and the tables the deletes read and write."""

    def __init__(self, cognito: Any, user_pool: str, board_pool: str, aggregates: Any, workspaces: Any) -> None:
        self.cognito, self.user_pool, self.board_pool = cognito, user_pool, board_pool
        self.aggregates, self.workspaces = aggregates, workspaces


def handle(event: Mapping[str, Any], *, cognito: Any, user_pool: str, board_pool: str, aggregates: Any,
           workspaces: Any) -> dict[str, Any]:
    """Delete the address's accounts for the job (the module docstring): ``{status, app_deleted, app_refused, refusals,
    board_deleted}``; ``status`` ``refused`` for a request no running job of the address stands behind."""
    request = event[EVENT_KEY]
    job_id, value = request.get('job_id'), request.get('value')
    if not isinstance(job_id, str) or not isinstance(value, str) or not value.strip() \
            or not _job_stands(aggregates, job_id, value):
        logger.warning('An accounts erasure no running erasure job stands behind was refused')
        return {'status': 'refused'}
    pools = _Pools(cognito, user_pool, board_pool, aggregates, workspaces)
    refusals: list[str] = []
    deleted = 0
    for username in _app_accounts(pools, value):
        reason = _delete_app_account(pools, username, value, f'erasure:{job_id}')
        if reason is None:
            deleted += 1
        else:
            refusals.append(reason)
    board = _delete_board_account(pools, value)
    logger.info('The erased person\'s accounts', extra={'app_deleted': deleted, 'app_refused': len(refusals),
                                                         'board_deleted': board})
    return {'status': 'done', 'app_deleted': deleted, 'app_refused': len(refusals), 'refusals': sorted(set(refusals)),
            'board_deleted': board}


def _job_stands(aggregates: Any, job_id: str, value: str) -> bool:
    """A running erasure by email of the deployment, without a source, of this value (its hash as typed, or lower-cased:
    the restart's)."""
    job = aggregates.get_item(Key={'pk': ERASURE_JOB_PK, 'sk': job_id}, ConsistentRead=True).get('Item') or {}
    hashes = {sha256_hex(value), sha256_hex(value.strip().lower())}
    return (job.get('status') == 'running' and job.get('field') == 'email' and not job.get('source')
            and not job.get('workspace_id')
            and (job.get('value_hash') in hashes or job.get('restart_hash') in hashes))


def _attributes(user: Mapping[str, Any]) -> dict[str, str]:
    return {str(a.get('Name')): str(a.get('Value') or '') for a in user.get('UserAttributes') or []
            if isinstance(a, Mapping)}


def _user(cognito: Any, pool: str, username: str) -> dict[str, Any] | None:
    """``AdminGetUser``'s answer, None for no such user; any other error raised (the job fails, nothing deleted)."""
    try:
        return cognito.admin_get_user(UserPoolId=pool, Username=username)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == _NO_SUCH_USER:
            return None
        raise


def _by_address(cognito: Any, pool: str, value: str, *, verified: bool) -> str | None:
    """The username of the pool's account whose email the address is (as typed, then lower-cased), its email verified
    when asked; None for none."""
    address = value.strip().lower()
    for spelled in dict.fromkeys((value.strip(), address)):
        user = _user(cognito, pool, spelled)
        if user is None:
            continue
        attributes = _attributes(user)
        if attributes.get('email', '').strip().lower() == address and (
                not verified or attributes.get('email_verified') == 'true'):
            return str(user.get('Username') or '') or None
    return None


def _app_accounts(pools: _Pools, value: str) -> list[str]:
    """The app pool's usernames of the address: its verified account, and each remembered one that still exists."""
    found: dict[str, None] = {}
    own = _by_address(pools.cognito, pools.user_pool, value, verified=True)
    if own:
        found[own] = None
    for row in identity_rows.remembered(pools.aggregates, value):
        if row['username'] and _user(pools.cognito, pools.user_pool, row['username']) is not None:
            found[row['username']] = None
    return list(found)


def _groups(pools: _Pools, username: str) -> list[str]:
    answer = pools.cognito.admin_list_groups_for_user(UserPoolId=pools.user_pool, Username=username)
    return [str(group.get('GroupName')) for group in answer.get('Groups') or []]


def _members(pools: _Pools, group: str) -> list[dict[str, Any]]:
    members: list[dict[str, Any]] = []
    kwargs: dict[str, Any] = {'UserPoolId': pools.user_pool, 'GroupName': group, 'Limit': 60}
    while True:
        page = pools.cognito.list_users_in_group(**kwargs)
        members.extend(page.get('Users') or [])
        token = page.get('NextToken')
        if not token:
            return members
        kwargs['NextToken'] = token


def _delete_app_account(pools: _Pools, username: str, value: str, actor: str) -> str | None:
    """Delete one app account under the users API's rules (the module docstring); its refusal's code, or None."""
    try:
        holder = leases.take(pools.aggregates, ADMIN_CHANGE_LEASE, busy='busy')
    except ConflictError:
        return 'busy'
    try:
        return _delete_checked(pools, username, value, actor)
    finally:
        leases.release(pools.aggregates, ADMIN_CHANGE_LEASE, holder)


def _delete_checked(pools: _Pools, username: str, value: str, actor: str) -> str | None:
    user = _user(pools.cognito, pools.user_pool, username)
    if user is None:
        return None
    sub = _attributes(user).get('sub', '')
    groups = _groups(pools, username)
    checks: list[tuple[str, Callable[[], None]]] = []
    if ADMIN_GROUP in groups:
        checks.append(('last_admin', lambda: user_admin_guard.refuse_last_admin(username, _members(pools, ADMIN_GROUP))))
    if PLATFORM_ADMIN_GROUP in groups:
        checks.append(('last_platform_admin', lambda: user_admin_guard.refuse_last_platform_admin(
            username, _members(pools, PLATFORM_ADMIN_GROUP))))
    for reason, check in checks:
        try:
            check()
        except ConflictError:
            return reason
    removal = None
    if pools.workspaces is not None and sub:
        try:
            removal = workspace_members.plan_user_removal(pools.workspaces, sub, caller_is_platform_admin=lambda: False)
        except ConflictError:
            return 'last_workspace_admin'
    if PLATFORM_ADMIN_GROUP in groups:
        at = now_iso()
        put_new_audit_row(pools.aggregates, {'pk': PLATFORM_ADMIN_AUDIT_PK, 'sk': f'{at}#{sha256_hex(actor + sub)[:16]}',
                                             'kind': 'platform_admin_revoke', 'via': 'erasure', 'target': sub,
                                             'actor': actor, 'at': at})
    if removal is not None:
        workspace_members.remove_user_memberships(pools.workspaces, removal, actor)
    identity_rows.remember(pools.aggregates, value, sub, username)
    pools.cognito.admin_delete_user(UserPoolId=pools.user_pool, Username=username)
    return None


def _delete_board_account(pools: _Pools, value: str) -> int:
    """The board pool's account of the address, deleted (no role, no rule); how many (0 or 1)."""
    if not pools.board_pool:
        return 0
    username = _by_address(pools.cognito, pools.board_pool, value, verified=False)
    if username is None:
        return 0
    try:
        pools.cognito.admin_delete_user(UserPoolId=pools.board_pool, Username=username)
    except ClientError as error:
        # Gone meanwhile counts as gone; any other error is raised (the job fails, and a rerun deletes it).
        if error.response.get('Error', {}).get('Code') == _NO_SUCH_USER:
            return 0
        raise
    return 1
