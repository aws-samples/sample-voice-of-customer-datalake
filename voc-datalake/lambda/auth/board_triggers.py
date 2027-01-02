"""Cognito triggers of the feature-request board's own user pool (docs/feature-requests.md -> Sign-in).

``pre_sign_up_handler`` (PreSignUp): only an email that some non-archived feedback board
would admit, or that an active document review link admits, may create a board account. Two
items of voc-participants decide the boards: the boards' derived audience row (``SETTINGS`` /
``board_audience``: any email, listed domains and addresses, and whether a board admits the
company domains) and the engagement settings' ``company_domains``. Without an audience row (no
board saved yet) the company domains alone decide, as before boards; an empty list lets nobody
in. A review link is named by the sign-up's ``ClientMetadata.share_id`` and read from the
projects table by the id's hash (``DOCSHARE#{hash}`` / ``META``, a pre-8.00.00 link's ``DOCSHARE#{id}``,
``shared.review_share_audience``; a link kept in a
workspace, whose row only routes, is read from that workspace while its status in voc-workspaces says
``active``). A sign-up from a workspace's board page names that workspace by its slug
(``ClientMetadata.board_workspace``, 7.513.00): its guard in voc-workspaces (``SLUG#{slug}`` / ``META``, not deleted)
gives the workspace, and only while its status says ``active`` are its own two rows read (``WS#{ws}#SETTINGS``: its
boards' audience row, D2, and its company domains), decided by the same rule, except that a workspace with no
audience row admits nobody; that only adds to the deployment's boards and a review link. Anything else is refused with ``domain_not_allowed``, which the SPA shows.

A self sign-up is NOT confirmed here (5.45.00): Cognito emails it a confirmation code and the
account exists only once that code is entered, so owning the inbox is the proof. Auto-confirming
let anyone who chose a password at sign-up sign in with it as an address they do not own (the
pool must allow the PASSWORD first factor), so that was removed.

``custom_message_handler`` (CustomMessage): every code this pool emails (sign-up confirmation,
a resent code, the password-reset code the default-email sign-in uses, and the EMAIL_OTP sign-in
code) is rendered as "your sign-in code" with a link to
``{FRONTEND_URL}/board/login?email=…&code={####}`` that completes the sign-in in the browser
that asked for it. Every other message keeps Cognito's default.

Both trigger functions of core-board-auth.ts run ``handler`` (``auth/board_triggers.handler``),
which dispatches on the trigger source; they are two functions only so that each keeps its own
least-privilege role (the CustomMessage one has no table access). The bundle holds only this file, ``shared/__init__.py``,
``shared/participants_settings.py`` and ``shared/review_share_audience.py``. Stdlib + boto3 + those two
only (test_board_triggers_bundle.py pins that). Env: ``PARTICIPANTS_TABLE``, ``PROJECTS_TABLE``,
``WORKSPACES_TABLE``, ``FRONTEND_URL``. Never logs an address.
"""
from __future__ import annotations

import html
import logging
import os
import re
import time
from typing import Any, Final, TypeGuard
from urllib.parse import quote

import boto3

