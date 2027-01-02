"""A CSV dataset upload's unchanged rows linked to the file archived with them (7.183.00, TENETS.md D5).

A dataset upload (``csv-row-v2``, issue #411) queues only its new and changed rows (shared/csv_dataset_plan.py); its
unchanged rows' items are stored already. The whole file the upload archived holds those rows too, so each such
item links it (``also_in_files``, shared/raw_file_links.py), and an erasure of the item lists it: never a file kept and
not said. An upload may hold 50,000 rows, too many writes for the request, so the API queues the links: one
``csv_links`` message per ``MAX_LINK_BATCH_IDS`` ids (shared/ingest_schemas.py ``CsvLinkBatch``: the source, the ids,
the file's URI; no key and no text), and the processor (processor/handler.py ``_link_batch``) runs the conditional link
write per id, deriving each key itself from the workspace the message names, the source and the id. The write is
idempotent and creates nothing, so a redelivered batch writes nothing twice and an item erased meanwhile stays gone.

Cost per re-upload of an N-row file with no change: ceil(N / 100) messages (500 for 50,000 rows) and N conditional
UpdateItems, spread across the items (no hot key).
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal, assert_never

from botocore.exceptions import BotoCoreError, ClientError

from shared import raw_file_links
from shared.aws import is_conditional_check_failure
from shared.feedback_keys import feedback_item_id
from shared.feedback_partitions import item_key
from shared.ingest_schemas import MAX_LINK_BATCH_IDS, CsvLinkBatch
from shared.ws_repo import WorkspaceScope

CSV_LINKS: Final = 'csv_links'
#: What one link write came to (7.204.00: the processor's metrics and the redrive's counts read the same answer).
Outcome = Literal['linked', 'already', 'gone', 'past_the_cap', 'skipped']
LINKED: Final[Outcome] = 'linked'
ALREADY: Final[Outcome] = 'already'
ITEM_GONE: Final[Outcome] = 'gone'
PAST_THE_CAP: Final[Outcome] = 'past_the_cap'
NOT_LINKABLE: Final[Outcome] = 'skipped'


def link_messages(source_platform: str, ids: Sequence[str], s3_raw_uri: str) -> list[dict[str, Any]]:
    """The ``csv_links`` messages linking ``ids``' items (filed under ``source_platform``) to ``s3_raw_uri``, in order,
    ``MAX_LINK_BATCH_IDS`` ids each; none for no ids."""
    return [{CSV_LINKS: {'source_platform': source_platform, 'ids': list(ids[start:start + MAX_LINK_BATCH_IDS]),
                         's3_raw_uri': s3_raw_uri}}
            for start in range(0, len(ids), MAX_LINK_BATCH_IDS)]


def link_file(view: Any, uri: object, key: dict[str, str], bucket: str) -> Outcome:
    """``uri`` joins the stored item's (``key``, in ``view``: the item's scope's table view) ``also_in_files`` when it
    is an upload file of the item's scope: one conditional write, never creating the item. What it came to:
    ``LINKED``; ``ALREADY`` (a refused condition on an item that is there: linked already, or its own file);
    ``ITEM_GONE`` (no item: an erased item stays gone); ``PAST_THE_CAP`` (refused because the set is full: the item
    marked ``linked_files_more`` instead, a second conditional write, once); ``NOT_LINKABLE`` (no upload file of its
    scope). Any other failure raises (``ClientError``, ``BotoCoreError``)."""
    if not isinstance(uri, str) or not raw_file_links.linkable(key, uri, bucket):
        return NOT_LINKABLE
    try:
        view.update_item(key, **raw_file_links.link_kwargs(uri), ReturnValuesOnConditionCheckFailure='ALL_OLD')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        # (the refused item as it was: the second write only when the refusal was the cap, so a redelivered copy
        # of a linked file costs one write, not two)
        old = error.response.get('Item')
        if not old:
            return ITEM_GONE
        if not raw_file_links.refused_for_the_cap(old, uri):
            return ALREADY
    else:
        return LINKED
    try:
        view.update_item(key, **raw_file_links.more_kwargs(uri))
    except ClientError as again:
        if not is_conditional_check_failure(again):
            raise
        return ALREADY
    return PAST_THE_CAP


@dataclass
class LinkCounts:
    """What one ``csv_links`` batch's writes came to, per outcome, and how many failed (to be tried again)."""

    linked: int = 0
    already: int = 0
    gone: int = 0
    past_the_cap: int = 0
    skipped: int = 0
    failed: int = 0

    def add(self, outcome: Outcome) -> None:
        match outcome:
            case 'linked':
                self.linked += 1
            case 'already':
                self.already += 1
            case 'gone':
                self.gone += 1
            case 'past_the_cap':
                self.past_the_cap += 1
            case 'skipped':
                self.skipped += 1
            case _:
                assert_never(outcome)


def link_batch(batch: CsvLinkBatch, scope: WorkspaceScope | None, view: Any, bucket: str,
               on_failure: Callable[[Exception], None] = lambda _error: None) -> LinkCounts:
    """Each of ``batch``'s ids' stored item links the batch's file (``link_file``), the key derived here from
    ``scope``, the source and the id, as the processor keys a row, never read from the message. Every id is tried; a
    write that failed (not a refused condition) is counted in ``failed`` and given to ``on_failure``."""
    counts = LinkCounts()
    for source_id in batch.ids:
        key = item_key(scope, batch.source_platform, feedback_item_id(batch.source_platform, source_id))
        try:
            counts.add(link_file(view, batch.s3_raw_uri, key, bucket))
        except (ClientError, BotoCoreError) as error:
            counts.failed += 1
            on_failure(error)
    return counts
