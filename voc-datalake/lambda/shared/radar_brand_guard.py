"""A workspace's Radar brand guard: a brand-list save cannot drop a brand a source is being saved to name (8.00.00,
G225; docs/radar.md -> Review sources).

The brand list lives in voc-radar, the sources' lists in voc-aggregates (``WS#{ws}#PLUGIN_CONFIG``,
shared/plugin_configs.py), so no one transaction holds both. The guard row sits in the sources' own partition::

    pk WS#{ws}#PLUGIN_CONFIG   sk #RADAR_BRANDS   brands (the list's brand keys), rev (a random token), updated_at

and the two writers meet on it:

* **A brand-list save** (``guard_brand_list``, the Radar API) reads the partition strongly consistent (every config
  row with its ``updated_at``, and the guard), refuses (409, naming them) when a saved source names a brand the new
  list drops, then writes the guard in one transaction: its put, conditioned on the guard's ``rev`` as read, and a
  ``ConditionCheck`` of each config row it read, on that ``updated_at``. A source saved since the read fails the
  transaction (409). A plugin's FIRST list, saved between the read and the transaction, has no row to check: the
  partition is read again once the guard landed, and a source found naming a dropped brand puts the guard back
  (``_restore``) and answers the 409. Only then is the list written (by the caller): a fault in between leaves the
  guard without the dropped brands while the list still holds them, so a source naming one is refused until the next
  save of the list (failing closed).
* **A source save** (shared/plugin_configs.py ``save_configs``) whose list names a brand checks, in its own
  transaction, that the guard holds that brand (or that no guard exists yet). A save that lands after the guard
  dropped the brand is a 409 (``BRAND_REMOVED``); one that landed before it is in the brand save's read, or its re-read.

The deployment's brand list stays unchecked, by design: its sources live in the shared secret, which the Radar API
does not read (docs/radar.md).
"""
from __future__ import annotations

import secrets
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT, cancellation_codes
from shared.exceptions import ConflictError
from shared.plugin_configs import (
    BRAND_GUARD_BRANDS,
    BRAND_GUARD_REV,
    BRAND_GUARD_SK,
    CONFIGS_KEY,
    brand_guard_key,
)
from shared.radar_brands import named_brand_keys, sources_naming
from shared.timestamps import now_iso
from shared.ws_repo import MAX_TRANSACT_ITEMS, WorkspaceTable, plugin_config_pk

__all__ = ['GuardedConfigs', 'guard_brand_list', 'read_guarded_configs']

#: The 409 of a brand-list save that lost to a source save, or to another brand-list save, made since its read.
BRANDS_CHANGED: Final = ('A source or the brand list of this workspace was saved while you were editing. '
                         'Reload to see the latest, then save again.')
_LOST_RACE: Final = frozenset({CONDITION_FAILED, TRANSACTION_CONFLICT})
#: A guard row read with no text ``rev`` (hand-edited): the next save conditions on that, so it is never locked out.
NO_REV: Final = ''


@dataclass(frozen=True)
class GuardedConfigs:
    """The partition as one strongly consistent read found it: each plugin's list (its JSON text), each config row's
    ``updated_at`` as stored (None: a row from before the stamp), and the guard's ``rev`` and brand keys (``rev``
    None: no guard row; ``NO_REV``: a guard row holding no readable ``rev``)."""

    configs: dict[str, str]
    stamps: dict[str, object]
    rev: str | None
    brands: frozenset[str]


def read_guarded_configs(table: WorkspaceTable) -> GuardedConfigs:
    """Every config row of the table's workspace and its brand guard: one paged, strongly consistent Query of its
    ``WS#{ws}#PLUGIN_CONFIG`` partition."""
    configs: dict[str, str] = {}
    stamps: dict[str, object] = {}
    rev: str | None = None
    brands: frozenset[str] = frozenset()
    for item in table.iter_query('pk', plugin_config_pk(table.scope), ConsistentRead=True):
        sort_key = item.get('sk')
        if sort_key == BRAND_GUARD_SK:
            stored_rev = item.get(BRAND_GUARD_REV)
            rev = stored_rev if isinstance(stored_rev, str) and stored_rev else NO_REV
            listed = item.get(BRAND_GUARD_BRANDS)
            brands = frozenset(key for key in listed if isinstance(key, str)) if isinstance(listed, list) else frozenset()
        elif isinstance(sort_key, str) and isinstance(item.get(CONFIGS_KEY), str):
            configs[sort_key] = item[CONFIGS_KEY]
            stamps[sort_key] = item.get('updated_at')
    return GuardedConfigs(configs, stamps, rev, brands)


