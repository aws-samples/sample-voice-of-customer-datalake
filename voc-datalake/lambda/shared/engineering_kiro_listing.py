"""A Kiro key's models listing, the agents API's half (7.615.00, slice D2b-2; voc-lead's 09:47 yes, its six conditions).

A deployment administrator's Refresh models (``POST /agents/engineering/kiro/refresh``), and each key's store, ask the
runtime to list the key's models: the start function's ``list_kiro_models`` hands it on to the runtime's
``kiro_models`` (engineering/runtime/kiro_models_run.py), which lists them in a Kiro session of its own and writes the
result. This module holds the two rows the API reads and writes for it, in voc-agents:

- **The lock**, ``SETTINGS#engineering`` / ``KIRO_MODELS`` (the agents API is that partition's one writer; the runtime
  is denied every write there, engineering-runtime-grants.ts ``hardCapDenyStatement``): ``listing: {id, started_at,
  by, key_at}`` (``by``: who asked, their sub since 8.00.00), the listing under way or the last one asked for (``key_at``: the stored key's ``stored_at``, the key
  it lists), and ``done: {id, key_at}``, the last one that ended before it. It is taken by ONE conditional put
  (``begin``), never a read then a write: on a row with no listing, or over the very listing the read saw (one that
  ended, or one past its 15-minute cap). Two refreshes racing: one put stands, the other is ``ListingUnderWay``
  (409), so one VM.
- **The result**, ``KIRO_LISTING#engineering`` / ``<listing id>`` for the deployment's own scope, and since 8.00.00
  (W7d) ``KIRO_LISTING#<ws>`` / ``<listing id>`` for a workspace's (``listing_partition``): ``{models, listed_at,
  cli_version, unread}``, written once, create-only, by the runtime (its one grant here, ``KIRO_LISTING#*``). A result
  the lock does not name is never read. A workspace's results are keyed by its id, so its hard delete removes them
  (lambda/jobs/workspace_delete/sweeps.py ``fixed_engineering_agents_partitions``); not in its settings partition,
  which holds the hard cap the runtime may never write.

``stored_listing`` answers what the Registry and the Kiro card show: the newest ended listing's models and when, only
when it listed the key stored now (a key removed or replaced since never shows the old key's list), and whether one is
under way. Nothing here reads, holds or logs the key (the runtime's Kiro session reads it, in its VM).

The table and the clock are passed in, so each rule has its test (api/test/test_agents_engineering_kiro_refresh.py).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.engineering_settings_view import SettingsView, as_view
from shared.workspace_ids import is_workspace_id

__all__ = ['CAP_SECONDS', 'ListingUnderWay', 'begin', 'listing_partition', 'release', 'stored_listing']

#: The lock's key, in the scope's engineering settings partition (the key's own row's, engineering_kiro_key.py; a
#: workspace's in its own, 8.00.00: shared/engineering_settings_view.py).
MODELS_SK: Final = 'KIRO_MODELS'
#: The deployment's results' partition: one row per listing, its id the sort key (the runtime's PutItem is held to
#: ``KIRO_LISTING#*``); a workspace's is ``KIRO_LISTING#<ws>`` (``listing_partition``).
LISTING_PREFIX: Final = 'KIRO_LISTING#'
LISTING_PK: Final = f'{LISTING_PREFIX}engineering'
#: A listing's cap: past it, it is over whatever its VM does (the runtime ends it at the same mark).
CAP_SECONDS: Final = 15 * 60


def listing_partition(workspace_id: str | None) -> str:
    """The results' partition of a scope: the deployment's ``KIRO_LISTING#engineering`` (None), or the workspace's own
    ``KIRO_LISTING#<ws>``; ValueError for anything but a workspace id."""
    if workspace_id is None:
        return LISTING_PK
    if not is_workspace_id(workspace_id):
        raise ValueError('a Kiro listing is the deployment\'s or one workspace id\'s')
    return f'{LISTING_PREFIX}{workspace_id}'


class ListingUnderWay(RuntimeError):
    """A listing is under way (asked for, not ended, under its cap): the route answers 409."""


