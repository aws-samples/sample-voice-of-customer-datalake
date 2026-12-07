"""3h-M2, the voc-projects wave, P4 (docs/multi-workspace.md, the row families' "Documents Library"): the rules of the
``library`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions, every store injected.

- **An item before its passages** (``register_page``): default's hard delete reaches an item's passages
  (``WS#{d}#LIBRARY_CHUNKS#{item}``) only through its ``ITEM#{item}`` row in ``WS#{d}#LIBRARY`` (jobs/workspace_delete/
  sweeps.py's ``library`` owner list, shared/library_keys.py ``listed_chunk_partitions``). So before a page's passages
  are copied, each one's item row is put in default first, copied from the deployment's library (its ``ITEM#`` rows,
  read whole under each page's lock): the same row the Scan copies when it reaches it (counted ``already`` then).
- **The objects** (``moves_of``): each item's ``original`` and ``extracted`` under ``library/{item}/`` (shared/
  library_keys.py ``original_key``, ``extracted_key``) copied under ``ws/{d}/library/{item}/`` by the projects' copy
  (the objects step's engine, migration_objects.py ``copy_object`` through migration_row_objects.py
  ``copy_row_object``: a HEAD, the GET of that version, a PUT only if absent, headers, tags and the KMS key kept, the
  copy read back), once a run, before the rows;
  one not there (an upload never finished, an extraction that failed) is counted missing. No object of these names
  fires a notification. The item row's ``s3_key`` names its copy (``library_item``); every reader rebuilds the key
  from the item's id and scope, the workspace export reads ``s3_key``.
- **No item in flight** (``check_row``): an item ``pending`` within its upload's 16 minutes (its link still open) or
  ``extracting`` within 76 (its worker may still be writing its passages and text at the deployment's keys: an async
  event may wait an hour, lib/stacks/api-assist-workers.ts ``maxEventAge``, then run 15 minutes), or ``ready`` or
  ``failed`` within 16 (a duplicate delivery begun before then may still be writing), refuses the step
  (``library_item_in_flight``): rerun once it settled. The app reads an extraction ``stale`` after 16 minutes; this
  step waits for the worker's full reach. Past its window an item is copied as it is.
- **Nothing unlisted is copied**: passages of an item the library does not hold (``orphan_library_chunks``: a worker
  whose item was deleted stopped before dropping its output; no reader reaches them, so the operator deletes that
  ``LIBRARY_CHUNKS#`` partition in the deployment, then reruns), an item row gone since the page was read
  (``library_item_gone``: a rerun reads it again), an item id not shaped like one (``malformed_id``), a row of the
  library's partition that is none of its items, slug guards and count, or a passage's partition row that is no
  passage (``unknown_library_row``), an item whose ``s3_key`` is not its own original's (``library_object_elsewhere``:
  its copy would lose the object it names), and any listing index (``unknown_listing_index``) refuse.
- **As they are:** the count (``META``'s ``items``, the scope's own), the slug guards, an item's ``project_id`` (the
  projects' copy keeps every project id) and its creator's name, and the passages' embeddings (stored with the
  passage, no index to copy). An item pending or extracting whose start cannot be read refuses
  (``library_item_window_unknown``): the app never reads it as over either; delete or re-upload it in the deployment.
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier
import migration_row_objects as objects

from shared.library_keys import (
    CHUNK_SK_PREFIX,
    ITEM_SK_PREFIX,
    LIBRARY_CHUNKS_PREFIX,
    LIBRARY_PK,
    SLUG_SK_PREFIX,
    extracted_key,
    is_item_id,
    item_key,
    original_key,
)
from shared.timestamps import parse_iso
from shared.ws_repo import WorkspaceScope

FAMILY: Final = 'library'
#: The library's count row (shared/library_store.py ``_COUNT_SK``).
COUNT_SK: Final = 'META'
#: How long an upload's link may still write (shared/library_store.py ``STALE_UPLOAD_SECONDS``: 16 minutes).
UPLOAD_WINDOW_SECONDS: Final = 16 * 60
#: How long an extraction's worker may still write: its async event may wait up to an hour before it runs
#: (lib/stacks/api-assist-workers.ts ``maxEventAge``, the worker checks no age), then run 15 minutes; one more for the
#: clocks. Longer than the app's own 16 (shared/library_store.py ``STALE_EXTRACTION_SECONDS``), which a retry reads.
EXTRACTION_WINDOW_SECONDS: Final = 76 * 60
#: How long a just-ready item may still be written: a duplicate delivery of its extraction event that began before it
#: turned ``ready`` keeps writing its passages and text under the same token (shared/library_worker.py
#: ``_still_claimed``), at most the worker's 15 minutes; one more for the clocks. A delivery after it is refused at its
#: start (``run``: the item no longer ``extracting``).
READY_OVERLAP_SECONDS: Final = 16 * 60
ITEM_IN_FLIGHT: Final = 'library_item_in_flight'
#: An item pending or extracting whose start time is missing or unreadable: never past its window in the app either.
ITEM_WINDOW_UNKNOWN: Final = 'library_item_window_unknown'
ORPHAN_LIBRARY_CHUNKS: Final = 'orphan_library_chunks'
#: An ``ITEM#`` row of the page the library's read no longer holds: deleted between the two reads; a rerun reads it.
ITEM_GONE: Final = 'library_item_gone'
#: An item whose ``s3_key`` is not its own original's (shared/library_keys.py ``original_key``).
OBJECT_ELSEWHERE: Final = 'library_object_elsewhere'
MALFORMED_ID: Final = 'malformed_id'
UNKNOWN_LIBRARY_ROW: Final = 'unknown_library_row'
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'
REGISTRY_DIFFERS: Final = 'registry_differs'


class Refused(copier.ItemRefused):
    """A row the library step will not copy: the engine's ItemRefused for the family, with its ``reason``."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


