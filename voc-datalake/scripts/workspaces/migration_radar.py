"""3h-M2, the Radar (docs/multi-workspace.md, the row families' "Radar"): the rules of the ``radar`` copy step that the
generic engine (migration_copy.py) does not hold. The step is scripts/workspaces/migrate_copy.py's; this module holds
the decisions, every store injected.

- **The rows** (voc-radar, the family ``radar``): the scan's ``RADARSCAN`` / ``LOCK`` (a running scan's claim, its
  ``expires_at``) and ``LAST`` (the latest scan's outcome), each brand's ``RADARSCAN#{brand}`` / ``STATE`` (where its
  searches resume) and ``RELEASE#{brand}`` timeline, and the settings a workspace has of its own, ``SETTINGS#radar`` /
  ``config``, ``brands`` and ``version`` (shared/radar_keys.py). Each moves under default's prefix with every attribute
  as it is (``radar_item``); the table has no index. The reviews' rows (``RADAR#``, ``RADARID#``) and the other
  settings rows are other families (``radar_reviews``, ``radar_settings_other``, blockers M1 refuses on).
- **Listed before the rows** (migration_copy.py ``_radar_listing``): default's hard delete reaches a brand's partitions
  only through the owner list, ``WS#{d}#RADAR_OWNED`` / ``{partition}`` (jobs/workspace_delete/sweeps.py
  ``_radar_partitions``), so each is listed before any of its rows is written, as the scan lists one before it writes.
- **Refused before any write** (``radar_item``, in the dry run too): a brand partition whose key is not a brand key
  (``radar_brand_malformed``: not a key shared/radar_brands.py ``brand_key`` makes, letters of any script kept:
  ``is_brand``), a row form the family does not have
  (``unknown_radar_row``: a ``RADARSCAN`` row other than ``LOCK`` / ``LAST``, a brand's scan row other than
  ``STATE``), and settings over a workspace's limits (``radar_settings_over_limits``: a ``config`` its routes'
  ``validate_settings`` refuses, a ``brands`` list of more than ``MAX_LIST_BRANDS``).
- **A running scan stops the step** (``scan_running``, the step's page guard): a scan writes its brands' state and
  releases while the copy walks them, so every page holding a Radar row reads the deployment's ``LOCK`` (a strongly
  consistent get) and refuses (``radar_scan_running``) while it has not expired, a scan started during the walk
  included; an expired lock is copied as it is (default's first scan claims over it).
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.radar_brands import MAX_BRAND_CHARS, MAX_LIST_BRANDS, brand_key
from shared.radar_settings import validate_settings

FAMILY: Final = 'radar'
SCAN_PK: Final = 'RADARSCAN'
SCAN_SORT_KEYS: Final = frozenset({'LOCK', 'LAST'})
LOCK_SK: Final = 'LOCK'
BRAND_STATE_SK: Final = 'STATE'
SCAN_BRAND_PREFIX: Final = 'RADARSCAN#'
RELEASE_PREFIX: Final = 'RELEASE#'
RADAR_BRAND_MALFORMED: Final = 'radar_brand_malformed'
UNKNOWN_RADAR_ROW: Final = 'unknown_radar_row'
RADAR_SCAN_RUNNING: Final = 'radar_scan_running'
RADAR_SETTINGS_OVER_LIMITS: Final = 'radar_settings_over_limits'
#: The settings rows a workspace's routes bound (shared/radar_keys.py ``radar_settings_key``).
SETTINGS_CONFIG_SK: Final = 'config'
SETTINGS_BRANDS_SK: Final = 'brands'


class Refused(copier.FamilyRefused):
    """A Radar row the step will not copy (the family ``radar``), named in migrate_copy.py ``REFUSALS``."""

    of = FAMILY


def is_brand(value: str) -> bool:
    """A brand key as the writers make it (shared/radar_brands.py ``brand_key``, which keeps letters of any script:
    ``nestlé-café``): a non-empty key that is its own ``brand_key``, or one cut at the cap (``MAX_BRAND_CHARS``) right
    after a separator, which ``brand_key`` makes when lower-casing grew a long label (it cuts after it strips).
    ``is_brand_key``'s ASCII pattern, the queue's and config's check, would refuse such a deployment's brands for
    good."""
    if not value:
        return False
    if brand_key(value) == value:
        return True
    stem = value.rstrip('-_')
    # the fold makes one '-' of a run of non-word characters, so no two '-' side by side ('_' is a word character)
    return len(value) == MAX_BRAND_CHARS and brand_key(value) == stem and '--' not in value[len(stem):]


def radar_item(item: dict[str, Any]) -> dict[str, Any]:
    """A copied Radar row as it is; ItemRefused for a brand key not shaped like one (``radar_brand_malformed``) or a row
    form the family does not have (``unknown_radar_row``). The source row's keys are in ``migrated_from``."""
    source = item[copier.MIGRATED_FROM]
    pk, sk = str(source['pk']), str(source['sk'])
    if pk == SCAN_PK:
        if sk not in SCAN_SORT_KEYS:
            raise Refused(UNKNOWN_RADAR_ROW)
        return item
    for head in (SCAN_BRAND_PREFIX, RELEASE_PREFIX):
        if pk.startswith(head):
            if not is_brand(pk.removeprefix(head)):
                raise Refused(RADAR_BRAND_MALFORMED)
            if head == SCAN_BRAND_PREFIX and sk != BRAND_STATE_SK:
                raise Refused(UNKNOWN_RADAR_ROW)
            return item
    _within_limits(sk, item)
    return item  # SETTINGS#radar's config, brands and version (the family's forms admit no other)


