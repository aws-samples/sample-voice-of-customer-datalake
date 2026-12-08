"""3h-M2, the Radar's reviews (docs/multi-workspace.md, the row families' "Radar"): the rules of the ``radar-reviews``
copy step that the generic engine (migration_copy.py) does not hold. The step is scripts/workspaces/migrate_copy.py's;
this module holds the decisions, every store injected.

- **The rows** (voc-radar, the family ``radar_reviews``; shared/radar_store.py): each review,
  ``RADAR#{brand}#ITEMS#{yyyy-mm}`` / ``{day}#{feedback id}`` (the processor's enriched feedback item re-keyed); its
  daily counters, ``RADAR#{brand}#{metric}`` / ``{day}`` (``daily_total``, ``daily_sentiment#{label}``,
  ``daily_category#{category}``, ``category_sentiment#{category}#{label}``); and its dedupe marker,
  ``RADARID#{brand}`` / ``{feedback id}``, naming its review (``item_pk``, ``item_sk``). In a workspace the same forms
  sit under ``WS#{ws}#`` (R1, 7.336.00), each partition named in the owner list ``WS#{ws}#RADAR_OWNED`` before its
  rows, which default's hard delete (jobs/workspace_delete/sweeps.py ``_radar_partitions``) and voc-retention's Radar
  walk (R2, jobs/retention/radar_walk.py) read: the engine lists each copied partition there first
  (migration_copy.py ``_radar_listing``).
- **Rewritten** (``review_row``): a marker's ``item_pk`` names default's partition of its review; a review's object
  links (``s3_raw_uri``, ``also_in_files``) name default's copies (``ws/{d}/raw/…``, shared/retention.py
  ``migration_copy_key``, the feedback items' rule: the erasure follows them), each copy made first when missing.
  Counters are copied as they are: they are the reviews' own sums, and M3's delta copies any written since.
- **Refused before any write**, in the dry run too: a brand key not shaped like one (``radar_brand_malformed``), a row
  form the family does not have (``unknown_radar_review_row``: a review partition whose month is not one, a review or
  a counter whose sort key is not a day's, a metric the store does not write), a marker naming no review of its own
  brand (``radar_marker_malformed``), and (the page guard) a marker whose review the deployment does not hold
  (``radar_marker_orphan``: its copy would point nowhere; the writer's transaction puts both, and retention's erasure
  deletes a marker before its review, so an orphan is only a delete landing between the page's read and the guard's
  get, which a rerun clears) or a running scan (``radar_scan_running``, the ``radar`` step's rule: the scan's lock,
  though the reviews' writer is the processor, whose rows written during the walk M3's delta copies).
"""
from __future__ import annotations

import re
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier
import migration_radar as radar_rules  # this folder too: the Radar's own rules (its scan lock)


FAMILY: Final = 'radar_reviews'
REVIEW_PREFIX: Final = 'RADAR#'
MARKER_PREFIX: Final = 'RADARID#'
ITEMS_MARK: Final = '#ITEMS#'
RADAR_BRAND_MALFORMED: Final = radar_rules.RADAR_BRAND_MALFORMED
UNKNOWN_REVIEW_ROW: Final = 'unknown_radar_review_row'
MARKER_MALFORMED: Final = 'radar_marker_malformed'
MARKER_ORPHAN: Final = 'radar_marker_orphan'
#: The review links the feedback items' copy rewrites (migrate_copy.py ``feedback_item``), which a review carries over
#: from its feedback item.
LINKS: Final = ('s3_raw_uri', 'also_in_files')
#: The counters' metrics (shared/radar_store.py ``_metrics`` and the daily total). A label is the model's own text
#: (one segment: the writer adds it last); a category is a config name and may hold anything, ``#`` too.
_METRIC: Final = re.compile(r'daily_total|daily_sentiment#[^#]+|daily_category#.+|category_sentiment#.+#[^#]+')
#: The feedback item's index keys a review drops (shared/radar_store.py ``_FEEDBACK_INDEX_KEYS``: voc-radar has no
#: index); a review written before the writer dropped ``gsi4pk`` and ``gsi5pk`` still holds them, the deployment's.
INDEX_KEYS: Final = ('gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk', 'gsi4pk', 'gsi5pk')


def _is_brand(value: str) -> bool:
    """A brand key as the processor keys a review: the radar step's one rule (migration_radar.py ``is_brand``: its own
    ``brand_key``, or one cut at the cap right after a separator), so a brand whose scan state moved never refuses its
    reviews."""
    return radar_rules.is_brand(value)


def _is_day(value: str) -> bool:
    try:
        return len(value) == 10 and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


