"""The engagement Lambda's environment (voc-engagement-api), read at call time.

    PARTICIPANTS_TABLE      voc-participants (people, lists, asks, tokens, settings)
    FEATURE_REQUESTS_TABLE  voc-feature-requests
    EMAIL_FROM              the verified SES sender; '' = email sending is off
    FRONTEND_URL            https://<frontendDomain> (unsubscribe page, board link)
    APP_USER_POOL_ID        the app's Cognito user pool (board callers from it may be admins)
    BOARD_USER_POOL_ID      the board's own pool; '' when it is not deployed
    ENGAGEMENT_FUNCTION     this function's own name (the async send continuation)

AGGREGATES_TABLE (brand name, form configs, the boards' raw sweep rows: ``aggregates_table``) and PROJECTS_TABLE
(project access) are read through ``shared.tables`` like every API Lambda.
"""
from __future__ import annotations

import os
from typing import Any, Final

from shared.aws import get_dynamodb_resource
from shared.exceptions import ConfigurationError
from shared.tables import cached_table as _table
from shared.tables import get_aggregates_table
from shared.workspace_config import get_scoped_item
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

PARTICIPANTS_TABLE_ENV: Final = 'PARTICIPANTS_TABLE'
FEATURE_REQUESTS_TABLE_ENV: Final = 'FEATURE_REQUESTS_TABLE'
#: The deployment's brand row (a workspace's is its own ``WS#{ws}#SETTINGS#brand``, lambda/api/settings_handler.py,
#: which ``brand_name`` reads for a request in that workspace).
BRAND_KEY: Final = {'pk': 'SETTINGS#brand', 'sk': 'config'}


def _required_table(env: str) -> Any:
    name = os.environ.get(env, '')
    if not name:
        raise ConfigurationError(f'{env} not configured')
    return _table(get_dynamodb_resource(), name)


def participants_table() -> Any:
    return _required_table(PARTICIPANTS_TABLE_ENV)


def feature_requests_table() -> Any:
    return _required_table(FEATURE_REQUESTS_TABLE_ENV)


def email_from() -> str:
    return os.environ.get('EMAIL_FROM', '').strip()


def frontend_url() -> str:
    return os.environ.get('FRONTEND_URL', '').rstrip('/')


def app_pool_id() -> str:
    return os.environ.get('APP_USER_POOL_ID', '')


def board_pool_id() -> str:
    return os.environ.get('BOARD_USER_POOL_ID', '')


def engagement_function() -> str:
    return os.environ.get('ENGAGEMENT_FUNCTION', '')


def aggregates_table() -> Any:
    """voc-aggregates, None when ``AGGREGATES_TABLE`` is unset: the engagement API's one handle of it (the brand
    below; shared/feature_requests_raw_gone.py's sweep rows, put through the scope's view)."""
    return get_aggregates_table()


def brand_name(*, workspace: WorkspaceScope | None = None) -> str:
    """The brand name (Administration -> General), '' when unset or the table is not configured (a read error
    propagates): the deployment's, or a workspace's
    own (``WS#{ws}#SETTINGS#brand``, read through the workspace's view; the participants and boards routes pass the
    request's workspace)."""
    table = aggregates_table()
    if table is None:
        return ''
    if workspace is None:
        item = table.get_item(Key=BRAND_KEY).get('Item') or {}
    else:
        # The kind settings_handler.py writes a workspace's brand under (its BRAND_KIND).
        item = get_scoped_item(table, settings_key(workspace.ws, 'brand'), workspace)
    name = item.get('brand_name')
    return name.strip() if isinstance(name, str) else ''
