"""The brief's email subscription and the subscriber index (settings API only).

One SNS topic, ``voc-briefing-<acct>-<region>`` (KMS), one EMAIL subscription per
person and address, whose filter policy is ``{"sub": [<sub>], "scope": [<scope>, …]}``:
every message the worker publishes carries a ``sub`` and a ``scope`` attribute, so each
person receives only their own brief, and only of the scopes (the deployment's,
or a workspace's) that mail it to them. The scopes are kept on the person's own row
(shared/briefing_mail.py): turning email on in a scope adds it, turning it off
removes it, and the last scope off removes the subscription.

The endpoint is ALWAYS the caller's own verified Cognito email, read here with
``AdminGetUser`` — never an address from the request — so the widget cannot be
used to mail a third party. AWS sends the confirmation email; until the user
confirms, the status is ``pending`` (``GetSubscriptionAttributes``).

The address itself is never stored: the rows keep the subscription ARN and a
hash of the endpoint (to notice a changed Cognito email on the next save).
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, Final, Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared import briefing_mail as mail
from shared import briefing_prefs as prefs
from shared import briefing_store as store
from shared import deployment_freeze
from shared.digests import sha256_hex
from shared.exceptions import ConfigurationError, ServiceError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.logging import logger
from shared.project_access import Caller
from shared.tables import get_workspaces_table
from shared.workspace import is_active
from shared.ws_repo import WorkspaceScope

ORIGIN_ENV: Final = 'ALLOWED_ORIGIN'

_clients: dict[str, Any] = {}


def _sns() -> Any:
    if 'sns' not in _clients:
        _clients['sns'] = boto3.client('sns')
    return _clients['sns']


def _cognito() -> Any:
    if 'cognito' not in _clients:
        _clients['cognito'] = boto3.client('cognito-idp')
    return _clients['cognito']


def _topic_arn() -> str:
    arn = os.environ.get(store.TOPIC_ENV, '')
    if not arn:
        raise ConfigurationError('Brief email is not configured')
    return arn


def site_url() -> str:
    """The SPA's origin (the API's CORS origin); '' in a dev deployment (``*``)."""
    origin = os.environ.get(ORIGIN_ENV, '')
    return origin if origin.startswith('https://') else ''


def endpoint_hash(email: str) -> str:
    return sha256_hex(email.strip().lower())


def verified_email(username: str, sub: str) -> str:
    """The caller's own verified Cognito email; 400 when the account has none."""
    pool = os.environ.get(store.USER_POOL_ENV, '')
    if not pool or not username:
        raise ConfigurationError('User directory is not configured')
    try:
        user = _cognito().admin_get_user(UserPoolId=pool, Username=username)
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Brief email: user lookup failed')
        raise ServiceError('Could not read your account. Please retry.') from exc
    attributes = {a.get('Name'): a.get('Value') for a in user.get('UserAttributes', []) if isinstance(a, dict)}
    email = attributes.get('email')
    if attributes.get('sub') != sub or not isinstance(email, str) or not email:
        raise ValidationError('Your account has no email address to send the brief to')
    if attributes.get('email_verified') != 'true':
        raise ValidationError('Verify your email address before turning on the brief email')
    return email


def _subscribe(sub: str, email: str, scopes: frozenset[str]) -> str:
    try:
        response = _sns().subscribe(
            TopicArn=_topic_arn(), Protocol='email', Endpoint=email,
            Attributes={'FilterPolicy': mail.filter_policy(sub, scopes)},
            ReturnSubscriptionArn=True,
        )
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Brief email: subscribe failed')
        raise ServiceError('Could not subscribe your email. Please retry.') from exc
    return str(response.get('SubscriptionArn') or '')


#: SNS answers these while a subscription is still pending confirmation or is already gone: the
#: expected outcome of turning email off before the AWS confirmation mail was clicked.
_EXPECTED_UNSUBSCRIBE_CODES = frozenset({'InvalidParameter', 'NotFound'})
#: What applying a filter answers: applied, the subscription is gone (the email's unsubscribe link), or SNS refused
#: the change now (a subscription still pending, a throttle): kept as ``filter_stale`` and tried again later.
FILTER_APPLIED: Final = 'applied'
FILTER_GONE: Final = 'gone'
FILTER_STALE: Final = 'stale'


def unsubscribe(arn: object) -> None:
    """Best effort: a pending subscription cannot be removed until it is confirmed,
    and no brief is published to a user whose email setting is off anyway."""
    if not isinstance(arn, str) or not arn.startswith('arn:'):
        return
    try:
        _sns().unsubscribe(SubscriptionArn=arn)
    except ClientError as exc:
        code = str(exc.response.get('Error', {}).get('Code') or '')
        if code in _EXPECTED_UNSUBSCRIBE_CODES:
            logger.info('Brief email: subscription still pending or already gone', extra={'error_code': code})
        else:
            logger.warning('Brief email: unsubscribe failed', extra={'error_code': code})
    except BotoCoreError as exc:
        logger.warning('Brief email: unsubscribe failed', extra={'error_type': type(exc).__name__})


