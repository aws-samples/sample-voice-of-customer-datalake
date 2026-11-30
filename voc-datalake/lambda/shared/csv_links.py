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

from collections.abc import Sequence
from typing import Any, Final

from shared.ingest_schemas import MAX_LINK_BATCH_IDS

CSV_LINKS: Final = 'csv_links'


def link_messages(source_platform: str, ids: Sequence[str], s3_raw_uri: str) -> list[dict[str, Any]]:
    """The ``csv_links`` messages linking ``ids``' items (filed under ``source_platform``) to ``s3_raw_uri``, in order,
    ``MAX_LINK_BATCH_IDS`` ids each; none for no ids."""
    return [{CSV_LINKS: {'source_platform': source_platform, 'ids': list(ids[start:start + MAX_LINK_BATCH_IDS]),
                         's3_raw_uri': s3_raw_uri}}
            for start in range(0, len(ids), MAX_LINK_BATCH_IDS)]