def page_library(item_ids: Iterable[str],
                 read: Callable[[Mapping[str, str]], Mapping[str, Any] | None]) -> dict[str, Mapping[str, Any]]:
    """The deployment's items a page names, by id: each one's ``ITEM#`` row read at its key (``read``: a consistent
    get), each id once; an id not shaped like one is not read (``check_row`` refuses it), an item gone is absent
    (``check_row`` names it). A page reads its own items only, never the whole ``LIBRARY`` partition."""
    found: dict[str, Mapping[str, Any]] = {}
    for item_id in sorted(set(item_ids)):
        if not is_item_id(item_id):
            continue
        row = read(item_key(item_id, workspace=None))  # deployment: the source's item
        if row is not None:
            found[item_id] = row
    return found


def state_of(item_id: str, item: Mapping[str, Any]) -> tuple[str, str, str, str]:
    """An item's identity as the once-a-run set keeps it: its id with its status, extraction time and version, so an
    item that changed during the run (a failed one retried to ready) has its objects copied again, never skipped."""
    return (item_id, str(item.get('status')), str(item.get('extracted_at')), str(item.get('version')))


def _item_id_of(sk: str) -> str | None:
    """The item an ``ITEM#`` sort key names; None for the library's other rows (slug guards, count)."""
    return sk.removeprefix(ITEM_SK_PREFIX) if sk.startswith(ITEM_SK_PREFIX) else None


def item_of(row: Mapping[str, Any]) -> str | None:
    """The item a source row of the family is or belongs to: an ``ITEM#`` row's id, a passage's partition's id;
    None for the library's slug guards and count."""
    pk, sk = str(row.get('pk', '')), str(row.get('sk', ''))
    if pk.startswith(LIBRARY_CHUNKS_PREFIX):
        return pk.removeprefix(LIBRARY_CHUNKS_PREFIX)
    return _item_id_of(sk)


def in_flight(item: Mapping[str, Any], now: datetime) -> bool:
    """Whether an item may still be written by the deployment: ``pending`` since less than ``UPLOAD_WINDOW_SECONDS``
    (its upload's link still open), or ``extracting`` since less than ``EXTRACTION_WINDOW_SECONDS`` (its worker may be
    running), or ``ready`` or ``failed`` since less than ``READY_OVERLAP_SECONDS`` (its ``extracted_at``, a failed
    one's ``updated_at``: a duplicate delivery may still be writing its passages), read at ``now`` (a time without a
    zone taken as UTC, as shared/timestamps.py ``parse_iso`` reads it). One past its window is not, nor a ``ready`` or
    ``failed`` item without a readable time (an older item, its extraction long over)."""
    status = item.get('status')
    if status in ('ready', 'failed'):
        # A duplicate delivery begun while it was extracting keeps writing under the same token after it turned ready
        # or failed (``_fail`` keeps the token), at most the worker's 15 minutes from then.
        ended = parse_iso(item.get('extracted_at' if status == 'ready' else 'updated_at'))
        return ended is not None and (now - ended).total_seconds() < READY_OVERLAP_SECONDS
    if status not in ('pending', 'extracting'):
        return False
    pending = status == 'pending'
    started = parse_iso(item.get('created_at' if pending else 'extract_started_at'))
    if started is None:
        # The app's own window checks never read such an item as over either (shared/library_store.py), so it is
        # stuck there: named apart, for the operator to delete or re-upload it in the deployment first.
        raise Refused(ITEM_WINDOW_UNKNOWN)
    window = UPLOAD_WINDOW_SECONDS if pending else EXTRACTION_WINDOW_SECONDS
    return (now - started).total_seconds() < window