def apply_filter(arn: str, sub: str, scopes: frozenset[str]) -> str:
    """Set the subscription's filter to ``scopes``: ``FILTER_APPLIED``, ``FILTER_GONE`` or ``FILTER_STALE`` (logged, never raised)."""
    try:
        _sns().set_subscription_attributes(SubscriptionArn=arn, AttributeName='FilterPolicy',
                                           AttributeValue=mail.filter_policy(sub, scopes))
    except ClientError as exc:
        code = str(exc.response.get('Error', {}).get('Code') or '')
        if code == 'NotFound':
            return FILTER_GONE
        logger.warning('Brief email: the filter could not be set now', extra={'error_code': code})
        return FILTER_STALE
    except BotoCoreError as exc:
        logger.warning('Brief email: the filter could not be set now', extra={'error_type': type(exc).__name__})
        return FILTER_STALE
    return FILTER_APPLIED


def confirmation_status(arn: str) -> str | None:
    """``pending`` / ``confirmed``, or None when the subscription no longer exists."""
    try:
        attributes = _sns().get_subscription_attributes(SubscriptionArn=arn).get('Attributes') or {}
    except ClientError as exc:
        if exc.response.get('Error', {}).get('Code') == 'NotFound':
            return None
        logger.warning('Brief email: status read failed')
        return prefs.EMAIL_PENDING
    except BotoCoreError:
        return prefs.EMAIL_PENDING
    return prefs.EMAIL_PENDING if attributes.get('PendingConfirmation') == 'true' else prefs.EMAIL_CONFIRMED


# ── The person's scopes (shared/briefing_mail.py) ─────────────────────────────────────────────────────────────────

def _mails(row: Mapping[str, Any]) -> bool:
    """Whether a preferences row mails the brief on a subscription it names."""
    return row.get('enabled') is True and row.get('email') is True and bool(row.get('subscription_arn'))


def _adopted(table: Any, sub: str, row: Mapping[str, Any], workspace: WorkspaceScope | None) -> mail.Mail:
    """A subscription made before the person's row (the deployment's brief, 7.x; its filter names no scope): the one
    the deployment's preferences name (read from the person's own row), else this scope's (default's copy of them),
    mailing ``deployment`` while the deployment's preferences do and this scope while its row does."""
    deployment = row if workspace is None else (
        table.get_item(Key=prefs.preferences_key(sub, workspace=None)).get('Item') or {})
    legacy = deployment if deployment.get('subscription_arn') else row
    scopes = ({mail.MAIL_DEPLOYMENT_SCOPE} if _mails(deployment) else set()) | (
        {mail.scope_name(workspace)} if _mails(row) else set())
    arn = legacy.get('subscription_arn')
    hashed = legacy.get('endpoint_hash')
    return mail.Mail(arn=arn if isinstance(arn, str) and arn else None,
                     endpoint_hash=hashed if isinstance(hashed, str) and hashed else None, scopes=frozenset(scopes))


def _current(table: Any, sub: str, row: Mapping[str, Any], workspace: WorkspaceScope | None) -> mail.Mail:
    found = mail.read(table, sub)
    return found if found is not None else _adopted(table, sub, row, workspace)


def _moved_into() -> str | None:
    """The workspace the deployment moved into (the cut-over's mark), None before the move or when it cannot be told
    (then ``deployment`` is kept: a scope too many costs no mail, the worker mails only a scope whose row says so)."""
    state = deployment_freeze.move_state()
    return state.marked if state is not None and state.moved else None


def _is_active(ws: str) -> bool:
    """Whether workspace ``ws`` is active (its ``META``; one strongly consistent GetItem). A failed read keeps it."""
    table = get_workspaces_table()
    if table is None:
        return True
    try:
        return is_active(table, ws)
    except (ClientError, BotoCoreError, ValueError):
        logger.warning('Brief email: a workspace status could not be read; its scope is kept')
        return True


def _pruned(current: mail.Mail, keep: str) -> mail.Mail:
    """``current`` without the scopes that can no longer mail: a workspace that is not active (deleting or gone),
    and ``deployment`` once the workspace it moved into mails on its own. ``keep``: the scope of this save."""
    moved_into = _moved_into()
    stale = {scope for scope in current.scopes
             if scope not in (keep, mail.MAIL_DEPLOYMENT_SCOPE) and not _is_active(scope)}
    if moved_into is not None and moved_into in current.scopes - stale:
        stale.add(mail.MAIL_DEPLOYMENT_SCOPE)
    return current.left(stale)