from shared.participants_settings import (
    BOARD_AUDIENCE_KEY,
    SETTINGS_KEY,
    audience_from_item,
    board_audience_admits,
    from_item,
)
from shared.review_share_audience import (
    WORKSPACE_ACTIVE,
    WORKSPACE_ID_RE,
    WORKSPACE_STATUS_ATTRIBUTES,
    first_stored,
    is_share_id,
    routed_share,
    routing_of,
    share_admits,
    workspace_link_key,
    workspace_meta_key,
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

REFUSED: Final = 'domain_not_allowed'
CODE_MESSAGE_SOURCES: Final = frozenset({
    'CustomMessage_SignUp', 'CustomMessage_ResendCode', 'CustomMessage_ForgotPassword',
    'CustomMessage_Authentication',
})
CODE_PLACEHOLDER: Final = '{####}'
EMAIL_SUBJECT: Final = 'Your sign-in code'
#: The sign-up's ``ClientMetadata`` field naming the workspace whose board page it came from, by slug (B3b, 7.513.00).
BOARD_WORKSPACE_FIELD: Final = 'board_workspace'
#: A workspace's slug: shared/workspace_ids.py ``WORKSPACE_SLUG`` and ``PLATFORM_SLUGS`` (``is_workspace_slug``),
#: spelled here for the stdlib-only bundle (a test pins the two rules equal).
WORKSPACE_SLUG_RE: Final = re.compile(r'[a-z0-9][a-z0-9-]{1,38}[a-z0-9]')
PLATFORM_SLUGS: Final = frozenset({'admin', 'api', 'app', 'platform', 'www'})
#: What the slug guard's read projects (the trigger role's grant on ``SLUG#*`` allows exactly that).
SLUG_GUARD_ATTRIBUTES: Final = ('pk', 'sk', 'workspace_id', 'deleted_at')
_table: Any = None
_projects: Any = None
_workspaces: Any = None


class SignUpRefusedError(Exception):
    """Cognito answers the sign-up with ``PreSignUp failed with error domain_not_allowed.``

    Raising is the ONLY way a PreSignUp trigger refuses, so the Lambda runtime logs one
    ``[ERROR] SignUpRefusedError: domain_not_allowed`` line (and counts an ``Errors`` datapoint)
    per refusal by design; no ops alarm watches this function. The message is the stable code
    alone: the SPA matches it, and it carries no address or other detail.
    """

    def __init__(self) -> None:
        super().__init__(REFUSED)


def get_table() -> Any:
    global _table
    if _table is None:
        _table = boto3.resource('dynamodb').Table(os.environ.get('PARTICIPANTS_TABLE', ''))
    return _table


def get_projects_table() -> Any:
    global _projects
    if _projects is None:
        _projects = boto3.resource('dynamodb').Table(os.environ.get('PROJECTS_TABLE', ''))
    return _projects


def get_workspaces_table() -> Any:
    global _workspaces
    if _workspaces is None:
        _workspaces = boto3.resource('dynamodb').Table(os.environ.get('WORKSPACES_TABLE', ''))
    return _workspaces


def _request(event: dict) -> dict:
    request = event.get('request')
    return request if isinstance(request, dict) else {}


def _attributes(event: dict) -> dict:
    attributes = _request(event).get('userAttributes')
    return attributes if isinstance(attributes, dict) else {}


def _email_lc(event: dict) -> str:
    raw = _attributes(event).get('email')
    email = raw.strip().lower() if isinstance(raw, str) else ''
    return email if email.count('@') == 1 and not email.startswith('@') else ''


def _boards_admit(email_lc: str) -> bool:
    if not os.environ.get('PARTICIPANTS_TABLE'):
        return False
    table = get_table()
    settings = from_item(table.get_item(Key=SETTINGS_KEY, ConsistentRead=True).get('Item'))
    audience = audience_from_item(table.get_item(Key=BOARD_AUDIENCE_KEY, ConsistentRead=True).get('Item'))
    return board_audience_admits(audience, settings, email_lc)


def _workspace_active(workspace_id: str) -> bool:
    """Whether the workspace's ``META`` in voc-workspaces says ``active``: one strongly consistent GetItem projected to
    its keys and ``status`` (the trigger role's grant allows exactly that). False without ``WORKSPACES_TABLE``."""
    if not os.environ.get('WORKSPACES_TABLE'):
        return False
    item = get_workspaces_table().get_item(
        Key=workspace_meta_key(workspace_id), ConsistentRead=True,
        ProjectionExpression=', '.join(f'#{name}' for name in WORKSPACE_STATUS_ATTRIBUTES),
        ExpressionAttributeNames={f'#{name}': name for name in WORKSPACE_STATUS_ATTRIBUTES}).get('Item')
    return isinstance(item, dict) and item.get('status') == WORKSPACE_ACTIVE


def _review_link_admits(event: dict, email_lc: str) -> bool:
    """The sign-up names an active review link (``ClientMetadata.share_id``) that admits the email.

    The id is hashed before any read (8.00.00, G78: a link is stored by its hash, shared/review_share_audience.py
    ``first_stored``): its ``DOCSHARE#{hash}`` row is read, then, only when there is none, ``DOCSHARE#{id}``, a link
    made before 8.00.00 (the legacy window). A row naming no workspace is the deployment's link. For a routing
    row (a link kept in a workspace, docs/multi-workspace.md 3e) the workspace's status is read first (3h-S5): only
    while it is ``active`` is the link read, from that workspace's own row, and kept only when it is that id's
    (``routed_share``); a workspace being deleted, or gone, admits nobody, as the reviewer routes answer it. A row
    naming anything but a workspace id refuses, and a routing row is never itself read as a link."""
    metadata = _request(event).get('clientMetadata')
    share_id = metadata.get('share_id') if isinstance(metadata, dict) else None
    if not is_share_id(share_id) or not os.environ.get('PROJECTS_TABLE'):
        return False
    stored, item = first_stored(
        share_id, lambda key: get_projects_table().get_item(Key=key, ConsistentRead=True).get('Item'))
    share, workspace_id = routing_of(item)
    if workspace_id is not None:
        if not _workspace_active(workspace_id):
            logger.info("Board sign-up refused: the review link's workspace is not active")
            return False
        routed = get_projects_table().get_item(Key=workspace_link_key(stored, workspace_id),
                                               ConsistentRead=True).get('Item')
        share = routed_share(stored, routed)
    return share_admits(share, email_lc, int(time.time()))


def is_board_workspace_slug(value: object) -> TypeGuard[str]:
    """A slug a workspace may have (shared/workspace_ids.py ``is_workspace_slug``)."""
    return isinstance(value, str) and WORKSPACE_SLUG_RE.fullmatch(value) is not None and value not in PLATFORM_SLUGS


def slug_guard_key(slug: str) -> dict[str, str]:
    """``SLUG#{slug}`` / ``META`` in voc-workspaces: the guard naming the slug's workspace (shared/ws_repo.py
    ``SLUG_PARTITION_PREFIX`` and ``LOOKUP_SORT_KEY``, kept with ``deleted_at`` once the workspace is deleted)."""
    return {'pk': f'SLUG#{slug}', 'sk': 'META'}


def workspace_settings_key(workspace_id: str) -> dict[str, str]:
    """The workspace's engagement settings row (shared/participants_settings.py ``settings_key``), spelled from its id."""
    return {'pk': f'WS#{workspace_id}#{SETTINGS_KEY["pk"]}', 'sk': SETTINGS_KEY['sk']}


def workspace_board_audience_key(workspace_id: str) -> dict[str, str]:
    """The workspace's board audience row (shared/participants_settings.py ``board_audience_key``, 7.511.00)."""
    return {'pk': f'WS#{workspace_id}#{BOARD_AUDIENCE_KEY["pk"]}', 'sk': BOARD_AUDIENCE_KEY['sk']}


def _named_workspace(event: dict) -> str | None:
    """The active workspace the sign-up names by slug (``ClientMetadata.board_workspace``), else None: a slug of a
    workspace's shape, its guard naming a workspace id and not deleted, that workspace's status ``active``."""
    metadata = _request(event).get('clientMetadata')
    slug = metadata.get(BOARD_WORKSPACE_FIELD) if isinstance(metadata, dict) else None
    if not is_board_workspace_slug(slug) or not os.environ.get('WORKSPACES_TABLE'):
        return None
    guard = get_workspaces_table().get_item(
        Key=slug_guard_key(slug), ConsistentRead=True,
        ProjectionExpression=', '.join(f'#{name}' for name in SLUG_GUARD_ATTRIBUTES),
        ExpressionAttributeNames={f'#{name}': name for name in SLUG_GUARD_ATTRIBUTES}).get('Item')
    workspace_id = guard.get('workspace_id') if isinstance(guard, dict) and 'deleted_at' not in guard else None
    if not isinstance(workspace_id, str) or WORKSPACE_ID_RE.fullmatch(workspace_id) is None:
        return None
    return workspace_id if _workspace_active(workspace_id) else None


def _workspace_boards_admit(event: dict, email_lc: str) -> bool:
    """Some board of the workspace the sign-up names admits the email: its own audience row and company domains
    (``WS#{ws}#SETTINGS``), by the deployment's one rule, except that a workspace with no audience row admits nobody
    (its boards were made before 7.511.00 wrote one; the company-domains fallback is the deployment's alone, from
    before boards). Nothing of a workspace that cannot be used is read."""
    if not os.environ.get('PARTICIPANTS_TABLE'):
        return False
    workspace_id = _named_workspace(event)
    if workspace_id is None:
        return False
    table = get_table()
    audience = audience_from_item(
        table.get_item(Key=workspace_board_audience_key(workspace_id), ConsistentRead=True).get('Item'))
    if audience is None:
        return False
    # The company domains decide only for a company board: read them only then.
    settings = from_item(table.get_item(Key=workspace_settings_key(workspace_id), ConsistentRead=True).get('Item')
                         if audience['company'] else None)
    return board_audience_admits(audience, settings, email_lc)


def pre_sign_up_handler(event: dict, _context: Any) -> dict:
    """Refuse unless a board or a review link admits the email. Never auto-confirms (see the module doc)."""
    email_lc = _email_lc(event)
    if not email_lc:
        logger.info('Board sign-up refused: no address')
        raise SignUpRefusedError
    if (not _review_link_admits(event, email_lc) and not _boards_admit(email_lc)
            and not _workspace_boards_admit(event, email_lc)):
        logger.info('Board sign-up refused: no board or review link admits the address')
        raise SignUpRefusedError
    return event


def sign_in_link(email: str, code: str) -> str:
    """The board's login link (the SPA reads ``email`` and ``code``); '' without FRONTEND_URL."""
    frontend = os.environ.get('FRONTEND_URL', '').rstrip('/')
    return f'{frontend}/board/login?email={quote(email, safe="")}&code={code}' if frontend else ''


def sign_in_message(email: str, code: str) -> str:
    """Short, neutral HTML: the code, the link (when the frontend is known), the expiry.

    Cognito sends this one body to every mail client, so the link is ALSO written out as text:
    a client that shows only plain text still has an address to open.
    """
    link = sign_in_link(email, code)
    escaped = html.escape(link, quote=True)
    link_lines = (f'<p><a href="{escaped}">Finish signing in</a></p>'
              f'<p>Or open this link: {escaped}</p>'
              if link else '')
    return (
        '<p>Your sign-in code is:</p>'
        f'<p style="font-size:20px;font-weight:600;letter-spacing:2px">{html.escape(code)}</p>'
        f'{link_lines}'
        '<p>The code works once and expires in a few minutes. '
        'If you did not ask to sign in, ignore this email.</p>'
    )


def custom_message_handler(event: dict, _context: Any) -> dict:
    """Every emailed code as "your sign-in code" with a link; any other message is Cognito's default."""
    if event.get('triggerSource') not in CODE_MESSAGE_SOURCES:
        return event
    code = _request(event).get('codeParameter')
    code = code if isinstance(code, str) and code else CODE_PLACEHOLDER
    email = _attributes(event).get('email')
    response = event.setdefault('response', {})
    response['emailSubject'] = EMAIL_SUBJECT
    response['emailMessage'] = sign_in_message(email if isinstance(email, str) else '', code)
    return event


def handler(event: dict, context: Any) -> dict:
    """The ONE entry point for both triggers (``auth/board_triggers.handler``), by trigger source.

    PreSignUp_* -> ``pre_sign_up_handler``, CustomMessage_* -> ``custom_message_handler``,
    anything else is returned unchanged.
    """
    source = event.get('triggerSource')
    source = source if isinstance(source, str) else ''
    if source.startswith('PreSignUp_'):
        return pre_sign_up_handler(event, context)
    if source.startswith('CustomMessage_'):
        return custom_message_handler(event, context)
    return event
