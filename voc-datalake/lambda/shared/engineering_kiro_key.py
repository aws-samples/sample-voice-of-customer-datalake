"""The engineering agents' Kiro API key (7.615.00; the models note's section 6, voc-lead's 21:53 ruling): one per
scope, 7.53.00's own SSM SecureString (``/[<prefix>-]voc/engineering-kiro/api-key`` for the deployment's own scope;
since 8.00.00 a workspace's own, ``/[<prefix>-]voc/engineering-kiro/ws/<ws>/api-key``, shared/engineering_parameters.py
``scoped_name``, its state, listing lock and audit in the workspace's own settings partition,
shared/engineering_settings_view.py: no workspace reads, replaces or removes another's key or the deployment's, and a
workspace with none has none), under the stack's key, now stored from the browser through the agents API
(docs/multi-workspace.md decision 19: a credential is an SSM parameter, no fixed monthly cost).

- **Write-only from the API:** it stores (``PutParameter``, overwriting) and removes (``DeleteParameter``), and never
  reads the value: the API's role has no ``GetParameter`` on it. Its state, whether a key is set, its last four
  characters, who stored or removed it and when, is a row beside the roles' models (the deployment's engineering
  settings partition, shared/engineering_settings_rows.py ``setting_partition``, sort key ``KIRO_KEY``), which
  ``GET`` answers.
- **Audited:** each set, replace and remove writes its ``AUDIT#engineering`` row (create-only) before the change, and a
  ``failed`` row when the change fails; who, when, what, the last four at most, never the value. A change that went
  through whose state row could not be written (voc-eval's 23:47) writes ``stored_unrecorded`` or
  ``removed_unrecorded`` and raises ``KeyUnrecorded``, so the answer says what is true: done, and to do it again to
  record it (a store again replaces, a removal again finds nothing to delete); never "could not be stored".
- **Removing** deletes the parameter, whoever stored it (a key an operator put there by hand before 7.615.00 too), and
  its listing is no longer shown (every listing names the key it listed; the key's own row says when it was
  removed), so every role is back on the native harness. A listing under way keeps its lock (7.615.00's commit
  review), so a key stored at once waits for it, as a refresh does, and never starts a second VM.
- **Its models' listing** (slice D2b-2, shared/engineering_kiro_listing.py): ``ask_listing`` takes the one listing's
  lock and asks the runtime for it, audited; ``stored_listing`` answers the stored key's.

The clients and the table are passed in; the clock and the audit row's id too, so each rule has its test
(api/test/test_agents_engineering_kiro_key.py).
"""
from __future__ import annotations

import re
import secrets as _token
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import engineering_kiro_listing as listing
from shared.audit_rows import put_new_audit_row
from shared.engineering_settings_rows import setting_partition
from shared.engineering_settings_view import DEPLOYMENT_AUDIT_PK, SettingsView, as_view
from shared.logging import logger
from shared.start_outcome import NOT_STARTED, STARTED, UNDER_WAY

__all__ = [
    'KeyUnrecorded', 'KiroKeyError', 'StartNotSent', 'StartRefused', 'ask_listing', 'check_key', 'read_state', 'remove_key',
    'store_key', 'stored_listing',
]

#: The deployment's engineering settings partition, beside the roles' models (a workspace's key: its own
#: ``WS#{ws}#SETTINGS#engineering``, shared/engineering_settings_view.py), from the module that owns the kind.
SETTINGS_PK: Final = setting_partition('engineering', None)
KEY_SK: Final = 'KIRO_KEY'
AUDIT_PK: Final = DEPLOYMENT_AUDIT_PK
#: A key's shape: printable, no whitespace, 16 to 4096 characters (a Kiro key is a long opaque token).
_KEY: Final = re.compile(r'[!-~]{16,4096}')
_LAST: Final = 4


class KiroKeyError(ValueError):
    """A key off its shape: the route answers 400 with this text (which never quotes the key)."""


@dataclass(frozen=True)
class KeyState:
    """What ``GET`` answers of the key: never its value."""

    set: bool
    last4: str | None = None
    stored_at: str | None = None
    stored_by: str | None = None
    removed_at: str | None = None
    removed_by: str | None = None

    def view(self) -> dict[str, Any]:
        return {'set': self.set, 'last4': self.last4, 'stored_at': self.stored_at, 'stored_by': self.stored_by,
                'removed_at': self.removed_at, 'removed_by': self.removed_by}


def check_key(value: object) -> str:
    """``value`` as a key to store, or ``KiroKeyError``: a string of 16 to 4096 printable characters, no whitespace."""
    if not isinstance(value, str) or _KEY.fullmatch(value) is None:
        raise KiroKeyError('the key is 16 to 4096 printable characters, with no spaces')
    return value