def check_row(row: Mapping[str, Any], items: Mapping[str, Mapping[str, Any]], now: datetime) -> None:
    """Every rule a source row of the family must pass before anything of its page is written."""
    if row.get('gsi1pk') is not None:
        raise Refused(UNKNOWN_LISTING_INDEX)
    pk, sk = str(row.get('pk', '')), str(row.get('sk', ''))
    item_id = item_of(row)
    if item_id is None:
        if pk != LIBRARY_PK or not (sk == COUNT_SK or sk.startswith(SLUG_SK_PREFIX)):
            raise Refused(UNKNOWN_LIBRARY_ROW)
        return
    if not is_item_id(item_id):
        raise Refused(MALFORMED_ID)
    passage = pk.startswith(LIBRARY_CHUNKS_PREFIX)
    if passage and not sk.startswith(CHUNK_SK_PREFIX):
        raise Refused(UNKNOWN_LIBRARY_ROW)
    if item_id not in items:
        raise Refused(ORPHAN_LIBRARY_CHUNKS if passage else ITEM_GONE)
    item = items[item_id]
    if in_flight(item, now):
        raise Refused(ITEM_IN_FLIGHT)
    if item.get('s3_key') and item['s3_key'] != original_key(item_id, workspace=None):  # deployment: the source's
        raise Refused(OBJECT_ELSEWHERE)


def page_items(rows: Iterable[Mapping[str, Any]]) -> list[str]:
    """The items a page's rows are or belong to, each once, sorted."""
    return sorted({item for item in (item_of(row) for row in rows) if item is not None})


def moves_of(item_id: str, ws: str) -> list[objects.Move]:
    """An item's two objects, each with its copy's key under default's prefix."""
    scope = WorkspaceScope(ws)
    original = original_key(item_id, workspace=None)  # deployment: the source's original
    extracted = extracted_key(item_id, workspace=None)  # deployment: the source's text
    return [objects.Move(original, original_key(item_id, workspace=scope), FAMILY),
            objects.Move(extracted, extracted_key(item_id, workspace=scope), FAMILY)]


def library_item(item: dict[str, Any]) -> dict[str, Any]:
    """The family's rewrite after the keys' (migration_copy.py ``Transform``): an item row's ``s3_key`` names its
    original's copy under default's prefix; every other row as the keys' rewrite left it."""
    source_sk = str(item[copier.MIGRATED_FROM].get('sk', ''))
    if not source_sk.startswith(ITEM_SK_PREFIX) or not item.get('s3_key'):
        return item
    ws = str(item['pk']).split('#', 2)[1]  # a copy's key always starts ``WS#{ws}#`` (migration_copy.py copied_item)
    return {**item, 's3_key': original_key(source_sk.removeprefix(ITEM_SK_PREFIX), workspace=WorkspaceScope(ws))}


def register_page(rows: Iterable[Mapping[str, Any]], items: Mapping[str, Mapping[str, Any]],
                  copy_of: Callable[[Mapping[str, Any]], Mapping[str, Any]],
                  put_new: Callable[[Mapping[str, Any]], bool],
                  existing: Callable[[Mapping[str, Any]], Mapping[str, Any] | None]) -> copier.Registered:
    """Before a page's passages are copied, each one's item row in default (``copy_of`` makes it as the Scan does),
    put only if absent, once per page (migration_copy.py ``register_rows``). Refused (``registry_differs``) when its
    key holds another row."""
    passages = {item_of(row) for row in rows if str(row.get('pk', '')).startswith(LIBRARY_CHUNKS_PREFIX)}
    copies = [copy_of(items[item_id]) for item_id in sorted(item for item in passages if item is not None)]
    return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused(REGISTRY_DIFFERS))
