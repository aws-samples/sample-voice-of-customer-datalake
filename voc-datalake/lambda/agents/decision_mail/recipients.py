"""Who a waiting run's email goes to: the people its Home decision card is for who opted in, each re-checked now.

The card's rule (lambda/briefing/todos.py ``agent_run_cards``, the Home card's "needs your decision"): the scope's
admins see every agent's waiting run, everyone else only their own agents'. So a person who opted in in the run's scope
(shared/agent_decision_mail.py ``opted_in``) gets the email only when, at the send:

- Cognito still knows the account their row names (``username``), it is enabled, its ``sub`` is the row's, and its
  email is verified and one plain address (the address is read from Cognito, never stored or sent by a request);
- they are the scope's admin (the deployment: Cognito's ``admins`` group; a workspace: a member whose role there is
  ``admin``, read strongly consistent, shared/request_workspace.py ``current_role``), or the agent's owner (in a
  workspace still one of its members).

Another workspace's people are never read: the candidates are the run's own scope's rows, and a workspace's admins are
its own members. A directory or membership read that fails leaves that person out (logged by its code), never the run.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.agent_decision_mail import language_of
from shared.aws import get_cognito_idp_client
from shared.briefing_store import USER_POOL_ENV
from shared.dynamo_values import text_field
from shared.exceptions import ConfigurationError, ValidationError
from shared.logging import logger
from shared.ops_alerts import normalize_email
from shared.project_access import ADMIN_GROUP
from shared.request_workspace import current_role
from shared.workspace import WORKSPACE_ADMIN
from shared.ws_repo import WorkspaceScope

_GROUPS_PAGE: Final = 60


@dataclass(frozen=True)
class Recipient:
    """One person to email: their sub, their Cognito address, their language and the scope's app address."""

    sub: str
    email: str
    language: str
    site_url: str


class DirectoryUnavailable(Exception):
    """Cognito or the membership could not answer for one person (they are left out of this send)."""


def _directory(operation: str, **kwargs: Any) -> dict | None:
    """Cognito's answer, None for an account that is gone."""
    pool = os.environ.get(USER_POOL_ENV, '')
    if not pool:
        raise DirectoryUnavailable('USER_POOL_ID is not configured')
    try:
        return getattr(get_cognito_idp_client(), operation)(UserPoolId=pool, **kwargs)
    except ClientError as exc:
        if exc.response.get('Error', {}).get('Code') == 'UserNotFoundException':
            return None
        raise DirectoryUnavailable(operation) from exc
    except BotoCoreError as exc:
        raise DirectoryUnavailable(operation) from exc


def plain_address(value: object) -> str | None:
    """``value`` when it is one plain address (the app's rule, shared/ops_alerts.py), else None."""
    if not isinstance(value, str) or not value.isascii() or not value.isprintable():
        return None
    try:
        normalize_email(value)
    except ValidationError:
        return None
    return value.strip()


def _account_address(username: str, sub: str) -> str | None:
    """The verified address of the enabled account ``username`` whose sub is ``sub``; None otherwise."""
    user = _directory('admin_get_user', Username=username)
    if user is None or user.get('Enabled') is not True:
        return None
    attributes = {a.get('Name'): a.get('Value') for a in user.get('UserAttributes', []) if isinstance(a, dict)}
    if attributes.get('sub') != sub or attributes.get('email_verified') != 'true':
        return None
    return plain_address(attributes.get('email'))


def _in_admins(username: str) -> bool:
    page = _directory('admin_list_groups_for_user', Username=username, Limit=_GROUPS_PAGE) or {}
    return any(isinstance(g, dict) and g.get('GroupName') == ADMIN_GROUP for g in page.get('Groups', []))


def _may_decide(sub: str, username: str, owner_sub: str, workspace: WorkspaceScope | None) -> bool:
    """Whether the card is theirs now: the scope's admin, or the agent's owner (in a workspace, still a member)."""
    if workspace is None:
        return sub == owner_sub or _in_admins(username)
    try:
        role = current_role(workspace.ws, sub)
    except (ClientError, BotoCoreError, ConfigurationError) as exc:
        raise DirectoryUnavailable('workspace membership') from exc
    return role == WORKSPACE_ADMIN or (role is not None and sub == owner_sub)


def recipient(row: Mapping[str, Any], agent: Mapping[str, Any], *,
              workspace: WorkspaceScope | None) -> Recipient | None:
    """The person ``row`` names as a recipient of ``agent``'s waiting run, or None when they may not have it now (or
    their row has no username or app address to send with). ``DirectoryUnavailable`` when a read failed."""
    sub, username, site_url = text_field(row, 'sub'), text_field(row, 'username'), text_field(row, 'site_url')
    if not sub or not username or not site_url or not site_url.startswith('https://'):
        return None
    owner_sub = text_field(agent, 'owner_sub') or ''
    # The account first (the groups are read only for the account the row's sub still owns), then the card's rule.
    email = _account_address(username, sub)
    if email is None:
        logger.info('Decision email: an account is gone, disabled or unverified')
        return None
    if not _may_decide(sub, username, owner_sub, workspace):
        return None
    return Recipient(sub=sub, email=email, language=language_of(row), site_url=site_url.rstrip('/'))