def read_state(table: Any) -> KeyState:
    """The key's state row in the running scope (``as_view``: a workspace's own), or an unset key (never stored,
    nothing removed): a workspace with no row of its own has no key, never the deployment's."""
    table = as_view(table)
    item = table.get_item(Key={'pk': table.partition, 'sk': KEY_SK}, ConsistentRead=True).get('Item') or {}
    fields = {name: item.get(name) for name in ('last4', 'stored_at', 'stored_by', 'removed_at', 'removed_by')}
    return KeyState(set=item.get('set') is True, **{name: str(value) for name, value in fields.items() if value})


def stored_listing(table: Any, *, now: int | None = None) -> dict[str, Any]:
    """The stored key's models listing (shared/engineering_kiro_listing.py ``stored_listing``): ``{listed_at, models,
    unread, under_way}``, none listed when there is none, or none of the key stored now."""
    table = as_view(table)
    state = read_state(table)
    return listing.stored_listing(table, now=int(time.time()) if now is None else now,
                                  key_at=state.stored_at if state.set else None)


#: What a listing's ask answers: a start's outcome (shared/start_outcome.py: started; one under way already; not
#: started, and why: refused, or no key); or the runtime out of reach (asking again is safe).
UNREACHED: Final = 'unreached'
#: The start's outcome not known (it may have handed the listing on): the lock kept until the listing ends or its cap.
UNKNOWN: Final = 'unknown'


class StartRefused(RuntimeError):
    """The start function refused the listing, in words a person can act on (no role on Kiro, …)."""


class StartNotSent(RuntimeError):
    """The start function was never reached (a connection that failed before the ask was sent)."""


def ask_listing(table: Any, *, kind: str, by: str, at: datetime, start: Callable[[listing.Begun], None],
                listing_id: str, audit_id: str | None = None) -> dict[str, str]:
    """Ask for a listing of the stored key's models (``kind``: ``kiro_models.refresh``, a person's Refresh models, or
    ``kiro_models.store``, after a key's store): the lock taken (engineering_kiro_listing.py ``begin``), then
    ``start`` (the start function's ``list_kiro_models``); one ``AUDIT#engineering`` row says how it went (``started``,
    ``under_way``, ``failed``, ``unknown``: who, when). A start refused, or never sent, gives the lock back; one whose
    outcome is not known keeps it (its listing may run), until it ends or its cap. ``{status, reason?}``; never raises
    for a listing under way or a start that failed (the caller says it), only for a table out of reach."""
    table = as_view(table)
    row_id = audit_id or _token.token_hex(4)
    state = read_state(table)
    if not state.set or not state.stored_at:
        return {'status': NOT_STARTED, 'reason': 'no Kiro key is stored'}
    try:
        begun = listing.begin(table, listing_id=listing_id, by=by, now=int(at.timestamp()), key_at=state.stored_at)
    except listing.ListingUnderWay:
        _audit(table, kind, UNDER_WAY, by=by, at=at, row_id=row_id, last4=None)
        return {'status': UNDER_WAY, 'reason': 'a listing is under way'}
    try:
        start(begun)
    except (StartRefused, StartNotSent) as error:
        # (known never to have started: the lock given back, so the next refresh may start one)
        listing.release(table, begun)
        _audit(table, kind, 'failed', by=by, at=at, row_id=row_id, last4=None, error=error)
        if isinstance(error, StartRefused):
            return {'status': NOT_STARTED, 'reason': str(error)[:300]}
        return {'status': UNREACHED, 'reason': 'the engineering runtime could not be reached: refresh the models again'}
    except Exception as error:  # noqa: BLE001 - an outcome not known (a read timeout once the ask went out)
        # (voc-eval2's 10:52: the start may have handed it on, so the lock stays and its cap ends it: never two VMs)
        _audit(table, kind, UNKNOWN, by=by, at=at, row_id=row_id, last4=None, error=error)
        return {'status': UNKNOWN, 'reason': 'the listing may be under way: look again in a few minutes'}
    _audit(table, kind, STARTED, by=by, at=at, row_id=row_id, last4=None)
    logger.info('engineering: a Kiro models listing asked for', extra={'kind': kind, 'listing': listing_id})
    return {'status': STARTED}


def store_key(*, ssm: Any, table: Any, name: str, kms_key: str, key: str, by: str, at: datetime,
              audit_id: str | None = None) -> KeyState:
    """Store ``key`` (checked by ``check_key``): its audit row first (``kiro_key.set``, or ``kiro_key.replace`` over a
    stored key), then the parameter (a SecureString under ``kms_key``, overwritten), then its state row; a failed store
    writes its ``failed`` row and raises, the state row untouched."""
    table = as_view(table)
    kind = 'kiro_key.replace' if read_state(table).set else 'kiro_key.set'
    last4 = key[-_LAST:]
    row_id = audit_id or _token.token_hex(4)
    _audit(table, kind, 'requested', by=by, at=at, row_id=row_id, last4=last4)
    try:
        _put_parameter(ssm, name, kms_key, key)
    except (ClientError, BotoCoreError) as error:
        _audit(table, kind, 'failed', by=by, at=at, row_id=row_id, last4=last4, error=error)
        raise
    state = KeyState(set=True, last4=last4, stored_at=at.isoformat(), stored_by=by)
    _recorded(table, {'pk': table.partition, 'sk': KEY_SK, 'set': True, 'last4': last4, 'stored_at': state.stored_at,
                      'stored_by': by}, kind, 'stored_unrecorded', by=by, at=at, row_id=row_id, last4=last4)
    logger.info('engineering: the Kiro key stored', extra={'kind': kind, 'last4': last4})
    return state


