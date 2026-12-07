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
  (``radar_brand_malformed``: shared/radar_brands.py ``is_brand_key``), and a row form the family does not have
  (``unknown_radar_row``: a ``RADARSCAN`` row other than ``LOCK`` / ``LAST``, a brand's scan row other than
  ``STATE``).
- **A running scan stops the step** (``scan_running``, the step's page guard): a scan writes its brands' state and
  releases while the copy walks them, so every page holding a Radar row reads the deployment's ``LOCK`` (a strongly
  consistent get) and refuses (``radar_scan_running``) while it has not expired, a scan started during the walk
  included; an expired lock is copied as it is (default's first scan claims over it).
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.radar_brands import is_brand_key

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


class Refused(copier.ItemRefused):
    """A Radar row the step will not copy: the engine's ItemRefused for the family (``radar``), with its ``reason`` (a
    fixed code), named in migrate_copy.py ``REFUSALS`` too, so the step stops on it by name even when this module and
    the engine were loaded apart."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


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
            if not is_brand_key(pk.removeprefix(head)):
                raise Refused(RADAR_BRAND_MALFORMED)
            if head == SCAN_BRAND_PREFIX and sk != BRAND_STATE_SK:
                raise Refused(UNKNOWN_RADAR_ROW)
            return item
    return item  # SETTINGS#radar's config, brands and version (the family's forms admit no other)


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
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return sys.maxsize