@dataclass(frozen=True)
class Begun:
    """A listing taken: its id and start (epoch seconds), and the ``done`` of the row it replaced (for ``release``)."""

    id: str
    started_at: int
    done: dict[str, Any] | None


def _lock(table: Any) -> dict[str, Any]:
    table = as_view(table)
    return table.get_item(Key={'pk': table.partition, 'sk': MODELS_SK}, ConsistentRead=True).get('Item') or {}


def _result(table: SettingsView, listing_id: object) -> dict[str, Any] | None:
    """A listing's result row, by the id the scope's own lock names, in the scope's own results' partition
    (``listing_partition``)."""
    if not isinstance(listing_id, str) or not listing_id:
        return None
    partition = listing_partition(None if table.workspace is None else table.workspace.ws)
    return table.raw.get_item(Key={'pk': partition, 'sk': listing_id}, ConsistentRead=True).get('Item')


def _map(item: Mapping[str, Any], name: str) -> dict[str, Any] | None:
    value = item.get(name)
    return dict(value) if isinstance(value, dict) and isinstance(value.get('id'), str) else None


def _started_at(listing: Mapping[str, Any]) -> int:
    value = listing.get('started_at')   # (a Decimal as the table answers it)
    return int(value) if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool) else 0


def begin(table: Any, *, listing_id: str, by: str, now: int, key_at: str) -> Begun:
    """Take the lock for a new listing ``listing_id`` of the key stored at ``key_at`` (the module docstring), or
    ``ListingUnderWay``; the running scope's lock (``as_view``)."""
    table = as_view(table)
    item = _lock(table)
    listing, done = _map(item, 'listing'), _map(item, 'done')
    condition, values = 'attribute_not_exists(listing)', {}
    if listing is not None:
        ended = _result(table, listing['id']) is not None
        if not ended and now - _started_at(listing) < CAP_SECONDS:
            raise ListingUnderWay('a listing is under way')
        if ended:
            done = {'id': listing['id'], 'key_at': listing.get('key_at')}
        condition, values = 'listing.id = :seen', {':seen': listing['id']}
    new: dict[str, Any] = {'pk': table.partition, 'sk': MODELS_SK,
                           'listing': {'id': listing_id, 'started_at': now, 'by': by, 'key_at': key_at}}
    if done:
        new['done'] = done
    try:
        table.put_item(Item=new, ConditionExpression=condition,
                       **({'ExpressionAttributeValues': values} if values else {}))
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise ListingUnderWay('a listing is under way') from None
        raise
    return Begun(id=listing_id, started_at=now, done=done)


def release(table: Any, begun: Begun) -> None:
    """Give back a lock whose listing never started (the start refused or out of reach): the row as it was before,
    unless another listing has taken it since."""
    table = as_view(table)
    item: dict[str, Any] = {'pk': table.partition, 'sk': MODELS_SK}
    if begun.done:
        item['done'] = begun.done
    try:
        table.put_item(Item=item, ConditionExpression='listing.id = :mine',
                       ExpressionAttributeValues={':mine': begun.id})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def stored_listing(table: Any, *, now: int, key_at: str | None) -> dict[str, Any]:
    """``{listed_at, models, unread, under_way}``: the newest ended listing the lock names (its own, else ``done``),
    and only one of the key stored now (``key_at``, the key's ``stored_at``); none listed otherwise."""
    table = as_view(table)
    item = _lock(table)
    listing, done = _map(item, 'listing'), _map(item, 'done')
    own = _result(table, listing['id']) if listing else None
    under_way = listing is not None and own is None and now - _started_at(listing) < CAP_SECONDS
    shown, of = (own, listing) if own is not None else (_result(table, done['id']) if done else None, done)
    if shown is None or of is None or not key_at or of.get('key_at') != key_at:
        return {'listed_at': None, 'models': [], 'unread': None, 'under_way': under_way}
    unread = shown.get('unread')
    return {'listed_at': shown.get('listed_at'), 'models': [str(model) for model in shown.get('models') or []],
            'unread': str(unread) if unread else None, 'under_way': under_way}