def remove_key(*, ssm: Any, table: Any, name: str, by: str, at: datetime, audit_id: str | None = None) -> KeyState:
    """Remove the key: its audit row first (``kiro_key.remove``), then the parameter (one already gone is no error),
    then its state row; its listing is no longer shown, and one under way keeps its lock (``stored_listing``,
    engineering_kiro_listing.py ``begin``). A failed removal writes its ``failed`` row and raises."""
    table = as_view(table)
    row_id = audit_id or _token.token_hex(4)
    last4 = read_state(table).last4
    _audit(table, 'kiro_key.remove', 'requested', by=by, at=at, row_id=row_id, last4=last4)
    try:
        ssm.delete_parameter(Name=name)
    except (ClientError, BotoCoreError) as error:
        if _code(error) != 'ParameterNotFound':
            _audit(table, 'kiro_key.remove', 'failed', by=by, at=at, row_id=row_id, last4=last4, error=error)
            raise
    state = KeyState(set=False, removed_at=at.isoformat(), removed_by=by)
    _recorded(table, {'pk': table.partition, 'sk': KEY_SK, 'set': False, 'removed_at': state.removed_at,
                      'removed_by': by}, 'kiro_key.remove', 'removed_unrecorded', by=by, at=at, row_id=row_id,
              last4=last4)
    # The listing is left as it is, its lock included (7.615.00's commit review): one under way keeps holding the lock
    # until it ends or its cap, so a key stored at once starts no second VM; and none of it is shown, now or for the
    # next key, since every listing names the key it listed (``key_at``) and a removed key is no key.
    logger.info('engineering: the Kiro key removed', extra={'kind': 'kiro_key.remove'})
    return state


class KeyUnrecorded(RuntimeError):
    """The key's change went through (``done``: ``stored`` or ``removed``) and its state row could not be written."""

    def __init__(self, done: str) -> None:
        super().__init__(done)
        self.done = done


def _put_state(table: SettingsView, item: dict[str, Any]) -> None:
    """The key's state row, as ``GET`` answers it."""
    table.put_item(Item=item)


def _recorded(table: SettingsView, item: dict[str, Any], kind: str, unrecorded: str, *, by: str, at: datetime,
              row_id: str, last4: str | None) -> None:
    """The state row after a change that went through; if it fails, its ``unrecorded`` audit row (written when the
    table takes it) and ``KeyUnrecorded``, so nobody is told the change failed."""
    try:
        _put_state(table, item)
    except (ClientError, BotoCoreError) as error:
        try:
            _audit(table, kind, unrecorded, by=by, at=at, row_id=row_id, last4=last4, error=error)
        except (ClientError, BotoCoreError):
            logger.warning('engineering: the Kiro key\'s unrecorded change could not be audited',
                           extra={'kind': kind, 'error_type': type(error).__name__})
        raise KeyUnrecorded(unrecorded.removesuffix('_unrecorded')) from error


def _code(error: Exception) -> str:
    """AWS's error code of a client error, or the error's type (a connection's error carries none)."""
    code = error.response.get('Error', {}).get('Code') if isinstance(error, ClientError) else None
    return str(code or type(error).__name__)


def _put_parameter(ssm: Any, name: str, kms_key: str, key: str) -> None:
    """The key as a standard-tier SecureString under ``kms_key`` (no fixed monthly cost), the one stored overwritten."""
    ssm.put_parameter(Name=name, Value=key, Type='SecureString', KeyId=kms_key, Overwrite=True, Tier='Standard')


def _audit(table: SettingsView, kind: str, status: str, *, by: str, at: datetime, row_id: str, last4: str | None,
           error: Exception | None = None) -> None:
    """One create-only audit row (the deployment's ``AUDIT#engineering``, or in a workspace its own settings
    partition: ``SettingsView.audit_key``): who, when, what and how it went, the last four at most."""
    item: dict[str, Any] = {**table.audit_key(f'{at.isoformat()}#{row_id}#{status}'), 'kind': kind,
                            'status': status, 'actor': by, 'at': at.isoformat()}
    if last4:
        item['last4'] = last4
    if error is not None:
        item['error_code'] = _code(error)
    put_new_audit_row(table, item)