def _subscribed(wanted: mail.Mail, sub: str, email: str) -> tuple[mail.Mail, bool]:
    """``wanted`` on a subscription of ``email`` mailing its scopes, and whether one was made now (pending)."""
    hashed = endpoint_hash(email)
    if wanted.arn and wanted.endpoint_hash == hashed:
        applied = apply_filter(wanted.arn, sub, wanted.scopes)
        if applied != FILTER_GONE:
            return replace(wanted, filter_stale=applied == FILTER_STALE), False
    elif wanted.arn:
        unsubscribe(wanted.arn)  # the person's address changed: the old one is no longer theirs to mail
    return replace(wanted, arn=_subscribe(sub, email, wanted.scopes), endpoint_hash=hashed, filter_stale=False), True


def _released(wanted: mail.Mail, sub: str) -> mail.Mail:
    """``wanted`` after its scopes left: the subscription narrowed to the scopes still mailing, or removed with the
    last of them."""
    if not wanted.arn:
        return replace(wanted, endpoint_hash=None, filter_stale=False)
    if wanted.scopes:
        applied = apply_filter(wanted.arn, sub, wanted.scopes)
        if applied != FILTER_GONE:
            return replace(wanted, filter_stale=applied == FILTER_STALE)
    # The subscription goes once the row saying so is saved (``_saved``, 8.00.00 review): a save that loses its race
    # is read again and applied again, and must never have removed what the winning save still names.
    return replace(wanted, arn=None, endpoint_hash=None, filter_stale=False)


class _Change(Protocol):
    """One change of the person's row: what it reads, and what it makes of it (its SNS calls made there)."""

    def current(self) -> mail.Mail: ...

    def apply(self, before: mail.Mail) -> mail.Mail: ...


def _saved(table: Any, sub: str, change: _Change, now: datetime) -> mail.Mail:
    """Apply ``change(current) -> after`` to the person's row, reading it again after a lost race (``MAX_ATTEMPTS``);
    a subscription the saved row no longer names is removed after the save, never before it."""
    for _ in range(mail.MAX_ATTEMPTS):
        before = change.current()
        after = change.apply(before)
        if mail.save(table, sub, before, after, now.isoformat()):
            if before.arn and after.arn is None:
                unsubscribe(before.arn)  # (released with its last scope: only now that the row says so)
            return after
    logger.warning('Brief email: the person\'s row kept changing')
    raise ServiceError('Could not save your email setting. Please retry.')


class _Join:
    def __init__(self, table: Any, caller: Caller, row: Mapping[str, Any], workspace: WorkspaceScope | None,
                 email: str) -> None:
        self.table, self.caller, self.row, self.workspace, self.email = table, caller, row, workspace, email
        self.made = False

    def current(self) -> mail.Mail:
        return _current(self.table, self.caller.subject, self.row, self.workspace)

    def apply(self, before: mail.Mail) -> mail.Mail:
        scope = mail.scope_name(self.workspace)
        after, made = _subscribed(_pruned(before.joined(scope), scope), self.caller.subject, self.email)
        self.made = self.made or made
        return after


class _Leave:
    def __init__(self, table: Any, sub: str, row: Mapping[str, Any], workspace: WorkspaceScope | None) -> None:
        self.table, self.sub, self.row, self.workspace = table, sub, row, workspace

    def current(self) -> mail.Mail:
        return _current(self.table, self.sub, self.row, self.workspace)

    def apply(self, before: mail.Mail) -> mail.Mail:
        scope = mail.scope_name(self.workspace)
        # Default's own email off also lets go of ``deployment``, which carried default's copy of the deployment's.
        leaving = {scope, mail.MAIL_DEPLOYMENT_SCOPE} if (
            self.workspace is not None and self.workspace.ws == _moved_into()) else {scope}
        return _released(_pruned(before.left(leaving), scope), self.sub)


def _email_fields(table: Any, row: Mapping[str, Any], wanted: Mapping[str, Any], caller: Caller,
                  workspace: WorkspaceScope | None, now: datetime) -> dict[str, Any]:
    """``subscription_arn`` / ``endpoint_hash`` / ``email_status`` after this save: the scope joins or leaves the
    person's one subscription (shared/briefing_mail.py)."""
    if not (wanted['enabled'] and wanted['email']):
        if row.get('subscription_arn') or mail.read(table, caller.subject) is not None:
            _saved(table, caller.subject, _Leave(table, caller.subject, row, workspace), now)
        return {'subscription_arn': None, 'endpoint_hash': None, 'email_status': prefs.EMAIL_OFF}
    joining = _Join(table, caller, row, workspace, verified_email(caller.username, caller.subject))
    after = _saved(table, caller.subject, joining, now)
    if after.arn == row.get('subscription_arn') and row.get('email_status') in prefs.EMAIL_STATUSES:
        status = row.get('email_status')
    elif joining.made:
        status = prefs.EMAIL_PENDING
    else:
        status = confirmation_status(str(after.arn)) or prefs.EMAIL_PENDING
    return {'subscription_arn': after.arn, 'endpoint_hash': after.endpoint_hash, 'email_status': status}