def _refusal(configs: Mapping[str, str], missing: set[str]) -> ConflictError:
    named = sources_naming(configs, missing)
    return ConflictError(f"These sources name a Radar brand this list does not hold ({', '.join(sorted(missing))}): "
                         f"{', '.join(named)}. "
                         'Remove the Radar brand from each of them first, or keep the brand in the list '
                         '(renaming a brand changes its key).')


def _refuse_dropping_named(configs: Mapping[str, str], kept: set[str]) -> None:
    """409 when a saved source names a brand ``kept`` does not hold. Judged on what the sources name, never on the
    stored list, so a malformed stored list never blocks the save that repairs it."""
    missing = named_brand_keys(configs) - kept
    if missing:
        raise _refusal(configs, missing)


def _rev_condition(rev: str | None) -> dict[str, Any]:
    """The guard put's condition: the guard is still the one read (its ``rev``; still one with none), or still
    absent."""
    if rev is None:
        return {'ConditionExpression': 'attribute_not_exists(pk)'}
    if rev == NO_REV:
        return {'ConditionExpression': 'attribute_exists(pk) AND attribute_not_exists(#rev)',
                'ExpressionAttributeNames': {'#rev': BRAND_GUARD_REV}}
    return {'ConditionExpression': '#rev = :rev', 'ExpressionAttributeNames': {'#rev': BRAND_GUARD_REV},
            'ExpressionAttributeValues': {':rev': rev}}


def _row_checks(table: WorkspaceTable, stamps: Mapping[str, object]) -> list[dict[str, Any]]:
    """A ``ConditionCheck`` of each config row read: still there, its ``updated_at`` as read (or still none)."""
    checks: list[dict[str, Any]] = []
    for plugin, stamp in sorted(stamps.items()):
        key = {'pk': plugin_config_pk(table.scope), 'sk': plugin}
        if stamp is None:
            checks.append({'ConditionCheck': {
                'Key': key, 'ConditionExpression': 'attribute_exists(pk) AND attribute_not_exists(#at)',
                'ExpressionAttributeNames': {'#at': 'updated_at'}}})
        else:
            checks.append({'ConditionCheck': {
                'Key': key, 'ConditionExpression': '#at = :at',
                'ExpressionAttributeNames': {'#at': 'updated_at'}, 'ExpressionAttributeValues': {':at': stamp}}})
    return checks


def _guard_item(table: WorkspaceTable, brands: Iterable[str], rev: str) -> dict[str, Any]:
    return {**brand_guard_key(table.scope), BRAND_GUARD_BRANDS: sorted(set(brands)), BRAND_GUARD_REV: rev,
            'updated_at': now_iso()}


def _write_guard(table: WorkspaceTable, kept: set[str], read: GuardedConfigs) -> str:
    """The guard put and the row checks, in one transaction; its new ``rev``. 409 (``BRANDS_CHANGED``) when a row or
    the guard moved since ``read``."""
    rev = secrets.token_hex(8)
    checks = _row_checks(table, read.stamps)
    if len(checks) + 1 > MAX_TRANSACT_ITEMS:
        raise ValueError(f'a workspace holds at most {MAX_TRANSACT_ITEMS - 1} config lists for the brand guard')
    entries = [{'Put': {'Item': _guard_item(table, kept, rev), **_rev_condition(read.rev)}}, *checks]
    try:
        table.transact_write_items(entries)
    except ClientError as error:
        if any(code in _LOST_RACE for code in cancellation_codes(error)):
            raise ConflictError(BRANDS_CHANGED) from error
        raise
    return rev


def _restore(table: WorkspaceTable, brands: Iterable[str], rev: str) -> None:
    """Put the guard back holding ``brands``, while it is still the one this save wrote (``rev``): a later save's
    guard is never overwritten. Best effort: the caller answers its 409 either way."""
    try:
        table.put_item(_guard_item(table, brands, secrets.token_hex(8)), **_rev_condition(rev))
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise


def guard_brand_list(table: WorkspaceTable, kept: set[str], listed_before: set[str]) -> None:
    """Before a workspace's brand list is saved holding the brand keys ``kept`` (``listed_before``: the keys of the
    list it replaces, as stored): refuse (409) a drop of a brand a saved source names, then write the guard, then
    read the partition again for a first list saved meanwhile. ``table``: voc-aggregates through the workspace's
    view. The caller writes the list after it returns."""
    read = read_guarded_configs(table)
    _refuse_dropping_named(read.configs, kept)
    rev = _write_guard(table, kept, read)
    after = read_guarded_configs(table)
    missing = named_brand_keys(after.configs) - kept
    if missing:
        _restore(table, kept | missing | listed_before | read.brands, rev)
        raise _refusal(after.configs, missing)