class Refused(copier.ItemRefused):
    """A review row the step will not copy: the engine's ItemRefused for the family, with its ``reason``, named in
    migrate_copy.py ``REFUSALS`` too."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


def _brand_and_rest(pk: str, prefix: str) -> tuple[str, str]:
    """A source partition's brand and what follows it (``''`` for none); Refused for a brand not shaped like one."""
    brand, _, rest = pk.removeprefix(prefix).partition('#')
    if not _is_brand(brand):
        raise Refused(RADAR_BRAND_MALFORMED)
    return brand, rest


def kind_of(source_pk: str, source_sk: str) -> str:
    """``review``, ``counter`` or ``marker`` for a source row of the family; Refused for a form it does not have."""
    if source_pk.startswith(MARKER_PREFIX):
        brand, rest = _brand_and_rest(source_pk, MARKER_PREFIX)
        if rest or not source_sk or not brand:
            raise Refused(UNKNOWN_REVIEW_ROW)
        return 'marker'
    _brand, rest = _brand_and_rest(source_pk, REVIEW_PREFIX)
    day, _, feedback_id = source_sk.partition('#')
    if rest.startswith('ITEMS#'):
        # its month is its day's (shared/radar_store.py ``radar_item``: ``_items_pk(brand, day[:7])``)
        if not _is_day(day) or rest.removeprefix('ITEMS#') != day[:7] or not feedback_id:
            raise Refused(UNKNOWN_REVIEW_ROW)
        return 'review'
    if not _METRIC.fullmatch(rest) or not _is_day(source_sk):
        raise Refused(UNKNOWN_REVIEW_ROW)
    return 'counter'


def _review_of(marker: Mapping[str, Any], brand: str) -> tuple[str, str]:
    """The deployment's review key a marker names, held to its own brand's review partitions and its own feedback id
    (the marker's sort key; shared/radar_store.py ``_transaction``); Refused otherwise."""
    item_pk, item_sk = marker.get('item_pk'), marker.get('item_sk')
    if not isinstance(item_pk, str) or not isinstance(item_sk, str) or not item_sk:
        raise Refused(MARKER_MALFORMED)
    if not item_pk.startswith(f'{REVIEW_PREFIX}{brand}{ITEMS_MARK}') or item_sk.partition('#')[2] != marker.get('sk'):
        raise Refused(MARKER_MALFORMED)
    kind_of(item_pk, item_sk)  # a review's own form, or Refused
    return item_pk, item_sk


def review_row(item: dict[str, Any], *, copied_uri: Callable[[object], str]) -> dict[str, Any]:
    """A copied row of the family (the keys' rewrite done) as default holds it: a marker naming default's review, a
    review naming default's copies of its objects (``copied_uri``: the feedback items' own rule, each copy made first
    when missing; its refusal is the caller's to name, migrate_copy.py ``_transforms``), a counter as it is. Refused
    for a form the family does not have."""
    source = item[copier.MIGRATED_FROM]
    source_pk, source_sk = str(source['pk']), str(source['sk'])
    kind = kind_of(source_pk, source_sk)
    ws = str(item['pk']).split('#', 2)[1]
    if kind == 'marker':
        item_pk, _item_sk = _review_of(item, source_pk.removeprefix(MARKER_PREFIX))
        return {**item, 'item_pk': f'WS#{ws}#{item_pk}'}
    if kind == 'counter':
        return item
    rewritten = {name: value for name, value in item.items() if name not in INDEX_KEYS}
    if item.get('s3_raw_uri') is not None:
        rewritten['s3_raw_uri'] = copied_uri(item['s3_raw_uri'])
    links = item.get('also_in_files')
    if links is not None:
        copied = [copied_uri(uri) for uri in links]
        rewritten['also_in_files'] = set(copied) if isinstance(links, (set, frozenset)) else copied
    return rewritten


def page_guard(now: Callable[[], datetime], read_lock: Callable[[], Mapping[str, Any] | None],
               read_source: Callable[[Mapping[str, str]], Mapping[str, Any] | None],
               by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """The step's whole-page rule: no running scan (the ``radar`` step's lock rule, migration_radar.py
    ``scan_running``), and every marker's review held by the deployment (``read_source``, a strongly consistent get
    each), before anything of the page is written."""
    rows = by_family.get(FAMILY) or ()
    if not rows:
        return
    try:
        radar_rules.scan_running(now, read_lock, {radar_rules.FAMILY: rows})
    except radar_rules.Refused as refused:
        raise Refused(refused.reason) from refused
    for row in rows:
        source_pk, source_sk = str(row['pk']), str(row['sk'])
        if kind_of(source_pk, source_sk) != 'marker':
            continue
        item_pk, item_sk = _review_of(row, source_pk.removeprefix(MARKER_PREFIX))
        if read_source({'pk': item_pk, 'sk': item_sk}) is None:
            raise Refused(MARKER_ORPHAN)