def _sync_subscriber_index(view: Any, caller: Caller, wanted: Mapping[str, Any], workspace: WorkspaceScope | None,
                           site: str) -> None:
    """The dispatcher's row exists exactly while the scheduled brief is on (in the scope's own index)."""
    key = store.subscriber_key(caller.subject, workspace=workspace)
    if not wanted['enabled']:
        view.delete_item(Key=key)
        return
    view.update_item(
        Key=key,
        UpdateExpression='SET #sub = :sub, username = :username, #hour = :hour, time_zone = :zone, site_url = :site',
        ExpressionAttributeNames={'#sub': 'sub', '#hour': 'hour'},
        ExpressionAttributeValues={':sub': caller.subject, ':username': caller.username, ':hour': wanted['hour'],
                                   ':zone': wanted['time_zone'], ':site': site},
    )


def _without_none(item: Mapping[str, Any]) -> dict[str, Any]:
    """DynamoDB would store a None as NULL; an absent attribute reads the same and stays clean."""
    return {key: value for key, value in item.items() if value is not None}


class _Refilter:
    """A read that found the subscription confirmed applies a filter SNS refused while it was pending."""

    def __init__(self, table: Any, sub: str) -> None:
        self.table, self.sub = table, sub

    def current(self) -> mail.Mail:
        return mail.read(self.table, self.sub) or mail.Mail()

    def apply(self, before: mail.Mail) -> mail.Mail:
        if not (before.arn and before.filter_stale):
            return before
        return replace(before, filter_stale=apply_filter(before.arn, self.sub, before.scopes) == FILTER_STALE)


def get_preferences(table: Any, sub: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The caller's preferences in ``workspace`` (the deployment's when None); a pending email subscription is
    re-checked with SNS. The status SNS reports is shown either way, and saved unless M3's freeze holds the scope's
    writes (shared/deployment_freeze.py ``read_may_write``), when the next GET after the freeze saves it. A
    subscription found confirmed gets the filter SNS refused while it was pending."""
    view = scoped_calls(table, workspace)
    row = view.get_item(Key=prefs.preferences_key(sub, workspace=workspace)).get('Item')
    if isinstance(row, dict) and row.get('subscription_arn') and row.get('email_status') == prefs.EMAIL_PENDING:
        status = confirmation_status(str(row['subscription_arn']))
        if status != prefs.EMAIL_PENDING:
            # Confirmed, or deleted (the user used the email's unsubscribe link).
            changes = ({'email_status': status} if status else
                       {'email_status': prefs.EMAIL_OFF, 'subscription_arn': None, 'email': False})
            row = _without_none({**row, **changes})
            # shared: the deployment's brief rows stay the deployment's after the move (question 12)
            if deployment_freeze.read_may_write(None if workspace is None else workspace.ws, shared=True):
                view.put_item(Item=row)
    if isinstance(row, dict) and _mails(row) and row.get('email_status') == prefs.EMAIL_CONFIRMED:
        _retry_stale_filter(table, sub, workspace)
    return prefs.preferences_view(row)


def _retry_stale_filter(table: Any, sub: str, workspace: WorkspaceScope | None) -> None:
    """Apply a filter SNS refused before (``filter_stale`` on the person's row), unless M3's freeze holds the scope's
    writes: one GetItem of the row when it is not stale."""
    stored = mail.read(table, sub)
    if stored is not None and stored.filter_stale and deployment_freeze.read_may_write(
            None if workspace is None else workspace.ws, shared=True):
        _saved(table, sub, _Refilter(table, sub), datetime.now(UTC))


def put_preferences(table: Any, caller: Caller, changes: Mapping[str, Any], now: datetime, *,
                    workspace: WorkspaceScope | None, site_path: str = '') -> dict[str, Any]:
    """Apply validated ``changes`` for ``caller`` (a ``project_access.Caller``) in ``workspace`` and return the view.
    ``site_path``: the app's path of the scope (``/workspace/{slug}`` inside one), added to the mailed link."""
    view = scoped_calls(table, workspace)
    key = prefs.preferences_key(caller.subject, workspace=workspace)
    row = view.get_item(Key=key).get('Item') or {}
    wanted = prefs.merged(row, changes)
    email = _email_fields(table, row, wanted, caller, workspace, now)
    item = {**key, **wanted, **email, 'username': caller.username, 'updated_at': now.isoformat()}
    view.put_item(Item=_without_none(item))
    origin = site_url()
    _sync_subscriber_index(view, caller, wanted, workspace, f'{origin}{site_path}' if origin else '')
    return prefs.preferences_view(item)