def _within_limits(sk: str, item: Mapping[str, Any]) -> None:
    """Refused (``radar_settings_over_limits``) for settings a workspace's own routes would not save: a ``config``
    whose cadence, ``max_brands`` or ``query_cap`` shared/radar_settings.py ``validate_settings`` refuses, or a
    ``brands`` list that is not one or holds more than ``MAX_LIST_BRANDS`` brands (shared/radar_brands.py)."""
    if sk == SETTINGS_CONFIG_SK:
        try:
            validate_settings(item)
        except ValueError:
            raise Refused(RADAR_SETTINGS_OVER_LIMITS) from None
    elif sk == SETTINGS_BRANDS_SK:
        brands = item.get('brands', [])
        if not isinstance(brands, list) or len(brands) > MAX_LIST_BRANDS:
            raise Refused(RADAR_SETTINGS_OVER_LIMITS)


#: The deployment's scan lock (shared/radar_keys.py ``scan_key('LOCK', workspace=None)``).
LOCK_KEY: Final = {'pk': SCAN_PK, 'sk': LOCK_SK}


def scan_running(now: Callable[[], datetime], read_lock: Callable[[], Mapping[str, Any] | None],
                 by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """Refused (``radar_scan_running``) when the deployment's scan holds its ``LOCK`` at ``now``: read on every page
    that holds a Radar row (``read_lock``, a strongly consistent get, under the page's lock in ``--apply``), never only
    on the page the Scan returns it in, so no page is copied while a scan writes the rows the copy walks, a scan
    started during the walk included (``expires_at``, whole seconds; shared/radar_scan's claim)."""
    if not by_family.get(FAMILY):
        return
    lock = read_lock()
    if lock is not None and _expires(lock) >= int(now().timestamp()):
        raise Refused(RADAR_SCAN_RUNNING)


def _expires(row: Mapping[str, Any]) -> int:
    """A lock's ``expires_at`` as whole seconds; a lock with none, or one not a number, counts as held (never read as
    expired: the step refuses rather than copy under a scan it cannot tell has ended)."""
    value = row.get('expires_at')
    if isinstance(value, bool) or not isinstance(value, int | Decimal | str):
        return sys.maxsize
    try:
        return int(value)
    except (ValueError, ArithmeticError):  # a string not a whole number; a Decimal NaN or infinity
        return sys.maxsize
